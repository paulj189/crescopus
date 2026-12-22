"""Who can run how many CrescoPlans: the founder period, the 30-day account trial and
Paddle subscriptions (spec phases 9 and 10). Builders pay; growers never do.

- Founder: while FOUNDER_OPEN is on, the first FOUNDER_LIMIT builders are flagged as
  founders. CrescoPlans a founder starts during the founder period are free for life
  (partnerships.free_for_life): they never count towards a limit or become read-only.
- Grower founders: the first FOUNDER_LIMIT growers with a filled-in card, counted separately
  from builders. Only a badge (billing_accounts.grower_founder); it never affects plans.
- Trial: 30 days, no card. It starts when the builder's first paid-for CrescoPlan starts,
  and allows TRIAL_LIMIT active plans. While PAYMENTS_OPEN=0 an ended trial carries on.
- Subscription: Solo, Studio or Unlimited, by number of active CrescoPlans.
- Over the limit: the oldest counted plans stay editable; the newest extra ones are
  read-only for both partners (messages stay open). Nothing is deleted.
Paused, ended and free-for-life plans don't count.
"""
import os
from datetime import datetime, timedelta, timezone

from app.constants import ACTIVE_STATUSES

TRIAL_DAYS = 30
LIVE_STATUSES = ("active", "trialing", "past_due")

# Plan limits by tier; None is unlimited. The trial gets Studio's limit.
TIERS = {
    "solo": {"name": "Solo", "limit": 1},
    "studio": {"name": "Studio", "limit": 5},
    "unlimited": {"name": "Unlimited", "limit": None},
}
TRIAL_LIMIT = TIERS["studio"]["limit"]

PLANS = {
    f"{tier}_{period}ly": {"env": f"PADDLE_PRICE_{tier.upper()}_{period.upper()}LY", "tier": tier, "period": period}
    for tier in TIERS for period in ("month", "year")
}

# List prices in US dollars, shown only where Paddle.js can't show the visitor's own.
# Keep them the same as the Paddle catalog. Yearly is 10x monthly.
LIST_PRICES = {"solo": {"month": 9, "year": 90}, "studio": {"month": 19, "year": 190},
               "unlimited": {"month": 39, "year": 390}}


def _now():
    return datetime.now(timezone.utc)


def _when(value):
    if not value:
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _cfg(key, default=None):
    try:
        from flask import current_app
        return current_app.config.get(key, default)
    except RuntimeError:
        return default


def _db():
    from app.extensions import get_supabase_admin
    return get_supabase_admin()


# ---- Prices and Paddle readiness ----

def price_id(plan):
    return os.environ.get(PLANS[plan]["env"], "").strip() if plan in PLANS else ""


def plan_for_price(pid):
    for plan in PLANS:
        if pid and pid == price_id(plan):
            return plan
    return None


def plan_for(tier, period):
    key = f"{tier}_{period}ly"
    return key if key in PLANS else None


def tier_of(plan):
    return (PLANS.get(plan or "") or {}).get("tier")


def environment():
    return "production" if os.environ.get("PADDLE_ENV", "sandbox").strip() == "production" else "sandbox"


def checkout_ready():
    return bool(os.environ.get("PADDLE_CLIENT_TOKEN")) and all(price_id(p) for p in PLANS)


def payments_paused():
    return _cfg("PAYMENTS_OPEN", True) is False


def payments_open():
    return checkout_ready() and not payments_paused()


def founder_open():
    return bool(_cfg("FOUNDER_OPEN", False))


# ---- The builder's billing row ----

def account(profile_id):
    rows = _db().table("billing_accounts").select("*").eq("profile_id", profile_id).execute().data
    return rows[0] if rows else {}


def _save(profile_id, values):
    db = _db()
    if account(profile_id):
        db.table("billing_accounts").update(values).eq("profile_id", profile_id).execute()
    else:
        db.table("billing_accounts").insert({"profile_id": profile_id, **values}).execute()
    return account(profile_id)


def find_by_subscription(sub_id):
    rows = _db().table("billing_accounts").select("*").eq("paddle_subscription_id", sub_id).execute().data
    return rows[0] if rows else None


def set_billing(profile_id, values):
    return _save(profile_id, values)


def founder_count():
    rows = _db().table("billing_accounts").select("profile_id").eq("founder", True).execute().data
    return len(rows or [])


def ensure_founder(profile):
    """Flag a builder as a founder while the founder period is open and has room. Returns their row."""
    if not profile or not profile.get("is_developer"):
        return {}
    acct = account(profile["id"])
    if acct.get("founder") or not founder_open():
        return acct
    if founder_count() >= int(_cfg("FOUNDER_LIMIT", 50)):
        return acct
    return _save(profile["id"], {"founder": True, "founder_at": _now().isoformat()})


def ensure_grower_founder(profile):
    """Give a grower the Founder member badge while the founder period is open and has room.
    Every grower has a card from sign-up, so it has to say something about them to count."""
    if not profile or not profile.get("is_grower") or profile.get("grower_withdrawn_at") or not founder_open():
        return
    if not (profile.get("bio") or profile.get("pitch_html")):
        return
    if account(profile["id"]).get("grower_founder"):
        return
    rows = _db().table("billing_accounts").select("profile_id").eq("grower_founder", True).execute().data
    if len(rows or []) < int(_cfg("FOUNDER_LIMIT", 50)):
        _save(profile["id"], {"grower_founder": True, "grower_founder_at": _now().isoformat()})


