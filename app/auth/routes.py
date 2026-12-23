import os
import uuid

from flask import Blueprint, current_app, render_template, request, redirect, url_for, session, flash, g
from supabase import create_client
from app.extensions import get_supabase, get_supabase_admin
from app import emailer
from app.constants import COUNTRIES
from app.utils import external_url

auth_bp = Blueprint("auth", __name__, url_prefix="/auth", template_folder="../templates/auth")


@auth_bp.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]
        full_name = request.form.get("full_name", "")
        country = request.form.get("country", "")
        role = request.form.get("role")

        if role not in ("developer", "grower"):
            flash("Please choose whether you're a builder or a grower.", "error")
            return render_template("auth/signup.html", countries=COUNTRIES)

        is_developer = role == "developer"
        is_grower = role == "grower"
        bio = request.form.get("bio", "").strip()

        supabase = get_supabase()
        result = supabase.auth.sign_up({
            "email": email,
            "password": password,
            "options": {
                "data": {
                    "full_name": full_name,
                    "is_developer": is_developer,
                    "is_grower": is_grower,
                    "country": country,
                    "bio": bio,
                }
            },
        })

        if result.user is None:
            flash("Couldn't create that account — check your details and try again.", "error")
            return render_template("auth/signup.html", countries=COUNTRIES)

        flash(f"Nearly done: we've sent a confirmation link to {email}. Click it to confirm your email, "
              "then log in. Can't find it? Check your spam folder, or ask for a new one when you log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/signup.html", countries=COUNTRIES)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        supabase = get_supabase()
        try:
            result = supabase.auth.sign_in_with_password({"email": email, "password": password})
        except Exception as exc:  # noqa: BLE001
            if _email_not_confirmed(exc):
                flash("Please confirm your email first. Check your inbox (and spam folder) for the link "
                      "we sent when you signed up.", "error")
                return render_template("auth/login.html", unconfirmed_email=email.strip()[:254])
            flash("Incorrect email or password.", "error")
            return render_template("auth/login.html")

        session["access_token"] = result.session.access_token
        session["refresh_token"] = result.session.refresh_token
        session["user_id"] = result.user.id

        return redirect(url_for("dashboard.index"))

    return render_template("auth/login.html")


def _email_not_confirmed(exc):
    """True if Supabase refused the login only because the email isn't confirmed yet.
    Supabase checks the password first, so this never reveals whether an account exists."""
    return (getattr(exc, "code", None) == "email_not_confirmed"
            or "email not confirmed" in str(getattr(exc, "message", None) or exc).lower())


@auth_bp.route("/resend-confirmation", methods=["POST"])
def resend_confirmation():
    """Send the sign-up confirmation email again. The same reply whatever happens."""
    email = (request.form.get("email") or "").strip()[:254]
    if email:
        try:
            _fresh_client().auth.resend({"type": "signup", "email": email})
        except Exception:  # noqa: BLE001  rate limit, unknown or already-confirmed address
            current_app.logger.info("Confirmation email not resent")
    flash("If that account is waiting to be confirmed, we've sent a new confirmation link. "
          "Click it, then log in.", "success")
    return redirect(url_for("auth.login"))


# ---------------------------------------------------------------------------
# Forgot password and reset. Supabase Auth sends the reset email; its "Reset
# Password" template must link to
#   {{ .RedirectTo }}?token_hash={{ .TokenHash }}&type=recovery
# so the link opens /auth/reset here (see md/EMAIL_SETUP.md).
# ---------------------------------------------------------------------------

MIN_PASSWORD = 8

WEAK_PASSWORD = {
    "pwned": "That password has appeared in a data breach, so it isn't safe to use. Please choose a different one.",
    "length": "That password is too short. Please use at least 8 characters.",
    "characters": "Please use a password with upper and lower case letters and at least one number.",
}


def _password_problem(exc):
    """A friendly message if Supabase rejected the password as weak, else None."""
    if getattr(exc, "code", None) != "weak_password" and exc.__class__.__name__ != "AuthWeakPasswordError":
        return None
    for reason in getattr(exc, "reasons", None) or []:
        if reason in WEAK_PASSWORD:
            return WEAK_PASSWORD[reason]
    return "That password isn't strong enough. Please choose a different one."


