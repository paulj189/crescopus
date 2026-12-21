"""Paddle (ported from Crescontent): checking webhooks really come from Paddle, recording
subscription changes against the builder's billing row, switching tier, cancelling, and
opening Paddle's customer portal (change card, invoices, cancel)."""
import hashlib
import hmac
import logging
import os
import time

import requests

from app import billing

logger = logging.getLogger(__name__)

TOLERANCE = 300   # seconds; signatures older than this are refused (stops replays)
SUB_EVENTS = ("subscription.created", "subscription.updated", "subscription.activated",
              "subscription.canceled", "subscription.past_due", "subscription.paused",
              "subscription.resumed", "subscription.trialing")
REFUND_ACTIONS = ("refund", "chargeback")


def api_base():
    return "https://api.paddle.com" if billing.environment() == "production" else "https://sandbox-api.paddle.com"


def verify_signature(raw_body, header, secret, now=None):
    """True if the Paddle-Signature header ("ts=...;h1=...") matches the body."""
    if not header or not secret:
        return False
    parts = {}
    for piece in header.split(";"):
        key, _, value = piece.partition("=")
        parts.setdefault(key.strip(), []).append(value.strip())
    try:
        ts = int(parts.get("ts", [""])[0])
    except ValueError:
        return False
    if abs((now or time.time()) - ts) > TOLERANCE:
        return False
    signed = f"{ts}:".encode() + raw_body
    expected = hmac.new(secret.encode(), signed, hashlib.sha256).hexdigest()
    return any(hmac.compare_digest(expected, h) for h in parts.get("h1", []))


def _account_for(data):
    """The builder's billing row for a Paddle subscription or transaction, and their id."""
    custom = data.get("custom_data") or {}
    sub_id = data.get("subscription_id") or (data.get("id") if str(data.get("id", "")).startswith("sub_") else None)
    acct = billing.find_by_subscription(sub_id) if sub_id else None
    if acct:
        if custom.get("profile_id") and custom["profile_id"] != acct["profile_id"]:
            return None, None
        return acct, acct["profile_id"]
    if custom.get("profile_id"):
        from app.extensions import get_supabase_admin
        found = (get_supabase_admin().table("profiles").select("id,is_developer")
                 .eq("id", custom["profile_id"]).execute().data)
        if found:
            return billing.account(custom["profile_id"]), custom["profile_id"]
    return None, None


def apply_refund(event, http=requests):
    """An approved full refund (or chargeback) of a subscription payment: cancel the
    subscription straight away. Partial refunds are left to be handled by hand."""
    data = event.get("data") or {}
    if data.get("action") not in REFUND_ACTIONS or data.get("status") != "approved":
        return f"adjustment {data.get('id')}: {data.get('action')} {data.get('status')}, nothing to do"
    items = data.get("items") or []
    full = data.get("type") == "full" or (items and all(i.get("type") == "full" for i in items))
    if not full:
        return f"partial refund {data.get('id')} on {data.get('transaction_id')}: check by hand"
    acct = billing.find_by_subscription(data["subscription_id"]) if data.get("subscription_id") else None
    if not acct:
        return f"refund {data.get('transaction_id')}: no subscription to cancel"
    if acct.get("sub_status") not in billing.LIVE_STATUSES:
        return f"refund {data.get('transaction_id')}: subscription already ended"
    ok, err = cancel_now(acct, http)
    return f"refund {data.get('transaction_id')}: subscription {'cancelled' if ok else 'NOT cancelled (' + str(err) + ')'}"


