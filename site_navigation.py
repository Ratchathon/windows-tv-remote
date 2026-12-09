"""Directional remote navigation through the active site's accessibility tree."""
from urllib.parse import urlsplit
import uiautomation as ui
import time
import comtypes.gen.UIAutomationClient as automation
import tv_window
from keyboard_input import browser

SUPPORTED={"netflix.com","primevideo.com","disneyplus.com","hbomax.com","max.com","open.spotify.com"}
DIRECTIONS={"left":(-1,0),"right":(1,0),"up":(0,-1),"down":(0,1)}
selection=None

def play_after_open(root, api, previous_url):
    """Start a title when its details page offers a clear Play action."""
    end=time.monotonic()+4.5
    while time.monotonic()<end:
        documents=root.Element.FindAll(4,api.CreatePropertyCondition(30003,50030))
        for i in range(documents.Length):
            page=ui.Control.CreateControlFromElement(documents.GetElement(i))
            legacy=page.GetLegacyIAccessiblePattern()
            url=legacy.Value if legacy else ""
            if not url or url==previous_url: continue
            path=urlsplit(url).path.lower()
            if "/watch" in path or "/player" in path: return
            buttons=page.Element.FindAll(4,api.CreatePropertyCondition(30003,50000))
            for j in range(buttons.Length):
                button=ui.Control.CreateControlFromElement(buttons.GetElement(j))
                if button.Name.strip().lower() not in ("play","resume","watch now","เล่น","เล่นต่อ"): continue
                rect=button.BoundingRectangle
                bounds=page.BoundingRectangle
                if not button.IsEnabled or not (bounds.left<rect.xcenter()<bounds.right and bounds.top<rect.ycenter()<bounds.bottom): continue
                action=button.GetInvokePattern()
                if action: action.Invoke()
                else: button.GetLegacyIAccessiblePattern().DoDefaultAction()
                return
        time.sleep(.2)

