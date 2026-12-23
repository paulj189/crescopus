"""Partnerships: the private messages between a Builder and a Grower, and ending
the partnership. The plan and ledger live in app/plans and app/ledger.

The old Trial / Formalise / revenue-terms steps (CrescoPacts) are retired. Their
addresses still work but lead to the CrescoPlan, so old links and bookmarks
don't break. Partnerships stored as "exploring" (formerly "trial") or "formalised"
are all simply active now.
"""
from datetime import datetime, timezone
from flask import Blueprint, render_template, request, redirect, url_for, flash
from app import attention
from app.extensions import get_supabase
from app.utils import login_required, current_profile, mark_partnership_read, get_unread_partnerships
from app.constants import ACTIVE_STATUSES, OPEN_STATUSES, PAUSED, EXPLORING

partnerships_bp = Blueprint(
    "partnerships", __name__, url_prefix="/partnerships", template_folder="../templates/partnerships"
)

ACTIVE = ACTIVE_STATUSES
# Messages stay open while a plan is paused.
OPEN = OPEN_STATUSES


def _require_party(partnership, profile):
    return bool(partnership and profile and profile["id"] in (partnership["developer_id"], partnership["grower_id"]))


def _get(partnership_id):
    rows = (get_supabase().table("partnerships").select("*, listings(id,title)")
            .eq("id", partnership_id).execute().data)
    return rows[0] if rows else None


@partnerships_bp.route("/")
@login_required
def inbox():
    """Messages: one conversation per CrescoPlan, newest first, unread ones marked."""
    from app.plans.routes import plan_summaries  # imported here to avoid a circular import

    profile = current_profile()
    if not profile:
        return redirect(url_for("auth.logout"))
    supabase = get_supabase()
    crescos = plan_summaries(supabase, profile)
    ids = [c["id"] for c in crescos]
    latest = {}
    if ids:
        for m in (supabase.table("messages").select("partnership_id,sender_id,body,created_at")
                  .in_("partnership_id", ids).order("created_at", desc=True).execute().data):
            latest.setdefault(m["partnership_id"], m)
    unread = get_unread_partnerships(supabase, profile)
    for c in crescos:
        c["last"] = latest.get(c["id"])
        c["unread"] = c["id"] in unread
    # Unread first, then most recent conversation, then the rest; ended ones last.
    crescos.sort(key=lambda c: (not c["open"], not c["unread"], c["last"] is None,
                                _invert(c["last"]["created_at"]) if c["last"] else ""))
    return render_template("partnerships/inbox.html", crescos=crescos, profile=profile)


def _invert(stamp):
    """Sort key that puts later timestamps first."""
    return "".join(chr(255 - ord(ch)) for ch in stamp)


@partnerships_bp.route("/<partnership_id>")
@login_required
def detail(partnership_id):
    """Messages between the two of you."""
    profile = current_profile()
    partnership = _get(partnership_id)
    if not _require_party(partnership, profile):
        flash("That conversation isn't available to you.", "error")
        return redirect(url_for("dashboard.index"))

    supabase = get_supabase()
    people = {p["id"]: p["full_name"] for p in (supabase.table("profiles").select("id,full_name")
              .in_("id", [partnership["developer_id"], partnership["grower_id"]]).execute().data)}
    messages = (supabase.table("messages").select("*").eq("partnership_id", partnership_id)
                .order("created_at").execute().data)
    mark_partnership_read(supabase, partnership_id, profile["id"])

    other_id = partnership["grower_id"] if profile["id"] == partnership["developer_id"] else partnership["developer_id"]
    return render_template(
        "partnerships/detail.html",
        partnership=partnership,
        listing=partnership.get("listings") or {"title": "Your Opus"},
        messages=messages, profile=profile,
        other_name=people.get(other_id, "your partner"),
        builder_name=people.get(partnership["developer_id"], "Builder"),
        grower_name=people.get(partnership["grower_id"], "Grower"),
        active=partnership["status"] in OPEN,
    )


