# Data Model: Alert Response Actions

**Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables are in the Grafana database and are created by new migrations in `pkg/services/sqlstore/migrations/ualert/response_actions_mig.go`. Every table has an `id` auto-increment primary key and `org_id`, and every query filters by `org_id`. Columns ending in `_ms` are UTC epoch milliseconds. Tables must be added to the organisation deletion cleanup.

## Overview

```text
alert_rule.response_actions ──refers to──> alert_response_action
        │
        └─ instance ─> alert_response_episode ──opens/closes──> alert_response_run ──< alert_response_approval
                              │
                              └─ alert_response_event    (acknowledgements, link silences)
                              └─ alert_response_message  (sent chat messages, for thread replies)

alert_response_link_key, alert_response_rate: supporting tables
```

## Action: `alert_response_action`

| Column | Type | Notes |
|---|---|---|
| `uid` | varchar(40) | Unique with `org_id` |
| `name` | varchar(190) | Unique with `org_id` |
| `description` | text | |
| `type` | varchar(16) | `http` or `grafana`; cannot be changed |
| `settings` | text (JSON) | See below. Never holds secure values |
| `inputs` | text (JSON) | `[{name, type, default, required}]` |
| `secure_values` | mediumtext, null | base64 of the encrypted JSON map of header name to value |
| `destination_hash` | varchar(64) | Over scheme, host, port and allowed hosts templates |
| `requires_approval` | bool | |
| `approval_quorum` | int | 1 to 3; 0 when approval is not required |
| `approval_receiver_uid` | varchar(40), null | Contact point for approvers |
| `version` | bigint | Optimistic lock |
| `created_by`, `updated_by` | varchar(190) | Identity, as `UserUID` |
| `created_ms`, `updated_ms` | bigint | |

Provenance uses the existing `provenance_type` table with resource type `responseAction`.

**HTTP settings**: `method`, `url`, `headers[] {name, value, secure}`, `body`, `acceptedStatusCodes` (default 2xx), `timeoutSeconds` (default 10, 1 to 60), `allowedHosts[]`, `disableRetries`.

**Grafana settings**: `operation` (`create_silence`, `add_annotation`, `pause_rule`, `api_request`) with

| Operation | Settings |
|---|---|
| `create_silence` | `duration`, `comment` |
| `add_annotation` | `text`, `tags[]` |
| `pause_rule` | none |
| `api_request` | `method`, `path`, `body`, `timeoutSeconds` |

**Validation**

