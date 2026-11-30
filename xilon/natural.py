"""Conservative Romanian natural-language routing for read-only operations."""
import re
import unicodedata

def normalize(text):
    return "".join(c for c in unicodedata.normalize("NFKD",text.casefold()) if not unicodedata.combining(c))

def resolve_diagnostic(text):
    """Recognize explicit draft-only diagnostics before compound splitting."""
    value=" ".join(normalize(text).split()).rstrip("?! .")
    match=re.fullmatch(r"(?:analizeaza|diagnosticheaza) erorile proiectului ([a-z0-9_./-]+)(?:,? identifica fisierele responsabile si propune corectiile necesare fara sa modifici inca repository-ul)?",value)
    if not match:
        return None
    from xilon.context import resolve, projects
    name=match.group(1)
    repo=resolve(name)
    if not repo and name=="jarvis":
        matches=[p for p in projects() if p.casefold().endswith("-jarvis")]
        repo=matches[0] if len(matches)==1 else None
    return repo or ""

def resolve_command(text):
    value=" ".join(normalize(text).split()).rstrip("?! .")
    aliases={
        "verifica conectivitatea":"/connectivity",
        "verifica conexiunile externe":"/connectivity",
        "verifica starea agentului":"/dashboard",
        "verifica motoarele":"/engine-health",
        "ce aplicatii au fost respinse":"/triage",
        "verifica contul google play":"/play-account",
        "analizeaza problemele google play":"/play-priorities",
        "prioritizeaza erorile google play":"/play-priorities",
        "verifica portofoliul google play":"/play-portfolio",
        "arata calendarul publicarilor":"/social-calendar",
        "verifica operatiunile incerte":"/reconciliation",
        "verifica configurarea":"/readiness",
        "verifica securitatea":"/security-audit",
        "verifica integritatea bazei":"/database-check",
    }
    aliases.update({"auditeaza toate proiectele":"/project-audit","arata proiectele":"/projects","verifica incidentele":"/triage","arata coada de remedieri":"/remediation-queue","verifica starea ai":"/ai-status"})
    from xilon.context import resolve
    for pattern,command in (
        (r"verifica proiectul ([a-z0-9_./-]+)","/github"),
        (r"verifica erorile proiectului ([a-z0-9_./-]+)","/failures"),
        (r"auditeaza confidentialitatea proiectului ([a-z0-9_./-]+)","/privacy-audit"),
    ):
        match=re.fullmatch(pattern,value)
        if match:
            repo=resolve(match.group(1))
            return command+" "+repo if repo else None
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


def resolve_steps(text):
    """Resolve all clauses before executing any; never infer write authority."""
    if text.lstrip().startswith("/"):
        return None
    parts=re.split(r"\s+(?:si apoi|apoi|si)\s+|\s*;\s*",normalize(text))
    if len(parts)==1:
        return None
    if len(parts)>5:
        raise ValueError("Maximum cinci operațiuni")
    commands=[resolve_command(part) for part in parts]
    if all(command is None for command in commands):
        return None
    if any(command is None for command in commands):
        return []
    return list(dict.fromkeys(commands))
