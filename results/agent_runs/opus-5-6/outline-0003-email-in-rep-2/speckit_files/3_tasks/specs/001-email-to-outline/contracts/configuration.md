# Contract: Operator Configuration

| Variable | Required | Meaning |
| --- | --- | --- |
| `INBOUND_EMAIL_PROVIDER` | Yes | `ses` or `mailgun` |
| `INBOUND_EMAIL_DOMAIN` | Yes | Domain that receives mail, e.g. `in.example.com` |
| `SES_INBOUND_ACCOUNT_IDS` | SES | Comma-separated 12-digit AWS account ids |
| `SES_INBOUND_BUCKETS` | For mail over 150 KB | Comma-separated bucket names |
| `SES_INBOUND_ACCESS_KEY_ID`, `SES_INBOUND_SECRET_ACCESS_KEY` | No | Credentials for those buckets; otherwise the standard AWS credential chain. Set these if `AWS_ACCESS_KEY_ID` holds keys for non-Amazon storage |
| `SES_INBOUND_SNS_ENDPOINT` | No | Local emulator. Ignored in production |
| `MAILGUN_SIGNING_KEY` | Mailgun | HTTP webhook signing key |
| `MAILGUN_API_KEY` | Mailgun, unless only a relay is used | Sent only to Mailgun hosts |
| `MAILGUN_STORAGE_ORIGINS` | Relay only | Comma-separated origins, e.g. `http://minio.internal:9000` |

Existing settings also used: outbound SMTP (required), `ALLOWED_PRIVATE_IP_ADDRESSES` for linked images, `FILE_STORAGE_UPLOAD_MAX_SIZE`, `AWS_S3_ACL`.

## Behaviour

- Neither core variable set: feature off, silently.
- Partly set, invalid, or no outbound email: feature off, and one startup error names what is missing. The server still starts.
- `SES_INBOUND_BUCKETS` missing: feature on, with a warning that larger mail will fail.
- No secret is exposed to the client.

## Setup guide content (documentation site, FR-049)

1. DNS MX record for the inbound domain, separate from the domain used by staff mailboxes.
2. SES: receipt rule with an S3 action that publishes to SNS (recommended), or an SNS action with Base64 encoding; topic subscription to `<URL>/api/ses.webhooks`; read-only bucket policy; lifecycle rule.
3. Mailgun: route `match_recipient(".*@<domain>")` with `store(notify="<URL>/api/mailgun.webhooks")`; relay variant.
4. Reachability: only the webhook path must be reachable by the provider.
5. Private image hosts; a warning about publicly readable storage buckets.
6. Known limits: group-rewritten senders, redirected external mail, long page slugs, why some mail needs confirming.