@auth_bp.route("/forgot", methods=["GET", "POST"])
def forgot():
    """Ask for a password reset email. The same reply whether or not the account exists."""
    if request.method == "POST":
        email = (request.form.get("email") or "").strip()[:254]
        if email:
            try:
                _fresh_client().auth.reset_password_for_email(email, {"redirect_to": external_url("auth.reset")})
            except Exception:  # noqa: BLE001  unknown address, rate limit: same reply either way
                current_app.logger.info("Password reset request not sent")
        flash("If there's an account for that email, we've sent a link to reset your password. "
              "It works once and expires after an hour.", "success")
        return redirect(url_for("auth.login"))
    return render_template("auth/forgot.html", email=(request.args.get("email") or "")[:254])


@auth_bp.route("/reset", methods=["GET", "POST"])
def reset():
    """Choose a new password from the emailed link (?token_hash=...&type=recovery).
    The link is only used when the form is submitted, so email scanners that open
    links can't use it up."""
    token_hash = (request.values.get("token_hash") or "").strip()
    if not token_hash:
        flash("That reset link isn't valid. Please ask for a new one.", "error")
        return redirect(url_for("auth.forgot"))
    if request.method == "POST":
        password = request.form.get("password") or ""
        if len(password) < MIN_PASSWORD:
            flash(f"Please use at least {MIN_PASSWORD} characters.", "error")
            return render_template("auth/reset.html", token_hash=token_hash)
        if password != (request.form.get("confirm") or ""):
            flash("The two passwords don't match.", "error")
            return render_template("auth/reset.html", token_hash=token_hash)
        client = _fresh_client()
        try:
            verified = client.auth.verify_otp({"token_hash": token_hash, "type": "recovery"})
        except Exception:  # noqa: BLE001
            verified = None
        if not verified or not getattr(verified, "session", None):
            flash("That reset link has expired or has already been used. Please ask for a new one.", "error")
            return redirect(url_for("auth.forgot"))
        try:
            client.auth.update_user({"password": password})
        except Exception as exc:  # noqa: BLE001
            # The link is now used up, so a weak password means asking for a new link.
            flash((_password_problem(exc) or "Couldn't change your password.")
                  + " Please ask for a new reset link and try again.", "error")
            return redirect(url_for("auth.forgot"))
        _send_password_changed((getattr(verified.user, "email", None) or "") if verified.user else "")
        session.clear()
        flash("Your password has been changed. Please log in.", "success")
        return redirect(url_for("auth.login"))
    return render_template("auth/reset.html", token_hash=token_hash)


def _send_password_changed(email):
    """A heads-up after a reset, so someone whose account was taken over finds out."""
    if not email:
        return
    emailer.send(email, "Your Crescopus password has been changed",
                 "The password for your Crescopus account was just changed using a reset link.\n\n"
                 "If this was you, there's nothing more to do.\n\n"
                 "If it wasn't, reset your password straight away at "
                 f"{external_url('auth.forgot')} and reply to this email to let us know.\n\n"
                 "Crescopus, by Crescodigo Limited")


@auth_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


# ---------------------------------------------------------------------------
# Social login (Google, LinkedIn, GitHub) through Supabase Auth.
#
# 1. /auth/social/<provider> asks Supabase for the provider's sign-in page and
#    sends the person there. The PKCE "code verifier" is kept in their Flask
#    session so step 2 can prove it started the sign-in.
# 2. The provider sends them back to /auth/callback?code=..., which swaps the
#    code for a Supabase session, the same as a password login.
# 3. Someone new (no Builder/Grower role yet) is sent to /auth/finish once.
#
# An existing email-and-password account with the same verified email is
# signed straight in: Supabase links the identities automatically.
# ---------------------------------------------------------------------------

PROVIDERS = {
    "google": ("google", "Google"),
    "linkedin": ("linkedin_oidc", "LinkedIn"),
    "github": ("github", "GitHub"),
}


def _enabled_providers():
    """The sign-in options switched on, in display order. LinkedIn follows LINKEDIN_LOGIN."""
    from flask import current_app

    return [k for k in PROVIDERS if k != "linkedin" or current_app.config.get("LINKEDIN_LOGIN", True)]


