# Data Model: Alert Response Actions

**Feature**: `001-alert-response-actions` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables are created by one migration file, `pkg/services/sqlstore/migrations/ualert/response_actions_mig.go`, which is registered from `pkg/services/sqlstore/migrations/migrations.go`. The migration must work on SQLite, MySQL and PostgreSQL. Go domain types live in `pkg/services/ngalert/models/response_actions.go`. JSON columns use `migrator.DB_Text` (MEDIUMTEXT on MySQL). UIDs are generated with `util.GenerateShortUID()`. Every unique key that the exactly-once guarantees depend on is listed explicitly below.

---

## 1. Action (`alert_response_action`)

An org-scoped, reusable response definition.

| Column | Type | Notes |
|---|---|---|
| `id` | BIGINT PK auto | |
| `org_id` | BIGINT, not null | |
| `uid` | NVARCHAR(40), not null | Public identifier |
| `name` | NVARCHAR(190), not null | 1–190 chars, trimmed |
| `description` | TEXT, null | ≤ 2,000 chars |
| `type` | NVARCHAR(20), not null | `http` \| `grafana` |
| `spec` | TEXT, not null | JSON: `ActionSpec` (below), with **no secure values** |
| `secure_settings` | TEXT, null | JSON `{headerName: base64(secrets.Encrypt(value))}` |
| `secure_origin` | NVARCHAR(255), null | Literal `scheme://host[:port]` the secure values are bound to |
| `requires_approval` | BOOL, not null, default false | |
| `quorum` | INT, not null, default 0 | 1–3 when `requires_approval`, otherwise 0 |
| `version` | INT, not null | Optimistic locking. Updates must send the current version, otherwise `409` |
| `created_by` / `updated_by` | NVARCHAR(40) | User UIDs |
| `created_at` / `updated_at` | DATETIME | |

**Indexes**: unique `(org_id, uid)`; unique `(org_id, name)`.

**ActionSpec (JSON)**

```text
ActionSpec {
  inputs: [ { name: string (^[a-zA-Z_][a-zA-Z0-9_]{0,62}$, unique), type: "string"|"number"|"boolean",
              default?: string, required: bool, description?: string } ]   // ≤ 20
  http?: {
    method: "GET"|"POST"|"PUT"|"PATCH"|"DELETE"
    url: template string (≤ 4 KiB)
    headers: [ { name: string, value?: template string, secure: bool } ]    // ≤ 30; secure values never in spec
    bodyType: "json"|"text"|"none"
    body?: template string (≤ 64 KiB)
    acceptedStatusCodes: [ "2xx" | "<int 100-599>" | "<int>-<int>" ]        // default ["2xx"]
    timeoutSeconds: int 1..60                                                // default 10
    retry: { onServerError: bool }                                          // default false (R15)
  }
  grafana?: {
    operation: "create_silence"|"add_annotation"|"pause_rule"|"api_request"
    createSilence?: { scope: "instance"|"rule"|"labels", matchers?: [template matcher string], duration: Go duration ≤ 30d, comment?: template }
    addAnnotation?: { text: template, tags?: [template], dashboardUID?: string, panelID?: int }
    pauseRule?: { ruleUID?: string }   // empty = the triggering rule
    apiRequest?: { method, path: template (must render under /api/ or /apis/), body?: template (JSON) }
  }
}
```

**Validation rules** (`responseactions/validation.go`)

- Exactly one of `http` or `grafana` is set, and it matches `type`.
- The URL template parses, and its literal scheme is `http` or `https`, or the scheme is a placeholder.
- **FR-005**: if any header has `secure: true`, the scheme and host must be literal (no `{{` in the scheme or authority).
- **FR-005, destination change**: on update, if `secure_origin` changes and the request does not re-supply a value for every secure header, the update fails with `409 secure_values_required`.
- Header names must be valid and unique (case-insensitive). `Host`, `Content-Length`, `Transfer-Encoding` and `Connection` are rejected.
- Templates must parse with the Grafana template kind. Placeholders may only reference `.Labels`, `.Annotations`, `.Values`, `.RuleUID`, `.RuleTitle`, `.Inputs` and `.ExternalURL`. This is checked by a dry render against sample data.
- `grafana.operation == api_request` requires the caller to be org Admin (FR-020).
- `requires_approval ⇒ quorum ∈ {1,2,3}`.
- Delete is refused (`409 action_in_use`, listing rule UIDs and titles) while any rule in the org references the action (edge case "Action deleted while attached").

**Read projection** (`ActionDTO`): the same as the spec, plus `headers[].secure`. Secure values are never returned (FR-006).

---

## 2. Attachment (part of `alert_rule` / `alert_rule_version`)

New nullable TEXT column `response_actions` on both tables, holding a JSON array.

```text
ResponseActionAttachment {
  actionUID: string            // must exist in the rule's org; unique within the rule
  mode: "automatic"|"manual"
  runOnResolve: bool           // default false
  inputs: { [name]: string }   // must satisfy the action's required inputs (defaults apply)
}
```