- Methods: GET, POST, PUT, PATCH, DELETE, HEAD. At most 50 headers, 20 inputs and 64 KiB of settings.
- Input names match `[A-Za-z_][A-Za-z0-9_]*`. Types: `string`, `number`, `boolean`. A default must match its type.
- Templates parse, use only allowed positions ([R9](./research.md#r9-templates-and-untrusted-values)) and refer only to declared inputs.
- `allowedHosts` is required when scheme, host or port is templated. Wildcards only as a leading `*.` label; `*` alone is refused.
- If `destination_hash` changes, or a header stops being secure, every kept secure value must be sent again.
- Turning off approval or lowering the quorum needs `alert.actions:approve`.
- Creating or changing an `api_request` action needs org role Admin, judged on both the stored and the new definition.

## Attachment: `alert_rule.response_actions`, `alert_rule_version.response_actions`

Nullable text (JSON). Null means none.

| Field | Type | Notes |
|---|---|---|
| `actionUid` | string | Must exist in the org; at most once per rule |
| `mode` | `automatic` or `manual` | |
| `runOnResolve` | bool | Default false; runs automatically on resolve in either mode |
| `inputs` | map string → string, number or bool | Checked against the action's inputs |

At most 20 per rule. Refused on recording rules. Included in `EqualSpec`, `Copy`, `Diff` and exports; **excluded** from the scheduler fingerprint.

## Firing episode: `alert_response_episode`

Kept for every alert instance of a rule with at least one attachment.

| Column | Type | Notes |
|---|---|---|
| `rule_uid`, `labels_hash` | varchar(40) each | Unique with `org_id`; same hash as `AlertInstanceKey` |
| `episode_id` | varchar(40) | New for every firing episode |
| `state` | varchar(16) | `firing` or `resolved` |
| `opened_tick_ms`, `closed_tick_ms` | bigint | Scheduled evaluation time, not wall clock. New rows start as `resolved` with `closed_tick_ms = 0`, meaning never observed |
| `close_reason` | varchar(24), null | `normal` or `not_observed` |
| `labels`, `annotations`, `values` | text (JSON) | Snapshot, for manual runs after the instance is gone |

```text
(never observed) ─Alerting─> firing ──Normal seen by evaluation──> resolved ──Alerting, later tick──> firing (new episode_id)
                         └──absent after a state reset──> resolved (not_observed, no resolve run)
```

## Run: `alert_response_run`

| Column | Type | Notes |
|---|---|---|
| `uid` | varchar(40) | Unique; sent as `X-Grafana-Run-Id` |
| `dedup_key` | varchar(190) | Unique with `org_id`; see below |
| `action_uid`, `action_name`, `action_type`, `action_version` | | Copied, so that history survives edits |
| `rule_uid`, `rule_title` | varchar | Empty for sample-data tests |
| `labels_hash`, `labels`, `episode_id` | | Alert instance |
| `trigger_type` | varchar(16) | `automatic`, `manual`, `link` or `test` |
| `transition` | varchar(16), null | `firing` or `resolve`, for automatic runs |
| `inputs` | text (JSON) | Values used |
| `requester_id`, `requester_name` | bigint, varchar, null | Null for automatic runs |
| `state` | varchar(24) | See below |
| `quorum`, `approvals_count` | int | Quorum fixed at creation |
| `expires_ms` | bigint, null | Creation plus 2 hours while approval is pending |
| `approval_notified_ms` | bigint, null | Claim for notifying approvers |
| `request` | mediumtext (JSON) | Redacted: method, URL, headers, body |
| `sealed_request` | mediumtext, null | base64, encrypted; cleared when the run ends |
| `destination_hash` | varchar(64) | From the action at creation |
| `attempts` | text (JSON) | Per attempt: time, duration, status, error, redirects |
| `response_status`, `response_headers`, `response_body` | | Redacted; body up to 4 KiB |
| `response_truncated` | bool | |
| `error`, `error_reason` | text, varchar(40) | Reason codes are listed in the API contract |
| `owner`, `heartbeat_ms` | varchar, bigint, null | Replica executing it |
| `created_ms`, `started_ms`, `finished_ms` | bigint | |

**Indexes**: unique `(org_id, dedup_key)`; unique `(uid)`; `(org_id, rule_uid, created_ms)`; `(org_id, action_uid, created_ms)`; `(state, heartbeat_ms)`; `(created_ms)`.

**`dedup_key`**

| Trigger | Key |
|---|---|
| automatic | `auto:<episode_id>:<firing or resolve>:<action_uid>` |
| manual, link | `req:<requester_id>:<confirmationId>` |
| test | `test:<requester_id>:<confirmationId>` |

**States**

```text
                 ┌─ rejection ────────> rejected
                 ├─ requester, or rule deleted ─> cancelled
pending_approval ┼─ 2 hours pass ─────> expired
                 └─ quorum reached ─┐
no approval needed ─────────────────┴> approved ──claimed──> running ──> succeeded
                                          │                     └──────> failed
                                          ├─ over run cap, action or rule problem ─> failed
                                          └─ rule deleted ────────────────────────> cancelled
```

- `rejected`, `cancelled`, `expired`, `succeeded` and `failed` are final.
- Every change is a conditional `UPDATE` on the previous state.
- A failure before anything is sent (rendering, input validation, blocked host) is still recorded as a run in state `failed`.
- `approved` runs on hold because the feature is off are failed with `feature_disabled` if they are older than 5 minutes when it returns.

## Approval: `alert_response_approval`

| Column | Type | Notes |
|---|---|---|
| `run_id` | bigint | Unique with `user_id` |
| `user_id`, `user_name` | bigint, varchar | Always a signed-in user |
| `decision` | varchar(16) | `approve` or `reject` |
| `source` | varchar(16) | `ui`, `link` or `api` |
| `created_ms` | bigint | |

## Timeline event: `alert_response_event`

Acknowledgements, and silences made through links.

| Column | Type | Notes |
|---|---|---|
| `uid` | varchar(40) | Unique |
| `rule_uid`, `labels_hash` | varchar | Indexed with `org_id` and `created_ms` |
| `operation` | varchar(16) | `acknowledge` or `silence` |
| `active_key` | varchar(64), null | Unique with `org_id`; null when no longer active |
| `silence_id`, `matchers`, `duration_ms`, `comment` | null | Silences only |
| `actor_name`, `actor_user_id`, `actor_verified` | varchar, bigint, bool | Unverified unless there is a session |
| `origin` | varchar(16) | `link` or `ui` |
| `created_ms`, `ends_ms` | bigint | |

`active_key` is a SHA-256 over: operation, rule UID, `labels_hash`, and then for silences the scope, sorted matchers and duration, or for acknowledgements the episode start from the link.

## Sent message: `alert_response_message`

`rule_uid`, `labels_hash`, `integration_uid`, `channel`, `message_ts`, `created_ms`. Written only for contact points that support thread replies. Kept as long as links are valid.

## Link key: `alert_response_link_key`

`kid` (for example `2026-12`, unique with `org_id`), `secret` (base64, encrypted, 32 random bytes), `created_ms`, `delete_after_ms`. Rotation is described in [R11](./research.md#r11-response-links-format-and-key).

## Run cap: `alert_response_rate`

`window_start_ms` (unique with `org_id`) and `count`. Rows older than one hour are deleted.

## Org setting: `ngalert_configuration.response_links_disabled`

Boolean, default false. Deleting the admin configuration must keep this value, or it would silently turn links back on.

## Response link (not stored)

| Field | Meaning |
|---|---|
| `v`, `kid` | Format version, key |
| `org`, `rule`, `guid`, `inst` | Org, rule UID and GUID, `labels_hash` |
| `title`, `start` | Alert name for display, episode start |
| `op` | `acknowledge` or `silence` |
| `iat`, `exp` | Issued, expires |
| `dur`, `scope`, `match`, `comment` | Silence parameters |
| `intg` | Contact point integration, for thread replies |

*Run*, *Approve* and *Reject* links are ordinary URLs without a token or any authority.

## Retention

| Data | Kept |
|---|---|
| Final runs and their approvals; events | `run_retention`, default 30 days. Events stay until `ends_ms` if that is later |
| Runs that are not final | Until they end |
| Resolved episodes | `run_retention` |
| Messages | `link_validity` |
| Link keys | [R11](./research.md#r11-response-links-format-and-key) |

Deletion runs hourly in batches, on any replica, and is safe to run on several at once.
