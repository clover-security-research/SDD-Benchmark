# Contract: Reading changes (timeline API, annotation query, UI surfaces)

## Timeline API

**Endpoint**: `GET /api/change-events/timeline`
**Auth**: signed in + `annotations:read` with scope `annotations:type:organization` (FR-024). No new read
permission. 404 when toggle off.
**Implemented in**: `pkg/services/changeevents/api.go` → `annotations.Repository.Find` with
`Type: "annotation"` (org-level), `Tags: ["change", …]`, `MatchAny: false`, then reshaped from `data`.

| Param | Type | Meaning |
|---|---|---|
| `from`, `to` | epoch ms | time range (required) |
| `service` | string, repeatable | matches tag `service:<v>`; **also** returns events with no `service` label from sources that feed the given service (FR-020) — see below |
| `env` | string, repeatable | tag `env:<v>` |
| `kind` | string, repeatable | tag `change_kind:<v>` |
| `source` | string, repeatable | tag `change_source:<uid>` |
| `query` | string | case-insensitive substring on text, labels, author, PR title (server-side, post-filter) |
| `dashboardUID` | string | when set, sources linked to this dashboard (or its folder) are included even without `service` |
| `limit` | int ≤ 1000, default 100 | |

"Sources that feed a service" (for events without a `service` label) = sources whose
`default_labels.service` equals the value, plus sources linked to `dashboardUID` directly or through its
folder. Implementation: one tag query for `service:<v>`, one query per such source for
`change_source:<uid>` events lacking a `service:` tag, merged and sorted by time.

**Response**:

```json
{
  "events": [{
    "uid": "…", "annotationId": 123, "time": 1765620000000,
    "kind": "deploy.finished", "message": "payments-api v2.14.3", "summary": "payments-api v2.14.3 · fix retry budget (#4412) · +38/−12 · deployed by luis.m",
    "deploymentId": "…", "author": "luis.m",
    "labels": {"service":"payments-api","env":"prod"},
    "links": [{"title":"…","url":"https://…"}],
    "commits": [{"repoUrl":"…","sha":"…"}],
    "enrichment": {"status":"ok","commits":[{"sha":"…","title":"…","author":"…","additions":38,"deletions":12,"pr":{"number":4412,"title":"fix retry budget","url":"https://…"}}]},
    "source": {"uid":"…","name":"payments-ci","orgId":1},
    "format": "github", "verified": true, "receivedAt": "…",
    "windowStatus": {"state":"opened"},
    "droppedLabels": [],
    "rawAvailable": true
  }]
}
```

`rawAvailable` is true only when the caller has `changesources:read` in the org; the raw body itself is
**never** in this response — it is fetched via `GET /api/change-events/events/:uid/raw`
(contracts/management-api.md), FR-028/FR-030.

## Existing annotations API (unchanged, FR-058)

`GET /api/annotations?tags=change&type=annotation` returns change events as ordinary annotations (used by
Explore's Annotations query, US2-AC7). `data.changeEvent` contains normalised fields only.

## Built-in "Changes" annotation query (frontend contract)

- `public/app/plugins/datasource/grafana/types.ts`: `GrafanaAnnotationType.Changes = 'changes'`; query
  shape `{ type: 'changes', service?: string, env?: string, sources?: string[] }`, defaults
  `service: '$service'`, `env: '$env'` (only if variable exists).
- Executed by the Grafana datasource against the timeline API; converted to annotation frames
  (`time`, `text`=summary, `tags`, `color` by kind: started=blue, finished=green, failed=red,
  rollback=orange, others=purple).
- Default annotation definition added to new dashboards with a `service` variable and to dashboards linked
  to a source (directly or via folder) when loaded (dashboard-scene serialization), name "Changes",
  `enable: true`, `builtIn: 0` so Editors can remove it (FR-025).

## UI surfaces

| Surface | Location | Data | Permission gate |
|---|---|---|---|
| Changes drawer | dashboard toolbar + Explore toolbar | timeline API with dashboard `service`/`env`, time range, free-text | `annotations:read` |
| Event detail | drawer item / marker click | timeline event; "View raw delivery", "Copy as curl" only if `rawAvailable` | raw: `changesources:read` |
| Alert rule "Changes in the last 6h" | rule viewer (`public/app/features/alerting/unified/components/rule-viewer/`) | timeline API `service=<rule label>`, `from=now-6h` | `annotations:read` |
| Admin: Change events | Administration → General → Change events | management API | `changesources:read` (page), write actions gated by `changesources:write` |

All delivery-supplied strings are rendered as text nodes; raw body shown in a read-only code block
(pretty-printed when valid JSON, otherwise verbatim); links rendered only for `http:`/`https:`.
