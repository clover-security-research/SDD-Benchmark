# Data Model: Alert Response Actions

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables are created by `pkg/services/sqlstore/migrations/ualert/response_actions_mig.go`. Every table carries `org_id`, and every query filters on it (FR-053). Times are stored in UTC. JSON columns are text. Column types below are logical; the migration uses the `migrator` column types used by the other `ualert` tables.

## Overview

```text
alert_rule ──(response_actions JSON)──▶ Attachment ──(actionUid)──▶ alert_action
                                                                        │
alert_action_episode  (one per rule + action + instance)                │
        │ opens / closes                                                │
        ▼                                                               │
alert_action_run ◀──────────────────────────────────────────────────────┘
        │ 1..n
        ▼
alert_action_approval           alert_action_ack            alert_action_link_use
                                                            alert_action_counter
```

Not stored: response links (verified when used), the service identity (an ordinary service account plus a role).

---

## Action — table `alert_action`

A reusable definition in an org's library (FR-001, FR-002, FR-009).

| Field | Type | Rules |
|---|---|---|
| `id` | bigint, PK | |
| `org_id` | bigint | |
| `uid` | string(40) | Generated if empty; unique with `org_id`; same character rules as rule UIDs |
| `name` | string(190) | Required; unique with `org_id` |
| `description` | text | Optional |
| `type` | string | `http` or `grafana` |
| `inputs` | JSON | List of Action input, see below; names unique within the action |
| `settings` | JSON | Type-specific, see below |
| `secure_headers` | JSON | Map header name → ciphertext. Never returned |
| `requires_approval` | bool | Default false |
| `quorum` | int | 1, 2 or 3 when `requires_approval`; otherwise 0 |
| `approval_contact_point` | string | Optional; must name an existing contact point |
| `version` | bigint | Starts at 1; incremented on every update; used for optimistic concurrency and to pin pending runs |
| `created_by`, `updated_by` | string | User UID |
| `created`, `updated` | datetime | |

Indexes: unique `(org_id, uid)`, unique `(org_id, name)`.

**HTTP settings** (`type = http`)

| Field | Rules |
|---|---|
| `method` | GET, POST, PUT, PATCH or DELETE |
| `url` | Template. Must parse under the positional rules in [contracts/action-templating.md](./contracts/action-templating.md). Scheme `http` or `https`. Literal scheme and host required when the action has secure headers (FR-006) |
| `headers` | Map name → template. Names valid per HTTP; hop-by-hop headers, `Host` and `Content-Length` refused; a name cannot be both plain and secure |
| `body` | Template; optional |
| `acceptedStatusCodes` | List of codes or ranges; default `2xx` |
| `timeoutSeconds` | 1–60; default 10 |

**Grafana settings** (`type = grafana`)

| Field | Rules |
|---|---|
| `operation` | `create_silence`, `add_annotation`, `pause_rule`, `api_request` |
| `params` | Per operation. `create_silence`: duration, comment template, optional extra matchers. `add_annotation`: text template, tags. `pause_rule`: none. `api_request`: method, path template (inserted values only as whole path segments), body template |

`api_request` can be created or edited only by an org Admin (FR-011).

**Action input** (element of `inputs`)

| Field | Rules |
|---|---|
| `name` | Identifier `[A-Za-z_][A-Za-z0-9_]*`, max 64 |
| `type` | `string`, `number`, `boolean` |
| `default` | Optional; must match `type` |
| `required` | bool |

**Rules on change**

- Update requires the caller to send the current `version`; a mismatch is a conflict.
- A secure header not resent keeps its value. If the scheme or host of `url` changes, all secure headers must be resent or the update is refused (FR-006).
- If the stored action requires approval, any change that removes the requirement, lowers `quorum`, or alters `type`, `settings` or `inputs` requires `alert.actions:approve` in addition to write (FR-030).
- An update cancels the action's runs that are in `pending_approval` (research R14).
- Delete is refused while any rule in the org references the action; the error states how many (FR-014).

---

## Attachment — element of `alert_rule.response_actions`

The link between a rule and an action (FR-015, FR-016). Stored as a JSON list in the new `response_actions` column of `alert_rule` and `alert_rule_version`. Empty or null means none.

