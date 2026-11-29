def classify_notice(subject, body):
    """Clasificare deterministă a textului, fără a confirma autenticitatea."""
    text = (subject + "\n" + body).casefold()
    rules = [
        ("subscription_currency", ("currency differences", "subscriptions policy"), "Verifică formattedPrice din Google Play Billing și elimină prețurile hardcodate."),
        ("listing_mismatch", ("app store listing mismatch", "installed icon or name differs"), "Compară launcher icon și app label cu toate listările."),
        ("missing_sources", ("insufficient sources provided",), "Inventariază sursele reale și actualizează descrierea și disclaimerul."),
        ("privacy", ("invalid privacy policy", "missing data handling information"), "Auditează colectarea, utilizarea, partajarea și securitatea datelor."),
        ("sdk", ("as outdated", "new sdk issues"), "Identifică dependența și verifică versiunea compatibilă.")
    ]
    matches = [{"category": category, "recommendation": advice} for category, terms, advice in rules if any(term in text for term in terms)]
    return {"matches": matches, "verified": False, "requires_console_check": True}
