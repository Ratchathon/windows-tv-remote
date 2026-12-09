"""Persistent, isolated Edge window for the YouTube remote."""
from pathlib import Path
from playwright.sync_api import sync_playwright
from modes import DATA

SCRIPT=Path(__file__).parent/"youtube/navigation.js"
PROFILE=DATA/"YouTube"
URL="https://www.youtube.com/"

def run():
    with sync_playwright() as driver:
        context=driver.chromium.launch_persistent_context(
            str(PROFILE),channel="msedge",headless=False,no_viewport=True,
            args=["--start-fullscreen"],
            ignore_default_args=["--enable-automation","--mute-audio"],
        )
        context.add_init_script(path=SCRIPT)
        page=context.pages[0] if context.pages else context.new_page()
        page.goto(URL,wait_until="commit",timeout=60000)
        while context.pages:
            try:
                context.pages[0].wait_for_timeout(800)
            except Exception:
                if not context.pages: break
                raise

if __name__=="__main__":
    run()
