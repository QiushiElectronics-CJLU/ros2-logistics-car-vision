/* Purpose: use official hbDNN APIs and true physical strides for comparable float/raw YOLO11 inference. */
#include "yolo_raw_decode.cpp"
#include <dnn/hb_dnn.h>
#include <dnn/hb_sys.h>
#include <array>
#include <chrono>
#include <cstring>
#include <memory>
#include <stdexcept>
#include <string>

namespace {
thread_local std::string last_error;
using Clock=std::chrono::steady_clock;

/* Function check: require an SDK call to succeed; status is its return code, operation identifies the call. */
void check(int status,const char* operation) {
    if(status) throw std::runtime_error(std::string(operation)+":"+std::to_string(status));
}

struct Model {
    hbPackedDNNHandle_t packed=nullptr;
    hbDNNHandle_t handle=nullptr;
    hbDNNTensor input{};
    std::array<hbDNNTensor,6> outputs{};
    bool quantized=false;
    /* Function ~Model: free only buffers and packed model owned by this instance; no parameters. */
    ~Model() {
        if(input.sysMem[0].virAddr) hbSysFreeMem(&input.sysMem[0]);
        for(auto& tensor:outputs) if(tensor.sysMem[0].virAddr) hbSysFreeMem(&tensor.sysMem[0]);
        if(packed) hbDNNRelease(packed);
    }
};

/* Function decode_float: read valid floating heads using SDK element strides; model owns tensors, threshold is (0,1),
output holds at least capacity entries. Return candidate count or negative overflow status. */
int decode_float(Model& model,float threshold,Candidate* output,int capacity) {
    int count=0;
    const float cutoff=std::log(threshold/(1-threshold));
    for(int level=0;level<3;++level) {
        const int side=80>>level;
        const float stride=640.0f/side;
        const auto& cp=model.outputs[level*2].properties;
        const auto& bp=model.outputs[level*2+1].properties;
        const auto* classes=static_cast<const float*>(model.outputs[level*2].sysMem[0].virAddr);
        const auto* boxes=static_cast<const float*>(model.outputs[level*2+1].sysMem[0].virAddr);
        for(int y=0;y<side;++y) for(int x=0;x<side;++x) {
            const auto offset=y*(cp.stride[1]/4)+x*(cp.stride[2]/4);
            float best=-std::numeric_limits<float>::infinity();
            int cls=0;
            for(int c=0;c<9;++c) if(classes[offset+c*(cp.stride[3]/4)]>best) {
                best=classes[offset+c*(cp.stride[3]/4)]; cls=c;
            }
            if(best<cutoff) continue;
            if(count>=capacity) return -2;
            const auto box_offset=y*(bp.stride[1]/4)+x*(bp.stride[2]/4);
            float distances[4];
            for(int direction=0;direction<4;++direction) {
                float maximum=-std::numeric_limits<float>::infinity();
                for(int b=0;b<16;++b) maximum=std::max(maximum,boxes[box_offset+(direction*16+b)*(bp.stride[3]/4)]);
                float sum=0,numerator=0;
                for(int b=0;b<16;++b) {
                    const float value=std::exp(boxes[box_offset+(direction*16+b)*(bp.stride[3]/4)]-maximum);
                    sum+=value; numerator+=value*b;
                }
                distances[direction]=numerator/sum*stride;
            }
            const float cx=(x+0.5f)*stride,cy=(y+0.5f)*stride;
            output[count++]={cx-distances[0],cy-distances[1],cx+distances[2],cy+distances[3],
                             1.0f/(1.0f+std::exp(-std::clamp(best,-80.0f,80.0f))),cls};
        }
    }
    return count;
}
}

/* Function yolo_last_error: expose the last failed API operation in this thread; no parameters. */
extern "C" const char* yolo_last_error() { return last_error.c_str(); }

/* Function yolo_model_open: load a single NV12 YOLO11 BIN at path; return an owned handle or null with error. */
extern "C" void* yolo_model_open(const char* path) {
    try {
        auto model=std::make_unique<Model>();
        check(hbDNNInitializeFromFiles(&model->packed,&path,1),"initialize");
        const char** names=nullptr;
        int count=0;
        check(hbDNNGetModelNameList(&names,&count,model->packed),"names");
        if(count!=1) throw std::runtime_error("EXPECTED_ONE_MODEL");
        check(hbDNNGetModelHandle(&model->handle,model->packed,names[0]),"handle");
        check(hbDNNGetInputCount(&count,model->handle),"input_count");
        if(count!=1) throw std::runtime_error("EXPECTED_ONE_INPUT");
        check(hbDNNGetInputTensorProperties(&model->input.properties,model->handle,0),"input_properties");
        if(model->input.properties.tensorType!=HB_DNN_IMG_TYPE_NV12 || model->input.properties.alignedByteSize!=614400)
            throw std::runtime_error("EXPECTED_NV12_640");
        check(hbSysAllocCachedMem(&model->input.sysMem[0],614400),"input_allocation");
        check(hbDNNGetOutputCount(&count,model->handle),"output_count");
        if(count!=6) throw std::runtime_error("EXPECTED_SIX_HEADS");
        for(int i=0;i<6;++i) {
            auto& tensor=model->outputs[i];
            auto& p=tensor.properties;
            check(hbDNNGetOutputTensorProperties(&p,model->handle,i),"output_properties");
            const int side=80>>(i/2),channels=i%2==0?9:64;
            if(p.tensorLayout!=HB_DNN_LAYOUT_NHWC || p.validShape.numDimensions!=4 || p.validShape.dimensionSize[0]!=1 ||
               p.validShape.dimensionSize[1]!=side || p.validShape.dimensionSize[2]!=side || p.validShape.dimensionSize[3]!=channels)
                throw std::runtime_error("OUTPUT_SHAPE_MISMATCH");
            const bool raw=p.tensorType==HB_DNN_TENSOR_TYPE_S32;
            if(i==0) model->quantized=raw;
            if(raw!=model->quantized || (!raw && p.tensorType!=HB_DNN_TENSOR_TYPE_F32))
                throw std::runtime_error("OUTPUT_TYPE_MISMATCH");
            if(raw && (p.quantiType!=SCALE || p.quantizeAxis!=3 || p.scale.scaleLen!=channels || p.scale.zeroPointLen!=0))
                throw std::runtime_error("UNSUPPORTED_QUANTIZATION");
            for(int axis=1;axis<4;++axis) if(p.stride[axis]<=0 || p.stride[axis]%4)
                throw std::runtime_error("INVALID_PHYSICAL_STRIDE");
            check(hbSysAllocCachedMem(&tensor.sysMem[0],p.alignedByteSize),"output_allocation");
        }
        return model.release();
    } catch(const std::exception& error) { last_error=error.what(); return nullptr; }
}

