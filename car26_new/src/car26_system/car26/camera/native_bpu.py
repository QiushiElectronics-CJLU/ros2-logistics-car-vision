# Purpose: own official hbDNN model resources and return decoded candidates using true aligned output strides.
import ctypes
import numpy as np


class Candidate(ctypes.Structure):
    _fields_=[('x1',ctypes.c_float),('y1',ctypes.c_float),('x2',ctypes.c_float),('y2',ctypes.c_float),
              ('score',ctypes.c_float),('cls',ctypes.c_int32)]


class NativeBpu:
    # ***
    # 函数名字：__init__
    # 函数作用：加载原生推理库并取得独占的模型句柄。
    # 参数意义与范围：self：当前实例；library：ARM共享库路径；model：九类NV12模型路径。
    # ***
    def __init__(self,library,model):
        self.library=ctypes.CDLL(str(library))
        self.library.yolo_last_error.restype=ctypes.c_char_p
        self.library.yolo_model_open.argtypes=[ctypes.c_char_p]
        self.library.yolo_model_open.restype=ctypes.c_void_p
        self.library.yolo_model_close.argtypes=[ctypes.c_void_p]
        self.library.yolo_model_close.restype=None
        self.library.yolo_model_run.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_uint8),ctypes.c_int,
            ctypes.c_float,ctypes.POINTER(Candidate),ctypes.c_int,ctypes.POINTER(ctypes.c_double)]
        self.library.yolo_model_run.restype=ctypes.c_int
        self.handle=self.library.yolo_model_open(str(model).encode())
        if not self.handle:
            raise RuntimeError(self.library.yolo_last_error().decode())

    # ***
    # 函数名字：forward
    # 函数作用：执行同步BPU推理与融合解码，复制有界候选结果供原有NMS使用。
    # 参数意义与范围：self：当前实例；nv12：连续614400字节uint8数组；threshold：概率(0,1)。
    # ***
    def forward(self,nv12,threshold):
        if not self.handle:
            raise RuntimeError('INFERENCE_CLOSED')
        if nv12.dtype!=np.uint8 or nv12.size!=614400 or not nv12.flags.c_contiguous:
            raise ValueError('INVALID_NV12_INPUT')
        output=(Candidate*8400)()
        timing=(ctypes.c_double*2)()
        count=self.library.yolo_model_run(self.handle,nv12.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
                                         nv12.size,threshold,output,8400,timing)
        if count<0:
            raise RuntimeError(self.library.yolo_last_error().decode())
        rows=[(row.cls,float(row.score),np.array([row.x1,row.y1,row.x2,row.y2],dtype=np.float64)) for row in output[:count]]
        return rows,{'forward_ms':timing[0],'outputs_ms':timing[1]}

    # ***
    # 函数名字：close
    # 函数作用：幂等释放当前模型与缓存内存；须在推理线程结束后调用。
    # 参数意义与范围：self：当前实例。
    # ***
    def close(self):
        if self.handle:
            self.library.yolo_model_close(self.handle)
            self.handle=None
