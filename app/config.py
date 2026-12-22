import os


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-change-me")
    SUPABASE_URL = os.environ.get("SUPABASE_URL")
    SUPABASE_PUBLISHABLE_KEY = os.environ.get("SUPABASE_PUBLISHABLE_KEY")
    SUPABASE_SECRET_KEY = os.environ.get("SUPABASE_SECRET_KEY")
    REVENUECAT_API_KEY = os.environ.get("REVENUECAT_API_KEY")
    # Help popup from Crescontent. Each Render service (test, live) points at its own
    # Crescontent server and site. Leave CRESCONTENT_SITE_ID empty for no help button.
    CRESCONTENT_URL = os.environ.get("CRESCONTENT_URL", "https://crescontent.com").strip().rstrip("/")
    CRESCONTENT_SITE_ID = os.environ.get("CRESCONTENT_SITE_ID", "").strip()
    CRESCONTENT_VERIFY = os.environ.get("CRESCONTENT_VERIFY", "").strip()
    # "Continue with LinkedIn" on Log in and Sign up. On unless LINKEDIN_LOGIN is set to
    # 0/false/no/off, e.g. if the LinkedIn app or the Supabase provider stops working.
    LINKEDIN_LOGIN = os.environ.get("LINKEDIN_LOGIN", "true").strip().lower() not in ("0", "false", "no", "off")
    # Browse by role: growers see Builders & apps, builders see Growers. Set SAME_ROLE_BROWSE
    # to true to let everyone see both tabs (e.g. so builders can find each other).
    SAME_ROLE_BROWSE = os.environ.get("SAME_ROLE_BROWSE", "false").strip().lower() in ("1", "true", "yes", "on")
    # This app's own address (e.g. https://test.crescopus.com), for links in emails sent
    # outside a web request. Pages use the address they were opened on.
    PUBLIC_URL = os.environ.get("PUBLIC_URL", "").strip().rstrip("/")
    # Public beta: "Beta" badge, landing-page banner, welcome note on Home and "Send feedback"
    # links. Set BETA=0 at launch to remove them all. BETA_OFFER adds a highlighted line to the
    # landing and pricing pages.
    BETA = os.environ.get("BETA", "1").strip().lower() not in ("0", "false", "no", "off")
    BETA_OFFER = os.environ.get("BETA_OFFER", "").strip()
    FEEDBACK_EMAIL = os.environ.get("FEEDBACK_EMAIL", "").strip() or "info@crescodigo.com"
    # Founder period (spec phase 9): while FOUNDER_OPEN is on, the first FOUNDER_LIMIT builders
    # are flagged as founders, and CrescoPlans they start meanwhile are free for life. The first
    # FOUNDER_LIMIT growers with a filled-in card, counted separately, get the badge only.
    FOUNDER_OPEN = os.environ.get("FOUNDER_OPEN", "true").strip().lower() in ("1", "true", "yes", "on")
    FOUNDER_LIMIT = int(os.environ.get("FOUNDER_LIMIT", "50") or 50)
    # Set PAYMENTS_OPEN=0 until Paddle can take payments (e.g. while the live account awaits
    # approval): pages say subscribing isn't ready yet, and trials that end meanwhile carry on.
    PAYMENTS_OPEN = os.environ.get("PAYMENTS_OPEN", "1").strip().lower() not in ("0", "false", "no", "off")