@partnerships_bp.route("/<partnership_id>/messages", methods=["POST"])
@login_required
def send_message(partnership_id):
    profile = current_profile()
    partnership = _get(partnership_id)
    if not _require_party(partnership, profile):
        flash("That conversation isn't available to you.", "error")
        return redirect(url_for("dashboard.index"))
    if partnership["status"] not in OPEN:
        flash("This partnership has ended, so messaging is closed.", "error")
        return redirect(url_for("partnerships.detail", partnership_id=partnership_id))

    body = request.form.get("body", "").strip()[:4000]
    if body:
        get_supabase().table("messages").insert({
            "partnership_id": partnership_id,
            "sender_id": profile["id"],
            "body": body,
        }).execute()
        mark_partnership_read(get_supabase(), partnership_id, profile["id"])
        attention.notify_message(partnership_id)
        other_id = partnership["grower_id"] if profile["id"] == partnership["developer_id"] else partnership["developer_id"]
        rows = get_supabase().table("profiles").select("full_name").eq("id", other_id).execute().data
        other = (rows[0]["full_name"] if rows else "") or "Your partner"
        flash(f"Message sent. {other} will see it under Needs your attention.", "success")
    return redirect(url_for("partnerships.detail", partnership_id=partnership_id) + "#latest")


@partnerships_bp.route("/<partnership_id>/end", methods=["GET", "POST"])
@login_required
def end(partnership_id):
    """End the partnership. Works the same whatever its exploring/formalised/paused status."""
    profile = current_profile()
    partnership = _get(partnership_id)
    if not _require_party(partnership, profile):
        flash("That partnership isn't available to you.", "error")
        return redirect(url_for("dashboard.index"))
    if partnership["status"] not in OPEN:
        flash("This partnership has already ended.", "error")
        return redirect(url_for("plans.view", partnership_id=partnership_id))

    if request.method == "POST":
        reason = request.form.get("end_reason", "").strip()[:1000]
        if not reason:
            flash("Please give a short reason. Your partner will see it.", "error")
            return render_template("partnerships/end.html", partnership=partnership,
                                   listing=partnership.get("listings") or {"title": "Your Opus"})
        get_supabase().table("partnerships").update({
            "status": "ended",
            "ended_at": datetime.now(timezone.utc).isoformat(),
            "ended_by": profile["id"],
            "end_reason": reason,
        }).eq("id", partnership_id).execute()
        flash("The partnership has ended. Its plan and ledger stay available to you both, read-only.", "success")
        return redirect(url_for("plans.view", partnership_id=partnership_id))

    return render_template("partnerships/end.html", partnership=partnership,
                           listing=partnership.get("listings") or {"title": "Your Opus"})


# ---------- pause and resume (phase 7) ----------
# Either partner asks to pause; the other agrees (or not). While paused, messages stay open
# and goals, revenue and ledger are frozen (sql/migration_pause.sql also blocks those
# changes in the database). Either partner can resume on their own.

def _now():
    return datetime.now(timezone.utc).isoformat()


def _guard(partnership_id):
    """The partnership and signed-in profile, or (None, redirect) if it isn't theirs."""
    profile = current_profile()
    partnership = _get(partnership_id)
    if not _require_party(partnership, profile):
        flash("That CrescoPlan isn't available to you.", "error")
        return None, None, redirect(url_for("dashboard.index"))
    return partnership, profile, None


def _back(partnership_id):
    return redirect(url_for("partnerships.detail", partnership_id=partnership_id) + "#pause")


_CLEAR_REQUEST = {"pause_requested_by": None, "pause_requested_at": None}


def can_resume(partnership):
    """Whether this paused plan may be resumed now, and why not if it can't.
    The builder needs a free slot under their plan limit (founder plans are always free)."""
    from app import billing
    if partnership.get("free_for_life"):
        return True, ""
    ok, why = billing.can_start_plan(partnership["developer_id"])
    if ok:
        return True, ""
    me = current_profile() or {}
    return False, billing.blocked_reason_text(why, me.get("id") == partnership["developer_id"])


@partnerships_bp.route("/<partnership_id>/pause", methods=["POST"])
@login_required
def request_pause(partnership_id):
    partnership, profile, out = _guard(partnership_id)
    if out:
        return out
    if partnership["status"] not in ACTIVE:
        flash("Only an active CrescoPlan can be paused.", "error")
        return _back(partnership_id)
    if partnership.get("pause_requested_by"):
        flash("There's already a request to pause this CrescoPlan.", "error")
        return _back(partnership_id)
    reason = request.form.get("pause_reason", "").strip()[:500]
    get_supabase().table("partnerships").update({
        "pause_requested_by": profile["id"], "pause_requested_at": _now(), "pause_reason": reason or None,
    }).eq("id", partnership_id).execute()
    attention.notify_partner(partnership_id, "pause_requested", "partnerships.detail",
                             partnership_id=partnership_id, _anchor="pause")
    flash("Pause requested. It takes effect once your partner agrees.", "success")
    return _back(partnership_id)