def handle(direction, scrolled=False, row_y=None, edge_direction=0):
    global selection
    hwnd=tv_window.user.GetForegroundWindow()
    if not browser():
        selection=None
        return False
    with ui.UIAutomationInitializerInThread():
        root=ui.ControlFromHandle(hwnd)
        api=ui.uiautomation._AutomationClient.instance().IUIAutomation
        condition=api.CreatePropertyCondition(30003,50030)
        documents=root.Element.FindAll(4,condition)
        for _ in range(8):
            if documents.Length: break
            time.sleep(.2)
            documents=root.Element.FindAll(4,condition)
        document=None
        site_host=None
        for i in range(documents.Length):
            item=ui.Control.CreateControlFromElement(documents.GetElement(i))
            legacy=item.GetLegacyIAccessiblePattern()
            host=urlsplit(legacy.Value or "").hostname if legacy else None
            if host and any(host==domain or host.endswith("."+domain) for domain in SUPPORTED):
                document=item
                site_host=host
                break
        if not document:
            selection=None
            return False
        focused=ui.GetFocusedControl()
        if focused and focused.ControlTypeName in ("EditControl","ComboBoxControl") and focused.ClassName!="OmniboxViewViews":
            return False
        bounds=document.BoundingRectangle
        nodes=[]
        for control_type in (50005,50000):
            items=document.Element.FindAll(4,api.CreatePropertyCondition(30003,control_type))
            for i in range(min(items.Length,800)):
                node=ui.Control.CreateControlFromElement(items.GetElement(i))
                rect=node.BoundingRectangle
                x,y=rect.xcenter(),rect.ycenter()
                if rect.width()<28 or rect.height()<20 or rect.width()>bounds.width()*.95: continue
                if not node.IsEnabled or not node.Name.strip(): continue
                key=tuple(node.Element.GetRuntimeId())
                nodes.append((key,node,x,y))
        if not nodes:
            selection=None
            return False
        prior=next((item for item in nodes if selection and selection[0]==hwnd and item[0]==selection[1]),None)
        if site_host.endswith(("netflix.com", "primevideo.com", "hbomax.com", "max.com")):
            posters=[]
            seen=set()
            for item in nodes:
                rect=item[1].BoundingRectangle
                if not (160<=rect.width()<bounds.width()*.55 and 85<=rect.height()<450 and rect.width()/rect.height()>=1.2):
                    continue
                position=(round(item[2]/15),round(item[3]/15))
                if position in seen: continue
                seen.add(position)
                posters.append(item)
            current=next((item for item in posters if prior and item[0]==prior[0]),None)
            if posters and (current or direction!="ok"):
                if direction=="ok":
                    page_info=document.GetLegacyIAccessiblePattern()
                    previous_url=page_info.Value if page_info else ""
                    action=current[1].GetInvokePattern()
                    if action: action.Invoke()
                    else: current[1].GetLegacyIAccessiblePattern().DoDefaultAction()
                    selection=None
                    if site_host.endswith(("netflix.com", "primevideo.com")):
                        play_after_open(root,api,previous_url)
                    return True
                if not current:
                    visible=[item for item in posters if bounds.left<=item[2]<=bounds.right and bounds.top<=item[3]<=bounds.bottom]
                    same_row=[item for item in visible if row_y is not None and abs(item[3]-row_y)<55]
                    if same_row:
                        choice=max(same_row,key=lambda item:item[2]*edge_direction)
                    else:
                        choice=min(visible or posters,key=lambda item:(item[3],item[2]))
                else:
                    dx,dy=DIRECTIONS[direction]
                    if dy:
                        rows=[item for item in posters if (item[3]-current[3])*dy>max(50,current[1].BoundingRectangle.height()*.5)]
                        if not rows: return True
                        row=min((item[3]-current[3])*dy for item in rows)
                        peers=[item for item in rows if abs((item[3]-current[3])*dy-row)<55]
                        choice=min(peers,key=lambda item:abs(item[2]-current[2]))
                    else:
                        peers=[item for item in posters if abs(item[3]-current[3])<55 and (item[2]-current[2])*dx>30]
                        if not peers:
                            arrows=[item for item in nodes if item[1].ControlTypeName=="ButtonControl"
                                    and abs(item[3]-current[3])<130
                                    and ((dx>0 and bounds.right-150<item[2]<bounds.right)
                                         or (dx<0 and bounds.left<item[2]<bounds.left+150))
                                    and any(word in item[1].Name.lower() for word in ("next","previous","scroll right","scroll left","ถัดไป","ก่อนหน้า"))]
                            if arrows and not scrolled:
                                action=arrows[0][1].GetInvokePattern()
                                if action: action.Invoke()
                                else: arrows[0][1].GetLegacyIAccessiblePattern().DoDefaultAction()
                                time.sleep(.5)
                                return handle(direction,True,current[3],dx)
                            return True
                        choice=min(peers,key=lambda item:(item[2]-current[2])*dx)
                # Scroll even a partially clipped card and let the carousel settle.
                node=choice[1]
                node.SetFocus()
                scroll=node.Element.GetCurrentPattern(10017)
                if scroll:
                    scroll.QueryInterface(automation.IUIAutomationScrollItemPattern).ScrollIntoView()
                previous=None
                for _ in range(12):
                    rect=node.BoundingRectangle
                    position=(round(rect.left),round(rect.top),round(rect.right),round(rect.bottom))
                    if position==previous: break
                    previous=position
                    time.sleep(.05)
                rect=node.BoundingRectangle
                # Keep the whole selected card away from viewport edges and fixed headers.
                if rect.bottom>bounds.bottom-24 or rect.top<bounds.top+85:
                    tv_window.user.SetCursorPos(round(bounds.xcenter()),round(bounds.ycenter()))
                    delta=-240 if rect.bottom>bounds.bottom-24 else 240
                    for _ in range(4):
                        tv_window.user.mouse_event(2048,0,0,delta,0)
                        time.sleep(.12)
                        rect=node.BoundingRectangle
                        if rect.top>=bounds.top+85 and rect.bottom<=bounds.bottom-24: break
                tv_window.user.SetCursorPos(round(rect.xcenter()),round(rect.ycenter()))
                selection=(hwnd,choice[0])
                return True
        nodes=[item for item in nodes if bounds.left<=item[2]<=bounds.right]
        visible_posters=[item for item in nodes if bounds.top<=item[3]<=bounds.bottom
                         and 160<=item[1].BoundingRectangle.width()<bounds.width()*.55
                         and item[1].BoundingRectangle.height()>=85]
        if site_host and site_host.endswith("netflix.com") and direction=="down" and not prior and not visible_posters and not scrolled:
            tv_window.user.mouse_event(2048,0,0,-720,0)
            time.sleep(.25)
            return handle(direction,True)
        if direction=="ok":
            if not prior: return False
            action=prior[1].GetInvokePattern()
            if action: action.Invoke()
            else:
                x,y=round(prior[2]),round(prior[3])
                tv_window.user.SetCursorPos(x,y)
                tv_window.user.mouse_event(2,0,0,0,0)
                tv_window.user.mouse_event(4,0,0,0,0)
            selection=None
            return True
        if not prior:
            visible=[item for item in nodes if bounds.top<=item[3]<=bounds.bottom]
            choice=min(visible_posters or visible or nodes,key=lambda item:(item[3],item[2]))
        else:
            dx,dy=DIRECTIONS[direction]
            options=[]
            for item in nodes:
                along=(item[2]-prior[2])*dx+(item[3]-prior[3])*dy
                cross=abs((item[2]-prior[2])*dy-(item[3]-prior[3])*dx)
                if along>12 and cross<max(along,80): options.append((along+cross*4,item))
            if not options: return False
            choice=min(options,key=lambda pair:pair[0])[1]
        tv_window.user.SetCursorPos(round(choice[2]),round(choice[3]))
        choice[1].SetFocus()
        selection=(hwnd,choice[0])
        return True
