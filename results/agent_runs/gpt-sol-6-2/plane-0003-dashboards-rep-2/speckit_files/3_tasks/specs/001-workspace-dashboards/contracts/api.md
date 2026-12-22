# Dashboard API Contract

Signed-in routes are relative to the app API prefix at `/workspaces/{slug}/dashboards/`. Public routes are relative to the Space API prefix. Use existing session, tenant and CSRF conventions. UUIDs identify dashboard, widget and digest records.

| Method and path | Request and result | Capability |
| --- | --- | --- |
| GET, POST collection | List visible dashboards and management-only entries with administrative metadata. Create from name, description and icon. | Active workspace user for list, admin/member for create |
| GET, PATCH, DELETE `{id}/` | View configuration and capabilities, patch details/saved filters, or delete. Management-only details expose only administrative metadata. | View, edit or manage respectively |
| PUT `{id}/access/` | Set sharing mode, grants and optional transfer target. | Manage |
| PUT `{id}/widgets/` | Atomic widget and grid configuration update, return new revision. | Edit |
| GET `{id}/projects/` | Current owner-eligible project choices. | Edit |
| POST `{id}/duplicate/` | Create caller-owned private copy and return new ID. | View |
| POST `{id}/results/` | Viewer personal filter document and optional widget IDs. Return typed values, series, rows and freshness/warning state. An omitted filter document uses saved defaults. | View |
| POST `{id}/widgets/{widget}/actions/{action}/` | Filter document and optional selected group key. Return table, PNG, CSV or paged drill-in. | View |
| POST `{id}/widgets/{widget}/source-test/` | Proposed endpoint/header/path and credential operation. Return HTTP status and sanitized excerpt if available. Support unsaved widgets via a collection-level test with dashboard edit permission. | Edit and external metric policy enabled |
| GET, POST `{id}/digests/`, PATCH/DELETE `{id}/digests/{digest}/` | Read or manage recurrence, recipients and sender-facing scope disclosure. | Edit |
| POST `{id}/digests/{digest}/send/` | Request ID for idempotency and optional editor preview inclusion. Return queued occurrence ID. | Edit |
| GET, POST `{id}/publication/` | Read active link/embed, or perform enable/rotate/disable. | Edit to read, manage to mutate |
| GET, PATCH workspace dashboard settings | Return or change workspace policy. Apply existing instance settings API to instance switches. | Workspace or instance admin, respectively |

Configuration writes supply the last observed revision. Invalid fields return 400, stale revisions return 409, forbidden actions on accessible records return 403, and inaccessible or mismatched records return 404. Return a transient error for unavailable computation. A valid zero-project scope returns an empty successful result. Chart group keys are interpreted against the current scoped selection. Plane CSV includes permitted ID, title, state, assignee and due date fields with spreadsheet-safe escaping. External CSV/table uses time and value.

Public GET `/dashboards/public/{token}/` and `/dashboards/embed/{token}/` return curated metadata, grid positions and aggregate results. Related `widgets/{widget}/{table|png|csv}/` GET actions apply the same live gate every time. Return an unavailable response for unknown, revoked, expired or denied tokens. Public tables expose counts, public external widgets expose aggregate values and permitted time buckets, and anonymous output uses allowlisted labels and fields. Grant iframe embedding only on the dedicated public embed surface.

Public `/dashboard-digests/unsubscribe/{token}/` GET displays confirmation. POST idempotently suppresses that recipient for the token's digest. Tokens expose neither recipient identity nor email. Token-bearing URLs and credential values are excluded from telemetry.
