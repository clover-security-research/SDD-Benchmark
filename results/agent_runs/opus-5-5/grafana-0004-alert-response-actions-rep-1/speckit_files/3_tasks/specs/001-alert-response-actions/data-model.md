# Data Model: Alert Response Actions

**Feature**: `001-alert-response-actions` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

**Where things live**:

- Go domain models: `pkg/services/ngalert/models/response_actions.go`
- SQL tables: `pkg/services/sqlstore/migrations/ualert/response_actions_mig.go`
- Store: `pkg/services/ngalert/store/responseactions/`

All tables are org-scoped. UIDs follow ngalert conventions: `util.GenerateShortUID()`, max length 40. Timestamps are stored as `DB_DateTime` in UTC unless noted.

---

## 1. Action (`alert_action`)

An org-level reusable definition (spec: Key Entities → Action).

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | BigInt PK autoinc | no | |
| `org_id` | BigInt | no | |
| `uid` | NVarchar(40) | no | unique with `org_id` |
| `name` | NVarchar(190) | no | unique with `org_id` (case-insensitive check in the service) |
| `description` | Text | yes | |
| `type` | NVarchar(20) | no | `http` \| `grafana` |
| `inputs` | Text (JSON) | no | `[]ActionInput` |
| `settings` | Text (JSON) | no | `HTTPSettings` or `GrafanaSettings`; secure header values excluded |
| `secure_settings` | Text | yes | JSON map `headerName → base64(secrets.Encrypt(value))`; never returned by any API |
| `requires_approval` | Bool | no | default false |
| `approval_quorum` | Int | no | 1–3; ignored when `requires_approval` is false |
| `version` | BigInt | no | incremented on every update; used for optimistic concurrency and stale-run cancellation |
| `created_by` | NVarchar(190) | no | user UID |
| `created_at` | DateTime | no | |
| `updated_by` | NVarchar(190) | no | user UID |
| `updated_at` | DateTime | no | |

**Indexes**:
- `UQE_alert_action_org_id_uid (org_id, uid)`
- `UQE_alert_action_org_id_name (org_id, name)`

### ActionInput (JSON)

| Field | Type | Rules |
|---|---|---|
| `name` | string | `^[a-zA-Z_][a-zA-Z0-9_]{0,62}$`, unique in the action |
| `type` | enum | `string` \| `number` \| `boolean` |
| `default` | string | optional; must parse as `type` |
| `required` | bool | |
| `description` | string | optional |

### HTTPSettings (JSON)

| Field | Type | Rules |
|---|---|---|
| `method` | enum | `GET`, `POST`, `PUT`, `PATCH`, `DELETE` |
| `url` | template string | required; must parse as a template; literal scheme `http`/`https` unless `allowedHostPattern` is set (research R7) |
| `headers` | `[]{name, value, secure}` | names must be valid tokens. `Host`, `Content-Length` and `Transfer-Encoding` are refused. A secure header's value is moved to `secure_settings` on write, and an empty value on update keeps the stored value. |
| `body` | template string | optional; not allowed for `GET` |
| `acceptedStatusCodes` | `[]string` | default `["2xx"]`; each item is `NNN` or `Nxx` |
| `timeoutSeconds` | int | default 10, range 1–60 |
| `allowedHostPattern` | string | optional host glob; required if the URL template produces scheme, host or port from data |

### GrafanaSettings (JSON)

| Field | Type | Rules |
|---|---|---|
| `operation` | enum | `create_silence` \| `add_annotation` \| `pause_rule` \| `api_request` |
| `silence` | `{scope: instance\|rule, durationSeconds, comment}` | `create_silence` only; duration from 1m to `max_link_silence_duration` |
| `annotation` | `{text (template), tags []string}` | `add_annotation` only |
| `apiRequest` | `{method, path (template), body (template)}` | `api_request` only; path must begin with `/api/`. Only org admins may create, update or delete actions with this operation. |

**Validation summary**:
- Name is required. `type`-specific settings must match `type`. `approval_quorum` must be in 1–3.
- Templates must parse with the notification template engine.
- Delete is refused if any rule in the org attaches the action. The error lists the attaching rule UIDs and titles the caller can read, plus a count of hidden ones.

**Changes after write**: a successful update or delete eagerly cancels this action's `pending_approval` runs (research R5).

---

## 2. Attachment (part of the alert rule; `alert_rule.response_actions`)

A new nullable `Text` column holding JSON on **both** `alert_rule` and `alert_rule_version`. Go field: `models.AlertRule.ResponseActions []ResponseActionAttachment`.

| Field | Type | Rules |
|---|---|---|
| `actionUid` | string | must reference an existing action in the rule's org; unique within the rule |
| `mode` | enum | `automatic` \| `manual` |
| `runOnResolve` | bool | default **false**; only meaningful when `mode=automatic` and rejected otherwise |
| `inputs` | `map[string]string` | keys must be inputs declared by the action; every required input without a default must be present; values are templates |

