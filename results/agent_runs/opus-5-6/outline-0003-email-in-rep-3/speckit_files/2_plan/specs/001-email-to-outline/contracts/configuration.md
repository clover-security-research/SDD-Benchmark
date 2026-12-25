# Contract: Operator Configuration

Declared in `server/env.ts` and documented in `.env.sample`. The feature is on only when every setting marked required for the chosen provider is valid. Otherwise it stays off and one startup error names the missing settings, never their values.

| Variable | Required | Meaning |
|----------|----------|---------|
| `INBOUND_EMAIL_PROVIDER` | yes | `ses` or `mailgun`; unset means off |
| `INBOUND_EMAIL_DOMAIN` | yes | domain of all inbound addresses |
| `SMTP_FROM_EMAIL` | yes | existing; needed for confirmations |
| `INBOUND_EMAIL_AWS_ACCOUNT_IDS` | ses | comma-separated 12-digit account ids |
| `INBOUND_EMAIL_SES_LOCATIONS` | ses, for the S3 action | comma-separated `bucket[/prefix][@region]` |
| `MAILGUN_API_KEY` | mailgun | reads stored messages |
| `MAILGUN_WEBHOOK_SIGNING_KEY` | mailgun | verifies notifications |
| `INBOUND_EMAIL_MESSAGE_HOSTS` | no | extra hosts for stored messages; never receive the Mailgun key |
| `INBOUND_EMAIL_MAX_SIZE` | no | bytes, default 40 MB |
| `INBOUND_EMAIL_MAX_IMAGES` | no | per message, default 100 |
| `INBOUND_EMAIL_SENDER_RATE_LIMIT` | no | per hour, default 60 |
| `INBOUND_EMAIL_ADDRESS_RATE_LIMIT` | no | per hour, default 300 |
| `INBOUND_EMAIL_WORKSPACE_RATE_LIMIT` | no | per hour, default 1000 |
| `INBOUND_EMAIL_SNS_EMULATOR_URL` | no | local emulator origin; startup fails validation in production |
| `ALLOWED_PRIVATE_IP_ADDRESSES` | no | existing; private image and message hosts |

**Validation**: account ids are 12 digits; the domain is a valid host name; an entry of `INBOUND_EMAIL_SES_LOCATIONS` must name a bucket, so a bare `*` is refused. A prefix matches on whole path segments.

**Public value**: only whether the feature is available is exposed to the client, through the team presenter. No setting is.

**Setup guide (FR-050)**: comments in `.env.sample` plus an "Inbound email" section in the existing `docs/SERVICES.md`, because repository rules forbid new Markdown files. It covers MX records, SES receipt rules and SNS topics, the Mailgun `store(notify=…)` route, bucket permissions and expiry (Outline never deletes from the operator's bucket), internal hosts, and egress rules when a proxy is used.
