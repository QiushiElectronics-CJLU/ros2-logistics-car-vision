/* Purpose: fuse per-channel INT32 dequantization with YOLO11 candidate filtering and DFL decoding. */
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <limits>

struct Candidate { float x1,y1,x2,y2,score; int32_t cls; };

/*
Function: car26_decode_raw
Purpose: decode only candidates exceeding the logit threshold, without allocating floating full-head buffers.
Parameters: heads contains six INT32 NHWC tensor base pointers; scales contains six positive per-channel arrays
of 9/64 entries; strides contains H/W/C element strides for each tensor; threshold is a probability in (0,1);
output has capacity Candidate entries, capacity must be at least 8400 for unrestricted full input.
Returns: candidate count, or a negative status for invalid arguments/capacity.
*/
extern "C" int car26_decode_raw(const int32_t* const* heads,const float* const* scales,
                                const int64_t* strides,float threshold,Candidate* output,int capacity) {
    if (!heads || !scales || !strides || !output || threshold<=0 || threshold>=1) return -1;
    const float logit_threshold=std::log(threshold/(1-threshold));
    int count=0;
    for (int level=0;level<3;++level) {
        const int side=80>>level;
        const float stride=640.0f/side;
        const int h=level*2;
        for (int y=0;y<side;++y) for (int x=0;x<side;++x) {
            const int64_t cls_offset=y*strides[h*3]+x*strides[h*3+1];
            float maximum=-std::numeric_limits<float>::infinity();
            int cls=0;
            for (int c=0;c<9;++c) {
                const float value=static_cast<float>(heads[h][cls_offset+c*strides[h*3+2]])*scales[h][c];
                if (value>maximum) { maximum=value; cls=c; }
            }
            if (maximum<logit_threshold) continue;
            if (count>=capacity) return -2;
            const int64_t box_offset=y*strides[(h+1)*3]+x*strides[(h+1)*3+1];
            float distances[4];
            for (int direction=0;direction<4;++direction) {
                float logits[16];
                float max_value=-std::numeric_limits<float>::infinity();
                for (int bin=0;bin<16;++bin) {
                    const int c=direction*16+bin;
                    logits[bin]=static_cast<float>(heads[h+1][box_offset+c*strides[(h+1)*3+2]])*scales[h+1][c];
                    max_value=std::max(max_value,logits[bin]);
                }
                float sum=0,numerator=0;
                for (int bin=0;bin<16;++bin) {
                    const float value=std::exp(logits[bin]-max_value);
                    sum+=value;
                    numerator+=value*bin;
                }
                distances[direction]=numerator/sum*stride;
            }
            const float center_x=(x+0.5f)*stride,center_y=(y+0.5f)*stride;
            output[count++]={center_x-distances[0],center_y-distances[1],center_x+distances[2],center_y+distances[3],
                             1.0f/(1.0f+std::exp(-std::clamp(maximum,-80.0f,80.0f))),cls};
        }
    }
    return count;
}
