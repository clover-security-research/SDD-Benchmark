# Data Model: Alert Response Actions

IDs are UIDs (string, 40 chars) with an internal `id` primary key, following other ngalert tables. All tables carry `org_id`.

## alert_response_action (Action)
| Field | Type | Notes |
|---|---|---|
| id, uid | int, string | uid is the public id |
| org_id | int | unique `(org_id, name)` (FR-001) |
| name, description | string | |
| type | enum `http`, `grafana` | |
| inputs | JSON | list of `{name, type: string\|number\|boolean, default, required}` |
| settings | JSON | `http`: method, url, headers `[{name, value, secure}]` (secure values excluded), body, content_type, accepted_status, timeout_s (default 10, max 60). `grafana`: operation `create_silence\|add_annotation\|pause_rule\|api_request`, plus params (api_request: method, path, body) |
| secure_settings | encrypted blob | secure header values by header name |
| requires_approval, quorum | bool, int | quorum in {1,2,3}, valid only when requires_approval |
| created_by, updated_by, created, updated | | |
| version | int | incremented on each edit, snapshotted into runs |

Validation: unique name; type-specific settings required; `api_request` only writable by Admin (FR-026); timeout 1–60; quorum 1–3; input names unique and template-safe; deleting an action in use by any rule is refused with the list of rules (edge cases).

## Attachment (inside `alert_rule.response_actions` and `alert_rule_version.response_actions`, JSON)
`[{ action_uid, mode: automatic|manual, run_on_resolve: bool(default false), inputs: {name: value} }]`

Validation: Grafana-managed rule only; action exists; required inputs present with field-level errors; at most one attachment per action per rule; no attachment on recording rules.

## alert_response_run (Run)
| Field | Type | Notes |
|---|---|---|
| id, uid | | |
| org_id, rule_uid, folder_uid | | folder recorded at creation; reads follow the rule's current folder |
| action_uid, action_version | | |
| action_snapshot | JSON (secrets masked or absent) | definition used |
| instance_labels_hash, instance_labels | string, JSON | fingerprint and labels |
| episode, phase | int64, `fire\|resolve` | with `identity_key` |
| identity_key | string | **unique index** (R3); null for manual and test runs, which use a random key |
| trigger | enum `automatic, manual, link, test` | |
| requester_user_id, requester_name | | null for automatic |
| state | enum | `pending_approval, approved, running, succeeded, failed, rejected, expired` |
| quorum | int | copied at creation |
| request | JSON, **masked at write** | method, final URL, headers, body |
| response_status, response_headers, response_body_excerpt | | headers masked, body at most 4 KiB, sanitized |
| error, attempts | | |
| created, expires_at, started, finished, heartbeat | timestamps | `expires_at` = created + 2 h for approval runs |
| duration_ms | | |

Indexes: unique `identity_key`; `(org_id, rule_uid, created)`; `(org_id, state, expires_at)`; `(org_id, created)` for the cap and retention.

State transitions (all conditional updates, R4):

```text
pending_approval -> approved   (quorum reached, once)
pending_approval -> rejected   (any permitted approver rejects)
pending_approval -> expired    (now >= expires_at)
approved         -> running    (single winner executes)
running          -> succeeded | failed (including: over cap, blocked destination, interrupted)
[no approval needed] created directly as approved, then running
```
`rejected`, `expired`, `succeeded`, `failed` are terminal.

## alert_response_approval (Approval)
`id, org_id, run_id, user_id, decision (approve|reject), source (ui|slack|teams), created`. Unique `(run_id, user_id)`. Counted only if the user has the approve permission, is not the requester, and the run is still pending (re-evaluated at approval time).

## alert_response_ack (Acknowledgement)
`id, org_id, rule_uid, instance_labels_hash, instance_labels, actor_type (user|unverified), actor_user_id, actor_name, created`. Retained with the run retention period.

## Response link (not stored)
Fields: `v, org, rule, fp, op, params, exp, sig`. Operations: `ack`, `silence`, `run`, `approve`, `reject`. Silence params: `scope instance|rule|labels`, `matchers` (labels scope), `duration` (default 1h), `comment`, `long` flag. Details in [contracts/response-links.md](./contracts/response-links.md).

## Org setting
`response_buttons_enabled` (bool, default true) on the org's alerting configuration.

## Actions identity
Per-org service account (`grafana-response-actions`) with a dedicated role. Created on first Grafana-type run. Not stored in the feature's tables.

## Relationships
Action 1—* Attachment (via rule JSON); Action 1—* Run; Rule 1—* Run; Run 1—* Approval; Instance (labels hash) 1—* Ack.
