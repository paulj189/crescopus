"""Browse: card grid for Builders & Opuses and for Growers, plus the profile popups.

Each card opens a popup. The popup is the same HTML as the full-page view
(/browse/opus/<id> or /browse/grower/<id>), fetched with ?partial=1, so the
links still work without JavaScript and can be shared or bookmarked.
"""
import re
import zlib

from flask import Blueprint, render_template, request, url_for, abort, redirect, flash, current_app

from app.extensions import get_supabase
from app.utils import (
    current_profile, get_verifications, get_id_verified_ids, login_required,
    clean_list_html, clean_pitch_html, tags_from_form,
)
from app.constants import ACTIVE_STATUSES, OPEN_STATUSES, VERIFICATION_LABELS
from app import listing_types, tags

browse_bp = Blueprint("browse", __name__, url_prefix="/browse")

PAGE_SIZE = 60
TINTS = ["#1E8A4C", "#8C6118", "#3F6238", "#17231A", "#6E4A11", "#2F5D4A"]


# ---------- small helpers ----------

def _initials(name):
    parts = [p for p in re.split(r"[\s.]+", name or "") if p]
    if not parts:
        return "?"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[-1][0]).upper()


def _tint(seed):
    return TINTS[zlib.crc32(str(seed).encode()) % len(TINTS)]


def _clean_search(q):
    # Letters, numbers, spaces and hyphens only — keeps the database filter safe.
    return re.sub(r"[^\w\s-]", "", q or "").strip()[:60]


def _labels(slugs):
    names = tags.labels()
    return [names.get(s, s) for s in (slugs or [])]


def _wants_partial():
    return request.args.get("partial") == "1" or request.headers.get("X-Requested-With") == "fetch"


def _short(text, limit=140):
    text = (text or "").strip()
    return text if len(text) <= limit else text[: limit - 1].rsplit(" ", 1)[0] + "…"


# ---------- browse grid ----------

def _live_types(supabase, chosen=()):
    """[(type, label)] for the type filter: only types with something listed, so nobody
    filters down to an empty page, plus any already ticked. Empty if there's no choice to make."""
    rows = supabase.table("listings").select("listing_type").is_("withdrawn_at", "null").execute().data
    live = {listing_types.type_of(r) for r in rows} | set(chosen)
    return [(t, label) for t, label in listing_types.LISTING_TYPES if t in live] if len(live) > 1 else []


def active_plan_counts(listing_ids):
    """How many active CrescoPlans each listing has. Partnerships are private to the two partners
    (RLS), so this reads only listing_id and status with the server's own key and returns
    counts, never who the partners are. Paused and ended plans aren't counted."""
    if not listing_ids:
        return {}
    from app.extensions import get_supabase_admin
    try:
        rows = (get_supabase_admin().table("partnerships").select("listing_id,status")
                .in_("listing_id", list(listing_ids)).in_("status", list(ACTIVE_STATUSES)).execute().data)
    except Exception:  # noqa: BLE001 - a missing count must never break browsing
        return {}
    counts = {}
    for r in rows:
        counts[r["listing_id"]] = counts.get(r["listing_id"], 0) + 1
    return counts


def browse_tabs(profile):
    """The browse tabs this person may see, in order. Growers look for builders and builders
    look for growers; same-role browsing needs SAME_ROLE_BROWSE. Visitors, and people who are
    both, see both."""
    if not profile or current_app.config.get("SAME_ROLE_BROWSE"):
        return ["builders", "growers"]
    tabs = []
    if profile.get("is_grower"):
        tabs.append("builders")
    if profile.get("is_developer"):
        tabs.append("growers")
    return tabs or ["builders", "growers"]


