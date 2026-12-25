# Contract: Operator Configuration

## Environment variables

Declared in `server/env.ts` and documented in `.env.sample`.

| Variable | Default | Meaning |
| -------- | ------- | ------- |
| `BACKUPS_ENABLED` | `true` | `false` turns the feature off for the whole instance |
| `BACKUP_MAX_ARCHIVE_SIZE` | `21474836480` (20 GB) | Largest archive, in bytes |
| `BACKUPS_ALLOW_SERVER_CREDENTIALS` | `false` | Lets admins use the server's own AWS identity for Amazon S3 destinations. Ignored on cloud |
| `WORKER_CONCURRENCY_BACKUPS` | `2` | Backups and restores running at once, per worker. As many previews of restores can run beside them |
| `ALLOWED_PRIVATE_IP_ADDRESSES` | existing | Must include the address of storage on a private network. Ignored for backups on cloud |
| `FILE_STORAGE_WORKSPACE_IMPORT_MAX_SIZE` | existing | Also limits archives uploaded for a restore |

## What operators need to know

- **Temporary disk**: each running backup or restore needs up to one archive of free space in the worker's temporary directory. With the defaults that is 40 GB per worker.
- **Secret key**: archives are signed with a key derived from `SECRET_KEY`. After changing it, older archives cannot be verified, and saved storage secrets cannot be decrypted. Keep it safe, separately from the archives.
- **Not a replacement for database backups**: archives do not contain users, permissions, comments or history, and cannot be verified by another instance.
- **Scheduler**: due backups are started by the worker service. No cron setup is needed for them. Removing run history after 90 days uses the existing daily scheduled tasks.
- **Outbound proxy**: when one is configured, the proxy resolves host names again. Block private addresses on the proxy as well.
- **Bucket access**: anyone with access to the bucket can read the archives in it.

## Permissions needed on the bucket

`s3:PutObject`, `s3:GetObject`, `s3:DeleteObject`, `s3:ListBucket` and `s3:AbortMultipartUpload`, limited to the destination's prefix.

## Provider presets

These only fill in the form. Every value stays editable.

| Provider | Endpoint | Path style |
| -------- | -------- | ---------- |
| Amazon S3 | `https://s3.<region>.amazonaws.com` | Off |
| Cloudflare R2 | `https://<account id>.r2.cloudflarestorage.com`, region `auto` | On |
| Backblaze B2 | `https://s3.<region>.backblazeb2.com` | Off |
| Wasabi | `https://s3.<region>.wasabisys.com` | Off |
| Google Cloud Storage | `https://storage.googleapis.com` | On |
| MinIO | Empty | On |
| Other | Empty | On |
