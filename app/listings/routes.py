"""Listing an Opus: an app, product, service or business (see app/listing_types.py)."""
from flask import Blueprint, render_template, request, redirect, url_for, flash
from app.extensions import get_supabase
from app.utils import login_required, current_profile
from app import listing_types

listings_bp = Blueprint("listings", __name__, url_prefix="/listings", template_folder="../templates/listings")


@listings_bp.route("/")
def browse():
    """Old app list: the card-based Browse page replaces it."""
    return redirect(url_for("browse.index"))


@listings_bp.route("/<listing_id>")
def detail(listing_id):
    supabase = get_supabase()
    listing = supabase.table("listings").select("*").eq("id", listing_id).single().execute().data

    profile = current_profile()
    is_owner = bool(profile and listing["developer_id"] == profile["id"])
    if not is_owner:
        # Everyone else sees the card.
        return redirect(url_for("browse.app_detail", listing_id=listing_id))

    pending_requests = []
    if is_owner:
        pending_requests = (
            supabase.table("connection_requests")
            .select("*")
            .eq("listing_id", listing_id)
            .eq("status", "pending")
            .order("created_at", desc=True)
            .execute()
            .data
        )

    names = {}
    if pending_requests:
        ids = list({r["grower_id"] for r in pending_requests} | {r["initiated_by"] for r in pending_requests})
        names = {p["id"]: p["full_name"] for p in supabase.table("profiles").select("id,full_name").in_("id", ids).execute().data}
    for r in pending_requests:
        r["from_name"] = names.get(r["grower_id"], "A grower")
        r["sent_by_me"] = r["initiated_by"] == profile["id"]

    return render_template(
        "listings/detail.html",
        listing=listing,
        is_owner=is_owner,
        pending_requests=pending_requests,
    )


def _new_form(draft):
    return render_template("listings/new.html", draft=draft, platforms=listing_types.PLATFORMS)


@listings_bp.route("/new", methods=["GET", "POST"])
@login_required
def new():
    profile = current_profile()
    if not profile or not profile.get("is_developer"):
        flash("Only Builder accounts can list an Opus.", "error")
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        kind = request.form.get("listing_type")
        if kind not in listing_types.TYPE_LABELS:
            flash("Please choose what you're listing: an app, product, service or business.", "error")
            return _new_form(request.form)
        supabase = get_supabase()
        result = supabase.table("listings").insert({
            "developer_id": profile["id"],
            "title": request.form["title"].strip()[:120],
            "tagline": request.form.get("tagline"),
            "description": request.form.get("description"),
            "category": request.form.get("category"),
            **listing_types.fields_from_form(request.form, kind),
        }).execute()
        listing_id = result.data[0]["id"]
        flash("Listing published. Now finish your card: add a photo, Needs and Offers.", "success")
        return redirect(url_for("browse.edit_app_card", listing_id=listing_id))

    return _new_form({})


@listings_bp.route("/<listing_id>/delete", methods=["GET", "POST"])
@login_required
def delete(listing_id):
    """Old delete page: deleting and withdrawing now share one page."""
    return redirect(url_for("browse.withdraw_app_card", listing_id=listing_id))


@listings_bp.route("/<listing_id>/edit")
@login_required
def edit(listing_id):
    """Old edit page — editing now happens on the card."""
    return redirect(url_for("browse.edit_app_card", listing_id=listing_id))
