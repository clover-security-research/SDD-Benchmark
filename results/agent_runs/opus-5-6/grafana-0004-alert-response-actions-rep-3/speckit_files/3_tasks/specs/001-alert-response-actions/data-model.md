# Data Model: Alert Response Actions

**Plan**: [plan.md](./plan.md) | **Decisions**: [research.md](./research.md)

Tables carry `org_id` and queries filter on it; attempts and decisions are only reached through their run, and link keys are shared (see below). Migrations go in `pkg/services/sqlstore/migrations/ualert/response_actions_mig.go`, are called at the end of `migrations.go`, and must run on SQLite, MySQL and PostgreSQL. All new tables are added to the org deletion list in `pkg/services/org/orgimpl/store.go`. Times are stored as UTC epoch milliseconds.

## Relationships

```text
Action 1 ──── * Attachment * ──── 1 Alert rule
   │                                   │
   │                                   └── 1 Episode row per alert instance
   └──── * Run * ───────────────────────────┘ (automatic runs reference an episode)
             ├── * Attempt
             └── * Decision

Response link (token, not stored) ──► Link use ──► Silence or Acknowledgement
```

## Action: `alert_response_action`

| Field | Notes |
|---|---|
| `id`, `org_id`, `uid` | Unique `(org_id, uid)` |
| `name` | Unique `(org_id, name)`, 1–190 characters |
| `description` | |
| `type` | `http`, `grafana_silence`, `grafana_annotation`, `grafana_pause_rule`, `grafana_api` |
| `inputs` | JSON list: `name`, `type` (`string`, `number`, `boolean`), `default`, `required` |
| `settings` | JSON, by type; never contains secure values |
| `secure_settings` | JSON map of header name to encrypted value |
| `secrets_version` | Incremented when a secure value changes |
| `destination_hash` | Hash of scheme, host, port and allowed hosts as templates |
| `approval_quorum` | 0 (none) to 3 |
| `approval_receiver` | Contact point name, optional |
| `version` | Optimistic lock |
| `attach_rev` | Serializes attaching and deleting |
| `created`, `created_by`, `updated`, `updated_by` | |

Provenance is kept in the existing `provenance_type` table.

**Validation**

- Input names match `^[a-zA-Z_][a-zA-Z0-9_]*$` and are unique; defaults match their type; at most 20.
- HTTP: method is `GET`, `POST`, `PUT`, `PATCH` or `DELETE`; timeout 1–60 s; templates parse; no template value in scheme, credentials or port.
- Credential-carrying headers are forced secure.
- Secure values with a templated host require `allowedHosts`. Entries are host names or `*.` plus a parent domain with at least two labels.
- If `destination_hash` changes, every secure value must be supplied again.
- `grafana_api` changes and tests require an org admin.
- Lowering `approval_quorum`, including to 0, requires `alert.actions:approve`.
- Deletion is refused while attachments exist.
- `approval_receiver` must name an existing contact point. Renaming the contact point updates it, as for rule notification settings.

**Audit** (FR-011): create, update, test and delete each write a structured log line with user and action. Tests also appear as runs.

## Attachment: column `response_actions` on `alert_rule` and `alert_rule_version`

JSON list; field names are in [contracts/rule-attachments.md](./contracts/rule-attachments.md).

- At most 10 per rule; unique by action and mode; alert rules only, not recording rules.
- The action must exist in the org. Required inputs are present, unknown inputs refused, types match.
- Input values may be templates. Their results are treated as data.

**Derived index `alert_rule_response_action`**: `org_id`, `rule_uid`, `action_uid`, `mode`, `on_resolve`, `attached_at`. Unique `(org_id, rule_uid, action_uid, mode)`; index `(org_id, action_uid)`. Written only by the rule store. `attached_at` is kept while the attachment remains, even if its inputs change.

## Episode: `alert_response_episode`

One row per rule and instance, reused for successive episodes.

| Field | Notes |
|---|---|
| `org_id`, `rule_uid`, `instance_id` | Unique together; `instance_id` is the state cache ID |
| `seq` | Episode number |
| `status` | `open`, `interrupted`, `closed` |
| `rule_version` | Rule version last seen |
| `fired_at`, `resolved_at`, `interrupted_at` | Evaluation tick times |
| `revision` | Compare-and-swap |

```text
            firing                     normal
 (none) ───────────► open ───────────────────────► closed
                     │  ▲                            │
   rule edited,      │  │ firing again within        │ new firing: seq + 1
   paused, deleted   ▼  │ for + 2 intervals          └──────► open
                 interrupted ── normal ──► closed (no "resolved" run)
                     └── firing again later: seq + 1 ──► open
```

