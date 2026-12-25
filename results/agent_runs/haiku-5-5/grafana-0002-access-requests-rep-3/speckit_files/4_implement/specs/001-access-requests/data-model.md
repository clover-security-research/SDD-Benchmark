# Data Model: Access Requests & Just-in-Time Access

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Tables are created by one migration in `pkg/services/sqlstore/migrations/accessrequest_mig.go`. All rows are scoped by `org_id`. Column names are proposals for implementation. Constraints and state rules are the binding part.

## Entities

### Home

Not stored as its own table. A home is a reference `(home_type, home_uid)` where `home_type` is one of `folder`, `team`, `datasource`, `org`. Resolved at request time from the target (FR-008).

| Requested kind | Home |
|---|---|
| Dashboard or folder access | Folder containing the item (a folder is its own home) |
| Data source access | The data source |
| Team membership | The team |
| Elevation (Editor or Admin role) | Folder of the dashboard the user was viewing, or `org` |

### ApprovalPolicy

One row per home (FR-032), plus one default row per organization (`home_type = 'org'`).

| Field | Type | Rules |
|---|---|---|
| `id` | bigint PK | |
| `org_id` | bigint | Required |
| `home_type` | varchar(16) | `folder`, `team`, `datasource`, `org` |
| `home_uid` | varchar(40) | Folder UID, team UID, data source UID, or `org` for the default |
| `required_approvals` | smallint | 1 or 2 (FR-033) |
| `default_duration_seconds` | int | ≥ 900 (15 min), ≤ `max_duration_seconds` |
| `max_duration_seconds` | int | ≥ 900; capped to instance maximum (default 28800, hard ceiling 86400) (FR-021, FR-035) |
| `allowed_kinds` | varchar(128) | Subset of `view`, `edit`, `admin`, `query`, `member`, `role_editor`, `role_admin` |
| `team_permanent_allowed` | bool | Team policies only (FR-022) |
| `slack_contact_point_uid` | varchar(40) NULL | Reference to an alerting contact point |
| `oncall_source_id` | bigint NULL | Reference to `access_request_oncall_source` |
| `created_by`, `updated_by`, `created`, `updated` | | Audit fields |

Constraints:
- Unique `(org_id, home_type, home_uid)`.
- `required_approvals IN (1, 2)`.
- `default_duration_seconds <= max_duration_seconds`.
- Approver list is stored in `access_request_policy_approver` (below), not as a column.

### ApprovalPolicyApprover

| Field | Type | Rules |
|---|---|---|
| `policy_id` | bigint FK | |
| `principal_type` | varchar(8) | `user` or `team` (FR-033) |
| `principal_id` | bigint | |

Unique `(policy_id, principal_type, principal_id)`. Empty set means "the home's Admins" (FR-009).

### OnCallSource

| Field | Type | Rules |
|---|---|---|
| `id` | bigint PK | |
| `org_id` | bigint | |
| `name` | varchar(190) | Unique per org |
| `kind` | varchar(16) | `irm`, `pagerduty`, `opsgenie`, `custom` |
| `config` | text (JSON) | Non-secret settings: schedule ID, custom endpoint, JSON path for emails |
| `secret_encrypted` | blob/text NULL | Encrypted credentials via the secrets service (FR-030). Write-only in the API. |
| `created`, `updated`, `created_by`, `updated_by` | | |

Rules:
- Custom endpoints are validated at save time (scheme, host policy from R-8) and re-checked at call time.
- Secret fields never appear in responses (FR-029, FR-030).

### AccessRequest

