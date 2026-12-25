# Data Model: Change Events

Tables follow sqlstore migration conventions (`pkg/services/sqlstore/migrations/changeevents_mig.go`); all must work on SQLite, MySQL and Postgres. Secrets columns hold `secrets.Service` ciphertext.

## change_source
| Field | Type | Notes |
|---|---|---|
| id | bigint PK | |
| uid | varchar(40) unique | public identifier in the delivery address |
| org_id | bigint idx | owner org (not user) |
| name | varchar(190) | unique per (org_id, name) among non-deleted rows |
| type | enum github/gitlab/argocd/generic | determines UI instructions and enrichment provider |
| accepted_formats | json/text | subset of the four formats; Argo CD requires explicit opt-in (FR-009) |
| default_labels | json | map string→string; keys starting `change_` rejected |
| linked_dashboards | json | dashboard/folder UIDs (display only) |
| secret_current / secret_previous | blob (encrypted) | previous cleared on revoke/expiry |
| previous_expires_at | timestamp null | default now+24 h at rotation |
| argocd_token_hash | varchar(64) idx | SHA-256 of address token for lookup |
| argocd_token_enc | blob (encrypted) | shown only to `change.sources:read` |
| enrichment_token_enc | blob null (encrypted) | write-only |
| allowed_enrichment_hosts | json | entries `scheme://host[:port]`; github.com/gitlab.com implicit |
| quiet_enabled | bool default false | |
| quiet_window_seconds | int | 60..7200, default 900 |
| target_org_ids | json | validated at write time (FR-032) |
| state | enum active/disabled/deleted | |
| provisioned | bool | file-managed, read-only |
| created_by, updated_by | varchar | acting user (audit) |
| created, updated, deleted_at | timestamp | |

Validation: name 1–190 chars, unique per org; window ≤ 7200 s; label keys match `[A-Za-z_][A-Za-z0-9_]*`, values ≤ 256 chars; org count within a configurable cap; per-org source quota (0 = unlimited).

State transitions: `active ⇄ disabled`; `active|disabled → deleted`; `deleted → active` (restore, name must be unique, else rename) or purge (row, secrets, deliveries, windows destroyed after retention).

## change_delivery
| Field | Type | Notes |
|---|---|---|
| id | bigint PK | event id returned to sender is derived from uid |
| delivery_uid | varchar(40) unique | |
| source_id | bigint idx | |
| org_id | bigint | |
| format | enum | detected & authenticated format |
| dedup_key | varchar(64) | unique with source_id (FR-017) |
| status | enum pending/processing/done/failed/held/discarded | |
| received_at | timestamp idx | |
| lease_until | timestamp null | worker claim |
| attempts | int | bounded retries |
| headers | json (allow-listed subset, credentials stripped) | |
| body | blob | exact received bytes; readable only with `change.sources:read` |
| result | json | per-target outcomes, skip reasons (e.g. quiet skipped: no service) |

Indexes: (status, received_at), (source_id, status). Rows `done` are pruned after the annotation retention horizon.

## Change Event (annotation, not a table)
Stored in `annotation` with `org_id` = target org, dashboard = none.
- `text`: message; `epoch`: event time (fallback received time).
- tags: `change`, `change_kind:<kind>`, `change_source:<source uid>`, `service:<v>`, `env:<v>` (sanitised values).
- `data` JSON: `{ eventId, deliveryUid, kind, deploymentId, author, labels, links[], commits[{sha,url}], enrichment{commits[{sha,title,author,additions,deletions,pr{number,title,url}}], failure{status,reason}|skipped{reason}}, quiet{skipped?,windowId?} }`.
- Kinds: deploy.started, deploy.finished, deploy.failed, rollback, config.change, flag.change, custom.
- Reader DTO omits raw delivery and non-public enrichment detail unless caller holds `change.sources:read`.

## change_deploy_window
| Field | Type | Notes |
|---|---|---|
| id | bigint PK | |
| source_id, org_id, deployment_id | | unique (source_id, org_id, deployment_id) |
| silence_id | varchar | Alertmanager silence id in org |
| started_at, ends_at | timestamp | extension capped at started_at + 12 h |
| event_uid | varchar | link in silence comment |

Transitions: created on `deploy.started` → extended on repeat started → closed on finished/failed, source disable/delete, or end time (reaper).

## Enrichment Result (cache + embedded in event data)
Cache key `changeevents:enrich:<host>:<repo>:<sha>`, TTL 24 h; value = commit summary or failure `{status:int, reason: fixed vocabulary}`.

## Instance settings (not stored)
See research R16.
