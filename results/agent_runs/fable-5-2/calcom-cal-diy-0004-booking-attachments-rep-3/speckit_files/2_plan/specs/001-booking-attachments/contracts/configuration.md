# Contract: Operator configuration

## Feature switch

`booking-attachments` in the `Feature` table (instance level), toggled from the existing admin feature-flags page. Seeded disabled; enabled by a migration in the GA release. When off, nothing is offered or accepted, existing files are not listed or served, and retention keeps running.

## Environment variables

Added to `.env.example` and to `turbo.json` so builds see them. All are server-only.

| Variable | Default | Meaning |
|---|---|---|
| `BOOKING_ATTACHMENTS_MAX_FILE_SIZE_MB` | `25` | Per-file limit for uploads, replacements, link imports and resources |
| `BOOKING_ATTACHMENTS_STORAGE` | `database` | `database` or `s3` |
| `BOOKING_ATTACHMENTS_S3_BUCKET`, `_S3_REGION`, `_S3_ENDPOINT`, `_S3_ACCESS_KEY_ID`, `_S3_SECRET_ACCESS_KEY`, `_S3_FORCE_PATH_STYLE` | – | Required when storage is `s3`; the bucket must be private |
| `BOOKING_ATTACHMENTS_LINK_ALLOWED_HOSTS` | empty | Comma-separated exact host names (optional `:port`) on internal networks that link import may reach. Loopback, link-local and cloud metadata addresses cannot be allowed |
| `BOOKING_ATTACHMENTS_UPLOAD_MAX_PENDING_FILES` | `20` | Unclaimed uploads per source per 24 h |
| `BOOKING_ATTACHMENTS_UPLOAD_MAX_PENDING_MB` | `150` | Unclaimed upload volume per source per 24 h |
| `BOOKING_ATTACHMENTS_UPLOAD_MAX_PENDING_TOTAL_MB` | `2048` | Instance-wide ceiling on unclaimed upload volume |
| `BOOKING_ATTACHMENTS_EMAIL_WAIT_MS` | `8000` (in-request emails) / `90000` (emails sent by the Tasker) | How long booking emails wait for pending link imports |

Invalid values fail fast at first use with a descriptive error; an `s3` setting with missing bucket settings is treated as a configuration error, not a silent fallback to the database.

Existing settings reused: `CALENDSO_ENCRYPTION_KEY` (key material for webhook retrieval tokens and hashing salts, via a purpose-specific derivation), `CRON_API_KEY` / `CRON_SECRET` (clean-up route).

## Scheduled work

| Job | Schedule | Purpose |
|---|---|---|
| `/api/cron/booking-attachments-cleanup` | daily | Retention, expired pending uploads and challenges, orphan content |
| Tasker task `importBookingAttachmentLink` | on demand | Durable link import and retry |
