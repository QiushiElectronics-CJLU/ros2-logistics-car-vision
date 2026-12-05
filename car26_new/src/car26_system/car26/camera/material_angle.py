# Purpose: measure a single stationary material triangle's tilt from its upper edge, without temporal waiting.
import math

from ..communication.protocol import BLOCK_CODES

DEFAULTS = dict(minimum_edge_px=20.0, minimum_bottom_gap_px=1.0)


# ***
# 函数名字：validate_angle_settings
# 函数作用：校验单帧三物块偏转角的几何退化门限，不包含等待或抖动窗口。
# 参数意义与范围：settings：可缺省DEFAULTS字段的字典；最短边为1至1000像素，下顶点高度间隔为0至100像素。
# ***
def validate_angle_settings(settings):
    if not isinstance(settings,dict) or set(settings)-set(DEFAULTS):
        raise ValueError('DISC_ANGLE_FIELDS')
    values=dict(DEFAULTS,**settings)
    for name,low,high in (('minimum_edge_px',1,1000),('minimum_bottom_gap_px',0,100)):
        value=values[name]
        if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or not low<=value<=high:
            raise ValueError('DISC_ANGLE_RANGE:'+name)
    return values


class MaterialAngleFinder:
    # ***
    # 函数名字：__init__
    # 函数作用：创建单帧物块三角形角度计算器，不加载模型、设备或原生图像库。
    # 参数意义与范围：self：当前实例；settings：validate_angle_settings支持的几何参数字典。
    # ***
    def __init__(self,settings):
        self.settings=validate_angle_settings(settings)
        self.reset()

    # ***
    # 函数名字：reset
    # 函数作用：清空上次请求的诊断状态，不保存物块历史或旧角度。
    # 参数意义与范围：self：当前实例。
    # ***
    def reset(self):
        self.state='waiting_frame'
        self.frames=0

    # ***
    # 函数名字：find
    # 函数作用：取当前帧dy最大的物块为下顶点，用另外两点从左向右的连线求α，失败返回None。
    # 参数意义与范围：self：当前实例；detections：同帧过滤后Detection序列；source_size：YOLO正整数宽高；size：原图正整数宽高；timestamp：有限非负采集单调秒数，仅校验，不执行等待。
    # ***
    def find(self,detections,source_size,size,timestamp):
        self.reset()
        self.frames=1
        if (len(source_size)!=2 or len(size)!=2 or any(type(v) is not int or v<=0 for v in (*source_size,*size))
                or not math.isfinite(timestamp) or timestamp<0):
            raise ValueError('DISC_ANGLE_INPUT')
        marks=[d for d in detections if d.label in BLOCK_CODES and d.area>0]
        if len(marks)!=3:
            self.state='insufficient_materials' if len(marks)<3 else 'ambiguous_materials'
            return None
        points=[((d.x1+d.x2)*.5*size[0]/source_size[0],(d.y1+d.y2)*.5*size[1]/source_size[1]) for d in marks]
        if not all(math.isfinite(value) for point in points for value in point):
            self.state='invalid_materials'
            return None
        # 同一帧dy=y-height/2，故dy最大等价于中心y最大，不按绝对值选择。
        ordered=sorted(points,key=point_y)
        bottom=ordered[-1]
        left,right=sorted(ordered[:2])
        dx,dy=right[0]-left[0],right[1]-left[1]
        minimum=self.settings['minimum_edge_px']
        cross=dx*(bottom[1]-left[1])-dy*(bottom[0]-left[0])
        if (any(math.dist(a,b)<minimum for a,b in ((left,right),(left,bottom),(right,bottom)))
                or dx<=0 or abs(cross)<minimum*minimum*.1
                or bottom[1]-ordered[-2][1]<=self.settings['minimum_bottom_gap_px']):
            self.state='degenerate_triangle'
            return None
        alpha=math.degrees(math.atan2(dy,dx))
        self.state='measured'
        return dict(alpha=alpha,vertices=[list(left),list(right),list(bottom)],
                    observed=[list(point) for point in points],method='material_angle',
                    bottom=list(bottom),measured_frames=1)


# ***
# 函数名字：point_y
# 函数作用：为单帧物块中心按纵坐标升序排序，末项即dy最大的下顶点。
# 参数意义与范围：point：两个有限浮点图像坐标组成的序列。
# ***
def point_y(point):
    return point[1]
