# Data Model: Alert Response Actions

All tables are org-scoped (`org_id`) and are created by migrations in `pkg/services/sqlstore/migrations/ualert/response_actions.go`.

## response_action (Action)
| Field | Notes |
|---|---|
| id, org_id, uid | uid unique per org; name unique per org |
| name, description | required |
| type | `http` \| `grafana` |
| inputs | JSON list of {name, type(string/number/bool), default, required} |
| settings | JSON. http: method, url, headers[{name,value,secure}], body, accepted_codes, timeout_s (default 10, 1–60), capture_body. grafana: operation (`create_silence`/`add_annotation`/`pause_rule`/`api_request`) plus operation params (api_request: method, path, body template) |
| secure_headers | encrypted blob (`secrets.Service`), keyed by header name |
| requires_approval, quorum | quorum 1–3 |
| shareable | bool, grafana actions only (FR-029) |
| version | incremented on destination/operation changes (FR-021) |
| created_by, created, updated_by, updated | |

Validation: templates parsed at save (unknown fields and syntax errors rejected); url must be a template that resolves under the destination policy; header names are unique; required inputs have no empty names.

## Rule attachment (JSON `response_actions` column on `alert_rule`)
`[{action_uid, mode: automatic|manual, on_resolve: bool, inputs: {name: value}}]`. Validation: the action exists in the org, required inputs are present, the rule is Grafana-managed, and attaching a Grafana action requires the equivalent permission or `shareable`.

## response_action_run (Run)
| Field | Notes |
|---|---|
| id/uid, org_id | |
| action_uid, action_version, rule_uid, instance_fingerprint, instance_labels | |
| trigger | `automatic` \| `manual` \| `link` \| `test` |
| kind | `fire` \| `resolve` |
| dedupe_key | UNIQUE (automatic runs only) |
| requester_id, requester_name, requester_verified | null for automatic |
| state | see below |
| snapshot | JSON definition (no secrets) + inputs |
| request | JSON method, final URL, headers (redacted), body |
| response | JSON status, headers, body (first 4 KiB), truncated flag |
| error, attempts, duration_ms | |
| lease_owner, lease_expires | executor claim |
| expires_at | pending approval expiry (created + 2 h) |
| created, started, finished | index on (org_id, rule_uid, created) and on `created` for retention |

State machine:
```
queued ──claim──▶ running ──▶ succeeded | failed
queued/running ──rule paused/deleted/detached──▶ skipped
pending_approval ──quorum──▶ queued ──▶ running …
pending_approval ──reject──▶ rejected
pending_approval ──2h──▶ expired
pending_approval ──action edited──▶ invalidated
(failed with retryable error and attempts<3) ──backoff──▶ queued
```
Rows move only through conditional `UPDATE … WHERE state=<expected>`.

## response_action_approval (Approval)
`id, org_id, run_id, user_id, user_name, decision (approve|reject), source (ui|slack|teams|email), created`; UNIQUE(run_id, user_id). Rules: approver needs `alert.actions:approve`, must not be the run's requester, and counts only while the run is `pending_approval`.

## response_action_ack (Acknowledgement)
`id, org_id, rule_uid, instance_fingerprint, episode_start, actor_user_id (nullable), actor_name, verified, source_ip, created`. Shown on the instance timeline.

## Response link (not persisted)
Signed payload (see [contracts/response-links-and-payloads.md](./contracts/response-links-and-payloads.md)). Use events are audited into `response_action_ack` or the silence record's comment/created-by, and counted in metrics.

## Actions service identity
A per-org service account (`grafana-response-actions`) created lazily. Its id is cached in memory and found by login on restart, so no extra table is needed.

## Settings (`[unified_alerting.response_actions]`)
`enabled`, `run_history_retention` (30d), `max_runs_per_minute` (60), `link_expiry` (7d), `max_unauthenticated_silence_duration` (24h), `destination_allow`, `destination_deny`, `worker_count`, `pending_expiry` (2h). The org-level `response_buttons_enabled` flag is stored in the org's alerting admin configuration.
