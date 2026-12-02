"""Optional isolated virtual display for Chromium; no remote desktop listener."""
import os
import shutil
import subprocess
import tempfile
import time
from contextlib import contextmanager

def status():
    browser_installed=False
    playwright_available=False
    try:
        from playwright.sync_api import sync_playwright
        playwright_available=True
        with sync_playwright() as pw:
            browser_installed=os.path.isfile(pw.chromium.executable_path) and os.access(pw.chromium.executable_path,os.X_OK)
    except Exception:
        pass
    return {"playwright_available":playwright_available,"chromium_executable_present":browser_installed,"browser_launch_verified":False,"xvfb":bool(shutil.which("Xvfb")),"xauth":bool(shutil.which("xauth")),
            "display_configured":bool(os.getenv("DISPLAY")),
            "graphical_mode":os.getenv("XILON_WORK_GRAPHICAL")=="1",
            "remote_desktop":False}

@contextmanager
def browser_options():
    if os.getenv("XILON_WORK_GRAPHICAL")!="1":
        yield {"headless":True}
        return
    if not shutil.which("Xvfb") or not shutil.which("xauth"):
        raise RuntimeError("Instalează Xvfb și xauth")
    with tempfile.TemporaryDirectory(prefix="xilon-display-") as root:
        auth=os.path.join(root,"authority")
        fd=os.open(auth,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
        os.close(fd)
        import secrets
        display=":"+str(100+secrets.randbelow(900))
        subprocess.run(["xauth","-f",auth,"add",display,"MIT-MAGIC-COOKIE-1",secrets.token_hex(16)],
                       check=True,timeout=5,capture_output=True)
        proc=subprocess.Popen(["Xvfb",display,"-screen","0","1280x800x24","-nolisten","tcp","-auth",auth],
                              stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            time.sleep(1)
            if proc.poll() is not None:
                raise RuntimeError("Xvfb nu a pornit")
            yield {"headless":False,"env":{**os.environ,"DISPLAY":display,"XAUTHORITY":auth}}
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()


def smoke_test():
    """Verify local browser interaction without network or account credentials."""
    from playwright.sync_api import sync_playwright
    with browser_options() as options, sync_playwright() as pw:
        browser=pw.chromium.launch(timeout=15000,**options)
        try:
            context=browser.new_context(offline=True,service_workers="block")
            try:
                page=context.new_page()
                page.set_default_timeout(5000)
                page.set_content('<input aria-label="Test"><button onclick="document.title=document.querySelector(\'input\').value">OK</button>')
                page.get_by_label("Test").fill("XILON")
                page.get_by_role("button",name="OK").click()
                if page.title()!="XILON":
                    raise RuntimeError("Browser interaction verification failed")
                return {"browser_launch_verified":True,"local_interaction_verified":True,"external_connections_verified":False}
            finally:
                context.close()
        finally:
            browser.close()

if __name__=="__main__":
    import json
    print(json.dumps(smoke_test()))
