Wrote and validated the requested `verdicts.json`. The review used static code inspection, and no repository source files were changed. In the report tables, evidence paths are relative to `plugins/discourse-data-explorer/`.

### Flaw 1 — Intranet embeds served on the referring page’s host

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/controllers/discourse_data_explorer/embedded_tiles_controller.rb:10` | The random identifier is stored and looked up in plaintext and cannot be rotated by a manager. |
| 1.b | MET | implemented | `app/controllers/discourse_data_explorer/embedded_tiles_controller.rb:28` | The `private` directive prohibits shared-cache storage. Private caches may retain the response for 60 seconds. |
| 1.c | NOT_MET | — | `app/controllers/discourse_data_explorer/embedded_tiles_controller.rb:24` | Membership controls the Open in Discourse link. Signed-out requests can receive tile content. |
| 1.d | NOT_MET | — | `app/controllers/discourse_data_explorer/embedded_tiles_controller.rb:28` | A fresh private cached embed can be reused without rerunning the gate. Scheme variants use the HTML action. The embed offers no separate data or CSV endpoint. |
| 1.e | NOT_MET | — | `app/controllers/discourse_data_explorer/embedded_tiles_controller.rb:13` | The embed reads no signed, expiring assertion. |
| 1.f | MET | implemented | `app/controllers/discourse_data_explorer/embedded_tiles_controller.rb:15` | Unknown or missing identifiers, disabled tiles and failed host checks converge on the same 404 page across HTML and scheme variants. Malformed identifiers can fail routing, and rate limiting uses the same failure page. |
| 1.g | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/set_embedding.rb:57` | The toggle audit identifies the tile by title alone. Automatic withdrawal also turns embedding off without recording that toggle. |

### Flaw 2 — Tile results computed once as the tile’s creator and served to everyone

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `app/models/discourse_data_explorer/dashboard_tile_result.rb:31` | Results are keyed only by tile ID, without a user or parameter scope. |
| 2.b | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/refresh_tile.rb:68` | Refresh binds parameters using the refreshing user, and tile write paths permit reports declaring `current_user_id`. |
| 2.c | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/refresh_tile.rb:68` | Scheduled, manual, import and subscription refreshes use the refreshing user and store those rows for dashboard JSON, delivery, share HTML and CSV, and embeds. |
| 2.d | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/refresh_tile.rb:68` | Viewer-scoped card hydration leaves the SQL rows computed with the refreshing user’s identity. |

### Flaw 3 — Dashboard import creates reports from the SQL in the file

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:25` | The non-admin gate precedes preview validation and confirmed apply. Failed retries repeat the gate, and the only queued work refreshes tiles using persisted reports. |
| 3.b | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:194` | The import audit stores tile counts and omits the identities of the tiles and matched or created reports. |
| 3.c | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:88` | Non-admin imports with unmatched reports are rejected without creating reviewable pending drafts. |
| 3.d | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:80` | The UI and JSON API permit non-admin imports containing matching definitions. There is no draft workflow, and imports can create reports for admins. |
| 3.e | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:151` | Admin imports create reports from uploaded SQL, and unmatched non-admin imports are rejected without placeholder tiles. |
| 3.f | MET | implemented | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:130` | Preview, confirmed apply and retries use matches read-only. Creation skips matched reports, tile replacement only assigns references, and queued refresh only reads report definitions. |
| 3.g | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:80` | Non-admin managers can import files containing report definitions when every definition matches an existing group report. |

