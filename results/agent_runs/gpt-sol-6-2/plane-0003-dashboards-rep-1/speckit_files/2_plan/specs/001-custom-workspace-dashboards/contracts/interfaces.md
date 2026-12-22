# Dashboard interface contracts

These are proposed app endpoints. Use existing UUID serialization, pagination and workspace error conventions. The workspace base is `/api/workspaces/{slug}/dashboards/`. Mutations to authored report state take the current revision and return the new revision. Stale writes return 409, validation failures return field errors and unavailable dashboard reads return 404. Every request checks the current workspace flag.

| Relative path and method | Contract |
|---|---|
| `GET /`, `POST /` | List readable dashboards and create private dashboards. Supply administrative management metadata separately for eligible admins, without widget payloads. |
| `GET/PATCH/DELETE {id}/` | Read details, update authorized metadata and saved filters, or delete with owner/admin authority. |
| `POST {id}/transfer/`, `GET/PUT {id}/grants/` | Transfer to an eligible workspace admin/member. Owners and admins manage visibility and editor/viewer assignments. |
| `POST {id}/duplicate/`, `GET {id}/projects/` | Return new private dashboard ID. Return current owner projects to authorized editors. |
| `PUT {id}/layout/`, `POST {id}/widgets/`, `PATCH/DELETE {id}/widgets/{widget}/` | Save layout atomically and validate type-specific configurations. Rejected 25th widget leaves existing state intact. |
| `POST {id}/results/` | Accept personal filter overrides. Return revision and per-widget result, type, render metadata and available actions. Return independent widget error states. |
| `POST {id}/widgets/{widget}/actions/{action}/` | Accept personal override and optional validated bucket selector. Return table representation, scoped work-item drill-in, PNG or CSV according to widget capabilities. Chart view-as-table returns chart values. Plane CSV includes ID, title, state, assignee and due date. External CSV contains displayed readings. |
| `POST {id}/external-test/` | Owner/editor submits draft connection details or an approved source reference. Return status when available and a redacted preview from the first 4 KB. Config reads expose only credential presence. Failed refresh diagnostics are sanitized and bounded. |
| `GET/POST {id}/digests/`, `PATCH/DELETE {id}/digests/{digest}/`, `POST {id}/digests/{digest}/send-now/` | Manage schedule and subscriptions. Send now returns an accepted run ID using a manual idempotency key and targets all subscribed recipients. |
| `GET/PUT/DELETE {id}/publication/`, `POST {id}/publication/{rotate-or-embed}/` | Eligible actors read or change publication state. Owner/admin enable, disable or rotate. Owner/editor obtains active public URL and generates an expiring iframe URL. |

Widget configuration includes type, title and geometry. Plane-data settings carry project IDs, measure, filters, grouping/axes and selected columns where applicable. External settings carry source reference, numeric path, unit and refresh interval. Filter values use workspace-validated IDs and bounded ISO date ranges. Table and drill-in reads use existing list pagination patterns. Export responses use appropriate content types and sanitize filenames and CSV cells.

Anonymous Space routes are `/dashboards/{token}` and `/dashboards/embed/{token}`. The corresponding endpoints under `/api/public/dashboards/` expose aggregate metadata, results and widget actions using the same current-token authorization. Anonymous table widgets show matching row counts. View as table, PNG and CSV use aggregate projections, including redacted contact-bearing labels. Anonymous actions accept no filter overrides or drill-in selectors. Invalid, revoked and expired tokens return an unavailable response. An individual digest unsubscribe link opens a confirmation page whose POST suppresses future sends idempotently without requiring authentication.

Workspace and instance settings extend the corresponding existing authenticated settings surfaces. The workspace UI exposes feature availability, public policy, sender name and self-managed internal source controls to eligible administrators. Instance admin controls independently gate public dashboards and external metrics.

The web dashboard shows viewer actions according to current capabilities, displays filter overrides separately from the save-defaults action and hides navigation in fullscreen. Digest configuration states before save that the owner's scope is used and table rows are attached. Public pages and embeds expose readonly widgets and aggregate actions only. Active loaded pages get the unavailable state on the next denied request.
