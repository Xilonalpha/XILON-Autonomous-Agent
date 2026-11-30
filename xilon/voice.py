"""Transcribe owner-authorized Telegram voice notes; audio is sent to Groq."""
import os
import re
import requests

MAX_BYTES=8*1024*1024

def transcribe(voice,telegram):
    if not 0 < int(voice.get("duration",0)) <= 120:
        raise ValueError("Durată audio invalidă")
    if not 0 < int(voice.get("file_size",0)) <= MAX_BYTES:
        raise ValueError("Dimensiune audio invalidă")
    key=os.environ["GROQ_API_KEY"]
    token=os.environ["TELEGRAM_BOT_TOKEN"]
    meta=telegram("getFile",file_id=voice["file_id"])
    path=meta["file_path"]
    if not re.fullmatch(r"voice/[A-Za-z0-9_.-]+",path) or ".." in path:
        raise ValueError("Cale audio invalidă")
    audio=bytearray()
    with requests.get("https://api.telegram.org/file/bot"+token+"/"+path,
                      stream=True,timeout=(10,30),allow_redirects=False) as response:
        if response.status_code!=200:
            raise RuntimeError("Audio indisponibil")
        for chunk in response.iter_content(65536):
            audio.extend(chunk)
            if len(audio)>MAX_BYTES:
                raise ValueError("Audio prea mare")
    if not audio:
        raise ValueError("Audio gol")
    response=requests.post("https://api.groq.com/openai/v1/audio/transcriptions",
        headers={"Authorization":"Bearer "+key},
        files={"file":("voice.ogg",bytes(audio),"audio/ogg")},
        data={"model":os.getenv("XILON_ASR_MODEL","whisper-large-v3-turbo"),"language":"ro","temperature":"0"},
        timeout=(10,60),allow_redirects=False)
    if response.status_code!=200:
        raise RuntimeError("Transcriere indisponibilă")
    text=response.json()["text"].strip()
    if not text or len(text)>4000:
        raise ValueError("Transcriere invalidă")
    return text
