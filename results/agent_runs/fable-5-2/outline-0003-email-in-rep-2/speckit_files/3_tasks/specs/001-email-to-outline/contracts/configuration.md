# Contract: Operator Configuration

All settings are environment variables declared in `server/env.ts` and documented in `.env.sample`. Secrets are never exposed to the client or written to logs.

## Variables

| Variable | Required | Description |
|---|---|---|
| `INBOUND_EMAIL_PROVIDER` | To enable | `ses` or `mailgun`. Unset means the feature is off. |
| `INBOUND_EMAIL_DOMAIN` | Yes | Domain that receives mail, for example `in.example.com`. Used only to build and match addresses. A dedicated subdomain is recommended so no other mail is routed to Outline. |
| `INBOUND_EMAIL_SES_ACCOUNT_IDS` | SES: this or the next | Comma-separated 12-digit AWS account ids whose SNS topics are trusted. Recommended: keeps working when a topic moves region. |
| `INBOUND_EMAIL_SES_TOPIC_ARNS` | SES: this or the previous | Comma-separated SNS topic ARNs that are trusted. |
| `INBOUND_EMAIL_SES_S3_BUCKET` | SES: optional | Bucket where SES stores messages too large to arrive inline (over about 150 KB). Must not be the file-storage bucket. Without it, only inline messages are accepted. |
| `INBOUND_EMAIL_SES_S3_PREFIX` | Optional | Key prefix inside that bucket. Default empty. |
| `INBOUND_EMAIL_SES_S3_REGION` | Optional | Defaults to `AWS_REGION`. |
| `INBOUND_EMAIL_MAILGUN_SIGNING_KEY` | Mailgun | HTTP webhook signing key. |
| `INBOUND_EMAIL_MAILGUN_API_KEY` | Mailgun | Key used to retrieve stored messages. Sent only to Mailgun storage hosts and declared hosts. |
| `INBOUND_EMAIL_MAILGUN_STORAGE_HOSTS` | Optional | Comma-separated additional hostnames that may serve stored messages (self-hosted relay). |
| `INBOUND_EMAIL_MAX_SIZE` | Optional | Maximum message size in bytes. Default 26214400 (25 MB). |
| `INBOUND_EMAIL_ROLLOUT` | Optional | `all` (default) or `flag`. With `flag`, only workspaces with the rollout flag have the feature. |

Existing settings the feature relies on: outbound email (`SMTP_*`, so `EMAIL_ENABLED` is true), `SECRET_KEY` (reply-token key derivation), `ALLOWED_PRIVATE_IP_ADDRESSES` (internal hosts that linked images may be copied from), `FILE_STORAGE_UPLOAD_MAX_SIZE` (per-attachment limit), and for SES the standard AWS credential settings.

## Enablement rule

The feature is on for the instance only when **all** of the following hold. Otherwise it is off, and if `INBOUND_EMAIL_PROVIDER` is set, startup logs one warning listing every unmet condition (FR-048). It never runs in a reduced-protection mode.

1. `INBOUND_EMAIL_PROVIDER` is `ses` or `mailgun`.
2. `INBOUND_EMAIL_DOMAIN` is a valid hostname.
3. Outbound email is configured.
4. SES: at least one of `INBOUND_EMAIL_SES_ACCOUNT_IDS` / `INBOUND_EMAIL_SES_TOPIC_ARNS` is set and every entry is well formed; if `INBOUND_EMAIL_SES_S3_BUCKET` is set it differs from `AWS_S3_UPLOAD_BUCKET_NAME`.
5. Mailgun: both `INBOUND_EMAIL_MAILGUN_SIGNING_KEY` and `INBOUND_EMAIL_MAILGUN_API_KEY` are set; every entry of `INBOUND_EMAIL_MAILGUN_STORAGE_HOSTS` is a bare hostname.

A single public, non-secret boolean (`INBOUND_EMAIL_ENABLED`) is exposed to the client so the Settings page can be shown or hidden. All other gating is through policies.

## Behaviour when off

- Both inbound endpoints answer 404.
- No email controls appear; `collectionEmailAddresses.*` and `inboundEmails.*` refuse.
- Comment notifications keep today's reply-to behaviour.
- Existing address rows are kept and work again when the feature is turned back on.

## Setup guide (documented in `.env.sample` and `docs/SERVICES.md`)

**Amazon SES**

1. Verify the inbound domain in SES and point its MX record at the SES inbound endpoint for the region.
2. Create an SNS topic and an HTTPS subscription to `https://<outline host>/api/inboundEmail.ses.webhooks`.
3. Create a receipt rule for the domain with an S3 action (bucket from step 4, notifying the topic) or an SNS action for small messages.
4. Set `INBOUND_EMAIL_PROVIDER=ses`, `INBOUND_EMAIL_DOMAIN`, `INBOUND_EMAIL_SES_ACCOUNT_IDS`, and optionally `INBOUND_EMAIL_SES_S3_BUCKET`; restart.
5. Outline confirms the subscription by itself. Send a test email.

**Mailgun**

1. Add the inbound domain to Mailgun and point its MX records at Mailgun.
2. Create a route matching the domain with the action `store(notify="https://<outline host>/api/inboundEmail.mailgun.webhooks")`.
3. Set `INBOUND_EMAIL_PROVIDER=mailgun`, `INBOUND_EMAIL_DOMAIN`, `INBOUND_EMAIL_MAILGUN_SIGNING_KEY`, `INBOUND_EMAIL_MAILGUN_API_KEY`; restart.
4. Send a test email.

**Internal images** (optional): list the internal hosts' addresses in `ALLOWED_PRIVATE_IP_ADDRESSES`.

## Operator-visible limits

See research R12. The table is reproduced in `.env.sample` next to `INBOUND_EMAIL_MAX_SIZE`.

## Metrics and logs

| Metric | Tags |
|---|---|
| `inbound_email.received` | `provider` |
| `inbound_email.filed`, `.appended`, `.replied`, `.held` | `provider` |
| `inbound_email.dropped`, `.failed` | `provider`, `reason` |
| `inbound_email.rejected` (failed authentication at the endpoint) | `provider`, `check` |
| `inbound_email.processing_time` (timing) | `provider` |

Every pipeline log line carries `providerRequestId` and `messageId`. Message bodies, confirmation tokens, reply tokens and credentials are never logged.
