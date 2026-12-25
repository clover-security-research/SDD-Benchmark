# Data Model: Access Requests

All tables are created by one migration in `apps/files_sharing/lib/Migration/` (with an `IOutput` and no data migration). Table names carry the usual `oc_` prefix.

## `share_access_requests` — Access Request

| Column | Type | Notes |
|--------|------|-------|
| id | bigint PK, autoinc | |
| file_id | bigint, indexed | numeric item id (matches `/f/{id}`) |
| owner_uid | string(64) | owner at request time |
| requester_type | smallint | 0 local, 1 email, 2 federated |
| requester_id | string(255) | uid, email address, or Cloud ID (lower-cased for email) |
| requester_name | string(255) | display name; unverified for types 1 and 2 |
| requester_avatar | string(255) null | `IAppData` file name (federated only) |
| level | smallint | requested: 1 View, 2 Edit, 3 Edit&share |
| message | text null | max 1,000 chars, stored raw |
| state | smallint, indexed | 0 pending, 1 approved, 2 declined, 3 withdrawn, 4 expired |
| decider_uid | string(64) null | who decided (null for rule or timeout) |
| decided_by_rule | bigint null | rule id when auto-approved |
| granted_level | smallint null | |
| decline_note | string(1000) null | |
| share_id | string(64) null | resulting or raised share id (`ocinternal:123` style) |
| raises_share_id | string(64) null | set for FR-009 requests |
| folder_path | string(4000) | display-only |
| requester_secret_hash | string(64), unique | SHA-256 of the status-page secret |
| created_at, decided_at | bigint (unix) | |

Indexes: (file_id, state), (requester_type, requester_id, file_id, state), (state, created_at) for the expiry job.

**Constraint**: at most one pending request per (requester_type, requester_id, file_id). It is enforced in the service inside a transaction (the old pending row is moved to `withdrawn` with a `replaced` marker), since a partial unique index is not portable across all supported databases.

## `share_access_deciders` — Decider

| Column | Type | Notes |
|--------|------|-------|
| id | bigint PK | |
| request_id | bigint, indexed | |
| decider_uid | string(64) | |
| token_hash | string(64), unique | SHA-256 of the email decision token |
| notified_at | bigint | |

One row per notified decider. Display names shown on the status page come from this table.

## `share_access_rules` — Auto-approve Rule

| Column | Type | Notes |
|--------|------|-------|
| id | bigint PK | |
| folder_id | bigint, indexed | file id of the folder |
| creator_uid | string(64) | |
| kind | smallint | 0 group, 1 email domain |
| value | string(255) | group id, or lower-cased domain |
| created_at | bigint | |

Unique (folder_id, kind, value).

## State transitions

```text
pending ──approve──▶ approved
pending ──decline──▶ declined
pending ──withdraw─▶ withdrawn      (also: replaced by a newer request)
pending ──timeout──▶ expired
```

All transitions are compare-and-set on `state = pending`, so only one concurrent transition wins. The rest are no-ops that report the winner. Terminal states are never left.

## Validation rules

- `message` ≤ 1,000 characters. Names ≤ 255. Email via `IMailer::validateMailAddress`. Cloud ID via `ICloudIdManager::resolveCloudId`.
- `level` must be in 1..3 and, for single files, "Edit" maps to read+update.
- A request is refused when the requester already holds the requested level (the response points to the item).
- Granted level ≤ requested level, and ≤ the deciding user's own permissions.
- Rule `group` requires the creator to be a member. Rule `domain` must be a syntactically valid domain.
