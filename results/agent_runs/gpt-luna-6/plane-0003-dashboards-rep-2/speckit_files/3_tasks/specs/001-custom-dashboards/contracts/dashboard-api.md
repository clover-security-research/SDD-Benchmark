# Custom Dashboard REST API Contract

This contract describes the proposed API consumed by `apps/web` and the public/embed page. Paths use the existing `/api/` prefix and workspace slug conventions. All authenticated endpoints use the existing Plane authentication and workspace permission context. The implementation should annotate the resulting DRF routes with drf-spectacular.

## Shared rules

- UUIDs identify dashboards, widgets, collaborators, digests, and recipients.
- Workspace-scoped endpoints resolve the slug and require an active workspace membership. Dashboard access is then checked against owner/admin, collaborator, and `access_level` policy.
- Plane-data aggregation intersects widget project IDs with the current viewer's active project memberships on every request. Empty intersections return empty aggregates without inaccessible project names.
- Owner-only render mode is used for digest, public, and embed snapshot generation; public/embed serializers expose aggregates only.
- `external_header` is write-only. Responses may return `has_external_header: true`; omitting the header in a PATCH preserves the encrypted value. It is never returned to viewer, public, digest, or embed callers.
- Invalid input returns `400`; unauthenticated access to authenticated routes returns `401`; unauthorized dashboard access returns `403` or non-disclosing `404` according to existing Plane endpoint conventions; expired, revoked, malformed, or disabled public/embed tokens return `404`.

## Authenticated workspace endpoints

| Method and path | Contract |
|---|---|
| `GET /api/workspaces/{slug}/dashboards/` | List dashboards visible to the caller; return dashboard summary and caller role. |
| `POST /api/workspaces/{slug}/dashboards/` | Create dashboard. Body: `name`, optional `description`, `icon`, `access_level`, `default_filters`. Creator becomes owner; access defaults to `private`. |
| `GET /api/workspaces/{slug}/dashboards/{dashboard_id}/` | Return dashboard metadata, saved layout/configuration, collaborators visible to caller, and caller's role. Does not include computed Plane data or external credentials. |
| `GET /api/workspaces/{slug}/dashboards/{dashboard_id}/projects/available/` | Return projects available for widget configuration, based on the dashboard owner's current project memberships, not the requesting editor's access. |
| `PATCH /api/workspaces/{slug}/dashboards/{dashboard_id}/` | Update metadata/default filters/access level. Owner/admin-only fields are enforced server-side. |
| `DELETE /api/workspaces/{slug}/dashboards/{dashboard_id}/` | Delete dashboard. Owner or workspace admin only. |
| `POST /api/workspaces/{slug}/dashboards/{dashboard_id}/transfer/` | Body: `owner_id`. Owner or workspace admin only; target must be active in the workspace. |
| `POST /api/workspaces/{slug}/dashboards/{dashboard_id}/duplicate/` | Duplicate visible dashboard into the caller's ownership, copying widget configuration including external settings but excluding source collaborator/share tokens/digest recipients. Enforce the 24-widget cap. |
| `GET /api/workspaces/{slug}/dashboards/{dashboard_id}/data/` | Return computed widget values for current viewer using saved defaults overlaid by caller filters and request filters. `view=table` returns the same authorized result in table form. Supports page refresh; never trusts a client-supplied project access set. |
| `PUT /api/workspaces/{slug}/dashboards/{dashboard_id}/layout/` | Atomically replace widget layout coordinates. Body: `widgets: [{id, x, y, w, h}]`; validate 12-column bounds and ownership/editor role. |
| `PUT /api/workspaces/{slug}/dashboards/{dashboard_id}/filters/` | Save the caller's private filter preference. This endpoint never changes dashboard defaults. |
| `POST /api/workspaces/{slug}/dashboards/{dashboard_id}/widgets/` | Create configured widget. Validate widget type/config/project scope and reject a 25th widget. |
| `PATCH /api/workspaces/{slug}/dashboards/{dashboard_id}/widgets/{widget_id}/` | Update title/config/layout. For external metrics, accept write-only `external_header`; omission preserves existing credential. |
| `DELETE /api/workspaces/{slug}/dashboards/{dashboard_id}/widgets/{widget_id}/` | Remove widget. |
| `POST /api/workspaces/{slug}/dashboards/{dashboard_id}/widgets/{widget_id}/external-test/` | Editor-only source test. Body includes URL, optional write-only header, JSON path. Response: status, parsed numeric result if found, and at most 4 KB response excerpt. Apply production URL, redirect, timeout, and body policies. |
| `GET /api/workspaces/{slug}/dashboards/{dashboard_id}/widgets/{widget_id}/export.csv` | Download the widget's authorized underlying Plane-data rows; table display remains capped at 50 rows, while CSV export follows the full widget query. Columns include ID, title, state, assignee, due date. External metrics and public contexts are not exportable as work items. |
| `GET /api/workspaces/{slug}/dashboards/{dashboard_id}/widgets/{widget_id}/export.png` | Download an image of the widget rendered from the current viewer-authorized result. |
| `POST /api/workspaces/{slug}/dashboards/{dashboard_id}/widgets/{widget_id}/drill/` | Body identifies chart series/point and filters. Return an app work-item list URL or equivalent filtered-list parameters after reapplying viewer project scope. |
| `GET /api/workspaces/{slug}/dashboards/{dashboard_id}/collaborators/` | List grants visible to owner/editors. |
| `PUT /api/workspaces/{slug}/dashboards/{dashboard_id}/collaborators/` | Replace specific-people viewer/editor grants. Editor role is restricted to eligible workspace admins/members; public permission cannot be changed here. |
| `POST /api/workspaces/{slug}/dashboards/{dashboard_id}/public/enable/` | Owner or workspace admin enables public access if instance and workspace settings permit. Returns active public URL and embed code; token is shown only when issued. |
| `POST /api/workspaces/{slug}/dashboards/{dashboard_id}/public/rotate/` | Owner or workspace admin rotates active link token and revokes its predecessor. |
| `POST /api/workspaces/{slug}/dashboards/{dashboard_id}/public/disable/` | Owner or workspace admin disables public access and revokes public/embed grants; subsequent public reads fail immediately. |
| `POST /api/workspaces/{slug}/dashboards/{dashboard_id}/embeds/` | Owner/editor issues an embed grant valid for 365 days. Editors may copy an embed code but cannot enable/disable/rotate public access. |
| `GET /api/workspaces/{slug}/dashboards/{dashboard_id}/digests/` | List digest settings for owner/editor. |
| `POST /api/workspaces/{slug}/dashboards/{dashboard_id}/digests/` | Create a schedule and recipients. Enforce at most five digests, valid frequency/timezone, at least one eligible recipient, and at most 20 external addresses. |
| `PATCH /api/workspaces/{slug}/dashboards/{dashboard_id}/digests/{digest_id}/` | Update schedule, subject, recipients, and enabled status; owner/editor only. |
| `DELETE /api/workspaces/{slug}/dashboards/{dashboard_id}/digests/{digest_id}/` | Delete schedule and stop future deliveries. |
| `POST /api/workspaces/{slug}/dashboards/{dashboard_id}/digests/{digest_id}/send/` | Queue an immediate send to the configured recipient list. Return a send job identifier/status. |
| `GET /api/workspaces/{slug}/dashboards/{dashboard_id}/activity/` | Return dashboard audit events visible to the caller, including actor, action, dashboard identity, and timestamp; omit secrets and result data. |

