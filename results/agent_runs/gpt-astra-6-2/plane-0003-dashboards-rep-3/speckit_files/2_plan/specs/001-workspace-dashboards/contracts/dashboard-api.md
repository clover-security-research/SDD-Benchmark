# Dashboard HTTP and UI contracts

Proposed authenticated base `/api/workspaces/{slug}/dashboards/`. Use Plane session authentication, CSRF for mutations, UUIDs, JSON, ISO timestamps and existing pagination. All routes check workspace gate and current membership. Conceal inaccessible resources with 404. Return 403 for disallowed actions on visible boards, 400 for invalid configuration or limits and 409 for a stale revision. Multi-object updates succeed or roll back together.

| Relative route and verb | Input → result and access |
| --- | --- |
| GET / POST collection | List readable boards only. Active admin/member creates with name, description and icon → private board, owner, revision (201). |
| GET / PATCH / DELETE `{board}/` | Read metadata, capabilities, saved filters and safe widget definitions. Editor/owner updates name, display and filters. Owner/workspace admin deletes (204). Admin governance routes authorize directly, independently of board content access. |
| PUT `{board}/sharing/`, POST `{board}/transfer/` | Owner/admin replaces audience and grants or supplies new owner ID. Validate eligibility. Return governance metadata only. |
| POST `{board}/duplicate/` | Any reader → new private board ID (201). Copy from the saved definition, ignoring current browser overrides. |
| GET `{board}/project-options/` | Editor/owner → current owner's eligible project IDs and names only, including projects unavailable to the editor. |
| POST `{board}/widgets/`, PATCH / DELETE `{board}/widgets/{widget}/`, PUT `{board}/layout/` | Editor/owner supplies typed config or the grid coordinates keyed by widget ID and expected revision. Return updated revisions. Source credentials are write-only. |
| POST `{board}/results/` | Reader supplies optional session overrides and widget IDs → batch of typed results keyed by widget ID with computed time and availability. Overrides replace corresponding dashboard dimensions. Intersect effective dashboard filters with widget filters. |
| POST `{board}/widgets/{widget}/actions/{table,drill,csv,png}/` | Reader supplies same override object and optional validated bucket key. Enforce same scoped query and date interval. Drill returns paginated authorized work items for a bar/slice. Table returns tabular values. CSV uses ID, title, state, assignee, due date for contributing Plane items. External actions use timestamp/value/unit. PNG uses rendered widget. |
| POST `{board}/external/test/` | Editor/owner supplies proposed source settings and optional board-local widget ID. Header mutation is retain, replace or clear. Return status, redacted preview (max 4 KiB), numeric selection result or redacted error. One fetch operation, including validated redirects, with no reading-history mutation. |
| GET / POST `{board}/digests/`, PATCH / DELETE `{board}/digests/{id}/` | Editor/owner manages schedule, recipients and subject. Return next local/UTC occurrence and last send information. |
| POST `{board}/digests/{id}/send/` | Editor/owner submits idempotency key → 202 and run ID. Send to the configured subscribed list. Unsubscribe URL in each email opens a confirmation page and accepts idempotent anonymous POST for that digest/address. |
| PUT / DELETE `{board}/publication/`, POST `{board}/publication/rotate/` | Owner/admin enables, disables or rotates if allowed. Return state/anchor or 204 on disable. |
| GET `{board}/publication/`, POST `{board}/publication/embeds/` | Editor/owner copies active link or receives newly issued embed URL, iframe snippet and expiry. |
| Workspace settings and instance configuration | Workspace admin reads/updates dashboard settings under workspace settings API. Self-managed mode required for internal-source changes. Instance-admin API controls public and external flags independently. |

## Result representations

Number returns a scalar and unit. Bar, Line and Pie/Donut return ordered series and buckets, with opaque group keys on authenticated surfaces. Table returns column descriptors, authorized ordered rows and displayed-row count. External numbers include availability and optionally timestamped readings. Only editor-capable authenticated responses may include redacted last-attempt diagnostics. A saved credential is represented by a boolean and masked input. Omit source settings for other readers. Maintain distinct serializers for each audience.

## Anonymous contract

Serve HTML at `GET /dashboards/{anchor}` and `GET /embed/d/{token}`. Expose widget actions relative to either base at `/widgets/{publicWidgetKey}/{table,csv,png}`. Each action resolves the same live publication and checks current widget inclusion. Expired, retired, unpublished, gated or deleted resources return 404 without data. Use private/no-store HTTP responses and server-side caching. Embed HTML sets a frame-ancestors policy supporting the required wiki hosts and their supported custom domains (HTTPS ancestors), with the framing exception confined to this route.

Render only typed aggregate scalars, series, units, safe labels and displayed table counts. Use server-generated labels for widget titles and arbitrary user text, generic numbered labels for assignees and other free-form dimensions, and vetted enum/date labels where applicable. Expose external values with safe unit labels only. Use these same fields for all HTML, table views, CSV and PNG, including image labels and metadata. Ignore identity cookies for audience selection. Reject filters and drill actions. Return downloads directly through the authorized action endpoint.

## Browser interactions

List and detail live under the workspace Dashboards sidebar entry. Owners/admins get governance controls where authorized. Editors see grid controls, filters, project picker, source tests and digest forms. Readers can duplicate, download, view as table, drill into Plane charts and enter full screen. Presenter hides navigation and requests fresh authorized results every five minutes. Keep overrides in per-tab, board/user-scoped session state and discard on logout. Anonymous HTML provides only published actions. Settings separate instance capabilities from workspace sharing, sender display name and internal sources.
