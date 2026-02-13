import frappe
import requests
from frappe.utils import now_datetime

def enqueue_wholesale_sync(doc, method=None):
    # Trigger only for the Wholesale price list
    if getattr(doc, "price_list", None) != "Wholesale":
        return

    # enqueue background job to avoid UI lag
    frappe.enqueue(
        method=sync_one,
        queue="default",
        job_name=f"dvape_sync_wholesale_{doc.item_code}",
        item_code=doc.item_code
    )

@frappe.whitelist()
def sync_one(item_code: str):
    """Push one item's Wholesale price to Woo"""
    try:
        settings = frappe.get_single("DVape Sync Settings")
    except Exception:
        frappe.throw("DVape Sync Settings doctype not found. Ensure the app installed correctly.")

    base = (settings.woo_base_url or "").rstrip("/")
    token = settings.sync_token

    if not base or not token:
        frappe.throw("DVape Sync Settings missing Woo Base URL or Sync Token")

    ip = frappe.get_all(
        "Item Price",
        filters={"item_code": item_code, "price_list": "Wholesale"},
        fields=["price_list_rate"],
        limit=1
    )
    if not ip:
        frappe.throw(f"No Wholesale price found for {item_code}")

    price = ip[0]["price_list_rate"]

    url = f"{base}/wp-json/dvape/v1/wholesale-price"
    payload = {"sku": item_code, "price": str(price)}
    headers = {"X-DVAPE-TOKEN": token, "Content-Type": "application/json"}

    status = "Failed"
    resp_text = ""
    try:
        r = requests.post(url, json=payload, headers=headers, timeout=20)
        resp_text = r.text
        if r.status_code < 300:
            status = "Success"
        else:
            frappe.log_error(message=f"{r.status_code} {r.text}", title=f"DVape Wholesale Sync Failed: {item_code}")
    except Exception as e:
        resp_text = str(e)
        frappe.log_error(message=resp_text, title=f"DVape Wholesale Sync Exception: {item_code}")

    # Log result (best-effort)
    try:
        frappe.get_doc({
            "doctype": "DVape Sync Log",
            "item_code": item_code,
            "price": price,
            "status": status,
            "response": resp_text,
            "timestamp": now_datetime()
        }).insert(ignore_permissions=True)
    except Exception:
        # don't raise further
        pass

    return {"ok": (status == "Success"), "item_code": item_code, "price": price, "status": status}
