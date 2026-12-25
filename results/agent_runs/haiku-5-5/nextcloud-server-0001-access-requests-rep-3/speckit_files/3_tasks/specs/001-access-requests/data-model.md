# Data Model: Access Requests for Files and Folders

**Feature**: `001-access-requests` | **Date**: 2026-12-24 | **Source**: [spec.md](spec.md) Key Entities, [research.md](research.md)

Table prefix `oc_` is the Nextcloud default. Migrations live in `apps/files_access_requests/lib/Migration/`.

## Access Request (`files_access_requests`)

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `file_id` | bigint, indexed | Existing numeric file identifier (FR-003) |
| `owner_uid` | string(64) | Item owner at creation; shares are owned by this user (FR-026) |
| `requester_type` | smallint | 0 = local user, 1 = email address, 2 = Federated Cloud ID |
| `requester_uid` | string(64), nullable | Set for local requesters |
| `requester_email` | string(255), nullable | Set for email requesters |
| `requester_cloud_id` | string(255), nullable | Set for federated requesters |
| `requester_name` | string(255) | Display name; for federated, the fetched name or the Cloud ID (FR-040) |
| `requester_avatar` | blob, nullable | Federated only; size-limited (FR-039) |
| `requested_level` | smallint | 1 = View, 2 = Edit, 3 = Edit & share (FR-007) |
| `message` | string(1000), nullable | Requester message (User Story 1) |
| `token_hash` | string(64), unique | SHA-256 of the request token used in status links (FR-021, FR-035) |
| `state` | string(16) | `pending`, `approved`, `declined`, `withdrawn`, `expired` |
| `approved_level` | smallint, nullable | Level actually granted (FR-017) |
| `decided_by_uid` | string(64), nullable | Recorded decider who answered first (FR-019) |
| `resulting_share_id` | bigint, nullable | Share created or upgraded (FR-023) |
| `pending_key` | string(128), nullable, unique | Set to the requester key only while `state = pending`; NULL otherwise. Enforces one pending request per requester and item (FR-008) |
| `expires_at` | datetime | Creation time plus the configured expiry (FR-009) |
| `created_at` | datetime | |
| `decided_at` | datetime, nullable | |

**Requester key**: `local:{uid}`, `email:{lowercased address}` or `cloudid:{lowercased Cloud ID}`. Stored in `pending_key` while pending.

### Validation rules

- `requested_level` in 1..3 (FR-007).
- `message` at most 1,000 characters (User Story 1, scenario 2).
- Email addresses pass `IEmailValidator`. Federated Cloud IDs pass `ICloudIdManager::isValidCloudId()`.
- Refuse the request when the requester already has access at or above `requested_level` (FR-012).
- Refuse the request when the item is in a group folder or external storage (FR-045).

### State transitions

```
            (create)
               │
               ▼
           pending ──approve──► approved   (terminal; share created or upgraded)
               │  ──decline──► declined   (terminal; no share, FR-029)
               │  ──withdraw─► withdrawn  (terminal; requester only, FR-037)
               │  ──expiry───► expired    (terminal; job, FR-009)
               ▼
   A new request from the same requester and item
   replaces the pending row (FR-008): the old row moves to `withdrawn`.
```

All transitions out of `pending` are conditional updates (`WHERE id = ? AND state = 'pending'`). The first decision wins and later attempts are refused (FR-019, FR-024, SC-005). The affected row count decides the outcome, so concurrent decisions cannot both succeed.

## Decider (`files_access_request_deciders`)

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `request_id` | bigint, indexed | FK to Access Request |
| `user_id` | string(64) | Recorded decider (owner, share-permission holder, or last modifier during OOO) |
| `decision_token_hash` | string(64), unique | SHA-256 of this decider's own decision token. Sent only in this decider's email links |
| `notified_at` | datetime, nullable | Notification and email sent |

**Why per-decider tokens**: The spec's FR-022 identifies the decider inside the link. If the identity were only a plain parameter, anyone holding the link could change it to a real decider's identity. A per-decider token makes the identity part of the secret, so attribution cannot be forged (see plan, Autonomous decisions, item 2).

Deciders are recomputed at creation and again at decision time (FR-015, FR-020). Rows are added and never silently removed, so the audit trail stays complete.

## Request Rule (`files_access_request_rules`)

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `folder_file_id` | bigint, indexed | Folder the rule applies to; covers its whole subtree (FR-031) |
| `creator_uid` | string(64) | Named in Activity on auto-approval (FR-032) |
| `kind` | string(8) | `group` or `domain` (FR-030) |
| `value` | string(255) | Group ID, or lowercased exact domain (no subdomain match) |
| `created_at` | datetime | |

Unique index on (`folder_file_id`, `kind`, `value`). Rules always grant View (FR-033).

## Derived views (not stored)

- **Request card**: item name, type, owner display name and avatar, folder path relative to the owner's files, size, last-modified date, thumbnail or type icon (FR-002). Computed per request; nothing extra is stored.
- **Status page**: state, requested level, notified deciders by display name, and the requester name, avatar and message as deciders see them (FR-036).

## Relationships

- Access Request 1 → * Decider
- Request Rule → folder (by `file_id`) → subtree
- Access Request → resulting Share (`oc_share`, by `resulting_share_id`)
- Item (`oc_filecache`, by `file_id`) is not owned by this app; a missing or trashed item makes the request non-actionable (FR-005, Edge Cases)

## Retention

Decided, expired and withdrawn requests are kept for audit (Edge Cases: account deletion keeps the request). A background job removes requests older than the audit retention period only if a later spec sets one; that period is out of scope for 36.
