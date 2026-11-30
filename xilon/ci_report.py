"""Deterministic CI evidence extraction and concise Telegram reports."""
import re

def evidence(excerpt):
    clean=re.sub(r"\x1b\[[0-9;]*m","",excerpt)
    tests=[]
    for m in re.finditer(r"\b([\w.]+)\s*>\s*([\w]+)\[[^\]\n]+\]\s*FAILED",clean):
        tests.append({"class":m[1],"method":m[2]})
    assertions=[]
    for line in clean.splitlines():
        m=re.search(r"(?:AssertionError|AssertionFailedError):\s*(.*)",line)
        if m and m[1]:
            assertions.append(m[1][:300])
    return {"tests":tests[:10],"assertions":list(dict.fromkeys(assertions))[:10],
            "graphics_warning":bool(re.search(r"ColorBuffer|invalid color buffer",clean,re.I)),
            "emulator_warning":bool(re.search(r"adb: device offline|Failed to start Emulator console",clean,re.I))}

def summarize(result):
    if not isinstance(result,dict):
        return None
    if isinstance(result.get("projects"),list) and "configured_count" in result:
        lines=["Audit GitHub — ultimele rulări disponibile"]
        for item in result["projects"]:
            lines.append("\n"+item["repository"])
            status=item.get("status")
            if isinstance(status,list):
                lines.append("Ultima rulare: "+str(status[0].get("conclusion") or status[0].get("status")) if status else "Nicio rulare disponibilă.")
            else:
                lines.append("Stare indisponibilă.")
            failure=item.get("failures",{})
            if "failed_runs" in failure:
                lines.extend(failure_lines(failure))
            else:
                lines.append("Erori indisponibile.")
        if result.get("partial"):
            lines.append("Audit parțial.")
        return "\n".join(lines)
    if isinstance(result.get("failed_runs"),list):
        return "\n".join([result.get("repository","GitHub"),*failure_lines(result)])
    return None

def failure_lines(report):
    runs=report["failed_runs"]
    lines=["Rulări eșuate în eșantion: "+str(len(runs))]
    for run in runs:
        lines.append("Rulare "+str(run.get("id"))+" / "+str(run.get("head_branch"))+" / "+str(run.get("head_sha",""))[:8])
        for job in run.get("diagnostics",[]):
            e=evidence(job.get("log",{}).get("excerpt",""))
            lines.append("Job: "+str(job.get("name",""))[:120])
            for t in e["tests"]:
                lines.append("Test eșuat: "+t["class"]+"."+t["method"])
            lines.extend("Aserțiune: "+a for a in e["assertions"])
            if e["graphics_warning"] or e["emulator_warning"]:
                lines.append("Avertismente emulator/grafică; cauza nu este confirmată.")
            if job.get("log_error") or job.get("log",{}).get("truncated"):
                lines.append("Log indisponibil sau parțial.")
        if run.get("diagnostics_partial") or run.get("diagnostics_error"):
            lines.append("Diagnostic parțial.")
        lines.extend("Sursă: "+c["path"]+" ("+c["state"]+")" for c in run.get("source_candidates",[]))
    lines.append("Cauza și corecția nu sunt încă validate.")
    return lines
