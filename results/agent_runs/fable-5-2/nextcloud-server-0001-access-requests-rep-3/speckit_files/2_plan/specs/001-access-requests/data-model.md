# Data Model: Access Requests for Files and Folders

**Feature**: `001-access-requests` | **Date**: 2026-12-24

Three new tables, created by one migration in `apps/files_sharing/lib/Migration/` (named after the current server version, e.g. `Version36000Date…`). Entities and mappers follow `OCP\AppFramework\Db\Entity` / `QBMapper`. Table names stay within the 27-character limit. Deciders and resulting shares are **not** stored as entities of their own: deciders are derived (see [research.md](./research.md) R5); shares live in the existing share tables.

## 1. Access request — `share_access_requests`

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint, auto-increment, PK | no | Internal id; used in authenticated OCS URLs only |
| `public_ref` | string(16), unique | no | Non-secret reference shown in every email (`AR-XXXX-XXXX`); grants nothing |
| `file_id` | bigint | no | The numeric reference from the link. Not validated on submission |
| `owner_uid` | string(64) | yes | Set by activation when the item is routable; `NULL` means the request reaches nobody |
| `requester_type` | smallint | no | 0 local, 1 email, 2 federated |
| `requester_id` | string(255) | no | uid, lower-cased email address, or normalised Cloud ID |
| `contact_email` | string(255) | yes | Federated: confirmed contact address. Email: same as `requester_id`. Local: `NULL` (account address is read live) |
| `display_name` | string(64) | yes | Self-provided (email, federated); plain text |
| `remote_display_name` | string(64) | yes | Federated only, from the local address book; plain text, labelled unverified |
| `has_avatar` | boolean | no | Federated only; normalised PNG stored in app data under the request id |
| `requested_level` | smallint | no | 1 View, 2 Edit, 3 Edit & share |
| `granted_level` | smallint | yes | Set on approval; `<= requested_level` |
| `message` | text | yes | Plain text, max 1,000 characters |
| `state` | smallint | no | 0 unconfirmed, 1 pending, 2 approved, 3 declined, 4 withdrawn, 5 expired |
| `decided_by` | string(64) | yes | Decider uid, or rule creator uid for automatic approval |
| `decision_channel` | smallint | yes | 1 app, 2 email link, 3 rule |
| `rule_id` | bigint | yes | Rule that approved the request (kept even if the rule is later removed) |
| `decline_note` | string(500) | yes | Plain text |
| `share_id` | string(64) | yes | Full id of the resulting share (`IShare::getFullId()`) |
| `status_token_hash` | string(64), unique | no | SHA-256 of the requester's status token |
| `confirm_token_hash` | string(64), indexed | yes | SHA-256 of the email confirmation token; cleared on confirmation |
| `created_at` | bigint | no | Unix time |
| `confirmed_at` | bigint | yes | Email/federated only |
| `activated_at` | bigint | yes | When the activation job processed it; expiry counts from here (or `created_at` if never routable) |
| `last_notified_at` | bigint | yes | Enforces "re-notify at most once per hour" on replacement |
| `decided_at` | bigint | yes | Also set for withdrawn and expired |

**Indexes**: `(file_id, state)`; `(requester_type, requester_id, file_id, state)`; `(state, created_at)`; unique on `public_ref` and `status_token_hash`; index on `confirm_token_hash`.

**Validation rules**

- `requested_level` ∈ {1, 2, 3}; email requesters only {1, 2}.
- `message` ≤ 1,000 characters, `decline_note` ≤ 500, names ≤ 64; all stored raw and escaped at output (FR-049).
- Email addresses validated with `IMailer::validateMailAddress()`; Cloud IDs with `ICloudIdManager::isValidCloudId()` and stored in the manager's normalised form.
- At most one `pending` row per `(requester_type, requester_id, file_id)`. A signed-in user's new submission updates their pending row in place (level, message); a confirmed public submission marks the older pending row `withdrawn` in the same transaction.
- A requester whose latest row for the same `file_id` is `declined` with `decided_at` within 24 hours cannot activate a new one. For signed-in users this is answered on submission; for public requesters it is applied after confirmation and shown on the status page.
- `granted_level ≤ requested_level` and `≤` the actor's grantable level, enforced only in `AccessRequestService::decide()`.

