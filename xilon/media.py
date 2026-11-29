import os
import re
import hashlib
import textwrap
from pathlib import Path
from xilon.marketing import get

def render(store,key):
    from PIL import Image,ImageDraw,ImageFont
    if not re.fullmatch(r"[a-f0-9]{32}",key):
        raise ValueError("ID invalid")
    campaign=get(store,key)
    root=Path(os.environ["XILON_MEDIA_DIR"]).resolve(strict=True)
    path=root/(key+".png")
    image=Image.new("RGB",(1080,1080),"#101b32")
    draw=ImageDraw.Draw(image)
    font_path=os.environ.get("XILON_MEDIA_FONT","DejaVuSans.ttf")
    heading=ImageFont.truetype(font_path,64)
    body=ImageFont.truetype(font_path,36)
    small=ImageFont.truetype(font_path,28)
    def block(value,font,y,max_lines):
        lines=[]
        for word in value.split():
            if lines and draw.textlength(lines[-1]+" "+word,font=font)<=920:
                lines[-1]+=" "+word
            else:
                lines.append(word)
        if len(lines)>max_lines or any(draw.textlength(line,font=font)>920 for line in lines):
            raise ValueError("Text prea lung pentru material")
        for line in lines:
            draw.text((80,y),line,font=font,fill="white")
            y+=font.size+18
        return y
    draw.rectangle((80,80,240,90),fill="#56d6c9")
    y=block(campaign["listing"]["title"],heading,160,3)
    block(campaign["listing"]["shortDescription"],body,y+60,6)
    draw.text((80,890),"Google Play",font=small,fill="#56d6c9")
    block(campaign["package"],small,940,2)
    with path.open("xb") as out:
        image.save(out,format="PNG")
    return {"campaign":key,"filename":path.name,"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"width":1080,"height":1080,"published":False,"type":"typographic_promotion"}
