"""The four kinds of Opus a builder can list: an app, a product, a service or a business.

The type is stored in listings.listing_type (sql/migration_opus_types.sql). It decides which
fields the listing form asks for: platform for apps, where it sells for everything else, and
a location for services and businesses.
"""
DEFAULT_TYPE = "app"
LISTING_TYPES = [("app", "App"), ("product", "Product"), ("service", "Service"), ("business", "Business")]
TYPE_LABELS = dict(LISTING_TYPES)
TYPE_HELP = {
    "app": "A mobile, web or desktop app",
    "product": "Something you sell, physical or digital",
    "service": "Work you do for customers",
    "business": "A small business as a whole",
}

PLATFORMS = [("web", "Web"), ("ios", "iOS"), ("android", "Android"), ("multi", "Multiple")]

SELLS_WHERE_TYPES = ("product", "service", "business")
LOCATION_TYPES = ("service", "business")
# Growth tags that only make sense for one type.
TYPE_ONLY_TAGS = {"app_store_growth": "app"}


def type_of(listing):
    """A listing's type. Listings from before types existed are apps."""
    kind = (listing or {}).get("listing_type")
    return kind if kind in TYPE_LABELS else DEFAULT_TYPE


def type_label(listing):
    return TYPE_LABELS[type_of(listing)]


def details(listing):
    """The short line under a listing's name: its category, then platform or where it sells."""
    kind = type_of(listing)
    platform = listing.get("platform")
    parts = [listing.get("category")]
    if kind == "app":
        parts.append(dict(PLATFORMS).get(platform, platform))
    if kind in SELLS_WHERE_TYPES:
        parts.append(listing.get("sells_where"))
    if kind in LOCATION_TYPES:
        parts.append(listing.get("location"))
    return " · ".join(p for p in parts if p)


def fields_from_form(form, kind, platform=None):
    """The type and its own fields, ready to save. Fields that don't apply are cleared.
    `platform` is what an app already has, kept if the form doesn't send one."""
    def text(name, limit):
        return (form.get(name) or "").strip()[:limit] or None
    return {
        "listing_type": kind,
        "platform": (form.get("platform") or platform) if kind == "app" else None,
        "sells_where": text("sells_where", 120) if kind in SELLS_WHERE_TYPES else None,
        "location": text("location", 120) if kind in LOCATION_TYPES else None,
    }


def allowed_tags(slugs, kind):
    """Drop tags that belong to a different type, such as App Store growth on a service."""
    return [s for s in slugs or [] if TYPE_ONLY_TAGS.get(s, kind) == kind]
