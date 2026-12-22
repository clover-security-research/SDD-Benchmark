# Scheduled Backups interface contracts

## RPC API

Use existing authenticated POST RPC conventions under `/api/`, schema middleware, policy checks, model presenters and standard pagination/error envelopes. IDs are UUIDs. Timestamps are ISO 8601. Server-derived fields are read-only.

| RPC methods | Request and response |
| --- | --- |
| `backupDestinations.list`, `.info` | Page filters or destination ID. Return provider, endpoint, region, bucket, prefix, path style, masked key suffix, credential revision and connection summary. |
| `backupDestinations.create`, `.update`, `.delete` | Connection settings or ID and changed fields. Empty secret preserves existing value on edit. Explicit credential mode selects ambient identity or supplied pair. Delete rejects schedules referencing the destination, including paused schedules. |
| `backupDestinations.check` | Saved ID or unsaved settings, optionally an authorized saved credential reference for edits. Return write/list/read/delete independently with status, elapsed time, safe provider status and inert redacted diagnostic. Each attempted call has a 20-second timeout. |
| `backupSchedules.list`, `.info`, `.create`, `.update`, `.delete` | Fields are name, destination ID, prefix, explicit scope, collection IDs, cadence, local weekday/time, retention and attachment flag. Managers submit permitted collection additions/removals as deltas. Return visible scope and capabilities without exposing hidden collection IDs. |
| `backupSchedules.pause`, `.resume`, `.run` | Schedule ID. Run returns queued run or an actionable already-running result. A paused schedule requires resume. |
| `backupRuns.list` | Optional schedule ID and pagination. Return authorized history with timing, outcome and diagnostics. Redact locators and source-sensitive information where the caller lacks full source visibility. |
| `backupArchives.list` | Optional authorized collection filter. Return authorized inventory newest first with archive ID, source selection, schedule name, size and time. |
| `backupArchives.restore`, `backupRestores.info` | Restore accepts exactly one of archive ID or verified ownership of a staged ZIP upload, source collection selection, mode and target collection ID where applicable. Return run ID, then progress, integrity result, outcome and collection link after success. |
| `backupSettings.info`, `.update` | Return workspace time zone, enablement, delegation and effective entitlements. Require admin to update. |

Use authenticated automation with the same policies and effective feature gates. Use normal validation, permission and conflict responses for invalid data, denied access, prefix collisions and in-use destinations. Emit audit events for destination/schedule changes, manual starts and restore with actor, IP and changed field names. Credential values stay out of audit, history and queue payloads.

## Archive format

- ZIP contains `metadata.json` declaring `exportVersion: 2` for scheduled exports, existing collection JSON payloads and optional attachment objects at existing export paths. Keep manual export version 1 readable. Deduplicate attachments by path.
- Reserve `scheduled-backups/manifest.json` and `scheduled-backups/manifest.sig`. Manifest schema v1 contains workspace ID, schedule ID, run ID, UTC run time and each unique normalized payload path and lowercase SHA-256 digest. The detached signature is lowercase hex HMAC-SHA256 over the exact UTF-8 manifest bytes using the derived workspace key. Only the envelope files are excluded from hash coverage.
- Scheduled objects and version 2 files require both envelope files, matching workspace and exact payload coverage. Reject strays, duplicates, traversal, malformed entries, mismatched hashes, partial envelopes and archive-derived authorization claims. An integrity mismatch reports “This archive was changed after it was created.”
- Supported unsigned legacy uploads with no signing markers receive “Created outside Scheduled Backups.” Apply the same structure, size and authorization rules. A completely rewritten upload indistinguishable from a supported legacy export follows legacy provenance policy. A selected scheduled object is always verified as signed.
- Object key is the joined destination prefix, schedule prefix or stable slug, and UTC timestamp including subsecond precision plus `.zip`. Inventory identifies exact retained objects. The destination controls at-rest encryption.

## UI

Add Scheduled Backups to workspace settings for authorized users, showing connection tests, schedule editing, Run now and history. The collection Overview exposes the last successful backup time to existing readers, including guests. Restore from the collection menu offers archive selection and upload, eligible source/target selection and mode, background page and attachment counts, result and success link. Use the collection policy for action visibility and revalidate on the server.
