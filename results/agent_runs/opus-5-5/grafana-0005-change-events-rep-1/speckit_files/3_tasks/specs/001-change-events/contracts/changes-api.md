# Contract: Reading changes (timeline, event detail, raw delivery, coverage)

**Feature**: `001-change-events` | Related: [annotation-event.md](./annotation-event.md), [research.md](../research.md) R9, R13, R15

These are App Platform custom routes in the `changeevents.grafana.app/v0alpha1` group. They are namespaced; the namespace is the org being read.

- **Authorization**: `annotations:read` with scope `annotations:type:organization` (or a wildcard) in that org (FR-027). No `changesources:*` permission is needed.
- **Cross-org**: requests for a namespace other than the caller's current org get `403`.

Base: `/apis/changeevents.grafana.app/v0alpha1/namespaces/{ns}`

## `GET changes`: timeline (FR-024, FR-025, FR-026)

| Query param | Type | Notes |
|---|---|---|
| `from`, `to` | epoch ms | Required; `to − from` ≤ 90 days |
| `service` | string, repeatable | OR across values. Includes unlabelled events from covering sources (see below). |
| `env` | string, repeatable | OR across values |
| `kind` | string, repeatable | One of the 7 kinds |
| `sourceUID` | string, repeatable | Optional |
| `q` | string | Case-insensitive substring over message, author, commit titles, PR titles, label values; ≤ 200 chars |
| `dashboardUID` | string | Optional; used for the "covering source" rule |
| `limit` | int | Default 100, max 500 |
| `continue` | string | Opaque continuation token |

**Covering rule (FR-018)**: when `service` is given, an event with no `service` label is included if its source has no `linkedDashboards`/`linkedFolders`, or if `dashboardUID` is one of them or sits in a linked folder.

**Implementation**: `annotations.Repository.Find` with `OrgID={ns org}`, `Tags=["change", …]`, `Type="annotation"`, using the caller's identity so annotation RBAC applies. It is followed by in-memory filtering for OR semantics, the covering rule and `q`. The page size to the store is bounded (≤ 5,000 rows per request); if that is exceeded, a `continue` token is returned.

**Response 200**:

```json
{
  "items": [ ChangeEventSummary ],
  "continue": "…" | null
}
```

`ChangeEventSummary` = `{ id, annotationId, kind, time, message, text, labels, source: {uid, title, type}, deploymentId, author, commits: [{sha, title, pr: {number, title, url}, additions, deletions}], test, enrichment: {status} }`

Items are sorted by `time` descending (newest first).

## `GET changes/{eventId}`: event detail (FR-028)

Returns the full `data` document from [annotation-event.md](./annotation-event.md) plus `annotationId` and `receivedAt`. `404` if no annotation in `{ns}` carries this event ID.

## `GET changes/{eventId}/raw`: View raw delivery (FR-028, FR-029)

- Resolves the event's annotation in `{ns}`; `404` if absent. Then reads kvstore `changeevents.raw` from `data.rawRef.orgId`.
- **Response 200**: `application/json` (the body as received) with `Content-Disposition: inline`. The frontend pretty-prints it.
- `410` if the raw body was already cleaned up.
- Request headers are never part of the response because they are never stored.

## `GET changes/coverage?dashboardUID=…`

**Response**: `{ "linked": true, "sources": [ { "uid": "…", "title": "…" } ] }`

Used by the dashboard loader to decide whether the Changes annotation is switched on automatically (FR-023). Requires dashboard read on that UID, plus annotation read.

## Copy as curl (FR-028), client-side contract

Shown only when the current org equals `data.source.ownerOrgId` (as a namespace) and `GET changesources` for `data.source.uid` succeeds, which requires `changesources:read`. The command is built on the client:

```bash
curl -X POST '<root_url>/apis/changeevents.grafana.app/v0alpha1/namespaces/<ns>/changesources/<name>/ingest/<ingestKey>' \
  -H 'Content-Type: application/json' \
  -H '<format event header, e.g. X-GitHub-Event: deployment>' \
  -H '<signature header>: <SIGNATURE_PLACEHOLDER>' \
  --data-binary @- <<'EOF'
<raw body>
EOF
```

- The secret and any valid signature are never included.
- The placeholder header name depends on the event format: `X-Hub-Signature-256`, `X-Gitlab-Token`, `X-Grafana-Signature` or `X-Grafana-Token`.

## Explore and annotation API compatibility (FR-019, FR-021, FR-026)

- Existing `GET /api/annotations?tags=change&tags=service:payments-api` and the Grafana datasource "Tags" annotation query return change events unchanged.
- Explore's annotations query with tag `change` works without modification.

## Grafana datasource annotation query type `changes` (FR-023)

New `GrafanaAnnotationType.Changes` in `public/app/plugins/datasource/grafana/types.ts`:

```ts
interface GrafanaChangesAnnotationQuery {
  type: 'changes';
  service?: string;   // default '$service'
  env?: string;       // optional, e.g. '$env'
  kinds?: string[];
  q?: string;
}
```

Built-in definition added to dashboards that have a `service` variable:

```json
{
  "name": "Changes",
  "datasource": { "type": "grafana", "uid": "-- Grafana --" },
  "enable": true,
  "iconColor": "purple",
  "target": { "type": "changes", "service": "$service", "env": "$env" }
}
```

`env` is included only when an `env` variable exists. The datasource calls `GET changes` with `from`/`to` from the panel range and `dashboardUID` from the scene.
