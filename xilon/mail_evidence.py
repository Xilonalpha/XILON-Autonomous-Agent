import base64
import re
from html.parser import HTMLParser

LIMIT = 200000

class TextParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.hidden = 0
    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.hidden += 1
        if tag in ("p", "br", "div", "li", "tr"):
            self.parts.append("\n")
    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.hidden = max(0, self.hidden-1)
    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)

def extract(payload):
    plain, html, attachments = [], [], []
    stack = [payload]
    partial = False
    count = 0
    while stack and count < 200:
        part = stack.pop()
        count += 1
        stack.extend(reversed(part.get("parts", [])))
        body = part.get("body", {})
        mime = part.get("mimeType", "")
        if part.get("filename") or body.get("attachmentId"):
            attachments.append({"filename":part.get("filename","")[:200],
                                "mime":mime,"size":body.get("size",0),
                                "attachment_id":body.get("attachmentId")})
            if mime in ("text/plain","text/html") and not part.get("filename"):
                partial = True
            continue
        data = body.get("data","")
        if mime not in ("text/plain","text/html") or not data:
            continue
        if len(data)>LIMIT*2:
            partial = True
            continue
        try:
            value = base64.urlsafe_b64decode(data+"="*(-len(data)%4)).decode("utf-8",errors="replace")
        except (ValueError, UnicodeError):
            partial = True
            continue
        (plain if mime=="text/plain" else html).append(value)
    if plain:
        text = "\n".join(plain)
    else:
        parser = TextParser()
        parser.feed("\n".join(html))
        text = "".join(parser.parts)
    return {"body":text[:LIMIT],"attachments":attachments[:100],
            "partial":partial or bool(stack) or len(text)>LIMIT or len(attachments)>100}
