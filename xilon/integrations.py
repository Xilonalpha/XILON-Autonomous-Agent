import os
import requests

def github_status(repository):
    token = os.environ["XILON_GITHUB_TOKEN"]
    allowed = set(os.environ.get("XILON_REPOSITORIES", "").split(","))
    if repository not in allowed or repository.count("/") != 1:
        raise ValueError("Repository neautorizat")
    response = requests.get("https://api.github.com/repos/" + repository + "/actions/runs", headers={"Authorization": "Bearer " + token, "Accept": "application/vnd.github+json"}, params={"per_page": 5}, timeout=20)
    response.raise_for_status()
    return [{k: r.get(k) for k in ("id","name","status","conclusion","html_url","head_sha","head_branch")} for r in response.json()["workflow_runs"]]

def gmail_incidents():
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from xilon.mail_evidence import extract
    import json
    credentials = Credentials.from_authorized_user_info(json.loads(os.environ["XILON_GMAIL_CREDENTIALS"]), ["https://www.googleapis.com/auth/gmail.readonly"])
    service = build("gmail", "v1", credentials=credentials, cache_discovery=False)
    query = 'newer_than:180d {subject:"Google Play Policies" subject:"App rejected" subject:"trader status" subject:"stato di commerciante" subject:"chiavi di firma" subject:"signing keys" subject:"SDK issues"}'
    results = []
    token = None
    for _ in range(4):
        args = {"userId":"me","q":query,"maxResults":25}
        if token:
            args["pageToken"] = token
        items = service.users().messages().list(**args).execute()
        for item in items.get("messages", []):
            msg = service.users().messages().get(userId="me", id=item["id"], format="full").execute()
            payload = msg["payload"]
            results.append({"id":item["id"],"headers":payload.get("headers",[]),
                            "snippet":msg.get("snippet",""),**extract(payload)})
        token = items.get("nextPageToken")
        if not token:
            break
    return {"messages":results,"more":bool(token)}

def github_inventory(repository):
    token = os.environ["XILON_GITHUB_TOKEN"]
    if repository not in set(os.environ.get("XILON_REPOSITORIES", "").split(",")):
        raise ValueError("Repository neautorizat")
    headers = {"Authorization": "Bearer " + token, "Accept": "application/vnd.github+json"}
    base = "https://api.github.com/repos/" + repository
    response = requests.get(base, headers=headers, timeout=20)
    response.raise_for_status()
    branch = response.json()["default_branch"]
    from urllib.parse import quote
    response = requests.get(base + "/git/trees/" + quote(branch, safe=""), headers=headers, params={"recursive": "1"}, timeout=30)
    response.raise_for_status()
    data = response.json()
    paths = [x["path"] for x in data["tree"] if x["type"] == "blob"]
    return {"repository": repository, "branch": branch, "file_count": len(paths), "truncated": data.get("truncated", False), "build_files": [p for p in paths if p.endswith((".gradle", ".gradle.kts", "AndroidManifest.xml", "gradle.properties", "libs.versions.toml"))][:100]}

def github_failed_jobs(repository):
    runs = github_status(repository)
    from xilon.developer import Developer
    from xilon.ci_logs import failed_log
    dev = Developer(repository)
    failures = [r for r in runs if r.get("conclusion") == "failure"]
    remaining = 3
    for run in failures:
        run["diagnostics"] = []
        try:
            data = dev.call("GET", f"/actions/runs/{run['id']}/jobs", params={"per_page":100})
            jobs = [j for j in data["jobs"] if j.get("conclusion") == "failure"]
            run["failed_job_count"] = len(jobs)
            run["jobs_truncated"] = data.get("total_count",0)>100
            for job in jobs:
                if remaining <= 0:
                    break
                remaining -= 1
                entry = {"job_id":job["id"], "name":job["name"], "failed_steps":[s["name"] for s in job.get("steps",[]) if s.get("conclusion")=="failure"]}
                try:
                    entry["log"] = failed_log(repository, job["id"])
                except Exception as exc:
                    entry["log_error"] = type(exc).__name__
                run["diagnostics"].append(entry)
            run["diagnostics_partial"] = len(run["diagnostics"]) < len(jobs) or run["jobs_truncated"]
        except Exception as exc:
            run["diagnostics_error"] = type(exc).__name__
    import re
    from xilon.batch_repair import allowed
    for run in failures:
        candidates = set()
        for entry in run["diagnostics"]:
            excerpt = entry.get("log", {}).get("excerpt", "")
            for match in re.finditer(r"(?:app/src/|src/)[A-Za-z0-9_./-]+\.(?:kt|java)\b", excerpt):
                candidate = match.group()
                if allowed(candidate):
                    candidates.add(candidate)
        from xilon.ci_report import evidence
        classes={t["class"] for entry in run["diagnostics"] for t in evidence(entry.get("log",{}).get("excerpt",""))["tests"]}
        if classes:
            try:
                tree=dev.call("GET","/git/trees/"+run["head_sha"],params={"recursive":"1"})
                for cls in classes:
                    suffix="/"+cls.replace(".","/")
                    matches=[x["path"] for x in tree["tree"] if x.get("type")=="blob" and allowed(x["path"]) and x["path"].endswith((suffix+".kt",suffix+".java"))]
                    if len(matches)==1:
                        candidates.add(matches[0])
                run["source_tree_partial"]=bool(tree.get("truncated"))
            except Exception as exc:
                run["source_tree_error"]=type(exc).__name__
        run["source_candidates"] = []
        run["source_candidates_partial"] = len(candidates)>5
        for candidate in sorted(candidates)[:5]:
            try:
                source = dev.read(candidate, run["head_sha"])
                run["source_candidates"].append({"path":candidate,"blob_sha":source["sha"],"state":"exists_at_failed_commit"})
            except Exception as exc:
                run["source_candidates"].append({"path":candidate,"state":"unverified","error":type(exc).__name__})
    return {"repository":repository,"failed_runs":failures,"scope":"latest five runs; at most three failed job logs","diagnosis_verified":False}
