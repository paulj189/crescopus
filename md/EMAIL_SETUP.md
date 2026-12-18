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

1. **Authentication > Emails > Templates > Reset Password**: the link must be
   `{{ .RedirectTo }}?token_hash={{ .TokenHash }}&type=recovery`
   (not `{{ .ConfirmationURL }}`), so it opens `/auth/reset` and is only used when
   the form is submitted.
2. **Authentication > URL Configuration > Redirect URLs**: add
   `<PUBLIC_URL>/auth/reset` (alongside `/auth/callback`).
3. **Authentication > Providers > Email**: minimum password length 8.
4. Recommended: **Authentication > Emails > SMTP Settings** using SendGrid
   (host `smtp.sendgrid.net`, port 587, user `apikey`, password = a SendGrid key),
   sender `info@crescodigo.com`. Supabase's built-in mailer is rate limited to a
   few emails an hour and isn't meant for real users.
