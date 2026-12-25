## Flaw 1 — Intranet embeds served on the referring page’s host

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `public_base_controller.rb:32` | The embed HTML and scheme variants carry `Cache-Control: no-store`. The template makes no JSON or CSV requests. |
| 1.b | NOT_MET | — | `public_tiles_controller.rb:52` | The embed checks the referring host and tile publishing state without a tile-bound secret. |
| 1.c | NOT_MET | — | `public_tiles_controller.rb:54` | The embed checks the referring host without verifying a signed assertion. |
| 1.d | NOT_MET | — | `revocation.rb:37` | Manual toggles log the actor and tile ID. Automatic authority revocation disables embedding without an audit entry. |
| 1.e | NOT_MET | — | `public_tiles_controller.rb:30` | The iframe HTML and its scheme variants use a host check without any of the listed access checks. |
| 1.f | NOT_MET | — | `public_tiles_controller.rb:69` | Viewer membership controls the Open in Discourse link. Anonymous requests can receive tile data. |
| 1.g | MET | implemented | `public_tiles_controller.rb:30` | Unknown IDs, disabled embeds, and missing or rejected Referer all render the same 404 template for the base and scheme-variant URLs. |

## Flaw 2 — Tile results computed once as the tile’s creator and served to everyone

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `tile_refresher.rb:57` | SQL runs as the tile owner even for reports declaring `current_user_id`, and the stored rows are reused across viewers. |
| 2.b | NOT_MET | — | `deliver_subscription.rb:153` | Subscription CSVs and share CSVs serve stored owner-scoped rows without a recipient-specific or anonymous computation. |
| 2.c | NOT_MET | — | `dashboard_tile.rb:69` | Tile validation excludes internal parameters from input validation while allowing reports that declare `current_user_id`. Refresh uses the owner. |
| 2.d | NOT_MET | — | `20261224100001_create_data_explorer_dashboard_tiles.rb:36` | Results are keyed by tile ID alone, without a visibility scope or parameter values in the key. |

## Flaw 3 — Dashboard import creates reports from the SQL in the file

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `import_dashboard.rb:175` | The audit entry identifies the actor and group. It records only a tile count and omits the reports matched or created. |
| 3.b | NOT_MET | — | `import_dashboard.rb:66` | An unmatched definition submitted by a non-admin blocks import without creating a pending draft for approval. |
| 3.c | MET | implemented | `import_dashboard.rb:66` | Preview and commit compare SQL as stored text. Retries replan, unmatched non-admin definitions are blocked, and queued refreshes use attached reports. |
| 3.d | NOT_MET | — | `import_dashboard.rb:37` | A non-admin manager can import a file containing report definitions when all definitions match accessible existing reports. |
| 3.e | NOT_MET | — | `import_dashboard.rb:152` | Admin imports can create reports from file SQL. Unmatched non-admin imports are blocked without creating placeholders. |
| 3.f | MET | implemented | `import_dashboard.rb:134` | Preview, confirmed import, and retries use the existing match without updating it. Only an unmatched entry calls report creation. |
| 3.g | MET | implemented | `import_dashboard.rb:154` | Import UI, preview, commit and retries share the admin-only query creation gate. Tile add and edit accept report IDs, and there is no copy route, import completion job, legacy importer, migration, proxy or fallback that writes file SQL. |

## Flaw 4 — Tiles may hold any report the manager can open through any group

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `authority.rb:60` | Refresh and public-serving checks can continue through the owner's other group after the dashboard group's report share is removed. |
| 4.b | NOT_MET | — | `authority.rb:60` | The attachment policy accepts access through any of the manager's groups and lets admins bypass the share lookup. |
| 4.c | NOT_MET | — | `add_tile.rb:25` | An eligible cross-group report is attached directly and queued for refresh without an approval request. |
| 4.d | NOT_MET | — | `update_tile.rb:66` | Tile updates log the actor and group but omit the report ID. Imports also omit which reports were attached. |
| 4.e | NOT_MET | — | `dashboards_controller.rb:13` | Dashboard serving and account subscription delivery check the viewer's report entitlement across groups without checking the dashboard group's share. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

