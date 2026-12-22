# Data Model: Access Requests for Files and Folders

**Feature**: `001-file-access-requests` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

There are three new tables, owned by `files_sharing`. They are created by one migration
`apps/files_sharing/lib/Migration/Version36000Date20261212000000.php` (a `SimpleMigrationStep` that
adds tables with `hasTable` guards, following the existing `Version33000…` files). Each table has
an AppFramework `Entity` and `QBMapper` under `apps/files_sharing/lib/AccessRequest/Db/`.

Name limits: table names ≤ 27 characters without prefix, index names ≤ 30, and portable column
types only (`Types::BIGINT`, `STRING`, `TEXT`, `SMALLINT`, `BOOLEAN` nullable). Booleans are
`notnull => false` because of Oracle.

---

## Level → permission mapping

| Level (API value) | Folder permissions | File permissions |
|-------------------|--------------------|------------------|
| `view` (1)        | `READ` = 1         | `READ` = 1 |
| `edit` (2)        | `READ\|UPDATE\|CREATE\|DELETE` = 15 | `READ\|UPDATE` = 3 |
| `edit_share` (3)  | 15 \| `SHARE` = 31 | 3 \| `SHARE` = 19 |

The approved permissions are `levelPermissions(level, nodeType) & deciderNode->getPermissions()`.
If the result loses `READ`, the approval is refused. The highest level a decider may grant is the
largest level whose mapped permissions are a subset of the decider's node permissions, and it is
also ≤ the requested level (FR-014).

For email shares (`TYPE_EMAIL`) and federated shares (`TYPE_REMOTE`), the effective permissions
are further limited by what the share provider supports. `sharebymail` allows READ, plus
UPDATE/CREATE for folders, but not SHARE. The policy error is surfaced as described in research R10.

---

## Entity: AccessRequest — table `share_access_requests`

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | BIGINT unsigned, autoincrement | no | PK |
| `file_id` | BIGINT | no | Numeric ID from `/f/{fileid}`. Never validated at submit time (R3). |
| `owner_uid` | STRING(64) | yes | Item owner. Set when the request is resolved, updated on decision (ownership transfer). |
| `requester_type` | SMALLINT | no | `0` local, `1` email, `2` federated. |
| `requester_id` | STRING(255) | no | uid / lowercased email / normalised Cloud ID. |
| `requester_name` | STRING(64) | no | Display name: the user's display name (local), or self-given / address-book name. |
| `requester_avatar` | TEXT | yes | Federated only: base64 64×64 PNG re-encoded by the server (R11). |
| `requester_lang` | STRING(10) | yes | Language for requester emails. |
| `verified` | BOOLEAN | yes | Federated: lookup succeeded. Local: always true. Email: true once confirmed. |
| `email_confirmed_at` | BIGINT | yes | Unix time. Required before forwarding email requests (FR-010). |
| `requested_level` | SMALLINT | no | 1/2/3 |
| `message` | TEXT | yes | Plain text, ≤ 1 000 characters, stored raw and escaped at output. |
| `status` | SMALLINT | no | See the state machine below. |
| `pending_key` | STRING(64) | yes | `sha256(file_id:requester_type:requester_id)` while the status is `unconfirmed`/`received`/`pending`/`deciding`, otherwise NULL. A **unique** index enforces one open request per requester and item (FR-006). |
| `linked_share_id` | STRING(64) | yes | Full provider-prefixed share ID (see Share below). Upgrade requests: the existing share. Approvals: the created share. |
| `parent_request_id` | BIGINT | yes | Remainder request created after partial auto-approval (US6-AS2). |
| `decided_by` | STRING(64) | yes | Decider uid (never taken from link parameters). |
| `decided_by_rule` | BIGINT | yes | Rule ID for automatic approvals. |
| `decided_via` | SMALLINT | yes | `0` notification, `1` sidebar, `2` email, `3` rule. Used for metrics. |
| `decided_level` | SMALLINT | yes | Level actually granted. |
| `decline_note` | TEXT | yes | ≤ 1 000 characters, plain text. |
| `undeliverable_reason` | SMALLINT | yes | `1` out-of-scope storage, `2` not found / owner is requester (never shown). |
| `status_token_hash` | STRING(64) | no | `sha256` of the requester status token. **Unique** index. |
| `created_at` | BIGINT | no | |
| `expires_at` | BIGINT | no | `created_at + expiry_days*86400`. For `unconfirmed`, `created_at + 86400`. |
| `decided_at` | BIGINT | yes | |

**Indexes**: `sar_pending_key_uniq` (unique `pending_key`), `sar_status_token_uniq` (unique
`status_token_hash`), `sar_file_status_idx` (`file_id`, `status`), `sar_requester_idx`
(`requester_type`, `requester_id`), `sar_status_expires_idx` (`status`, `expires_at`).

### Validation rules

- `requested_level ∈ {1,2,3}`.
- `requester_name`: trimmed, 1–64 characters, no control characters.
- Email: `IMailer::validateMailAddress()`. Stored lowercased.
- Cloud ID: `ICloudIdManager::isValidCloudId()`, then stored as `resolveCloudId()->getId()`. It is
  refused if the remote resolves to this instance (`ICloudId::getRemote()` equals the local
  server URL). Such users should log in instead.
- `message` / `decline_note`: ≤ 1 000 characters after trimming. HTML is not stripped but always
  escaped at output.
- Requester type availability follows the admin settings (FR-032). Disabled types → HTTP 400 with
  the generic error.
- At most 50 open requests per (`requester_type`, `requester_id`) (R14).

