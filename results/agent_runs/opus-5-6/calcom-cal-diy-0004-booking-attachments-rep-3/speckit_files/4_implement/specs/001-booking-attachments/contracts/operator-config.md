# Contract: Operator settings

Added to `.env.example` and, where build caching needs them, `turbo.json`. Read once and validated; an invalid value fails the first use with a clear message.

| Variable | Default | Meaning |
|---|---|---|
| `BOOKING_FILES_MAX_MB` | `25` | Largest file, in units of 1024 × 1024 bytes. Whole number, 1–100 |
| `BOOKING_FILES_STORAGE` | `database` | `database` or `s3`. Applies to new files; existing ones stay where they are |
| `BOOKING_FILES_S3_BUCKET` | – | Required for `s3` |
| `BOOKING_FILES_S3_REGION` | – | Required for `s3` |
| `BOOKING_FILES_S3_ENDPOINT` | AWS | For MinIO, R2 and similar |
| `BOOKING_FILES_S3_ACCESS_KEY_ID`, `BOOKING_FILES_S3_SECRET_ACCESS_KEY` | AWS default chain | Set both or neither |
| `BOOKING_FILES_S3_FORCE_PATH_STYLE` | `false` | `true` for most MinIO setups |
| `BOOKING_FILES_S3_PREFIX` | `booking-files/` | Object key prefix |
| `BOOKING_FILES_ALLOWED_INTERNAL_HOSTS` | empty | The setting D6 asks planning to name. Comma-separated exact host names, no wildcards, that link imports may reach on private addresses |

Loopback, link-local and metadata addresses are refused even for hosts on that list.

## Feature flag

`booking-attachments`, under Settings → Admin → Features. Off after installation.

## Scheduled work

| Path | Schedule | Needed for |
|---|---|---|
| `/api/cron/booking-files-cleanup` | Hourly | Retention and freeing space |
| `/api/tasks/cron` (existing) | Every minute | Recovering interrupted imports and their emails |

Vercel uses `apps/web/vercel.json`; other hosts can use the GitHub workflow pattern or any scheduler.

## Operator notes to publish

- The bucket must be private and needs no public or CORS access.
- With `database` storage, database size and backups grow with the files.
- Reverse proxies must accept bodies of `BOOKING_FILES_MAX_MB`. Hosts with a fixed lower cap, such as Vercel functions, need a lower setting.
- Reverse proxy logs contain booking and seat links from file URLs, as they already do for booking pages.
- Files come from the public and are not scanned.
- Resources on Stripe-paid events stay withheld in this edition until Stripe payments are recorded (research R10).