@partnerships_bp.route("/<partnership_id>/pause/respond", methods=["POST"])
@login_required
def respond_pause(partnership_id):
    partnership, profile, out = _guard(partnership_id)
    if out:
        return out
    asked_by = partnership.get("pause_requested_by")
    if partnership["status"] not in ACTIVE or not asked_by:
        flash("There's no request to pause this CrescoPlan.", "error")
        return _back(partnership_id)
    if asked_by == profile["id"]:
        flash("Your partner needs to agree to the pause.", "error")
        return _back(partnership_id)
    if request.form.get("answer") == "agree":
        get_supabase().table("partnerships").update({
            "status": PAUSED, "paused_from": partnership["status"], "paused_at": _now(), **_CLEAR_REQUEST,
        }).eq("id", partnership_id).execute()
        attention.notify_partner(partnership_id, "pause_agreed", "partnerships.detail",
                                 partnership_id=partnership_id, _anchor="pause")
        flash("This CrescoPlan is paused. Messages stay open; goals, revenue and ledger are frozen until one of you resumes it.", "success")
    else:
        get_supabase().table("partnerships").update(
            {**_CLEAR_REQUEST, "pause_reason": None}).eq("id", partnership_id).execute()
        attention.notify_partner(partnership_id, "pause_declined", "partnerships.detail",
                                 partnership_id=partnership_id, _anchor="pause")
        flash("You've chosen to keep going. The CrescoPlan stays active.", "success")
    return _back(partnership_id)


@partnerships_bp.route("/<partnership_id>/pause/cancel", methods=["POST"])
@login_required
def cancel_pause(partnership_id):
    partnership, profile, out = _guard(partnership_id)
    if out:
        return out
    if partnership.get("pause_requested_by") != profile["id"] or partnership["status"] not in ACTIVE:
        flash("There's no pause request of yours to withdraw.", "error")
        return _back(partnership_id)
    get_supabase().table("partnerships").update(
        {**_CLEAR_REQUEST, "pause_reason": None}).eq("id", partnership_id).execute()
    flash("Pause request withdrawn.", "success")
    return _back(partnership_id)


@partnerships_bp.route("/<partnership_id>/resume", methods=["POST"])
@login_required
def resume(partnership_id):
    partnership, profile, out = _guard(partnership_id)
    if out:
        return out
    if partnership["status"] != PAUSED:
        flash("This CrescoPlan isn't paused.", "error")
        return _back(partnership_id)
    ok, why = can_resume(partnership)
    if not ok:
        flash(why, "error")
        return _back(partnership_id)
    back_to = partnership.get("paused_from")
    get_supabase().table("partnerships").update({
        "status": back_to if back_to in ACTIVE else EXPLORING,
        "paused_from": None, "paused_at": None, "pause_reason": None, "resumed_at": _now(),
    }).eq("id", partnership_id).execute()
    attention.notify_partner(partnership_id, "plan_resumed", "plans.view", partnership_id=partnership_id)
    flash("This CrescoPlan is active again.", "success")
    return redirect(url_for("plans.view", partnership_id=partnership_id))


# ---------- retired steps: old addresses lead somewhere sensible ----------

@partnerships_bp.route("/<partnership_id>/disconnect", methods=["GET", "POST"])
@login_required
def disconnect(partnership_id):
    return redirect(url_for("partnerships.end", partnership_id=partnership_id))


@partnerships_bp.route("/<partnership_id>/formalise/propose", methods=["POST"])
@partnerships_bp.route("/<partnership_id>/formalise/accept", methods=["POST"])
@partnerships_bp.route("/<partnership_id>/formalise/decline", methods=["POST"])
@partnerships_bp.route("/<partnership_id>/revenue-terms", methods=["GET", "POST"])
@login_required
def retired(partnership_id):
    flash("That step has been replaced by the CrescoPlan: agree a version together instead.", "success")
    return redirect(url_for("plans.view", partnership_id=partnership_id))
