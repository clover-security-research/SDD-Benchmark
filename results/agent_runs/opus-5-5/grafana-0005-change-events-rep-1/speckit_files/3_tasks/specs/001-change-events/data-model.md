# Data Model: Change Events

**Feature**: `001-change-events` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Storage overview (decisions in research R1, R9, R10, R14):

| Entity (spec) | Storage | Scope |
|---|---|---|
| Change source | App Platform resource `ChangeSource` (`changeevents.grafana.app/v0alpha1`) in unified storage; secrets as secure values | Org namespace |
| Change event | Legacy annotation (`annotation` table via `annotations.Repository`), one per target org | Org |
| Raw delivery body | `kv_store`, namespace `changeevents.raw` | Owning org |
| Held delivery | `kv_store`, namespace `changeevents.held` | Owning org |
| Deploy window | `kv_store`, namespace `changeevents.windows` + Alertmanager silence | Target org |
| Enrichment result | In-memory LRU + `kv_store` org 0, namespace `changeevents.enrichment` | Instance-wide |
| Inbound source index | `kv_store`, namespace `changeevents.inbound` | Target org |

No new SQL tables or migrations.

---

## 1. ChangeSource (App Platform kind)

Defined in `apps/changeevents/kinds/changesource.cue`; Go/TS types are generated.

### metadata

| Field | Notes |
|---|---|
| `name` | Client-chosen, or `generateName` from the UI. Kubernetes name rules. Not a credential. |
| `namespace` | Owning org namespace. |
| `uid` | Server-assigned UUID. The only source identifier written into annotation tags and data (`change_source:<uid>`). |
| `annotations["grafana.app/managedBy"]` | `classic-file-provisioning` for file-provisioned sources. The UI and API treat these as read-only for users. |

### spec

| Field | Type | Default | Validation | FR |
|---|---|---|---|---|
| `title` | string | — | Required, 1–190 chars, unique per namespace, case-insensitive (checked by validating admission against a namespace list) | FR-001 |
| `type` | enum `github` \| `gitlab` \| `argocd` \| `generic` | — | Required. Immutable after create. | FR-001 |
| `state` | enum `active` \| `disabled` \| `deleted` | `active` | See state machine | FR-001, FR-015, FR-039 |
| `ingestKey` | string | generated | Set by mutating admission on create (128-bit random, base64url, 22 chars). Client values rejected. Immutable. | FR-005 |
| `defaultLabels` | map[string]string | `{}` | ≤ 32 entries. Keys match `^[a-zA-Z_][a-zA-Z0-9_]{0,62}$`. Values ≤ 256 chars. Keys starting with `change_` are rejected (FR-020: rejected at config time, ignored at delivery time). | FR-001, FR-018, FR-020 |
| `linkedDashboards` | []string (dashboard UIDs) | `[]` | ≤ 100 | FR-001, FR-023 |
| `linkedFolders` | []string (folder UIDs) | `[]` | ≤ 100 | FR-001, FR-023 |
| `allowUnsignedArgoCD` | bool | `true` if `type=argocd`, otherwise `false` (mutating admission on create) | — | FR-022 |
| `quietDuringDeploys.enabled` | bool | `false` | — | FR-034 |
| `quietDuringDeploys.windowMinutes` | int | `15` | 1 ≤ n ≤ 120 | FR-034 |
| `enrichment.hosts` | []string | `[]` | ≤ 20 entries. Each is `host` or `host:port`, lowercase, no scheme, path, userinfo or wildcard. | FR-031 |
| `alsoPostTo` | []int64 (org IDs) | `[]` | ≤ 100. Must not include the owning org. Duplicates rejected. Each newly added ID requires `changesources:write` for the requester in that org (service identity exempt). Org must exist at save time. | FR-035, FR-036 |

### secure (secure values; write-only through the API)

| Field | Who sets it | Notes |
|---|---|---|
| `signingSecret` | `secret` subresource (service identity); file provisioning | 32 random bytes, hex (64 chars). Provisioned secrets must be ≥ 32 chars. |
| `previousSigningSecret` | `secret` subresource on rotation | Cleared by the sweep after `status.previousSecretExpiresAt`. |
| `enrichmentToken` | User (create/update) | Optional. Sent only to allowed hosts (FR-032). |

### status

| Field | Type | Notes |
|---|---|---|
| `deletedAt` | RFC3339 \| null | Set when `state` becomes `deleted`; cleared on restore. |
| `previousSecretExpiresAt` | RFC3339 \| null | Rotation time + 24h. |
| `secretCreatedAt` | RFC3339 \| null | `null` means no secret yet; signed formats reject every delivery. |
| `lastDeliveryAt` | RFC3339 \| null | Updated at most once a minute per instance (write coalescing). |
| `lastTestEventId` | string \| null | Set by the `test` subresource. |
| `heldDeliveries` | `{count, oldest, newest}` | Maintained while `state=deleted`. |

