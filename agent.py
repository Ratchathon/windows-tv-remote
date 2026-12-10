"""Ryu TV agent for the logged-in Windows desktop."""
import atexit
import ctypes
import hashlib
import io
import ipaddress
import json
import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import threading
import time
from urllib.parse import urlsplit
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import qrcode
import modes
ROOT = Path(__file__).resolve().parent
APPS = {
    "chrome": Path(os.environ["ProgramFiles"]) / "Google/Chrome/Application/chrome.exe",
    "opera": Path(os.environ["LOCALAPPDATA"]) / "Programs/Opera/opera.exe",
}

PORT=8765
s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
s.connect(("192.0.2.1",9))
IP=s.getsockname()[0]
s.close()
prefix=subprocess.check_output(["powershell","-NoProfile","-Command",f"(Get-NetIPAddress -AddressFamily IPv4 -IPAddress {ipaddress.IPv4Address(IP)}).PrefixLength"],text=True,timeout=10).strip()
SUBNET=ipaddress.ip_network(f"{IP}/{int(prefix)}",strict=False)
LOCAL=f"http://127.0.0.1:{PORT}"
LAN=f"http://{IP}:{PORT}"
EDGE=Path(os.environ["ProgramFiles(x86)"])/"Microsoft/Edge/Application/msedge.exe"
SERVICES=dict(youtube="https://www.youtube.com/",netflix="https://www.netflix.com/",prime="https://www.primevideo.com/",disney="https://www.disneyplus.com/",hbo="https://www.hbomax.com/",spotify="https://open.spotify.com/")
KEYS=dict(up=38,down=40,left=37,right=39,ok=13,back=166,play=179,previous=177,next=176,mute=173,full=70)
user=ctypes.windll.user32
tokens=modes.DATA/"sessions.json"
sessions=set(json.loads(tokens.read_text())) if tokens.exists() else set()
lock=threading.RLock()
control_lock=threading.RLock()
attempts=[]
timer=None
deadline=0
nonce={}
def renew():
    global code,expires
    code=f"{secrets.randbelow(1000000):06}"
    expires=time.monotonic()+180
renew()

def launch(target):
    import site_navigation
    site_navigation.selection=None
    from tv_window import navigate
    navigate(target,LOCAL)

def number(x,lo,hi):
    if type(x) is not int or not lo<=x<=hi: raise ValueError("Invalid number")
    return x

