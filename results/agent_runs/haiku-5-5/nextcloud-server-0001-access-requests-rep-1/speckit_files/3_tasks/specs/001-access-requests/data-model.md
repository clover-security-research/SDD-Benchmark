# Data Model: Access Requests for Files and Folders

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Table names use the `oc_` prefix that Nextcloud applies. Column types follow Nextcloud migration conventions (`Types::BIGINT`, `Types::STRING` with explicit length, `Types::TEXT`, `Types::DATETIME_MUTABLE`). Exact types are set in the migration `apps/files_sharing/lib/Migration/Version36000Date20261224000000.php`.

## Entity: AccessRequest (`*_files_access_requests`)

Maps to the spec's "Access Request" entity.

| Field | Type | Constraints | Notes |
|---|---|---|---|
| `id` | bigint, auto-increment | PK | Internal only. Never shown in links (R-2). |
| `token` | string(32) | unique, not null | Public identifier for every link (FR-033). From `ISecureRandom`. |
| `file_id` | bigint | not null, indexed | Item the request is for (FR-001). |
| `owner_uid` | string(64) | not null | Item owner at request time. |
| `requester_type` | string(16) | not null | `local`, `email`, or `federated` (enum `RequesterType`). |
| `requester_id` | string(255) | not null | User ID, email address, or Federated Cloud ID. |
| `requester_display_name` | string(255) | not null | Name shown to deciders. Cloud ID when the remote gives no name (spec Edge Cases). |
| `requester_avatar_url` | string(2048) | nullable | Federated requesters only; stored once at submission (FR-018). |
| `requested_level` | smallint | not null | Permission bitmask. View = 1 (read). Edit = read, update, create, delete = 15 for folders; for files Edit is read and update = 3 (FR-008). Edit & share = Edit + share (16). |
| `message` | text | nullable, max 1,000 chars | Enforced in service and in the API schema (FR-009). |
| `status` | string(16) | not null, indexed | `pending`, `approved`, `declined`, `withdrawn`, `expired` (enum `AccessRequestStatus`). |
| `decided_by` | string(255) | nullable | Decider user ID, or decider identifier from an email token (FR-027). |
| `decided_level` | smallint | nullable | Level actually granted or upgraded to; capped at `requested_level` (spec Assumptions). |
| `share_id` | bigint | nullable | Resulting or upgraded share (`oc_share.id`). Zero or one (spec Key Entities). |
| `rule_id` | bigint | nullable | Set when auto-approved by a rule (FR-037). |
| `decline_note` | text | nullable | Optional note from the decider (FR-022). |
| `created_at` | datetime | not null | |
| `decided_at` | datetime | nullable | |
| `expires_at` | datetime | not null | `created_at` + configured expiry (FR-015). |

**Indexes**: unique on `token`. Index on `(file_id, requester_type, requester_id, status)` for "one pending request per requester and item" (FR-010). Index on `(status, expires_at)` for the expiry job. Index on `(file_id, status)` for the sidebar list.

**Uniqueness rule (FR-010)**: a new request for the same `(file_id, requester_type, requester_id)` while one is `pending` replaces it. The service sets the old row to `withdrawn` with a note, in the same transaction. This is enforced in the service, not with a partial unique index, because partial indexes are not portable across the supported databases.

**Validation rules**:
- `requested_level` must be one of View, Edit, Edit & share (FR-008). Any other value is rejected.
- `requester_type = email` requires a syntactically valid email address; `federated` requires a valid Federated Cloud ID (format validated before lookup, FR-017, via `ICloudIdManager::isValidCloudId`).
- `local` requesters must have a user ID that exists.
- `message` length is at most 1,000 characters (FR-009).
- `decided_level` must be less than or equal to `requested_level` (spec Assumptions).

**State transitions**:

