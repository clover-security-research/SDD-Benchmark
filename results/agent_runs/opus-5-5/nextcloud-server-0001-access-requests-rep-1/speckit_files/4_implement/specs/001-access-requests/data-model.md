# Data Model: Access Requests for Files and Folders

**Feature**: `001-access-requests` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

Three new tables in the `files_sharing` app, created by migration
`apps/files_sharing/lib/Migration/Version36000Date20261212120000.php` (app version in
`apps/files_sharing/appinfo/info.xml` bumped to trigger it). Entities use
`OCP\AppFramework\Db\Entity` + `QBMapper`, like `OCA\Files_Sharing\External\ExternalShare`.
Table and index names respect Nextcloud's Oracle limits (≤ 27 characters for tables, ≤ 30 for
indexes, without prefix).

## 1. `share_access_requests` — Access request

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint, autoincrement | no | PK |
| `file_id` | bigint | no | `/f/` file ID as submitted. Not a foreign key: may point to an unknown/ineligible ID for public submissions (R10). |
| `owner_uid` | string(64) | yes | Owner at request time; `null` when the item was not eligible at submission. |
| `requester_type` | smallint | no | `1` local, `2` email, `3` federated |
| `requester_id` | string(255) | no | local: user ID; email: normalised address; federated: Cloud ID |
| `requester_name` | string(255) | no | local: display name at request time; others: as typed (≤ 64 chars after trim) |
| `requester_avatar` | bool | no | `true` if a verified remote avatar is stored in app data (`access-requests/avatars/{id}`) |
| `requested_level` | smallint | no | `1` View, `2` Edit, `3` Edit & share |
| `message` | text | yes | ≤ 1,000 characters, stored raw, always rendered as plain text |
| `status` | smallint | no | see state machine below |
| `close_reason` | string(32) | yes | `item_unavailable`, `share_removed`, `replaced`, `user_deleted`, `unavailable_at_submission` |
| `upgrade_share_id` | string(64) | yes | requester's existing direct user share (upgrade request, US4) |
| `auto_share_id` | string(64) | yes | View share created by an auto-approve rule while the rest stays pending |
| `result_share_id` | string(64) | yes | share created or upgraded on approval |
| `decided_by_uid` | string(64) | yes | decider user ID |
| `decided_by_rule` | bigint | yes | rule ID (automatic approval) |
| `decided_by_rule_creator` | string(64) | yes | copied so the attribution survives rule deletion |
| `decision_source` | string(16) | yes | `notification`, `sidebar`, `email`, `api`, `rule` |
| `decided_level` | smallint | yes | ≤ `requested_level` |
| `decline_note` | text | yes | ≤ 1,000 characters, plain text |
| `owner_away_until` | bigint | yes | out-of-office end timestamp captured at creation (FR-015) |
| `secret_hash` | string(64) | no | `sha256` of the requester secret; unique |
| `created_at` | bigint | no | unix time |
| `verified_at` | bigint | yes | set when an email address was confirmed; equals `created_at` for local/federated |
| `decided_at` | bigint | yes | approval/decline/withdraw/expire/close time |

**Indexes**: `sar_secret_uniq` (unique `secret_hash`), `sar_file_status_idx` (`file_id`, `status`),
`sar_requester_idx` (`requester_type`, `requester_id`, `file_id`), `sar_status_created_idx`
(`status`, `created_at`), `sar_owner_idx` (`owner_uid`).

### Validation rules

- `requested_level ∈ {1,2,3}`; for **upgrade** requests it must be strictly greater than the
  requester's current level; for any request, a level the requester already has is refused.
- `message`, `decline_note`: ≤ 1,000 characters (multibyte-safe `mb_strlen`); control characters
  other than newline stripped.
- `requester_name`: 1–64 characters after trim; required for email/federated.
- `requester_id` (email): valid per `IEmailValidator`, lowercased, IDN domain converted.
- `requester_id` (federated): parses with `ICloudIdManager::resolveCloudId()` and is not a local
  Cloud ID of this instance (local users must log in).
- Requester ≠ decider (FR-023) is enforced at decision time, not stored.
- At most one row with `status ∈ {pending, approving}` per (`requester_type`, `requester_id`,
  `file_id`) (FR-007). Enforced in the service: inserting a new pending row first withdraws the old
  one with `close_reason = replaced` inside the same transaction.

### State machine

```text
                 (email requester submits)
                         │
                         ▼
                   ┌────────────┐  48 h without confirm   ┌─────────┐
                   │ unverified │ ───────────────────────▶ │ deleted │
                   └─────┬──────┘                          └─────────┘
                confirm  │  (item ineligible → closed:unavailable_at_submission)
                         ▼
 local / federated ─▶ ┌─────────┐  claim (conditional update)  ┌───────────┐  share ok  ┌──────────┐
     submit           │ pending │ ───────────────────────────▶ │ approving │ ─────────▶ │ approved │
                      └──┬──┬───┘ ◀─────────────────────────── └───────────┘            └──────────┘
                         │  │      policy failure / stale > 10 min
           ┌─────────────┘  └──────────────┬──────────────────┬─────────────────┐
           ▼                               ▼                  ▼                 ▼
     ┌──────────┐                   ┌───────────┐      ┌──────────┐      ┌────────┐
     │ declined │                   │ withdrawn │      │ expired  │      │ closed │
     └──────────┘                   └───────────┘      └──────────┘      └────────┘
```

