"""Explicit tool registry; model output never becomes a shell command."""
from xilon.work_terminal import execute
from xilon.work_desktop import status

TOOLS={"desktop_status":"Inspect graphical runtime availability",
       "system":"Inspect operating system and architecture",
       "disk":"Inspect workspace filesystem capacity",
       "git_version":"Inspect installed Git version",
       "python_version":"Inspect installed Python version",
       "list":"List private workspace entries"}

def dispatch(name):
    if not isinstance(name,str) or name not in TOOLS:
        raise ValueError("Instrument neautorizat")
    if name=="desktop_status":
        return status()
    return execute(name)
