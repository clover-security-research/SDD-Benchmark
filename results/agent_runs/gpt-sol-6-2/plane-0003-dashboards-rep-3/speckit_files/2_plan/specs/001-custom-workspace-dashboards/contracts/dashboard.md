# Dashboard Interfaces

## Authenticated application API

Use Plane session authentication and workspace slug routing. The proposed base is `/api/workspaces/{slug}/dashboards/`. Resource IDs are opaque. Apply workspace availability on all routes, derive capabilities on the server and conceal inaccessible resources with 404. Return 403 for forbidden operations on otherwise visible resources, 400 with field errors for invalid input, and 409 for revision conflicts. Mutation responses include updated revisions. Treat list, read and admin management as separate authorization decisions.

| Endpoint relative to base | Contract |
|---|---|
| `GET /, POST /` | List viewable board summaries. Members/admins create a private board. |
| `GET /manage/` | Admin-only management summaries with identifiers and sharing metadata, excluding configuration and data. |
| `GET/PATCH/DELETE /{id}/` | Read board and capabilities, edit metadata and saved defaults, or delete. Admin delete works independently of read permission. |
| `PUT /{id}/sharing/, POST /{id}/transfer/` | Owners/admins set mode and explicit grants, or transfer to an active member/admin. Return management metadata only to admin actors without read access. |
| `POST /{id}/duplicate/` | Any authorized viewer gets a private copy in the same workspace. |
| `GET /{id}/projects/` | Return the owner's current eligible project choices to eligible authors. |
| `POST /{id}/widgets/, PATCH/DELETE /{id}/widgets/{widget}/, PUT /{id}/layout/` | Manage typed widgets and atomically replace grid positions. Layout payload maps IDs to integer coordinates and dimensions. |
| `POST /{id}/results/` | Batch widget IDs and optional personal filter overrides. Return per-widget chart series, number, bounded table or external value/history, with freshness and safe status. Empty effective project sets produce empty Plane results. |
| `POST /{id}/widgets/{widget}/actions/{action}/` | View as table, PNG, CSV or validated drill-in where applicable. Recompute scope using current permissions and filter inputs. Drill-in takes a typed bucket ID and opens an authenticated work-item list that enforces the same filters. |
| `POST /{id}/external-test/` | Eligible author submits draft config with optional write-only header value or retained credential reference. Return test status and up to 4 KB of sanitized preview, with no secret echo. |
| `GET/POST /{id}/digests/, PATCH/DELETE /{id}/digests/{digest}/` | Author-only configuration. Return cadence, recipients and next run. Require owner-data disclosure acknowledgement when saving recipients. |
| `POST /{id}/digests/{digest}/send/` | Require current acknowledgement and idempotency key. Return 202 and run ID for full subscribed-list delivery. |
| `PUT /{id}/publication/, POST /{id}/publication/rotate/` | Eligible owner or admin manages publication subject to both policies. |
| `GET /{id}/publication/link/, POST /{id}/publication/embeds/` | Eligible owner/editor obtains current page link or new iframe code with explicit expiry. |

Settings use workspace and instance settings namespaces with the matching admin checks. Plane CSV includes work-item ID, title, state, assignee and due date and neutralizes spreadsheet formula inputs. External CSV conveys numeric values and timestamps where applicable. All authenticated actions evaluate current policy and project membership before using cached data.

## Anonymous and email interfaces

- Serve page and iframe via separate `apps/space` routes. Use credential-specific anonymous JSON and PNG routes. Check current workspace availability, instance/workspace policy, active publication generation, owner eligibility, current scope generation and embed expiry before reading the cached projection. A missing or revoked grant yields 404. Use scoped iframe response policies on the embed route and revocable responses without shared HTTP caching.
- Anonymous payloads contain safe widget display labels, layout, aggregate series, totals and table row counts. Use generic labels for user-entered or person-based groupings, collapse person-based groups and exclude raw config, source status, row detail and identifying fields. PNG uses the same projection. Public UI exposes aggregate download only.
- Send multipart digest email using workspace sender display name, configured subject, light-mode PNG for each widget, inline numbers and one CSV per Table. All recipients receive the same snapshot content and individual unsubscribe links. A tokenized confirmation page submits an idempotent unsubscribe action scoped to one subscription. Avoid recipient addresses or token values in logs.
