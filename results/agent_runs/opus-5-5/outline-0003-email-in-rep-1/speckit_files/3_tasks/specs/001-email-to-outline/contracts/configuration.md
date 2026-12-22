# Contract: Operator Configuration

The plugin declares these environment variables in `plugins/inbound-email/server/env.ts` as an `Environment` subclass with class-validator decorators. That matches the pattern in `plugins/slack/server/env.ts`. Email-in stays off until both `INBOUND_EMAIL_PROVIDER` and `INBOUND_EMAIL_DOMAIN` are set (FR-022).

## Core

| Variable | Required | Example | Validation |
|---|---|---|---|
| `INBOUND_EMAIL_PROVIDER` | yes, to enable | `ses` | `IsIn(["ses", "mailgun"])` |
| `INBOUND_EMAIL_DOMAIN` | yes, to enable | `in.example.com` | FQDN. `CannotUseWithout("INBOUND_EMAIL_PROVIDER")` |
| `INBOUND_EMAIL_ENABLED` | derived, `@Public` | `true` | Not settable. `true` when both values above are set |

## Amazon SES (`INBOUND_EMAIL_PROVIDER=ses`)

| Variable | Required | Notes |
|---|---|---|
| `INBOUND_EMAIL_SES_AWS_ACCOUNT_IDS` | yes | A comma-separated list of 12-digit AWS account ids that may own SNS topics (FR-023) |
| `INBOUND_EMAIL_SES_BUCKET` | only for messages over 150 KB | The inbound message bucket. Startup fails if it equals `AWS_S3_UPLOAD_BUCKET_NAME` (FR-024) |
| `INBOUND_EMAIL_SES_BUCKET_REGION` | with the bucket | |
| `INBOUND_EMAIL_SES_ACCESS_KEY_ID` / `INBOUND_EMAIL_SES_SECRET_ACCESS_KEY` | no | Credentials for the inbound bucket only. The default AWS credential chain is used when they are unset. They are never shared with `FileStorage` |
| `INBOUND_EMAIL_SES_TEST_SNS_HOST` | no | `host[:port]` for LocalStack or other test environments. It is accepted for certificates and `SubscribeURL`, and is the only host where `http:` is allowed. Startup logs a warning when it is set in production |

## Mailgun (`INBOUND_EMAIL_PROVIDER=mailgun`)

| Variable | Required | Notes |
|---|---|---|
| `INBOUND_EMAIL_MAILGUN_SIGNING_KEY` | yes | The webhook signing key |
| `INBOUND_EMAIL_MAILGUN_API_KEY` | yes | Sent only to `*.api.mailgun.net` and `*.api.eu.mailgun.net` over HTTPS (FR-025) |
| `INBOUND_EMAIL_MAILGUN_STORAGE_HOSTS` | no | A comma-separated list of extra stored-message hosts, for example a self-hosted relay. The API key is never sent to these hosts. A host may be prefixed with `http://` to permit plain HTTP |

## Limits (FR-030; defaults from research R18)

| Variable | Default |
|---|---|
| `INBOUND_EMAIL_MAX_MESSAGE_SIZE` | `31457280` (30 MB) |
| `INBOUND_EMAIL_MAX_ATTACHMENTS` | `25` |
| `INBOUND_EMAIL_MAX_LINKED_IMAGES` | `20` |
| `INBOUND_EMAIL_RATE_LIMIT_ADDRESS` | `30` per minute |
| `INBOUND_EMAIL_RATE_LIMIT_SENDER` | `20` per minute |

## Existing variables that apply

| Variable | Role in this feature |
|---|---|
| `ALLOWED_PRIVATE_IP_ADDRESSES` | The only way linked images on private networks can be fetched (FR-008) |
| `FILE_STORAGE_UPLOAD_MAX_SIZE` | The per-attachment limit, which is the workspace upload limit (FR-006) |
| `SECRET_KEY` | The HKDF input for thread-token keys (FR-019). Rotating it invalidates outstanding reply addresses, which is acceptable because new notifications carry new tokens |
| `SMTP_FROM_EMAIL` | Used for loop detection (FR-031) |

## Workspace and cloud controls

- **Workspace admin**: `TeamPreference.InboundEmail` (default on) in Settings → Preferences.
- **Cloud**: Staff set the internal `TeamFlag.InboundEmail` when `env.isCloudHosted`.
