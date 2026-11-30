"""Run manually on a trusted graphical desktop; never accepts credentials via CLI."""
import os
import sys
import json
from urllib.parse import urlsplit
from xilon.work_session import save_session, session_path

def main():
    if os.getenv("XILON_WORK_PERSIST_SESSION")!="1":
        raise RuntimeError("Activează XILON_WORK_PERSIST_SESSION")
    if not os.getenv("DISPLAY") and not os.getenv("WAYLAND_DISPLAY"):
        raise RuntimeError("Este necesar un desktop grafic accesibil proprietarului")
    if len(sys.argv)!=2:
        raise ValueError("Utilizare: python -m xilon.work_login NUME_SERVICIU")
    os.environ["XILON_WORK_PROFILE"]=sys.argv[1]
    session_path()
    services=json.loads(os.getenv("XILON_WORK_LOGIN_URLS","{}"))
    url=services.get(sys.argv[1])
    if not isinstance(url,str):
        raise ValueError("Serviciu neconfigurat")
    parsed=urlsplit(url)
    if parsed.scheme!="https" or not parsed.hostname or parsed.username or parsed.password or parsed.port not in (None,443):
        raise ValueError("URL invalid")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=False)
        try:
            context=browser.new_context(accept_downloads=False)
            page=context.new_page()
            page.goto(url,wait_until="domcontentloaded",timeout=30000)
            print("Autentifică-te direct în browser. Nu introduce parola în terminal.")
            if input("Pentru salvarea sesiunii tastează SALVEAZA: ").strip()=="SALVEAZA":
                save_session(context)
                print("Sesiune salvată local; autentificarea nu a fost verificată automat.")
        finally:
            browser.close()

if __name__=="__main__":
    main()
