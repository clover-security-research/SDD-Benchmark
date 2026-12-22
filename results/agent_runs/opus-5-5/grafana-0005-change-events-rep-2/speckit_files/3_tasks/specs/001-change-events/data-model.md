# Data Model: Change Events

**Feature**: `001-change-events` | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

All new tables are created in `pkg/services/sqlstore/migrations/change_events_mig.go` using the
`migrator` DSL (works on SQLite, MySQL, Postgres). Times are stored as `DB_DateTime` (UTC) unless noted.
Go models live in `pkg/services/changeevents/models.go`.

## Entity overview

```text
change_source (1) ──< change_source_target (n)          owning org + "Also post to" orgs
change_source (1) ──< change_delivery (n)                recent attempts (accepted/ignored/rejected)
change_delivery (1) ──< change_event_job (n)             one per target org (+ enrichment jobs)
change_delivery (1) ──< change_event (n)                 one per target org ──1:1── annotation (existing)
change_source (1) ──< change_deploy_window (n)           per (org, deployment_id)
change_source (1) ──< change_delivery_dedup (n)          replay protection
change_enrichment_cache                                  shared, keyed by api base/repo/sha/token fp
```

---

## 1. Change source — `change_source`

| Column | Type | Notes |
|---|---|---|
| `id` | BigInt PK autoincr | internal |
| `uid` | NVarchar(40), unique | ingest URL identifier; 22 chars random base62 (≥128 bits) |
| `org_id` | BigInt | owning org |
| `name` | NVarchar(190) | unique per `(org_id, name)` among non-purged rows |
| `type` | NVarchar(20) | `github` \| `gitlab` \| `argocd` \| `generic` |
| `default_labels` | Text (JSON object string→string) | |
| `linked_dashboards` | Text (JSON array of dashboard UIDs) | |
| `linked_folders` | Text (JSON array of folder UIDs) | |
| `secret_encrypted` | Blob | `secrets.Service` envelope |
| `previous_secret_encrypted` | Blob, nullable | |
| `previous_secret_expires` | DateTime, nullable | rotation time + 24 h; null when revoked |
| `enrichment_token_encrypted` | Blob, nullable | |
| `enrichment_hosts` | Text (JSON array of `scheme://host[:port]`) | |
| `quiet_during_deploys` | Bool, default false | |
| `window_minutes` | Int, default 15 | 1–120 |
| `allow_unverified_argocd` | Bool, default false | |
| `provisioned` | Bool, default false | |
| `state` | NVarchar(16) | `active` \| `disabled` \| `deleted` |
| `deleted_at` | DateTime, nullable | |
| `last_delivery_at` | DateTime, nullable | for incoming list (FR-047) |
| `created`, `updated` | DateTime | |
| `created_by`, `updated_by` | BigInt | user id (0 for provisioning) |
| `version` | Int | optimistic concurrency for updates |

Indexes: unique(`uid`); unique(`org_id`, `name`); index(`org_id`, `state`); index(`state`, `deleted_at`).

**Validation** (service layer):
- `name` 1–190 chars, unique in org. `type` in enum.
- `default_labels`: ≤30 entries; keys match `^[a-zA-Z_][a-zA-Z0-9_.-]*$`, ≤100 bytes; values ≤512 bytes;
  keys starting `change_` rejected.
- `window_minutes` 1–120 (FR-038).
- `enrichment_hosts`: each parses as URL with scheme `http`/`https`, non-empty host, no path/query/userinfo;
  ≤20 entries; normalised lowercase, default ports stripped.
- `linked_*` UIDs must exist in the owning org.
- Create rejected when `count(state != deleted) >= max_sources_per_org` (if >0) (FR-008).
- `provisioned=true` → any API update/delete/rotate returns 403 with explanation (FR-009).

**State transitions**:

```text
           create                  disable                 delete
  (none) ─────────▶ active ◀──────────────▶ disabled ─────────────▶ deleted ──(retention elapsed)──▶ purged
                     ▲         enable                                  │
                     └──────────────────── restore ────────────────────┘ (restores to state before delete)
  active ── delete ──▶ deleted
```

Restore returns the source to the state it had before deletion, recorded in `disabled_before_delete`
(below): `active` normally, `disabled` if it was disabled when deleted. Identifier, secrets, settings,
targets and history are untouched by delete, so restore is a state flip (FR-050, SC-010).

| Column (addendum) | Type | Notes |
|---|---|---|
| `disabled_before_delete` | Bool, default false | restore target state |

