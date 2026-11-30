"""Interactive exploration; no submit, credentials, or unrestricted coordinate clicks."""
import os

SELECTOR="input[type=search], [role=tab], button[type=button]"

def targets(page):
    return page.locator(SELECTOR+":visible").evaluate_all("""els => els.filter(e=>e.getClientRects().length && !e.disabled).slice(0,30).map(e=>({
        tag:e.tagName.toLowerCase(), type:e.getAttribute('type')||'', role:e.getAttribute('role')||'',
        label:(e.getAttribute('aria-label')||e.innerText||e.getAttribute('placeholder')||'').slice(0,100)
    }))""")

def interact(page,decision):
    if os.getenv("XILON_WORK_INTERACTIVE")!="1":
        raise ValueError("Interacțiuni dezactivate")
    kind=decision.get("action")
    index=decision.get("index")
    if type(index) is not int or not 0<=index<30:
        raise ValueError("Index invalid")
    items=page.locator("input[type=search]:visible:not(:disabled), [role=tab]:visible:not(:disabled), button[type=button]:visible:not(:disabled)")
    if index>=items.count():
        raise ValueError("Element absent")
    item=items.nth(index)
    meta=item.evaluate("""e=>({tag:e.tagName.toLowerCase(),type:e.getAttribute('type')||'',role:e.getAttribute('role')||'',label:(e.getAttribute('aria-label')||e.innerText||e.getAttribute('placeholder')||'').slice(0,100)})""")
    if meta!=decision.get("target"):
        raise ValueError("Element schimbat")
    if kind=="fill_search" and meta["tag"]=="input" and meta["type"]=="search":
        value=decision.get("text")
        if not isinstance(value,str) or not 1<=len(value)<=200 or any(ord(c)<32 for c in value):
            raise ValueError("Text invalid")
        item.fill(value,timeout=3000)
        return {"action":kind,"input_matches":item.input_value()==value}
    if kind=="select_tab" and meta["role"]=="tab":
        item.click(timeout=3000)
        return {"action":kind,"selected":item.get_attribute("aria-selected")=="true"}
    raise ValueError("Acțiune nepermisă")
