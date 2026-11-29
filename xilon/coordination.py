"""Bounded diagnostic operations, with truthful partial results."""
from xilon.natural import resolve_steps

def execute_steps(text,store,route):
    commands=resolve_steps(text)
    if commands is None:
        return None
    if not commands:
        return {"message":"Nu am identificat toate operațiunile. Formulează separat comenzile necunoscute; nu am executat nicio etapă."}
    results=[]
    for command in commands:
        try:
            result=route(command,store)
            results.append({"command":command,"state":"returned","result":result})
        except Exception as exc:
            results.append({"command":command,"state":"failed","error":type(exc).__name__})
    return {"steps":results,"partial":any(r["state"]=="failed" for r in results),"publication_authorized":False}
