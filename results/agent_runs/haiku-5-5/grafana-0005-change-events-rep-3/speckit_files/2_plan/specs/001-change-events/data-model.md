# Data Model: Change Events (deploy and change markers)

**Feature**: `001-change-events` | **Research**: [research.md](research.md) | **Plan**: [plan.md](plan.md)

This document lists the entities from the spec's Key Entities section, their fields, their storage, their validation rules and their state transitions. Field names are proposals for the implementation; the storage decision for each entity is in [research.md](research.md) R2.

---

## 1. Change Source

**Storage**: App SDK kind `ChangeSource` in `apps/changeevents` (unified storage path). Secrets are referenced by name, never stored in the kind.

**Namespace**: the organization. A source belongs to its organization, not its creator (FR-007), so the creator is recorded only as an audit field.

| Field | Type | Rules |
|---|---|---|
| `metadata.name` | string (UID) | Generated at creation. Used in the ingest address. |
| `spec.title` | string | Required, 1 to 120 characters. Unique within the organization (FR-002). A clash is rejected at save time (spec edge case). |
| `spec.type` | enum | `github`, `gitlab`, `argocd`, `generic`. Immutable after creation, because it decides the signature scheme. |
| `spec.defaultLabels` | map of string to string | Keys match `^[a-zA-Z_][a-zA-Z0-9_]*$`, at most 20 entries, values at most 200 characters. Overlaid by delivery labels (FR-020). |
| `spec.linkedDashboards` | list of dashboard UIDs | Decides where the Changes annotation is turned on automatically (Assumptions). Does not decide visibility. |
| `spec.linkedFolders` | list of folder UIDs | As above, for folders. |
| `spec.enabled` | bool | `false` is the disabled state (see lifecycle). |
| `spec.enrichmentTokenRef` | secure value name, optional | Token for code-host enrichment (FR-032). Never returned by a read. |
| `spec.quietDuringDeploys` | object | `enabled` (bool, default `false`, FR-037) and `windowMinutes` (int, default 15, 1 to 120, FR-039). |
| `spec.alsoPostTo` | list of org IDs | Each must be an organization the creating user is a member of when set (FR-045). Re-checked at each delivery; a missing target is skipped (edge case). |
| `status.ingestPath` | string | Derived: `/api/change-events/ingest/{name}`, plus the route token for `argocd` (research R3). |
| `status.signingSecretRef` | secure value name | Current signing secret. |
| `status.previousSecretRef` | secure value name, optional | Previous secret, accepted until `previousExpiresAt` (FR-004). |
| `status.previousExpiresAt` | timestamp, optional | Set to rotation time plus 24 h. After this time the previous secret is ignored. |
| `status.lifecycle` | enum | `active`, `disabled`, `deleted` (see below). |
| `status.deletedAt` | timestamp, optional | Set when `lifecycle` is `deleted`. The purge time is `deletedAt` plus the instance retention (FR-048). |

**Validation rules**
- `type` cannot change after creation.
- `title` is unique per organization.
- `alsoPostTo` cannot include the source's own organization (it is already a target).
- The number of sources per organization must not exceed the instance limit (FR-057; 0 means unlimited).
- `quietDuringDeploys.enabled = true` requires at least one target organization in which the source can open windows; this is checked at save time for the owning organization.

**Secret handling**
- The signing secret and the enrichment token are created and stored as secure values. A read of the source returns only the secure value *names*, never the values (FR-051 covers the ingest address and secret viewing permission; the *value* is shown only at creation and rotation).
- At creation, the secret is returned once in the create response. At rotation it is returned once in the rotate response (FR-004 and User Story 6).

### Lifecycle (state transitions)

```text
            create
              │
              ▼
          ┌────────┐   disable    ┌──────────┐
          │ active │ ───────────▶ │ disabled │
          └────────┘ ◀─────────── └──────────┘
              │  ▲     enable*        │
        delete│  │restore              │delete
              ▼  │                     ▼
          ┌──────────────────────────────┐
          │ deleted (Recently deleted)   │
          └──────────────────────────────┘
              │ 30 days elapse (instance setting)
              ▼
          permanently removed, with secrets and history
```

`enable*` is not required by the spec ("Re-enable is not required"). It is listed here because a disabled source that is re-enabled is the obvious operator action; if omitted, a disabled source must be deleted and recreated. Decision: **include re-enable** as a plain `enabled = true` update from `disabled`, since it has no extra risk and the source's history and secret are unchanged. Flagged for review.

**Transition rules**

