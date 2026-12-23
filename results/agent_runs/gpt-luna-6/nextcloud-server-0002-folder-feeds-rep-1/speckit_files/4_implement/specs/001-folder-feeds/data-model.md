# Data Model: Add from Link and Folder Feeds

The feature uses app-owned tables managed through Files migrations. Identifiers for Files nodes are references into Nextcloud's file system and deliberately do not use SQL foreign keys to file-cache tables, whose storage and sharding are managed by the platform.

## Entities

### Link Import

One asynchronous retrieval request created by a signed-in user.

| Field | Type / constraint | Meaning |
|---|---|---|
| `id` | integer primary key | Import identifier |
| `requester_uid` | string, indexed | User charged for transfer bytes |
| `folder_id` | integer, indexed | Target folder node identifier |
| `folder_view_uid` | string | User view used to resolve the target folder |
| `folder_owner_uid` | string, indexed | Owner of the folder's underlying storage; used for owner notices and account-deletion handoff |
| `source_url_ciphertext` | text | Encrypted HTTP(S) URL; decrypt only for inspection or retrieval |
| `source_host` | string | Normalized host for list/status display |
| `file_name` | string | Sanitized selected output name |
| `status` | enum | `queued`, `running`, `succeeded`, `failed`, or `cancelled` |
| `bytes_received` | integer, nonnegative | Actual response bytes received so far |
| `declared_size` | integer or null | Response size when available |
| `target_file_id` | integer or null | Created file node after successful completion |
| `failure_code` | string or null | Stable user-safe failure code, not raw remote response text |
| `created_at`, `started_at`, `finished_at` | UTC timestamps; later values nullable | Import lifecycle timestamps |

**Validation**: Require an active signed-in user, folder create permission, enabled link imports, HTTP or HTTPS, acceptable destination policy, and a valid sanitized file name. Reject before queueing when a known declared size exceeds the file ceiling. At completion, allocate the next available `(2)`-style name without replacing an existing file. The worker resolves the folder and rechecks permission before writing.

**State transitions**: `queued → running → succeeded|failed`; queued work may become `cancelled` if its requester or destination becomes invalid. Failures preserve received byte counts for budget accounting and do not expose partial files.

### Feed

A folder-owned configuration for keeping one current file up to date.

| Field | Type / constraint | Meaning |
|---|---|---|
| `id` | integer primary key | Feed identifier |
| `folder_id` | integer, indexed | Target folder node identifier |
| `folder_view_uid` | string | User view/storage context used to resolve the folder |
| `folder_owner_uid` | string, indexed | Owner of the folder's underlying storage |
| `file_id` | integer or null, indexed | Current file node; null until the initial run succeeds |
| `file_name` | string | Saved output name |
| `source_url_ciphertext` | text | Encrypted source URL, including any query component |
| `source_host` | string | Normalized source host for display |
| `credential_type` | enum | `none`, `basic`, or `bearer` |
| `credential_ciphertext` | text or null | Encrypted credential payload; never returned by API reads |
| `responsible_uid` | string, indexed | Current owner for permission checks, notifications, and budget charges |
| `created_by_uid` | string | Original creator for display and audit context |
| `schedule_type` | enum | `hourly`, `daily`, `weekly`, or `triggered` |
| `schedule_value` | string/JSON or null | Local time and optional weekday for daily/weekly schedules |
| `next_run_at` | UTC timestamp or null, indexed | Next scheduled run; null for paused or triggered feeds |
| `status` | enum | `active`, `paused_user`, `paused_failures`, `paused_permission`, or `paused_disabled` |
| `consecutive_failures` | integer, nonnegative | Failure streak; reset by success or unchanged result |
| `trigger_token_hash` | string, unique and indexed | Hash of the random token in the public trigger URL |
| `trigger_secret_ciphertext` | text or null | Encrypted HMAC secret; null when signing is disabled |
| `run_lock_until` | UTC timestamp or null | Lease preventing overlapping runs; expired leases can be reclaimed |
| `created_at`, `updated_at` | UTC timestamps | Feed lifecycle timestamps |

