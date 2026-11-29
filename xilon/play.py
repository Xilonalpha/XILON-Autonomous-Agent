import os
import json
import re

def package_allowed(package):
    allowed = set(os.environ.get("XILON_PACKAGES", "").split(","))
    if not isinstance(package, str) or package not in allowed or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)+", package):
        raise ValueError("Pachet neautorizat")
    return package

def play_subscriptions(package):
    from google.oauth2 import service_account
    from googleapiclient.discovery import build
    package_allowed(package)
    credentials = service_account.Credentials.from_service_account_info(
        json.loads(os.environ["XILON_PLAY_CREDENTIALS"]),
        scopes=["https://www.googleapis.com/auth/androidpublisher"])
    service = build("androidpublisher", "v3", credentials=credentials, cache_discovery=False)
    result = service.monetization().subscriptions().list(packageName=package, pageSize=100).execute()
    return {"subscriptions": [{"productId": item["productId"], "basePlans": [{"basePlanId": p["basePlanId"], "state": p.get("state")} for p in item.get("basePlans", [])]} for item in result.get("subscriptions", [])], "more": bool(result.get("nextPageToken"))}