## Public and embed endpoints

| Method and path | Contract |
|---|---|
| `GET /api/public/dashboards/{token}/` | Resolve active public token and return aggregate-only dashboard presentation data. No item rows, titles, comments, contact details, filters, drill-in, or edit controls. Public table widget returns row count only. |
| `GET /api/embeds/dashboards/{token}/` | Resolve valid embed grant and active public settings; return the same aggregate-only response as public view. |
| `GET /api/digests/unsubscribe/{token}/` | Validate per-recipient token and render/perform only that recipient's unsubscribe. Idempotent. No dashboard or recipient directory is exposed. |

## Response shapes

Authenticated dashboard metadata:

```json
{
  "id": "uuid",
  "name": "Sprint health",
  "description": "",
  "icon": "chart",
  "owner_id": "uuid",
  "access_level": "specific_people",
  "role": "editor",
  "default_filters": {},
  "widgets": [
    {"id": "uuid", "kind": "bar", "title": "Work by state", "config": {}, "layout": {"x": 0, "y": 0, "w": 6, "h": 4}}
  ]
}
```

External metric editor response may include `has_external_header`, `last_value`, `last_success_at`, and editor-only `last_error` excerpt. It never returns the header value. Widget data responses contain values/series and freshness metadata. Public/embed payloads use a distinct response schema with aggregate data only and no per-work-item identifiers.

## Administrative controls and audit events

Workspace settings are managed through the workspace/admin configuration API surface. Effective availability is the conjunction of instance and workspace settings. The API records activity for dashboard create/delete, access or collaborator changes, public enable/disable/rotation, ownership transfer, and digest sends. Event payloads identify dashboard ID/name, actor, action, and timestamp, and exclude token values and external credentials.
