# Contract: Operator settings

Documented in `.env.example`, typed in `packages/types/environment.d.ts`, and listed in `turbo.json`.

| Variable | Default | Notes |
|---|---|---|
| `BOOKING_FILES_MAX_MB` | `25` | Positive whole number |
| `BOOKING_FILES_STORAGE` | `db` | `db` or `s3`. Applies to new files; existing files stay where they are |
| `BOOKING_FILES_S3_BUCKET` | None | Required for `s3`. The bucket must be private |
| `BOOKING_FILES_S3_REGION` | None | Required for `s3` |
| `BOOKING_FILES_S3_ENDPOINT` | AWS | For S3-compatible stores; uses path-style addresses |
| `BOOKING_FILES_S3_ACCESS_KEY_ID` | None | Required for `s3` |
| `BOOKING_FILES_S3_SECRET_ACCESS_KEY` | None | Required for `s3`. Never logged |
| `BOOKING_FILES_ALLOWED_INTERNAL_HOSTS` | Empty | Comma-separated `host` or `host:port`, e.g. `cloud.halvorsen.internal` |

Existing settings used: `CRON_SECRET` or `CRON_API_KEY`, `CALENDSO_ENCRYPTION_KEY`.

## Allowed internal hosts

- Exact names only; no wildcards or address ranges. Without a port, only 80 and 443 are allowed.
- Applies to that host on every hop. A redirect to an unlisted internal host is still blocked.
- Never opens link-local or cloud metadata addresses, even if listed.

## Invalid settings

With missing or invalid settings, uploads and imports are refused and the variable name (never its value) is logged. Bookings without files keep working.

## Operator responsibilities

- Call `/api/cron/booking-files` every minute. It is added to `apps/web/vercel.json`; other installs must schedule it. Without it, delayed emails and deletion depend on people visiting the site.
- The reverse proxy must overwrite `X-Forwarded-For`, `CF-Connecting-IP`, `True-Client-IP` and `X-Real-IP`. Otherwise callers can avoid the per-source limits.
- The proxy must accept request bodies of at least 4 MiB.
- With `db` storage, the database and its backups grow with uploaded files. Deleted files remain in older backups until those expire.
- Files aren't virus-scanned, and anyone with database or storage access can read them.
