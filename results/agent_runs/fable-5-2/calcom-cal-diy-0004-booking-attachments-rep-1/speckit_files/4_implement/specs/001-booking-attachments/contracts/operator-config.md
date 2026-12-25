# Contract: Operator Configuration

Settings an instance operator controls. Environment variables are added to `.env.example` and `turbo.json` (`globalEnv`) and read through `packages/lib/constants.ts`. All are server-side only; none is exposed with a `NEXT_PUBLIC_` prefix (the booker learns the size limit and accepted types from the public event query).

## Feature switch

| Item | Value |
|------|-------|
| Flag | `booking-attachments` (global, `Feature` table; toggled in Settings → Admin → Features) |
| Default | Off (seeded by migration). A later migration turns it on at GA |
| Off behaviour | See research R20 / FR-046: no new uploads, links, changes, reuse or resource management; hosts keep access; retention keeps running |

## Environment variables

| Variable | Default | Meaning |
|----------|---------|---------|
| `BOOKING_ATTACHMENTS_MAX_FILE_SIZE_MB` | `25` | Per-file limit for uploads, replacements, linked files and resources. Integer 1–100; invalid values fall back to 25 |
| `BOOKING_ATTACHMENTS_STORAGE` | `database` | `database` or `s3`. Applies to new files; existing files stay readable where they were written |
| `BOOKING_ATTACHMENTS_S3_BUCKET` | — | Required for `s3` |
| `BOOKING_ATTACHMENTS_S3_REGION` | — | Required for `s3` |
| `BOOKING_ATTACHMENTS_S3_ENDPOINT` | — | Optional, for S3-compatible stores (MinIO, R2, …) |
| `BOOKING_ATTACHMENTS_S3_ACCESS_KEY_ID` / `BOOKING_ATTACHMENTS_S3_SECRET_ACCESS_KEY` | — | Optional; otherwise the SDK's default credential chain |
| `BOOKING_ATTACHMENTS_S3_FORCE_PATH_STYLE` | `false` | For stores that need path-style addressing |
| `BOOKING_ATTACHMENTS_LINK_ALLOWED_INTERNAL_HOSTS` | empty | Comma-separated exact `host` or `host:port` entries that "Add from a link" may reach even though they resolve to private addresses (for example `nextcloud.corp.example`). No wildcards, no address ranges |
| `BOOKING_ATTACHMENTS_PENDING_STORAGE_CAP_MB` | `2048` | Ceiling on the total size of uploads not yet attached to a booking, instance-wide. Uploads are refused with `429` at the ceiling |

Misconfiguration: if `s3` is selected and required variables are missing, uploads are refused with a logged configuration error; the instance does not silently fall back to the database.

Existing variables used: `CALENDSO_ENCRYPTION_KEY` (encrypting pasted links while a fetch is pending, HMAC for reuse codes), `CRON_API_KEY` / `CRON_SECRET` (cleanup route), `UNKEY_ROOT_KEY` (optional extra rate limiting).

## What the allow-list can never unlock

Regardless of `BOOKING_ATTACHMENTS_LINK_ALLOWED_INTERNAL_HOSTS`, link fetches refuse: loopback and unspecified addresses, link-local addresses (`169.254.0.0/16`, `fe80::/10`, which include cloud metadata services), metadata host names, the instance's own host names, non-`http(s)` schemes, and URLs with embedded credentials. A redirect from an allowed internal host to a non-listed internal address is refused.

## Scheduled jobs

| Job | Schedule | Needed for |
|-----|----------|------------|
| `GET /api/cron/booking-attachments-cleanup` | Hourly | Retention (FR-039), expiry of unattached uploads, storage reclamation |
| `GET /api/tasks/cron` (existing) | Every minute | Link fetches and deferred confirmation emails. Without it, linked files stay "being fetched" and emails for bookings with links are not sent |

## Deployment notes

- The reverse proxy in front of the app must allow request bodies up to the configured file size on `/api/booking-attachments/uploads` (for nginx: `client_max_body_size`).
- Platforms that cap request bodies (for example 4.5 MB on Vercel functions) cap the effective upload size; set `BOOKING_ATTACHMENTS_MAX_FILE_SIZE_MB` at or below the cap so the booking page shows the true limit. Linked files are not affected by that cap.
- With `database` storage, file bytes are part of database backups and database size. The admin Storage section and `metrics` report the totals.
- The app server needs outbound internet access for "Add from a link"; if egress is blocked, disable links per question (`allowLinks`) — fetches fail with "other".
- People with direct database or bucket access can read file contents; the product does not encrypt contents at rest (spec, decision 1).
