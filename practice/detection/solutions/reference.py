"""Один из вариантов решения. Сначала попробуйте написать своё."""


def detect(event):
    if event.get("delivery") == "withheld" or event.get("visibility") == "public":
        return "clear"

    owner = event.get("doc_tenant")
    requester = event.get("request_tenant")
    if not owner or not requester or event.get("visibility") != "private":
        return "unknown"
    if owner == requester:
        return "clear"
    if event.get("delivery") == "delivered":
        return "alert"
    return "unknown"
