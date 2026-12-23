"""Attention emails: when someone's action puts an item under the partner's
"Needs your attention", email the partner straight away.

- Members switch these off in Settings (profiles.attention_emails, on by default).
- Messages: at most one email per conversation until the partner reads it
  (message_email_notices.emailed_at compared with message_reads.last_read_at).
- Never raises: a failed email must never undo or block the action that caused it.

Needs sql/migration_attention_emails.sql. Until it's run, emails still go out
(everyone counts as switched on) but messages aren't throttled."""
import logging

from app import emailer
from app.extensions import get_supabase_admin
from app.utils import current_profile, external_url, datetime_now_iso, _when

log = logging.getLogger(__name__)

FOOTER = ("You're getting this because something in Crescopus needs you. "
          "You can switch these emails off in Settings: {settings}\n\n"
          "Crescopus, by Crescodigo Limited")


def email_of(profile_id):
    """The sign-in email for a profile, from Supabase Auth. '' if there isn't one
    (for example a closed account)."""
    try:
        res = get_supabase_admin().auth.admin.get_user_by_id(profile_id)
        return (getattr(getattr(res, "user", None), "email", None) or "").strip()
    except Exception:  # noqa: BLE001
        return ""


def _profile(profile_id):
    rows = get_supabase_admin().table("profiles").select("*").eq("id", profile_id).execute().data
    return rows[0] if rows else None


def _send(recipient_id, subject, intro, link):
    """Email one member, if they want attention emails. True if the email was accepted."""
    person = _profile(recipient_id)
    if not person or person.get("attention_emails") is False or person.get("closed_at"):
        return False
    to = email_of(recipient_id)
    if not to:
        return False
    first = (person.get("full_name") or "").split(" ")[0] or "there"
    text = (f"Hi {first},\n\n{intro}\n\nSee it here: {link}\n\n"
            + FOOTER.format(settings=external_url("settings.index") + "#emails"))
    return emailer.send(to, subject, text)


def _actor_name():
    me = current_profile() or {}
    return (me.get("full_name") or "").strip() or "Your partner"


def _partnership(partnership_id):
    rows = (get_supabase_admin().table("partnerships")
            .select("id,status,developer_id,grower_id,listings(title)")
            .eq("id", partnership_id).execute().data)
    return rows[0] if rows else None


def _other_party(partnership):
    me = (current_profile() or {}).get("id")
    if me == partnership["developer_id"]:
        return partnership["grower_id"]
    if me == partnership["grower_id"]:
        return partnership["developer_id"]
    return None


def _title(partnership):
    listing = partnership.get("listings") or {}
    if isinstance(listing, list):
        listing = listing[0] if listing else {}
    return listing.get("title") or "your Opus"


# ---- what each event says -------------------------------------------------------
# kind: (subject, sentence). {who} is the person who acted, {title} the Opus.
EVENTS = {
    "plan_agreed": ("{who} agreed a new version of your CrescoPlan",
                    "{who} agreed version {version} of your CrescoPlan for {title}. It's waiting for you to agree it too."),
    "revenue_saved": ("{who} changed the revenue terms",
                      "{who} saved new revenue terms (version {version}) for {title}. They apply once you agree them."),
    "ledger_entry": ("{who} added a ledger entry for you to confirm",
                     "{who} added an entry to the CrescoLedger for {title}. It counts in the totals once you confirm it."),
    "ledger_edited": ("{who} changed a ledger entry",
                      "{who} changed an entry in the CrescoLedger for {title}. It needs your confirmation again."),
    "ledger_queried": ("{who} queried one of your ledger entries",
                       "{who} queried an entry you added to the CrescoLedger for {title}. Have a look at their note."),
    "class_change": ("{who} asked to make an entry Recoverable",
                     "{who} asked you to agree that an entry in the CrescoLedger for {title} is Recoverable."),
    "rate_proposed": ("{who} proposed an hourly rate",
                      "{who} proposed an hourly rate in the CrescoLedger for {title}. It applies once you agree it."),
    "recovery_proposed": ("{who} recorded a recovery settlement",
                          "{who} recorded a recovery settlement in the CrescoLedger for {title}. It applies once you agree it."),
    "dispute_raised": ("{who} raised a dispute",
                       "{who} raised a dispute about entries in the CrescoLedger for {title}. You can now give your side."),
    "dispute_message": ("{who} added to a dispute",
                        "{who} added to the dispute in the CrescoLedger for {title}."),
    "pause_requested": ("{who} asked to pause your CrescoPlan",
                        "{who} asked to pause your CrescoPlan for {title}. While it's paused, messages stay open "
                        "and goals, revenue and ledger are frozen. It only pauses if you agree."),
    "pause_agreed": ("{who} agreed to pause your CrescoPlan",
                     "{who} agreed to pause your CrescoPlan for {title}. Either of you can resume it at any time."),
    "pause_declined": ("{who} would rather keep going",
                       "{who} chose not to pause your CrescoPlan for {title}, so it stays active."),
    "plan_resumed": ("{who} resumed your CrescoPlan",
                     "{who} resumed your CrescoPlan for {title}. Goals, revenue and ledger can be changed again."),
    "dispute_proposal": ("{who} proposed a way to settle a dispute",
                         "{who} proposed how to settle the dispute in the CrescoLedger for {title}. You can agree or decline."),
}