### State machine

```text
            create
              │
              ▼
  ┌────────► active ◄────────┐
  │  enable   │   │ disable  │ restore
  │           │   ▼          │ (within retention)
  └──────── disabled         │
              │   │          │
       delete │   │ delete   │
              ▼   ▼          │
             deleted ────────┘
               │
               │ retention elapsed (purge job) or explicit k8s DELETE
               ▼
            (purged: object, secure values, held deliveries, windows, inbound index removed)
```

| Transition | Side effects |
|---|---|
| → `disabled` / → `deleted` | Expire every open deploy window for this source in all orgs (FR-034, Story 6, scenario 6). `deleted` sets `status.deletedAt`. |
| `deleted` → `active` (restore) | Clears `deletedAt`. The secret and settings are unchanged. Held deliveries remain until replayed or discarded. |
| purge | Allowed only from `deleted`. Ingest URL answers 404. Annotations already written remain. |

Ingest response by state is in [contracts/ingest-api.md](./contracts/ingest-api.md).

### Limits

- At most `[change_events] max_sources_per_org` sources per namespace (default 100; 0 = unlimited). Sources in `deleted` state count until purged.

---

## 2. Delivery (transient; held while the source is deleted)

| Field | Notes |
|---|---|
| `format` | Detected format: `github` \| `gitlab` \| `argocd` \| `generic` (FR-009). |
| `formatEvent` | Event-type header value (for example `deployment_status`, `Deployment Hook`) or the Argo CD trigger. |
| `receivedAt` | Server time at receipt. Becomes the event time unless the delivery carries an explicit time (Generic `time`). |
| `body` | Raw bytes, ≤ 1 MB. |
| `authResult` | `ok` \| `unauthorized`. Never persisted for failures. |
| `outcome` | `accepted` \| `ignored` \| `held` \| rejected code. |

**Held delivery record**: kvstore namespace `changeevents.held`, owning org, key `<sourceUID>/<ULID>`. Value:

```json
{
  "receivedAt": "RFC3339",
  "format": "github",
  "formatHeaders": { "X-GitHub-Event": "deployment", "User-Agent": "GitHub-Hookshot/abc" },
  "body": "<base64>"
}
```

`formatHeaders` keeps only the allow-listed headers below, never signatures or tokens:

- `X-GitHub-Event`
- `X-GitHub-Delivery`
- `X-Gitlab-Event`
- `User-Agent`
- `Content-Type`

At most 1,000 records per source; the oldest is dropped first.

---

## 3. ChangeEvent (normalised; persisted as annotations)

Produced by the format mappers in `apps/changeevents/pkg/ingest/formats`.