def apply_event(event, http=requests):
    """Record a Paddle event against the builder's billing row. Returns a short note for the log."""
    kind = event.get("event_type") or ""
    if kind in ("adjustment.created", "adjustment.updated"):
        return apply_refund(event, http)
    if kind not in SUB_EVENTS:
        return f"ignored {kind}"
    data = event.get("data") or {}
    sub_id = data.get("id")
    acct, profile_id = _account_for(data)
    if not profile_id:
        return f"no builder for {sub_id}"

    if kind == "subscription.created" and data.get("customer_id"):
        reactivate_customer(data["customer_id"], http)

    # Paddle may deliver events out of order: keep the newest.
    occurred = billing._when(event.get("occurred_at"))
    last = billing._when((acct or {}).get("billing_updated_at"))
    if occurred and last and occurred < last and (acct or {}).get("paddle_subscription_id") == sub_id:
        return f"stale {kind}"

    scheduled = data.get("scheduled_change") or {}
    period = data.get("current_billing_period") or {}
    items = data.get("items") or []
    price = ((items[0] if items else {}).get("price") or {}).get("id")
    billing.set_billing(profile_id, {
        "paddle_subscription_id": sub_id,
        "paddle_customer_id": data.get("customer_id"),
        "sub_status": data.get("status"),
        "plan": billing.plan_for_price(price) or (acct or {}).get("plan"),
        "paid_until": period.get("ends_at"),
        "cancel_at": scheduled.get("effective_at") if scheduled.get("action") == "cancel" else None,
        "billing_updated_at": occurred.isoformat() if occurred else None,
    })
    return f"{kind} {sub_id} -> {data.get('status')}"


def _api(method, path, body, http=requests):
    """Call Paddle's API. Returns (ok, Paddle's error detail or None)."""
    key = os.environ.get("PADDLE_API_KEY")
    if not key:
        return False, "no API key"
    try:
        resp = http.request(method, f"{api_base()}{path}", json=body,
                            headers={"Authorization": f"Bearer {key}"}, timeout=15)
        if resp.status_code < 300:
            return True, None
        return False, ((resp.json() or {}).get("error") or {}).get("detail") or f"HTTP {resp.status_code}"
    except Exception as exc:  # noqa: BLE001
        return False, str(exc)


def change_plan(acct, plan, http=requests):
    """Move a subscription to another tier, charging or crediting the difference now."""
    price = billing.price_id(plan)
    if not price or not acct.get("paddle_subscription_id"):
        return False, "not set up"
    return _api("PATCH", f"/subscriptions/{acct['paddle_subscription_id']}", {
        "items": [{"price_id": price, "quantity": 1}],
        "proration_billing_mode": "prorated_immediately",
        "on_payment_failure": "prevent_change",
    }, http)


def cancel_now(acct, http=requests):
    """Cancel a subscription straight away (refunds, closing an account)."""
    if not acct.get("paddle_subscription_id"):
        return True, None
    return _api("POST", f"/subscriptions/{acct['paddle_subscription_id']}/cancel",
                {"effective_from": "immediately"}, http)


def reactivate_customer(customer_id, http=requests):
    """Paddle reuses an archived customer but leaves it archived: set it active. Never raises."""
    try:
        ok, err = _api("PATCH", f"/customers/{customer_id}", {"status": "active"}, http)
        if not ok:
            logger.warning("Couldn't set Paddle customer %s active: %s", customer_id, err)
    except Exception:  # noqa: BLE001
        logger.exception("Couldn't set Paddle customer %s active", customer_id)


def portal_url(acct, http=requests):
    """A one-time link into Paddle's customer portal for this builder's subscription."""
    key = os.environ.get("PADDLE_API_KEY")
    if not key or not acct.get("paddle_customer_id"):
        return None
    try:
        resp = http.post(f"{api_base()}/customers/{acct['paddle_customer_id']}/portal-sessions",
                         json={"subscription_ids": [acct["paddle_subscription_id"]]},
                         headers={"Authorization": f"Bearer {key}"}, timeout=10)
        urls = resp.json()["data"]["urls"]
    except Exception:  # noqa: BLE001
        return None
    for sub in urls.get("subscriptions") or []:
        if sub.get("id") == acct["paddle_subscription_id"]:
            return sub.get("view_subscription") or urls["general"]["overview"]
    return (urls.get("general") or {}).get("overview")
