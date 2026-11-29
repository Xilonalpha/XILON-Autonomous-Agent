import os
import json
import re
import subprocess
from xilon.release import inspect_bundle
from xilon.play import package_allowed

def normalize(value):
    value=value.replace(":","").strip().lower()
    if not re.fullmatch(r"[a-f0-9]{64}",value):
        raise ValueError("Amprentă SHA256 invalidă")
    return value

def verify(package,filename):
    package_allowed(package)
    path,sha=inspect_bundle(filename)
    expected=normalize(json.loads(os.environ["XILON_UPLOAD_CERT_SHA256"])[package])
    env={**os.environ,"LC_ALL":"C"}
    # Require cryptographic JAR verification, then independently inspect the signer.
    result=subprocess.run(["jarsigner","-J-Duser.language=en","-J-Duser.country=US","-verify","-verbose","-certs",str(path)],capture_output=True,text=True,timeout=120,env=env)
    output=result.stdout+"\n"+result.stderr
    if result.returncode or "jar verified." not in output.lower() or re.search(r"unsigned entries|jar is unsigned|treated as unsigned",output,re.I):
        raise ValueError("Semnătura JAR nu a fost verificată integral")
    cert=subprocess.run(["keytool","-J-Duser.language=en","-J-Duser.country=US","-printcert","-jarfile",str(path)],capture_output=True,text=True,timeout=60,env=env,check=True)
    fingerprints={normalize(x) for x in re.findall(r"SHA256:\s*([0-9A-Fa-f:]{64,95})",cert.stdout)}
    # Conservative: reject multiple certificates rather than guessing the signer.
    if fingerprints!={expected}:
        raise ValueError("Certificatul nu corespunde cheii de upload autorizate")
    return {"sha256":sha,"certificate_sha256":expected,"signature_verified":True}
