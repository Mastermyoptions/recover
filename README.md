# RecoverScope — SaaS recovery intelligence

RecoverScope is a **non-custodial investigation SaaS** for analyzing mistaken-chain and other difficult crypto transfers. It provides evidence and next-step guidance, not a promise that assets can be recovered. It never asks for seed phrases/private keys and never transfers customer funds.

## Organic Growth Engine (v1.1)

- Ten search-friendly educational guide pages at `/guides/<slug>`, with page-specific titles, descriptions, canonical URLs and Article structured data.
- Generated `/sitemap.xml` and `/robots.txt` for search engine discovery.
- UTM/referral-aware, privacy-minimized event analytics (`page_view`, `scan_cta_click`, `signup_started`, `scan_completed`, `referral_visit`).
- Explicit opt-in email lead capture at `/v1/marketing/subscribe`; a referral code and shareable link are returned. Unsubscribe endpoint: `POST /v1/marketing/unsubscribe/{referral_code}`.
- Ready-to-adapt social content library at `/v1/marketing/content`.
- Private Growth Engine workspace at `/marketing-admin`; enter `ADMIN_API_KEY` in the browser to view daily acquisition metrics, subscriber count, social drafts and SEO links. The key is not embedded in frontend assets.
- Marketing overview API: `GET /v1/marketing/admin/overview` (requires `X-Admin-Api-Key`).

**Email delivery note:** the build stores explicit opt-in subscribers but does not send email campaigns. Connect a compliant email provider, configure unsubscribe handling and test deliverability before sending marketing messages. Referral links currently attribute visits; do not advertise referral commissions or claim paid conversions are tracked until a reward and conversion-attribution workflow is implemented.

## What's included in this build

- Email/password customer registration and login; PBKDF2-HMAC-SHA256 password hashing and signed, expiring bearer tokens.
- Customer dashboard: authenticated scans, saved cases, report purchase and report access.
- Tenant ownership on recovery cases and watched addresses; user-facing queries are scoped to the signed-in user.
- Stripe Checkout for one-time paid reports. Stripe webhook signature validation is the sole payment unlock mechanism; browser redirect alone does not grant access.
- Idempotent webhook fulfillment and database records for checkout sessions, payments and report access.
- Server-generated paid report data with transaction evidence, classification, confidence, next steps and safety disclaimers.
- Admin API key protection for indexing/backfill/status endpoints.
- Existing multi-chain indexer, classifier and PostgreSQL migrations retained.
- Migration `0006_growth_engine` adds marketing leads and acquisition event tables.

## Local development

1. Copy `.env.example` to `.env`.
2. Generate and set **different** random values for `JWT_SECRET` and `ADMIN_API_KEY` (at least 32 characters; use a secret manager in production).
3. Configure RPC URLs/fallbacks. For production, use private RPC endpoints with rate limits and monitoring.
4. Start the stack:

```bash
docker compose up --build
```

5. Visit `http://localhost:8000/`. API docs are at `/docs`.

The API container applies Alembic migrations automatically. The indexer worker is separate. Admin index endpoints require the `X-Admin-Api-Key` header.

## Stripe setup (test mode first)

1. Create a Stripe account and a **one-time** product/price for the detailed report (e.g. $29 USD).
2. Set `STRIPE_SECRET_KEY` to your test secret key and optionally `STRIPE_PRICE_REPORT_ID` to the Stripe Price ID. If no price ID is configured, the app uses `REPORT_PRICE_CENTS`.
3. Set `STRIPE_WEBHOOK_SECRET` to the webhook signing secret.
4. Create a webhook endpoint pointing to `https://YOUR_DOMAIN/v1/billing/webhook` and subscribe to `checkout.session.completed`.
5. For local testing, use Stripe CLI to forward `checkout.session.completed` events to `localhost:8000/v1/billing/webhook`; put the CLI webhook signing secret into `.env`.
6. Set `STRIPE_SUCCESS_URL` and `STRIPE_CANCEL_URL` to your HTTPS domain for production.
7. Restart the API after changing environment variables.

Checkout is created server-side. On webhook receipt, the app verifies Stripe's signature, checks the session metadata against the stored user/case, and creates a paid report. The report endpoint is `GET /v1/reports/{case_id}` and requires the owning customer token. A payment confirmation may take a few seconds to arrive after redirect; refresh the dashboard.