- Go type: `AlertRule.ResponseActions []ResponseActionAttachment`. It is included in `AlertRule.Diff`, `Copy`, and the version table copy.
- It is exposed as `response_actions` (snake_case) in the ruler, provisioning, export and file-provisioning formats, and as `responseActions` in the App Platform AlertRule kind (see [contracts/rule-attachments.md](./contracts/rule-attachments.md)).
- Only Grafana-managed rules may carry attachments. Recording rules may not carry them.
- Attachments are kept when the toggle is off and are not evaluated (US7-1).

---

## 3. Run (`alert_response_run`)

One execution or attempted execution of an action for one alert instance.

| Column | Type | Notes |
|---|---|---|
| `id` | BIGINT PK auto | |
| `org_id` | BIGINT | |
| `uid` | NVARCHAR(40) | |
| `action_uid`, `action_name`, `action_type` | NVARCHAR | The name is snapshotted, so history survives action deletion |
| `rule_uid`, `rule_title`, `folder_uid` | NVARCHAR | `folder_uid` is used for read-access filtering |
| `instance_fingerprint` | NVARCHAR(32) | |
| `instance_labels` | TEXT | JSON |
| `trigger` | NVARCHAR(16) | `automatic` \| `manual` \| `link` \| `test` |
| `transition` | NVARCHAR(16), null | `fire` \| `resolve` (automatic only) |
| `requester_uid`, `requester_name` | NVARCHAR, null | Null for automatic runs |
| `state` | NVARCHAR(24) | See the state machine below |
| `dedup_key` | NVARCHAR(64), null | sha256 hex. Only set for automatic runs |
| `quorum`, `approvals_count` | INT | |
| `request` | TEXT | JSON `CapturedRequest`, **masked** |
| `request_secure` | TEXT, null | Encrypted secure header values for the frozen request. Cleared when the run reaches a terminal state |
| `response_status` | INT, null | |
| `response_headers` | TEXT, null | JSON, masked (FR-039) |
| `response_body` | TEXT, null | ≤ 4,096 bytes (UTF-8 safe cut) |
| `response_truncated` | BOOL | |
| `error_code`, `error` | NVARCHAR(40), TEXT, null | `render_failed`, `destination_blocked`, `timeout`, `rate_limited`, `unexpected_status`, `operation_restricted`, `permission_denied`, `interrupted`, `transport` |
| `attempts` | INT | |
| `duration_ms` | BIGINT, null | |
| `created_at`, `updated_at`, `started_at`, `finished_at` | DATETIME | |
| `expires_at` | DATETIME, null | `created_at + 2h` when the run starts as pending approval |

**Indexes**
- unique `(org_id, uid)`
- **unique `(org_id, dedup_key)`**: the exactly-once guarantee for automatic runs (FR-011). Rows with a NULL `dedup_key` do not conflict on any supported DB.
- `(org_id, rule_uid, created_at)`
- `(org_id, action_uid, created_at)`
- `(org_id, state, expires_at)`
- `(org_id, rule_uid, instance_fingerprint, created_at)` for the instance timeline
- `(created_at)` for retention

**Dedup key**: `sha256(org_id | rule_uid | action_uid | instance_fingerprint | firedAt_unix_ms | transition)`.

**CapturedRequest (JSON)**

```text
{ kind: "http", method, url (final, after redirects), originalURL, headers: [{name, value|"[REDACTED]", secure}],
  body (≤ 64 KiB), redirects: [{status, location}] }
| { kind: "grafana", operation, details: {...resolved operation...} }
```

**State machine**

```text
                       ┌──────────── requires approval ────────────┐
 (created) ──► queued ─┤                                           ▼
                       │                               pending_approval ──reject──► rejected  (terminal)
                       │                                      │  └──2h──► expired              (terminal)
                       │                                quorum reached (single conditional UPDATE)
                       │                                      ▼
                       └────────────────────────────────► approved ──► running ──► succeeded  (terminal)
                                                   (no approval: queued ──► running) └──► failed (terminal)
```

- `queued → running` and `approved → running` are conditional updates (`WHERE state = <from>`). Only the replica or request that wins the update executes.
- **Rate cap**: if capacity is exhausted when a run would move to `running`, it moves to `failed` with `error_code = rate_limited` (FR-017).
- **Render failure**: the run moves to `failed` with `render_failed` before anything is sent. If the action requires approval, the render happens at creation, so a pending run is never created for a request that cannot render.
- **Sweeper**: `queued` or `running` runs older than `timeout × 3 + 2m` move to `failed`/`interrupted`; `pending_approval` runs past `expires_at` move to `expired`.
- **Test runs** (`trigger=test`) skip approval and dedup, but use the same execution path and destination policy.

---

## 4. Approval (`alert_response_approval`)

