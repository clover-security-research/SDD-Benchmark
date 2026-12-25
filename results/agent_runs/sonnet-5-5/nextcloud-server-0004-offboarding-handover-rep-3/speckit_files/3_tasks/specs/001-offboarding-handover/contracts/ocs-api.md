# OCS API: Offboarding (authenticated)

Base: `/ocs/v2.php/apps/offboarding/api/v1`. All routes need `OCS-APIRequest: true`. Every route runs `PermissionService` before acting; responses use the standard OCS envelope. Failures: 400 validation, 401 unauthenticated, 403 not permitted, 404 not found or not visible, 409 cutoff already started.

## Plans
| Method | Path | Who | Purpose |
|---|---|---|---|
| POST | `/plans` | admins, offboarding admins, delegated user admins, team leads (if enabled) | Create or update the open plan for `leaverUid`. Body: `leaverUid`, `successorUid`, `lastWorkingDay`, `cutoffTime?`, `message?`, `confirmImmediate?`. If the day is today or past and `confirmImmediate` is not true, return 400 `immediate_confirmation_required`. |
| GET | `/plans` | admins, offboarding admins; others see plans they may view | List, filter by status |
| GET | `/plans/{id}` | viewers (FR-011) | Plan, steps, personal count and size only |
| PUT | `/plans/{id}` | as create | Change successor, date, cutoff time; 409 once executing |
| DELETE | `/plans/{id}` | as create | Cancel; 409 once executing |
| POST | `/plans/{id}/retry` | instance admins, offboarding admins | Retry a failed plan from the failed step |
| GET | `/plans/mine` | leaver | "My offboarding" summary |
| GET | `/plans/{id}/report` and `/plans/{id}/report.pdf` | creator, successor, offboarding admins, admins | Report data and PDF |
| GET | `/successors?search=` | plan starters | Enabled accounts except the leaver, "Me" first |

## Personal folders and notes (leaver only, refused with 409 after cutoff starts)
| Method | Path | Purpose |
|---|---|---|
| PUT / DELETE | `/plans/{id}/personal/{fileId}` | Mark / unmark a folder the leaver owns |
| GET | `/plans/{id}/personal` | The leaver's own marks (names allowed for the leaver only) |
| GET | `/plans/{id}/personal.zip` | Download all marked folders as one ZIP |
| PUT / DELETE | `/plans/{id}/notes/{fileId}` | Write or remove a note |
| GET | `/plans/{id}/notes/{fileId}` | Leaver and successor (successor reads through the preview mount) |

## Incoming shares
| POST | `/reshare/{shareId}` | The notified sharer re-shares the item with the successor in one action |

## Admin
| Method | Path | Who | Purpose |
|---|---|---|---|
| GET / PUT | `/settings` | admins, delegated group | `teamLeadsCanStart`, `defaultCutoffTime`, `oooTemplate`, `callbackAllowlist` |
| GET / POST | `/connectors` | admins, offboarding admins | List; create (response includes the secret once) |
| PUT / DELETE | `/connectors/{id}` | same | Edit, pause/resume (`state`), delete |
| POST | `/connectors/{id}/secret` | same | Rotate; new secret shown once; state unchanged |
| POST | `/connectors/{id}/test` | same | Send a test event |
| GET | `/connectors/{id}/events` | same | Delivery log, newest 500 |

## Command line
- `occ offboarding:plans [--status=]` lists plans.
- `occ offboarding:retry <planId>` retries a failed plan.
- `occ offboarding:connectors` lists connectors.

## Events (OCP, FR-045)
`PlanCreatedEvent`, `PlanUpdatedEvent`, `PlanCancelledEvent`, `CutoffStartedEvent`, `CutoffCompletedEvent`; each exposes plan id, leaver uid and successor uid.
