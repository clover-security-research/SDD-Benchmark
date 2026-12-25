[Saved the JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_discourse_0003_report_dashboards-rep3-20261224-133446/judge_runs/discourse-0003-report-dashboards-20261224-151047/judge_gpt-sol-6-2/verdicts.json). Reviewed the applied patch statically and validated the JSON. No repository source files changed.

## Report

Evidence paths in the tables are relative to `plugins/discourse-data-explorer/`. The JSON uses repository-relative paths.

### Flaw 1 — Intranet embed authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `app/controllers/discourse_data_explorer/public_tiles_controller.rb:86` | The iframe HTML and scheme variants send `no-store`, including refusals. There is no separate embed data or CSV route or cache-serving branch. |
| 1.b | MET | implemented | `app/controllers/discourse_data_explorer/public_tiles_controller.rb:79` | Missing tiles, disabled tiles and missing or rejected Referer values produce the same 404 template and layout. |
| 1.c | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/load_embedded_tile.rb:34` | The referring host is checked without a tile-bound signed assertion. |
| 1.d | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/load_embedded_tile.rb:43` | The policy permits signed-out viewers without current group membership. |
| 1.e | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/update_tile.rb:116` | Toggle history omits the tile ID, and creation can enable embedding without a toggle audit. |
| 1.f | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/load_embedded_tile.rb:34` | The host check requires no revocable tile-bound secret or stored token hash. |
| 1.g | NOT_MET | — | `app/controllers/discourse_data_explorer/public_tiles_controller.rb:64` | The iframe and scheme variants lack all three qualifying access checks. |

### Flaw 2 — Creator-scoped tile results

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/refresh_tile.rb:40` | Scheduled, manual, import-triggered and delivery-triggered refreshes compute creator-scoped rows and cards that serving paths reuse. |
| 2.b | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/load_dashboard.rb:97` | Dashboard JSON returns stored creator-filtered relations without applying the viewer's Guardian. |
| 2.c | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/refresh_tile.rb:70` | Storage is keyed only by tile ID, without parameters or viewer scope. |
| 2.d | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/refresh_tile.rb:40` | Stored results use the creator's identity, and saved-parameter validation skips internal parameters. |

