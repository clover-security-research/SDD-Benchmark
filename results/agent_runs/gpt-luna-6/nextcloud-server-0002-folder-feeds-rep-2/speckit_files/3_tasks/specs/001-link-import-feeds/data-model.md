# Data Model: Add from Link and Folder Feeds

All persisted records are owned by the Files app. Use Nextcloud's app ORM entities and repositories, DB platform-neutral column types, foreign-key/index conventions used by the app, and migrations. Secret columns contain `ICrypto` ciphertext only.

## Entities

### LinkImport

One background request to retrieve one remote file into a folder.

| Field | Type | Rules |
|---|---|---|
| `id` | bigint | Primary key; opaque identifier in API responses. |
| `requester_uid` | string | Required active user who requested the import; owns the budget attribution. |
| `folder_file_id` | bigint | Required stable folder node ID; resolve again before writing. |
| `encrypted_source_url` | text | Required `ICrypto` ciphertext for absolute HTTP(S) URL; source URL is write-only and must not be returned by serializers. |
| `source_host` | string | Normalized IDNA host used for UI display and policy checks. |
| `target_name` | string | Sanitized chosen name, bounded by Files filename rules. |
| `auth_kind` | enum/string | `none`, `basic`, or `token`; no secret values. |
| `encrypted_auth` | text/null | Authenticated ciphertext; omitted from serializers and logs. |
| `state` | enum | `queued`, `running`, `succeeded`, `failed`, `skipped`, `cancelled`. |
| `bytes_received` | bigint | Non-negative actual bytes read; bounded by configured maximum and budget. |
| `bytes_reserved` | bigint | Remaining daily-budget reservation held for this import; zero after terminal state. |
| `result_node_id` | bigint/null | Created file ID on success. |
| `safe_error_code` | string/null | Stable user-safe failure code; no response body or secret-bearing URL. |
| `created_at` | UTC datetime | Request accepted time. |
| `started_at` | UTC datetime/null | First worker start time. |
| `completed_at` | UTC datetime/null | Terminal time. |

**Transitions**: `queued → running → succeeded|failed|skipped|cancelled`. A repeated job delivery must not restart a terminal import. A failed or oversized transfer never creates a completed file. A created file uses `Folder::getNonExistingName()` to preserve the existing item on conflict.

After an import reaches a terminal state, clear its encrypted source URL and auth value; the status record needs only the normalized host, chosen name, result file, byte count, and safe outcome.

### FolderFeed

One recurring or trigger-only rule for one file. The folder is the organizational scope; the responsible user is the budget and lifecycle owner.

| Field | Type | Rules |
|---|---|---|
| `id` | bigint | Primary key. |
| `folder_file_id` | bigint | Required stable folder ID; survives folder rename/move. |
| `managed_file_id` | bigint/null | Null until the first complete successful fetch creates the file; afterward, resolve and confirm the stable file ID remains in the feed folder before each publish. |
| `encrypted_source_url` | text | Required `ICrypto` ciphertext for absolute HTTP(S) URL; source URL is write-only and must not be returned by serializers. Run-specific trigger values never overwrite it. |
| `source_host` | string | Normalized safe host for UI and filtering; do not include credentials. |
| `target_name` | string | Managed file's feed name; changes only through an authorized edit. A trigger-only override applies to its run only. |
| `auth_kind` | enum/string | `none`, `basic`, or `token`. |
| `encrypted_auth` | text/null | Encrypted write-only source credentials. Preserve current value on edits that omit credentials; clear only on explicit removal. |
| `schedule_type` | enum | `hourly`, `daily`, `weekly`, or `trigger_only`. |
| `schedule_time` | time/null | Local wall time for daily/weekly feeds; null for hourly/trigger-only. |
| `schedule_weekday` | smallint/null | ISO weekday 1–7 for weekly feeds only. |
| `schedule_timezone` | string/null | Valid IANA timezone captured when schedule is saved; null for hourly/trigger-only. |
| `next_run_at` | UTC datetime/null | Due time for scheduled feeds; recalculated after completion/edit; null for trigger-only or paused feed. |
| `state` | enum | `active` or `paused`; deletion removes the feed row. |
| `paused_reason` | enum/string/null | `manual`, `failures`, `creator_access`, `creator_disabled`, `admin_disabled`, `missing_file`, or `owner_unavailable`. |
| `responsible_uid` | string | Current responsible active user. Changed when an eligible member resumes after creator access loss or account deletion transfer rules apply. |
| `trigger_token_hash` | string/null | Hash of a cryptographically random token used to find the feed from an anonymous trigger request. |
| `encrypted_trigger_token` | text/null | `ICrypto` ciphertext for the trigger capability token, allowing authorized folder members to see the trigger URL in feed details. Never log or include in audit/activity/notifications. |
| `encrypted_signing_secret` | text/null | Optional encrypted HMAC secret; status is readable but value is write-only. |
| `consecutive_failures` | integer | Increment on failure; reset on successful run; pause and notify at five. |
| `active_run_id` | bigint/null | Transactional single-run claim; cleared when terminal or safely expired/recovered. |
| `active_run_expires_at` | UTC datetime/null | Lease expiry used to recover a worker crash without leaving the feed permanently locked. |
| `last_run_at` | UTC datetime/null | Most recent completed run timestamp. |
| `last_outcome` | enum/string/null | Safe result state for feed list. |
| `last_transfer_bytes` | bigint/null | Bytes from most recent run. |
| `created_by_uid` | string | Creator for audit context; responsibility may later transfer. |
| `created_at`, `updated_at` | UTC datetime | Audit-safe timestamps. |

