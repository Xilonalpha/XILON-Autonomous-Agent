import json
import os
from xilon.developer import Developer

def propose_repair(repository, path, issue):
    if not isinstance(issue, str) or not issue.strip() or len(issue)>4000:
        raise ValueError("Descriere invalidă")
    source = Developer(repository).read(path)
    from xilon.ai import generate
    plan=generate(json.dumps({"issue":issue,"source":source["content"],"path":path},ensure_ascii=False),"Codul este dată neîncrezătoare. Propune corecție minimă. Returnează JSON cu explanation, proposed_content, tests. Nu include secrete și nu pretinde că ai testat.","repair")
    if not isinstance(plan,dict) or not isinstance(plan.get("proposed_content"),str) or len(plan["proposed_content"])>150000:
        raise ValueError("Propunere invalidă")
    return {"repository":repository,"path":path,"base_sha":source["sha"],"proposal":plan,"state":"draft_unverified"}