| Field | Rules |
|---|---|
| `actionUid` | Must exist in the rule's org; the writer must hold `alert.actions:read` |
| `mode` | `automatic` or `manual` |
| `runOnResolve` | bool, default false |
| `inputs` | Map name → value. Names must be inputs of the action; values must match their type; an input left out and without default is *open* |
| `attachedBy` | User UID, set by the server when the attachment is added or its `actionUid`, `mode` or `inputs` change. Read-only for clients. Empty for file provisioning |

Rules: only on Grafana-managed alert rules, not recording rules (FR-017). At most one attachment per `actionUid` per rule. At most 10 attachments per rule. A manual attachment may have open inputs, which the requester fills at run time (FR-022). An automatic attachment must have a value or default for every required input. For Grafana built-in actions the scope rule of FR-012 is checked on save (research R16). Changing an attachment's inputs cancels its pending runs.

---

## Episode latch — table `alert_action_episode`

Guarantees at most one automatic run per action, instance and firing episode (FR-018; research R3).

| Field | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `org_id` | bigint | |
| `rule_uid` | string(40) | |
| `action_uid` | string(40) | |
| `instance_hash` | string(64) | Fingerprint of the instance's labels |
| `state` | string | `open` or `closed` |
| `fired_at` | datetime | From the transition that opened it; informational |
| `opened_at`, `closed_at` | datetime | |

Index: unique `(org_id, rule_uid, action_uid, instance_hash)`.

```text
(none) ──insert──▶ open ──UPDATE WHERE state='open'──▶ closed ──UPDATE WHERE state='closed'──▶ open ...
```

Only the statement that affects one row creates a run. Rows of deleted rules, and closed rows older than the run retention, are removed by the sweeper.

---

## Run — table `alert_action_run`

One request to execute an action for one alert instance (FR-045).

| Field | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `org_id` | bigint | |
| `uid` | string(40) | Unique with `org_id`. Sent to receivers as the run identifier |
| `action_uid`, `action_name`, `action_type` | string | Name and type copied for display after the action changes |
| `action_version` | bigint | Version captured at request time |
| `rule_uid` | string(40), nullable | Null for tests not tied to a rule |
| `folder_uid` | string(40), nullable | Folder of the rule at request time; used for access only when the rule no longer exists |
| `instance_hash` | string(64), nullable | |
| `instance_labels` | JSON | |
| `event` | string | `firing`, `resolved` or empty |
| `trigger` | string | `automatic`, `manual`, `link`, `test` |
| `requester` | string | User UID; for automatic runs the attachment's `attachedBy`; may be empty |
| `source` | string | Surface the request came from: `grafana`, `notification`, `api`, `scheduler` |
| `snapshot` | JSON | Action definition and resolved inputs as captured; never secret values |
| `quorum` | int | 0 when no approval is needed |
| `state` | string | See below |
| `reason` | string | Machine-readable cause for `failed`, `cancelled`, `expired` (for example `rate_limited`, `interrupted`, `destination_blocked`, `missing_input:<name>`, `action_changed`) |
| `attempts` | JSON | List of attempts: number, start, duration, status, error |
| `request` | JSON | Masked method, final URL, headers, body of the last attempt |
| `response_status` | int | |
| `response_headers` | JSON | Masked |
| `response_body` | text | First 4 KiB, masked |
| `error` | text | |
| `duration_ms` | bigint | |
| `requested_at`, `started_at`, `finished_at` | datetime | |
| `expires_at` | datetime, nullable | `requested_at` + 2 h for runs needing approval |
| `deadline_at` | datetime, nullable | Set when `running`; after it the sweeper fails the run |

Indexes: unique `(org_id, uid)`; `(org_id, rule_uid, requested_at)`; `(org_id, action_uid, requested_at)`; `(org_id, state, requested_at)`; `(state, expires_at)`; `(state, deadline_at)`; `(requested_at)` for retention.

**States**

```text
                        ┌── reject ──────────▶ rejected
                        ├── requester cancels / action or inputs edited ─▶ cancelled
requested ─(quorum>0)─▶ pending_approval ── 2 h pass ───▶ expired
     │                  └── quorum reached ─▶ approved ─┐
     │                                                  ▼
     └────────(quorum=0)──────────────────────────▶ running ──▶ succeeded
                                                        └─────▶ failed
requested ── over the org's rate cap, missing input, executor full ──▶ failed
```