| From | To | Effect on ingest | Effect on open windows |
|---|---|---|---|
| active | disabled | Returns `410 Gone` for every delivery (FR-047) | Open silences end at their scheduled end; no new windows open (Assumption). |
| disabled | active | Accepts deliveries again | None. |
| active or disabled | deleted | Deliveries are **still accepted and processed** (FR-049) | As for active. |
| deleted | active (restore) | Unchanged | None. Secret, settings, dashboards and history come back unchanged (FR-050). |
| deleted | purged | Source and its secrets are removed; deliveries return `404` | Not applicable. |

---

## 2. Delivery

**Storage**: SQL table `change_delivery`.

| Column | Type | Rules |
|---|---|---|
| `id` | bigint, primary key | |
| `org_id` | bigint | Organization of the source. |
| `source_uid` | string | The source's `metadata.name`. Indexed with `received_at`. |
| `received_at` | timestamp | Set on ingest. |
| `format` | enum | `github`, `gitlab`, `argocd`, `generic`, or `unknown` when no format was recognised and the body was rejected before the Generic check. |
| `auth_result` | enum | `ok`, `bad_signature`, `bad_token`, `timestamp_out_of_window`, `no_credential`, `not_applicable` (Argo CD by route token is `ok`). |
| `result` | enum | `pending`, `accepted`, `dropped_unsupported` (FR-011), `rejected` (FR-012), `failed`. |
| `reject_reason` | string, optional | Shown to source admins (FR-012). Bounded to 512 characters. |
| `event_type` | string, optional | GitHub or GitLab event header, or the Argo CD notification kind. Used by the worker. |
| `body` | bytes | Raw body exactly as received, up to 1 MiB (R7). Shown pretty-printed by "View raw delivery" (FR-027). |
| `processed_at` | timestamp, optional | Set by the worker. |

**Validation rules**
- A body above 1 MiB is rejected with `413` before parsing and is **not** stored (there is nothing safe or useful to show).
- A delivery that fails authentication is stored with `auth_result` set and `result = rejected`, but produces no change event (FR-012).
- The `body` of a stored delivery is never returned unless the reader has annotation read access (spec Assumption on raw delivery visibility).

**Retention**: pruned after `delivery_retention_days` (default 30, a decision not in the spec; see research R7). Pruning runs in the cleanup worker.

**State transitions**: `pending` → `accepted` | `dropped_unsupported` | `rejected` | `failed`. Ingest writes `pending` (for valid and recognised deliveries) or the final result directly (for rejections and unsupported events). The worker moves `pending` rows to their final result.

---

## 3. Change Event

**Storage**: an organization-wide annotation (`dashboard_id = 0`, no panel) written through the existing annotations repository, plus the sidecar table `change_event` keyed by the annotation id.

**Annotation projection**

| Annotation field | Value |
|---|---|
| `text` | The message (from the delivery or derived from the format). |
| `epoch` | Event time in milliseconds (the time in the delivery, or the receive time if absent). |
| `epoch_end` | Unset (a point marker). |
| `tags` | `change`, `kind:<kind>`, `service:<service>` when set, `env:<env>` when set, and every other label as `<key>:<value>`. Bounded by the annotations tag limit. |

Because every event carries the `change` tag, the existing annotation query (`type` and `tags` filters) returns changes in Explore and on dashboards (FR-028). No new read path is needed for the annotation query.

**Sidecar: `change_event`**

| Column | Type | Rules |
|---|---|---|
| `annotation_id` | bigint, unique | The annotation it describes. |
| `org_id` | bigint | |
| `source_uid` | string | Indexed. |
| `delivery_id` | bigint | References `change_delivery.id`. |
| `kind` | enum | `deploy.started`, `deploy.finished`, `deploy.failed`, `rollback`, `config.change`, `flag.change`, `custom` (FR-019). |
| `deployment_id` | string, optional | Indexed with `org_id` and `source_uid` for window lookup. |
| `service` | string, optional | Indexed for the service filter (FR-029). |
| `env` | string, optional | Indexed for the environment filter (FR-029). |
| `author` | string, optional | From enrichment or the delivery. |
| `commits` | JSON array | At most 20 commit references (FR-030): `{sha, repositoryURL}`. |
| `links` | JSON array | Links from the delivery. |
| `enrichment` | JSON object, optional | Per-commit results: title, author, pull request number and title, additions and deletions; or the provider error (first 2 KB) (FR-034). |
| `received_at` | timestamp | When Grafana received the event (FR-026). |

