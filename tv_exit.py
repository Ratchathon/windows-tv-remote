"""Mouse-accessible exit on the TV. The phone exit button is always available."""
import ctypes
from ctypes import wintypes as w
import threading
import time
import tkinter as tk
import tv_window

def run(home):
    root=tk.Tk()
    root.withdraw()
    root.overrideredirect(True)
    root.attributes("-topmost",True)
    root.configure(background="#263448")
    button=tk.Button(root,text="‹   Ryu TV",command=lambda:threading.Thread(target=tv_window.navigate,args=(home,home),daemon=True).start(),bg="#263448",fg="white",activebackground="#364a62",activeforeground="white",relief="flat",font=("Segoe UI",13),padx=15,pady=6)
    button.pack()
    last_window=None
    until=0
    def update():
        nonlocal last_window,until
        u=tv_window.user
        hwnd=u.GetForegroundWindow()
        owned=u.GetPropW(hwnd,tv_window.TAG)
        on_button=root.winfo_ismapped() and u.GetAncestor(root.winfo_id(),2)==hwnd
        if owned and not tv_window.has_title(hwnd,"Ryu TV"):
            box=w.RECT()
            point=w.POINT()
            u.GetWindowRect(hwnd,ctypes.byref(box))
            u.GetCursorPos(ctypes.byref(point))
            if hwnd!=last_window or (box.left<=point.x<box.left+165 and box.top<=point.y<box.top+65):
                until=time.monotonic()+3
            if time.monotonic()<until:
                if not root.winfo_ismapped():
                    root.deiconify()
                # Use absolute screen coordinates even on a left-hand monitor.
                u.SetWindowPos(u.GetAncestor(root.winfo_id(),2),-1,box.left+12,box.top+12,0,0,0x11)
            else: root.withdraw()
            last_window=hwnd
        elif not on_button:
            root.withdraw()
            last_window=None
        root.after(250,update)
    update()
    root.mainloop()
