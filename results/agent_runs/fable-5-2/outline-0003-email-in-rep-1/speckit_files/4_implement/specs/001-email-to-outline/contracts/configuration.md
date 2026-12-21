# Contract: Instance Configuration

Environment variables read at startup. The feature is off until `INBOUND_EMAIL_DOMAIN` and `INBOUND_EMAIL_PROVIDER` are both set (FR-036). All are documented in `.env.sample`.

## Core (`server/env.ts`)

| Variable | Required | Default | Meaning |
|----------|----------|---------|---------|
| `INBOUND_EMAIL_PROVIDER` | to enable | unset | `ses` or `mailgun`. Exactly one provider. |
| `INBOUND_EMAIL_DOMAIN` | to enable | unset | Domain of collection and reply addresses, for example `in.example.com`. Lowercase host name. |
| `INBOUND_EMAIL_REQUIRE_TEAM_FLAG` | no | `false` | When true, a workspace also needs the `emailToOutline` team flag. Used for staged rollout on the cloud service. |
| `INBOUND_EMAIL_IMAGE_ALLOWED_HOSTS` | no | empty | Comma-separated host names on internal networks from which linked images may be copied. Exact match. |
| `INBOUND_EMAIL_MAX_MESSAGE_SIZE` | no | `26214400` | Largest raw message, in bytes. |
| `INBOUND_EMAIL_MAX_ATTACHMENTS` | no | `20` | File attachments kept per message. |
| `INBOUND_EMAIL_MAX_IMAGES` | no | `30` | Images copied per message. |
| `INBOUND_EMAIL_MAX_IMAGE_SIZE` | no | `10485760` | Largest linked image, in bytes. Capped by `FILE_STORAGE_UPLOAD_MAX_SIZE`. |
| `INBOUND_EMAIL_RATE_PER_ADDRESS` | no | `60` | Messages accepted per address per hour. |
| `INBOUND_EMAIL_RATE_PER_SENDER` | no | `30` | Messages processed per sender per hour. |

Derived and exposed to the client: `INBOUND_EMAIL_ENABLED`.

## Plugin (`plugins/inbound-email/server/env.ts`)

### Amazon SES

| Variable | Required | Meaning |
|----------|----------|---------|
| `INBOUND_EMAIL_SES_TOPIC_ARNS` | yes | Comma-separated SNS topic ARNs that may deliver notifications. Several may be listed, for example one per region. |
| `INBOUND_EMAIL_SES_BUCKET` | yes | S3 bucket that the SES receipt rule writes messages to. |
| `INBOUND_EMAIL_SES_REGION` | yes | Region of that bucket. |
| `INBOUND_EMAIL_SES_KEY_PREFIX` | no | Object key prefix used by the receipt rule. |

Credentials come from the standard AWS credential chain and need `s3:GetObject` on the inbound bucket only.

### Mailgun

| Variable | Required | Meaning |
|----------|----------|---------|
| `INBOUND_EMAIL_MAILGUN_SIGNING_KEY` | yes | HTTP webhook signing key. |
| `INBOUND_EMAIL_MAILGUN_API_KEY` | yes | Key used to retrieve stored messages. |
| `INBOUND_EMAIL_MAILGUN_ALLOWED_HOSTS` | no | Comma-separated additional storage host names, for example a self-hosted relay. Exact match. |

## Startup validation

The server refuses to start, with a message naming the variable, when:

- `INBOUND_EMAIL_PROVIDER` is set to anything other than `ses` or `mailgun`.
- Only one of `INBOUND_EMAIL_PROVIDER` and `INBOUND_EMAIL_DOMAIN` is set.
- The provider is `ses` and a required SES variable is missing, or a topic entry is not an SNS topic ARN.
- `INBOUND_EMAIL_SES_BUCKET` equals `AWS_S3_UPLOAD_BUCKET_NAME`.
- The provider is `mailgun` and a required Mailgun variable is missing.
- An entry of an allowed-hosts list is not a bare host name (it contains a scheme, path, port, wildcard or user info).

Variables for the provider that is not selected are ignored.

## Not configurable

There is no setting that relaxes signature verification, the signing-certificate location rule, the subscription-confirmation location rule, the approved-topic check or the Mailgun timestamp window, in any environment.

## Secrets

`INBOUND_EMAIL_MAILGUN_SIGNING_KEY` and `INBOUND_EMAIL_MAILGUN_API_KEY` are never exposed to the client and never written to logs, events, queue payloads or the database.

## Workspace-level controls

| Control | Where | Default |
|---------|-------|---------|
| Email to Outline | workspace settings, team preference `emailToOutline` | on |
| Per-collection address | collection menu, **Email to collection** | off |
