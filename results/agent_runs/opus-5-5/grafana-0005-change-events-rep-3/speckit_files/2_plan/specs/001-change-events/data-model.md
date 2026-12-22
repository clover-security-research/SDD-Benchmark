# Data Model: Change Events

**Feature**: `001-change-events` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

All tables are created by one migration file, `pkg/services/sqlstore/migrations/changeevents_mig.go`, registered
in `pkg/services/sqlstore/migrations/migrations.go`. Tables are created regardless of the feature toggle (as other
Grafana migrations are), so enabling the toggle later needs no migration. Timestamps are stored as `DATETIME`
(UTC) unless noted. Secrets are stored encrypted with `secrets.Service` (see research R9).

```text
change_source 1───* change_source_link *───1 org (target)
      │ 1
      ├──* change_delivery (owner org only, raw body)
      ├──* change_event 1───* change_event_target ───1 annotation (one per target org)
      ├──* change_deploy_window (per org × deployment)
      ├──* change_delivery_dedupe
      └──* change_enrichment_cache
change_event_job ───* (references change_event or change_source)
```

---

## 1. Change source — `change_source`

| Column | Type | Rules |
|--------|------|-------|
| `id` | BIGINT PK autoincr | internal |
| `org_id` | BIGINT, not null | owner org (FR-001) |
| `uid` | VARCHAR(40), not null | `util.GenerateShortUID()`; unique `(org_id, uid)`; used in management URLs and RBAC scope `changesources:uid:<uid>` |
| `ingest_id` | VARCHAR(64), not null | 24 random bytes, base32; globally unique index (FR-003, R3) |
| `name` | VARCHAR(190), not null | 1–190 chars, trimmed; unique `(org_id, name)` among non-purged rows |
| `type` | VARCHAR(20), not null | `github` \| `gitlab` \| `argocd` \| `generic` |
| `formats` | TEXT (JSON array) | non-empty subset of the four formats; default `[type]` (FR-001, FR-008) |
| `default_labels` | TEXT (JSON) | `[{ "name", "value", "locked": bool }]`; ≤ 32 labels; names match `^[a-zA-Z_][a-zA-Z0-9_]*$`, must not start with `change_`; values 1–256 chars |
| `linked_dashboards` | TEXT (JSON array of dashboard UIDs) | ≤ 100 |
| `linked_folders` | TEXT (JSON array of folder UIDs) | ≤ 100 |
| `secret_enc` | BLOB, not null | current signing secret, encrypted |
| `secret_hint` | VARCHAR(8) | last 4 chars, for masked display |
| `previous_secret_enc` | BLOB, null | set on rotation |
| `previous_secret_expires_at` | DATETIME, null | `rotated_at + 24h`; null when revoked (FR-004, FR-010) |
| `secret_rotated_at` | DATETIME, null | |
| `enrichment_token_enc` | BLOB, null | optional, encrypted (FR-005) |
| `enrichment_hosts` | TEXT (JSON array of origins) | `scheme://host[:port]`, scheme `http`/`https`, no path/userinfo/query; ≤ 20; default by type (R8) |
| `quiet_enabled` | BOOL, default false | FR-036 |
| `quiet_window_seconds` | INT, default 900 | 60 ≤ v ≤ 7200 (US4-8) |
| `state` | VARCHAR(16), not null | `active` \| `disabled` \| `deleted` |
| `state_before_delete` | VARCHAR(16), null | restored on restore |
| `deleted_at` | DATETIME, null | set when `state = deleted` |
| `provisioned` | BOOL, default false | read-only in UI/API (US9-1) |
| `created`, `updated` | DATETIME | |
| `created_by`, `updated_by` | BIGINT | user ID; 0 for provisioning; informational only (FR-045) |
| `version` | INT | optimistic locking on update |

**Indexes**: unique `(org_id, uid)`; unique `(ingest_id)`; unique `(org_id, name)`; `(state, deleted_at)` for purge.

**State transitions**

```text
            create
              │
              ▼
   ┌──────► active ◄──── enable ─── disabled ◄──┐
   │          │  └──────── disable ─────►│       │
   │        delete                     delete    │
   │          ▼                          ▼       │
   └ restore ─ deleted ──────────────────┘ restore (back to state_before_delete)
                 │ deleted_at + retention elapsed
                 ▼
              purged (row and dependants hard-deleted, annotations kept)
```

