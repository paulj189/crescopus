"""Terms of Use, Privacy Notice and Refund Policy, under Crescodigo Limited (as Crescontent)."""
from flask import Blueprint, render_template

legal_bp = Blueprint("legal", __name__)

LAST_UPDATED = "23 December 2026"
CONTACT_EMAIL = "info@crescodigo.com"
CONTACT_PHONE = "+44 7380 721039"
# Change-of-mind refund window. Paddle requires 14 to 90 days.
REFUND_DAYS = 14
# Free account trial once the founder period closes (spec phase 9). No card needed.
ACCOUNT_TRIAL_DAYS = 30


@legal_bp.app_context_processor
def _legal_details():
    return {"legal_updated": LAST_UPDATED, "legal_email": CONTACT_EMAIL, "legal_phone": CONTACT_PHONE,
            "refund_days": REFUND_DAYS, "trial_days": ACCOUNT_TRIAL_DAYS}


@legal_bp.route("/terms")
def terms():
    return render_template("legal/terms.html")


@legal_bp.route("/privacy")
def privacy():
    return render_template("legal/privacy.html")


@legal_bp.route("/refunds")
def refunds():
    return render_template("legal/refunds.html")