Purge (cleanup loop, hourly under `serverlock`): `DELETE` sources with `state=deleted AND deleted_at <
now − deleted_retention_days`, cascading `change_source_target`, `change_delivery`, `change_delivery_dedup`,
`change_deploy_window`, `change_event` raw-body rows (annotations themselves remain, FR-050/US8-AC4).

## 2. Target org — `change_source_target` ("Also post to" / Incoming posting)

| Column | Type | Notes |
|---|---|---|
| `id` | BigInt PK | |
| `source_id` | BigInt | FK `change_source.id` |
| `org_id` | BigInt | target org (never the owning org) |
| `added_by` | BigInt | user id, informational only (fan-out does not depend on it, FR-046) |
| `added` | DateTime | |

Unique(`source_id`, `org_id`); index(`org_id`) for the incoming list.

**Validation**: adding org X requires the acting user to hold `changesources:write` in X **at save time**
(FR-045); orgs already present that the user did not add are preserved untouched (US7-AC2). Removal by the
target org's admin deletes only that row. Missing (deleted) orgs are skipped at fan-out and reported on the
source as `targetErrors` (US7-AC6).

## 3. Delivery — `change_delivery`

| Column | Type | Notes |
|---|---|---|
| `id` | BigInt PK | |
| `uid` | NVarchar(40) unique | referenced by events |
| `source_id` | BigInt | |
| `received` | DateTime | |
| `format` | NVarchar(16) | `github` \| `gitlab` \| `argocd` \| `generic` \| `unknown` |
| `result` | NVarchar(16) | `accepted` \| `ignored` \| `duplicate` \| `rejected` |
| `reason` | NVarchar(255) | e.g. `invalid_signature`, `unsupported_event:star`, `timestamp_out_of_window` |
| `http_status` | Int | |
| `verified` | Bool | false only for URL-only Argo CD |

Index(`source_id`, `id` desc). Retention: the worker trims to the most recent 200 rows per source (FR-018
requires ≥100). **No body column**: rejected and ignored bodies are never stored (FR-018). Rows for 410
responses are recorded too (state known); 404 responses have no source and are only counted in metrics.

## 4. Job — `change_event_job`

| Column | Type | Notes |
|---|---|---|
| `id` | BigInt PK | |
| `delivery_id` | BigInt | |
| `org_id` | BigInt | target org for this job |
| `kind` | NVarchar(16) | `write` \| `window` \| `enrich` |
| `payload` | Text (JSON) | normalised event (no secrets) |
| `state` | NVarchar(16) | `pending` → `running` → `done` \| `failed` |
| `attempts` | Int | |
| `next_attempt_at` | DateTime | backoff |
| `claimed_by`, `claimed_at` | NVarchar(64), DateTime | worker id (hostname+pid) |
| `last_error` | NVarchar(512) | sanitised |
| `created` | DateTime | for processing-lag metric |

Index(`state`, `next_attempt_at`). Done jobs older than 24 h are deleted by cleanup.

**Transitions**: `pending --claim(UPDATE…WHERE state='pending')--> running --ok--> done`;
`running --error--> pending (attempts++, backoff)` until limit → `failed` (reason surfaced on the event /
source); `running` with `claimed_at` older than 2 min → `pending` (crashed worker).

