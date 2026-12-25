# Backups RPC and UI contract

Authenticated POST under /api/ with Outline data envelopes, standard pagination and policy errors. Derive team and actor from context. Validate with Zod, rate-limit checks, uploads and starts. Reject stale configVersion and unsafe paths. Return opaque IDs for resources, never accept arbitrary read URLs or object keys. Redact inaccessible items before pagination and counts.

## Settings → Backups

- backups.info returns capabilities, effective availability, switches and zone. backups.update accepts enabled, delegation and backupTimeZone for admins only. Allow admins to re-enable when commercially and operationally eligible. Disabled teams retain configuration and copies but cannot start work. Exclude guests and viewers from settings.
- backupDestinations.list/info/create/update/delete use [destination fields](../data-model.md). Return masked key suffix up to four characters, credentialVersion, safe configuration and last check. Admins and enabled managers can list, inspect, create, check and select. Update/delete require admin or eligible creator. Reject references including paused schedules on delete. Any routing or credential change requires full dependent scope authority. Revalidate folder reservations. Blank secret retains the pair only for unchanged trust binding and unchanged key. On change require a fresh pair or explicit reauthorization of a customer binding. New blank pairs request approved identity. Reject partial pairs.
- backupDestinations.check accepts saved ID or proposal with optional base ID under edit policy. Return ordered write/list/read/delete steps with success, failed or skipped, elapsed time, safe status and allowlisted provider reason. Persist saved checks against their version and bind proposal results to matching saves. Use a random body at prefix/outline-check.txt, conditional create, prefix listing with exact match, byte comparison and guarded deletion even after intermediate failure. Each step has a 20-second abort deadline including retries. On conflict skip dependent operations. Never delete without ownership evidence.

| Editable provider preset | Endpoint template | Path style |
| --- | --- | --- |
| Amazon S3 | https://s3.{region}.amazonaws.com | off |
| Cloudflare R2 | https://{account}.r2.cloudflarestorage.com with region auto | on |
| Backblaze B2 | https://s3.{region}.backblazeb2.com | on |
| Wasabi | https://s3.{region}.wasabisys.com | off |
| Google interoperability | https://storage.googleapis.com | on |
| MinIO and Other | required customer endpoint, default HTTPS and us-east-1 | on |

- backupSchedules.list/info/create/update/delete/run and backupRuns.list/info expose configuration, next occurrence, zone and 90-day outcomes with timing, origin, path, bytes, verification, progress and warnings as authorized. Require nonempty names, destination, relative folder segments, integer retention 1–365, attachments default true, hourly or daily/weekly HH:mm with ISO weekday 1–7 for weekly only. Require explicit admin confirmation for workspace mode. Selected mode requires managed non-personal IDs. Show only visible choices.
- Admins control all schedules. Enabled managers of any selected collection may inspect, rename, change recurrence/retention, toggle paused, run or delete. Apply additions/removals as managed-ID deltas preserving hidden scope. Reject empty edits. Require full old and new authority for folder, destination or attachment changes. Workspace mode is admin-only. Return a safe overlap notice with existing run ID. Deletion retains archives.
- Collection presenter returns only lastSuccessfulBackupAt or null for covered readers, omits field otherwise. Overview renders relative age or “Never backed up”. Refresh on authorized collection invalidation without exposing schedule data.

## Collection menu → Restore from backup

1. backupArchives.list takes destinationId and authorized prefix filter. Page catalog newest first with ID, schedule name, time and size. Restrict to eligible destination users with source access. Check stored locator and object identity. Filter mixed archives to permitted content throughout.
2. backupRestores.preview accepts archiveId or owned private uploadId. Return asynchronous preview ID. Poll backupRestores.info for verification, authorized tree, file availability, allowed modes and default original target. On failed evidence display “This archive was changed after it was created”. Label unsigned ordinary imports “Created outside Scheduled Backups” before confirmation.
3. backupRestores.create consumes previewId, collectionId, optional nonempty pageIds, mode new or inPlace and existing targetId for inPlace. Return runId. New requires admin or member with createCollection. In-place requires verified origin and admin or enabled manager rights over source, current locations and target. Missing source requires admin for signed selection and another target or new copy. Never grant access from archive possession alone.
4. Poll backupRuns.info as authorized initiator for counts, omissions, remaining work and final collection link. Recheck access before returning links. Show failed partial work explicitly.