**Validation rules**
- `kind` must be one of the seven listed values. Unknown kinds in a Generic body are rejected (client error) as a Generic-shape failure.
- `service` is optional. An event without it applies to every service the source covers (FR-021) and opens no quiet window (Assumption).
- Labels are the source defaults overlaid with delivery labels; a key set in both takes the delivery value (FR-020).

---

## 4. Commit Reference

Not a separate table. A JSON element of `change_event.commits`: `{sha, repositoryURL}`. Commit identifiers are case-normalised to lowercase hex before lookup.

---

## 5. Enrichment Result

**Storage**: one row per (provider host, repository, commit) in `change_enrichment_cache`, plus the per-event copy inside `change_event.enrichment`.

| Column | Type | Rules |
|---|---|---|
| `host` | string | Scheme and host and port, e.g. `https://ghe.example.com:8443` (FR-031). Part of the key. |
| `repository` | string | Owner and name, or the project path on GitLab. |
| `commit_sha` | string | Lowercase hex. |
| `result` | JSON | Commit title, author, diff size; and pull or merge request number and title; or the error. |
| `fetched_at` | timestamp | Entries older than 24 h are ignored and refetched (FR-035). |

**Rules**
- Enrichment is fetched at most once per (host, repository, commit) within 24 h. A second event for the same commit reuses the cached result (spec edge case).
- An error result is cached for the same 24 h so a failing provider is not called once per environment. Decision: cache errors for 5 minutes instead of 24 h so a transient failure is retried sooner. Flagged for review.
- The enrichment token is never stored in this table.

---

## 6. Deployment Window

**Storage**: SQL table `change_deployment_window`.

| Column | Type | Rules |
|---|---|---|
| `id` | bigint, primary key | |
| `org_id` | bigint | Each target organization has its own window (FR-044). |
| `source_uid` | string | |
| `deployment_id` | string | Non-empty. |
| `silence_id` | string | The alerting silence created for this window (FR-042). |
| `starts_at` | timestamp | |
| `ends_at` | timestamp | Set to `now + window` at start and reset to `now + window` on each extension (FR-041). Maximum window is 2 hours (FR-039). |
| `status` | enum | `open`, `ended` (finished or failed event), `expired` (time ran out). |

**Uniqueness**: one `open` row per (`org_id`, `source_uid`, `deployment_id`). Enforced with a unique index on those columns plus a status column, so a new window can open after the previous one ended or expired (spec edge case).

**State transitions**

```text
        "deployment started", no open window
                    │
                    ▼
               ┌────────┐  "deployment started", same id (extend to now + window)
               │  open  │ ─────────────────────────────────────────────┐
               └────────┘ ◀────────────────────────────────────────────┘
                 │      │
 "finished" or   │      │ ends_at reached
 "failed", same  │      │
 id (end now)    ▼      ▼
            ┌───────┐ ┌─────────┐
            │ ended │ │ expired │
            └───────┘ └─────────┘
```

**Side effects**
- Opening a window creates the silence in that organization, matching the event labels minus internal ones (FR-038), with the comment and link (FR-042), and stores `silence_id`.
- Extending a window updates the silence's end time.
- Ending a window expires the silence immediately, so no alert stays silenced for more than one minute after a "finished" event (SC-006).
- "Finished" with no open window is recorded as an event and changes nothing (spec edge case).
- Disabling a source does not end open windows (spec Assumption).

**Metrics**: the number of open windows is exported as a gauge with bounded labels (FR-060). No metric is labelled by source id.

---

## Relationships

```text
Organization 1 ── * ChangeSource ── * Delivery ── 0..1 ChangeEvent (annotation + sidecar)
                                                      │
                                                      ├── * CommitReference (JSON)
                                                      └── 0..1 EnrichmentResult (per commit, cached)

ChangeSource ── * DeploymentWindow (per target org) ── 1 Silence (in that org's alertmanager)
ChangeSource ── 0..2 secure values (current and previous signing secret) + 0..1 enrichment token
```

## Summary of decisions to review

| Decision | Where | Why it is flagged |
|---|---|---|
| Re-enable a disabled source (not in the spec) | Lifecycle | Spec says re-enable "is not required"; allowed as a plain update. |
| Delivery retention 30 days | Delivery | Not in the spec. |
| Cache enrichment errors for 5 minutes, results for 24 hours | Enrichment | Spec says 24 hours for results and does not mention errors. |
| Labels stored as annotation tags, detail in a sidecar table | Change event | Tag limit applies; a label set that exceeds it must be truncated or rejected. |
