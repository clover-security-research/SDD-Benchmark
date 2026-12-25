# Data Model: Access Requests for Files and Folders

**Feature**: 001-access-requests | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md) | **Research**: [research.md](research.md)

Two tables are added in `apps/files_sharing` through a migration (R22). Deciders are not stored (spec
Key Entities: derived from existing sharing data, R5). Shares are the existing `oc_share` rows and are
not changed in kind.

## Table: `files_sharing_access_requests`

Entity: **Access Request** (spec Key Entities).

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint, auto-increment, PK | no | |
| `token` | varchar(64) | no | One token per request (FR-034). Unique index. Used in every link about the request. |
| `file_id` | bigint | no | The requested item. Index `(file_id, state)`. |
| `owner_uid` | varchar(64) | no | Owner at request time. Spec: "the owner at the time of the request". |
| `requester_type` | smallint | no | `0` local user, `1` person without account (email), `2` Federated Cloud ID. |
| `requester_key` | varchar(255) | no | Identity used to find the requester's pending request: local UID, lower-cased email, or cloud ID. Index. |
| `requester_uid` | varchar(64) | yes | Set for `requester_type = 0`. |
| `requester_identifier` | varchar(255) | yes | Email (lower-cased) or Federated Cloud ID. |
| `requester_name` | varchar(255) | no | Typed name for external requesters; display name for local users. |
| `requester_avatar` | text | yes | Base64 PNG, at most 256 px, retrieved once for federated requesters (FR-025). Null means default avatar. |
| `requested_permissions` | smallint | no | Bitmask: View `1`, Edit `15` on folders or `3` on files, Edit & share adds `16`. |
| `message` | varchar(1000) | yes | FR-008. |
| `state` | smallint | no | `0` pending, `1` approved, `2` declined, `3` withdrawn, `4` expired, `5` superseded. Index `(state, expires_at)`. |
| `auto_approved` | boolean | no | `true` when a folder rule approved it (FR-028). Default `false`. |
| `rule_id` | bigint | yes | Rule that approved it automatically. |
| `notified_deciders` | text | yes | JSON array of decider UIDs notified at creation (status page, FR-035). |
| `decided_by_uid` | varchar(64) | yes | Decider who answered. For automatic decisions, the rule creator. |
| `decided_permissions` | smallint | yes | Level granted (FR-017). |
| `share_id` | bigint | yes | Resulting share (at most one). |
| `created_at` | integer | no | Unix time. |
| `decided_at` | integer | yes | Unix time of decision, withdrawal, expiry or supersession. |
| `expires_at` | integer | no | `created_at` + configured expiry (FR-032). |

Indexes: unique `(token)`; `(file_id, state)`; `(requester_key, file_id, state)`; `(state, expires_at)`.

### Validation rules

- `requested_permissions` must be one of the three level bitmasks for the item type (FR-007, A-10).
- `message` length ≤ 1000 characters (FR-008).
- `requester_type = 0` requires `requester_uid`; `1` requires a valid email; `2` requires a
  well-formed `user@server` cloud ID that resolves (FR-011).
- At most one row in `pending` per `(requester_key, file_id)` (FR-009). Creating a new request
  marks the existing pending row `superseded` in the same transaction.
- `share_id` is set only in `approved` (FR-012).
- `expires_at` between `created_at + 1 day` and `created_at + 90 days` (FR-040).

### State transitions

```
            create ──► pending
                         │
   ┌──────────┬──────────┼───────────┬────────────┬──────────────┐
   ▼          ▼          ▼           ▼            ▼              ▼
 approved   declined   withdrawn   expired    superseded   auto-approved
 (decider)  (decider)  (requester) (job)      (new request) (rule, at create)
```

- `pending → approved | declined` only through the conditional update in R7; the first commit wins.
- `pending → withdrawn` by the requester (FR-033). Deciders' notifications are dismissed.
- `pending → expired` by the expiry job (FR-032). The requester is emailed.
- `pending → superseded` when the same requester submits again (FR-009). Deciders see only the new one.
- Auto-approved requests are created directly as `approved` with `auto_approved = true`. They never
  pass through `pending`.
- Terminal states never change again. Decision, withdrawal and expiry links then show "no longer
  open" and perform no action (FR-037).

## Table: `files_sharing_request_rules`

Entity: **Auto-Approve Rule** (spec Key Entities).

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint, auto-increment, PK | no | |
| `folder_id` | bigint | no | Folder the rule applies to, with everything in it (FR-027). Index. |
| `creator_uid` | varchar(64) | no | Decider who created it. Recorded in Activity ("rule by [creator]"). |
| `kind` | smallint | no | `1` group membership (local), `2` email domain (no account). |
| `value` | varchar(255) | no | Group ID, or domain stored lower-cased. |
| `created_at` | integer | no | Unix time. |

Unique index `(folder_id, kind, value)`.

### Validation rules

- `kind = 1`: `value` must be an existing group, and the creator must be a member of it (FR-027).
- `kind = 2`: `value` must be a syntactically valid domain. Matching is case-insensitive (spec edge case).
- A rule approves only View requests (FR-027, FR-028). Shares it creates have View permission only
  (FR-030), whatever level was asked for.
- A rule matches a request when the item lies in the folder (the folder ID appears among the item's
  ancestor IDs) and the requester matches the kind and value.
- Rules are removed by any decider of the folder (FR-031). Removing a rule does not change existing
  auto-approved shares (spec US5 scenario 4 only affects future requests).

## Derived: deciders (not stored)

Computed when a request is created and again when a decision arrives (FR-014):

1. The owner of the item.
2. Each user with `PERMISSION_SHARE` on the item, directly or through group or team shares (R5, R26).
3. If the owner has an active out-of-office period (R12), the last user who modified the item.
4. If the set is empty at creation or decision time, the request is declined automatically and the
   requester is told (A-9).

## Configuration (app config, not a table)

See [contracts/admin-config.md](contracts/admin-config.md). Keys: master switch, guest channel,
federated channel, auto-approve channel, expiry days, approved federated server allowlist.

## Relationships

- Access request → file (`file_id`, by ID, not a foreign key).
- Access request → share (`share_id`, at most one; set only on approval).
- Auto-approve rule → folder (`folder_id`).
- Access request → auto-approve rule (`rule_id`, set only when auto-approved).
- Requester is not a new entity: local UID, email, or cloud ID, all on the request row (spec Key
  Entities).

## Notes for the implementation

- Store `token` and the HMAC secret scope as in R6. The token is not a credential that grants access;
  decider rights are re-checked at decision time (FR-021).
- Thumbnail and avatar data are size-limited (256 px), so the row stays small.
- Migration ordering: create tables first, then add indexes, in a single migration class (R22).