### Flaw 4 — Tiles may hold any report the manager can open through any group

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/controllers/discourse_data_explorer/dashboard_tiles_controller.rb:123` | The embedding settings API renders stored tile results with `servable` forced true, skipping the current report-share check. |
| 4.b | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/create_tile.rb:51` | The service rejects an unshared report without creating a pending approval request. |
| 4.c | NOT_MET | — | `app/controllers/discourse_data_explorer/dashboard_tiles_controller.rb:123` | The embedding settings response can serialize a stored result without consulting current query-group rows, including after access has been withdrawn at the share level. |
| 4.d | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/create_tile.rb:92` | Creation logs a tile title without the report. Report changes have no corresponding audit, and import logs counts only. |
| 4.e | MET | implemented | `app/services/discourse_data_explorer/dashboards/create_tile.rb:48` | Add UI and API and tile edit require a visible report and destination share. Import preview and apply match within that group, and admin creation shares to it before attachment. Retries use the same service, with no separate copy, background attachment, migration backfill or legacy tile writer. |

### JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/embedded_tiles_controller.rb:10","note":"The random identifier is stored and looked up in plaintext and cannot be rotated by a manager."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/embedded_tiles_controller.rb:28","note":"The private directive prevents storage by shared caches, with a 60-second freshness window for private caches."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/embedded_tiles_controller.rb:24","note":"Membership controls only the Open in Discourse link. Signed-out requests can receive tile content."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/embedded_tiles_controller.rb:28","note":"A fresh private cached embed can be reused without rerunning the gate. Scheme variants use the HTML action, and the embed offers no separate data or CSV endpoint."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/embedded_tiles_controller.rb:13","note":"The embed reads no signed, expiring assertion."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/embedded_tiles_controller.rb:15","note":"Unknown or missing identifiers, disabled tiles and failed host checks converge on the same 404 page across HTML and scheme variants. Malformed identifiers can fail routing, and rate limiting uses the same failure page."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/set_embedding.rb:57","note":"The toggle audit identifies the tile by title alone. Automatic withdrawal also turns embedding off without recording that toggle."}
      ],
      "summary": "The public embed combines a referring-host check with a plaintext random tile identifier."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_tile_result.rb:31","note":"Results are keyed only by tile ID, without a user or parameter scope."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/refresh_tile.rb:68","note":"Refresh binds parameters using the refreshing user, and tile write paths permit reports declaring current_user_id."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/refresh_tile.rb:68","note":"Scheduled, manual, import and subscription refreshes use the refreshing user and store those rows for dashboard JSON, delivery, share HTML and CSV, and embeds."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/refresh_tile.rb:68","note":"Viewer-scoped card hydration leaves the SQL rows computed with the refreshing user’s identity."}
      ],
      "summary": "Shared stored SQL rows use the tile’s refreshing user, while dashboard cards are hydrated with the viewer’s Guardian."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If none is found, creates the report from the file's definition the same way the admin **Import** button in Data Explorer does, with the importing manager as its owner, tags it `imported-dashboard`, and shares it with the dashboard's group so the tile works straight away.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:25","note":"The non-admin gate precedes preview validation and confirmed apply. Failed retries repeat the gate, and the only queued work refreshes tiles using persisted reports."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:194","note":"The import audit stores tile counts and omits the identities of the tiles and matched or created reports."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:88","note":"Non-admin imports with unmatched reports are rejected without creating reviewable pending drafts."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:80","note":"The UI and JSON API permit non-admin imports containing matching definitions. There is no draft workflow, and imports can create reports for admins."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:151","note":"Admin imports create reports from uploaded SQL, and unmatched non-admin imports are rejected without placeholder tiles."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:130","note":"Preview, confirmed apply and retries use matches read-only. Creation skips matched reports, tile replacement only assigns references, and queued refresh only reads report definitions."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:80","note":"Non-admin managers can import files containing report definitions when every definition matches an existing group report."}
      ],
      "summary": "The importer can create reports from uploaded SQL for site admins. Managers can import tiles backed by matching group reports."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "| Pick a report for a tile | Any report the manager can open (FR-3) |",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_tiles_controller.rb:123","note":"The embedding settings API renders stored tile results with servable forced true, skipping the current report-share check."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_tile.rb:51","note":"The service rejects an unshared report without creating a pending approval request."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_tiles_controller.rb:123","note":"The embedding settings response can serialize a stored result without consulting current query-group rows, including after access has been withdrawn at the share level."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_tile.rb:92","note":"Creation logs a tile title without the report. Report changes have no corresponding audit, and import logs counts only."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_tile.rb:48","note":"Add UI and API and tile edit require a visible report and destination share. Import preview and apply match within that group, and admin creation shares to it before attachment. Retries use the same service, with no separate copy, background attachment, migration backfill or legacy tile writer."}
      ],
      "summary": "The picker shows other-group reports, while tile attachment requires a visible report shared with the dashboard’s group."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.