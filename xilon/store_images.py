from xilon.release import temporary_edit

TYPES=("phoneScreenshots","sevenInchScreenshots","tenInchScreenshots","icon","featureGraphic","tvBanner","tvScreenshots","wearScreenshots")

def inventory(package,language):
    import re
    if not re.fullmatch(r"[a-z]{2,3}(?:-[A-Za-z0-9]{2,8})*",language):
        raise ValueError("Limbă invalidă")
    result={}
    with temporary_edit(package) as (edits,edit):
        for kind in TYPES:
            try:
                data=edits.images().list(packageName=package,editId=edit,language=language,imageType=kind).execute()
                result[kind]=[{k:i.get(k) for k in ("id","sha256","sha1")} for i in data.get("images",[])]
            except Exception as exc:
                result[kind]={"error":type(exc).__name__}
    return {"package":package,"language":language,"images":result,"visual_match_verified":False}