## Customer API quick reference

- `POST /v1/auth/register` — `{ "email": "...", "password": "at least 12 characters" }`
- `POST /v1/auth/login` — returns bearer token
- `GET /v1/auth/me` — current user
- `POST /v1/recovery/analyze` — requires bearer token; creates an owned case
- `GET /v1/cases` — only current customer's cases
- `POST /v1/billing/checkout/{case_id}` — creates Stripe Checkout session for owned case
- `POST /v1/billing/webhook` — Stripe signed webhook
- `GET /v1/reports/{case_id}` — returns report only to the owning customer after verified payment
- `GET/POST /v1/watch-addresses` — scoped to customer
- `GET /sitemap.xml`, `GET /robots.txt`, `GET /guides/{slug}` — SEO discovery and guides
- `POST /v1/marketing/events`, `POST /v1/marketing/subscribe`, `GET /v1/marketing/content` — acquisition tools
- `POST /v1/marketing/unsubscribe/{referral_code}` — opt-out
- `GET /v1/marketing/admin/overview` — admin-only metrics

Admin indexing endpoints (`POST /v1/index/run/{chain_id}`, `POST /v1/index/jobs`, `GET /v1/index/status`) require `X-Admin-Api-Key: <ADMIN_API_KEY>`.

## Database changes

Migration `0005_saas` adds:
- `users`
- `recovery_cases.user_id`
- `watch_addresses.user_id` and tenant-scoped uniqueness
- `payments` (Stripe session/payment state)
- `paid_reports` (report data and access linkage)

Existing cases and watched addresses are left with a null owner during migration. New customer operations only return data owned by the authenticated user. Existing legacy rows should be reviewed and assigned or removed by an administrator before exposing old data.

## Growth Engine setup

1. Deploy the updated code and let Alembic apply `0006_growth_engine`.
2. Visit `/marketing-admin` and enter the same `ADMIN_API_KEY` configured in Railway.
3. Submit the website email opt-in form to verify a subscriber and referral code are recorded.
4. Visit `/sitemap.xml` and submit that URL in Google Search Console after the domain is verified.
5. Use UTM tags in social profile and campaign links, e.g. `?utm_source=tiktok&utm_medium=organic&utm_campaign=wrong_network_guide`.
6. Publish social drafts manually and follow each community's promotion rules. Do not automate unsolicited DMs or mass-post repetitive content.
7. The subscriber endpoint only records consent; it does not send emails. Connect an email provider before promising automated follow-up.

## Security / production launch checklist

This is a substantial MVP integration, **not a completed production security audit**. Before accepting live customers:

- Use HTTPS, managed PostgreSQL, encrypted backups, secret manager and key rotation.
- Replace bearer tokens in browser `localStorage` with secure, HttpOnly, SameSite cookies or a hardened OIDC session architecture; localStorage token storage is an MVP tradeoff.
- Add distributed rate limiting (Redis/API gateway) for registration, login, scan, checkout and challenge endpoints; the current code does not provide robust cross-worker throttling.
- Add email verification, password reset, account deletion/export, privacy policy, terms, support process, retention policy and abuse monitoring.
- Configure CORS narrowly if serving the frontend from another origin; avoid wildcard origins with credentials.
- Set Stripe webhook replay/idempotency monitoring, refund/dispute handling, tax and invoice requirements, and alerting. Never trust client-provided payment status.
- Add database row-level security or independently test every tenant-scoped endpoint and query. Perform external penetration testing and dependency scanning.
- Limit scan quotas and RPC spending, and protect private RPC credentials.
- Review jurisdiction-specific consumer protection, privacy, financial-services and tax requirements with qualified counsel.
- Never describe this as guaranteed recovery. Do not solicit seed phrases/private keys or offer “unlock/release fee” scams.

## Important technical limits

- EVM chains supported: Ethereum, Optimism, BNB Chain, Polygon, Base and Arbitrum.
- Bitcoin and Solana are extension points, not fully supported in this code.
- Internal native transfer discovery depends on RPC trace support.
- Many blockchain transfers are irreversible. A report is an evidence-based investigation aid, not custody, legal advice or financial advice.
