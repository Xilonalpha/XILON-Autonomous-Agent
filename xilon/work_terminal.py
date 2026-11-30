"""Typed terminal tools, without arbitrary shell execution."""
import os
import shutil
import subprocess
from pathlib import Path
from xilon.work_session import private_directory

def workspace():
    root=private_directory()/"workspace"
    root.mkdir(mode=0o700,exist_ok=True)
    if root.is_symlink() or not root.is_dir() or root.stat().st_uid!=os.getuid() or root.stat().st_mode & 0o077:
        raise ValueError("Spațiu de lucru nesigur")
    return root

def execute(action):
    if os.getenv("XILON_WORK_TERMINAL")!="1":
        raise ValueError("Terminal dezactivat")
    if action=="list":
        root=workspace()
        return {"entries":[{"name":p.name,"directory":p.is_dir()} for p in sorted(root.iterdir())[:100] if not p.is_symlink()]}
    commands={"system":["uname","-sm"],"disk":["df","-Pk","."],"git_version":["git","--version"],"python_version":["python3","--version"]}
    if action not in commands:
        raise ValueError("Acțiune necunoscută")
    args=commands[action]
    executable=shutil.which(args[0],path="/usr/bin:/bin")
    if not executable:
        return {"state":"dependency_missing","tool":args[0]}
    result=subprocess.run([executable,*args[1:]],cwd=workspace(),env={"PATH":"/usr/bin:/bin","LANG":"C"},capture_output=True,text=True,timeout=10,check=False)
    return {"exit_code":result.returncode,"output":result.stdout[:4000],"error":result.stderr[:1000]}