PHOTO_TYPES = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}
PHOTO_MAX_BYTES = 2 * 1024 * 1024


@auth_bp.app_context_processor
def _social_logos():
    """Each provider's official logo, if it's been saved in static/img/social/
    as google, linkedin or github (.svg or .png). Missing ones are simply left off."""
    from flask import current_app

    def social_logo(provider):
        folder = os.path.join(current_app.static_folder, "img", "social")
        for ext in ("svg", "png"):
            if os.path.isfile(os.path.join(folder, f"{provider}.{ext}")):
                return url_for("static", filename=f"img/social/{provider}.{ext}")
        return None
    providers = [(k, PROVIDERS[k][1]) for k in _enabled_providers()]
    return {"social_logo": social_logo, "social_providers": providers}


def _fresh_client():
    """A client with no signed-in user, used only for the sign-in handshake."""
    return create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_PUBLISHABLE_KEY"])


def _callback_url():
    return external_url("auth.oauth_callback")


def _start_session(auth_session, user):
    session["access_token"] = auth_session.access_token
    session["refresh_token"] = auth_session.refresh_token
    session["user_id"] = user.id
    g.pop("current_profile", None)
    g.pop("supabase_client", None)


@auth_bp.route("/social/<provider>")
def social_start(provider):
    if provider not in _enabled_providers():
        flash("That sign-in option isn't available.", "error")
        return redirect(url_for("auth.login"))
    supabase_name, label = PROVIDERS[provider]
    client = _fresh_client()
    try:
        res = client.auth.sign_in_with_oauth({
            "provider": supabase_name,
            "options": {
                "redirect_to": _callback_url(),
                # Google: always show the account picker, rather than silently
                # reusing whichever Google account was used last.
                **({"query_params": {"prompt": "select_account"}} if provider == "google" else {}),
            },
        })
        storage = client.auth._storage
        verifier = storage.get_item(f"{client.auth._storage_key}-code-verifier")
    except Exception:  # noqa: BLE001
        flash(f"Couldn't reach {label} just now. Please try again, or use your email and password.", "error")
        return redirect(url_for("auth.login"))
    session["oauth_verifier"] = verifier
    session["oauth_provider"] = provider
    return redirect(res.url)


@auth_bp.route("/callback")
def oauth_callback():
    provider = session.pop("oauth_provider", None)
    verifier = session.pop("oauth_verifier", None)
    label = PROVIDERS.get(provider, (None, "that service"))[1]

    if request.args.get("error"):
        # Most often the person pressed Cancel on the provider's page.
        flash(f"Sign-in with {label} was cancelled or didn't complete.", "error")
        return redirect(url_for("auth.login"))
    code = request.args.get("code")
    if not code or not verifier:
        flash("That sign-in link has expired. Please try again.", "error")
        return redirect(url_for("auth.login"))

    try:
        res = _fresh_client().auth.exchange_code_for_session({
            "auth_code": code, "code_verifier": verifier, "redirect_to": _callback_url(),
        })
    except Exception:  # noqa: BLE001
        flash(f"Couldn't sign you in with {label}. Please try again.", "error")
        return redirect(url_for("auth.login"))
    if not res.session or not res.user:
        flash(f"Couldn't sign you in with {label}. Please try again.", "error")
        return redirect(url_for("auth.login"))

    session.clear()
    _start_session(res.session, res.user)
    meta = res.user.user_metadata or {}
    session["social"] = {
        "provider": provider,
        "label": label,
        "name": (meta.get("full_name") or meta.get("name") or "").strip()[:120],
        "photo": meta.get("avatar_url") or meta.get("picture") or "",
    }

    from app.utils import current_profile
    profile = current_profile()
    if profile and (profile.get("is_developer") or profile.get("is_grower")):
        session.pop("social", None)
        return redirect(url_for("dashboard.index"))
    return redirect(url_for("auth.finish"))


