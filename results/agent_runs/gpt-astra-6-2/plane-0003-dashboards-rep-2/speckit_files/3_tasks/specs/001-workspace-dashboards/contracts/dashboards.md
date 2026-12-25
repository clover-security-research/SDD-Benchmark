# Dashboard interfaces

Proposed app routes are relative to `/api/workspaces/{slug}/dashboards/`. Require authenticated active workspace membership and an enabled feature. Requests use JSON, ISO timestamps, UUID resource IDs and the repository’s session/CSRF conventions. Return 201 on create, 204 on deletion, 400 with field or limit on invalid input, 409 on revision conflict, 403 for a disallowed action on a visible object and 404 for inaccessible report reads. Limit or validation failures leave the prior configuration intact.

| Method and relative path | Caller and behavior |
|---|---|
| GET / collection, POST / collection | List only accessible summaries. Create a named private board for member/admin. |
| GET, PATCH, DELETE `{board}/` | Read saved definition with audience-appropriate fields. Owner/editor edits content with expected revision. Owner/admin may delete. |
| PUT `{board}/access/`, POST `{board}/transfer/` | Owner/admin sets mode and grants or transfers to eligible user. Return management metadata only. |
| POST `{board}/duplicate/` | Any viewer. Return new private board ID and ownership, with independent widget IDs and usable destination-bound settings. |
| GET `{board}/project-options/` | Owner/editor only. Return minimal IDs and display names of active owner projects, regardless of editor membership. |
| POST `{board}/widgets/`, PATCH or DELETE `{board}/widgets/{id}/`, PUT `{board}/layout/` | Owner/editor. Use discriminated widget schemas, return revised board version. Layout accepts complete placements in one transaction. Validate axes against chosen measure and chart type. |
| POST `{board}/results/` | Any viewer. Accept requested widget IDs and optional session filter values overriding corresponding saved defaults. Apply widget constraints afterward. Return per-widget typed results, measurement time, availability and revision. |
| POST `{board}/widgets/{id}/table/`, `drill-in/`, `export/` | Any viewer. Accept same filters, typed group selection for bar/slice, and CSV or PNG format where applicable. Resolve fresh permissions. Return paginated scoped items or a scoped attachment. |
| POST `{board}/external-test/` | Owner/editor. Supply proposed config and optionally a board-owned widget ID for retained secret. Execute one read, return status and masked UTF-8 excerpt ≤4 KiB when available. Omitted secret preserves current binding, explicit null clears, supplied value replaces. Return only header presence on later reads. |
| GET, POST `{board}/digests/`, GET/PATCH/DELETE `{board}/digests/{id}/` | Owner/editor. Schedule, recipient list and last send are editor-only. |
| POST `{board}/digests/{id}/send-now/` | Owner/editor. Client idempotency key. Return 202 and run ID immediately. Self-only recipients provide inbox preview through this same operation. |
| POST or DELETE `{board}/publication/`, POST `{board}/publication/rotate/` | Owner/admin. Publishing requires all gates enabled. Return active anchor on enable/rotate. Withdrawal retires all hosted access. |
| GET `{board}/publication/`, POST `{board}/publication/embeds/` | Owner/editor can copy active URL and obtain iframe URL/code plus expiry. Return unavailable while unpublished. |

**Report payloads.** Plane-data settings accept one or more owner-picker project IDs, count/estimate/cycle progress, date range, priority, assignee and label predicates. Dimensions are state, state group, priority, assignee, label, cycle, module and created/completed date. Number returns scalar; Bar/Line/Pie/Donut return labeled groups and values; Table returns chosen columns and at most 50 displayed items with stable ordering. App CSV contains contributing item ID, title, state, assignee and due date, including contributors beyond the display cap. View as table and drill-in reuse the effective query, including selected group. External actions return timestamped numeric readings and unit. Stream CSV using repository escaping conventions. PNG renders the same filtered figure.

**Management UI.** Settings → Dashboards exposes workspace public policy, sender display name and self-managed internal source approvals to workspace admins. Use a separate workspace-admin settings API and the existing instance-admin configuration API for the public/external switches. Protect all writes server-side. Show Dashboards in the gated workspace sidebar. Offer drag/resize, local filters, widget actions and presentation only where appropriate to the audience.

## Anonymous HTTP contract

Serve `/dashboards/{anchor}` and `/embed/d/{token}` without authentication. The embed uses the presentation-only shell with a route-specific frame policy. Under `/api/public/dashboards/{kind}/{credential}/` (kind page or embed), provide GET for board, widgets/{id}, and widget table/PNG/CSV. Verify credential kind, generation, expiry, policy and widget membership on **every** route. Use aggregate field allowlists even on cache hits.

Example public Table payload for ten contributing items:

```json
{"type":"table","row_count":10}
```

Public table view and CSV contain only the displayed aggregate (here one count), PNG shows the same figure. For grouped charts emit approved display labels and values only, replacing contact identifiers with non-contact labels. Use neutral labels if a name contains an address. Exclude item IDs/titles, raw rows, comments, contact fields, source details, diagnostics, filter metadata, internal IDs of contributors, drill-in and mutation links, including from HTML hydration and error bodies. External figures may expose displayed numeric values/unit and a generic warning. Keep snapshot blobs private. Unknown, withdrawn, wrong-board and expired credentials return a uniform unavailable response without data.

Use a separate anonymous unsubscribe URL with an opaque random token. GET shows a confirmation form, POST records idempotent suppression for that single digest/address and returns a generic receipt. Email scanners opening the link cannot unsubscribe by GET.