| Field | Type | Rules | FR |
|---|---|---|---|
| `id` | ULID string | Generated at ingest; returned in the 202 response; shared by every org copy. | FR-008 |
| `kind` | enum `deploy.started` \| `deploy.finished` \| `deploy.failed` \| `rollback` \| `config.change` \| `flag.change` \| `custom` | Mapping rules in [contracts/ingest-api.md](./contracts/ingest-api.md#mapping). | FR-013, FR-017 |
| `time` | epoch ms | Delivery time or `receivedAt`. Replays keep the original `receivedAt`. | FR-017 |
| `timeEnd` | epoch ms | Equals `time` (point annotation). | — |
| `message` | string | ≤ 4 KB, truncated with `…`. | FR-017 |
| `deploymentId` | string? | ≤ 256 chars. | FR-017, FR-034 |
| `labels` | map[string]string | `source.defaultLabels` overlaid by delivery labels (delivery wins). Keys starting with `change_` from either side are dropped. Limits as for `defaultLabels`; extra keys are dropped and noted in `notes`. | FR-018, FR-020 |
| `links` | []{title,url} | ≤ 10; `http`/`https` URLs only (XSS safety when rendered). | FR-017 |
| `commits` | []CommitRef | ≤ 20 enriched; any beyond 20 are stored without enrichment and the list is capped at 100 references. | FR-017, FR-030 |
| `repositoryUrl` | string? | From the delivery. | FR-013 |
| `author` | string? | From the delivery, or the enrichment of the head commit. | FR-028 |
| `source` | {uid, title, type, ownerOrgId} | No name, namespace or ingest key. | FR-017, FR-005 |
| `format` | string | Detected format. | FR-017 |
| `test` | bool | `true` for events produced by **Send test event**. | FR-006 |
| `rawRef` | {orgId, eventId} | Pointer to the raw body in kvstore. | FR-017, FR-029 |
| `enrichment` | EnrichmentState | See §5. | FR-028, FR-033 |
| `notes` | []string | Explanations shown in detail, for example "No silence: missing service label", "Host x not allowed for enrichment", "3 labels dropped (limit 32)". ≤ 10 entries × 256 chars. | Story 4 scenario 6, FR-031 |
| `receivedAt` | RFC3339 | — | FR-028 |

**CommitRef**: `{ sha (7–64 hex), repositoryUrl, title?, author?, additions?, deletions?, pr?: {number, title, url} }`.

### Annotation mapping (one row per target org)

| Annotation column | Value |
|---|---|
| `org_id` | Target org (owning org first, then each `alsoPostTo` org that still exists) |
| `dashboard_uid`, `dashboard_id`, `panel_id` | empty / 0 (org-wide) |
| `user_id` | 0 (service identity) |
| `epoch`, `epoch_end` | `time`, `timeEnd` |
| `text` | Rendered one-liner, for example `payments-api v2.14.3 · fix retry budget (#4412) · +38/−12 · deployed by luis.m` (rewritten after enrichment) |
| `tags` | `change`, `change_kind:<kind>`, `service:<v>`, `env:<v>`, `change_source:<source.uid>`. Values normalised and truncated to 100 runes. |
| `data` | JSON document in [contracts/annotation-event.md](./contracts/annotation-event.md), kept under 60 KB |

The org-wide annotation's existing permission (`annotations:read` on `annotations:type:organization`) governs reads (FR-027). Retention follows `[annotations.api]` cleanup.

---

## 4. DeployWindow

kvstore namespace `changeevents.windows`, target org, key `<sourceUID>/<sha256hex(deploymentId)>`.

| Field | Type | Notes |
|---|---|---|
| `silenceId` | string | Alertmanager silence ID in that org |
| `deploymentId` | string | Plain value, for display |
| `openedAt` | RFC3339 | — |
| `endsAt` | RFC3339 | Always ≤ last `deploy.started` receipt + 2h |
| `eventId` | ULID | Event that last opened or extended the window |

**Silence (Alertmanager)**:
- Matchers: `{name: <label>, value: <v>, isEqual: true, isRegex: false}` for every event label except `change_*`. A `service` label is required.
- `startsAt` = now; `endsAt` = window `endsAt`.
- `createdBy` = `Change Events`.
- `comment` = `Created by change source <title> for deployment <id> — <link to event>`.

**Transitions**:

```text
(none) --deploy.started--> open(endsAt=now+w)
open   --deploy.started--> open(endsAt=now+w)        [silence still active]
open   --deploy.started--> open(new silence)          [silence expired manually or naturally]
open   --deploy.finished|failed--> (none)             [silence expired immediately]
(none) --deploy.finished|failed--> (none)             [no-op]
open   --endsAt passed--> (none)                      [Alertmanager expires; cleanup job deletes record]
open   --source disabled/deleted/purged--> (none)     [silence expired]
```

---

## 5. EnrichmentResult and EnrichmentState

**Cache entry**: kvstore org 0, namespace `changeevents.enrichment`, key `sha256hex(host|repoPath|sha)`.

| Field | Notes |
|---|---|
| `fetchedAt` | TTL 24h for success, 5 min for errors |
| `commit` | `{title, author, additions, deletions}` |
| `pr` | `{number, title, url}` or null |
| `error` | ≤ 2 KB provider body, with token values redacted, or a local reason (`not_allowed`, `timeout`) |

**EnrichmentState** on the event: `{status: pending | done | partial | failed | skipped, errors: [{sha, host, message}], updatedAt}`.
- `skipped` when enrichment is disabled at instance level or there are no commits.

---

## 6. InboundSource index

kvstore namespace `changeevents.inbound`, in each **target** org, key `<ownerOrgId>/<sourceUID>`.

| Field | Notes |
|---|---|
| `ownerOrgId`, `ownerOrgName` | — |
| `sourceName`, `title`, `type`, `labels` | Snapshot updated by the reconciler on each change |
| `state` | Mirrors the source state |

The `ChangeSource` reconciler (informer) maintains it:
- An org added to `alsoPostTo` gets an index entry.
- An org removed from `alsoPostTo` (or after purge) loses the entry, and its windows for that source are expired.

---

## 7. Raw delivery body

kvstore namespace `changeevents.raw`, owning org, key `<eventId>`. The value is the raw body as received; the content type is recorded in the event's `data.format`. Request headers are never stored (FR-029).

**Retention**: deleted by the hourly cleanup job when older than the API annotation `max_age`, or older than 90 days when that is unlimited.