**Constraints**:
- Not allowed on recording rules.
- At most 10 attachments per rule.
- The list is included in the rule's equality and diff helpers (`store/rules/models.go`, `models.AlertRule` diff) so that rule versions record changes.
- Validation runs in `models.AlertRule.ValidateAlertRule` (shape) and in the rule service (action existence and inputs, against the action store) for **every** path: ruler API, provisioning API, file provisioning, rules app kind and import.

**Attachment hash**: `sha256(canonicalJSON(attachment))`, computed on the fly and stored on runs (§3).

---

## 3. Run (`alert_action_run`)

One execution, or attempted execution, of an action for an alert instance.

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | BigInt PK autoinc | no | |
| `org_id` | BigInt | no | |
| `uid` | NVarchar(40) | no | unique |
| `action_uid` | NVarchar(40) | no | kept after the action is deleted |
| `action_name` | NVarchar(190) | no | snapshot for history |
| `action_type` | NVarchar(20) | no | `http` \| `grafana` |
| `action_version` | BigInt | no | snapshot (R5) |
| `rule_uid` | NVarchar(40) | no | |
| `rule_title` | NVarchar(190) | no | snapshot |
| `folder_uid` | NVarchar(40) | no | used for the read-access filter (FR-040) |
| `instance_fingerprint` | NVarchar(32) | no | hex label-set fingerprint |
| `instance_labels` | Text (JSON) | no | snapshot |
| `attachment_hash` | NVarchar(64) | yes | null for test runs |
| `trigger` | NVarchar(16) | no | `automatic` \| `manual` \| `link` \| `test` |
| `transition` | NVarchar(16) | no | `firing` \| `resolved` \| `none` (manual, link and test runs) |
| `episode_at` | BigInt | no | Unix ms of `FiredAt`/`ResolvedAt` for automatic runs; for other runs, the run's creation time in ns, so each is unique |
| `requester_uid` | NVarchar(190) | yes | user UID; null for automatic runs |
| `state` | NVarchar(20) | no | see the state machine below |
| `state_reason` | NVarchar(64) | yes | e.g. `rate_limited`, `destination_not_allowed`, `action_changed`, `attachment_changed`, `expired`, `interrupted`, `render_error`, `timeout` |
| `quorum` | Int | no | 0 when approval is not required |
| `request` | Text (JSON) | yes | `RenderedRequest`, **redacted** |
| `request_secure` | Text | yes | encrypted secure parts for pending or approved runs; cleared when the run reaches a final state; never returned |
| `response_status` | Int | yes | |
| `response_headers` | Text (JSON) | yes | `map[string][]string`; `Set-Cookie` and `Authorization` are redacted |
| `response_body` | Text | yes | first 4096 bytes; `response_body_truncated` bool stored in JSON metadata |
| `attempts` | Text (JSON) | no | `[]{startedAt, durationMs, status, error}`; at most 3 |
| `error` | Text | yes | final error message (no secrets) |
| `duration_ms` | BigInt | yes | |
| `version` | BigInt | no | compare-and-set counter |
| `created_at` | DateTime | no | |
| `expires_at` | DateTime | yes | `created_at + 2h` for pending runs |
| `started_at` | DateTime | yes | |
| `finished_at` | DateTime | yes | |

**Indexes**:
- `UQE_alert_action_run_uid (uid)`
- `UQE_alert_action_run_episode (org_id, rule_uid, action_uid, instance_fingerprint, transition, episode_at)`: the **exactly-once guard** (research R2)
- `IDX_alert_action_run_org_rule_created (org_id, rule_uid, created_at)`
- `IDX_alert_action_run_org_state (org_id, state)`: used by the sweeper and the state filter
- `IDX_alert_action_run_org_action_created (org_id, action_uid, created_at)`
- `IDX_alert_action_run_created (created_at)`: used by retention

### RenderedRequest (JSON, redacted)

| Field | Notes |
|---|---|
| `method` | |
| `url` | final URL; userinfo passwords are redacted |
| `headers` | `[]{name, value, secure}`; secure values become `[REDACTED]` |
| `body` | rendered body; at most 64 KiB, or the run fails with `render_error` |
| `grafana` | for Grafana actions: `{operation, target (silence matchers / rule UID / annotation text / API path)}` |

### Run state machine

```text
                     ┌────────────── reject (approver, or requester withdrawing) ──────────► rejected
                     │
 create ─[approval]─►pending_approval ─── quorum reached (atomic CAS) ──► approved ──► running ──► succeeded
   │                 │                                                                   │   └──► failed
   │                 ├── now > expires_at (sweeper or approve call) ──► expired          │
   │                 └── action/attachment changed ──► expired (reason action_changed|attachment_changed)
   │
   └─[no approval]─► running ─► succeeded | failed
                       ▲
       rate cap hit ───┴─► failed (reason rate_limited), nothing sent
       running/approved too long (crash) ─► failed (reason interrupted), never re-sent
```

**Transition rules**:
- Every transition is `UPDATE ... SET state=?, version=version+1 WHERE uid=? AND state=?`. A result of 0 affected rows means someone else won.
- Final states are `succeeded`, `failed`, `rejected` and `expired`. Nothing leaves a final state.
- `succeeded` means the response status matched `acceptedStatusCodes`, or the Grafana operation returned no error.