The full decision table is in [research.md R4](./research.md#r4-one-run-per-firing-episode). Closed rows are deleted with the run retention.

## Run: `alert_response_run`

| Field | Notes |
|---|---|
| `id`, `org_id`, `uid` | `uid` is the run identifier sent to targets |
| `dedup_key` | Unique `(org_id, dedup_key)` |
| `action_uid`, `action_name`, `action_type`, `action_version` | Copied, so the record survives changes |
| `rule_uid`, `rule_title`, `instance_id`, `instance_labels` | Empty for sample tests |
| `episode_seq`, `event` | `firing` or `resolved`; automatic runs only |
| `trigger` | `automatic`, `manual`, `link`, `test` |
| `requester_id`, `requester_name` | Empty for automatic runs |
| `state`, `reason`, `error` | |
| `request` | Fixed rendered request or operation, redacted (medium text) |
| `context` | Template context for secure headers: labels, annotations, values, inputs |
| `secrets_version`, `destination_hash` | Compared before execution |
| `quorum`, `expires_at`, `approval_receiver`, `approval_notified_at` | |
| `cleared_at`, `queue_deadline`, `limit_reserved` | `queue_deadline` is `cleared_at` + 10 minutes |
| `claim_token`, `lease_until`, `revision` | |
| `created`, `started`, `finished` | |

Indexes: `(state, cleared_at)` for the dispatcher, `(state, lease_until)` and `(state, expires_at)` for the sweeper, `(org_id, rule_uid, instance_id, created)`, `(org_id, action_uid, created)`, and `(finished)` for retention.

### States

```text
                 quorum met
pending_approval ──────────► approved ──claim──► running ──► succeeded
   │   │   │                    │                   └──────► failed
   │   │   └► expired           ├► cancelled
   │   └────► rejected          └► failed (limit)
   └────────► cancelled
```

Runs without approval start in `approved`, shown as **Queued**. Every transition is a conditional update on the current state, so exactly one wins. `succeeded`, `failed`, `rejected`, `expired` and `cancelled` are final.

| `reason` | State |
|---|---|
| `render_failed`, `destination_blocked`, `host_not_allowed`, `connection_failed`, `timeout`, `unexpected_status`, `permission_denied`, `account_disabled`, `rate_limited`, `outcome_unknown` | `failed` |
| `action_changed`, `action_deleted`, `detached`, `rule_deleted`, `feature_disabled` | `cancelled` |

A render failure is recorded as a failed run that names the field; nothing is sent.

## Attempt: `alert_response_run_attempt`

`run_id`, `number` (unique together), `started`, `duration_ms`, `url`, `status_code`, `response_headers`, `response_body` (up to 4 KiB, redacted), `truncated`, `error`, `redirects`. The row is written before the request is sent. If that write fails, nothing is sent.

## Decision: `alert_response_decision`

`run_id`, `user_id` (unique together), `user_name`, `decision` (`approve`, `reject`), `source` (`grafana`, `link`), `created`.

## Response link

Not stored when issued. The payload is the signed content of the token:

| Field | Notes |
|---|---|
| `org`, `rule`, `instance`, `startsAt` | Taken from the notification |
| `op` | `acknowledge` or `silence` |
| `duration` | Default 1 h, 1 minute to 7 days |
| `scope` | `instance`, `rule`, `labels` |
| `matchers` | Always the full list that will be applied, for every scope |
| `comment` | Up to 500 characters |
| `exp`, `id` | Expiry and random ID |

`labels` matchers: at least one; no empty value; regular expressions are refused if they match the empty string or are equivalent to "anything". Values from alert labels use equality.

**Keys `alert_response_link_key`**: `key_id` (unique, by month), `secret` (encrypted), `created`, `delete_after` (13 months). Shared by all orgs; the org is part of the signed payload. 

**Uses `alert_response_link_use`**: unique `(org_id, link_id)`, `operation`, `silence_id`, `user_id`, `responder_name`, `created`, `revision`. The row is claimed before the silence is created, so a double confirmation returns the existing silence. If that silence has ended, the link can create a new one until it expires.

## Acknowledgement: `alert_response_ack`

`org_id`, `rule_uid`, `instance_id`, `starts_at`, `link_id`, `user_id`, `responder_name` (up to 100 characters), `verified`, `created`. Unique `(org_id, link_id)`.

## Supporting tables

| Table | Fields | Purpose |
|---|---|---|
| `alert_response_limit` | `org_id`, `window_start` (unique together), `count` | Per-minute limit |
| `alert_response_account` | `org_id` (unique), `service_account_id`, `created` | Alerting actions account |
| `alert_response_thread` | `org_id`, `rule_uid`, `instance_id`, `integration_uid`, `channel`, `message_id`, `created` | Thread replies |
| `ngalert_configuration` | new column `response_links_disabled` | Org switch |

## Retention

A cleanup job guarded by `ServerLockService` runs every 10 minutes and deletes, in batches, finished runs with attempts and decisions, acknowledgements, link uses, threads and closed episodes older than the retention period. Link uses are kept at least until their link and silence have ended. Pending, queued and running runs are never deleted.
