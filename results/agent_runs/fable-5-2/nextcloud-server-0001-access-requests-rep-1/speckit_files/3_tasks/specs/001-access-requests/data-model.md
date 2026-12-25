# Data Model: Access Requests for Files and Folders

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Three new tables, created by one migration in `apps/files_sharing/lib/Migration/` and mapped with `OCP\AppFramework\Db\Entity` / `QBMapper` classes in `apps/files_sharing/lib/AccessRequest/Db/`. Table and index names stay within the length limits enforced by the migration checker. Deciders and settings are not tables.

## Enumerations

| Enum | Values | Stored as |
|---|---|---|
| `RequesterType` | `local`, `email`, `federated` | smallint 0/1/2 |
| `AccessLevel` | `view` (1), `edit` (2), `edit_share` (3) — ordered | smallint |
| `RequestState` | `pending`, `approved`, `declined`, `withdrawn`, `expired`, `replaced` | smallint 0–5 |
| `DecisionChannel` | `app`, `email`, `rule` | smallint, nullable |
| `RuleKind` | `group`, `email_domain` | smallint 0/1 |

`AccessLevel` owns the mapping to share permissions (research R5) and the comparison used for all "not more than" checks.

## Table `share_access_req` — access request

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint, PK, autoincrement | no | |
| `reference` | string(16) | no | Public, non-secret support reference (`AR-XXXXXXXX`). Unique. Accepted by no endpoint. |
| `file_id` | bigint | no | Item the request is for. |
| `owner_uid` | string(64) | no | Owner at request time; informational only, never used for authorisation. |
| `requester_type` | smallint | no | `RequesterType`. |
| `requester_id` | string(255) | no | uid, lower-cased email address, or normalised cloud ID. |
| `display_name` | string(64) | yes | Self-declared (email/federated). Local requesters: null, resolved live. |
| `remote_display_name` | string(64) | yes | Looked up on the remote server, plain text. |
| `has_avatar` | boolean | no | Whether a validated, re-encoded avatar is stored in app data for this request. Default false. |
| `requested_level` | smallint | no | `AccessLevel`. |
| `message` | string(1000) | yes | Plain text. |
| `state` | smallint | no | `RequestState`. Default pending. |
| `close_reason` | string(32) | yes | e.g. `item_gone`, `already_has_access`. |
| `granted_level` | smallint | yes | Level actually granted (may be set while pending after a partial auto-approval). |
| `share_id` | string(64) | yes | Full share ID (`provider:id`) of the resulting share. |
| `decided_by` | string(64) | yes | Deciding user; for auto-approval the rule's creator. |
| `decision_channel` | smallint | yes | `DecisionChannel`. |
| `decision_note` | string(1000) | yes | Optional note on decline. |
| `rule_id` | bigint | yes | Rule that auto-approved, if any (no FK; rule may be deleted later). |
| `token_hash` | string(64) | no | SHA-256 of the requester token. Unique. |
| `created_at` | bigint (unix) | no | |
| `decided_at` | bigint (unix) | yes | Time of leaving the pending state. |

**Indexes**: unique(`reference`), unique(`token_hash`), (`file_id`, `state`), (`requester_type`, `requester_id`, `file_id`), (`state`, `created_at`).

**Validation rules**

- `requested_level` must be offered for the requester type and item (FR-005): email → View/Edit; Edit & share only if resharing is allowed.
- `message` ≤ 1,000 characters; `display_name` required for email/federated, ≤ 64 characters, control characters stripped.
- `requester_id`: valid email (`IEmailValidator`) or valid cloud ID (`ICloudIdManager`); a local user may not request for an item they own.
- At most one `pending` row per (`requester_type`, `requester_id`, `file_id`): creating a new one sets the old one to `replaced` in the same transaction and deletes its decision tokens (FR-007).
- Refuse creation when 50 rows are `pending` for `file_id`, or when the same requester has a `declined` row for `file_id` with `decided_at` within 24 h (FR-012).
- Upgrade requests: `requested_level` must be above the requester's current level on the item.

**State transitions**

