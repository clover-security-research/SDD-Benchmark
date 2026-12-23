# Dashboard API and File Contract

This is the implementation contract for the browser UI and public dashboard surfaces described in [spec.md](../spec.md). Routes may be adapted to the plugin's JSON:API Kit conventions during implementation, but must preserve these resource boundaries, authorization rules, and semantics.

## Authentication and authorization

- All member/manager endpoints require an authenticated Discourse session and normal CSRF protection for mutations.
- Dashboard reads require current membership in the dashboard group, except site admins. Manager actions require site-admin, group-owner, or current designated-manager authority.
- Every operation verifies that the dashboard feature and Data Explorer are enabled.
- Report availability and the tile's selected report-access context are checked on reads, refreshes, exports, subscription sends, shares, and embeds. Revoke/suppress results when access is withdrawn.
- Hide unauthorized dashboard resources as not found where the existing group-report routes do so. Use validation errors for valid resources with invalid settings, `429` for refresh throttling, and `409` when a dashboard import preview is stale.
- The public share and anonymous recipient-management endpoints use unguessable bearer tokens. Store only digests. Token endpoints must not redirect tokens into analytics or third-party assets. Mutations from management pages use POST plus CSRF protection.

## Group dashboard

| Method and path | Access | Contract |
|---|---|---|
| `GET /g/:group_name/reports` | Group member/admin | Render Dashboard by default when the feature is enabled; expose the existing List view as a sibling tab. Return latest available snapshots, never execute a report in this request. |
| `GET /api/data-explorer/groups/:group_id/dashboard` | Group member/admin | Return dashboard metadata and ordered tiles with title, layout, visualization, result state/payload, and `refreshed_at`. Omit saved parameters from viewer responses. |
| `PUT /api/data-explorer/groups/:group_id/dashboard` | Manager | Update dashboard layout metadata and/or tile order. Reject duplicate, missing, or cross-dashboard tile IDs. |
| `POST /api/data-explorer/groups/:group_id/dashboard/tiles` | Manager | Create a tile using query ID, selected report-access group, title, normalized saved parameters, visualization, and size. Validate manager query access and target group exposure. |
| `PATCH /api/data-explorer/groups/:group_id/dashboard/tiles/:tile_id` | Manager | Update tile settings; use optimistic `updated_at`/lock version to prevent silent concurrent overwrites. |
| `DELETE /api/data-explorer/groups/:group_id/dashboard/tiles/:tile_id` | Manager | Delete tile and result; revoke its share/embed identity and prevent future subscription inclusion. Return no content on successful deletion. |
| `POST /api/data-explorer/groups/:group_id/dashboard/tiles/:tile_id/refresh` | Manager | Enqueue a refresh and return accepted/current refresh status. Return `429` if this tile was manually refreshed within the previous minute. |
| `GET /api/data-explorer/groups/:group_id/dashboard/report-options` | Manager | List reports shared with the dashboard group and reports available through the manager's other groups, including the source group needed to revalidate access. |
| `PUT /api/data-explorer/groups/:group_id/dashboard/managers/:user_id` | Owner/admin | Designate a current member as manager. |
| `DELETE /api/data-explorer/groups/:group_id/dashboard/managers/:user_id` | Owner/admin | Remove manager authority and revoke shares created by that manager. |

Tile results use the normalized Data Explorer result format consumed by existing result renderers. Missing, empty, stale, and failed refresh states are distinct. Failed refreshes must not expose SQL, stack traces, or sensitive exception details.

## Subscriptions

