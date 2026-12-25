# Data Model: Access Requests

Tables are created by one `files_sharing` migration (all names ≤ 27 chars incl. prefix for Oracle).

## `share_access_requests` (Access Request)

| Column | Type | Notes |
|--------|------|-------|
| id | bigint PK autoinc | Also the human "request reference number" shown in emails |
| file_id | bigint, indexed | Item (filecache ID) |
| owner_uid | string(64) | Owner at request time; deciders recomputed at decision time |
| requester_type | smallint | 0 local, 1 email, 2 federated |
| requester_id | string(255) | uid / email (lower-cased) / Federated Cloud ID; local value from session only |
| requester_name | string(255) | Self-declared for types 1–2 (unverified) |
| requester_avatar | string(255) null | Appdata file name of re-encoded remote avatar |
| email_verified | bool | Domain-rule gate (type 1) |
| level | smallint | 1 view, 2 edit, 3 edit_share (requested) |
| message | string(1000) null | Escaped on output |
| status | smallint | pending, approved, declined, withdrawn, expired (plus transient `deciding` during atomic claim) |
| decider_uid | string(64) null | Who decided; `null` with `rule_id` for automatic |
| decided_level | smallint null | ≤ level and ≤ decider permissions |
| decline_note | string(500) null | |
| share_id | string(64) null | Resulting share (full ID) |
| rule_id | bigint null | Rule that auto-approved |
| existing_share_id | string(64) null | Share to raise for US6 |
| created_at, decided_at, expires_at | bigint | Unix times |

Indexes: `(file_id, status)`, `(requester_type, requester_id, file_id, status)`, `(status, expires_at)`.

Invariants: at most one `pending` per (requester_type, requester_id, file_id) — a new request marks the old one `withdrawn` (replaced) in the same transaction; a `declined` row blocks re-request for 24 h.

State transitions:

```text
pending -> deciding -> approved
                    -> pending   (share creation refused by policy; decider told why)
pending -> declined | withdrawn | expired
(approved, declined, withdrawn, expired are terminal)
```

## `share_access_tokens` (credentials)

| Column | Type | Notes |
|--------|------|-------|
| id | bigint PK | |
| request_id | bigint, indexed | FK-like, deleted with the request |
| token_hash | string(64), unique | SHA-256 of the 32-byte random token; plaintext only in the email |
| purpose | smallint | decider, requester, verify |
| decider_uid | string(64) null | Set only for `decider`; identity source for attribution |
| created_at | bigint | |

Rules: `decider` and `verify` tokens are rejected unless request status is `pending`; `requester` token only permits status read and withdraw; purposes never cross-authorise.

## `share_access_rules` (Auto-approve Rule)

| Column | Type | Notes |
|--------|------|-------|
| id | bigint PK | |
| folder_id | bigint, indexed | Folder file ID; applies to it and descendants |
| creator_uid | string(64) | Must still hold Share permission at match time |
| kind | smallint | group, domain |
| value | string(255) | Group ID or lower-cased IDN-normalised domain |
| created_at | bigint | |

Unique `(folder_id, kind, value)`. Group rules require the creator to be a member of the group at creation and the requester to be a member at match time. Domain rules match the exact domain only.

## Derived / non-persisted

- **Request Card**: DTO from `CardBuilder` (name, mime icon, owner name/avatar, path [authenticated only], size, mtime, thumbnail URL).
- **Decider set**: computed by `DeciderResolver`, never stored; per-decider tokens are stored for email recipients only.

## Config keys (app config, `files_sharing`)

`access_requests_enabled` (true), `access_requests_allow_email`, `access_requests_allow_federated`, `access_requests_allow_rules` (true), `access_requests_expiry_days` (30, clamped 1–90), `access_requests_lookup_hosts` (array of CIDR / host-suffix strings).