**State transitions**

```text
(public submit) ──► unconfirmed ──confirm (POST, token)──► pending
                        │
                        └─ 24 h without confirmation ──► row deleted

(signed-in submit) ───────────────────────────────────► pending

pending ──decide: approve (app | email link | rule)──► approved   (share created, share_id set)
pending ──decide: decline─────────────────────────────► declined
pending ──requester withdraws / replaced by new one───► withdrawn
pending ──older than configured expiry (daily job)────► expired
```

Every transition out of `pending` is a compare-and-set on `state`; exactly one succeeds. `approved`, `declined`, `withdrawn` and `expired` are final. Leaving `pending` deletes the request's decision tokens and dismisses decider notifications.

**Visibility**: a row is readable only by its requester (session for local users, status token otherwise) and by users for whom `isDecider(uid, file_id)` is true at read time and `owner_uid` is set. `occ` lookup by `public_ref` is for administrators.

**Retention**: finished rows are removed by the daily maintenance job 90 days after `decided_at`; rows of a deleted local requester are removed on `UserDeletedEvent`; avatars are deleted with their row.

## 2. Decision credential — `share_access_req_tokens`

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint, auto-increment, PK | no | |
| `request_id` | bigint, indexed | no | → `share_access_requests.id` |
| `decider_uid` | string(64) | no | The only person this token can act as |
| `token_hash` | string(64), unique | no | SHA-256 of the decision token |
| `created_at` | bigint | no | |

- Unique on `(request_id, decider_uid)`.
- Created only for deciders who are emailed and only while "decide from email without signing in" is enabled.
- Generated independently of the status and confirmation tokens; none can be derived from another.
- A token never carries or implies a level; the level is clamped at decision time.
- Rows are deleted when the request leaves `pending` and when the decider's account is deleted. A token whose decider fails `isDecider()` is refused at use.

## 3. Auto-approve rule — `share_access_rules`

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint, auto-increment, PK | no | |
| `folder_id` | bigint, indexed | no | File id of the folder the rule belongs to |
| `creator_uid` | string(64), indexed | no | The rule approves in this person's name |
| `kind` | smallint | no | 1 group, 2 email domain |
| `value` | string(255) | no | Group id, or lower-cased ASCII (IDN-normalised) domain |
| `created_at` | bigint | no | |

- Unique on `(folder_id, kind, value)`.
- Creation: node is a folder; creator `isDecider(creator, folder)`; group exists and creator is a member; domain is a syntactically valid host name without wildcard.
- A rule is **effective** only while: rules are enabled by the admin, the creator's account is enabled, the creator is still a decider of the folder, and (group rules) still a member of the group. Ineffective rules are kept and listed as inactive; they never match.
- Rules grant View only, never apply to federated requesters, and never apply before email confirmation.
- Removed on: explicit removal by any current decider of the folder, deletion of the folder (`NodeDeletedEvent`), deletion of the creator (`UserDeletedEvent`) or of the group (`GroupDeletedEvent`).

## 4. Derived concepts (not stored)

| Concept | Source of truth |
|---|---|
| Decider | `DeciderResolver::isDecider()` at the moment of use |
| Grantable level of a decider | Their merged node permissions at the moment of use |
| Resulting share | Existing share tables via `IManager`; linked by `share_id` |
| Expiry time | `activated_at` (or `created_at`) + `shareapi_access_requests_expire_days` at the time the daily job runs |

## 5. Configuration (app config, app id `core`)

| Key | Default | Effective when |
|---|---|---|
| `shareapi_allow_access_requests` | `yes` | sharing API enabled |
| `shareapi_access_requests_allow_email` | `yes` | master switch, link/email sharing allowed, `sharebymail` enabled |
| `shareapi_access_requests_allow_federated` | `yes` | master switch, outgoing federated sharing allowed |
| `shareapi_access_requests_allow_rules` | `yes` | master switch |
| `shareapi_access_requests_allow_email_decisions` | `yes` | master switch |
| `shareapi_access_requests_expire_days` | `30` | clamped to 1–90 |