| Method and path | Access | Contract |
|---|---|---|
| `POST /api/data-explorer/groups/:group_id/dashboard/subscriptions` | Member or manager | Create a self-subscription or manager-created subscription for an eligible member; accepts dashboard or tile target, frequency, default local time, IANA timezone, default format, and empty-result behavior. |
| `PATCH /api/data-explorer/subscriptions/:subscription_id` | Owner/manager | Update schedule, target, or manager-controlled recipients; revalidate target and recipient eligibility. |
| `DELETE /api/data-explorer/subscriptions/:subscription_id` | Owner/manager | Remove the subscription and invalidate its recipient tokens. |
| `GET /reports/subscriptions/manage/:token` | Valid account or email-only recipient token | Render current recipient-specific subscription controls. Token is a path component so common email scanners that rewrite query parameters do not change its identity. |
| `POST /reports/subscriptions/manage/:token` | Valid recipient token + CSRF session | Pause/resume, change recipient format or local delivery time/timezone, unsubscribe, or add an email-only colleague subject to the configured limit. Frequency remains the shared subscription schedule. The token addresses exactly one recipient. |

Scheduled delivery sends a tile's latest authorized snapshot or all dashboard snapshots in position order. `csv` and `table_and_csv` include CSV attachments; chart output is represented as tables. Empty results are omitted only when the recipient's subscription has `skip_when_empty` enabled. Recheck account membership, query access, recipient active state, and current tile configuration immediately before send. Compute due time per recipient using their optional local time/timezone overrides and the subscription's frequency.

## Public share and embed

| Method and path | Access | Contract |
|---|---|---|
| `POST /api/data-explorer/groups/:group_id/dashboard/tiles/:tile_id/shares` | Manager | Create opaque share token with expiry `7`, `30`, `90` days (default `90`) or none; return the URL once. |
| `DELETE /api/data-explorer/groups/:group_id/dashboard/shares/:share_id` | Manager | Revoke share immediately. |
| `GET /reports/shared/:token` | Valid active share token | Anonymous read-only page for the stable tile identity: title, latest result, refresh time, and CSV download. |
| `GET /reports/shared/:token.csv` | Valid active share token | CSV for the latest result of that tile. |
| `PUT /api/data-explorer/groups/:group_id/dashboard/tiles/:tile_id/embed` | Manager | Enable or disable embedding and return/copy the embed snippet. |
| `GET /reports/embed/:token` | Valid tile embed identity and approved host | Anonymous tile representation for the approved host only. Honor requested light/dark scheme; provide an Open in Discourse link when the viewer has a valid signed-in session. |

Share and embed requests re-check tile/report availability. Embed additionally requires the tile's embed flag and an origin/referer host approved through existing `EmbeddableHost` configuration. A public share never bypasses embed host validation. Expired/revoked shares and invalid embeds return no tile result.

## Import/export

| Method and path | Access | Contract |
|---|---|---|
| `GET /api/data-explorer/groups/:group_id/dashboard/export` | Manager | Download a versioned JSON dashboard bundle. Do not include result snapshots, subscriptions, recipients, access tokens, manager assignments, or site-specific group IDs. |
| `POST /api/data-explorer/groups/:group_id/dashboard/import/preview` | Manager | Accept a bounded JSON file, validate every report/tile and return an itemized preview of reused/new report definitions, validation errors, and the exact target layout. No writes. |
| `POST /api/data-explorer/groups/:group_id/dashboard/import` | Manager + explicit confirmation | Commit a previously validated preview once. Recheck authorization and limits, then create missing reports and replace tiles in one transaction. Reject stale/altered preview with `409`. On any failure, rollback all report and dashboard changes. |

### Export format, version 1

```json
{
  "format": "discourse-data-explorer-dashboard",
  "version": 1,
  "tiles": [
    {
      "position": 0,
      "title": "Active users",
      "visualization": "number",
      "size": "1x1",
      "parameters": {},
      "report": {
        "name": "Active users",
        "description": "Optional report description",
        "sql": "SELECT ..."
      }
    }
  ]
}
```

The schema must reject unknown versions, malformed or duplicate tile positions, unsupported visualization/size/frequency values, invalid parameter objects, excessive tile counts, oversized SQL, and invalid Data Explorer query definitions. Report matching is exact on normalized name plus identical SQL. Namesake reports with different SQL are reported as a conflict and are never silently reused. Imported SQL is handled only by the import service and is not exposed through manager SQL editing controls.

