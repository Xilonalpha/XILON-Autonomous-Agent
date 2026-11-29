"""Conservative Romanian natural-language routing for read-only operations."""
import re
import unicodedata

def normalize(text):
    return "".join(c for c in unicodedata.normalize("NFKD",text.casefold()) if not unicodedata.combining(c))

def resolve_command(text):
    value=" ".join(normalize(text).split()).rstrip("?! .")
    aliases={
        "verifica starea agentului":"/dashboard",
        "verifica motoarele":"/engine-health",
        "ce aplicatii au fost respinse":"/triage",
        "verifica contul google play":"/play-account",
        "verifica portofoliul google play":"/play-portfolio",
        "arata calendarul publicarilor":"/social-calendar",
        "verifica operatiunile incerte":"/reconciliation",
        "verifica configurarea":"/readiness",
    }
    if value in aliases:
        return aliases[value]
    for pattern,command in (
        (r"verifica (?:remedierea|fluxul) ([a-f0-9]{32})","/remediate-status"),
        (r"verifica compilarea ([a-f0-9]{32})","/pipeline-status"),
        (r"analizeaza campania ([a-f0-9]{32})","/campaign-insights"),
        (r"verifica publicarea ([a-f0-9]{32})","/publish-status"),
    ):
        match=re.fullmatch(pattern,value)
        if match:
            return command+" "+match.group(1)
    return None
