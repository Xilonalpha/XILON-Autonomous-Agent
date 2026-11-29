"""Compare the live worker database setting without exposing its environment."""
import os
import sys
from pathlib import Path

def verify(pid,expected,proc_root=Path("/proc")):
    if not isinstance(pid,int) or pid<=0:
        raise ValueError("Invalid worker PID")
    raw=Path(proc_root).joinpath(str(pid),"environ").read_bytes()
    matches=[item.split(b"=",1)[1] for item in raw.split(b"\0") if item.startswith(b"XILON_DB=")]
    if len(matches)>1:
        raise ValueError("Ambiguous live database setting")
    live=Path(os.fsdecode(matches[0])) if matches else Path("xilon.sqlite")
    if not live.is_absolute():
        live=Path(proc_root).joinpath(str(pid),"cwd",live)
    target=Path(expected)
    if not live.is_absolute() or not target.is_absolute() or not live.samefile(target):
        raise ValueError("Live database mismatch")

if __name__=="__main__":
    try:
        verify(int(sys.argv[1]),os.environ["XILON_DB"])
    except Exception:
        print("Live database verification failed; activation blocked.",file=sys.stderr)
        raise SystemExit(1)
    print("Live database identity verified.")
