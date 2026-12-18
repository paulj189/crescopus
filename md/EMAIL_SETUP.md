# Email and password reset setup

Two senders are involved:

- **Supabase Auth** sends sign-up confirmation and password reset emails.
- **Crescopus** (`app/emailer.py`) sends its own emails through SendGrid: the
  "password changed" notice now, and attention emails from phase 5.

## Render environment variables

| Variable | Secret | Value |
|---|---|---|
| `SENDGRID_API_KEY` | yes | SendGrid key with "Mail Send" access only |
| `EMAIL_FROM` | no | `Crescopus <info@crescodigo.com>` |
| `PUBLIC_URL` | no | The service's own address, e.g. `https://crescopus-test.onrender.com` |

With no key the app runs normally and skips (and logs) its own emails.

## Supabase dashboard (per project: test and live)

1. **Authentication > Emails > SMTP Settings**: switch on custom SMTP with SendGrid
   (host `smtp.sendgrid.net`, port 587, user `apikey`, password = a SendGrid key),
   sender `info@crescodigo.com`, name Crescopus. Supabase only allows template edits
   once custom SMTP is on, and its built-in mailer sends just a few emails an hour.
2. **Authentication > Emails > Templates > Reset Password**: the link must be
   `{{ .RedirectTo }}?token_hash={{ .TokenHash }}&type=recovery`
   (not `{{ .ConfirmationURL }}`), so it opens `/auth/reset` and is only used when
   the form is submitted.
3. **Authentication > URL Configuration > Redirect URLs**: add
   `<PUBLIC_URL>/auth/reset` (alongside `/auth/callback`).
4. **Authentication > Providers > Email**: minimum password length 8.

Done on crescopus-test (18 Dec 2026): steps 1 to 3.

## Attention emails (phase 5)
Run `sql/migration_attention_emails.sql` once in the Supabase SQL editor (test, then live). It allows only one pending connection request per app and grower (older duplicates are marked withdrawn), and adds
`profiles.attention_emails` (the Settings switch, on by default) and `message_email_notices`
(at most one message email per conversation until it's read). No new env vars: the emails use
`SENDGRID_API_KEY`, `EMAIL_FROM` and `PUBLIC_URL` from phase 4, and look up each partner's
address with the existing `SUPABASE_SECRET_KEY`.
