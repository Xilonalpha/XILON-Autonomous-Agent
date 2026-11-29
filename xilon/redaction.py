"""Best-effort secret filtering for diagnostics, not a DLP guarantee."""
import os
import re

def redact(text):
    for name,value in os.environ.items():
        if re.search(r"(TOKEN|SECRET|PASSWORD|API_KEY|CREDENTIALS)",name,re.I) and len(value)>=8:
            text=text.replace(value,"[REDACTED]")
    text=re.sub(r"(?i)\bBearer\s+[^\s,;\"']+","Bearer [REDACTED]",text)
    text=re.sub(r"(?i)([\"']?(?:authorization|api[_-]?key|password|token|secret)[\"']?\s*[:=]\s*)(?:\"[^\"\n]*\"|'[^'\n]*'|[^\s,;]+)",r"\1[REDACTED]",text)
    text=re.sub(r"\b(?:gh[pousr]_[A-Za-z0-9_]+|github_pat_[A-Za-z0-9_]+|AIza[A-Za-z0-9_-]{35})\b","[REDACTED]",text)
    text=re.sub(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----","[REDACTED]",text)
    return text
