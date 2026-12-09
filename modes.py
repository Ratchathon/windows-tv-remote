"""Recoverable display and audio switching for the confirmed LG TV."""
import csv
import ctypes
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import msvcrt
from contextlib import contextmanager

DATA = Path(os.environ["LOCALAPPDATA"]) / "RyuTV"
DATA.mkdir(exist_ok=True)
MON = DATA / "tools/multimonitortool/MultiMonitorTool.exe"
AUDIO = DATA / "tools/soundvolumeview/SoundVolumeView.exe"
ACTIVE = DATA / "active.json"
FLAG = DATA / "confirmed"
APPROVED = DATA / "approved-display-profile.json"
TV = "GSM0001"
FIELDS = ("Short Monitor ID","Resolution","Left-Top","Primary","Frequency","Orientation","Current Scale")

def run(tool,*args):
    subprocess.run([str(tool),*map(str,args)],check=True,timeout=10)

def rows(tool):
    with tempfile.TemporaryDirectory(dir=DATA) as temp:
        path=Path(temp)/"devices.csv"
        run(tool,"/scomma",path)
        raw=path.read_bytes()
        return list(csv.DictReader(io.StringIO(raw.decode("utf-16" if raw.startswith(b'\xff\xfe') else "utf-8-sig",errors="replace"))))

def screens():
    return {r["Short Monitor ID"]: [r[k] for k in FIELDS] for r in rows(MON) if r["Active"]=="Yes"}

@contextmanager
def lock():
    with (DATA/"mode.lock").open("a+b") as f:
        f.seek(0)
        msvcrt.locking(f.fileno(),msvcrt.LK_LOCK,1)
        try: yield
        finally:
            f.seek(0)
            msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)

def confirm():
    with lock():
        if not ACTIVE.exists() or set(screens())!={TV}:
            raise ValueError("TV mode expired or display configuration changed")
        tmp=APPROVED.with_suffix(".tmp")
        tmp.write_text(ACTIVE.read_text())
        tmp.replace(APPROVED)
        FLAG.touch()

def restore(generation=None,only_unconfirmed=False):
    with lock():
        if not ACTIVE.exists(): return
        if generation is not None and ACTIVE.stat().st_mtime_ns!=generation: return
        if only_unconfirmed and FLAG.exists(): return
        previous=json.loads(ACTIVE.read_text())
        if set(screens()) != set(previous):
            ctypes.windll.user32.SetDisplayConfig(0,None,0,None,0x80 | 4)
            for _ in range(12):
                if set(screens()) == set(previous): break
                time.sleep(.25)
        run(MON,"/LoadConfig",DATA/"pc.cfg")
        run(AUDIO,"/LoadProfile",DATA/"pc.spr")
        if screens()!=previous: raise RuntimeError("Display restore verification failed; profile retained")
        ACTIVE.unlink()
        FLAG.unlink(missing_ok=True)

def tv():
    with lock():
        if ACTIVE.exists(): return
        current=screens()
        if set(current)!={TV,"ACR0BED","AOC2403"}: raise RuntimeError("Expected all three confirmed displays")
        endpoint=next(r["Item ID"] for r in rows(AUDIO) if r["Name"]=="LG TV" and r["Direction"]=="Render" and r["Type"]=="Device")
        for tool,cmd,name in [(MON,"/SaveConfig","pc.cfg"),(AUDIO,"/SaveProfile","pc.spr")]:
            dest=DATA/name
            dest.unlink(missing_ok=True)
            run(tool,cmd,dest)
            if dest.stat().st_size<16: raise RuntimeError("Incomplete profile")
        FLAG.unlink(missing_ok=True)
        (DATA/"pending").write_text(json.dumps(current))
        (DATA/"pending").replace(ACTIVE)
        subprocess.Popen([sys.executable,__file__,"watch",str(os.getpid()),str(ACTIVE.stat().st_mtime_ns)],creationflags=subprocess.CREATE_NO_WINDOW)
        from display_transaction import only_display
        display=next(r["Name"] for r in rows(MON) if r["Short Monitor ID"]==TV and r["Active"]=="Yes")
        only_display(display)
        if set(screens())!={TV}: raise RuntimeError("TV mode verification failed")
        run(AUDIO,"/SetDefault",endpoint,"all")
        try:
            approved=json.loads(APPROVED.read_text())
        except (OSError,ValueError):
            approved=None
        if approved==current:
            FLAG.touch()

def watch(pid,generation=None):
    kernel=ctypes.windll.kernel32
    handle=kernel.OpenProcess(0x100000,False,pid)
    start=time.monotonic()
    while ACTIVE.exists():
        try:
            if generation is not None and ACTIVE.stat().st_mtime_ns!=generation: break
        except FileNotFoundError: break
        dead=not handle or kernel.WaitForSingleObject(handle,0)==0
        if dead or (not FLAG.exists() and time.monotonic()-start>=25):
            restore(generation,only_unconfirmed=not dead)
            if dead or not ACTIVE.exists(): break
        time.sleep(.25)

if __name__=="__main__":
    if sys.argv[1]=="restore": restore()
    elif sys.argv[1]=="watch": watch(int(sys.argv[2]),int(sys.argv[3]) if len(sys.argv)>3 else None)
