import os
import requests

def github_status(repository):
    token = os.environ["XILON_GITHUB_TOKEN"]
    allowed = set(os.environ.get("XILON_REPOSITORIES", "").split(","))
    if repository not in allowed or repository.count("/") != 1:
        raise ValueError("Repository neautorizat")
    response = requests.get("https://api.github.com/repos/" + repository + "/actions/runs", headers={"Authorization": "Bearer " + token, "Accept": "application/vnd.github+json"}, params={"per_page": 5}, timeout=20)
    response.raise_for_status()
    return [{k: r.get(k) for k in ("name","status","conclusion","html_url")} for r in response.json()["workflow_runs"]]

def gmail_incidents():
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    import json
    credentials = Credentials.from_authorized_user_info(json.loads(os.environ["XILON_GMAIL_CREDENTIALS"]), ["https://www.googleapis.com/auth/gmail.readonly"])
    service = build("gmail", "v1", credentials=credentials, cache_discovery=False)
    items = service.users().messages().list(userId="me", q='subject:"Action Required" subject:"Google Play Policies"', maxResults=30).execute()
    results = []
    for item in items.get("messages", []):
        msg = service.users().messages().get(userId="me", id=item["id"], format="metadata", metadataHeaders=["Subject","From","Date"]).execute()
        results.append({"id": item["id"], "headers": msg["payload"]["headers"], "snippet": msg.get("snippet","")})
    return {"messages": results, "more": bool(items.get("nextPageToken"))}