@browse_bp.route("/")
def index():
    tabs = browse_tabs(current_profile())
    wanted = request.args.get("tab") or ("growers" if tabs == ["growers"] else "builders")
    tab = wanted if wanted in tabs else tabs[0]
    q = _clean_search(request.args.get("q"))
    verified_only = request.args.get("verified") == "1"

    if tab == "builders":
        needs_options, offers_options = tags.builder_needs(), tags.builder_offers()
    else:
        needs_options, offers_options = tags.grower_needs(), tags.grower_offers()
    need_slugs = {s for s, _ in needs_options}
    offer_slugs = {s for s, _ in offers_options}
    needs = [n for n in request.args.getlist("need") if n in need_slugs]
    offers = [o for o in request.args.getlist("offer") if o in offer_slugs]
    types = [t for t in request.args.getlist("type") if t in listing_types.TYPE_LABELS] if tab == "builders" else []

    supabase = get_supabase()
    verified_ids = get_id_verified_ids(supabase) if verified_only else None

    type_options = _live_types(supabase, types) if tab == "builders" else []

    cards = []
    if not (verified_only and not verified_ids):
        if tab == "builders":
            query = (supabase.table("listings").select("*, profiles(id, full_name, hero_image_url)")
                     .is_("withdrawn_at", "null"))
            if types:
                query = query.in_("listing_type", types)
            if verified_ids is not None:
                query = query.in_("developer_id", verified_ids)
            if needs:
                query = query.ov("needs_tags", needs)
            if offers:
                query = query.ov("offers_tags", offers)
            if q:
                query = query.or_(f"title.ilike.*{q}*,tagline.ilike.*{q}*,category.ilike.*{q}*")
            rows = query.order("created_at", desc=True).limit(PAGE_SIZE).execute().data
            badges = get_verifications(supabase, [r["developer_id"] for r in rows])
            plan_counts = active_plan_counts([r["id"] for r in rows])
            for r in rows:
                builder = r.get("profiles") or {}
                cards.append({
                    "name": r["title"],
                    "type": listing_types.type_label(r),
                    "by": f"Builder · {builder.get('full_name') or 'Unknown'}",
                    "pitch": _short(r.get("tagline") or r.get("description")),
                    "image": r.get("hero_image_url"),
                    "initials": _initials(r["title"]),
                    "tint": _tint(r["id"]),
                    "verified": "id" in badges.get(r["developer_id"], set()),
                    "needs": _labels(r.get("needs_tags")),
                    "offers": _labels(r.get("offers_tags")),
                    "url": url_for("browse.app_detail", listing_id=r["id"]),
                    "active_plans": plan_counts.get(r["id"], 0),
                })
        else:
            query = (supabase.table("profiles").select("*").eq("is_grower", True)
                     .is_("grower_withdrawn_at", "null"))
            if verified_ids is not None:
                query = query.in_("id", verified_ids)
            if needs:
                query = query.ov("needs_tags", needs)
            if offers:
                query = query.ov("offers_tags", offers)
            if q:
                query = query.or_(f"full_name.ilike.*{q}*,bio.ilike.*{q}*")
            rows = query.order("created_at", desc=True).limit(PAGE_SIZE).execute().data
            badges = get_verifications(supabase, [r["id"] for r in rows])
            for r in rows:
                cards.append({
                    "name": r["full_name"] or "Unnamed grower",
                    "by": "Grower",
                    "pitch": _short(r.get("bio")),
                    "image": r.get("hero_image_url"),
                    "initials": _initials(r["full_name"]),
                    "tint": _tint(r["id"]),
                    "verified": "id" in badges.get(r["id"], set()),
                    "needs": _labels(r.get("needs_tags")),
                    "offers": _labels(r.get("offers_tags")),
                    "url": url_for("browse.grower_detail", grower_id=r["id"]),
                })

    return render_template(
        "browse/index.html",
        tab=tab, q=q, verified_only=verified_only,
        needs=needs, offers=offers, types=types, type_options=type_options,
        needs_options=needs_options, offers_options=offers_options,
        cards=cards, tabs=tabs,
    )


# ---------- popups / full pages ----------

def _render_detail(partial_template, **ctx):
    if _wants_partial():
        return render_template(partial_template, **ctx)
    return render_template("browse/detail_page.html", partial_template=partial_template, **ctx)


