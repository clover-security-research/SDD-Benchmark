# Data Model: Access Requests

Tables are created by one migration in `apps/files_sharing/lib/Migration/` (prefix `*PREFIX*`; names ≤ 23 chars for Oracle).

## `access_requests` — Access Request
| Column | Type | Notes |
|---|---|---|
| id | bigint PK autoinc | |
| file_id | bigint, indexed | filecache id of the item |
| owner_uid | string(64) | owner at creation time |
| requester_type | smallint | 0 local user, 1 email, 2 federated |
| requester_id | string(255) | uid, email, or Federated Cloud ID; indexed with file_id |
| requester_name | string(255) | plain text, display only |
| requester_avatar | blob/text nullable | validated image, stored once (federated) |
| email_verified | bool | proof of mailbox control (domain rules) |
| level | smallint | 1 View, 2 Edit, 3 Edit & share |
| message | string(1000) nullable | |
| status | smallint | 0 pending, 1 approved, 2 declined, 3 withdrawn, 4 expired |
| decided_by | string(64) nullable | uid from decider secret, or null for rule |
| decided_level | smallint nullable | |
| decision_note | string(1000) nullable | |
| rule_id | bigint nullable | when approved automatically |
| share_id | string(64) nullable | resulting or upgraded share |
| upgrade_share_id | string(64) nullable | set for "request more access" |
| status_token_hash | string(64), unique | requester-facing only |
| created_at / decided_at / expires_at | bigint | |

**Constraints**: at most one pending row per (file_id, requester_type, requester_id): enforced by the service inside a transaction (replace = update of the pending row), supported by an index. Status transitions: `pending → approved | declined | withdrawn | expired`; terminal states never change. Transition is a conditional UPDATE (first wins).

## `access_request_deciders` — Decider Link Secret
| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| request_id | bigint, indexed | cascade removed with request |
| decider_uid | string(64) | |
| secret_hash | string(64), unique | hash of per-decider email secret |
| notified_at | bigint | shown by display name on status page |

The secret is only valid for its row's decider and request, and the decider's Share permission is re-checked on use.

## `access_request_rules` — Auto-Approve Rule
| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| folder_id | bigint, indexed | filecache id of the folder |
| creator_uid | string(64) | |
| kind | smallint | 0 group, 1 email domain |
| value | string(255) | group id or lower-cased domain |
| created_at | bigint | |

A rule is active only if the creator can still decide on the folder and (group rules) still belongs to the group; checked at evaluation. Rules apply to the folder and descendants, level fixed at View.

## Derived / non-persisted
- **Request Card**: assembled by `CardBuilder` from the node (name, mimetype icon, owner, relative path, size, mtime, preview).
- **Shares**: existing `share` table; only referenced by `share_id`.

## Validation
- message ≤ 1000 chars, name 1–255, email via `IEmailValidator`, Federated Cloud ID via `ICloudIdManager`.
- level must be one of 1–3; for upgrades must exceed the user's current permissions.
- Output is always escaped/plain text.
