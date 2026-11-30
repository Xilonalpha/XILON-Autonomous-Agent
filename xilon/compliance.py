import re
from datetime import date

# Rules identify leads, not confirmed violations or legal declarations.
RULES = (
    ("subscription_currency", ("currency differences",), "android_billing", "Compară formattedPrice și moneda ofertei selectate cu checkout; testează localizarea."),
    ("subscription_general", ("violation of subscriptions policy",), "android_billing", "Verifică oferta, perioada, prețul și condițiile abonamentului."),
    ("listing_mismatch", ("app store listing mismatch", "installed icon or name differs"), "store_and_android", "Compară pictograma și numele instalat cu toate listările."),
    ("missing_sources", ("insufficient sources provided",), "store_and_sources", "Inventariază sursele efectiv utilizate, linkurile oficiale și disclaimerul."),
    ("privacy_link", ("privacy policy link is indirect",), "privacy_website_and_console", "Verifică URL-ul direct către textul politicii."),
    ("privacy", ("invalid privacy policy", "missing data handling information"), "privacy_audit", "Auditează practicile reale de colectare, partajare și securitate."),
    ("sdk", ("as outdated", "new sdk issues"), "android_dependencies", "Identifică SDK-ul și verifică versiunea compatibilă."),
    ("trader_status", ("dichiara il tuo stato di commerciante", "declare your trader status"), "account_console", "Verifică declarația contului și a aplicațiilor; titularul decide statutul real."),
    ("developer_verification", ("registra le tue app e le chiavi di firma", "register your apps and signing keys"), "account_console", "Verifică înregistrarea pachetelor și cheilor de semnare."),
)
MONTHS = {"gennaio":1,"febbraio":2,"marzo":3,"aprile":4,"maggio":5,"giugno":6,"luglio":7,"agosto":8,"settembre":9,"ottobre":10,"novembre":11,"dicembre":12,
          "january":1,"february":2,"march":3,"april":4,"may":5,"june":6,"july":7,"august":8,"september":9,"october":10,"november":11,"december":12}

def deadline_candidates(text):
    dates = set()
    for match in re.finditer(r"\b(\d{1,2})[°º]?\s+("+"|".join(MONTHS)+r")\s+(\d{4})\b", text):
        try:
            dates.add(date(int(match[3]), MONTHS[match[2]], int(match[1])).isoformat())
        except ValueError:
            pass
    return sorted(dates)

def sdk_requirement_candidates(text):
    """Extract explicit minimum-version leads, never authorize changes."""
    patterns = {
        "targetSdk": r"\b(?:target api level|target sdk(?: version)?)\s*(?:of\s+)?(?:at least\s+|minimum\s+)([1-9][0-9]{0,2})\b",
        "billing": r"\b(?:google play billing library|play billing library)\s+(?:version\s+)?([0-9]+\.[0-9]+\.[0-9]+)\s+or higher\b",
    }
    result=[]
    for kind,pattern in patterns.items():
        for match in re.finditer(pattern,text,re.I):
            item={"kind":kind,"version":match[1],"verified":False,"source":"notice_text"}
            if item not in result:
                result.append(item)
    return result[:20]

def classify_notice(subject, body):
    """Clasificare deterministă; mesajul nu autorizează modificări."""
    text = (subject + "\n" + body).casefold()
    # Avoid matching generic policy explanations appended to rejection notices.
    primary = re.split(r"\babout the\b|\bsubmit an appeal\b", text, maxsplit=1)[0]
    matches = [{"category":category,"recommendation":advice,"destination":destination}
               for category,terms,destination,advice in RULES
               if any(term in primary for term in terms)]
    categories = {m["category"] for m in matches}
    if "subscription_currency" in categories:
        matches = [m for m in matches if m["category"] != "subscription_general"]
    account = any(m["destination"] == "account_console" for m in matches)
    versions = sorted({int(v) for v in re.findall(r"version code\s+(\d{1,10})\b",primary)})
    return {"matches":matches,"verified":False,"requires_console_check":True,
            "scope":"account" if account else "application" if matches else "unknown",
            "priority":"critical_review" if account else "review",
            "deadline_candidates":deadline_candidates(primary) if account else [],
            "version_codes":versions,
            "sdk_requirement_candidates":sdk_requirement_candidates(primary),
            "release_authorized":False,
            "requires_owner_declaration": "trader_status" in categories}