```text
                 ┌────────────► approved   (decider or rule; share created/raised, or already had access)
                 ├────────────► declined   (decider, optional note)
   pending ──────┼────────────► withdrawn  (requester: token or session)
                 ├────────────► expired    (job: age > expiry; listener: item gone, close_reason=item_gone)
                 └────────────► replaced   (same requester submits again for the same item)
```

- Every transition is a conditional update `… WHERE id = ? AND state = pending`; the caller proceeds only if one row was affected. This makes "first decision wins" hold under concurrency (FR-017). For approvals the share is created first inside the same DB transaction and rolled back if the state update loses the race.
- A partial auto-approval (View granted, higher level asked) keeps the row `pending` with `granted_level = view`, `share_id`, `rule_id` set.
- Leaving `pending` always: deletes the request's decision tokens, marks deciders' notifications processed, records activity and audit, informs the requester.
- Rows not in `pending` are deleted 90 days after `decided_at`, together with a stored avatar.

## Table `share_access_req_tok` — decision link

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint, PK, autoincrement | no | |
| `request_id` | bigint | no | Request this link can decide. |
| `user_id` | string(64) | no | The one decider this link acts as. |
| `token_hash` | string(64) | no | SHA-256 of the decision token. Unique. |
| `created_at` | bigint (unix) | no | |

**Indexes**: unique(`token_hash`), unique(`request_id`, `user_id`).

**Rules**

- Created only by `NotifyDecidersJob`, one per decider that has an email address; the clear token exists only in the outgoing email.
- Looked up only by the decision endpoints. A requester token never matches here and vice versa.
- Valid only while the request is `pending` **and** `DeciderService::isDecider(user_id, file_id)` holds at the time of use (FR-026).
- Deleted when the request leaves `pending` or is replaced, and when the user is deleted.

## Table `share_access_rule` — auto-approve rule

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint, PK, autoincrement | no | |
| `folder_id` | bigint | no | File ID of the folder the rule belongs to. |
| `creator_uid` | string(64) | no | Rule creator; shares created by the rule are granted by this user. |
| `kind` | smallint | no | `RuleKind`. |
| `value` | string(255) | no | Group ID, or lower-cased ASCII (IDNA) domain. |
| `created_at` | bigint (unix) | no | |

**Indexes**: (`folder_id`), unique(`folder_id`, `kind`, `value`, `creator_uid`).

**Rules**

- `folder_id` must be a folder of which the creator is a decider; group rules require the creator to be a member of the group; domain values must be a valid host name without `@`, wildcard or path.
- Applies to the folder and all descendants; grants View only.
- Evaluated only while the creator is still a decider of the folder, still a group member (group rules), and the share manager accepts the share as that creator (FR-035).
- Matching: `group` ↔ local requester in group; `email_domain` ↔ exact, case-insensitive equality with the address's full domain (FR-036). Federated requesters never match.
- Removed by any decider of the folder; removed automatically when the folder, the creator or the group is deleted.

## Derived, not stored

| Concept | Source |
|---|---|
| **Decider** | `DeciderService` (research R4): owner or `isShareable()` in that user's own view, sharing not disabled. Computed at notification time and again at every decision. |
| **Upper bound of a decision** | `min(requested_level, level chosen, level allowed by the decider's node permissions)`; then enforced again by `IManager::createShare()/updateShare()`. |
| **Resulting share** | Ordinary row of the share provider for `TYPE_USER`, `TYPE_EMAIL` or `TYPE_REMOTE`; referenced by `share_id`. |
| **Settings** | App config of `files_sharing` (research R13), read through `AccessRequestConfig`. |
| **Stored avatar** | App data file `access-requests/avatars/<request id>.png`, only for federated requesters with a validated image. |

## What each audience may read

| Field group | Requester (token or session) | Decider (session or decision token) | Anyone else |
|---|---|---|---|
| State, requested/granted level, own name, own avatar, own message, reference | yes | yes | no |
| Decline note | yes | yes | no |
| Item name, type, path, preview | only after approval | yes | no |
| Owner, deciders, who decided | no (status page) / "already answered by" is shown to deciders only | yes | no |
| Requester identifier with "unverified" mark | own | yes | no |
| Tokens / token hashes | never returned by any API | never returned | no |
