# Contract: Operator configuration (environment variables)

Defined in `plugins/inbound-email/server/env.ts` (class extending `Environment`, validated with `class-validator`, `@CannotUseWithout` where relevant). Documented in `.env.sample`. Email-in is off unless `INBOUND_EMAIL_PROVIDER` and `INBOUND_EMAIL_DOMAIN` are set and the provider's required settings validate (FR-032).

## Common

| Variable | Required | Default | Description |
|---|---|---|---|
| `INBOUND_EMAIL_PROVIDER` | yes | — | `ses` or `mailgun` |
| `INBOUND_EMAIL_DOMAIN` | yes | — | Domain receiving mail, e.g. `in.example.com` (public, shown in UI) |
| `INBOUND_EMAIL_MAX_SIZE` | no | 40 MB (ses) / 25 MB (mailgun) | Bytes; enforced while reading |
| `INBOUND_EMAIL_RATE_LIMIT_PER_ADDRESS` | no | `60` | Messages per hour per collection address |
| `INBOUND_EMAIL_RATE_LIMIT_PER_SENDER` | no | `30` | Messages per hour per sender per workspace |
| `INBOUND_EMAIL_TRUSTED_RELAYS` | no | — | Comma-separated domains trusted as forwarding relays instance-wide |
| `INBOUND_EMAIL_MAX_REMOTE_IMAGES` | no | `20` | Linked images copied per message |
| `ALLOWED_PRIVATE_IP_ADDRESSES` | no | existing | Existing setting; also governs linked images and declared storage hosts |

## Amazon SES

| Variable | Required | Description |
|---|---|---|
| `INBOUND_EMAIL_SES_ALLOWED_TOPICS` | yes | Comma-separated `<account-id>:<topic-name>`; matches any region/partition |
| `INBOUND_EMAIL_SES_S3_LOCATIONS` | yes | Comma-separated `bucket/prefix` (prefix may be empty) |
| `INBOUND_EMAIL_SES_S3_REGION` | yes | Region of the inbound bucket(s) |
| `INBOUND_EMAIL_SES_S3_ACCESS_KEY_ID` | no | Defaults to the AWS credential chain; never falls back to file-storage credentials |
| `INBOUND_EMAIL_SES_S3_SECRET_ACCESS_KEY` | with above | |
| `INBOUND_EMAIL_SES_S3_ENDPOINT` | no | Custom S3 endpoint for testing |
| `INBOUND_EMAIL_SES_SNS_ENDPOINT` | no | Origin allowed for certificates/subscribe URLs instead of official SNS hosts (local testing only; logged as a warning at startup in production) |

## Mailgun

| Variable | Required | Description |
|---|---|---|
| `MAILGUN_WEBHOOK_SIGNING_KEY` | yes | HTTP webhook signing key |
| `MAILGUN_API_KEY` | yes | Sent only to `*.api.mailgun.net` / `*.api.eu.mailgun.net` over HTTPS |
| `INBOUND_EMAIL_MAILGUN_STORAGE_HOSTS` | no | Comma-separated `host|apiKey` pairs for self-hosted relays |

## Provider setup (summary for the quickstart)

- **SES**: verify `INBOUND_EMAIL_DOMAIN`, MX → `inbound-smtp.<region>.amazonaws.com`, receipt rule: S3 action (bucket/prefix as configured) with SNS topic; HTTPS subscription to `https://<URL>/api/inboundEmail.ses`.
- **Mailgun**: MX → Mailgun, route `match_recipient(".*@<INBOUND_EMAIL_DOMAIN>")` → `store(notify="https://<URL>/api/inboundEmail.mailgun")`.
