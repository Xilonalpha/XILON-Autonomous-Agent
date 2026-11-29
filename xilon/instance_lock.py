"""Linux process lock shared by workers using the same database."""
import os
import fcntl
from contextlib import contextmanager
from pathlib import Path

@contextmanager
def exclusive_worker(database):
    path=str(Path(database).resolve())+".worker.lock"
    fd=os.open(path,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    try:
        os.fchmod(fd,0o600)
        try:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError("Agent deja activ pentru această bază") from None
        yield
    finally:
        os.close(fd)