def other_apps(supabase, listing):
    """The builder's other live listings, newest first, for "More from this builder"."""
    rows = (supabase.table("listings").select("id,title,tagline,hero_image_url,listing_type")
            .eq("developer_id", listing["developer_id"]).is_("withdrawn_at", "null")
            .order("created_at", desc=True).limit(12).execute().data)
    return [dict(r, initials=_initials(r["title"]), tint=_tint(r["id"])) for r in rows if r["id"] != listing["id"]]


def _founder_badge(profile_id, column):
    """["Founder member"] for founders, else []. column is "founder" on a builder's cards
    and "grower_founder" on a grower's card (both on billing_accounts)."""
    try:
        from app import billing
        return ["Founder member"] if billing.account(profile_id).get(column) else []
    except Exception:  # noqa: BLE001  (before sql/migration_billing.sql runs)
        return []


def app_card(supabase, listing_id):
    """Everything an Opus's card shows (the Opus, its builder, badges and other listings), or None."""
    # One round trip: the Opus, its builder and the builder's badges together.
    rows = (supabase.table("listings")
            .select("*, profiles(*, profile_verifications(kind))")
            .eq("id", listing_id).execute().data)
    if not rows:
        return None
    listing = rows[0]
    builder = listing.pop("profiles", None) or {"id": listing["developer_id"], "full_name": "Unknown"}
    badges = {v["kind"] for v in builder.pop("profile_verifications", None) or []}
    return dict(
        listing=listing, builder=builder,
        builder_initials=_initials(builder.get("full_name")), builder_tint=_tint(builder["id"]),
        # Founder goes last: the popups put the ID-verified tick on the first badge.
        badges=[VERIFICATION_LABELS[k] for k in VERIFICATION_LABELS if k in badges]
        + _founder_badge(builder["id"], "founder"),
        id_verified="id" in badges,
        other_apps=other_apps(supabase, listing),
        active_plans=active_plan_counts([listing_id]).get(listing_id, 0),
    )


def grower_card(supabase, grower_id):
    """Everything the grower card shows, or None."""
    rows = (supabase.table("profiles").select("*, profile_verifications(kind)")
            .eq("id", grower_id).eq("is_grower", True).execute().data)
    if not rows:
        return None
    grower = rows[0]
    badges = {v["kind"] for v in grower.pop("profile_verifications", None) or []}
    return dict(
        grower=grower,
        initials=_initials(grower.get("full_name")), tint=_tint(grower_id),
        badges=[VERIFICATION_LABELS[k] for k in VERIFICATION_LABELS if k in badges]
        + _founder_badge(grower_id, "grower_founder"),
        id_verified="id" in badges,
    )


@browse_bp.route("/app/<listing_id>")
@browse_bp.route("/app/<listing_id>/<any(edit, withdraw):page>")
def old_app_link(listing_id, page=None):
    """Links from when every listing was an app. Shared and bookmarked ones still work."""
    endpoint = {"edit": "browse.edit_app_card", "withdraw": "browse.withdraw_app_card"}.get(page, "browse.app_detail")
    partial = "1" if _wants_partial() else None
    return redirect(url_for(endpoint, listing_id=listing_id, partial=partial), code=301)


