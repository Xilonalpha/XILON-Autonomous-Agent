"""Bounded read-only tool plans; never interpret model output as executable code."""
from xilon.work_tools import ACCOUNT_TOOLS, TOOLS, dispatch, account_dispatch

def validate(plan):
    if not isinstance(plan,list) or not 1<=len(plan)<=8:
        raise ValueError("Plan invalid")
    seen=set()
    for step in plan:
        if not isinstance(step,dict) or set(step)!={"id","tool","args","depends_on"}:
            raise ValueError("Etapă invalidă")
        key=step["id"]
        deps=step["depends_on"]
        name=step["tool"]
        args=step["args"]
        if not isinstance(key,str) or not key or len(key)>40 or key in seen:
            raise ValueError("Identificator invalid")
        if not isinstance(deps,list) or any(not isinstance(d,str) or d not in seen for d in deps):
            raise ValueError("Dependență absentă sau ciclică")
        if not isinstance(name,str) or name not in set(TOOLS)|set(ACCOUNT_TOOLS) or not isinstance(args,dict):
            raise ValueError("Instrument invalid")
        if name=="repository_check":
            if set(args)!={"package"} or not isinstance(args["package"],str):
                raise ValueError("Pachet invalid")
        elif args:
            raise ValueError("Argumente neașteptate")
        seen.add(key)
    return plan

def execute(plan,store,project,scan,list_incidents,record):
    import os
    validate(plan)
    states={}
    for step in plan:
        key=step["id"]
        name=step["tool"]
        if any(states[d]!="observed" for d in step["depends_on"]):
            event={"id":key,"tool":name,"state":"blocked"}
        else:
            try:
                if name in TOOLS:
                    if os.getenv("XILON_WORK_TERMINAL")!="1":
                        raise ValueError("Terminal dezactivat")
                    result=dispatch(name)
                else:
                    result=account_dispatch(name,step["args"],store,project,scan,list_incidents)
                event={"id":key,"tool":name,"state":"observed","result":result}
            except Exception as exc:
                event={"id":key,"tool":name,"state":"failed","error":type(exc).__name__}
        states[key]=event["state"]
        record(event)
    return {"state":"observations_collected" if all(v=="observed" for v in states.values()) else "plan_incomplete","steps":states,"verified":False}