- Deliveries are accepted only in `active` (FR-013). `disabled`/`deleted` ⇒ 410, and enqueue `close_windows` (FR-041).
- Rotation is allowed in `active` and `disabled`; not in `deleted`.
- Provisioned sources cannot be changed through the API (403), only through files.

## 2. Also post to link — `change_source_link`

| Column | Type | Rules |
|--------|------|-------|
| `id` | BIGINT PK | exposed as `linkId` |
| `source_id` | BIGINT FK → `change_source.id` | |
| `source_org_id` | BIGINT | denormalised for listing |
| `target_org_id` | BIGINT | ≠ `source_org_id`; unique `(source_id, target_org_id)` |
| `state` | VARCHAR(16) | `pending` \| `accepted` \| `revoked` |
| `allow_silences` | BOOL | set when accepting (FR-043) |
| `requested_by`, `requested_at` | BIGINT, DATETIME | requester must have `changesources:write` in target org at request time (FR-042) |
| `decided_by`, `decided_at` | BIGINT, DATETIME | user in target org who accepted/revoked |

**Transitions**: `pending → accepted` (target org writer accepts); `pending → revoked` (target declines);
`accepted → revoked` (target revokes, enqueue `close_windows` for that org, FR-041); `revoked → pending` only by
the source org re-adding the org (new request). Removing an org from the source's Also post to list deletes the
link row and closes its windows. When a target org is deleted, its links are deleted by an
`org.DeleteOrg` hook (edge case "Target org deleted"). Provisioned links are created `accepted` (US9-2).

Fan-out targets for a delivery = `{source.org_id}` ∪ `{target_org_id | state = accepted}`.

## 3. Delivery (raw) — `change_delivery`

| Column | Type | Rules |
|--------|------|-------|
| `id` | BIGINT PK | |
| `source_id` | BIGINT | |
| `org_id` | BIGINT | always the source's owner org (FR-027) |
| `change_event_uid` | VARCHAR(40) | unique |
| `format` | VARCHAR(16) | detected format |
| `headers` | TEXT (JSON) | allow-listed format headers only: `X-GitHub-Event`, `X-GitHub-Delivery`, `X-Gitlab-Event`, `X-Gitlab-Event-UUID`, `User-Agent`, `Content-Type`. **Never** signature or token headers |
| `body` | MEDIUMBLOB / BYTEA | ≤ 1 MB (FR-014) |
| `received_at` | DATETIME | |

Only accepted deliveries that produce an event are stored. Rejected and ignored deliveries are only counted in
metrics and logged (FR-052).

## 4. Change event — `change_event` and `change_event_target`

`change_event` (canonical, one per accepted delivery):

| Column | Type | Rules |
|--------|------|-------|
| `uid` | VARCHAR(40) PK | returned to the tool as `eventId` |
| `source_id`, `org_id` | BIGINT | owner org |
| `kind` | VARCHAR(20) | `deploy.started` \| `deploy.finished` \| `deploy.failed` \| `rollback` \| `config.change` \| `flag.change` \| `custom` (FR-016) |
| `time` | BIGINT (epoch ms) | from delivery when present and within ±24 h of receipt, else receipt time |
| `deployment_id` | VARCHAR(255), null | |
| `format` | VARCHAR(16) | |
| `payload` | TEXT (JSON) | normalised event, see below |
| `enrichment` | TEXT (JSON), null | see §6 |
| `processing_state` | VARCHAR(16) | `pending` \| `done` |
| `created` | DATETIME | |

`change_event_target`: `(change_event_uid, org_id)` PK, `annotation_id` BIGINT. One row per org the event was written to.