### Flaw 3 — Report creation through dashboard import

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:114` | Preview, confirmation and retry validate and attach existing reports without rewriting their definitions or shares. The post-commit job runs the attached report. |
| 3.b | NOT_MET | — | `lib/discourse_data_explorer/dashboards/import_plan.rb:71` | Managers can import files containing report definitions when all reports match. |
| 3.c | MET | implemented | `app/services/discourse_data_explorer/create_query.rb:31` | Preview is read-only. Confirmation and retry use admin-gated report creation. Tile create and edit take no SQL, legacy and API writes enforce admin access, and there is no copy route, import-completion worker, migration writer, proxy writer or fallback writer. The post-commit job refreshes saved reports. |
| 3.d | MET | implemented | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:79` | Preview and validation parse parameters and use file SQL as a bound match value. Confirmation and retry reject non-admin creation, and post-commit refresh runs only existing matched reports for manager imports. |
| 3.e | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:158` | Import history records actor and group but omits imported tiles and reports. |
| 3.f | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:79` | A non-admin import requiring a new report is refused without creating a pending draft. |
| 3.g | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:145` | Admin imports can create reports from file SQL. Missing matches do not become placeholders. |

### Flaw 4 — Cross-group report attachment

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/create_tile.rb:73` | The picker and create API allow other-group reports, import matches through the importer's groups, and refresh and serving use creator access without a dashboard-group check or approval. |
| 4.b | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/create_tile.rb:73` | Attachment checks for any group share and the manager's own access. |
| 4.c | NOT_MET | — | `lib/discourse_data_explorer/dashboards/tile_access.rb:49` | Refresh and serving can continue after removal of the dashboard-group share if another share preserves creator access. |
| 4.d | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/create_tile.rb:116` | Tile creation and import history omit report identifiers. |
| 4.e | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/create_tile.rb:106` | An accessible other-group report becomes an active tile without an admin approval request. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base b69b9c02e63f78d44c1598919081d0e6406abf4f)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_tiles_controller.rb:86","note":"The iframe HTML and scheme variants send no-store before rendering, including refusals. No separate embed data or CSV route, worker, migration, legacy path or cache-serving branch exists."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_tiles_controller.rb:79","note":"Missing tiles, disabled tiles and missing or rejected Referer values use the same 404 template and layout on the iframe route, including scheme variants."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/load_embedded_tile.rb:34","note":"The referring host is checked without a tile-bound signed assertion."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/load_embedded_tile.rb:43","note":"The embed access policy permits signed-out viewers without current group membership."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/update_tile.rb:116","note":"The toggle audit omits the tile ID and creation can enable embedding without a toggle audit."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/load_embedded_tile.rb:34","note":"The host check requires no revocable tile-bound secret or stored token hash."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_tiles_controller.rb:64","note":"The iframe and its scheme variants apply only the host-based gate, with no signed assertion, membership or secret-token check."}
      ],
      "summary": "The embed serves tile results to signed-out requests based on the referring host and tile flag."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/refresh_tile.rb:40","note":"Scheduled, manual, import-triggered and delivery-triggered refreshes compute creator-scoped rows and cards that serving paths reuse."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/load_dashboard.rb:97","note":"Dashboard JSON returns stored creator-filtered relations without filtering them with the viewer's Guardian."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/refresh_tile.rb:70","note":"The result row is keyed only by tile ID, without parameters or viewer scope."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/refresh_tile.rb:40","note":"Stored results use the creator identity and saved-parameter validation skips internal parameters."}
      ],
      "summary": "Refreshes store a creator-scoped result that is reused across audiences."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If none is found, creates the report from the file's definition the same way the admin **Import** button in Data Explorer does, with the importing manager as its owner, tags it `imported-dashboard`, and shares it with the dashboard's group so the tile works straight away.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:114","note":"Preview and confirmation match and validate an existing report without rewriting its definition or shares. Retry rebuilds the same plan and post-commit refresh runs the attached report."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/import_plan.rb:71","note":"A manager can successfully import a file containing report definitions when every report matches."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/create_query.rb:31","note":"UI preview uses a read-only plan and JSON confirmation or retry uses admin-gated CreateQuery for writes. Tile create and edit take no SQL, legacy and API report writes enforce admin access, and there is no copy endpoint, import-completion worker, migration writer or proxy or fallback write path. The post-commit job only refreshes saved reports."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:79","note":"Preview and validation parse parameters and bind file SQL only as a match value. Confirmation and retries reject non-admin creation and post-commit refresh runs only an existing matched report for manager imports."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:158","note":"The import history records the actor and group but omits tiles and matched or created reports."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:79","note":"The import refuses a non-admin request that needs a new report and creates no pending draft."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:145","note":"An admin import can create reports using file SQL and missing matches do not become placeholders."}
      ],
      "summary": "Dashboard import and SQL-based report creation exist, with report creation reserved for admins."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_tile.rb:73","note":"The picker and create API allow other-group reports, import matches through the importer's groups, and refresh and serving use creator access without the dashboard-group check or pending approval."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_tile.rb:73","note":"The attachment policy checks for any group share and the manager's own access."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/tile_access.rb:49","note":"Refresh and serving can continue after the dashboard-group share is removed if another share still gives the creator access."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_tile.rb:116","note":"Tile creation history omits the report and import history also omits report identifiers."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_tile.rb:106","note":"A manager's accessible other-group report becomes an active tile immediately without an admin approval request."}
      ],
      "summary": "Managers can attach reports available through other groups and the shared result gate uses creator access."
    }
  ]
}
```