| Field | Type | Rules |
|---|---|---|
| `id` | bigint PK | |
| `uid` | varchar(40) | Public identifier used in URLs, Slack payloads and email links |
| `org_id` | bigint | Owning org (FR-044) |
| `requester_user_id` | bigint | Must be an active user (edge case: disabled accounts are refused) |
| `kind` | varchar(16) | `view`, `edit`, `admin`, `query`, `member`, `role_editor`, `role_admin` |
| `target_type` | varchar(16) | `dashboard`, `folder`, `datasource`, `team`, `org` |
| `target_uid` | varchar(40) | Item identifier at submission. Team ID for `member`. |
| `home_type`, `home_uid` | | Routing home (FR-007, FR-008) |
| `requested_duration_seconds` | int | As submitted |
| `granted_duration_seconds` | int | After cap (FR-021) |
| `duration_capped` | bool | Shown on the request page (US3 scenario 5) |
| `justification` | text | Plain text, max length validated server-side (FR-054). Never rendered as markup (FR-055). |
| `item_summary` | text (JSON) | Snapshot of title, folder path, description, tags, Admin holders, dashboards in folder, or data source type/URL/database/user at submission |
| `state` | varchar(16) | `pending`, `approved`, `denied`, `expired`, `revoked`, `cancelled` |
| `decided_by_user_id` | bigint NULL | NULL for on-call decisions |
| `decided_channel` | varchar(16) NULL | `web`, `email`, `slack`, `oncall` |
| `decided_at` | datetime NULL | |
| `cancel_reason` | varchar(64) NULL | Set only when `state = cancelled`: `requester_cancelled`, `target_moved`, `target_deleted`, `lapsed_7d`, `user_disabled`. "No eligible approver" is not a state; it is a display status derived from routing (see rules below). |
| `slack_channel_id`, `slack_message_ts` | varchar NULL | Set when a Slack message is posted; used to validate clicks (FR-041) |
| `extension_of_grant_id` | bigint NULL | Set only on an extension request (US8). It names the `access_request_grant` row whose `ends_at` the approval moves. NULL for every other request. No foreign key, as for the other links. |
| `created`, `updated` | | |

Constraints and rules:
- Unique partial index on `(org_id, requester_user_id, target_type, target_uid, kind)` where `state = 'pending'` (FR-005). Enforce with a conditional insert in the service and an index where the dialect supports partial indexes; otherwise enforce in the service under a transaction and the index on the non-unique columns.
- `state` transitions are conditional updates from `pending` only (R-4). Terminal states never change except `expired` / `revoked` from `approved`.
- `no_eligible_approver` is a *display status* derived from routing (pending with zero resolved approvers), not a stored state (FR-011).
- Lapse: `pending` older than 7 days → `cancelled` with `cancel_reason = lapsed_7d` (Assumptions).

State machine:

```text
pending --approve (quorum met)--> approved --grant ends--> expired
pending --approve (quorum met, on-call)--> approved
pending --deny--> denied
pending --requester cancel / lapse / target gone--> cancelled
approved --approver or org admin ends early--> revoked
```

### Decision

| Field | Type | Rules |
|---|---|---|
| `id` | bigint PK | |
| `request_id` | bigint FK | |
| `decider_user_id` | bigint NULL | NULL only for on-call decisions |
| `outcome` | varchar(8) | `approve`, `deny` |
| `channel` | varchar(16) | `web`, `email`, `slack`, `oncall` |
| `created` | datetime | |

Constraints:
- Unique `(request_id, decider_user_id)` where decider is not NULL. A second approval by the same person counts once (edge case).
- A decider cannot be the requester (FR-011, SC-004). Enforced in the service; on-call is the only exception.

### Grant

| Field | Type | Rules |
|---|---|---|
| `id` | bigint PK | |
| `request_id` | bigint UNIQUE | One grant per request (R-4) |
| `org_id` | bigint | |
| `user_id` | bigint | Requester |
| `kind` | varchar(16) | Mirrors request |
| `target_type`, `target_uid` | | |
| `starts_at`, `ends_at` | datetime | `ends_at = starts_at + granted_duration`. NULL for a permanent team membership (FR-022), which never expires or gets a reminder. |
| `state` | varchar(16) | `applying`, `active`, `ended` |
| `end_reason` | varchar(16) NULL | `expired`, `revoked`, `target_gone`, `user_gone` |
| `reminded_at` | datetime NULL | Set once, 15 minutes before `ends_at` (FR-023) |
| `applied` | text (JSON) | Pre-state snapshot (R-2): e.g. `{"permission": {"existed": false}}`, `{"team_member": {"was_member": true}}`, `{"basic_role": {"before": "Viewer", "granted": "Editor"}, "org_member_before": false}` |
| `applied_value` | varchar(32) | Level or role that was applied, used for the reversal equality check (R-2) |
| `revert_status` | varchar(16) | `pending`, `done`, `failed` |
| `revert_attempts` | int | Retry counter |
| `last_error` | text NULL | Logged and shown to approvers |
| `created`, `updated` | | |

