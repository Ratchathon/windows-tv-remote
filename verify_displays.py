import time
import modes
old=modes.screens()
assert len(old)==3
try:
    for i in range(5):
        modes.tv()
        assert set(modes.screens())=={modes.TV}
        if i==0:
            for _ in range(100):
                if not modes.ACTIVE.exists(): break
                time.sleep(.5)
            assert not modes.ACTIVE.exists(),"Watchdog failed"
        else:
            modes.FLAG.touch()
            modes.restore()
        assert modes.screens()==old
        print(i+1,"PASS",flush=True)
        time.sleep(.6)
finally:
    modes.restore()