| Status | Value | Terminal | Entered by |
|---|---|---|---|
| `unverified` | 0 | no | email submission |
| `pending` | 1 | no | local/federated submission, email confirmation, approval rollback |
| `approving` | 2 | no | decider/rule claim (transient) |
| `approved` | 3 | yes | share created/upgraded |
| `declined` | 4 | yes | decider |
| `withdrawn` | 5 | yes | requester (status page / card) or replacement |
| `expired` | 6 | yes | daily job after `access_requests_expiry_days` |
| `closed` | 7 | yes | item deleted, upgrade share removed, user deleted, ineligible at submission |

Every transition into a terminal state: dismisses all `access_request` notifications for the
request, invalidates all decider rows, dispatches the matching event (→ Activity + audit), and
informs the requester (except `withdrawn` and `closed:replaced`).

**Public status mapping** (requester view, FR-005): `closed` with
`close_reason = unavailable_at_submission` is shown as `pending` until `created_at + expiry`, then
as `expired` — indistinguishable from a real request no one answered. `approving` is shown as
`pending`.

## 2. `share_access_req_deciders` — Decider link

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint, autoincrement | no | PK |
| `request_id` | bigint | no | → `share_access_requests.id` (deleted with it) |
| `user_id` | string(64) | no | decider notified at creation |
| `secret_hash` | string(64) | yes | `sha256` of the decider secret; `null` if the decider has no email address (no email link) |
| `invalidated` | bool | no | set on any terminal transition or if the user stops being a decider |
| `created_at` | bigint | no | |

**Indexes**: `sard_secret_uniq` (unique `secret_hash`), `sard_request_idx` (`request_id`),
`sard_user_idx` (`user_id`).

**Rules**: A decider link is usable iff `invalidated = false` ∧ request `status = pending` ∧
`now < request.created_at + expiry` ∧ `user_id` is still a decider (recomputed) ∧
`user_id ≠ requester`. The link's identity is `user_id`; nothing in the URL can override it.
Deciders who become deciders after creation have no row and decide in-app only.

## 3. `share_access_req_rules` — Auto-approve rule

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint, autoincrement | no | PK |
| `folder_id` | bigint | no | file ID of the folder the rule is attached to |
| `owner_uid` | string(64) | no | owner of the folder at creation (for cleanup on transfer/deletion) |
| `creator_uid` | string(64) | no | decider who created the rule |
| `kind` | smallint | no | `1` group, `2` domain |
| `value` | string(255) | no | group ID, or lowercase ASCII (IDN) domain |
| `created_at` | bigint | no | |

**Indexes**: `sarr_folder_idx` (`folder_id`), `sarr_creator_idx` (`creator_uid`), unique
`sarr_folder_kind_val_uniq` (`folder_id`, `kind`, `value`).

**Validation**:
- Folder must be a supported folder (R4) and the creator must be a decider on it.
- Group rules: creator must be a member of the group (FR-031).
- Domain rules: exact domain (`/^(?=.{1,253}$)([a-z0-9-]{1,63}\.)+[a-z0-9-]{2,63}$/` after
  `idn_to_ascii`), no `@`, no wildcard character (`*` rejected as invalid syntax; the UI warns on
  free-mail domains, FR-036).
- Applies only when: rules switch on; creator still a decider on the folder; (group) creator and
  requester members of the group; (domain) requester is a verified email requester with exactly that
  domain. Grants `VIEW` only.
- Removing: any current decider of the folder.
- Cleanup: deleted with the folder (`NodeDeletedEvent`), with the creator (`UserDeletedEvent`), and
  group rules with the group (`GroupDeletedEvent`).

## 4. Access request settings (app config, `files_sharing`)

Declared in `apps/files_sharing/lib/Config/ConfigLexicon.php`; see [research.md R15](./research.md#r15-settings-fr-039)
for keys, types and defaults. Validation: `expiry_days` integer 1–90; each allowlist entry is either
a hostname suffix starting with `.` or a full hostname (`[a-z0-9.-]`), or a CIDR accepted by
`OCP\Security\Ip\IRange::isValid()`; at most 50 entries.

## 5. Derived / non-persisted concepts

- **AccessLevel** (PHP enum): `VIEW=1`, `EDIT=2`, `EDIT_SHARE=3` with
  `permissions(bool $isFolder): int` and `fromPermissions(int, bool): ?AccessLevel`.
- **Deciders** (computed, R5): `DeciderResolver::getDeciders(Node $ownerNode): array<string uid, int permissions>`.
- **Allowed levels for a decider**: `{L | L ≤ requested ∧ permissions(L) ⊆ deciderPermissions}`.
- **Requester avatar**: app data file `files_sharing/access-requests/avatars/{requestId}` (federated
  only); served via the request-scoped avatar endpoint (see contracts), never proxied live.

## Relationships

```text
share_access_requests 1 ──── 0..n share_access_req_deciders
share_access_requests n ──── 0..1 oc_share            (result_share_id / upgrade_share_id / auto_share_id)
share_access_req_rules n ─── 1 folder (file_id)       ;  share_access_requests n ── 0..1 share_access_req_rules (decided_by_rule)
filecache item 1 ──── 0..n share_access_requests      (by file_id, not enforced)
```
