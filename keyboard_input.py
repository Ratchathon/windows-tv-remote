"""Unicode SendInput and fixed browser editing shortcuts."""
import ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import time

user=c.WinDLL("user32",use_last_error=True)
kernel=c.WinDLL("kernel32",use_last_error=True)
kernel.OpenProcess.restype=w.HANDLE
kernel.QueryFullProcessImageNameW.argtypes=[w.HANDLE,w.DWORD,w.LPWSTR,c.POINTER(w.DWORD)]
kernel.CloseHandle.argtypes=[w.HANDLE]
class Key(c.Structure):
    _fields_=[("vk",w.WORD),("scan",w.WORD),("flags",w.DWORD),("time",w.DWORD),("extra",c.c_size_t)]
class Mouse(c.Structure):
    _fields_=[("x",w.LONG),("y",w.LONG),("data",w.DWORD),("flags",w.DWORD),("time",w.DWORD),("extra",c.c_size_t)]
class Payload(c.Union):
    _fields_=[("key",Key),("mouse",Mouse)]
class Input(c.Structure):
    _fields_=[("kind",w.DWORD),("payload",Payload)]
def browser():
    pid=w.DWORD()
    user.GetWindowThreadProcessId(user.GetForegroundWindow(),c.byref(pid))
    handle=kernel.OpenProcess(0x1000,False,pid)
    size=w.DWORD(32768)
    buf=c.create_unicode_buffer(size.value)
    try:
        if not handle or not kernel.QueryFullProcessImageNameW(handle,0,buf,c.byref(size)): return False
        return Path(buf.value).name.lower() in {"msedge.exe","chrome.exe","opera.exe"}
    finally:
        if handle: kernel.CloseHandle(handle)
def send(keys):
    events=(Input*len(keys))(*(Input(1,Payload(key=Key(*k))) for k in keys))
    if keys and user.SendInput(len(events),events,c.sizeof(Input))!=len(events): raise OSError("Windows input failed")
def chord(*keys):
    send([(k,0,0) for k in keys]+[(k,0,2) for k in reversed(keys)])
def edit(name,value):
    if not browser(): raise ValueError("กรุณาเปิดเบราว์เซอร์บนพีซีก่อน")
    if name=="erase": return chord(8)
    if name=="enter": return chord(13)
    if not isinstance(value,str) or not value or len(value)>300 or any(ord(c)<32 for c in value): raise ValueError("Invalid text")
    if name=="address":
        from urllib.parse import urlsplit,quote_plus
        import re
        value=value.strip()
        if not value: raise ValueError("Empty address")
        if not re.fullmatch(r'https?://[^\s]+',value,re.I):
            value=("https://"+value if re.fullmatch(r'[\w-]+(?:\.[\w-]+)+(?:/[^\s]*)?',value) else "https://www.google.com/search?q="+quote_plus(value))
        chord(17,76)
        time.sleep(.12)
    elif name=="replace": chord(17,65)
    raw=value.encode("utf-16-le")
    send([(0,int.from_bytes(raw[i:i+2],"little"),flag) for i in range(0,len(raw),2) for flag in (4,6)])
    if name=="address": chord(13)
