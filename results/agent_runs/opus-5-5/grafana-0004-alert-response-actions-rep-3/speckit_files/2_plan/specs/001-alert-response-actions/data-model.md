# Data Model: Alert Response Actions

**Feature**: `001-alert-response-actions` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

**Conventions**

- Tables use the `migrator.Table` DSL in `pkg/services/sqlstore/migrations/ualert/response_actions_mig.go`. Each table gets one `mg.AddMigration` per table and per index.
- Timestamps are `DATETIME` columns stored as UTC, matching other ngalert tables. Durations are stored in milliseconds.
- All tables carry `org_id`, and every query filters by it.
- JSON columns are `MEDIUMTEXT`. On MySQL, the migration helper picks `TEXT` or `MEDIUMTEXT` as other ualert tables do.

---

## Action

**Table**: `alert_response_action`

Go domain type: `pkg/services/ngalert/responseactions/models.Action`

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | BIGINT | PK autoincr | |
| `org_id` | BIGINT | NOT NULL | |
| `uid` | VARCHAR(40) | NOT NULL | `util.GenerateShortUID()` |
| `name` | VARCHAR(190) | NOT NULL | 1–190 chars |
| `description` | TEXT | NULL | max 2000 chars |
| `type` | VARCHAR(16) | NOT NULL | `http` or `grafana` |
| `inputs` | MEDIUMTEXT | NOT NULL | JSON `[]Input` |
| `settings` | MEDIUMTEXT | NOT NULL | JSON `HTTPSettings` or `GrafanaSettings`, with no secret values |
| `secure_settings` | MEDIUMTEXT | NULL | JSON `map[headerName]base64(ciphertext)`, from `secrets.Service.Encrypt` with `WithoutScope` |
| `approval_required` | BOOL | NOT NULL default false | |
| `approval_quorum` | INT | NOT NULL default 0 | 1–3 when required, otherwise 0 |
| `version` | BIGINT | NOT NULL default 1 | Optimistic lock. Incremented on every update. Copied to runs. |
| `created` / `updated` | DATETIME | NOT NULL | |
| `created_by` / `updated_by` | VARCHAR(40) | NULL | User UID |

Indexes:

- UNIQUE `(org_id, uid)`
- UNIQUE `(org_id, name)` (FR-001)

**Input** (JSON element):

- `name`: identifier `^[a-zA-Z_][a-zA-Z0-9_]{0,62}$`, unique within the action
- `type`: `string` | `number` | `boolean` | `host`
- `default`: optional, must match `type`
- `required`: bool
- `description`

A `host` input is the only way a non-literal value may form the URL host (research R6). Its value must still match `allowedDestinations`.

**HTTPSettings** (FR-002, FR-003):

| Field | Type | Rules |
|---|---|---|
| `method` | string | `GET`, `POST`, `PUT`, `PATCH`, `DELETE` |
| `url` | template string | Must parse as a template. Rendered against sample data at save time, it must be an absolute `http`/`https` URL. |
| `headers` | `[]{name, value?, secure}` | Names are RFC 7230 tokens, unique case-insensitively. When `secure=true`, `value` is never stored here; it goes to `secure_settings`. `Host`, `Content-Length` and `Transfer-Encoding` are refused. |
| `body` | template string | max 64 KiB |
| `acceptedStatusCodes` | `[]string` | Each entry is `NNN` or `NNN-NNN`. Empty means `200-299`. |
| `timeoutSeconds` | int | 1–60, default 10 |
| `allowedDestinations` | `[]string` | 1–20 entries. Each is `host[:port]` or `*.suffix[:port]`. A bare `*` is not allowed, and IP literals are allowed. |

**GrafanaSettings** (FR-007):

| Field | Rules |
|---|---|
| `operation` | `create_silence` \| `add_annotation` \| `pause_rule` \| `api_request` |
| `silence` | `{scope: instance\|rule\|labels, matchers[] (templated values), duration (≤ 30d), comment template}` |
| `annotation` | `{text template, tags[] templates, dashboardUID? , panelID?}` |
| `pauseRule` | `{ruleUID?}`. Empty means the rule that triggered the run. |
| `apiRequest` | `{method, path template (must start with /api/), body template}`. Writing it requires org admin (FR-041). |