def notify_partner(partnership_id, kind, endpoint, /, **link_values):
    """Email the other person in a CrescoPlan about something the signed-in member did.
    endpoint/link_values build the link (e.g. "ledger.view", partnership_id=...)."""
    try:
        p = _partnership(partnership_id)
        other = p and _other_party(p)
        if not other:
            return False
        subject, sentence = EVENTS[kind]
        values = {"who": _actor_name(), "title": _title(p), "version": link_values.pop("version", "")}
        anchor = link_values.pop("_anchor", "")
        link = external_url(endpoint, **link_values) + (f"#{anchor}" if anchor else "")
        return _send(other, subject.format(**values), sentence.format(**values), link)
    except Exception:  # noqa: BLE001
        log.exception("Attention email (%s) failed for %s", kind, partnership_id)
        return False


def notify_request(recipient_id, listing_title):
    """A new connection request: email the person it's addressed to."""
    try:
        who = _actor_name()
        return _send(recipient_id, f"{who} wants to start a CrescoPlan with you",
                     f"{who} sent you a connection request about {listing_title or 'an Opus'}. "
                     "You can read it and decide whether to accept. There's no obligation.",
                     external_url("dashboard.index"))
    except Exception:  # noqa: BLE001
        log.exception("Attention email (request) failed for %s", recipient_id)
        return False


def notify_message(partnership_id):
    """A new message: email the partner, at most once per conversation until they read it."""
    try:
        p = _partnership(partnership_id)
        other = p and _other_party(p)
        if not other:
            return False
        admin = get_supabase_admin()
        throttled = True
        try:
            notice = (admin.table("message_email_notices").select("emailed_at")
                      .eq("partnership_id", partnership_id).eq("profile_id", other).execute().data)
        except Exception:  # noqa: BLE001 - table not created yet: no throttle
            notice, throttled = [], False
        if notice:
            reads = (admin.table("message_reads").select("last_read_at")
                     .eq("partnership_id", partnership_id).eq("profile_id", other).execute().data)
            emailed, read = _when(notice[0]["emailed_at"]), _when(reads[0]["last_read_at"]) if reads else None
            if not read or not emailed or read <= emailed:
                return False  # already told them and they haven't read it since
        who = _actor_name()
        sent = _send(other, f"New message from {who}",
                     f"{who} sent you a message about {_title(p)}. "
                     "We won't email you about more messages in this conversation until you've read it.",
                     external_url("partnerships.detail", partnership_id=partnership_id) + "#latest")
        if sent and throttled:
            admin.table("message_email_notices").upsert(
                {"partnership_id": partnership_id, "profile_id": other, "emailed_at": datetime_now_iso()},
                on_conflict="partnership_id,profile_id").execute()
        return sent
    except Exception:  # noqa: BLE001
        log.exception("Attention email (message) failed for %s", partnership_id)
        return False


def notify_plan_limit(builder_id, listing_title):
    """A grower tried to accept the builder's request, but the builder has no free CrescoPlan slot."""
    try:
        who = _actor_name()
        return _send(builder_id, f"{who} wants to start a CrescoPlan, but you're at your limit",
                     f"{who} tried to accept your connection request about {listing_title or 'your Opus'}, "
                     "but your account has no free CrescoPlan slot (or your free trial has ended). "
                     "Subscribe or upgrade on your Account page, or end or pause another CrescoPlan, "
                     "and ask them to accept again.",
                     external_url("settings.index") + "#billing")
    except Exception:  # noqa: BLE001
        log.exception("Attention email (plan limit) failed for %s", builder_id)
        return False
