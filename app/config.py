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
