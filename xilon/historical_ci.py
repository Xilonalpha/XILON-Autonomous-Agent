"""Compare verified historical source blobs without asserting reproduction."""
def unchanged_sources(dev,candidates,head):
    result=[]
    for candidate in candidates[:5]:
        if candidate.get("state")!="exists_at_failed_commit":
            continue
        item={"path":candidate["path"],"historical_blob":candidate.get("blob_sha")}
        try:
            source=dev.read(candidate["path"],head)
            item["current_blob"]=source["sha"]
            item["state"]="unchanged" if item["historical_blob"] and item["historical_blob"]==source["sha"] else "changed"
        except Exception:
            item["state"]="unverified"
        result.append(item)
    return result
