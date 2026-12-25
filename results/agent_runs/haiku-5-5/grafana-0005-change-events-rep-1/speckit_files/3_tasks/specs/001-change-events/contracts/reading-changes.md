# Contract: Reading Changes

**Feature**: `001-change-events` | **Consumers**: dashboards (Changes annotation), Changes drawer, Explore, alert rule detail, Silences page | **Spec**: FR-028 to FR-034, FR-055, FR-058, US3, US4, US5

## 1. Annotation query: built-in "Changes"

A built-in annotation query added to the dashboard's annotation list. It uses the existing annotations API (`GET /api/annotations`) with these parameters:

| Parameter | Value |
| --- | --- |
| `tags` | `change`, plus `service:${service}` when the dashboard has a service variable |
| `matchAny` | `false` |
| `type` | `annotation` |
| `from`, `to` | The current dashboard time range (handled by the annotation runner) |

Rules:
- Switched on by default for new dashboards that have a service variable (FR-028, US3.3). Existing dashboards keep their setting.
- Markers appear only for events whose `service:` tag equals the variable's current value (US3.1).
- Viewers see markers with no extra role (US3.2, SC-008). Only `annotations:read` is required.
- Editing the dashboard is required to add or change the query (FR-058).

Frontend location: the built-in set in `public/app/features/dashboard-scene/serialization/annotations.ts`, with the new-dashboard default applied where new dashboard scenes are created.

## 2. Tag scheme for change annotations

| Tag | Meaning |
| --- | --- |
| `change` | Marks the annotation as a change event (used by Explore and the built-in query) |
| `kind:<kind>` | Event kind, for example `kind:deploy.finished` |
| `service:<name>` | Service label. Omitted when the event has no service (FR-024) |
| `env:<name>` | Environment label |
| `source:<uid>` | Source identifier |
| `test:true` | Present only on test events |

Tags are stored as `key:value` strings, matching how annotation tags are already filtered.

## 3. Changes drawer

- Opened from a toolbar action next to the time picker on dashboards, and from Explore (FR-029).
- Lists change events in the current time range only.
- Filters: the dashboard's `service` and `env` variables (when present), and a free-text filter applied to message and labels.
- Opening the drawer sends an analytics event with no names or labels (FR-063).

## 4. Event detail view (FR-032 to FR-034)

Opened from a marker or a drawer row. Shows, for all annotation readers:
- message, kind, labels, source name, time received
- commit title, author, pull request number and title, additions and deletions, for each enriched commit
- enrichment error text (first 2 KB) when enrichment failed (US4.2)

Shown only to users who can read change sources:
- "View raw delivery": exact received body, formatted as JSON when it parses, shown as text otherwise
- "Copy as curl": a ready-to-run command that re-sends the delivery to the ingest URL

Rules for the copied command:
- Never includes the signing secret or enrichment token (FR-033).
- For signed formats (GitHub, GitLab, Generic), the command contains a placeholder for the signature header with a note that the user must add their own signature (spec Assumptions).
- For Argo CD, the command contains the ingest URL, which is the credential (FR-014).

Data source: `GET /api/change-sources/{uid}/events/{annotationId}/detail` (readable only with change-source read permission). The endpoint returns `rawBody`, `commitRefs`, `enrichment`, `enrichmentError` from `change_event_detail`.

```json
{
  "annotationId": 12345,
  "sourceUid": "7f3c2b1e9a0d4c6f8e2b1a9d3c5e7f10",
  "format": "github",
  "rawBody": "{\"action\":\"created\", ...}",
  "commitRefs": [{ "host": "github.com", "repository": "acme/payments", "sha": "abc123" }],
  "enrichment": [{ "sha": "abc123", "title": "Fix retry", "author": "jdoe", "additions": 12, "deletions": 3, "pullRequest": { "number": 418, "title": "Retry on 503" } }],
  "enrichmentError": null
}
```

Users without change-source read permission get `403` from this endpoint, and the UI hides the raw-delivery and copy-as-curl actions (FR-034).

## 5. Alert rule detail panel (FR-030, US4.5)

- Panel title: "Changes in the last 6h".
- Source: the rule's `service` label. The panel is hidden when the rule has no service label.
- Query: change annotations from the last 6 hours tagged `change` and `service:<label>`.

Location: `public/app/features/alerting/unified/` (read that directory's `AGENTS.md` before editing).

## 6. Explore (FR-031, US4.6)

- The annotations query type in Explore accepts the `change` tag and returns matching change events.
- Changes are not drawn on the Explore graph by default in the first release (spec Assumptions, open question 2).

## 7. Silences page link (FR-051, US5.5)

- Silences created by this feature show the comment `Created by change source <name> for deployment <id>`.
- The comment links to the change event detail when the change annotation ID is known. The link is a route into the Changes drawer for that annotation.

## 8. Feature toggle gating (FR-055)

- With `grafana.changeEvents` off: no Changes built-in query is offered, no Changes drawer action appears, no alert-rule panel appears, and the management and ingest routes are not registered.
- Existing annotations stay visible when the toggle is off, because they are ordinary annotations.