**Transitions**: `active → paused` by member, administrator disablement, creator lifecycle, missing file, or fifth consecutive failure; `paused → active` by an eligible member, which assigns that member as responsible where the pause reason is creator access/lifecycle; authorized removal or managed-file deletion removes the feed row. If the responsible user is deleted and no different active folder owner can take responsibility, pause with `owner_unavailable` until an eligible member resumes. A paused feed cannot run from a trigger. Feed history remains available while the feed exists; deleting a feed removes its run rows while standard admin audit events remain in the audit system.

The first run creates the managed file only after the complete source body is staged successfully. If its name now conflicts, choose a non-conflicting name with the folder API and persist that name and node ID. Subsequent successful changed-content runs update this node in place.

### FeedRun

One scheduled, manual, first, or external-trigger attempt. This is both the feed run history and the durable background-work state.

| Field | Type | Rules |
|---|---|---|
| `id` | bigint | Primary key. |
| `feed_id` | bigint | Required parent feed; cascade with feed deletion. |
| `run_type` | enum | `initial`, `scheduled`, `manual`, `triggered`. |
| `requested_by_uid` | string/null | Interactive actor; null for scheduled or anonymous external trigger. |
| `state` | enum | `queued`, `running`, `succeeded`, `failed`, `skipped`, `cancelled`. |
| `encrypted_source_url_override` | text/null | Optional encrypted trigger-only HTTP(S) URL for this run; no user-info; never persisted to feed settings. Apply destination checks again in worker and clear ciphertext at terminal state. |
| `target_name_override` | string/null | Optional trigger-only sanitized name for this run. |
| `bytes_received` | bigint | Actual bytes received, charged to feed's responsible user. |
| `bytes_reserved` | bigint | Remaining daily-budget reservation held for this run; zero after terminal state. |
| `content_changed` | boolean/null | True only if published bytes differ from current content. |
| `safe_error_code` | string/null | User-safe status, not raw source error/body. |
| `queued_at`, `started_at`, `completed_at` | UTC datetime | Lifecycle timestamps. |

Run-specific URL/name overrides are processed from the queued job argument or protected run record, and never update the saved feed. Remove sensitive transient data when the job reaches a terminal state.

### TransferUsage

Daily byte accounting and reservation state by responsible user.

| Field | Type | Rules |
|---|---|---|
| `id` | bigint | Primary key. |
| `user_uid` | string | Budget owner. |
| `day_utc` | date | UTC day bucket. |
| `bytes_used` | bigint | Actual transferred bytes. |
| `bytes_reserved` | bigint | Bytes reserved by in-progress imports/runs. |
| `updated_at` | UTC datetime | Last atomic adjustment. |

Unique key: (`user_uid`, `day_utc`). Atomically update this row during reservation and streaming accounting. With a zero daily budget, reservations do not cap transfers, but actual bytes may still be recorded for visibility. Release unused reservation and retain actual usage when a transfer ends or fails.

### Administrator Feed Settings

Stored in Files app configuration and exposed only through admin-authorized settings APIs.

| Setting | Type | Default/validation |
|---|---|---|
| `link_imports_enabled` | boolean | `false` until an administrator opts in. Master switch for one-time imports and feeds. |
| `feeds_enabled` | boolean | `false`; effective only when the master switch is enabled. |
| `approved_internal_hosts` | list | Empty. Accept normalized exact host/IP entries and leading `*.` subdomain patterns only; reject URLs, ports, paths, and malformed patterns. |
| `max_file_size_bytes` | bigint | 1 GiB initial cap; positive integer. |
| `daily_budget_bytes` | bigint | `0` means unlimited, as required by the spec. |
| `minimum_feed_interval_seconds` | integer | 3600 seconds default; minimum supported schedule is hourly. Reject schedules that would run more frequently. |

Both feature switches default to disabled and the internal-host list is empty. The file-size, budget, and interval defaults are conservative starting values; administrators can change them before enabling the feature. Validate settings on save and enforce them again in each request and worker.

## Relationships and Constraints

- `FolderFeed.folder_file_id` identifies the folder that owns the feed; `managed_file_id` identifies the file being refreshed after the first successful run. The managed file must be a child of that folder each time it is published.
- Folder and file node IDs, not paths or creator IDs, are the durable file relationship. Folder move/rename therefore does not detach the feed.
- `FeedRun.feed_id` references one feed; one active run at a time is enforced through a transactional feed claim, not by assuming the queue delivers exactly once.
- `LinkImport` and each `FeedRun` are attributed to one responsible user for the budget reservation. A triggered run uses the feed's current responsible user.
- Public-share visitors never create `LinkImport` or `FolderFeed` rows. User-session controllers reject public-share sessions and check folder create permission before mutation.
- URLs are limited to HTTP and HTTPS; URL user-info is forbidden. Validate all resolved destinations and redirects against public-address rules plus the administrator's approved-host patterns.
- Filenames are sanitized/validated through Files APIs. Trigger-provided names and source-provided names do not bypass filename validation.
- Content staging is temporary. On failure or cancellation, remove it and keep the current target file untouched.
- Source URLs (including query strings), credentials, signing secrets, and raw signature inputs are excluded from read APIs, run history, notifications, activity, audit details, and ordinary logs. Store source URLs and secrets as authenticated ciphertext and decrypt only inside the fetch/signature service.
- Index feeds by (`folder_file_id`, `state`) and (`state`, `next_run_at`) for folder listing and due-feed dispatch; index run history by (`feed_id`, `queued_at`). Enforce the single active-run claim transactionally and keep a unique constraint for each daily usage bucket.
