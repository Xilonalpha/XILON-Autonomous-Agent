import os
import json
import time
import requests
from xilon.core import Store
from xilon.integrations import github_status, gmail_incidents

def route(command, store):
    from google import genai
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    response = client.models.generate_content(model=os.environ.get("XILON_MODEL","gemini-2.5-flash"), contents="Clasifică cererea utilizatorului în JSON cu action și repository. Acțiuni permise: status, gmail, github, unsupported. Nu executa alte acțiuni. Cerere: " + command, config={"response_mime_type":"application/json"})
    plan = json.loads(response.text)
    action = plan.get("action")
    if action == "status":
        return store.status()
    if action == "gmail":
        return gmail_incidents()
    if action == "github":
        return github_status(plan.get("repository",""))
    return {"status":"unsupported","message":"Acțiunea nu este implementată sau autorizată."}

def telegram(method, **payload):
    response = requests.post("https://api.telegram.org/bot" + os.environ["TELEGRAM_BOT_TOKEN"] + "/" + method, json=payload, timeout=40)
    if not response.ok:
        raise RuntimeError("Telegram HTTP " + str(response.status_code))
    data = response.json()
    if not data.get("ok"):
        raise RuntimeError("Telegram API failure")
    return data["result"]

def main():
    store = Store(os.environ.get("XILON_DB","xilon.sqlite"))
    store.recover()
    owner = int(os.environ["TELEGRAM_CHAT_ID"])
    offset = 0
    while True:
        try:
            updates = telegram("getUpdates", offset=offset, timeout=20, allowed_updates=["message"])
            for update in updates:
                msg = update.get("message", {})
                if msg.get("chat", {}).get("id") == owner and msg.get("from", {}).get("id") == owner and msg.get("text"):
                    store.enqueue(msg["text"], str(update["update_id"]))
                offset = update["update_id"] + 1
            job = store.claim()
            if job:
                try:
                    result = route(job["command"], store)
                    store.finish(job["id"], result)
                except Exception as exc:
                    result = {"error": type(exc).__name__}
                    store.finish(job["id"], result, failed=True)
                telegram("sendMessage", chat_id=owner, text=json.dumps(result, ensure_ascii=False)[:3900])
        except Exception as exc:
            print(type(exc).__name__, flush=True)
            time.sleep(5)

if __name__ == "__main__":
    main()
