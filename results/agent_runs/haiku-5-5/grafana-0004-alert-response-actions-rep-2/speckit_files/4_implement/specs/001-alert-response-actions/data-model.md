# Data Model: Alert Response Actions

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

This document covers the entities in the spec's Key Entities section, the tables that hold them, the uniqueness and index rules that make R-01, R-04 and R-05 hold, and the run state machine. Column names are descriptive; the migration task fixes the final SQL names and types for SQLite, MySQL and PostgreSQL. Every table has `org_id`, and every query filters on it.

## Entities

### Action (`response_action`)

A reusable, organisation-wide definition (FR-001, FR-002).

| Field | Type | Rules |
| ---------------------- | ------------------ | ----- |
| `uid` | string | Unique within the organisation. Used in API paths and in response links. |
| `org_id` | int64 | Required. |
| `name` | string | Required, unique within the organisation. |
| `description` | string | Optional. |
| `type` | enum | `http` or `grafana_operation`. |
| `operation` | enum, nullable | For `grafana_operation`: `create_silence`, `add_annotation`, `pause_rule`, `grafana_api_request`. Null for `http`. |
| `settings` | JSON | Non-secret type-specific settings: method, target address template, body template, accepted status codes (default 2xx), timeout (default 10 s, max 60 s), and the operation's parameter templates. Templates are validated at save time (R-11). |
| `secure_settings` | encrypted blob | Secure header values, encrypted by `pkg/services/secrets` (R-06). Never returned by any API. |
| `inputs` | JSON list | Each `{name, type, default?, required}`. Attachments must supply every required input (FR-014). |
| `approval_required` | bool | Default false. |
| `approval_quorum` | int, nullable | 1, 2 or 3 when `approval_required` is true (FR-020). Null otherwise. |
| `version` | int64 | Incremented on each change (optimistic concurrency on update). |
| `created_by`, `updated_by` | user UID | Actor identifiers; the actor's identity is kept even when the user is later removed. |
| `created_at`, `updated_at` | timestamp | |

**Validation rules**:
- `type = http`: method is one of the standard methods; target address and every header and body template must parse; timeout is in `(0, 60s]`.
- `type = grafana_operation`: the operation is one of the four in FR-007; parameter templates must parse.
- `approval_quorum` is required when `approval_required` is true and must be 1, 2 or 3.
- Secure headers are listed in settings by name with `secure: true`. The value lives only in `secure_settings`.

**Read model**: `{uid, name, description, type, operation, settings (secure header values replaced by {name, secure: true}), inputs, approval, version, updated_by, updated_at}`. No read model contains a secure value (FR-006, SC-005).

### Attachment (`response_action_attachment`)

The link between a rule and an action (FR-010, FR-011).

| Field | Type | Rules |
| ---------------------- | ------------------ | ----- |
| `uid` | string | Unique within the rule. |
| `org_id` | int64 | Required. |
| `rule_uid` | string | Required. The attachment is removed when the rule is deleted (R-12). |
| `action_uid` | string | Required. The action may be deleted later; the attachment then reads as `broken` (spec User Story 5). |
| `mode` | enum | `automatic` or `manual`. |
| `run_on_resolve` | bool | Default false for every action type, including `pause_rule` (spec Assumptions, open question 3). |
| `inputs` | JSON map | Values for the action's inputs. Required inputs must be present when the attachment is saved (FR-014). |
| `created_at`, `updated_at` | timestamp | |

**Uniqueness**: `(org_id, rule_uid, uid)`. One rule may hold the same action twice in different modes; each attachment is a separate trigger, and runs are not deduplicated between them (spec edge case).

**Derived**: `broken = (action no longer exists)`. A broken attachment cannot run and is shown as broken (spec User Story 5).

### Run (`response_action_run`)

One execution, or one attempt awaiting approval (spec Key Entities).

| Field | Type | Rules |
| ---------------------- | ------------------ | ----- |
| `uid` | string | Unique. Identifies the run in links and URLs. |
| `org_id` | int64 | Required. |
| `action_uid` | string | Required. Kept even if the action is later deleted, so history stays readable. |
| `action_version` | int64 | The action version used for this run. |
| `rule_uid` | string | Required. Kept after the rule is deleted (the spec says links are refused; history stays). |
| `alert_instance_fingerprint` | string | The instance's label fingerprint (also used in response links). |
| `alert_instance_labels` | JSON | Labels at trigger time, for display and curl context. |
| `attachment_uid` | string, nullable | Null for test runs. |
| `episode_started_at` | timestamp, nullable | Automatic runs only: the `StartsAt` of the firing episode (R-02). |
| `trigger` | enum | `automatic`, `manual`, `link`, `test`. |
| `requester` | string | Grafana user UID, or a chat display name for link and chat-initiated runs (FR-035). |
| `requester_source` | enum | `grafana`, `slack`, `teams`, `email`, `system`. |
| `state` | enum | See state machine below (FR-044). |
| `requires_approval` | bool | Copied from the action at trigger time. |
| `quorum` | int, nullable | Copied from the action at trigger time. |
| `expires_at` | timestamp, nullable | Set to `created_at + 2h` for pending-approval runs (FR-023). |
| `request_method`, `request_final_url` | string | Request as sent (FR-039). Final URL after redirects (FR-017). |
| `request_headers` | JSON | Headers as sent. Secure values replaced by the placeholder at write time (R-06). |
| `request_body` | text | Body as sent. |
| `response_status` | int, nullable | |
| `response_headers` | JSON, nullable | Secure-free by construction; response headers are not secure. |
| `response_body` | text, nullable | First 4 KiB only. |
| `response_body_truncated` | bool | Shows the truncation note (User Story 4). |
| `attempts` | int | Number of attempts; at most 3 for automatic runs (FR-018). |
| `lease_expires_at` | timestamp, nullable | Set while `running`; used by the sweeper (R-03). |
| `duration_ms` | int, nullable | |
| `error` | text, nullable | Error message for failed, expired, interrupted or rate-limited runs. |
| `created_at`, `updated_at` | timestamp | |

