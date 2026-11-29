"""Render a short silent promotional video from a local campaign graphic."""
import os
import re
import shutil
import subprocess
import tempfile
import hashlib
from pathlib import Path
from xilon.marketing import get

def render(store,key):
    if not re.fullmatch(r"[a-f0-9]{32}",key):
        raise ValueError("ID invalid")
    get(store,key)
    root=Path(os.environ["XILON_MEDIA_DIR"]).resolve(strict=True)
    source=(root/(key+".png")).resolve(strict=True)
    if source.parent!=root or not source.is_file() or source.stat().st_size>16*1024*1024:
        raise ValueError("Imagine invalidă")
    from PIL import Image
    with Image.open(source) as image:
        if image.format!="PNG" or image.size!=(1080,1080):
            raise ValueError("Format imagine invalid")
        image.verify()
    ffmpeg=shutil.which("ffmpeg")
    if not ffmpeg:
        raise ValueError("FFmpeg lipsește")
    target=root/(key+".mp4")
    with tempfile.TemporaryDirectory(dir=root) as directory:
        staged=Path(directory)/"video.mp4"
        subprocess.run([ffmpeg,"-nostdin","-v","error","-loop","1","-i",str(source),
            "-vf","scale=720:720,pad=720:1280:0:280:color=0x101b32,fade=t=in:st=0:d=0.5,fade=t=out:st=7.5:d=0.5",
            "-t","8","-r","24","-c:v","libx264","-threads","2","-pix_fmt","yuv420p","-movflags","+faststart","-an",str(staged)],
            check=True,timeout=180,capture_output=True)
        if not 0<staged.stat().st_size<=32*1024*1024:
            raise ValueError("Dimensiune video invalidă")
        os.link(staged,target)
    return {"campaign":key,"filename":target.name,"sha256":hashlib.sha256(target.read_bytes()).hexdigest(),
            "duration_seconds":8,"width":720,"height":1280,"audio":False,"published":False}