/* Function yolo_model_close: release the handle created by yolo_model_open; handle may be null. */
extern "C" void yolo_model_close(void* handle) { delete static_cast<Model*>(handle); }

/* Function yolo_model_run: infer 614400 NV12 bytes and decode candidates; output/capacity bound the destination;
threshold is (0,1); timing receives forward and decode milliseconds. Return candidate count or a negative error. */
extern "C" int yolo_model_run(void* handle,const uint8_t* nv12,int length,float threshold,
                               Candidate* output,int capacity,double* timing) {
    try {
        if(!handle || !nv12 || length!=614400 || !output || !timing || threshold<=0 || threshold>=1)
            throw std::runtime_error("INVALID_RUN_ARGUMENTS");
        auto& model=*static_cast<Model*>(handle);
        const auto start=Clock::now();
        std::memcpy(model.input.sysMem[0].virAddr,nv12,length);
        check(hbSysFlushMem(&model.input.sysMem[0],HB_SYS_MEM_CACHE_CLEAN),"input_clean");
        hbDNNTaskHandle_t task=nullptr;
        hbDNNInferCtrlParam ctrl;
        HB_DNN_INITIALIZE_INFER_CTRL_PARAM(&ctrl);
        auto* outputs=model.outputs.data();
        check(hbDNNInfer(&task,&outputs,&model.input,model.handle,&ctrl),"infer");
        const int status=hbDNNWaitTaskDone(task,5000);
        const int release_status=hbDNNReleaseTask(task);
        check(status,"wait");
        check(release_status,"release_task");
        for(auto& tensor:model.outputs) check(hbSysFlushMem(&tensor.sysMem[0],HB_SYS_MEM_CACHE_INVALIDATE),"output_invalidate");
        const auto forwarded=Clock::now();
        int count;
        if(model.quantized) {
            std::array<const int32_t*,6> pointers;
            std::array<const float*,6> scales;
            std::array<int64_t,18> strides;
            for(int i=0;i<6;++i) {
                pointers[i]=static_cast<const int32_t*>(model.outputs[i].sysMem[0].virAddr);
                scales[i]=model.outputs[i].properties.scale.scaleData;
                for(int axis=1;axis<4;++axis) strides[i*3+axis-1]=model.outputs[i].properties.stride[axis]/4;
            }
            count=car26_decode_raw(pointers.data(),scales.data(),strides.data(),threshold,output,capacity);
        } else count=decode_float(model,threshold,output,capacity);
        timing[0]=std::chrono::duration<double,std::milli>(forwarded-start).count();
        timing[1]=std::chrono::duration<double,std::milli>(Clock::now()-forwarded).count();
        return count;
    } catch(const std::exception& error) { last_error=error.what(); return -10; }
}

/* Function yolo_compare_outputs: compare a float handle with the matching raw handle after identical input;
maximum receives six per-head maximum absolute errors, excluding all physical padding. Return 0 on success. */
extern "C" int yolo_compare_outputs(void* float_handle,void* raw_handle,double* maximum) {
    if(!float_handle || !raw_handle || !maximum) return -1;
    auto& floating=*static_cast<Model*>(float_handle);
    auto& raw=*static_cast<Model*>(raw_handle);
    if(floating.quantized || !raw.quantized) return -2;
    for(int i=0;i<6;++i) {
        const auto& fp=floating.outputs[i].properties;
        const auto& rp=raw.outputs[i].properties;
        const auto* f=static_cast<const float*>(floating.outputs[i].sysMem[0].virAddr);
        const auto* r=static_cast<const int32_t*>(raw.outputs[i].sysMem[0].virAddr);
        double error=0;
        for(int y=0;y<fp.validShape.dimensionSize[1];++y) for(int x=0;x<fp.validShape.dimensionSize[2];++x)
            for(int c=0;c<fp.validShape.dimensionSize[3];++c) {
                const auto fi=(y*fp.stride[1]+x*fp.stride[2]+c*fp.stride[3])/4;
                const auto ri=(y*rp.stride[1]+x*rp.stride[2]+c*rp.stride[3])/4;
                const float reconstructed=static_cast<float>(r[ri])*rp.scale.scaleData[c];
                if(!std::isfinite(f[fi]) || !std::isfinite(reconstructed)) return -3;
                error=std::max(error,static_cast<double>(std::abs(f[fi]-reconstructed)));
            }
        maximum[i]=error;
    }
    return 0;
}
