"""Apply only the already-active LG path in one Windows display transaction."""
import ctypes as c
from ctypes import wintypes as w
import struct

user=c.windll.user32
PATH_BYTES=72
MODE_BYTES=64

def only_display(device):
    for _ in range(4):
        paths=w.UINT()
        modes=w.UINT()
        check(user.GetDisplayConfigBufferSizes(2,c.byref(paths),c.byref(modes)))
        path_buffer=c.create_string_buffer(paths.value*PATH_BYTES)
        mode_buffer=c.create_string_buffer(modes.value*MODE_BYTES)
        result=user.QueryDisplayConfig(2,c.byref(paths),path_buffer,c.byref(modes),mode_buffer,None)
        if result!=122: break
    check(result)
    matches=[]
    for n in range(paths.value):
        path=path_buffer.raw[n*PATH_BYTES:(n+1)*PATH_BYTES]
        request=c.create_string_buffer(84)
        struct.pack_into("<II",request,0,1,84)
        request[8:20]=path[:12]
        check(user.DisplayConfigGetDeviceInfo(request))
        name=request.raw[20:].decode("utf-16-le").split("\0")[0]
        if name==device: matches.append(path)
    if len(matches)!=1: raise RuntimeError("LG display path is ambiguous")
    path=c.create_string_buffer(matches[0],PATH_BYTES)
    index=struct.unpack_from("<I",path,12)[0]
    if index>=modes.value or struct.unpack_from("<I",mode_buffer,index*MODE_BYTES)[0]!=1:
        raise RuntimeError("Missing LG source mode")
    struct.pack_into("<ii",mode_buffer,index*MODE_BYTES+28,0,0)
    for action in (0x40,0x80):
        check(user.SetDisplayConfig(1,path,modes.value,mode_buffer,0x20|action|0x400))

def check(code):
    if code: raise c.WinError(code)
