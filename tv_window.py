"""Own one Chrome window in the user's regular profile."""
import ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import os
import secrets
import subprocess
import threading
import time
from keyboard_input import edit, chord

user=c.windll.user32
TAG="RyuTV.LauncherWindow.v1"
chrome=Path(os.environ["ProgramFiles"])/"Google/Chrome/Application/chrome.exe"
guard=threading.RLock()

def find_window(predicate):
    found=[]
    @c.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)
    def visit(hwnd,_):
        if predicate(hwnd):
            found.append(hwnd)
            return False
        return True
    user.EnumWindows(visit,0)
    return found[0] if found else None

def has_title(hwnd,marker):
    text=c.create_unicode_buffer(512)
    user.GetWindowTextW(hwnd,text,len(text))
    return marker in text.value

def focus(hwnd):
    if user.IsIconic(hwnd): user.ShowWindow(hwnd,9)
    if user.GetForegroundWindow()==hwnd: return
    chord(18)
    user.SetForegroundWindow(hwnd)
    for _ in range(15):
        if user.GetForegroundWindow()==hwnd: return
        time.sleep(.04)
    raise RuntimeError("กรุณาเลือกหน้าต่าง Ryu TV บนพีซี")

def navigate(url,home):
    with guard:
        hwnd=find_window(lambda h:user.GetPropW(h,TAG))
        if not hwnd:
            marker=secrets.token_hex(8)
            subprocess.Popen([str(chrome),"--new-window","--start-fullscreen",home+"/#screen="+marker])
            for _ in range(100):
                hwnd=find_window(lambda h:has_title(h,"Ryu TV "+marker))
                if hwnd: break
                time.sleep(.08)
            if not hwnd: raise RuntimeError("Chrome did not open the TV window")
            if not user.SetPropW(hwnd,TAG,1): raise c.WinError()
            if url==home: return
        from uiautomation import UIAutomationInitializerInThread, GetFocusedControl
        with UIAutomationInitializerInThread():
            for attempt in range(3):
                focus(hwnd)
                chord(17,76)
                for _ in range(15):
                    field=GetFocusedControl()
                    if field and field.ClassName=="OmniboxViewViews": break
                    time.sleep(.04)
                else:
                    chord(27)
                    time.sleep(.25)
                    continue
                if user.GetForegroundWindow()!=hwnd: continue
                pattern=field.GetValuePattern()
                pattern.SetValue(url)
                if pattern.Value!=url or user.GetForegroundWindow()!=hwnd: continue
                chord(13)
                if url!=home: return
                for _ in range(22):
                    if has_title(hwnd,"Ryu TV"): return
                    time.sleep(.1)
            raise RuntimeError("Chrome navigation did not complete")

def ensure_visible(home):
    hwnd=find_window(lambda h:user.GetPropW(h,TAG))
    if hwnd: focus(hwnd)
    else: navigate(home,home)
