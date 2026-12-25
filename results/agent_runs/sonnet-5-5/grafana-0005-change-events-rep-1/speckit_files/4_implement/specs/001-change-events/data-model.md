# Data Model: Change Events

## ChangeSource (table `change_source`)

| Field | Type | Notes |
|---|---|---|
| id | int PK | internal |
| org_id | int | owning org (not creator) |
| uid | string(40) | short public identifier, unique globally |
| name | string(190) | unique per org among non-deleted rows (FR-001) |
| type | enum | `github`, `gitlab`, `argocd`, `generic` |
| enabled_formats | JSON []enum | defaults to `[type]`; admin may add others (FR-005/006) |
| default_labels | JSON map | overlaid by delivery labels (FR-014) |
| linked_dashboards / linked_folders | JSON []uid | only controls auto-enabling the annotation (FR-004a) |
| signing_secret_enc | blob | encrypted current secret |
| prev_signing_secret_enc, prev_secret_expires_at | blob, int | 24 h overlap, nullable; cleared by revoke |
| argocd_token_enc | blob | independent high-entropy URL token (FR-008) |
| enrichment_token_enc | blob | write-only after set |
| allowed_hosts | JSON []{host, allowHttp} | enrichment allow-list (FR-029) |
| quiet_enabled, quiet_window_seconds | bool, int | default off / 900; 60–7200 |
| also_post_to | JSON []orgId | authorized at config time (FR-027) |
| state | enum | `active`, `disabled`, `deleted` |
| deleted_at | int null | for retention purge |
| version, created, updated, created_by, updated_by | | optimistic concurrency + audit |

Indexes: unique `(org_id, name)` where not deleted (enforced in service + partial-unique emulation via `deleted_at` in key), unique `uid`.

Validation: name non-empty ≤190; labels keys match Prometheus label rules, no `change_*` keys from users; quiet window ≤ 2 h; also_post_to orgs exist and pass FR-027; per-org source cap.

State transitions: `active ⇄ disabled`; `active|disabled → deleted`; `deleted → active` (restore, within retention, revalidates target orgs); `deleted → purged` after retention (hard delete of source, windows, raw rows).

## ChangeEvent (stored as annotation row)

Annotation fields: `org_id`, `epoch`/`epoch_end` = event time, `text` = message, `tags` = `change`, `kind:<kind>`, `service:<v>`, `env:<v>`, `source:<uid>`, `dashboard_uid` empty.

`data` JSON (readable by any annotation reader): `eventId`, `kind`, `deploymentId`, `sourceUid`, `sourceName`, `labels`, `links[]`, `commits[]` (`sha`, `repoUrl`), `enrichment` (`title`, `prNumber`, `prTitle`, `author`, `additions`, `deletions`, or `failure{statusClass, category}` / `skipped{reason}`), `receivedAt`, `silenceNote` (why no silence).

Kinds: `deploy.started`, `deploy.finished`, `deploy.failed`, `rollback`, `config.change`, `flag.change`, `custom`.

## ChangeEventRaw (table `change_event_raw`)

`org_id`, `annotation_id` (PK together), `body` (blob, exactly as received), `content_type`, `created`. Returned only to holders of `changesources:read` in the owning org (FR-025). Removed with the event by cleanup.

## DeployWindow (table `change_deploy_window`)

| Field | Notes |
|---|---|
| org_id, source_uid, deployment_id | unique key |
| silence_id | alerting silence ID in that org |
| started_at, ends_at, hard_cap_at | `hard_cap_at = started_at + 24h` (FR-033) |
| state | `open`, `closed`, `expired` |

Transitions: `open --finished/failed--> closed`; `open --started--> open (ends_at=min(now+window, hard_cap_at))`; `open --ends_at/hard cap--> expired`; source disabled/deleted → `closed`.

## Delivery (transient)

Not persisted. Normalised into `[]ChangeEventDraft` (one per target org) with `eventId`, detected `format`, `kind`, time, message, deploymentId, labels, links, commits, raw body.

## EnrichmentResult

Cache value keyed `(host, repo, sha)` for 24 h: success payload or sanitised failure; failures cached for a short period (60 s) to avoid hammering.
