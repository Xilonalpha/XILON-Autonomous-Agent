import os
import re
import base64
import requests
from urllib.parse import quote

class Developer:
    def __init__(self, repository):
        if not isinstance(repository, str) or not re.fullmatch(r"[\w.-]+/[\w.-]+", repository) or repository not in os.environ.get("XILON_REPOSITORIES", "").split(","):
            raise ValueError("Repository neautorizat")
        self.base = "https://api.github.com/repos/" + repository
        self.headers = {"Authorization": "Bearer " + os.environ["XILON_GITHUB_TOKEN"], "Accept": "application/vnd.github+json"}

    def call(self, method, path, **kwargs):
        r = requests.request(method, self.base + path, headers=self.headers, timeout=30, allow_redirects=False, **kwargs)
        if not 200 <= r.status_code < 300:
            raise RuntimeError("GitHub HTTP " + str(r.status_code))
        return r.json() if r.content else {}

    def read(self, path, ref=None):
        if not isinstance(path, str) or not path or any(p in ("", ".", "..") for p in path.split("/")):
            raise ValueError("Cale invalidă")
        if any(p.lower() in (".env", "credentials.json", "token.json", "keystore.properties") or p.lower().endswith((".jks", ".keystore", ".pem", ".p12")) or p.lower().startswith(".env.") for p in path.split("/")):
            raise ValueError("Fișier sensibil")
        item = self.call("GET", "/contents/" + quote(path, safe="/"), params={"ref": ref} if ref else {})
        if not isinstance(item, dict) or item.get("type") != "file" or item.get("size", 0) > 100000 or item.get("encoding") != "base64":
            raise ValueError("Fișier nesuportat")
        return {"path": path, "sha": item["sha"], "content": base64.b64decode(item["content"]).decode("utf-8")}

    def failed_jobs(self, run_id):
        if not isinstance(run_id, int) or isinstance(run_id, bool) or run_id <= 0:
            raise ValueError("Run ID invalid")
        data = self.call("GET", f"/actions/runs/{run_id}/jobs", params={"per_page":100})
        return {"jobs":[{"name": j["name"], "conclusion":j.get("conclusion"), "url":j.get("html_url"), "failed_steps":[s["name"] for s in j.get("steps",[]) if s.get("conclusion")=="failure"]} for j in data["jobs"] if j.get("conclusion")=="failure"], "more":data.get("total_count",0)>100}