@browse_bp.route("/opus/<listing_id>")
def app_detail(listing_id):
    supabase = get_supabase()
    ctx = app_card(supabase, listing_id)
    if not ctx:
        abort(404)
    listing = ctx["listing"]

    viewer = current_profile()
    action = {"kind": "login"}
    if viewer:
        if viewer["id"] == listing["developer_id"]:
            action = {"kind": "owner"}
        elif listing.get("withdrawn_at"):
            existing = (
                supabase.table("partnerships").select("id")
                .eq("listing_id", listing_id).eq("grower_id", viewer["id"]).execute().data
            )
            action = {"kind": "open", "partnership_id": existing[0]["id"]} if existing else {"kind": "withdrawn"}
        elif viewer.get("is_grower") and viewer.get("grower_withdrawn_at"):
            action = {"kind": "self_withdrawn"}
        elif viewer.get("is_grower"):
            from app.connection_requests.routes import connection_state
            state = connection_state(supabase, listing_id, viewer["id"], viewer["id"])
            action = {"kind": {"sent": "pending"}.get(state["kind"], state["kind"]),
                      "partnership_id": state.get("partnership_id"),
                      "request_id": (state.get("request") or {}).get("id")}
        else:
            action = {"kind": "none"}
    elif listing.get("withdrawn_at"):
        action = {"kind": "withdrawn"}

    return _render_detail("browse/_app_popup.html", action=action, **ctx)


@browse_bp.route("/grower/<grower_id>")
def grower_detail(grower_id):
    supabase = get_supabase()
    ctx = grower_card(supabase, grower_id)
    if not ctx:
        abort(404)
    grower = ctx["grower"]

    viewer = current_profile()
    action = {"kind": "login"}
    my_listings = []
    if viewer:
        if viewer["id"] == grower_id:
            action = {"kind": "owner"}
        elif grower.get("grower_withdrawn_at"):
            action = {"kind": "withdrawn"}
        elif viewer.get("is_developer"):
            my_listings = (
                supabase.table("listings").select("id,title")
                .eq("developer_id", viewer["id"]).is_("withdrawn_at", "null")
                .order("created_at", desc=True).execute().data
            )
            if my_listings:
                from app.connection_requests.routes import connection_state
                for l in my_listings:
                    l["state"] = connection_state(supabase, l["id"], grower_id, viewer["id"])
                action = {"kind": "connect"}
            else:
                action = {"kind": "need_listing"}
        else:
            action = {"kind": "none"}
    elif grower.get("grower_withdrawn_at"):
        action = {"kind": "withdrawn"}

    return _render_detail("browse/_grower_popup.html", action=action, my_listings=my_listings, **ctx)


# ---------- Edit card (owner only) ----------
# One editor laid out like the popup, with a live preview of the browse card.
# Growers edit their own card; builders edit one card per Opus.

UPLOAD_TYPES = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}
UPLOAD_MAX_BYTES = 2 * 1024 * 1024


def _sniff_image(data):
    """The real type from the file's first bytes, so a renamed file can't slip through."""
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


@browse_bp.route("/upload-image", methods=["POST"])
@login_required
def upload_image():
    """Stores a card photo or an image in a pitch, for the signed-in owner only."""
    from flask import jsonify
    from app.extensions import get_supabase_admin
    import uuid

    profile = current_profile()
    upload_id = (request.form.get("upload_id") or "").strip()
    if not profile or not upload_id:
        return jsonify(error="Please sign in again and retry."), 403
    allowed = upload_id == profile["id"]
    if not allowed:
        allowed = bool(get_supabase().table("listings").select("id").eq("id", upload_id)
                       .eq("developer_id", profile["id"]).execute().data)
    if not allowed:
        return jsonify(error="You can only add images to your own cards."), 403

    f = request.files.get("file")
    data = f.read(UPLOAD_MAX_BYTES + 1) if f else b""
    if not data:
        return jsonify(error="No image was received. Please try again."), 400
    if len(data) > UPLOAD_MAX_BYTES:
        return jsonify(error="That image is over 2MB. Try a smaller one."), 400
    ctype = _sniff_image(data)
    if ctype not in UPLOAD_TYPES:
        return jsonify(error="Please upload a JPG, PNG or WebP image."), 400

    path = f"{upload_id}/{uuid.uuid4()}.{UPLOAD_TYPES[ctype]}"
    try:
        bucket = get_supabase_admin().storage.from_("listing-media")
        bucket.upload(path, data, {"content-type": ctype})
        url = bucket.get_public_url(path)
    except Exception:  # noqa: BLE001
        return jsonify(error="Upload failed. Please try again."), 502
    return jsonify(url=url.rstrip("?"))