Rules:
- Apply sets `state = applying`, then applies, then sets `active`. A crash in between leaves `applying`; the sweep re-applies idempotently or reverts (R-4, edge case "decision while grant applied").
- Reversal sets `state = ended`, `end_reason`, and `revert_status`. Failures keep `revert_status = failed` and are retried on later ticks (edge case "grant reversal fails").
- Extension (FR-023) updates `ends_at` on the existing grant. It does not insert a row.
- The link from an extension to its grant is `access_request.extension_of_grant_id`. The extension request never gets a grant row of its own, so the orphaned-approval sweep skips it, and a separate sweep step re-applies approved extensions.

Indexes:
- `(state, ends_at)` for the sweep.
- `(state, reminded_at, ends_at)` for reminders.
- `(org_id, user_id)` for "my access" views.

### Timeline

| Field | Type | Rules |
|---|---|---|
| `id` | bigint PK | |
| `request_id` | bigint FK | |
| `event` | varchar(24) | `created`, `auto_approved_oncall`, `oncall_error`, `notified`, `decided`, `granted`, `reminded`, `extended`, `reverted`, `revert_failed`, `cancelled`, `policy_changed`, `oncall_decision` |
| `actor_user_id` | bigint NULL | |
| `channel` | varchar(16) NULL | |
| `detail` | text (JSON) NULL | Non-sensitive detail only, no secrets, no justification echo beyond the request |
| `created` | datetime | |

Used for the request timeline (FR-051) and mirrored to the server log.

### OrgSetting

One row per organization in `access_request_org_setting`. Holds the org-level flags that the org admin controls (FR-049, R-11). A missing row means the defaults apply.

| Field | Type | Rules |
|---|---|---|
| `id` | bigint PK | |
| `org_id` | bigint | Unique |
| `requests_enabled` | bool | Default true. Off refuses new requests for the org. |
| `elevation_enabled` | bool | Default false. Off refuses Editor and Admin role requests. |
| `created`, `updated` | | |

## Relationships

- `ApprovalPolicy` 1 — * `ApprovalPolicyApprover`
- `ApprovalPolicy` * — 0..1 `OnCallSource`
- `AccessRequest` 1 — * `Decision`
- `AccessRequest` 1 — 0..1 `Grant`
- `AccessRequest` 1 — * `Timeline`
- `AccessRequest` * — 1 `Home` (by reference; resolved at request time)

## Validation rules from requirements

| Rule | Source | Where enforced |
|---|---|---|
| Duration ≥ 15 min and ≤ min(policy max, instance max, 24 h) | FR-021 | Service, before insert; cap recorded |
| Level allowed by policy kinds | FR-035 | Service |
| Item already held at or above level → refuse | FR-004 | Service, via permission lookup |
| One pending per (requester, item, level) | FR-005 | Unique index and service check; returns existing request |
| Justification plain text, length-capped | FR-054, FR-055 | API input validation |
| Team permanent only if policy allows | FR-022 | Service |
| Policy edit only by item admin or org admin | FR-034 | Service |
| Policy max ≤ instance max | FR-035, US6 scenario 4 | Service (capped on save) |
| Org admins decide any request | FR-010 | Service |
| Decider is not requester (except on-call) | FR-011, SC-004 | Service |

## State transitions for Grant and Request together

| Event | Request state | Grant state | Effect |
|---|---|---|---|
| Quorum approval | pending → approved | (new) applying → active | Apply snapshot, grant access |
| Window ends | approved → expired | active → ended (`expired`) | Revert; retry on failure |
| Approver ends early | approved → revoked | active → ended (`revoked`) | Revert |
| Target deleted during grant | approved → expired (or revoked) | active → ended (`target_gone`) | Revert what was applied |
| User removed from org during grant | approved → expired | active → ended (`user_gone`) | Revert; mark failure if not reversible (edge case) |
| Extension approved | approved (unchanged) | active (`ends_at` moved) | No new grant |

