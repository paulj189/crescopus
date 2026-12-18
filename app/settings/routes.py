import logging
import secrets

from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from app import emailer
from app.extensions import get_supabase, get_supabase_admin
from app.utils import login_required, current_profile, external_url
from app.constants import COUNTRIES

settings_bp = Blueprint("settings", __name__, url_prefix="/settings", template_folder="../templates/settings")


@settings_bp.route("/", methods=["GET", "POST"])
@login_required
def index():
    """Account details only. Everything shown on your card is edited on the card itself."""
    profile = current_profile()
    if not profile:
        flash("We couldn't find your account profile. Please try signing up again or contact support.", "error")
        return redirect(url_for("dashboard.index"))

    supabase = get_supabase()
    if request.method == "POST":
        name = (request.form.get("full_name") or "").strip() or profile["full_name"]
        supabase.table("profiles").update({
            "full_name": name[:120],
            "country": request.form.get("country") or None,
        }).eq("id", profile["id"]).execute()
        flash("Account updated.", "success")
        return redirect(url_for("settings.index"))

    my_apps = []
    if profile.get("is_developer"):
        my_apps = (
            supabase.table("listings").select("id,title")
            .eq("developer_id", profile["id"]).order("created_at", desc=True).execute().data
        )
    return render_template("settings/index.html", profile=profile, countries=COUNTRIES, my_apps=my_apps,
                           close_token=_close_token())


@settings_bp.route("/emails", methods=["POST"])
@login_required
def emails():
    """The switch for attention emails (app/attention.py)."""
    profile = current_profile()
    if not profile:
        return redirect(url_for("settings.index"))
    on = bool(request.form.get("attention_emails"))
    try:
        get_supabase().table("profiles").update({"attention_emails": on}).eq("id", profile["id"]).execute()
    except Exception:
        log.exception("Saving attention_emails failed for %s", profile["id"])
        flash("We couldn't save your email setting just now. Please try again.", "error")
        return redirect(url_for("settings.index") + "#emails")
    flash("We'll email you when something needs your attention." if on
          else "Attention emails are off. You'll still see everything on your dashboard.", "success")
    return redirect(url_for("settings.index") + "#emails")


CLOSE_WORD = "CLOSE"
log = logging.getLogger(__name__)


def _close_token():
    """A per-session token on the close form, so another site can't post it for you."""
    if "close_token" not in session:
        session["close_token"] = secrets.token_urlsafe(16)
    return session["close_token"]


def _signed_in_email():
    """The email of the signed-in user, read before the sign-in is deleted."""
    try:
        user = get_supabase().auth.get_user()
        return (getattr(getattr(user, "user", None), "email", None) or "").strip()
    except Exception:
        return ""


@settings_bp.route("/close", methods=["POST"])
@login_required
def close_account():
    """Close the signed-in account with public.close_account (sql/migration_close_account.sql).

    Shared CrescoPlans stay with the partner; this person becomes "Former member" and
    their sign-in is deleted, so the email can be used to sign up again."""
    profile = current_profile()
    if not profile:
        return redirect(url_for("auth.logout"))
    token = request.form.get("token") or ""
    if not token or not secrets.compare_digest(token, session.get("close_token") or ""):
        flash("Please try again from your Account page.", "error")
        return redirect(url_for("settings.index"))
    if (request.form.get("confirm") or "").strip().upper() != CLOSE_WORD:
        flash(f"To close your account, type {CLOSE_WORD} in the box.", "error")
        return redirect(url_for("settings.index") + "#close-account")

    email = _signed_in_email()
    try:
        get_supabase_admin().rpc("close_account", {"p_profile_id": profile["id"]}).execute()
    except Exception:
        log.exception("close_account failed for %s", profile["id"])
        flash("We couldn't close your account just now. Please try again, or email us.", "error")
        return redirect(url_for("settings.index"))

    if email:
        emailer.send(email, "Your Crescopus account has been closed",
                     "Your Crescopus account has been closed, as you asked.\n\n"
                     "Your sign-in, badges and profile details have been removed, and your cards are "
                     "no longer shown. Any CrescoPlans you shared have ended and stay, read-only, with "
                     "the other person, where you appear as \"Former member\".\n\n"
                     "This can't be undone. You're welcome to sign up again with the same email, but "
                     "that creates a new account with no access to your old CrescoPlans: "
                     f"{external_url('auth.signup')}\n\n"
                     "If you didn't ask for this, reply to this email straight away.\n\n"
                     "Crescopus, by Crescodigo Limited")
    session.clear()
    flash("Your account has been closed. Thank you for using Crescopus.", "success")
    return redirect(url_for("index"))