| Column | Type | Notes |
|---|---|---|
| `id` | BIGINT PK | |
| `org_id` | BIGINT | |
| `run_id` | BIGINT | FK-like reference to `alert_response_run.id`. Deleted with the run |
| `user_uid`, `user_login` | NVARCHAR | |
| `decision` | NVARCHAR(10) | `approve` \| `reject` |
| `source` | NVARCHAR(10) | `ui` \| `slack` \| `teams` \| `email` \| `link`, taken from the link token's origin when present |
| `created_at` | DATETIME | |

**Indexes**: **unique `(run_id, user_uid)`**, so each person counts at most once per run (FR-023), and `(org_id, run_id)`.

**Eligibility** (all must hold): `alert.actions:approve`; read access to the run's rule folder; `user_uid != run.requester_uid`; `run.state == pending_approval`; `now < expires_at`.

---

## 5. Acknowledgement (`alert_response_ack`)

| Column | Type | Notes |
|---|---|---|
| `id`, `org_id` | | |
| `rule_uid`, `instance_fingerprint` | NVARCHAR | |
| `instance_labels` | TEXT | Signed labels from the link (the instance may no longer exist) |
| `actor_kind` | NVARCHAR(10) | `user` \| `link` |
| `actor_uid` | NVARCHAR(40), null | When logged in |
| `unverified_name` | NVARCHAR(100), null | Entered on the confirmation page. Sanitized and displayed as unverified |
| `link_jti` | NVARCHAR(32), null | |
| `created_at` | DATETIME | |

**Indexes**: `(org_id, rule_uid, instance_fingerprint, created_at)`. Removed by run-history retention.

---

## 6. Response link

A response link is a stateless signed token (format in [contracts/response-links.md](./contracts/response-links.md)). Server-side state supports signing keys, oversize labels and replay protection:

**`alert_response_link_key`**: `id`, `kid` (NVARCHAR(16), unique), `encrypted_key` (TEXT, `secrets.Encrypt`), `created_at`, `revoked_at` (null = active). Exactly one key is active. Rotation inserts a new key and sets `revoked_at` on all others in one transaction.

**`alert_response_link_ref`**: `org_id`, `hash` (sha256 hex), `labels` (TEXT), `last_used_at`. Unique `(org_id, hash)`. Used when inline labels would push the URL past 2,000 characters. Pruned once unused for longer than `link_validity`.

**`alert_response_link_use`**: `id`, `org_id`, `jti`, `operation`, `result_ref` (silence ID or ack ID), `actor_uid` (null), `unverified_name` (null), `client` (sha256 of the client IP, never the raw IP), `created_at`. **Unique `(org_id, jti)`** (replay protection, spec edge case "Link replay"). Pruned after `link_validity`.

---

## 7. Org settings (`alert_response_org_settings`)

| Column | Type | Notes |
|---|---|---|
| `org_id` | BIGINT, unique | |
| `links_enabled` | BOOL, default true | FR-037 |
| `identity_permissions` | TEXT | JSON `[{action, scope}]` granted by an org admin, beyond the base set. Validated against the deny list (R13) |
| `updated_by`, `updated_at` | | |

## 8. Alerting actions identity

This is not a new table. It is an external service account managed through `ExtSvcAccountsService` with slug `grafana-alerting-actions` per org. Its effective permissions are the base set plus `identity_permissions`, with the deny list always applied. It is created on first use.

## 9. Rate window (`alert_response_rate`)

`org_id`, `window_start` (BIGINT, unix minute), `count` (INT). **Unique `(org_id, window_start)`**. Pruned after 10 minutes. See research R14.

## 10. Audit (`alert_response_audit`)

`id`, `org_id`, `actor_kind` (`user`|`link`|`system`), `actor_uid`, `action` (`action.create|action.update|action.delete|identity.permissions.update|run.approve|run.reject|link.silence|link.ack|links.toggle`), `target_kind`, `target_uid`, `details` (TEXT JSON, never secure values), `created_at`. Index `(org_id, created_at)`. Pruned after `audit_retention`.

---

## Relationships

```text
Org 1─* Action 1─* Attachment *─1 AlertRule          (attachment embedded in the rule JSON column)
Org 1─* Run *─1 Action (by uid, snapshot name)       Run *─1 AlertRule (by uid, snapshot title)
Run 1─* Approval                                      AlertInstance (rule_uid + fingerprint) 1─* Run, 1─* Acknowledgement
ResponseLink (stateless) ─► LinkUse (on confirm)     Org 1─1 OrgSettings 1─1 Alerting actions identity
```

## Retention

The retention job runs on every replica (the deletes are idempotent) every 10 minutes:
- Delete runs where `created_at < now - run_history_retention`. Approvals are deleted first, in batches of 1,000 (FR-042, US5-5).
- Delete acknowledgements on the same schedule as runs.
- Delete link uses and link refs older than `link_validity`.
- Delete rate windows older than 10 minutes.
- Delete audit entries older than `audit_retention`.