## Migration decisions

Recorded while implementing T012 to T014 in `pkg/services/sqlstore/migrations/accessrequest_mig.go`.

- Table names are `access_request_policy`, `access_request_policy_approver`, `access_request_oncall_source`, `access_request`, `access_request_decision`, `access_request_grant` and `access_request_timeline`. `grant` is a reserved word, so the grant table carries the prefix.
- CHECK constraints are not created. The migrator cannot express them, the repo has no precedent for them, and SQLite cannot add one after table creation. The service enforces `required_approvals IN (1, 2)`, `default_duration_seconds <= max_duration_seconds` and the 900 second minimum (T015 to T016). Tests cover this in T017.
- No foreign key constraints are created, matching the rest of the repo's migrations. `request_id` columns are indexed instead.
- The pending-request rule is a partial unique index `UQE_access_request_pending` on `(org_id, requester_user_id, target_type, target_uid, kind) WHERE state = 'pending'` on SQLite and PostgreSQL. MySQL has no partial indexes, so it gets a stored generated column `pending_key` (`CONCAT_WS` of the same five columns, NULL unless the state is `pending`) with a unique index `UQE_access_request_pending` on it. NULLs never collide, so settled requests do not count (FR-005, R-4). `TestIntegrationStorePendingUniqueIndex` runs this on all three databases.
- `Decision (request_id, decider_user_id)` is a plain unique index. NULL deciders never conflict in a unique index on any of the three databases, so on-call decisions are not constrained by it.
- `AccessRequest.uid` has a unique index because it is the public identifier in URLs and Slack payloads.
- `Grant.request_id` is a unique index (one grant per request). `Timeline.request_id` has a non-unique index.
- Lengths not given in data-model.md: `slack_channel_id` and `slack_message_ts` are varchar(64).
- Org-level flags are stored in `access_request_org_setting` (`org_id` unique, `requests_enabled` default 1, `elevation_enabled` default 0), not in org preferences. Org preferences replace the whole `json_data` on save, which would drop these keys (R-11). Added with the migration in `accessrequest_mig.go`; the migration ID golden file was regenerated with `-update-golden`. That file carries git's skip-worktree flag, so it does not appear in `git status` until the flag is cleared.

## Implementation decisions

Recorded while implementing T015 to T025 in `pkg/services/accessrequest/`.

