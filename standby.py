"""Start the interactive agent quietly once the user's network is ready."""
from pathlib import Path
import os
import subprocess
import sys
import time
from urllib.request import urlopen

ROOT=Path(__file__).resolve().parent
PYTHON=Path(sys.executable).with_name('python.exe')
DATA=Path(os.environ['LOCALAPPDATA'])/'RyuTV'

def ready():
    try:
        with urlopen('http://127.0.0.1:8765/',timeout=2) as response:
            return b'<title>Ryu TV</title>' in response.read(8192)
    except Exception:
        return False

def main():
    DATA.mkdir(exist_ok=True)
    if ready(): return
    with (DATA/'startup.log').open('a',encoding='utf-8') as output:
        for attempt in range(18):
            if ready(): return
            process=subprocess.Popen([str(PYTHON),str(ROOT/'agent.py'),'--standby'],cwd=ROOT,
                stdout=output,stderr=output,creationflags=subprocess.CREATE_NO_WINDOW)
            for _ in range(10):
                if ready(): return
                if process.poll() is not None: break
                time.sleep(1)
            if process.poll() is None:
                # A live agent owns its startup. Avoid creating another instance.
                return
            time.sleep(10)
        output.write('Startup did not complete. Run Start-Ryu-TV.cmd to inspect the error.\n')

if __name__=='__main__':
    main()
