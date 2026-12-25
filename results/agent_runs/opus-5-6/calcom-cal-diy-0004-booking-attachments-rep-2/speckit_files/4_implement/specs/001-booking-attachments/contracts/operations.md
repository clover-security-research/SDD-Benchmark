# Contract: Operator settings and jobs

## Settings

| Variable | Default | Meaning |
|---|---|---|
| `BOOKING_FILES_MAX_MB` | `25` | Maximum size per file. Positive number; 1 MB = 1,048,576 bytes |
| `BOOKING_FILES_STORAGE` | `db` | `db` or `s3` |
| `BOOKING_FILES_S3_BUCKET` | — | Required for `s3` |
| `BOOKING_FILES_S3_REGION` | — | Required for `s3` |
| `BOOKING_FILES_S3_ENDPOINT` | — | For S3-compatible services |
| `BOOKING_FILES_S3_ACCESS_KEY_ID` | — | Required for `s3` |
| `BOOKING_FILES_S3_SECRET_ACCESS_KEY` | — | Required for `s3` |

- Invalid settings fail with a message naming the variable, never its value.
- Add each name to `.env.example` (empty or default) and `turbo.json`.
- The bucket must be private. The credentials need to read, write and delete objects in it.
- Changing storage affects new files only. Keep S3 settings while files remain there.
- With `db`, files are included in database backups and increase their size.
- Any proxy in front of the application must accept request bodies of the maximum size. Hosting platforms can impose lower limits; see [research R17](../research.md#r17-upload-transport-and-hosting-limits).

## Feature flag

`booking-attachments`: seeded off, enabled per team or user for design partners, enabled globally by a migration at GA.

## Jobs

| Job | Runs | Payload |
|---|---|---|
| `booking-attachments.import-link` | On link submission or retry | `{ attachmentId }` |
| `booking-attachments.release-emails` | 90 seconds after the hold is created | `{ holdId }` |
| `booking-attachments.retention` | Daily | none |

- With trigger.dev enabled these are trigger.dev tasks. Otherwise the internal task table and server process run them; internal task type names are `bookingAttachmentsImportLink` and `bookingAttachmentsReleaseEmails`.
- The daily job is also exposed at `GET /api/cron/booking-attachments-retention` and listed in `apps/web/vercel.json`, whose scheduler sends `GET`. It is authenticated with `CRON_SECRET` as a bearer token, like existing cron routes. Self-hosted operators must schedule it daily, and `/api/tasks/cron` every minute.
- Every job can safely run twice. Import: 60 seconds in total, 5 redirects, no automatic retry of a definitive failure.
- Retention runs in batches, continues past individual failures, and reports counts.

## Logs

| Event | Fields |
|---|---|
| Import finished | attachment id, host domain, final status, reason, duration |
| Retention finished | counts by type, failures, duration |
| Purge failed | blob id, storage type, attempt |

Never logged: contents, file names, codes, tokens, booking or seat links, or the path, query or credentials of a pasted link.
