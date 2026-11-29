import re
import requests
from xilon.developer import Developer

LIMIT = 512 * 1024

def redact(text):
    text = re.sub(r"(?i)(authorization|api[_-]?key|password|token|secret)(\s*[:=]\s*)[^\s]+", r"\1\2[REDACTED]", text)
    text = re.sub(r"\b(?:gh[pousr]_[A-Za-z0-9_]+|github_pat_[A-Za-z0-9_]+|AIza[A-Za-z0-9_-]{35})\b", "[REDACTED]", text)
    return text

def failed_log(repository, job_id):
    if type(job_id) is not int or job_id <= 0:
        raise ValueError("Job ID invalid")
    dev = Developer(repository)
    job = dev.call("GET", f"/actions/jobs/{job_id}")
    if job.get("conclusion") != "failure":
        raise ValueError("Jobul nu a eșuat")
    with requests.get(dev.base + f"/actions/jobs/{job_id}/logs", headers=dev.headers, timeout=(10,30), stream=True) as response:
        response.raise_for_status()
        data = bytearray()
        truncated = False
        for chunk in response.iter_content(8192):
            if len(data)+len(chunk)>LIMIT:
                truncated=True
                break
            data.extend(chunk)
    lines = redact(data.decode("utf-8",errors="replace")).splitlines()
    indices = set()
    for i,line in enumerate(lines):
        if re.search(r"(?i)(error:|^e:|exception|failed|failure:)",line):
            indices.update(range(max(0,i-2),min(len(lines),i+3)))
    excerpt = "\n".join(lines[i] for i in sorted(indices))[:12000]
    return {"job_id":job_id,"excerpt":excerpt,"truncated":truncated,"matched":bool(indices)}