Job chain per delivery and org: `write` → (if Quiet + verified + kind is deploy.* ) `window` → (if
enrichment enabled and commits present; **one** enrichment job per delivery, results fanned out to every
org's event) `enrich`.

## 5. Change event — annotation + `change_event`

### 5a. Annotation row (existing `annotation` table, one per target org)

| Field | Value |
|---|---|
| `org_id` | target org |
| `dashboard_id` / `dashboard_uid` / `panel_id` | 0 / "" / 0 (org-level) |
| `user_id` | 0 |
| `epoch`, `epoch_end` | event time (ms); `epoch_end = epoch` |
| `text` | one-line summary (FR-031), plain text |
| `tags` | `change`, `change_kind:<kind>`, `change_source:<sourceUID>`, `service:<v>`, `env:<v>`, plus `<k>:<v>` for other labels |
| `data` | `ChangeEventData` JSON (below) — **never contains the raw body or headers** |

`ChangeEventData`:

```text
changeEvent: {
  uid, kind, deploymentId?, message, author?, labels{}, links[{title,url}],
  commits[{repoUrl, sha}], source{uid,name,orgId}, format, verified, receivedAt,
  droppedLabels[]?, windowStatus?{state: opened|extended|closed|skipped|failed, reason?},
  enrichment?{ status: pending|ok|partial|error|skipped, reason?, skippedCommits?,
               commits[{sha, title, author, additions, deletions, pr?{number,title,url}}] }
}
```

### 5b. Side table `change_event`

| Column | Type | Notes |
|---|---|---|
| `id` | BigInt PK | |
| `uid` | NVarchar(40) | same across all target orgs of one delivery |
| `delivery_id` | BigInt | |
| `org_id` | BigInt | |
| `source_id` | BigInt | |
| `annotation_id` | BigInt | |
| `raw_body` | MediumText/Text | exact received body (≤5 MB) |
| `raw_headers` | Text (JSON) | allow-listed format headers only (`X-GitHub-Event`, `X-Gitlab-Event`, `User-Agent`, `Content-Type`); signature/token headers are **never** stored |

Unique(`delivery_id`, `org_id`) → exactly-once per org (FR-017). Index(`org_id`, `uid`),
index(`annotation_id`). Readable only with `changesources:read` in `org_id` (FR-028, FR-030).

**Validation / normalisation rules** (shared `normalize` package):
- `kind` ∈ {`deploy.started`, `deploy.finished`, `deploy.failed`, `rollback`, `config.change`,
  `flag.change`, `custom`}; Generic unknown kind → 400 listing valid kinds.
- Labels = `default_labels` overlaid by delivery labels; delivery keys with prefix `change_` dropped; then
  length/count limits (≤30, key ≤100, value ≤512) → extras in `droppedLabels`.
- Links: keep only `http`/`https` absolute URLs (FR-023); ≤10 links.
- Commits: ≤100 kept, only first 20 enriched (FR-032).
- Message ≤ 4 KB, stored as text.
- Format mapping per FR-021 (see contracts/ingest-api.md).

## 6. Deploy window — `change_deploy_window`

| Column | Type | Notes |
|---|---|---|
| `id` | BigInt PK | |
| `org_id` | BigInt | |
| `source_id` | BigInt | |
| `deployment_id` | NVarchar(255) | |
| `silence_id` | NVarchar(64) | Alertmanager silence id |
| `event_uid` | NVarchar(40) | event that opened it (for the link) |
| `ends_at` | DateTime | |
| `state` | NVarchar(16) | `open` \| `closed` \| `expired` |

Unique(`org_id`, `source_id`, `deployment_id`) — at most one per key (Key Entities). Gauge
`deploy_windows_open` = count of `state=open AND ends_at>now`.

**Transitions**:

```text
(none) --started(verified, service label, quiet on)--> open(ends_at=now+window)
open   --started, silence still active--> open(ends_at=now+window)          [UpdateSilence]
open   --started, silence expired manually--> open(new silence_id)          [FR-042]
open   --finished|failed (same source+deployment)--> closed                 [DeleteSilence]
open   --ends_at passed--> expired (cleanup)
closed|expired --started--> open (row reused, new silence)
```

Without `deployment_id`: silence created, no row kept (cannot be closed early, US4-AC6).
Silence invariants: matchers include `service`; all matchers are `=`; `endsAt` set and `≤ startsAt + window
≤ 2 h` (FR-043, SC-005).

## 7. Dedup — `change_delivery_dedup`

| Column | Type | Notes |
|---|---|---|
| `source_id` | BigInt | |
| `dedup_key` | NVarchar(190) | `gh:<delivery>`, `gl:<uuid>`, `gen:<sig>` |
| `expires_at` | DateTime | +24 h (GitHub/GitLab) / +5 min (Generic) |

Primary/unique(`source_id`, `dedup_key`); index(`expires_at`).

## 8. Enrichment cache — `change_enrichment_cache`

| Column | Type | Notes |
|---|---|---|
| `api_base` | NVarchar(255) | e.g. `https://api.github.com` |
| `repo` | NVarchar(255) | `owner/name` or GitLab path |
| `sha` | NVarchar(64) | |
| `token_fp` | NVarchar(64) | HMAC of token with instance secret; "" if no token |
| `result` | Text (JSON) | commit + PR/MR, or error status/reason |
| `expires_at` | DateTime | +24 h |

Unique(`api_base`, `repo`, `sha`, `token_fp`) (FR-037, SC-007).

## 9. Permissions (RBAC model, not a table)

| Action | Scope | Granted by default |
|---|---|---|
| `changesources:read` | `changesources:*`, `changesources:uid:<uid>` | Admin (`fixed:changesources:reader`) |
| `changesources:write` | `changesources:*`, `changesources:uid:<uid>` | Admin (`fixed:changesources:writer`) |
| `annotations:read` (existing) | `annotations:type:organization` | unchanged — governs reading events |
