# Contract: Operator Configuration (FR-022, FR-027)

The configuration is read once on the server, in `packages/features/booking-attachments/lib/config.ts` (Zod-validated).
Invalid values fail fast at first use with a descriptive error. The variables are documented in `.env.example`.

| Variable | Default | Meaning |
|----------|---------|---------|
| `BOOKING_ATTACHMENTS_MAX_FILE_MB` | `25` | Per-file limit in MB (1–200). Applies to uploads, link imports, reuse and resources. |
| `BOOKING_ATTACHMENTS_STORAGE` | `database` | `database` or `s3`. |
| `BOOKING_ATTACHMENTS_S3_BUCKET` | — | Required when the storage is `s3`. |
| `BOOKING_ATTACHMENTS_S3_REGION` | `us-east-1` | — |
| `BOOKING_ATTACHMENTS_S3_ENDPOINT` | — | Optional. Set it for S3-compatible servers such as MinIO, R2 or Wasabi. Enables `forcePathStyle`. |
| `BOOKING_ATTACHMENTS_S3_ACCESS_KEY_ID` / `BOOKING_ATTACHMENTS_S3_SECRET_ACCESS_KEY` | — | Optional. When unset, the default AWS credential chain is used. These values are never logged. |
| `BOOKING_ATTACHMENTS_LINK_ALLOWLIST` | *(empty)* | Comma-separated **exact** hostnames that link imports may reach even if they resolve to private addresses, for example `files.internal.example.com`. Cloud-metadata addresses remain blocked. |
| `CRON_API_KEY` | existing | Authenticates the retention cron route. |

Feature flag: `booking-attachments` (an `OPERATIONAL` row in `Feature`, `enabled = false`), toggled from the existing
admin feature-flag UI.

Operational notes:

- **Database storage**: 25 MB × files × bookings grows the main database and its backups. Operators with heavy use should switch to S3. Switching does **not** migrate existing blobs. Each row remembers its adapter through a `storageKey` prefix (`db:` / `s3:`), so mixed storage keeps working.
- **Body size and proxies**: reverse proxies in front of self-hosted instances must allow request bodies of at least the configured limit on `/api/booking-attachments/*` and `/api/event-type-resources` (for example nginx `client_max_body_size 26m;`).