def _clean_url(url):
    url = (url or "").strip()
    return url if url.startswith(("https://", "http://")) else None


@browse_bp.route("/card/edit", methods=["GET", "POST"])
@login_required
def edit_my_card():
    """A grower's own card. Builders are sent to their Opus cards instead."""
    profile = current_profile()
    if not profile:
        abort(403)
    if not profile.get("is_grower"):
        supabase = get_supabase()
        apps = (supabase.table("listings").select("id").eq("developer_id", profile["id"])
                .order("created_at", desc=True).limit(1).execute().data)
        if apps:
            return redirect(url_for("browse.edit_app_card", listing_id=apps[0]["id"]))
        flash("Your card is made when you list your Opus: an app, product, service or business.", "success")
        return redirect(url_for("listings.new"))

    if request.method == "POST":
        name = (request.form.get("full_name") or "").strip()
        if not name:
            flash("Please add your name.", "error")
            return redirect(url_for("browse.edit_my_card"))
        card = {
            "full_name": name[:120],
            "bio": (request.form.get("bio") or "").strip()[:200] or None,
            "pitch_html": clean_pitch_html(request.form.get("pitch_html")),
            "hero_image_url": _clean_url(request.form.get("hero_image_url")),
            "needs_html": clean_list_html(request.form.get("needs_html")),
            "offers_html": clean_list_html(request.form.get("offers_html")),
            "needs_tags": tags_from_form(request.form, "needs_tags", tags.all_slugs("support")),
            "offers_tags": tags_from_form(request.form, "offers_tags", tags.all_slugs("growth")),
        }
        get_supabase().table("profiles").update(card).eq("id", profile["id"]).execute()
        try:
            from app import billing
            billing.ensure_grower_founder({**profile, **card})
        except Exception:  # noqa: BLE001  (the card is saved; the badge can wait for Home)
            current_app.logger.exception("Couldn't check founder status for %s", profile["id"])
        flash("Card saved.", "success")
        return redirect(url_for("browse.edit_my_card"))

    badges = get_verifications(get_supabase(), [profile["id"]]).get(profile["id"], set())
    return render_template(
        "browse/edit_card.html", kind="grower",
        person=profile, listing=None,
        needs_options=tags.grower_needs(keep=profile.get("needs_tags")),
        offers_options=tags.grower_offers(keep=profile.get("offers_tags")),
        id_verified="id" in badges,
        tint=_tint(profile["id"]), view_url=url_for("browse.grower_detail", grower_id=profile["id"]),
    )


