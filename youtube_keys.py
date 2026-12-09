"""Directional selection of YouTube video links in the owned Chrome window."""
from urllib.parse import urlsplit
import ctypes
import uiautomation as ui
import tv_window
from keyboard_input import browser

selection=None

def handle(direction):
    global selection
    hwnd=tv_window.user.GetForegroundWindow()
    if not browser():
        selection=None
        return False
    with ui.UIAutomationInitializerInThread():
        root=ui.ControlFromHandle(hwnd)
        api=ui.uiautomation._AutomationClient.instance().IUIAutomation
        documents=root.Element.FindAll(4,api.CreatePropertyCondition(30003,50030))
        document=None
        for i in range(documents.Length):
            candidate=ui.Control.CreateControlFromElement(documents.GetElement(i))
            legacy=candidate.GetLegacyIAccessiblePattern()
            url=urlsplit(legacy.Value or "") if legacy else None
            if url and url.hostname=="www.youtube.com":
                if url.path=="/watch" or url.path.startswith("/shorts/"): selection=None; return False
                document=candidate
                break
        if not document: return False
        focused=ui.GetFocusedControl()
        if focused and focused.ControlTypeName=="EditControl": return False
        links=document.Element.FindAll(4,api.CreatePropertyCondition(30003,50005))
        cards={}
        for i in range(links.Length):
            node=ui.Control.CreateControlFromElement(links.GetElement(i))
            if "lockupmetadataviewmodeltitle" not in node.ClassName.lower() and node.AutomationId not in ("video-title","video-title-link"): continue
            legacy=node.GetLegacyIAccessiblePattern()
            target=legacy.Value if legacy else ""
            rect=node.BoundingRectangle
            if target and rect.width()>0 and rect.height()>0: cards[target]=(node,rect.xcenter(),rect.ycenter())
        if not cards: return False
        old=selection[1] if selection and selection[0]==hwnd else None
        if direction=="ok":
            if old not in cards: return False
            cards[old][0].GetLegacyIAccessiblePattern().DoDefaultAction()
            selection=None
            return True
        if old not in cards:
            bounds=document.BoundingRectangle
            choice=next((k for k,(_,x,y) in cards.items() if bounds.left<x<bounds.right and bounds.top<y<bounds.bottom),next(iter(cards)))
        else:
            _,ox,oy=cards[old]
            dx,dy={"left":(-1,0),"right":(1,0),"up":(0,-1),"down":(0,1)}[direction]
            options=[]
            for k,(_,x,y) in cards.items():
                along=(x-ox)*dx+(y-oy)*dy
                side=abs((x-ox)*dy-(y-oy)*dx)
                if along>10 and side<along and (not dx or side<85): options.append((along+side*4,k))
            choice=min(options)[1] if options else old
        node=cards[choice][0]
        node.SetFocus()
        selection=(hwnd,choice)
        return True