def _copy_photo(url, profile_id):
    """Copies the provider's photo into our own storage (LinkedIn's links expire).
    Returns our public URL, or None if it couldn't be fetched."""
    import requests
    if not url.startswith("https://"):
        return None
    try:
        r = requests.get(url, timeout=8, stream=True)
        ctype = (r.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        if r.status_code != 200 or ctype not in PHOTO_TYPES:
            return None
        data = b""
        for chunk in r.iter_content(64 * 1024):
            data += chunk
            if len(data) > PHOTO_MAX_BYTES:
                return None
        if not data:
            return None
        path = f"{profile_id}/{uuid.uuid4()}.{PHOTO_TYPES[ctype]}"
        bucket = get_supabase_admin().storage.from_("listing-media")
        bucket.upload(path, data, {"content-type": ctype})
        return bucket.get_public_url(path)
    except Exception:  # noqa: BLE001
        return None


@auth_bp.route("/finish", methods=["GET", "POST"])
def finish():
    """One-off step after a first social sign-in: Builder or Grower, country, and
    (if offered) using their photo. Email-and-password signups give these up front."""
    from app.utils import current_profile
    if "user_id" not in session:
        return redirect(url_for("auth.login"))
    profile = current_profile()
    if not profile:
        flash("We couldn't find your account. Please try signing in again.", "error")
        return redirect(url_for("auth.logout"))
    if profile.get("is_developer") or profile.get("is_grower"):
        return redirect(url_for("dashboard.index"))

    social = session.get("social") or {}
    can_use_photo = bool(social.get("photo")) and not profile.get("hero_image_url")
    values = {
        "full_name": profile.get("full_name") or social.get("name") or "",
        "country": profile.get("country") or "",
        "role": "", "bio": "", "use_photo": can_use_photo,
    }

    if request.method == "POST":
        values.update(
            full_name=(request.form.get("full_name") or "").strip()[:120],
            country=request.form.get("country") or "",
            role=request.form.get("role") or "",
            bio=(request.form.get("bio") or "").strip()[:2000],
            use_photo=bool(request.form.get("use_photo")),
        )
        errors = []
        if values["role"] not in ("developer", "grower"):
            errors.append("Please choose whether you're a Builder or a Grower.")
        if not values["full_name"]:
            errors.append("Please add your name.")
        if values["country"] not in {code for code, _ in COUNTRIES}:
            errors.append("Please choose your country.")
        if not errors:
            update = {
                "full_name": values["full_name"],
                "country": values["country"],
                "is_developer": values["role"] == "developer",
                "is_grower": values["role"] == "grower",
            }
            if values["bio"]:
                update["bio"] = values["bio"]
            photo_failed = False
            if values["use_photo"] and can_use_photo:
                photo = _copy_photo(social["photo"], profile["id"])
                if photo:
                    update["hero_image_url"] = photo
                else:
                    photo_failed = True
            # Only ever sets a role on an account that doesn't have one yet.
            (get_supabase_admin().table("profiles").update(update)
             .eq("id", profile["id"]).eq("is_developer", False).eq("is_grower", False).execute())
            session.pop("social", None)
            g.pop("current_profile", None)
            flash("Welcome to Crescopus!" + (" We couldn't copy your photo, so you can add one on your card instead."
                                             if photo_failed else ""), "success")
            return redirect(url_for("dashboard.index"))
        for e in errors:
            flash(e, "error")

    return render_template("auth/finish.html", values=values, countries=COUNTRIES,
                           social=social, can_use_photo=can_use_photo)


# Public pages the finish page links to (footer and "By continuing you agree"),
# so people can read them before they finish.
OPEN_BEFORE_FINISH = ("static", "favicon", "legal.terms", "legal.privacy", "legal.refunds", "billing.pricing")


@auth_bp.before_app_request
def _require_finished_profile():
    """Someone who signed in socially but hasn't picked Builder or Grower is sent
    to finish that first, so they never land in the app without a menu."""
    if "user_id" not in session:
        return None
    endpoint = request.endpoint or ""
    if endpoint.startswith("auth.") or endpoint in OPEN_BEFORE_FINISH or not endpoint:
        return None
    from app.utils import current_profile
    profile = current_profile()
    if profile and not (profile.get("is_developer") or profile.get("is_grower")):
        return redirect(url_for("auth.finish"))
    return None