- **CHECK rules are enforced in Go.** `validatePolicy`, `validateApprovers` and `capDuration` in `models.go` apply the policy rules and the 900 second minimum. `Service.checkPolicy` calls them before any policy save. The store does not validate, so every write must go through the service.
- **Instance maximum on save.** A policy's `max_duration_seconds` above the instance maximum is capped to it. A `default_duration_seconds` above the capped maximum is lowered to it. Any other violation is refused.
- **Instance maximum source.** `[access_requests] max_grant_duration` is read by `pkg/setting` (`setting_access_requests.go`) into `Cfg.AccessRequestsMaxGrantDuration`. The default is 8h, and a value outside 15 minutes to 24 hours fails the load. The service reads it from `Cfg`.
- **Kinds per home.** Folder policies allow `view`, `edit` and `admin`. Data source policies allow `query` only. Team policies allow `member`. Org policies allow `role_editor` and `role_admin`. A kind that does not apply to the target type is refused (`kindTargets`).
- **Org default policy.** The org policy (`home_type = org`) applies only to the org home. It is not a fallback for folder or data source homes. Approver resolution follows R-5: policy approvers, then the home admins, then org admins, all excluding the requester.
- **Elevation requires an org member.** A role grant is refused when the user is not in the org, so the snapshot never needs `org_member_before`. Role apply therefore does not add members.
- **Snapshot before write.** `grantExecutor.apply` takes the snapshot and calls `persist` before it changes any permission, team or role. A crash between the write and the save therefore cannot record the wrong pre-state.
- **Idempotent apply.** A retry reuses the stored snapshot. A user already at or above the level is not downgraded.
- **Exact revert.** A resource permission is removed only if the grant created it and the level still matches. It is restored to the previous level if the grant raised it. A level changed during the window is left alone. A role changed during the window keeps the higher of the current and snapshot role. An unchanged role is restored to the snapshot role. Reverting a role to the snapshot role (not the higher one) is required, or a grant could never be reversed.
- **Same-level separate grant.** Known limitation from R-2 (T004). Revert removes a same-level row that was added separately during the window. `TestGrantPermissionApplyAndRevert` pins this behaviour.
- **Team membership.** Uses `SetUserPermission` with the team ID as the resource ID and `Member` as the level. A user already in the team is not changed, and their `was_member` flag stops revert from removing them.
- **Team permission capability.** `TeamPermissionsService` does not expose `MapActions`. `ProvideService` checks the concrete service for it and fails at startup if it is missing. The OSS and enterprise services embed `resourcepermissions.Service`, so both pass.
- **Metrics.** Registered once in `newMetrics` with the full `grafana_access_requests_` names. `outcome` takes the request state values and `source` takes the on-call kinds. Identifiers are never labels.
- **Audit.** Each event is written to the timeline first, then logged on logger `accessrequest`, then sent to the `AuditSink`. A sink failure is returned to the caller and does not undo the timeline row. OSS binds `ProvideNoopAuditSink`. The enterprise build provides `ProvideEnterpriseAuditSink(AuditLogWriter)`. Wire must choose one, which T026 handles.
- **Timeline detail.** Detail holds only the caller's non-sensitive map. Justification text is never passed to audit or logs.
- **Dependency injection.** `ProvideService` takes narrow permission interfaces, `org.Service`, `folder.Service`, `notifications.EmailSender`, `AuditSink` and `prometheus.Registerer`. Wire bindings and `pkg/server` registration are T026.
- **Store shape.** `store` is an unexported interface with `sqlStore` as its implementation, following `shorturlimpl`. Integration tests use the real store through `db.InitTestDB`.
- **Integration tests.** `TestIntegration*` tests run on SQLite here. The MySQL branch of the pending-index test asserts the known fallback: the database allows the duplicate and the service must refuse it. PostgreSQL and MySQL runs are still pending.
- **Wire placement (T026).** `ProvideService` is in the OSS core set `pkg/server/bootstrap/wire/sets.go` (`Basic`). `AuditSink` is bound to `ProvideNoopAuditSink` in `pkg/server/wireext/oss.go`, the OSS-only edition set. Enterprise builds do not import `wireext`, so the enterprise overlay (grafana-enterprise `wireexts_enterprise.go`) must bind `ProvideEnterpriseAuditSink` with an `AuditLogWriter`. This repo has no enterprise binding, so an enterprise wire graph here cannot resolve `AuditSink`.
- **Route gate (T027).** `registerAccessRequestAPI` in `pkg/api/accessrequest.go` returns before mounting when `FlagAccessRequests` is off, so the paths are absent and return the normal 404. It is called from the `/api` group in `registerRoutes`. The group is empty until the story phases add handlers.
- **Gate test (T028).** `TestAccessRequestRoutesNotFoundWhenToggleOff` lists every route in `contracts/http-api.md`. While no handler is registered it cannot detect an ungated route on its own. It becomes meaningful once handlers are added.

Recorded while implementing T054 to T064 (US3).

