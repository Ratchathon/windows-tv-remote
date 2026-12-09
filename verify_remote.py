"""Exercise the real HTTP handler with temporary pairing state."""
import tempfile
import threading
from pathlib import Path
import requests
import agent
from http.server import ThreadingHTTPServer
with tempfile.TemporaryDirectory() as temp:
    agent.tokens=Path(temp)/"test.json"
    agent.sessions=set()
    with ThreadingHTTPServer(("127.0.0.1",0),agent.Handler) as server:
        url="http://127.0.0.1:"+str(server.server_port)
        agent.LOCAL=url
        threading.Thread(target=server.serve_forever,daemon=True).start()
        headers={"Host":agent.LAN[7:],"Origin":agent.LAN}
        def post(path,data):
            return requests.post(url+path,json=data,headers=headers,timeout=4)
        assert requests.get(url).ok and requests.get(url+"/qr").content.startswith(b"\x89PNG")
        assert "viewport-fit" in requests.get(url,headers=headers).text
        assert post("/control",{"name":"status"}).status_code==401
        assert post("/pair",{"code":"invalid"}).status_code==403
        headers["Authorization"]=post("/pair",{"code":agent.code}).json()["token"]
        for name,value in [("status",None),("sleep",60),("cancel",None),("shutdown-request",None)]:
            assert post("/control",dict(name=name,value=value)).ok,name
        assert post("/control",dict(name="shutdown",value="wrong")).status_code==400
        assert post("/control",dict(name="shell")).status_code==400
        headers["Origin"]="https://invalid.example"
        assert post("/control",dict(name="status")).status_code==403
        server.shutdown()
        print("PASS remote UI, pairing, auth, origin, timer/cancel, shutdown guard, command restrictions, QR")
