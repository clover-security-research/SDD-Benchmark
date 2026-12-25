# Contract: Reading change events

**Feature**: `001-change-events` | **Spec**: FR-022 to FR-029 | **Data**: [data-model.md](../data-model.md) §3

Change events are read through two existing surfaces and one new detail view. No new read permission is introduced (FR-022).

## 1. Built-in Changes annotation (dashboards)

- A built-in annotation query named **Changes** is added beside the existing "Annotations & Alerts" built-in (FR-023).
- It is enabled by default for a new dashboard that has a service variable. It shows changes whose `service` label matches the dashboard's service variable (FR-023), within the time range being viewed.
- It runs through the existing annotation query path with these parameters:

```text
type=annotation
tags=change
tags=service:${service}          # from the dashboard's service variable
from=<range start, ms>
to=<range end, ms>
```

- A viewer who can read annotations sees these markers with no change-source permission (FR-022, User Story 2 scenario 4).

## 2. Changes drawer (dashboards and Explore)

- A drawer opened from a button next to the time picker (FR-024). It is filtered by the dashboard's `service` and `env` variables and has a free-text filter.
- It reads the annotation endpoint with the same `change` tag and, for the detail, the change event's sidecar fields (below).

### Filters (FR-029)

| Filter | Source |
|---|---|
| service | `service:<value>` tag |
| environment | `env:<value>` tag |
| kind | `kind:<value>` tag |
| time range | `from` and `to` |
| free text | matched against the message and the author |

## 3. Explore (annotations query type)

- Change events are searchable in Explore through the annotations query type with the `change` tag (FR-028, User Story 3 scenario 5). This requires no new backend work beyond the `change` tag.
- Changes are not overlaid on Explore graphs by default (spec Assumption, open question 2).

## 4. Alert rule detail: "Changes in the last 6 hours" (FR-025)

- A panel on the alert rule detail page that shows changes for the rule's `service` label over the last 6 hours.
- The query is the same annotation query with `tags=change` and `tags=service:<rule service label>` and `from = now - 6h`.
- A rule without a `service` label shows an empty state, not all changes.

## 5. Change event detail

Opened from a marker or from the drawer. Reads the annotation and its sidecar.

| Field | Source | Requirement |
|---|---|---|
| Message | annotation `text` | FR-026 |
| Author | sidecar `author` (enrichment or delivery) | FR-026 |
| Commit and pull request | sidecar `enrichment`: title, author, number, additions, deletions | FR-026, User Story 3 scenario 1 |
| Labels | annotation `tags` | FR-026 |
| Source name | sidecar `source_uid` resolved to the source title | FR-026 |
| Time Grafana received it | sidecar `received_at` | FR-026 |
| Enrichment error | sidecar `enrichment` error, first 2 KB | FR-026, FR-034 |
| Kind | sidecar `kind` | FR-019 |

### Actions

| Action | Behaviour | Requirement |
|---|---|---|
| View raw delivery | Shows the stored delivery body pretty-printed, exactly as received. Reads `change_delivery.body` through the delivery id. | FR-027, User Story 3 scenario 2 |
| Copy as curl | Produces a command that re-sends this delivery to the source's ingest address and creates a new change event (User Story 3 scenario 3). | FR-027 |

How the command is built, per format:

- **GitHub and Generic**: the server builds the command when the user clicks. It recomputes the signature from the stored body and the current signing secret, so the command is valid. The HMAC output reveals nothing about the secret. A Generic command gets a fresh timestamp, because the stored timestamp is outside the 5-minute window.
- **GitLab**: the token header *is* the signing secret. The command therefore contains the placeholder `$CHANGE_SOURCE_SECRET`, and the user fills it in from their own copy of the secret. The secret never reaches the browser.
- **Argo CD**: the route token is part of the ingest address and is the credential. The command includes the address, so the action is shown only to users with source-read permission (FR-051). Decision, not in the spec; flagged for review.

Copy as curl is a server-built response. It is not built in the browser from stored fields.

## 6. Response shapes

Change events are returned as annotations (existing annotation response). The detail adds the sidecar fields in one object keyed by the annotation id. Exact field names are fixed when the detail endpoint is written; the fields are those in the table above.
