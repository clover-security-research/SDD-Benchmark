# Phase 1 Data Model: Access Requests for Files and Folders

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Three new tables, created by one migration in `apps/files_sharing/lib/Migration/`. Names are given without the instance's table prefix and stay within the 27-character limit. Entities are `OCP\AppFramework\Db\Entity` classes with `QBMapper` mappers.

Deciders are not stored (research R3). Shares are the existing share records.

## Access Request — `share_access_requests`

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint, auto-increment | no | primary key |
| `reference` | string(16) | no | support reference shown in emails; random, not a credential, no lookup route |
| `file_id` | bigint | no | the item |
| `owner_uid` | string(64) | no | item owner when the request was created |
| `requester_type` | smallint | no | 0 local, 1 no-account (email), 2 federated |
| `requester_id` | string(255) | yes | user id, normalised email or normalised Cloud ID; `NULL` after retention purge |
| `requester_name` | string(64) | yes | typed by the requester (types 1, 2); `NULL` for local users and after purge |
| `has_picture` | boolean | no | a validated, re-encoded picture is stored in app data for this request |
| `requested_level` | smallint | no | 1 View, 2 Edit, 3 Edit & share |
| `message` | text | yes | plain text, at most 1,000 characters |
| `state` | smallint | no | 0 pending, 1 approved, 2 declined, 3 withdrawn, 4 expired, 5 superseded |
| `pending_key` | string(64) | yes | SHA-256 of `file_id\|requester_type\|requester_id` while pending, else `NULL` |
| `status_secret_hash` | string(64) | yes | SHA-256 of the requester's status secret; `NULL` once superseded |
| `decided_by` | string(64) | yes | decider user id (for rule decisions: the rule's creator) |
| `decided_via` | smallint | yes | 0 in app, 1 email link, 2 rule |
| `rule_id` | bigint | yes | the rule applied, when `decided_via` = 2 |
| `approved_level` | smallint | yes | set on approval |
| `decision_note` | string(1000) | yes | optional note on decline |
| `share_id` | string(64) | yes | full id of the share created or raised; empty when approval changed nothing |
| `closed_reason` | smallint | yes | 0 none, 1 item gone, 2 requester account deleted |
| `created_at` | bigint | no | Unix time |
| `decided_at` | bigint | yes | Unix time of approve/decline |
| `closed_at` | bigint | yes | Unix time the request left pending |
| `purged_at` | bigint | yes | Unix time personal data was removed |

**Indexes**

- unique (`pending_key`) — at most one pending request per requester and item (FR-008)
- unique (`status_secret_hash`)
- (`file_id`, `state`) — sidebar list, per-item rate count
- (`requester_type`, `requester_id`, `created_at`) — own request lookup, per-recipient rate count
- (`state`, `created_at`) — expiry job
- (`state`, `closed_at`) — retention job

**Validation**

- `requested_level` ∈ {1, 2, 3}; for `requester_type` 1 and 2 only {1, 2} (FR-006). Anything else is rejected.
- `message` ≤ 1,000 characters; `requester_name` 1–64 characters; both stored as given and escaped on output, control characters removed.
- Email validated with `IEmailValidator`; Cloud ID resolved with `ICloudIdManager`.
- A request is accepted only when the item classifies as `requestable` (research R2) and the matching admin switches are on.
- A local requester who already holds the requested level or more is rejected.

**State transitions**

```text
                  ┌──────────── approve (decider, email link or rule) ──▶ approved
                  ├──────────── decline (decider or email link) ───────▶ declined
   pending ───────┼──────────── withdraw (requester) ──────────────────▶ withdrawn
                  ├──────────── new request by same requester ─────────▶ superseded
                  └──────────── expiry job / item gone / account deleted ▶ expired
```

- All transitions start from `pending`, are done with `UPDATE … WHERE state = pending` and are final (research R6).
- Leaving `pending` clears `pending_key`, sets `closed_at`, deletes the request's decision links and dismisses decider notifications.
- `superseded` is shown to the requester as withdrawn; its status secret is cleared so the old status link stops working.
- `approved` requires a share operation that succeeded in the same transaction, or the finding that the requester already holds the approved level.

## Decision Link — `share_access_req_links`

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint, auto-increment | no | primary key |
| `request_id` | bigint | no | the request |
| `decider_uid` | string(64) | no | the person the email was sent to; the only source of the decider for email decisions |
| `secret_hash` | string(64) | no | SHA-256 of the decision secret |
| `expires_at` | bigint | no | creation + 7 days |

**Indexes**: unique (`secret_hash`); (`request_id`); (`expires_at`).

**Rules**

- Created when the decider's email is sent, one row per decider per request. Not created when deciding from email is switched off.
- Usable only while: the row exists and is not expired, the request is pending, the decider's account is enabled, the decider is a current decider of the item, and the admin switch is on.
- Holds no level and no action. The action comes from a fixed set in the URL and maps to the requested level or to View.
- Rows are deleted when the request closes and by the daily job once expired.

## Auto-approve Rule — `share_access_rules`

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint, auto-increment | no | primary key |
| `folder_id` | bigint | no | file id of the folder the rule belongs to |
| `creator_uid` | string(64) | no | the decider who added it; approvals are made as this person |
| `kind` | smallint | no | 0 group, 1 email domain |
| `value` | string(255) | no | group id, or domain in lower case ASCII |
| `created_at` | bigint | no | Unix time |

**Indexes**: (`folder_id`); unique (`folder_id`, `kind`, `value`); (`creator_uid`); (`kind`, `value`).

**Validation**

- `folder_id` must be a folder in a requestable location and the creator a current decider of it.
- Group rule: the group exists and the creator is a member.
- Domain rule: a syntactically valid host name, no wildcard, no `@`, stored lower-cased in ASCII form.
- Rules always grant View; there is no level column.

**Lifecycle**: removed by any decider of the folder, or automatically when the folder, the creator's account or the group is deleted. A rule whose creator is no longer a decider or group member stays listed but is not applied (FR-040).

## Requester picture (app data)

- Location: `files_sharing` app data, folder `access-requests`, file `<request id>.png`.
- Only for federated requesters, only after validation and re-encoding (research R10); local requesters use their account avatar.
- Deleted with the retention purge.

## Relationships

```text
Access Request 1 ── 0..n Decision Link        (request_id)
Access Request n ── 0..1 Auto-approve Rule    (rule_id, when decided by rule)
Access Request n ── 0..1 Share                (share_id; existing share tables)
Auto-approve Rule n ── 1 Folder               (folder_id; file cache)
```

## Configuration values

Listed in research R14. All are read through `AccessRequestConfig`.