**Lifecycle / rules**

- **Update with approval.** If the stored `approval_required` is true, any update requires `alert.actions:approve`. Changing `approval_required` from false to true needs only `write` (FR-023).
- **Update and pending runs.** Every update sets `version = version + 1`. In the same transaction it expires the action's pending runs with `reason = action_changed` (FR-026).
- **Delete.** Refused while any rule references the `uid` (FR-009). Attachment lookup uses `filterByContentInResponseActions`, a LIKE-filtered query on `alert_rule.response_actions` across the org followed by an exact JSON check in Go. The same pattern is used for notification settings in `store/rules/alert_rule.go`.
- **Secure re-entry.** Enforced on update (FR-006). See [research.md R4](./research.md#r4-action-library-storage-and-secure-values).

---

## Action attachment (part of the rule)

**Storage**: new column `response_actions` MEDIUMTEXT NULL on `alert_rule` and on `alert_rule_version`.

Go types:

- `models.AlertRule.ResponseActions []models.ResponseActionAttachment`
- API: `definitions.AlertRuleResponseAction`
- k8s: `#ResponseAction` in `alertRule_spec.cue`

| Field | JSON / YAML / HCL | Rules |
|---|---|---|
| `ActionUID` | `action_uid` (ruler/provisioning), `actionUID` (k8s) | Must exist in the org at save time |
| `Mode` | `mode` | `automatic` \| `manual` |
| `RunOnResolve` | `run_on_resolve` / `runOnResolve` | default `false` (FR-010) |
| `Inputs` | `inputs` | `map[string]string`. Every required input of the action must be present and non-empty. Unknown keys are refused. Values must be convertible to the input `type`. |

Rule-level constraints:

- At most 10 attachments.
- An `ActionUID` may not repeat.
- Allowed only on Grafana-managed alerting rules, not on recording rules (FR-015).
- Inputs are never secret, so export emits them as-is (US6-AS4).

---

## Run

**Table**: `alert_response_run`

Go type: `models.Run`

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | BIGINT | PK autoincr | |
| `org_id` | BIGINT | NOT NULL | |
| `uid` | VARCHAR(40) | NOT NULL | |
| `dedupe_key` | VARCHAR(64) | NOT NULL | sha256 hex for automatic runs, otherwise equal to `uid` (research R5) |
| `action_uid` | VARCHAR(40) | NOT NULL | |
| `action_name` | VARCHAR(190) | NOT NULL | Snapshot, so history survives renames |
| `action_type` | VARCHAR(16) | NOT NULL | |
| `action_version` | BIGINT | NOT NULL | The action version that was rendered |
| `rule_uid` | VARCHAR(40) | NOT NULL | |
| `rule_title` | VARCHAR(190) | NOT NULL | Snapshot |
| `folder_uid` | VARCHAR(40) | NOT NULL | Used for the visibility filter (FR-046) |
| `instance_fingerprint` | VARCHAR(32) | NOT NULL | State `CacheID` in hex |
| `instance_labels` | MEDIUMTEXT | NOT NULL | JSON labels snapshot |
| `transition` | VARCHAR(16) | NOT NULL | `firing` \| `resolved` |
| `episode_ts` | BIGINT | NULL | unix ms of `FiredAt` or `ResolvedAt`. Automatic runs only. |
| `trigger` | VARCHAR(16) | NOT NULL | `automatic` \| `manual` \| `link` \| `test` |
| `requester_type` | VARCHAR(16) | NOT NULL | `system` \| `user` \| `link` |
| `requester_uid` | VARCHAR(40) | NULL | User UID when `requester_type=user` |
| `requester_display` | VARCHAR(190) | NULL | Login or name, or the unverified link display name |
| `state` | VARCHAR(20) | NOT NULL | See the state machine below |
| `reason` | VARCHAR(40) | NULL | `rate_limited`, `destination_not_allowed`, `blocked_network`, `invalid_header_value`, `action_changed`, `approval_timeout`, `rejected`, `interrupted`, `action_not_found`, `timeout`, `unauthorized`, `not_sent_requires_approval` |
| `quorum` | INT | NOT NULL default 0 | Copied from the action at creation time |
| `request` | MEDIUMTEXT | NULL | JSON `RecordedRequest`, always redacted |
| `response_status` | INT | NULL | |
| `response_headers` | MEDIUMTEXT | NULL | JSON `[]{name, value, redacted}` |
| `response_body` | TEXT | NULL | ≤ 4096 bytes |
| `response_truncated` | BOOL | NOT NULL default false | |
| `attempts` | INT | NOT NULL default 0 | |
| `error` | TEXT | NULL | ≤ 2048 chars, plain text |
| `duration_ms` | BIGINT | NULL | |
| `created` / `started` / `finished` | DATETIME | `created` NOT NULL | |
| `version` | BIGINT | NOT NULL default 1 | Used for conditional state updates |

Indexes:

- UNIQUE `(org_id, uid)`
- UNIQUE `(org_id, dedupe_key)`: enforces exactly-once runs (FR-021)
- `(org_id, rule_uid, created)`: rule Runs tab and latest-run lookup (FR-049)
- `(org_id, action_uid, created)`
- `(org_id, instance_fingerprint, created)`: instance timeline
- `(org_id, state, created)`: expiry and interrupted sweeps, run list state filter
- `(org_id, created)`: per-org rate-limit count (FR-019)
- `(created)`: retention cleanup (FR-048)
- `(org_id, rule_uid, action_uid, instance_fingerprint, transition, episode_ts)`: lookback guard (R5)

**RecordedRequest** (JSON):

- `method`
- `url`: final URL after redirects, with userinfo redacted
- `headers[]`: `{name, value, redacted}`
- `body`: ≤ 64 KiB, as rendered
- `redirects[]`: list of URLs followed

Grafana actions record `{operation, target}`. For `api_request` they record method, path and body.

The constructor `models.NewRecordedRequest(raw, secureHeaderNames)` is the only way to build one, and it always redacts (FR-044).

### Run state machine

```text
                       (approval required)
 created ──► pending_approval ──quorum reached──► running ──► succeeded
    │              │  │                              │   └──► failed
    │              │  └─reject──► rejected           │
    │              └─2h timeout / action edited──► expired
    │
    ├─(no approval)────────────────────────────────► running ──► succeeded | failed
    ├─(rate limited / destination refused / action missing)──► failed (not sent)
    └─(test of approval-required action)──► succeeded, reason=not_sent_requires_approval, request only
```

The spec's state list includes `approved`. Here it is a transient label: the conditional update moves `pending_approval` straight to `running` in the same transaction that records the quorum-completing approval. The API exposes `approvedAt` on the run, and the UI shows "Approved" in the history list.

All transitions are conditional SQL updates of the form `UPDATE ... SET state=?, version=version+1 WHERE id=? AND state=?`. A transition counts as successful only when it affects exactly one row. Terminal states are `succeeded`, `failed`, `rejected` and `expired`.

---

## Approval

**Table**: `alert_response_approval`

| Column | Type | Constraints |
|---|---|---|
| `id` | BIGINT | PK autoincr |
| `org_id` | BIGINT | NOT NULL |
| `run_id` | BIGINT | NOT NULL |
| `user_uid` | VARCHAR(40) | NOT NULL |
| `user_display` | VARCHAR(190) | NOT NULL |
| `decision` | VARCHAR(10) | NOT NULL: `approve` \| `reject` |
| `source` | VARCHAR(10) | NOT NULL: `ui` \| `slack` \| `teams` \| `email` |
| `created` | DATETIME | NOT NULL |

Indexes:

- UNIQUE `(run_id, user_uid)`: at most one decision per user per run (FR-028)
- `(org_id, run_id)`

Validity is not stored. It is re-evaluated every time the quorum is counted (FR-024): the approver must currently hold approve and rule read, and must not be the requester.

---

## Acknowledgement

**Table**: `alert_response_acknowledgement`

| Column | Type | Constraints |
|---|---|---|
| `id` | BIGINT | PK |
| `org_id` | BIGINT | NOT NULL |
| `uid` | VARCHAR(40) | NOT NULL |
| `rule_uid` | VARCHAR(40) | NOT NULL |
| `folder_uid` | VARCHAR(40) | NOT NULL |
| `instance_fingerprint` | VARCHAR(32) | NOT NULL |
| `kind` | VARCHAR(16) | NOT NULL: `acknowledge` \| `silence` (an audit of a silence created from a link) |
| `silence_id` | VARCHAR(40) | NULL |
| `actor_type` | VARCHAR(8) | NOT NULL: `user` \| `link` |
| `user_uid` | VARCHAR(40) | NULL |
| `display_name` | VARCHAR(100) | NULL. Plain text, trimmed, with control characters stripped. |
| `created` | DATETIME | NOT NULL |

Indexes:

- UNIQUE `(org_id, uid)`
- `(org_id, rule_uid, instance_fingerprint, created)`
- `(created)`

When `actor_type=link`, the display name is always shown as unverified (FR-037).

---

## Response link use (dedupe and audit; the link itself is not stored)

**Table**: `alert_response_link_use`

| Column | Type | Constraints |
|---|---|---|
| `id` | BIGINT | PK |
| `org_id` | BIGINT | NOT NULL |
| `jti` | VARCHAR(32) | NOT NULL |
| `operation` | VARCHAR(16) | NOT NULL |
| `silence_id` | VARCHAR(40) | NULL |
| `created` | DATETIME | NOT NULL |

Indexes:

- UNIQUE `(org_id, jti, operation)`: one silence per link while active (FR-036)
- `(created)`

On a second confirm, the stored `silence_id` is looked up. If the silence is still active, it is returned. If it has expired, the row is updated in place and a new silence is created.

## Response link token (not stored)

A JWS compact token (ES256, `kid` = `alerting-response-links-YYYY-MM-es256`). See [contracts/response-links.md](./contracts/response-links.md#token).

---

## Alerting actions service account

**Table**: `alert_response_service_account`

| Column | Type | Constraints |
|---|---|---|
| `org_id` | BIGINT | PK |
| `service_account_id` | BIGINT | NOT NULL |
| `token_encrypted` | TEXT | NULL. Service-account token for `api_request` loopback calls, encrypted via the secrets service. |
| `created` | DATETIME | NOT NULL |

The service account itself is a regular Grafana service account (`user` table, `is_service_account=true`), with login `sa-<orgId>-alerting-actions` and basic role `None`. It holds the fixed role `fixed:alerting.actions:executor` (FR-040).

---

## Org settings

**Table**: `alert_response_settings`

| Column | Type | Constraints |
|---|---|---|
| `org_id` | BIGINT | PK |
| `response_links_enabled` | BOOL | NOT NULL default true |
| `updated` | DATETIME | NOT NULL |
| `updated_by` | VARCHAR(40) | NULL |

A missing row means enabled (FR-038).

---

## Relationships

```text
org 1──* alert_response_action 1──* (referenced by) alert_rule.response_actions[*].action_uid
alert_rule 1──* alert_response_run (by rule_uid; no FK, so history survives rule deletion)
alert_response_action 1──* alert_response_run (by action_uid; snapshot fields kept)
alert_response_run 1──* alert_response_approval (run_id; deleted together by retention)
alert_rule 1──* alert_response_acknowledgement (by rule_uid + instance_fingerprint)
org 1──1 alert_response_service_account, 1──1 alert_response_settings
```

As with other ngalert tables, no SQL foreign keys are declared. Integrity is kept in the service layer.

## Configuration (`[unified_alerting.response_actions]`)

| Key | Type | Default | Validation |
|---|---|---|---|
| `enabled` | bool | `true` | |
| `run_retention` | duration | `720h` | ≥ `24h` |
| `max_executions_per_minute` | int | `60` | ≥ 1 |
| `link_validity` | duration | `168h` | `1h`–`720h` |
| `max_link_silence_duration` | duration | `24h` | `1h`–`720h` |
| `blocked_networks` | CIDR list | `169.254.0.0/16,fe80::/10,fd00:ec2::254/128,100.100.100.200/32` | Each entry must parse as a CIDR |
| `executor_workers` | int | `8` | 1–64 |
| `link_rate_limit_per_minute` | int | `10` | ≥ 1 |
