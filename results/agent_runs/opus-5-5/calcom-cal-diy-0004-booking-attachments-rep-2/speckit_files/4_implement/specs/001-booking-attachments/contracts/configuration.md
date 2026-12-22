# Contract: Operator configuration

## Feature flag

| Slug | Type | Default at beta | Default at GA | Where |
|---|---|---|---|---|
| `booking-attachments` | `OPERATIONAL` | `false` | `true` | Settings → Admin → Flags (FR-044) |

When the flag is off, existing files stay listable, openable, downloadable and removable, and retention keeps running. Upload, link, reuse, Files-card add and replace, and resource add and replace are refused with `FEATURE_DISABLED`. The form builder no longer offers the field type, and an existing attachments question is hidden on the booker.

## Environment variables

Each variable is declared in `.env.example`, in `turbo.json` `globalEnv`, and in `packages/types/environment.d.ts`. All are read server-side only, through `packages/features/booking-attachments/lib/config.ts`. Invalid values fail fast at first use with a descriptive error.

| Variable | Default | Meaning |
|---|---|---|
| `BOOKING_ATTACHMENTS_MAX_FILE_SIZE_MB` | `25` | Per-file limit for uploads, link imports and resources (FR-002, FR-011). Integer 1–1024 |
| `BOOKING_ATTACHMENTS_STORAGE` | `database` | `database` (no extra setup) or `s3` (FR-045) |
| `BOOKING_ATTACHMENTS_S3_BUCKET` | — | Required when `s3` |
| `BOOKING_ATTACHMENTS_S3_REGION` | `us-east-1` | |
| `BOOKING_ATTACHMENTS_S3_ENDPOINT` | — | For S3-compatible stores (MinIO, R2, …) |
| `BOOKING_ATTACHMENTS_S3_ACCESS_KEY_ID` / `_SECRET_ACCESS_KEY` | — | Optional if ambient credentials (IAM role) are available |
| `BOOKING_ATTACHMENTS_S3_FORCE_PATH_STYLE` | `false` | `true` for MinIO-style endpoints |
| `BOOKING_ATTACHMENTS_LINK_IMPORT_ALLOWED_HOSTS` | empty | Comma-separated exact hostnames, optionally `host:port`, e.g. `nextcloud.halvorsen.internal,files.corp:8443`. These hosts are exempt from the private-address rule only. Cloud-metadata addresses stay blocked (FR-010) |
| `BOOKING_ATTACHMENTS_MAX_STAGED_PER_CLIENT` | `30` | Unclaimed uploads per client per hour (R17) |
| `BOOKING_ATTACHMENTS_MAX_STAGED_BYTES` | `5368709120` | Instance-wide unclaimed staged bytes (R17) |

Existing variables used by the feature:
- `CALENDSO_ENCRYPTION_KEY`: link tokens, encrypted source URLs and client-key HMAC.
- `CRON_API_KEY` / `CRON_SECRET`: clean-up cron.
- `UNKEY_ROOT_KEY`: optional rate limiting.
- `ENABLE_ASYNC_TASKER`: optional.

## Scheduled jobs

| Job | Schedule | Self-hosted trigger |
|---|---|---|
| `POST /api/cron/booking-attachments-cleanup` | `30 3 * * *` (`apps/web/vercel.json`) | `.github/workflows/cron-booking-attachments-cleanup.yml`, or any external scheduler calling the endpoint with `CRON_API_KEY` |
| Internal tasker (`/api/tasks/cron`) | every minute (existing) | Already required. Runs `bookingAttachmentLinkImport` and `bookingAttachmentEmailRelease` |

## Logs (FR-047)

Each link import emits one info line with prefix `["booking-attachments","link-import"]`:

`{ host, status: "READY"|"FAILED", reason?, httpStatus?, durationMs, bytes }`

The line contains no URL, path or query. These fields are enough for success-rate-by-host and median-duration reporting.