def command(name,value,session):
    global timer,deadline
    if name=="status": return dict(mode="TV" if modes.ACTIVE.exists() else "PC",pending=modes.ACTIVE.exists() and not modes.FLAG.exists(),timer=max(0,int(deadline-time.time())))
    if name=="tv":
        try: modes.tv()
        except Exception:
            modes.restore()
            raise
        from tv_window import ensure_visible
        ensure_visible(LOCAL)
    elif name=="pc": modes.restore()
    elif name=="confirm":
        modes.confirm()
    elif name=="home": launch(LOCAL)
    elif name=="close-service": launch(LOCAL)
    elif name in SERVICES: launch(SERVICES[name])
    elif name=="chrome": launch("https://www.google.com/")
    elif name in APPS: subprocess.Popen([str(APPS[name]),"--new-window"])
    elif name in KEYS:
        if name in ("up","down","left","right","ok"):
            from youtube_keys import handle
            if handle(name): return {}
            from site_navigation import handle as navigate_site
            if navigate_site(name): return {}
        key=KEYS[name]
        user.keybd_event(key,0,0,0)
        user.keybd_event(key,0,2,0)
    elif name=="volume": modes.run(modes.AUDIO,"/SetVolume","DefaultRenderDevice",number(value,0,100))
    elif name=="move": user.mouse_event(1,number(value[0],-500,500),number(value[1],-500,500),0,0)
    elif name=="scroll": user.mouse_event(2048,0,0,number(value,-600,600),0)
    elif name=="click":
        user.mouse_event(2,0,0,0,0)
        user.mouse_event(4,0,0,0,0)
    elif name in ("text","replace","address","erase","enter"):
        from keyboard_input import edit
        edit(name,value)
    elif name in ("sleep","cancel"):
        minutes=number(value,1,180) if name=="sleep" else 0
        if timer: timer.cancel()
        deadline=0
        if minutes:
            deadline=time.time()+minutes*60
            def suspend():
                modes.restore()
                ctypes.windll.powrprof.SetSuspendState(False,False,False)
            timer=threading.Timer(minutes*60,suspend)
            timer.daemon=True
            timer.start()
    elif name=="shutdown-request":
        challenge=secrets.token_hex(12)
        nonce[session]=(challenge,time.monotonic()+20)
        return {"challenge":challenge}
    elif name=="shutdown":
        expected,expiry=nonce.pop(session,("",0))
        if value!=expected or time.monotonic()>expiry: raise ValueError("Confirmation expired")
        modes.restore()
        subprocess.run(["shutdown","/s","/t","0"],check=True)
    else: raise ValueError("Unknown control")
    return {}

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def reply(self,status,data=b"",kind="application/json"):
        if isinstance(data,dict): data=json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type",kind)
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Frame-Options","DENY")
        self.send_header("Content-Length",str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def allowed(self):
        return self.headers.get("Host") in (LOCAL[7:],LAN[7:]) and (self.client_address[0]=="127.0.0.1" or ipaddress.ip_address(self.client_address[0]) in SUBNET)
    def desktop(self):
        return self.client_address[0]=="127.0.0.1" and self.headers["Host"]==LOCAL[7:]
    def do_GET(self):
        if not self.allowed(): return self.reply(403)
        path=urlsplit(self.path).path
        if path=="/pair-info" and self.desktop():
            with lock:
                if time.monotonic()>=expires: renew()
                return self.reply(200,dict(pin=code,seconds=int(expires-time.monotonic())))
        if path=="/qr" and self.desktop():
            buf=io.BytesIO()
            qrcode.make(LAN).save(buf,format="PNG")
            return self.reply(200,buf.getvalue(),"image/png")
        if path.startswith("/logos/") and path[7:] in {"youtube.svg","netflix.svg","prime-video.svg","disney-plus.svg","hbo-max.svg","spotify.svg","chrome.svg","opera.svg"}:
            return self.reply(200,(ROOT/path[1:]).read_bytes(),"image/svg+xml")
        if path in ("/icon.png","/manifest.webmanifest"):
            return self.reply(200,(ROOT/path[1:]).read_bytes(),"image/png" if path.endswith("png") else "application/manifest+json")
        if path!="/": return self.reply(404)
        page="launcher.html" if self.desktop() else "remote.html"
        data=(ROOT/page).read_text(encoding="utf-8-sig")
        if self.desktop():
            with lock:
                if time.monotonic()>=expires: renew()
                data=data.replace("</main>",f'<details><summary>จับคู่ iPhone</summary><img src="/qr" width="140" alt="QR"><p>{LAN} · PIN <b id="pairCode">{code}</b></p><button onclick="localAction(\'revoke\')">ยกเลิกรีโมตทุกเครื่อง</button></details><button onclick="localAction(\'confirm\')">ยืนยันภาพทีวี</button></main>')
        self.reply(200,data.encode(),"text/html; charset=utf-8")
    def do_POST(self):
        if not self.allowed() or self.headers.get("Origin")!="http://"+self.headers["Host"] or self.headers.get("Content-Type")!="application/json": return self.reply(403)
        try:
            length=number(int(self.headers.get("Content-Length",0)),1,4096)
            data=json.loads(self.rfile.read(length))
            with lock:
                token=self.headers.get("Authorization","")
                if self.path=="/pair":
                    now=time.monotonic()
                    attempts[:]=[t for t in attempts if t>now-60]
                    if len(attempts)>=6: return self.reply(429)
                    attempts.append(now)
                    if now>=expires or not secrets.compare_digest(code,str(data.get("code"))): return self.reply(403)
                    token=secrets.token_urlsafe(32)
                    sessions.add(hashlib.sha256(token.encode()).hexdigest())
                    temp=tokens.with_suffix(".tmp")
                    temp.write_text(json.dumps(list(sessions)))
                    temp.replace(tokens)
                    renew()
                    return self.reply(200,{"token":token})
                if self.path!="/control": return self.reply(404)
                if not self.desktop() and hashlib.sha256(token.encode()).hexdigest() not in sessions: return self.reply(401)
                if data["name"]=="revoke" and self.desktop():
                    tokens.unlink(missing_ok=True)
                    sessions.clear()
                    renew()
                    return self.reply(200,{})
            with control_lock:
                result=command(data["name"],data.get("value"),token)
                if data["name"] in ("tv","pc","confirm","sleep","cancel"): logging.info("Control completed: %s",data["name"])
            self.reply(200,result)
        except Exception as exc:
            self.reply(400,{"error":str(exc)[:160]})

def keep_awake():
    while True:
        flags=0x80000003 if modes.ACTIVE.exists() else 0x80000000
        ctypes.windll.kernel32.SetThreadExecutionState(flags)
        time.sleep(3)

def hotkey():
    import ctypes.wintypes as wt
    if user.RegisterHotKey(None,1,7,123):
        msg=wt.MSG()
        while user.GetMessageW(ctypes.byref(msg),None,0,0)>0:
            if msg.message==786: modes.restore()

if __name__=="__main__":
    logging.basicConfig(level=logging.INFO,handlers=[RotatingFileHandler(modes.DATA/"agent.log",maxBytes=200000,backupCount=2)],format="%(asctime)s %(message)s")
    logging.info("Starting interactive agent")
    kernel=ctypes.WinDLL("kernel32",use_last_error=True)
    kernel.CreateMutexW.restype=ctypes.c_void_p
    mutex=kernel.CreateMutexW(None,False,"Local\\RyuTVInteractiveAgent")
    if not mutex: raise ctypes.WinError()
    if ctypes.get_last_error()==183:
        if "--standby" not in sys.argv: launch(LOCAL)
        sys.exit(0)
    class AgentServer(ThreadingHTTPServer):
        allow_reuse_address=False
        def server_bind(self):
            self.socket.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
            super().server_bind()
    try:
        server=AgentServer(("",PORT),Handler)
    except OSError as exc:
        if exc.winerror!=10048: raise
        from urllib.request import urlopen
        with urlopen(LOCAL,timeout=3) as response:
            if b"<title>Ryu TV</title>" not in response.read(8192): raise RuntimeError("Port 8765 is in use")
        if "--standby" not in sys.argv: launch(LOCAL)
        sys.exit(0)
    modes.restore()
    atexit.register(modes.restore)
    threading.Thread(target=hotkey,daemon=True).start()
    threading.Thread(target=keep_awake,daemon=True).start()
    from tv_exit import run as show_exit
    threading.Thread(target=show_exit,args=(LOCAL,),daemon=True).start()
    if "--standby" not in sys.argv:
        threading.Thread(target=launch,args=(LOCAL,),daemon=True).start()
    try: server.serve_forever()
    finally: server.server_close()