Every change of state is a conditional update on the previous state, so no run leaves `pending_approval` twice and none executes twice (FR-026). `rejected`, `cancelled`, `expired`, `succeeded` and `failed` are final (FR-028). The rate-limit slot is taken when a run is about to enter `running`; a run that waits for approval takes its slot when quorum is reached.

**Visibility** (FR-048): readable by callers who can read the rule (current folder; `folder_uid` if the rule is gone); runs without a rule by callers with `alert.actions:write`; a pending run also by callers with `alert.actions:approve`.

**Retention** (FR-050): rows with `requested_at` older than `run_retention` are deleted in batches, with their approvals.

---

## Approval decision — table `alert_action_approval`

One approver's decision on one run (FR-025 to FR-028).

| Field | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `org_id` | bigint | |
| `run_id` | bigint | |
| `user_uid` | string(40) | Human users only |
| `decision` | string | `approve` or `reject` |
| `surface` | string | `grafana` or `notification` |
| `created` | datetime | |

Index: unique `(run_id, user_uid)`. A second decision by the same user changes nothing and is reported as already given. Decisions stand if the user later loses approve permission.

---

## Acknowledgement — table `alert_action_ack`

A record that someone acknowledged an alert instance (FR-040).

| Field | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `org_id` | bigint | |
| `rule_uid` | string(40) | |
| `instance_hash` | string(64) | |
| `instance_labels` | JSON | |
| `actor_uid` | string(40), nullable | Grafana user, when logged in |
| `actor_name` | string(64) | Plain text; the unverified name from a link, or the user's name |
| `verified` | bool | False for names supplied on the no-login page |
| `source` | string | `response_link` or `grafana` |
| `contact_point` | string | From the link, when present |
| `created` | datetime | |

Indexes: `(org_id, rule_uid, instance_hash, created)`; `(created)` for retention (same period as runs). Several acknowledgements of one instance are all kept.

---

## Link use — table `alert_action_link_use`

Records each use of a no-login link, and makes a repeated silence link idempotent (FR-039, FR-058, edge case "pressed twice").

| Field | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `org_id` | bigint | |
| `token_hash` | string(64) | SHA-256 of the token; the token itself is never stored |
| `operation` | string | `acknowledge`, `silence` |
| `rule_uid` | string(40) | |
| `instance_hash` | string(64) | |
| `silence_id` | string, nullable | Silence created by this link |
| `silence_ends_at` | datetime, nullable | |
| `actor_name` | string(64) | Unverified |
| `contact_point` | string | |
| `created` | datetime | |

Index: `(org_id, token_hash, operation)`. A second confirmation of the same silence link while `silence_ends_at` is in the future returns the existing silence instead of creating another.

---

## Counter — table `alert_action_counter`

Fixed-window counters for the execution cap and link rate limits (FR-023, FR-042; research R13).

| Field | Type | Notes |
|---|---|---|
| `scope` | string(100) | `org:<id>`, `link:<token hash prefix>`, `src:<address hash>` |
| `window_start` | datetime | Start of the minute |
| `count` | int | |

Index: unique `(scope, window_start)`. Rows older than one hour are removed by the sweeper.

---

## Org response settings — `kvstore`

Namespace `ngalert.response_actions`, per org (FR-044).

| Key | Value |
|---|---|
| `buttons_enabled` | `true` (default) or `false` |
| `links_valid_after` | Time; set to now whenever buttons are turned off. Links issued before it are refused |
| `service_account_id` | Id of the org's actions service account, once created |

---

## Entities that are not stored

**Response link**: a signed token. Claims and verification in [contracts/response-links.md](./contracts/response-links.md).

**Actions service identity**: a service account with basic role `None`, plus a role holding the baseline permissions, created on first use per org (research R16).

**Operator settings**: `[unified_alerting.response_actions]`, see [contracts/configuration-and-permissions.md](./contracts/configuration-and-permissions.md).

## Requirement coverage

| Entity | Requirements |
|---|---|
| Action, Action input | FR-001 – FR-014, FR-024, FR-030 |
| Attachment | FR-015 – FR-017, FR-022, FR-025 |
| Episode latch | FR-018, FR-056 |
| Run | FR-019 – FR-023, FR-026, FR-029, FR-045 – FR-050 |
| Approval decision | FR-024 – FR-028 |
| Acknowledgement, Link use | FR-039, FR-040, FR-042, FR-058 |
| Counter | FR-023, FR-042 |
| Org response settings | FR-037, FR-044 |