### State machine

```text
             (email requester)                 (local / federated requester)
 submit ──▶ unconfirmed ──confirm──▶ received ◀── submit
               │                        │
       24h ────┘ (deleted)              │ ProcessRequestJob
                                        ├──▶ undeliverable   (not found / out of scope / owner==requester)
                                        ├──▶ approved        (rule match at requested level == view)
                                        └──▶ pending ──┬──▶ deciding ──┬──▶ approved
                                                       │               ├──▶ declined
                                                       │               └──▶ pending   (share creation failed → rollback)
                                                       ├──▶ withdrawn  (requester)
                                                       ├──▶ expired    (expires_at, item deleted, requester disabled/deleted)
                                                       └──▶ replaced   (new request by same requester for same item; FR-006)
 unconfirmed/received ──▶ withdrawn | replaced
 undeliverable ──▶ expired (at expires_at)
```

Status codes: `0` unconfirmed, `1` received, `2` pending, `3` deciding, `4` approved,
`5` declined, `6` withdrawn, `7` expired, `8` undeliverable, `9` replaced.

The requester-visible status maps `received`, `deciding` and `undeliverable` (not-found case) to
**pending**, and `replaced` to **withdrawn**. The out-of-scope `undeliverable` case is shown as
"could not be delivered" only to confirmed or logged-in requesters (spec edge case).

**Replace semantics (FR-006)**: inside one transaction, set the old open row to `replaced`
(`pending_key = NULL`), dismiss its notifications, mark its links used, then insert the new row.
If the old row is `deciding` at that moment, the new submit returns `409 already_being_decided`.

---

## Entity: DecisionLink — table `share_access_req_links`

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | BIGINT unsigned, autoincrement | no | PK |
| `request_id` | BIGINT | no | FK → `share_access_requests.id`, enforced by code. Deleted with the request. |
| `decider_uid` | STRING(64) | no | The decider this link was issued to. |
| `token_hash` | STRING(64) | no | `sha256(token)`. **Unique**. |
| `expires_at` | BIGINT | no | = `request.expires_at` (FR-016). |
| `notified_at` | BIGINT | yes | Set when the notification and email were sent. Guarantees one of each per decider (FR-015). |
| `used_at` | BIGINT | yes | Set when any decision is applied, or on withdraw, replace or expiry. A link is valid only while `used_at IS NULL`. |

**Indexes**: `sarl_token_uniq` (unique `token_hash`), `sarl_request_idx` (`request_id`),
`sarl_decider_idx` (`decider_uid`).

**Validity check** (`DecisionLinkService::resolve(token)`): the row exists, `used_at IS NULL`,
`expires_at > now`, the request status is `pending`, and `DeciderService::assertDecider(decider_uid)`
passes. Any failure means the page shows the current state with no action (US2-AS8), and
`throttle()` is called when the token is unknown.

---

## Entity: AutoApproveRule — table `share_access_rules`

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | BIGINT unsigned, autoincrement | no | PK |
| `folder_id` | BIGINT | no | File ID of a folder in a home storage. |
| `creator_uid` | STRING(64) | no | |
| `kind` | SMALLINT | no | `0` group, `1` domain |
| `value` | STRING(255) | no | Group ID, or ASCII (IDN) lowercased domain. |
| `created_at` | BIGINT | no | |

**Indexes**: `sar_rules_folder_idx` (`folder_id`); unique `sar_rules_uniq` (`folder_id`, `kind`, `value`).

### Validation rules

- The creator must pass the decider check on `folder_id`, and the node must be a `Folder` in scope (R4).
- Group rule: `IGroupManager::isInGroup(creator, value)` must hold at creation time.
- Domain rule: matches `^(?=.{1,253}$)([a-z0-9-]{1,63}\.)+[a-z]{2,63}$` after `idn_to_ascii` and
  lowercasing. No wildcards. Not allowed when email requests are disabled.
- The admin `access_requests_allow_rules = false` hides the rules and makes evaluation return no
  match (US6-AS6). Existing rows are kept but ignored.
- Lapse (FR-024): the rule is evaluated only if the creator is still a decider of the folder (and
  still in the group). Lapsed rules stay listed with a "no longer active" marker so deciders can
  remove them.
- Any decider of the folder may delete any rule (FR-026). Rules are deleted when their folder is
  deleted (`NodeDeletedEvent`) or their creator is deleted.

---

## Existing entity: Share (`oc_share`, via `OCP\Share\IShare`)

The data model does not change. The relationship is
`AccessRequest.linked_share_id → IShare::getId()` (`ocinternal:<id>`, `ocMailShare:<id>` or
`ocFederatedSharing:<id>`, depending on the provider). The full provider-prefixed ID string is stored, which is why `linked_share_id` is
`STRING(64)` and not BIGINT.

---

## Configuration (app config `files_sharing`, ConfigLexicon)

| Key | Type | Default | Notes |
|---|---|---|---|
| `access_requests_enabled` | bool | `true` | Master switch (FR-032). |
| `access_requests_allow_email` | string `''\|yes\|no` | `''` | `''` = follow whether share-by-mail is available. |
| `access_requests_allow_federated` | string `''\|yes\|no` | `''` | `''` = follow outgoing federated sharing. |
| `access_requests_allow_rules` | bool | `true` | |
| `access_requests_expiry_days` | int | `30` | Clamped 1–90. |
| `access_requests_metric_link_opens` / `_not_found` | int (lazy) | `0` | Metrics counters flushed from the distributed cache (R19). |