**Normalised payload** (also stored in each annotation's `data`, key `changeEvent`):

```json
{
  "uid": "ce_…", "kind": "deploy.started", "time": 1765500000000,
  "message": "payments-api v2.14.3", "author": "luis.m",
  "deploymentId": "github:123456",
  "labels": {"service": "payments-api", "env": "prod", "team": "payments"},
  "ignoredOverrides": [{"name": "team", "value": "other"}],
  "droppedLabels": ["change_x"],
  "links": [{"title": "Deployment", "url": "https://github.com/…"}],
  "linksTruncated": false,
  "repository": "https://github.com/acme/payments",
  "commits": [{"sha": "4f3c…"}], "commitsTruncated": false,
  "source": {"uid": "…", "name": "payments-ci", "orgId": 1}, "format": "github",
  "receivedAt": 1765500000123,
  "quiet": {"status": "opened|extended|closed|skipped|off", "reason": "no service label", "silenceIds": {"1": "…"}},
  "enrichment": { … §6 … }
}
```

**Validation** (FR-016–FR-021): message ≤ 4 KB (truncated), generated when empty; links only `http`/`https`,
≤ 20, title ≤ 256; commits ≤ 20, SHA `^[0-9a-f]{7,64}$`; labels merged as
`result = defaults ⊕ delivery`, delivery wins except for `locked` defaults (overrides recorded in
`ignoredOverrides`); delivery labels starting with `change_` are dropped (`droppedLabels`). Internal labels
added by Grafana: `change_source`, `change_kind`, `change_format` (never used as silence matchers).

**Annotation per target org** (`annotation` table via `annotations.Repository`): `org_id = target`, `dashboard_uid = ""`,
`panel_id = 0`, `epoch = epoch_end = time`, `text = message`, `tags` as in research R2, `data = {"changeEvent": payload}`.

## 5. Deploy window — `change_deploy_window`

| Column | Type | Rules |
|--------|------|-------|
| `id` | BIGINT PK | |
| `org_id` | BIGINT | target org where the silence lives |
| `source_id` | BIGINT | |
| `deployment_id` | VARCHAR(255) | unique `(org_id, source_id, deployment_id)` |
| `silence_id` | VARCHAR(64) | Alertmanager silence ID |
| `opened_at` | DATETIME | first `deploy.started` |
| `ends_at` | DATETIME | `min(now + window, opened_at + 6h)` (FR-038) |
| `state` | VARCHAR(10) | `open` \| `closed` |
| `last_event_uid` | VARCHAR(40) | |
| `version` | INT | optimistic locking |

**Transitions**: none → `open` (started, has `service` + deployment ID, quiet on, org allows silences);
`open` → `open` (started again: extend, or new silence if the old one was expired by hand); `open` → `closed`
(finished/failed, source disabled/deleted, link revoked, or `ends_at` passed – detected lazily); `closed` → `open`
(a new `deploy.started` for the same ID reopens with a fresh `opened_at`). Finished/failed with no open window: no-op (edge case).

## 6. Enrichment result — `change_enrichment_cache` and event `enrichment`

Cache row: `(source_id, origin, repo, sha)` unique, `result` TEXT (JSON), `expires_at` (24 h on success, 10 min on error).

Event `enrichment` JSON:

```json
{
  "status": "ok | partial | error | disabled | host_not_allowed | no_commits | pending",
  "skippedCommits": 3,
  "commits": [{
    "sha": "4f3c…", "provider": "github", "origin": "https://github.com",
    "title": "fix retry budget", "author": "luis.m",
    "additions": 38, "deletions": 12,
    "pr": {"number": 4412, "title": "fix retry budget", "url": "https://github.com/acme/payments/pull/4412"},
    "error": {"status": 403, "body": "<≤ 2 KB>"}
  }]
}
```

## 7. Dedupe — `change_delivery_dedupe`

`(source_id, dedupe_key)` unique, `change_event_uid`, `expires_at` (5 min Generic, 72 h GitHub/GitLab). Rows
are removed by the change events cleanup loop.

## 8. Job — `change_event_job`

| Column | Type | Rules |
|--------|------|-------|
| `id` | BIGINT PK | |
| `kind` | VARCHAR(20) | `process` (windows + enrichment for an event) \| `fanout` (retry annotation writes) \| `close_windows` (source/org) |
| `change_event_uid` | VARCHAR(40), null | |
| `source_id`, `org_id` | BIGINT, null | for `close_windows` |
| `attempts` | INT | max 5, exponential backoff via `run_after` |
| `run_after` | DATETIME | |
| `claimed_by` | VARCHAR(64), null | instance ID |
| `claimed_until` | DATETIME, null | lease, 60 s |
| `created` | DATETIME | lag metric |
| `last_error` | TEXT, null | no secrets |

Completed jobs are deleted. Jobs that exhaust attempts are kept for 7 days with `last_error` and their event
shows `enrichment.status = error` / `quiet.status = error`.

## Entity ↔ requirement trace

| Entity | Requirements |
|--------|--------------|
| Change source | FR-001–FR-006, FR-014, FR-030, FR-036, FR-049, FR-050 |
| Also post to link | FR-042–FR-046 |
| Delivery | FR-011–FR-015, FR-027 |
| Change event (+ target, annotation) | FR-016–FR-028 |
| Deploy window | FR-037–FR-041 |
| Enrichment cache / result | FR-029–FR-035 |
| Job | FR-011, FR-041, FR-051 |
