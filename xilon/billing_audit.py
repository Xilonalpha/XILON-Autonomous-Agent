from xilon.release import service

def audit(package):
    api=service(package)
    token=None
    products=[]
    for _ in range(10):
        args={"packageName":package,"pageSize":100}
        if token:
            args["pageToken"]=token
        page=api.monetization().subscriptions().list(**args).execute()
        for item in page.get("subscriptions",[]):
            plans=[]
            for plan in item.get("basePlans",[]):
                regions=[]
                for config in plan.get("regionalConfigs",[]):
                    price=config.get("price",{})
                    regions.append({"region":config.get("regionCode"),"currency":price.get("currencyCode"),
                                    "units":price.get("units"),"nanos":price.get("nanos",0),
                                    "available":config.get("newSubscriberAvailability")})
                plans.append({"id":plan.get("basePlanId"),"state":plan.get("state"),"regions":regions})
            products.append({"id":item.get("productId"),"plans":plans})
        token=page.get("nextPageToken")
        if not token:
            break
    return {"package":package,"products":products,"partial":bool(token),
            "checkout_verified":False,"requires_device_test":True}