**Validation**: Require a folder member with add-file permission for every management action. Require URL policy validation on create, source edit, and each run. Validate schedules against configured minimum interval. Validate credentials for the selected type; never return ciphertext or plaintext. Empty edit fields map to `keep`, while explicit actions select `replace` or `remove`. Feed identity is tied to the folder node, not its path.

**State transitions**: Creation sets `active` and queues an immediate initial run. Members can pause or resume; resuming assigns `responsible_uid` to the resuming user. Five consecutive failures set `paused_failures`. Lost add permission and disabled users set `paused_permission` or `paused_disabled`. Account deletion transfers responsibility to the target folder owner when the folder belongs to someone else. Deleting the current file removes the feed. Folder rename/move leaves the feed associated with the folder node.

### Feed Run

One attempt to retrieve content for a feed. Run history stores outcome metadata, not file content or secrets.

| Field | Type / constraint | Meaning |
|---|---|---|
| `id` | integer primary key | Run identifier |
| `feed_id` | integer, indexed | Parent feed |
| `start_kind` | enum | `initial`, `scheduled`, `manual`, or `trigger` |
| `actor_uid` | string or null | Signed-in actor; null for an anonymous trigger caller |
| `caller_ip` | string or null | Trigger caller address for audit correlation |
| `override_host` | string or null | Host only for a trigger source override; full override URL is not retained |
| `override_file_name` | string or null | Run-only trigger name override |
| `status` | enum | `queued`, `running`, `succeeded`, `unchanged`, `failed`, `skipped_budget`, or `cancelled` |
| `bytes_received` | integer, nonnegative | Actual bytes received, including partial failed transfers |
| `content_hash` | string or null | Hash used to detect unchanged content |
| `failure_code` | string or null | Stable failure code suitable for user display |
| `started_at`, `finished_at` | UTC timestamps; nullable until set | Run lifecycle timestamps |

**Validation**: Runs must pass source, permission, feature-enable, size, budget, feed status, and lock checks. A trigger override is validated and used for this run only. Run results never store credential values, signing secrets, or query-bearing source URLs.

**State transitions**: `queued → running → succeeded|unchanged|failed|skipped_budget|cancelled`. A successful changed response writes the same current file node and creates a version through the Files write path. An unchanged response updates run/feed metadata but does not open the current file for writing.

### Transfer Budget

An aggregate counter for one user's transfers during one instance-local calendar day.

| Field | Type / constraint | Meaning |
|---|---|---|
| `user_uid` | string | User being charged |
| `bucket_date` | local calendar date | Date in the configured instance timezone |
| `bytes_used` | integer, nonnegative | Actual bytes received for the day |
| `bytes_reserved` | integer, nonnegative | In-flight reservations preventing concurrent overspend |
| `(user_uid, bucket_date)` | unique key | One row per user/day |

**Validation and accounting**: A zero configured daily limit means unlimited. Reserve capacity transactionally before accepting new chunks, enforce both the remaining budget and the maximum file size while streaming, and add every received byte to `bytes_used` even when the transfer later fails. Release only unused reservation on completion/cancellation. One-time imports charge `requester_uid`; feed runs charge the current `responsible_uid`.

### Feed Settings

Instance-wide settings stored through Files app configuration, not a new relational entity.

| Setting | Type / default | Validation |
|---|---|---|
| `link_imports_enabled` | boolean / `true` | Master switch for imports and feeds |
| `feeds_enabled` | boolean / `true` | Additional switch for recurring/triggered feeds |
| `allowed_internal_hosts` | normalized host/suffix list / empty | Exact host or explicit domain suffix; never a broad implicit private-network allowance |
| `maximum_file_size` | bytes / 2 GiB | 1 MiB through 50 GiB |
| `daily_transfer_budget` | bytes / 10 GiB | Zero means unlimited |
| `minimum_feed_interval` | seconds / 3600 | One hour through one week |

## Relationships

```text
Folder node 1 ─── * Feed
Folder node 1 ─── * Link Import
Feed        1 ─── * Feed Run
User        1 ─── * Link Import (requester)
User        1 ─── * Feed (responsible user, mutable)
User + day  1 ─── 1 Transfer Budget
```

Folder and file node identifiers are resolved through Nextcloud's file APIs using the stored user-view context. File deletion listeners remove the associated feed; account and sharing events pause or reassign feeds, with execution-time validation as a backstop.
