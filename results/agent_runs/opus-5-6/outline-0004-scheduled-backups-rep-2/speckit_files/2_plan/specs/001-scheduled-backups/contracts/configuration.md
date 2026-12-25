# Operator Configuration

Add these to `server/env.ts` with validation and to `.env.sample` with comments. All are optional.

| Variable | Default | Meaning |
|---|---|---|
| `SCHEDULED_BACKUPS_ENABLED` | `true` | Turns the feature off for the whole installation. |
| `BACKUP_MAX_ARCHIVE_SIZE` | `21474836480` (20 GiB) | Largest archive, in uncompressed bytes. |
| `BACKUP_INSTANCE_CREDENTIALS_BUCKETS` | empty | Comma-separated Amazon S3 buckets that admins may use without keys, with the server's own credentials. Ignored on Outline cloud. |
| `WORKER_CONCURRENCY_BACKUPS` | `2` | Backups and restores processed at once by each worker. |

Existing variables that apply:

| Variable | Effect |
|---|---|
| `ALLOWED_PRIVATE_IP_ADDRESSES` | Private storage addresses to permit. Shared with webhooks and other outgoing requests, so listing an address permits those too. Ignored for backups on Outline cloud. |
| `FILE_STORAGE_WORKSPACE_IMPORT_MAX_SIZE` | Largest file that can be uploaded for a restore. |
| `SECRET_KEY` | Encrypts destination secrets and signs archives. Archives cannot be verified after it changes. |

## Operational notes

- **Disk**: Allow `BACKUP_MAX_ARCHIVE_SIZE × WORKER_CONCURRENCY_BACKUPS` of temporary space per worker. The directory is the system temporary directory, which `TMPDIR` can change.
- **Worker service**: Schedules run wherever the `worker` service runs. The `cron` service and external cron calls are not needed for backups, but history clean-up uses the hourly cron as other clean-up tasks do.
- **Large archives**: Nordlicht's 40 GB archives need `BACKUP_MAX_ARCHIVE_SIZE` of at least `53687091200` (50 GiB).
- **Bucket permissions**: `PutObject`, `GetObject`, `DeleteObject`, `AbortMultipartUpload` and `ListBucket`, limited to the prefix. Also suggest a bucket lifecycle rule to remove incomplete multipart uploads, which a crashed worker can leave behind.