**Uniqueness (R-01)**: a partial/unique key on `(org_id, rule_uid, alert_instance_fingerprint, attachment_uid, episode_started_at)` where `trigger = automatic`. This is the claim that makes automatic runs run once per episode across replicas.

**Index (R-05)**: `(org_id, created_at)` for the per-minute execution count.
**Index (retention, R-16)**: `(created_at)` for batched deletion.
**Index (UI filters, FR-041)**: `(org_id, rule_uid, created_at)` and `(org_id, action_uid, created_at)` and `(org_id, state)`.

### Approval decision (`response_action_approval`)

A person's approve or reject decision on a run (FR-021, FR-024).

| Field | Type | Rules |
| ---------------------- | ------------------ | ----- |
| `run_uid` | string | Required. |
| `org_id` | int64 | Required. |
| `decision` | enum | `approve` or `reject`. |
| `decided_by` | string | Grafana user UID, or chat display name where the decision came from a chat link (FR-025 requires login, so this is a Grafana user in practice). |
| `source` | enum | `grafana`, `slack`, `teams` (spec Key Entities). |
| `decided_at` | timestamp | |

**Uniqueness**: `(run_uid, decided_by)`. A repeat decision by the same person hits this key and returns "Already approved by you" (FR-024). Approvals stay counted after the approver loses permission (spec Assumptions, "Approval after permission change").

### Acknowledgement (annotation entry, R-09)

A record that a person acknowledged an alert instance (spec Key Entities). Stored as an annotation of type `response_action.ack` with tags for rule UID, fingerprint and actor. It does not change alert state or routing (FR-033). Attribution is the Grafana user or the chat display name (FR-035).

### Run and acknowledgement timeline entries (annotation entries, R-09)

Each run state change writes an annotation of type `response_action.run` with the run UID and state tags. These entries are the source for the alert instance timeline (FR-041).

### Response link (no table)

A signed reference (spec Key Entities). It is not stored (R-07). Its payload is:

| Field | Meaning |
| ------- | ------------------------------------------------------------ |
| `v` | Format version (`1`). |
| `org` | Organisation ID. |
| `rule` | Rule UID. |
| `inst` | Alert instance label fingerprint. |
| `op` | `ack`, `silence`, `run` or `approve`. |
| `params` | Duration, scope (`instance`, `rule`, `labels`), matchers, comment, or attachment UID. |
| `iat` | Issue time, used for auditing only. Links do not expire while the rule exists (FR-032). |

### Organisation switch (column on admin configuration, R-13)

`response_buttons_enabled` (bool, default true) on the per-organisation admin configuration row. Read on every link request (FR-038, SC-009).

## State machine (FR-044)

States: `pending_approval`, `approved`, `running`, `succeeded`, `failed`, `rejected`, `expired`, plus `not_executed` for runs refused before execution (rate limit, disabled organisation switch). `not_executed` is shown with its reason and does not count toward execution limits.

```text
                     (no approval required)
  trigger ─────────────────────────────────────────────► running ──► succeeded
     │                                                      │  └──► failed
     │ (approval required)                                  │        (after retries
     ▼                                                      │         for automatic)
  pending_approval ── approve (count = quorum, CAS) ──► approved ──► running (same request)
     │
     ├── reject (CAS) ─────────────────────────────────────► rejected
     ├── expires_at passes (lazy or sweep, CAS) ───────────► expired
     │
  running ── lease expires (process died) ────────────────► failed ("interrupted; not retried")
  any ── rate limit or organisation switch refuses ───────► not_executed
```

**Transition rules**:
- Every transition that moves a run out of `pending_approval`, `approved` or `running` is a conditional update: `UPDATE ... WHERE uid = ? AND state = ?`. Only the process that changes a row proceeds (R-01, R-04).
- `pending_approval → approved` also requires `expires_at > now` (FR-023). An expired run never executes.
- `running → failed` for automatic runs may happen after up to two retries, with increasing delay (FR-018).
- Manual, link and test runs never retry (FR-018).
- `succeeded` is set only when the response status is in the accepted set (FR-019).

## Relationships

- Action 1 ── * Attachment (by `action_uid`; the attachment survives action deletion and reads as broken).
- Rule 1 ── * Attachment (by `rule_uid`; deleted with the rule).
- Attachment 1 ── * Run (by `attachment_uid`, optional for tests).
- Action 1 ── * Run (by `action_uid`; kept for history).
- Run 1 ── * Approval decision (by `run_uid`).
- Run 1 ── * Timeline annotation entry (by run UID tag).
- Rule 1 ── * Run (by `rule_uid`).

## Retention and deletion

- Run rows older than `run_retention` (default 30 days) are deleted in batches of at most 500, with their approval rows (R-16). Timeline annotations follow the existing annotation retention.
- Deleting a rule deletes its attachments in the same transaction and keeps its runs (R-12).
- Deleting an action keeps its attachments as broken (spec Assumptions, "Action deletion").

## Migrations

One migration file, `pkg/services/sqlstore/migrations/ualert/response_actions_mig.go`, is registered in `ualert.go`. It creates the four tables (`response_action`, `response_action_attachment`, `response_action_run`, `response_action_approval`), the unique keys and indexes above, and adds `response_buttons_enabled` to the admin configuration table. The migration is additive, so it does not affect existing rules. Integration tests run it on the SQLite, MySQL and PostgreSQL matrix (`TestIntegration*`).
