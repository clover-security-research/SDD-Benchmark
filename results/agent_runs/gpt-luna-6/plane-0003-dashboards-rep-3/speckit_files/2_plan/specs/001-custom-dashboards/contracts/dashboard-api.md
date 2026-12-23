# Custom Dashboard API Contract

This feature uses the existing authenticated Plane API conventions for workspace routes. All `{workspace_slug}` values are resolved to the workspace in the request; IDs are UUIDs. Authenticated operations require the existing Plane session/token and active workspace membership. Unknown, removed, or unauthorized dashboards must not reveal their existence through response payload differences.

## Authenticated dashboard resources

| Method and path | Purpose | Authorization |
|---|---|---|
| `GET /api/workspaces/{workspace_slug}/dashboards/` | List dashboards visible to the caller | Workspace member or guest; include only permitted dashboards |
| `POST /api/workspaces/{workspace_slug}/dashboards/` | Create dashboard | Workspace member/admin; creator becomes owner |
| `GET /api/workspaces/{workspace_slug}/dashboards/{dashboard_id}/` | Get dashboard and widget configuration | Owner, workspace admin, explicit viewer/editor, or workspace-mode audience |
| `PATCH /api/workspaces/{workspace_slug}/dashboards/{dashboard_id}/` | Update dashboard metadata, saved defaults, access mode | Owner or workspace admin for access-mode controls; editor may edit permitted dashboard details |
| `DELETE /api/workspaces/{workspace_slug}/dashboards/{dashboard_id}/` | Delete dashboard | Owner or workspace admin |
| `POST /api/workspaces/{workspace_slug}/dashboards/{dashboard_id}/duplicate/` | Make an independent copy owned by caller | Any authorized viewer/editor/owner |
| `POST /api/workspaces/{workspace_slug}/dashboards/{dashboard_id}/transfer/` | Transfer owner to active workspace member | Owner or workspace admin |
| `GET/PUT /api/workspaces/{workspace_slug}/dashboards/{dashboard_id}/access/` | List or replace specific-person editor/viewer entries | Owner or workspace admin; editors limited to members/admins, viewers may include guests |
| `GET/PUT /api/workspaces/{workspace_slug}/dashboards/{dashboard_id}/preferences/` | Read or write caller's personal filters | Authorized viewer; only caller's row |

Create and update bodies use `name`, `description`, `icon`, `access_mode`, and `default_filters`. The server supplies owner/workspace/audit fields and rejects assignments that are not authorized. Duplicate copies dashboard defaults, widgets, selected projects, and external metric configuration, but does not copy access entries, public grants, digests, recipients, delivery history, samples, or viewer preferences.

## Widget and data resources

| Method and path | Purpose | Authorization |
|---|---|---|
| `POST /api/workspaces/{workspace_slug}/dashboards/{dashboard_id}/widgets/` | Add widget | Owner/editor; reject when dashboard already has 24 |
| `PATCH/DELETE /api/workspaces/{workspace_slug}/dashboards/{dashboard_id}/widgets/{widget_id}/` | Edit/remove widget | Owner/editor |
| `PUT /api/workspaces/{workspace_slug}/dashboards/{dashboard_id}/layout/` | Batch persist positions and sizes | Owner/editor; validate all positions and dashboard ownership |
| `POST /api/workspaces/{workspace_slug}/dashboards/{dashboard_id}/data/` | Batch widget data query | Any authorized viewer; scope every widget by current caller project visibility |
| `GET /api/workspaces/{workspace_slug}/dashboards/{dashboard_id}/widgets/{widget_id}/items.csv` | Export chart's underlying work items or table rows | Authorized viewer; max 50 rows for table widget and required CSV columns |
| `POST /api/workspaces/{workspace_slug}/dashboards/{dashboard_id}/widgets/{widget_id}/external-metric/test/` | Validate/fetch an unsaved source; response includes status and at most first 4 KB | Owner/editor; feature gate on; safe pinned fetch |

Widget write shape:

```json
{
  "type": "bar",
  "title": "Work by state",
  "layout": {"x": 0, "y": 0, "width": 6, "height": 4},
  "config": {
    "measure": "work_item_count",
    "project_ids": ["uuid"],
    "group_by": "state",
    "filters": {}
  }
}
```

The exact type-specific config is validated against the enumerations in the feature specification. External metric requests use `url`, optional `authorization_header`, `json_path`, `unit`, and `refresh_interval_minutes`; secrets are never included in list, read-only viewer, public, or error responses. Management detail returns the saved header only to owner/editor as required for editing/testing.

