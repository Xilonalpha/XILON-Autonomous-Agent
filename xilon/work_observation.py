"""Semantic DOM observation; no form submission or arbitrary script execution."""
import re

def observe(page):
    return page.locator("button, input, select, textarea, [role=button], [role=tab], details > summary").evaluate_all("""els => els.filter(e => e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden').slice(0,40).map(e => ({
        tag:e.tagName.toLowerCase(), role:e.getAttribute('role') || '',
        type:e.getAttribute('type') || '', label:(e.getAttribute('aria-label') || e.innerText || e.getAttribute('placeholder') || '').slice(0,120),
        disabled:!!e.disabled, expanded:e.getAttribute('aria-expanded')
    }))""")

def local_action(page,action):
    kind=action.get("action")
    if kind=="scroll":
        direction=action.get("direction")
        if direction not in ("up","down"):
            raise ValueError("Direcție invalidă")
        page.mouse.wheel(0,600 if direction=="down" else -600)
        return {"action":"scroll","direction":direction}
    if kind=="expand_details":
        index=action.get("index")
        items=page.locator("details:not([open]) > summary:visible")
        if type(index) is not int or not 0<=index<min(items.count(),20):
            raise ValueError("Element invalid")
        items.nth(index).click(timeout=3000)
        return {"action":"expand_details","index":index}
    raise ValueError("Acțiune locală nepermisă")