@browse_bp.route("/opus/<listing_id>/edit", methods=["GET", "POST"])
@login_required
def edit_app_card(listing_id):
    profile = current_profile()
    supabase = get_supabase()
    rows = supabase.table("listings").select("*").eq("id", listing_id).execute().data
    if not rows or not profile or rows[0]["developer_id"] != profile["id"]:
        flash("Only the builder of this Opus can edit its card.", "error")
        return redirect(url_for("browse.index"))
    listing = rows[0]

    if request.method == "POST":
        name = (request.form.get("full_name") or "").strip()
        title = (request.form.get("title") or "").strip()
        if not name or not title:
            flash("Please add your name and your Opus's name.", "error")
            return redirect(url_for("browse.edit_app_card", listing_id=listing_id))
        supabase.table("profiles").update({
            "full_name": name[:120],
            "pitch_html": clean_pitch_html(request.form.get("person_pitch_html")),
            "hero_image_url": _clean_url(request.form.get("person_image_url")),
        }).eq("id", profile["id"]).execute()

        store_urls = dict(listing.get("store_urls") or {})
        app_url = _clean_url(request.form.get("app_url"))
        if app_url:
            store_urls["website"] = app_url
        else:
            store_urls.pop("website", None)
        kind = request.form.get("listing_type")
        if kind not in listing_types.TYPE_LABELS:
            kind = listing_types.type_of(listing)
        supabase.table("listings").update({
            "title": title[:120],
            "tagline": (request.form.get("tagline") or "").strip()[:160] or None,
            "category": (request.form.get("category") or "").strip()[:60] or None,
            **listing_types.fields_from_form(request.form, kind, platform=listing.get("platform")),
            "hero_image_url": _clean_url(request.form.get("app_image_url")),
            "pitch_html": clean_pitch_html(request.form.get("app_pitch_html")),
            "store_urls": store_urls,
            "needs_html": clean_list_html(request.form.get("needs_html")),
            "offers_html": clean_list_html(request.form.get("offers_html")),
            "needs_tags": listing_types.allowed_tags(
                tags_from_form(request.form, "needs_tags", tags.all_slugs("growth")), kind),
            "offers_tags": tags_from_form(request.form, "offers_tags", tags.all_slugs("support")),
        }).eq("id", listing_id).execute()
        flash("Card saved.", "success")
        return redirect(url_for("browse.edit_app_card", listing_id=listing_id))

    badges = get_verifications(supabase, [profile["id"]]).get(profile["id"], set())
    platforms = list(listing_types.PLATFORMS)
    if listing.get("platform") and listing["platform"] not in dict(platforms):
        platforms.insert(0, (listing["platform"], listing["platform"]))
    return render_template(
        "browse/edit_card.html", kind="app", type_only_tags=listing_types.TYPE_ONLY_TAGS,
        person=profile, listing=listing, platforms=platforms,
        app_url=(listing.get("store_urls") or {}).get("website", ""),
        needs_options=tags.builder_needs(keep=listing.get("needs_tags")),
        offers_options=tags.builder_offers(keep=listing.get("offers_tags")),
        id_verified="id" in badges,
        tint=_tint(listing_id), person_tint=_tint(profile["id"]),
        view_url=url_for("browse.app_detail", listing_id=listing_id),
    )


# ---------- Withdraw / restore / delete a card (owner only) ----------
# A card with no history can be deleted outright. Any other card is withdrawn:
# hidden from browsing, its pending requests declined, and the partnerships
# the person ticks are ended. Plans and ledgers stay with both people.

def _rpc_error(err):
    msg = getattr(err, "message", None) or str(err)
    if err.args and isinstance(err.args[0], dict):
        msg = err.args[0].get("message", msg)
    return msg


def _card_situation(supabase, profile, listing=None):
    """Active partnerships (with the other person's name), pending requests and
    whether the card has any history at all."""
    if listing:
        parts = (supabase.table("partnerships").select("id,status,grower_id,developer_id,listing_id")
                 .eq("listing_id", listing["id"]).execute().data)
        reqs = supabase.table("connection_requests").select("id,status").eq("listing_id", listing["id"]).execute().data
    else:
        parts = (supabase.table("partnerships").select("id,status,grower_id,developer_id,listing_id")
                 .eq("grower_id", profile["id"]).execute().data)
        reqs = supabase.table("connection_requests").select("id,status").eq("grower_id", profile["id"]).execute().data
    active = [p for p in parts if p["status"] in OPEN_STATUSES]  # withdrawing a card ends paused plans too
    others = {p["developer_id"] if p["grower_id"] == profile["id"] else p["grower_id"] for p in active}
    names = {r["id"]: r["full_name"] for r in (supabase.table("profiles").select("id,full_name")
             .in_("id", list(others)).execute().data if others else [])}
    titles = {}
    if active and not listing:
        titles = {r["id"]: r["title"] for r in (supabase.table("listings").select("id,title")
                  .in_("id", list({p["listing_id"] for p in active})).execute().data)}
    for p in active:
        other = p["developer_id"] if p["grower_id"] == profile["id"] else p["grower_id"]
        p["with"] = names.get(other) or "your partner"
        p["title"] = listing["title"] if listing else titles.get(p["listing_id"], "an Opus")
    return {"active": active,
            "pending": sum(1 for r in reqs if r["status"] == "pending"),
            "has_history": bool(parts or reqs)}