```text
pending --approve--> approved   (sets decided_by, decided_level, share_id, decided_at)
pending --decline--> declined   (sets decided_by, decline_note, decided_at)
pending --withdraw-> withdrawn  (requester only; decided_at)
pending --replaced-> withdrawn  (new request from same requester for same item, FR-010)
pending --expiry---> expired    (daily job; requester notified, FR-015)
pending --auto-----> approved   (rule match; rule_id set, decided_by = rule creator, FR-036)
```

Terminal states (`approved`, `declined`, `withdrawn`, `expired`) do not change. A later decision on a terminal request is refused and returns the current state (FR-023, Edge Cases). A declined requester may submit again; that creates a new request (Edge Cases, Assumptions).

## Entity: DecisionToken (`*_files_access_tokens`)

Email decision links (FR-027, R-7).

| Field | Type | Constraints | Notes |
|---|---|---|---|
| `id` | bigint | PK | |
| `request_id` | bigint | not null, FK to `*_files_access_requests.id`, indexed | |
| `token_hash` | string(64) | unique, not null | SHA-256 of the random token. The plain token is only in the email. |
| `decider_uid` | string(64) | nullable | Decider the link names. Null only for the requester-side status token, which has no decision rights. |
| `decider_email` | string(255) | nullable | Used when the decider has no account context. |
| `purpose` | string(16) | not null | `decide` or `status`. |
| `expires_at` | datetime | not null | Equal to the request's `expires_at`. |
| `used_at` | datetime | nullable | Set when the decision is applied. |

**Rules**: A `decide` token is valid only while its request is `pending` and before `expires_at`, and only when the named decider still has Share permission at decision time (FR-027, FR-028). A `status` token is read-only and is the only token type shown on the status page without a decision action.

## Entity: AutoApproveRule (`*_files_access_rules`)

Maps to the spec's "Auto-Approve Rule" entity (FR-035 to FR-041).

| Field | Type | Constraints | Notes |
|---|---|---|---|
| `id` | bigint | PK | |
| `folder_id` | bigint | not null, indexed | Folder the rule applies to. Covers everything inside it (FR-036). |
| `creator_uid` | string(64) | not null | Decider who created it. Named in activity (FR-037). |
| `kind` | string(16) | not null | `group` or `email_domain`. |
| `value` | string(255) | not null | Group ID, or lower-cased domain (rule matching in spec Assumptions). |
| `created_at` | datetime | not null | |

**Unique**: `(folder_id, kind, value)`.

**Validation rules**:
- Only deciders of the folder can create a rule (FR-035). Group rules require that the creator is a member of the group (spec Assumptions).
- `value` for `email_domain` is lower-cased and must be a valid domain. Subdomains are not matched unless listed (spec Assumptions).
- Any decider of the folder can delete a rule (FR-039).

**Application**: A request whose `requested_level` is View, and whose requester matches a rule on any ancestor folder of the item, is approved at View at once (FR-036, FR-041). Level above View is not auto-approved. Requester type `local` matches `group` rules. Requester type `email` matches `email_domain` rules. Federated requests do not match rules in this release.

## Relationships

```text
oc_files_access_requests  N --- 1  oc_filecache (file_id, by value)
oc_files_access_requests  N --- 0..1  oc_share (share_id)
oc_files_access_requests  N --- 0..1  oc_files_access_rules (rule_id)
oc_files_access_tokens    N --- 1  oc_files_access_requests (request_id)
oc_files_access_rules     N --- 1  oc_filecache (folder_id, by value)
```

`file_id` and `folder_id` are stored as values, not enforced foreign keys to `oc_filecache`, because file cache rows can be removed and recreated. Orphaned requests are expired or withdrawn by the expiry job when the item no longer exists (Edge Cases, FR-005).

## Retention

Request and token rows follow the instance's existing audit and activity retention (spec Assumptions). Tokens are deleted when their request reaches a terminal state and the retention window ends. The exact cleanup is part of the expiry job in PR 4.