---

## 4. Approval (`alert_action_approval`)

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | BigInt PK autoinc | no | |
| `org_id` | BigInt | no | |
| `run_uid` | NVarchar(40) | no | |
| `user_uid` | NVarchar(190) | no | |
| `user_login` | NVarchar(190) | no | snapshot for display |
| `decision` | NVarchar(10) | no | `approve` \| `reject` |
| `source` | NVarchar(16) | no | `ui` \| `slack` \| `teams` \| `email` \| `webhook` (from the link the user followed, if any) |
| `comment` | Text | yes | |
| `created_at` | DateTime | no | |

**Indexes**:
- `UQE_alert_action_approval_run_user (run_uid, user_uid)`: at most one decision per user per run. A duplicate approve is reported as "Already approved by you".
- `IDX_alert_action_approval_org_run (org_id, run_uid)`

**Rules** (FR-021): when the decision is recorded, the user must hold `alert.actions:approve`, must not be the run's `requester_uid`, and the run must be `pending_approval` and not past `expires_at`. The one exception is a requester rejecting their own run (withdrawal).

---

## 5. Acknowledgement (`alert_acknowledgement`)

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | BigInt PK autoinc | no | |
| `org_id` | BigInt | no | |
| `rule_uid` | NVarchar(40) | no | |
| `folder_uid` | NVarchar(40) | no | used for the access filter |
| `instance_fingerprint` | NVarchar(32) | no | |
| `actor_kind` | NVarchar(16) | no | `user` \| `link` |
| `actor_uid` | NVarchar(190) | yes | set when `actor_kind=user` |
| `actor_name` | NVarchar(190) | yes | self-declared name for `link`, always shown as unverified |
| `source` | NVarchar(16) | no | `ui` \| `slack` \| `teams` \| `email` \| `webhook` \| `unknown` |
| `created_at` | DateTime | no | |

**Indexes**:
- `IDX_alert_acknowledgement_org_rule_fp_created (org_id, rule_uid, instance_fingerprint, created_at)`
- `IDX_alert_acknowledgement_created (created_at)`

Acknowledging more than once adds more rows and never returns an error (edge case). Retention is the same as for runs.

---

## 6. Rate window (`alert_action_rate_window`)

| Column | Type | Notes |
|---|---|---|
| `org_id` | BigInt | PK part |
| `window_start` | BigInt | Unix minute; PK part |
| `count` | Int | |

Primary key `(org_id, window_start)`. Increments use a conditional update (`count < cap`), as described in research R3. The sweeper deletes rows older than 10 minutes.

---

## 7. Alerting actions identity (`alert_action_identity`)

| Column | Type | Null | Notes |
|---|---|---|---|
| `org_id` | BigInt | no | unique |
| `service_account_id` | BigInt | no | service account created with basic role `None` |
| `token_encrypted` | Text | yes | short-lived SA token for `api_request` only (encrypted) |
| `token_expires_at` | DateTime | yes | |
| `created_at` | DateTime | no | |

The row is created lazily (research R13). If the service account is deleted manually, it is recreated on the next run and the event is logged.

---

## 8. Response link (not stored)

A signed token as described in research R10, with a payload of `{v, o, r, f, op, p, iat}`.

| `op` | Parameters `p` | Auth |
|---|---|---|
| `ack` | none | anonymous, with Confirm |
| `silence` | `duration` (Go duration; default `1h`; maximum `max_link_silence_duration`), `scope` (`instance` \| `rule` \| `labels`; default `instance`), `matchers` (`[]{name, type: =\|!=\|=~\|!~, value}`; required and non-empty for `labels`, and they must match the instance labels when issued and when confirmed), `comment` (≤ 256 chars) | anonymous, with Confirm |
| `run` | `action` (action UID; must be a manual attachment of the rule) | redirects to login |
| `approve` / `reject` | `run` (run UID) | redirects to login |
| any | `src` (`slack` \| `teams` \| `email` \| `webhook`), informational and signed | |

Preview links carry `preview=1`, have no signature and are always refused.

---

## 9. Org setting (`ngalert_configuration.response_links_enabled`)

A nullable Bool column, where NULL means **enabled**. Exposed as `responseLinksEnabled` on the admin config API (contract: [contracts/http-api.md](./contracts/http-api.md) §6).

---

## Relationships

```text
Org 1─* Action 1─* Attachment(*─1 AlertRule)   (attachments are embedded in alert_rule.response_actions)
AlertRule 1─* Run *─1 Action (by uid snapshot; the action may be deleted later)
Run 1─* Approval
AlertRule 1─* Acknowledgement
Org 1─1 AlertingActionsIdentity ─1 ServiceAccount
Org 1─* RateWindow
```

**Retention**: runs, with their approvals cascaded by `run_uid`, and acknowledgements are deleted after `run_retention`. Actions, the identity row and attachments are not subject to retention.
