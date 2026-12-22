# Data Model: Access Requests for Files and Folders

**Feature**: `001-access-requests` | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Three new tables, created by one migration in `apps/files_sharing/lib/Migration/Version36000Date20261212000000.php` (files_sharing `info.xml` version bumped so it runs). Entities are `OCP\AppFramework\Db\Entity` subclasses with `QBMapper` mappers under `apps/files_sharing/lib/AccessRequest/Db/`. Table and index names respect Nextcloud's length limits (table ≤ 27 chars without prefix, index ≤ 30 chars).

---

## 1. Access Request — table `share_access_requests`

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | BIGINT unsigned, autoincrement | no | PK |
| `file_id` | BIGINT | no | `filecache.fileid` the requester asked for (item, not path — follows moves/renames) |
| `owner_uid` | STRING(64) | yes | Owner at creation time. `NULL` when the ID could not be located or is out of scope (R-05) |
| `item_state` | STRING(16) | no | `ok` \| `unknown` \| `out_of_scope` — evaluated at creation; never exposed to the requester on public pages |
| `requester_type` | STRING(16) | no | `local` \| `email` \| `federated` |
| `requester_id` | STRING(255) | no | user ID / lower-cased email / normalised Federated Cloud ID |
| `requester_name` | STRING(255) | no | display name shown to deciders (form name, local display name, or resolved federated name) |
| `requester_email` | STRING(255) | yes | address for confirmation/decision emails (local: user's email at creation if any) |
| `has_avatar` | BOOLEAN | no, default false | federated only: avatar stored in app data `access-request-avatars/{id}.png` |
| `requested_level` | STRING(16) | no | `view` \| `edit` \| `edit_share` |
| `message` | STRING(1000) | yes | plain text, ≤ 1,000 chars (FR-002) |
| `status` | STRING(16) | no | see state machine |
| `upgrade_share_id` | BIGINT | yes | existing share to raise (FR-009 / partial auto-approval) |
| `decided_by` | STRING(64) | yes | decider UID (for rule approvals: rule creator) |
| `decision_source` | STRING(16) | yes | `notification` \| `sidebar` \| `email` \| `rule` |
| `auto_rule_id` | BIGINT | yes | rule that granted View (FR-027) |
| `decided_level` | STRING(16) | yes | level actually granted |
| `decision_note` | STRING(1000) | yes | decline note / system note code (`already_has_access`) |
| `share_id` | BIGINT | yes | created or upgraded share |
| `requester_token_hash` | STRING(64) | no | `sha256` hex of requester status token (R-11) |
| `created_at` | BIGINT | no | unix time |
| `expires_at` | BIGINT | no | `created_at + expiry_days*86400` |
| `claimed_at` | BIGINT | yes | set while `processing` (R-10) |
| `decided_at` | BIGINT | yes | time of leaving `pending` (any terminal state) |

**Indexes**
- `share_ar_token_uniq` UNIQUE (`requester_token_hash`)
- `share_ar_file_status` (`file_id`, `status`) — sidebar list, ancestor queries
- `share_ar_requester` (`requester_type`, `requester_id`, `file_id`, `status`) — "one pending per requester and item" (FR-007) and card state
- `share_ar_status_exp` (`status`, `expires_at`) — expiry job

**Validation rules**
- `requested_level` ∈ levels; for `upgrade` requests strictly higher than the requester's current level (FR-009; "Request edit access" hidden at `edit_share`).
- `message` ≤ 1,000 chars after trimming; `requester_name` 1–255 chars, trimmed, stored raw, always rendered as plain text (FR-033).
- `email`: `IEmailValidator::isValid()`; federated: `ICloudIdManager::isValidCloudId()` and remote ≠ this instance.
- `requester_type` allowed by admin settings at submission (FR-031, US4-AS6).
- A requester who already has ≥ requested level (owner, decider with `edit_share`) cannot create a request (no card shown).
- At most one row with `status IN ('pending','processing')` per (`requester_type`, `requester_id`, `file_id`): enforced in `AccessRequestService::create()` by closing the previous pending row as `replaced` inside the same DB transaction (FR-007). (`processing` rows cannot be replaced; the new submission returns "a decision is being applied, try again".)

**State machine**

```text
            create
              │
              ▼
  ┌──────► pending ───────────── withdraw ──────────► withdrawn
  │           │  │ │
  │  failure  │  │ └──────────── new request ───────► replaced
  │  (policy) │  └────────────── decline ───────────► declined
  │           │  └────────────── expiry/item gone ──► expired
  │       claim (CAS)
  │           ▼
  └──────── processing ───────── grant ok ──────────► approved
             (stale > 10 min → pending)
```

- All transitions out of `pending` use compare-and-set (`WHERE id = ? AND status = 'pending'`); exactly one wins (FR-017).
- Leaving `pending` (any target) ⇒ `markProcessed` notifications, Activity + audit event. Decider links are kept (they no longer authorise anything) so a later click can show "Already answered by {name}" (FR-017).
- Partial auto-approval (rule grants View, more requested) keeps the row `pending` with `upgrade_share_id` + `auto_rule_id` set (research R-18).
- Terminal rows are purged 90 days after `decided_at` (R-19).

---

## 2. Decider Link — table `share_access_req_links`

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | BIGINT unsigned, autoincrement | no | PK |
| `request_id` | BIGINT | no | → `share_access_requests.id` |
| `decider_uid` | STRING(64) | no | the only source of decider identity for email actions (FR-021) |
| `token_hash` | STRING(64) | no | `sha256` hex of the per-decider token |
| `created_at` | BIGINT | no | |

**Indexes**: `share_arl_token_uniq` UNIQUE (`token_hash`); `share_arl_request` (`request_id`); UNIQUE `share_arl_req_decider` (`request_id`, `decider_uid`).

**Validity** (checked on every GET/POST, FR-023): row exists ∧ request `pending` ∧ `now < request.expires_at` ∧ `decider_uid` passes decision-time decider check ∧ chosen level ≤ decider ceiling (FR-016). Rows are deleted together with their request when it is purged. Tokens of the requester (`requester_token_hash`) are never accepted here.

---

## 3. Auto-approve Rule — table `share_access_rules`

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | BIGINT unsigned, autoincrement | no | PK |
| `folder_id` | BIGINT | no | folder file ID; applies to folder and all descendants |
| `creator_uid` | STRING(64) | no | |
| `kind` | STRING(16) | no | `group` \| `domain` |
| `value` | STRING(255) | no | group ID, or lower-case ASCII (IDN-encoded) domain |
| `created_at` | BIGINT | no | |

**Indexes**: `share_arr_folder` (`folder_id`); UNIQUE `share_arr_folder_kind_val` (`folder_id`, `kind`, `value`).

**Validation**: auto-approve enabled (FR-031); caller is a decider of the folder; node is a folder in scope (not group folder/external); `group`: group exists and caller is a member (US6-AS2); `domain`: valid host name, no wildcards. Level is always View (FR-026) — not stored.

**Applicability at evaluation time** (FR-027): creator still a decider of `folder_id`; for `group`, creator still in group and local requester in group; for `domain`, `requester_type = email` and exact domain match. Removal: any current decider of the folder (FR-028). Rules on a deleted folder are removed by a `NodeDeletedEvent` listener / purged by the expiry job.

---

## 4. Share (existing) — `oc_share`

Unchanged schema. Approval creates `TYPE_USER` / `TYPE_EMAIL` / `TYPE_REMOTE` shares with `uid_owner = uid_initiator = owner_uid` (FR-018) or updates `permissions` of `upgrade_share_id`. The link back is `share_access_requests.share_id`. Deleting the share does not alter the request record.

---

## 5. Derived / non-persisted values

| Name | Source | Used for |
|---|---|---|
| `AccessLevel` enum | R-08 mapping | permissions for share creation, ceilings, "request more" visibility |
| Decider set | `DeciderResolver` (R-07) | notification fan-out at creation; re-checked per decision |
| Decider ceiling | decider's node permissions (owner = 31) | approve options (FR-016) |
| Card state | `AccessRequestService::getCardState(user, fileId)` | `none` / `pending(level, requestId)` / `gone` / `out_of_scope` / `has_access`; plus optional owner name (R-06) |

## 6. App config (files_sharing, `ConfigLexicon`)

See research R-20: `access_requests_enabled`, `access_requests_allow_email`, `access_requests_allow_federated`, `access_requests_auto_approve`, `access_requests_expiry_days`, `access_requests_trusted_servers`.

## 7. App data

`IAppData('files_sharing')` folder `access-request-avatars/`, file `{requestId}.png` (≤ 512 KiB source, re-encoded PNG 64×64). Deleted with the request row.
