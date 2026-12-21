import json
import os

from flask import (Blueprint, abort, current_app, flash, g, jsonify, redirect, render_template, request,
                   url_for)

from app import billing
from app.billing import paddle
from app.utils import current_profile, login_required

billing_bp = Blueprint("billing", __name__)

# Pages that change a CrescoPlan's goals, revenue terms or ledger. A read-only plan (over its
# builder's limit) can still be viewed, exported and messaged, but not changed.
GUARDED_BLUEPRINTS = ("plans", "revenue", "ledger")


def plan_read_only(partnership):
    """Cached per request, for pages and templates."""
    if not partnership or not partnership.get("id"):
        return False
    cache = g.setdefault("plan_read_only", {})
    key = str(partnership["id"])
    if key not in cache:
        try:
            cache[key] = billing.is_read_only(partnership)
        except Exception:  # noqa: BLE001  (billing must never lock people out of a page)
            current_app.logger.exception("Couldn't check plan limit for %s", key)
            cache[key] = False
    return cache[key]


def _guard_read_only():
    if request.blueprint not in GUARDED_BLUEPRINTS or not (request.view_args or {}).get("partnership_id"):
        return None
    if request.method == "GET" and not any(w in (request.endpoint or "") for w in ("edit", "new")):
        return None
    from app.extensions import get_supabase_admin
    pid = request.view_args["partnership_id"]
    rows = (get_supabase_admin().table("partnerships").select("id,status,developer_id,grower_id,free_for_life")
            .eq("id", pid).execute().data)
    if not rows or not plan_read_only(rows[0]):
        return None
    me = current_profile() or {}
    if me.get("id") == rows[0]["developer_id"]:
        flash("This CrescoPlan is read-only because your account is over its plan limit. "
              "Subscribe or upgrade on your Account page, or end or pause another CrescoPlan.", "error")
    else:
        flash("This CrescoPlan is read-only for now, because your partner's Crescopus account is over its "
              "plan limit. Messages stay open. Nothing has been deleted.", "error")
    target = {"plans": "plans.view", "revenue": "revenue.view", "ledger": "ledger.view"}[request.blueprint]
    return redirect(url_for(target, partnership_id=pid))


def init_app(app):
    app.before_request(_guard_read_only)
    app.jinja_env.globals["plan_read_only"] = plan_read_only


# ---- Paddle ----

@billing_bp.route("/billing/paddle/webhook", methods=["POST"])
def paddle_webhook():
    """Paddle tells us about subscription changes here. Only signed messages are accepted."""
    raw = request.get_data(cache=False)
    secret = os.environ.get("PADDLE_WEBHOOK_SECRET", "")
    if not paddle.verify_signature(raw, request.headers.get("Paddle-Signature"), secret):
        abort(401)
    try:
        event = json.loads(raw)
    except ValueError:
        abort(400)
    note = paddle.apply_event(event)
    current_app.logger.info("Paddle %s: %s", event.get("event_id"), note)
    return jsonify(ok=True)


def _builder():
    profile = current_profile()
    if not profile or not profile.get("is_developer"):
        abort(404)
    return profile


def _back():
    return redirect(url_for("settings.index") + "#billing")


@billing_bp.route("/billing/status")
@login_required
def status():
    """Polled after checkout until Paddle's webhook has recorded the subscription."""
    s = billing.status(_builder()["id"])
    return jsonify(subscribed=s["subscribed"], state=s["state"], plan=s["plan"])


@billing_bp.route("/billing/manage", methods=["POST"])
@login_required
def manage():
    """Into Paddle's customer portal: change card, see invoices, cancel."""
    url = paddle.portal_url(billing.account(_builder()["id"]))
    if not url:
        flash("Couldn't open billing just now. Please try again in a minute.", "error")
        return _back()
    return redirect(url)


@billing_bp.route("/billing/plan", methods=["POST"])
@login_required
def change_plan():
    """Switch tier (same monthly or yearly period). Paddle charges or credits the difference now.
    Moving to a smaller tier makes the newest extra CrescoPlans read-only."""
    profile = _builder()
    acct = billing.account(profile["id"])
    s = billing.status(profile["id"], acct=acct)
    plan = request.form.get("plan")
    if not s["subscribed"]:
        flash("Subscribe first, then you can change plan.", "error")
    elif plan not in billing.PLANS or billing.PLANS[plan]["period"] != s["period"] or plan == s["plan"]:
        flash("That plan isn't available to switch to.", "error")
    else:
        done, err = paddle.change_plan(acct, plan)
        if done:
            billing.set_billing(profile["id"], {"plan": plan})
            flash(f"You're now on {billing.TIERS[billing.tier_of(plan)]['name']}.", "success")
        else:
            current_app.logger.warning("Plan change for %s failed: %s", profile["id"], err)
            flash("Couldn't change your plan just now. Please check your card in Manage billing, then try again.",
                  "error")
    return _back()


# ---- Public pricing ----

def tier_cards():
    """The three tiers with their price ids and list prices, for the pricing page and Account page."""
    out = []
    for key, info in billing.TIERS.items():
        limit = info["limit"]
        out.append({
            "key": key, "name": info["name"], "limit": limit,
            "limit_text": "Unlimited active CrescoPlans" if limit is None
            else f"{limit} active CrescoPlan{'' if limit == 1 else 's'}",
            "plans": [{"plan": billing.plan_for(key, period), "period": period,
                       "price_id": billing.price_id(billing.plan_for(key, period)),
                       "label": f"${billing.LIST_PRICES[key][period]} a {period}"}
                      for period in ("month", "year")],
        })
    return out


def paddle_context(profile=None):
    return {"ready": billing.checkout_ready(), "open": billing.payments_open(), "env": billing.environment(),
            "token": os.environ.get("PADDLE_CLIENT_TOKEN", ""),
            "profile_id": (profile or {}).get("id", ""), "email": _email(profile)}


def _email(profile):
    if not profile:
        return ""
    from app.attention import email_of
    return email_of(profile["id"])


@billing_bp.route("/pricing")
def pricing():
    return render_template("billing/pricing.html", tiers=tier_cards(), paddle=paddle_context(),
                           founder_open=billing.founder_open(), trial_days=billing.TRIAL_DAYS)