def _do_withdraw(supabase, situation, listing_id, back_url):
    """Handle the withdraw form. Returns a redirect on success, else None."""
    active_ids = {p["id"] for p in situation["active"]}
    end_ids = [i for i in request.form.getlist("end_ids") if i in active_ids]
    reason = (request.form.get("reason") or "").strip()[:1000]
    if end_ids and not reason:
        flash("Please give a short reason. The partners whose partnerships end will see it.", "error")
        return None
    try:
        result = supabase.rpc("withdraw_card", {"p_listing_id": listing_id, "p_end_ids": end_ids,
                                                "p_reason": reason or None}).execute().data or {}
    except Exception as err:  # noqa: BLE001
        flash(_rpc_error(err), "error")
        return None
    bits = ["Your card has been withdrawn and no longer appears on Crescopus."]
    if result.get("ended"):
        n = result["ended"]
        bits.append(f"{n} partnership{'' if n == 1 else 's'} ended; plans and ledgers stay available, read-only.")
    if result.get("declined"):
        n = result["declined"]
        bits.append(f"{n} pending request{'' if n == 1 else 's'} declined.")
    flash(" ".join(bits) + " You can restore the card from your dashboard.", "success")
    return redirect(back_url)


@browse_bp.route("/opus/<listing_id>/withdraw", methods=["GET", "POST"])
@login_required
def withdraw_app_card(listing_id):
    profile = current_profile()
    supabase = get_supabase()
    rows = supabase.table("listings").select("*").eq("id", listing_id).execute().data
    if not rows or not profile or rows[0]["developer_id"] != profile["id"]:
        flash("Only the builder of this Opus can withdraw or delete its card.", "error")
        return redirect(url_for("dashboard.index"))
    listing = rows[0]
    situation = _card_situation(supabase, profile, listing)

    if request.method == "POST":
        if request.form.get("action") == "delete":
            try:
                supabase.rpc("delete_listing", {"p_listing_id": listing_id}).execute()
                flash(f"{listing['title']} has been deleted.", "success")
                return redirect(url_for("dashboard.index"))
            except Exception as err:  # noqa: BLE001
                flash(_rpc_error(err), "error")
        else:
            done = _do_withdraw(supabase, situation, listing_id, url_for("dashboard.index"))
            if done:
                return done

    return render_template("browse/withdraw.html", kind="app", listing=listing,
                           card_name=listing["title"], **situation)


@browse_bp.route("/card/withdraw", methods=["GET", "POST"])
@login_required
def withdraw_my_card():
    profile = current_profile()
    if not profile or not profile.get("is_grower"):
        flash("Builders withdraw each card from the card's own page.", "error")
        return redirect(url_for("dashboard.index"))
    supabase = get_supabase()
    situation = _card_situation(supabase, profile)
    if request.method == "POST":
        done = _do_withdraw(supabase, situation, None, url_for("dashboard.index"))
        if done:
            return done
    return render_template("browse/withdraw.html", kind="grower", listing=None,
                           card_name=profile.get("full_name") or "your card", **situation)


@browse_bp.route("/opus/<listing_id>/restore", methods=["POST"])
@login_required
def restore_app_card(listing_id):
    try:
        get_supabase().rpc("restore_card", {"p_listing_id": listing_id}).execute()
        flash("Card restored. It's back on Crescopus.", "success")
    except Exception as err:  # noqa: BLE001
        flash(_rpc_error(err), "error")
    return redirect(url_for("dashboard.index"))


@browse_bp.route("/card/restore", methods=["POST"])
@login_required
def restore_my_card():
    try:
        get_supabase().rpc("restore_card", {"p_listing_id": None}).execute()
        flash("Card restored. It's back on Crescopus.", "success")
    except Exception as err:  # noqa: BLE001
        flash(_rpc_error(err), "error")
    return redirect(url_for("dashboard.index"))
