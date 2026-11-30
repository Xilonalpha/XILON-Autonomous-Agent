"""Local browser state; never transmit cookies or screenshots to an AI provider."""
import os
import stat
import re
import tempfile
from pathlib import Path

def private_directory():
    root=Path(os.getenv("XILON_WORK_STATE_DIR",str(Path.home()/".xilon-work"))).expanduser()
    root.mkdir(mode=0o700,parents=True,exist_ok=True)
    info=root.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid!=os.getuid() or info.st_mode & 0o077:
        raise ValueError("Directorul Work trebuie să fie privat (0700)")
    return root

def session_path():
    profile=os.getenv("XILON_WORK_PROFILE","default")
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,39}",profile):
        raise ValueError("Profil invalid")
    return private_directory()/("session-"+profile+".json" if profile!="default" else "session.json")

def context_options():
    options={"accept_downloads":False,"service_workers":"block","viewport":{"width":1280,"height":800}}
    if os.getenv("XILON_WORK_PERSIST_SESSION")=="1":
        path=session_path()
        if path.exists() or path.is_symlink():
            info=path.lstat()
            if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.getuid() or info.st_mode & 0o077:
                raise ValueError("Sesiune nesigură")
            options["storage_state"]=str(path)
    return options

def save_session(context):
    if os.getenv("XILON_WORK_PERSIST_SESSION")!="1":
        return
    root=private_directory()
    fd,name=tempfile.mkstemp(dir=root,prefix="session-")
    os.close(fd)
    try:
        context.storage_state(path=name)
        os.chmod(name,0o600)
        os.replace(name,session_path())
    finally:
        if os.path.exists(name):
            os.unlink(name)

def screenshot(page):
    if os.getenv("XILON_WORK_LOCAL_SCREENSHOT")!="1":
        return False
    root=private_directory()
    fd,name=tempfile.mkstemp(dir=root,suffix=".png")
    os.close(fd)
    try:
        page.screenshot(path=name,timeout=5000,full_page=False,animations="disabled",
                        mask=[page.locator("input,textarea,[contenteditable=true]")])
        os.chmod(name,0o600)
        os.replace(name,root/"latest.png")
    finally:
        if os.path.exists(name):
            os.unlink(name)
    return True