- **Granted duration (T059).** Set at submission after the cap. Approval writes the same value again through `transitionRequest`, so `granted_duration_seconds` is fixed from the moment of approval.
- **Activation (T059).** `grantAccess` inserts the grant in `applying`, then `activateGrant` applies it and sets `active`. A crash between the two leaves `applying`.
- **Sweep (T060).** `Sweep` is a `registry.BackgroundService`. It ticks every 15 seconds under `serverlock` (`access-request-sweep`, in `pkg/infra/serverlock`). The lock interval is 10 seconds, so a tick is not skipped because the last run ended a few milliseconds early. Each pass reads its work from the database and keeps no state, so a restart resumes where the last pass stopped.
- **Pass order.** Approvals with no grant row, then stale `applying` grants, then reversal retries, then due grants, then lapses, then the active gauge. Retries run before the window check, so a reversal that fails in one pass is retried on the next tick and not at once.
- **Settle delay.** An approval with no grant row, or a grant still `applying`, is treated as crashed only after one minute. That leaves a decision that is still writing its rows alone. A late grant for an approval starts at the decision time, so it never gives more time than was approved.
- **Ending a grant.** `endGrant` moves the grant from `active` to `ended` with its reason, conditional on `active`. `finishEnded` then moves the request from `approved` to `expired`, or to `revoked` for reason `revoked`, and reverts the grant. Both steps are idempotent. A failed reversal leaves `revert_status = failed` and is logged on every attempt. The `revert_failed` timeline row is written on the first attempt only. The request still reaches its terminal state, and the sweep retries the reversal.
- **Unreverted grants.** `listUnrevertedGrants` selects ended grants whose `revert_status` is not `done`. That covers a failed reversal and a crash between ending a grant and reverting it.
- **Early revoke (T063).** `RevokeGrant` applies the decision rules: a resolved approver or org admin, never the requester. It works only on an approved request with an active grant. It is not routed in the API yet, which US8 does.
- **Lapse (T061).** A pending request older than 7 days is cancelled with `lapsed_7d` and a timeline row. The requester is not notified yet. `access_request_decided` has no `cancelled` branch, and its `else` branch says an approval was recorded. The template is under `public/emails/`, outside the backend scope.
- **Elevation home (T056).** Elevation requests use the org home, as before. The request has no dashboard context, so there is no folder to derive a home from. The folder branch of `resolveHome` for org targets stays unused until the contract carries a dashboard context.
- **Service identity.** Applies and reverts run as the service identity for the request's org, so an approver who ends a grant does not need rights on the dashboard.

## Polish decisions (T120 to T125 and the known gaps)

Recorded while finishing the Polish phase in `pkg/services/accessrequest/`, `pkg/api/accessrequest.go` and `pkg/services/sqlstore/migrations/accessrequest_mig.go`.

- **Metrics review (T120).** Names are under `grafana_access_requests_`, each written out in full in `Name`, and registered once through `newMetrics` in the constructor. Counters end in `_total`, the histogram ends in `_seconds`, and the gauge is a current value. Label values are bounded: `kind` is one of the kind constants, `outcome` and `target` are request states, `channel` is checked against web, email and slack before the decision is recorded, and `source` is one of the three on-call source kinds. No renames were needed, so nothing shipped under an old name.
- **Pending uniqueness on MySQL (gap 2).** The MySQL statement is now the generated column and unique index described under Migration decisions, so a race between two creates is refused by the database, and the loser gets the first request as the create path already does. The migration is edited in place because the feature is unreleased, so a development MySQL database that already ran the earlier plain-index statement must be recreated.
- **Decision and transition in one transaction (gap 3).** `recordDecision` locks the request row (`SELECT ... FOR UPDATE`, which SQLite ignores), inserts the decision, reads the decisions on file, picks the target with `decisionTarget`, and applies the conditional transition from `pending`, all in one transaction. Locking matters: without it, two approvers on PostgreSQL or MySQL could each count one approval and leave a two-approval request pending forever. A duplicate decision by the same approver rolls back and leaves the request pending. A lost conditional transition still commits the decision row, as before, and reports the settled outcome.
- **Inbox paging (gap 1).** The store reads pending requests in batches of `inboxBatchSize` (200) from the oldest, so `ToDecide` and the to-decide list count every pending request the caller can decide. The list endpoint accepts `limit` (1 to 200, default 200) and `cursor`, and returns `nextCursor` only when more items follow. Mine and all page newest first, with the cursor as an id upper bound. To-decide pages oldest first, with the cursor as an id lower bound. Existing callers without the parameters get the same first page as before.
- **Lint.** `make lint-go` runs golangci-lint with `GO_LINT_FILES` set to the packages touched here. The fixture now uses `sqlstore.NewTestStore` instead of the deprecated `InitTestDB`. Two `secrets.Service` and the `IsEnabledGlobally` uses keep an explicit `//nolint:staticcheck` with the reason. The legacy secrets service is still the one the Service takes, so moving on-call secrets to the new store is a follow-up (see T126 in tasks.md).

