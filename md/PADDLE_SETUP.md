# Paddle setup (builder subscriptions)

Crescopus uses Paddle Billing, like Crescontent. Do the sandbox first
(https://sandbox-vendors.paddle.com) for crescopus-test; repeat in the live dashboard later.

## 1. Database
Run `sql/migration_billing.sql` in the Supabase SQL editor **before** deploying the code.

## 2. Products and prices (Paddle > Catalog > Products)
Create three products, each with a monthly and a yearly recurring price (USD, tax inclusive or
exclusive as for Crescontent). No Paddle trial period on the prices: the 30-day trial is
handled by Crescopus, with no card.

| Product   | Monthly | Yearly | Env var (monthly / yearly) |
|-----------|---------|--------|----------------------------|
| Solo      | $9      | $90    | PADDLE_PRICE_SOLO_MONTHLY / PADDLE_PRICE_SOLO_YEARLY |
| Studio    | $19     | $190   | PADDLE_PRICE_STUDIO_MONTHLY / PADDLE_PRICE_STUDIO_YEARLY |
| Unlimited | $39     | $390   | PADDLE_PRICE_UNLIMITED_MONTHLY / PADDLE_PRICE_UNLIMITED_YEARLY |

If you change the amounts, also change `LIST_PRICES` in `app/billing/__init__.py`.

## 3. Keys (Paddle > Developer tools > Authentication)
- **Client-side token** (test_...): `PADDLE_CLIENT_TOKEN`. Not a secret.
- **API key**: `PADDLE_API_KEY`. Secret. Needs read/write for subscriptions, customers,
  customer portal sessions and prices.

## 4. Webhook (Paddle > Developer tools > Notifications > New destination)
- URL: `https://crescopus.onrender.com/billing/paddle/webhook` (test)
- Events: all `subscription.*`, plus `adjustment.created` and `adjustment.updated`.
- Copy the destination's secret key into `PADDLE_WEBHOOK_SECRET`. Secret.

## 5. Checkout settings (Paddle > Checkout > Checkout settings)
- Default payment link: the Account page, e.g. `https://crescopus.onrender.com/settings/`.
- Approved domains (live only): crescopus.com once it exists.

## 6. Render env vars
`PADDLE_ENV=sandbox` (test) or `production` (live), the six price ids, the token, the API key,
the webhook secret. `PAYMENTS_OPEN=0` hides Subscribe and keeps trials running (use it on live
while Paddle approves the account). `FOUNDER_OPEN` / `FOUNDER_LIMIT` control the founder period.

## 7. Test (sandbox)
Card 4242 4242 4242 4242, any future expiry, any CVC. With FOUNDER_OPEN=false: accept a
request as a builder (trial starts), then subscribe from Account > Plan and billing. Try
switching tier, Manage billing (cancel), and a refund in the Paddle dashboard.
