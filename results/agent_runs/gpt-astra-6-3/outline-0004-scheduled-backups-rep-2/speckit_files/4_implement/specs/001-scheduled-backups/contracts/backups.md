# Backup RPC and client contract

Authenticated POST under /api/ with JSON bodies except streaming upload. Return Outline data envelopes, policies and paginated lists. Validate UUIDs and team ownership, reject unknown fields, use existing validation, forbidden, not-found and conflict errors. Hide inaccessible identities. Require revision on edits and return conflict on stale writes. Apply the same rules to automated callers and workers.

## Eligibility

Self-hosted enabled unless operator disables. Cloud closed until 2027-02-01 UTC, then enrolled teams until 2027-04-20 UTC, then Business and Enterprise. Cloud hourly requires Enterprise throughout. Recheck on every request and before worker side effects. Workspace disable blocks runs and recovery, preserves configuration and allows eligible admins to reenable. Delegation off leaves automatic schedules intact. Exclude guests and viewers from controls.

## Operations

| Method | Input and response |
|---|---|
| backups.settings / backups.update | Read effective capabilities, enabled, managersEnabled and zone. Admin writes only. |
| backupDestinations.list / info / create / update / delete / check | List or identify by id. Create with destination fields below. Update by patch. Delete only when unused including paused schedules. Check accepts proposed fields or saved id with authorized edits and returns four ordered results. |
| backupSchedules.list / info / create / update / delete | Return visible selection and allowed actions. Accept name, destinationId, optional prefix, includeAttachments, retention, frequency hourly/daily/weekly, HH:mm for daily and weekly, ISO weekday 1–7 for weekly. Require nonempty collectionIds or explicit admin scope all with confirmAll and empty list. Patch with addIds/removeIds. |
| backupSchedules.run | Active schedule id → queued run id or alreadyRunning notice. |
| backupRuns.list / info | Schedule or restore history and progress per data model, newest first. Restrict restores to requester or admin and filter by current authority. |
| backups.coverage | Readable collectionId → scheduled and lastSuccessAt or null only. Invalidate on success and schedule changes. |
| backupArchives.list / upload / inspect | Destination id and cursor → authorized opaque archive handles newest first with schedule, timestamp and bytes. ZIP stream → stage handle. Inspect handle → verification, authorized source choices, counts and modes. Return pending job handle for long verification and poll info. |
| backupRestores.create | Handle, one sourceId, mode new or inPlace, targetId for inPlace defaulting to original if available → run id. Poll backupRuns.info for selected counts, omissions, failures, verification and result link. |

Admins and enabled managers of any eligible collection can read, create, check and use destinations. Only admins or still-eligible creators edit/delete. Require control of all affected collections for routing or credential changes, including proposed checks using stored credentials. For selected schedules require management of at least one selection for shared controls and history. Filter hidden IDs, names and counts. Permit shared rename, cadence, retention, pause/resume, run and deletion. Validate each delta against managed collections and require management of the full old and new union for routing or attachment changes. All scope is admin-only.

Browse by joining exact ledger keys to current destination prefix and object identity, never expose raw listing or accept arbitrary keys. Permit signed selection only for current source managers with delegation or admins, deleted sources admin-only. Filter multi-source choices before presentation. New requires admin or member with collection creation rights, including unsigned manual upload without delegation. In place requires trusted signature and management of target and every affected source including moves, or admin. Reject foreign and personal targets. Repeat checks at execution.

## Destination form and safety

Settings → Backups → Destinations offers name, provider, editable endpoint, region, bucket, optional prefix, pathStyle and key pair. Suggest regional Amazon S3, account-specific R2, regional B2 and Wasabi, storage.googleapis.com for GCS interoperability (virtual style), operator-entered MinIO and custom endpoints (path style). Allow overrides. Return only masked suffixes up to four characters and opaque credentialVersion. Blank edit secret preserves unchanged credentials. Reject partial replacements. Require fresh pair or renewed operator binding on endpoint change.

Authorize canonical host, port, bucket and customer identity against deployment policy excluding platform accounts, buckets and credentials. Reject URL userinfo, query and fragments. Validate every resolved address at socket connection including virtual bucket hosts, pin approved addresses, preserve TLS hostname and disable redirects. Deny metadata and local special addresses. Permit private networks and internal HTTP only by explicit operator scope. Never inherit platform SDK credentials.

Write unique random contents to prefix/outline-check.txt with create-only precondition, list prefix for exact key, read and compare, delete only the created version or matching ETag. Use 20 seconds per step, skip dependent steps after failure and attempt safe cleanup even after uncertain writes by confirming nonce and identity. Return step, success/failed/skipped, HTTP status and sanitized plain-text reason capped at 512 characters from bounded input. Save latest result on matching configuration only. Redact before logging. Audit mutations, manual runs and restores with actor, available IP and nonsecret changed field names.

Overview renders relative age or “Never backed up” for scheduled readable collections. Collection menu opens Restore from backup with browse/upload, verification, source, mode, target, progress and linked summary. Use keyboard-accessible controls and announce duplicate, partial and error states.