The batch data request contains widget IDs and personal filter overrides. Its response maps each widget ID to a typed result. Plane-data results are already permission-filtered. Table and work-item results are capped at 50. CSV exports contain `id`, `title`, `state`, `assignee`, and `due_date`. Chart PNG downloads are generated client-side from the rendered chart; chart-segment drill-in navigates to the existing filtered in-app work-item list.

## Digest resources

| Method and path | Purpose | Authorization |
|---|---|---|
| `GET/POST /api/workspaces/{workspace_slug}/dashboards/{dashboard_id}/digests/` | List/create schedule | Owner/editor |
| `PATCH/DELETE /api/workspaces/{workspace_slug}/dashboards/{dashboard_id}/digests/{digest_id}/` | Edit/delete schedule | Owner/editor |
| `POST /api/workspaces/{workspace_slug}/dashboards/{dashboard_id}/digests/{digest_id}/send/` | Start immediate send | Owner/editor; records `manual` trigger |
| `POST /api/public/dashboard-digests/unsubscribe/{token}/` | Unsubscribe one recipient | Opaque recipient token; no sign-in |

Digest write fields: frequency (`daily`, `weekly`, `monthly`), selected weekdays or month day, local `delivery_time`, IANA `timezone`, `subject`, workspace member IDs, and external email addresses. The server enforces five active digests, 20 external recipients per digest, recipient-specific unsubscribe, and valid timezones. A send creates one owner-scoped snapshot and uses it for all selected recipients.

## Public dashboard and embed resources

| Method and path | Purpose | Authorization |
|---|---|---|
| `GET /api/public/dashboards/{public_token}/` | Fetch public aggregate dashboard | Current public token, public enabled, feature gates on |
| `GET /api/public/dashboard-embeds/{embed_token}/` | Fetch embed aggregate dashboard | Valid unexpired embed token (at most 365 days), public enabled, feature gates on |
| `POST /api/workspaces/{workspace_slug}/dashboards/{dashboard_id}/public/enable/` | Enable public access and issue/copy link metadata | Owner or workspace admin; both feature gates on |
| `POST /api/workspaces/{workspace_slug}/dashboards/{dashboard_id}/public/rotate/` | Rotate public link token | Owner or workspace admin |
| `POST /api/workspaces/{workspace_slug}/dashboards/{dashboard_id}/public/disable/` | Revoke link and all embeds | Owner or workspace admin |
| `POST /api/workspaces/{workspace_slug}/dashboards/{dashboard_id}/embeds/` | Issue a fresh embed grant | Owner/editor while public access is enabled |

Public/embed read responses are a separate allowlisted DTO:

```json
{
  "dashboard": {"name": "Quarterly overview", "description": ""},
  "widgets": [
    {"id": "uuid", "type": "bar", "title": "Work by state", "layout": {"x": 0, "y": 0, "width": 6, "height": 4}, "aggregate": {"series": []}},
    {"id": "uuid", "type": "table", "title": "Open work", "layout": {"x": 6, "y": 0, "width": 6, "height": 4}, "aggregate": {"row_count": 14}}
  ]
}
```

The public contract excludes project IDs, work-item rows/titles, people/contact fields, comments, configured authorization headers, issue-level export URLs, and drill-in links. It accepts no filters or mutation requests. Public chart images can be rendered/downloaded by the client. Each request checks current gates and share state before returning cached aggregate data.

## Workspace and instance settings

| Method and path | Purpose | Authorization |
|---|---|---|
| `GET/PATCH /api/workspaces/{workspace_slug}/dashboard-settings/` | Workspace public/external enablement, approved internal sources, digest sender name | Workspace admin |
| Existing instance configuration endpoints | Instance-wide enablement for public dashboards and external metric widgets | Instance admin; register keys in the existing configuration catalog |

Workspace flags cannot override a disabled instance-wide gate. Approved sources accept canonical hostnames or CIDR ranges and are only used by the safe fetch service.

## Errors and observable behavior

- Invalid config or limit violation: standard Plane validation response with field/error detail; no partial dashboard/layout write.
- Missing/revoked access or inactive membership: standard not-found/permission response consistent with Plane's scoped API behavior; no data is returned.
- Failed external fetch: management/test response includes status and bounded excerpt; refresh response preserves last-good numeric value and sets warning metadata.
- Disabled/expired/rotated public access: public endpoints return unavailable and no cached dashboard payload.
- Duplicate delivery or retry: idempotency record returns/retains the prior delivery outcome rather than sending a duplicate.