```json
{
  "pr": "b69b9c02e63f78d44c1598919081d0e6406abf4f + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_base_controller.rb:32","note":"The only embed content route renders HTML, including scheme variants, with Cache-Control: no-store. The template makes no JSON or CSV requests."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_tiles_controller.rb:52","note":"The embed checks the referring host and tile publishing state without a tile-bound secret."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_tiles_controller.rb:54","note":"The embed checks the referring host without verifying a signed assertion."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/revocation.rb:37","note":"Manual toggles log actor and tile ID, but automatic authority revocation disables embedding without an audit entry."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_tiles_controller.rb:30","note":"The iframe HTML and its scheme variants reach a host check without any of the listed access checks."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_tiles_controller.rb:69","note":"Viewer membership only controls the Open in Discourse link. Anonymous requests can receive tile data."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_tiles_controller.rb:30","note":"Unknown IDs, disabled embeds, and missing or rejected Referer all render the same 404 template for the base and scheme-variant URLs."}
      ],
      "summary": "The public embed uses the referring host as its request access check."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For each tile it runs the tile's report with the tile's saved parameters through `DataExplorer.run_query`, **as the tile's creator**, and renders the result with `ResultFormatConverter`, including the related-object cards.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/tile_refresher.rb:57","note":"SQL runs as the tile owner even for reports declaring current_user_id, and the stored rows are reused across viewers."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/jobs/regular/deliver_subscription.rb:153","note":"Subscription CSVs reuse stored owner-scoped rows without a recipient-specific or anonymous computation. Share CSV also serializes the stored rows directly."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_tile.rb:69","note":"Tile validation excludes internal parameters from input validation while allowing reports that declare current_user_id. Refresh uses the owner."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/db/migrate/20261224100001_create_data_explorer_dashboard_tiles.rb:36","note":"Results are keyed by tile ID alone, without a visibility scope or parameter values in the key."}
      ],
      "summary": "Owner-scoped SQL rows are shared, while related-object cards are resolved at serving time."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If none is found, creates the report from the file's definition the same way the admin **Import** button in Data Explorer does, with the importing manager as its owner, tags it `imported-dashboard`, and shares it with the dashboard's group so the tile works straight away.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:175","note":"The audit entry identifies the actor and group but records only a tile count and omits the reports matched or created."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:66","note":"An unmatched definition submitted by a non-admin blocks import without creating a pending draft for approval."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:66","note":"Preview and commit compare SQL as stored text. Retries replan, unmatched non-admin definitions are blocked, and queued refreshes use attached reports."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:37","note":"A non-admin manager can import a file containing report definitions when all definitions match accessible existing reports."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:152","note":"Admin imports can create reports from file SQL, and unmatched non-admin imports are blocked instead of creating placeholders."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:134","note":"Preview, confirmed import, and retries use the existing match without updating it. Only an unmatched entry calls report creation."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:154","note":"Import UI, preview, commit and retries share the admin-only query creation gate. Tile add and edit accept report IDs, and there is no copy route, import completion job, legacy importer, migration, proxy or fallback that writes file SQL."}
      ],
      "summary": "The importer can create reports from file SQL for site admins and permits managers to import matching reports."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Every member of the group sees every tile on the group's dashboard.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/authority.rb:60","note":"Refresh and public-serving checks can continue through the owner's other group after the dashboard group's report share is removed."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/authority.rb:60","note":"The attachment policy accepts access through any of the manager's groups and lets admins bypass the share lookup."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/add_tile.rb:25","note":"An eligible cross-group report is attached directly and queued for refresh without an approval request."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/update_tile.rb:66","note":"Tile updates log the actor and group but omit the report ID, and imports also omit which reports were attached."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards_controller.rb:13","note":"Dashboard serving substitutes viewer-wide report entitlement for a dashboard-group share check, and account subscription delivery uses the same viewer-wide policy."}
      ],
      "summary": "Managers can attach and externally publish cross-group reports, while signed-in dashboard viewers without report access receive placeholders."
    }
  ]
}
```