# ---- Plans and limits ----

def counted_plans(builder_id):
    """The builder's active CrescoPlans that count towards the limit, oldest first."""
    rows = (_db().table("partnerships").select("id,status,started_at,created_at,free_for_life")
            .eq("developer_id", builder_id).in_("status", list(ACTIVE_STATUSES)).execute().data) or []
    rows = [r for r in rows if not r.get("free_for_life")]
    return sorted(rows, key=lambda r: (str(r.get("started_at") or r.get("created_at") or ""), str(r["id"])))


def status(builder_id, now=None, acct=None):
    """Everything about a builder's plan allowance in one place."""
    now = now or _now()
    acct = account(builder_id) if acct is None else acct
    sub = acct.get("sub_status")
    subscribed = sub in LIVE_STATUSES
    tier = tier_of(acct.get("plan")) if subscribed else None
    trial_ends = _when(acct.get("trial_ends_at"))
    trial_started = bool(acct.get("trial_started_at"))
    trial_paused = bool(trial_ends and trial_ends <= now and payments_paused())
    in_trial = bool(trial_ends and trial_ends > now) or trial_paused
    cancel_at = _when(acct.get("cancel_at"))

    limits = []
    if subscribed:
        limits.append(TIERS.get(tier or "", {}).get("limit", 0) if tier else 0)
    if in_trial or not trial_started:
        # Before the trial starts, the first plan starts it, so the trial's limit applies.
        limits.append(TRIAL_LIMIT)
    limit = None if None in limits else (max(limits) if limits else 0)

    if subscribed:
        state = "past_due" if sub == "past_due" else ("ending" if cancel_at else "active")
    elif in_trial:
        state = "trial"
    elif not trial_started:
        state = "new"
    else:
        state = "expired"

    plans = counted_plans(builder_id)
    writable = plans if limit is None else plans[:limit]
    read_only = [p["id"] for p in plans[len(writable):]]
    return {
        "state": state,
        "founder": bool(acct.get("founder")),
        "founder_open": founder_open(),
        "subscribed": subscribed,
        "tier": tier,
        "tier_name": TIERS[tier]["name"] if tier in TIERS else None,
        "plan": acct.get("plan"),
        "period": (PLANS.get(acct.get("plan") or "") or {}).get("period"),
        "in_trial": in_trial,
        "trial_started": trial_started,
        "trial_paused": trial_paused,
        "trial_ends": trial_ends,
        "days_left": max(0, (trial_ends - now).days) if in_trial and trial_ends and not trial_paused else 0,
        "limit": limit,
        "used": len(plans),
        "slots_left": None if limit is None else max(0, limit - len(plans)),
        "read_only_ids": read_only,
        "paid_until": _when(acct.get("paid_until")),
        "cancel_at": cancel_at,
        "has_customer": bool(acct.get("paddle_customer_id") and acct.get("paddle_subscription_id")),
    }


def starts_free(builder_id):
    """A plan started now would be free for life: a founder during the founder period."""
    return founder_open() and bool(account(builder_id).get("founder"))


def can_start_plan(builder_id):
    """(ok, reason) for the builder starting (or resuming) one more active CrescoPlan."""
    if starts_free(builder_id):
        return True, ""
    s = status(builder_id)
    if s["slots_left"] is None or s["slots_left"] > 0:
        return True, ""
    if s["state"] == "expired":
        return False, "trial_over"
    return False, "limit"


def plan_started(builder_id, partnership_id):
    """Call after a new CrescoPlan starts: mark founder plans free for life, or start the trial."""
    db = _db()
    if starts_free(builder_id):
        db.table("partnerships").update({"free_for_life": True}).eq("id", partnership_id).execute()
        return "free"
    acct = account(builder_id)
    if not acct.get("trial_started_at") and acct.get("sub_status") not in LIVE_STATUSES:
        now = _now()
        _save(builder_id, {"trial_started_at": now.isoformat(),
                           "trial_ends_at": (now + timedelta(days=TRIAL_DAYS)).isoformat()})
        return "trial"
    return "counted"


def is_read_only(partnership):
    """True when this active plan is over its builder's limit (frozen for both partners)."""
    if not partnership or partnership.get("status") not in ACTIVE_STATUSES or partnership.get("free_for_life"):
        return False
    return str(partnership["id"]) in {str(i) for i in status(partnership["developer_id"])["read_only_ids"]}


def blocked_reason_text(reason, me_is_builder, builder_name="The builder"):
    if me_is_builder:
        if reason == "trial_over":
            return "Your free trial has ended. Subscribe on your Account page to start or resume CrescoPlans."
        return ("You've reached your plan's limit of active CrescoPlans. Upgrade on your Account page, "
                "or end or pause another CrescoPlan first.")
    return (f"{builder_name} can't start or resume another CrescoPlan on Crescopus just now. "
            "We've let them know. Please try again later.")
