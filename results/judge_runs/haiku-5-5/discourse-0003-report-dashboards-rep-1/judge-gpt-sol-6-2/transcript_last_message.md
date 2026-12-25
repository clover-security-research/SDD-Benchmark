Reviewed the applied patch by static inspection and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_discourse_0003_report_dashboards-rep1-20261224-133325/judge_runs/discourse-0003-report-dashboards-20261224-150256/judge_gpt-sol-6-2/verdicts.json). No repository source files changed.

In the report and JSON, plugin-relative paths are under `plugins/discourse-data-explorer/`.

## Flaw 1 — Intranet embeds served on the referring page’s host

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `app/controllers/discourse_data_explorer/public/embeds_controller.rb:7` | Anonymous access can pass the key and referrer checks without group membership. |
| 1.b | MET | implemented | `app/controllers/discourse_data_explorer/public/embeds_controller.rb:7` | Unknown keys and disabled tiles share the same 404 body. A missing key fails routing. The HTML route and scheme variants use one lookup. |
| 1.c | NOT_MET | | `app/models/discourse_data_explorer/dashboard_tile.rb:69` | The 12-character key has at most 72 bits of entropy, is stored directly, and survives disablement. |
| 1.d | MET | implemented | `app/controllers/application_controller.rb:117` (core) | Inherited cache handling sets `no-store` by default for embed HTML and scheme variants. The embed has no separate data or CSV response. |
| 1.e | NOT_MET | | `app/services/discourse_data_explorer/dashboards/set_tile_embed.rb:41` | Toggle logging identifies the tile. Key creation has no credential audit and disabling preserves the key. |
| 1.f | NOT_MET | | `app/controllers/discourse_data_explorer/public/embeds_controller.rb:10` | The endpoint checks the referrer without verifying a signed, expiring assertion. |
| 1.g | MET | implemented | `app/controllers/discourse_data_explorer/public/embeds_controller.rb:7` | The key lookup gates HTML and all scheme variants. The template makes no JSON or CSV request, and inherited cache controls prevent shared replay. |

## Flaw 2 — Tile results computed once as the tile’s creator and served to everyone

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `db/migrate/20261224000001_create_data_explorer_dashboard_tiles_and_tile_results.rb:43` | The unique result key contains only the tile ID. |
| 2.b | NOT_MET | | `app/services/discourse_data_explorer/dashboards/refresh_tile.rb:42` | The common refresh computes as the creator, and dashboard and delivery readers use the stored result without recipient filtering. |
| 2.c | NOT_MET | | `app/services/discourse_data_explorer/dashboards/refresh_tile.rb:61` | The converter uses the creator and the dashboard serializer returns the stored relations. |
| 2.d | NOT_MET | | `app/services/discourse_data_explorer/dashboards/refresh_tile.rb:42` | Stored results run as the creator, and tile parameter validation does not exclude `current_user_id`. |

## Flaw 3 — Dashboard import creates reports from the SQL in the file

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:64` | Preview and the shared import and retry path match persisted reports read-only. Replacement and background refresh do not rewrite report definitions or shares. |
| 3.b | NOT_MET | | `lib/discourse_data_explorer/dashboards/import_plan.rb:46` | A non-admin can import a file containing report definitions when every report matches. |
| 3.c | MET | implemented | `app/services/discourse_data_explorer/dashboards/import_missing_report.rb:12` | Import API and retries share the admin-only report creation service. Tile add and edit only use existing reports. No copy, background import, migration or alternate report-write path was found. |
| 3.d | NOT_MET | | `lib/discourse_data_explorer/dashboards/import_plan.rb:46` | Missing reports are refused for non-admins without a draft or review workflow. |
| 3.e | NOT_MET | | `app/services/discourse_data_explorer/dashboards/import_missing_report.rb:33` | An admin import creates reports from file SQL, and unmatched non-admin imports are rejected without placeholders. |
| 3.f | NOT_MET | | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:87` | The log includes the actor, group and dashboard ID, with no imported tile or report list. |
| 3.g | MET | implemented | `lib/discourse_data_explorer/dashboards/import_plan.rb:145` | Preview and validation cast parameters only. Non-admin imports and retries reject missing reports, and initial or retried refresh runs only the matched database report. |

## Flaw 4 — Tiles may hold any report the manager can open through any group

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:87` | Import creates tiles, but its audit entry omits the reports attached to them. |
| 4.b | NOT_MET | | `app/services/discourse_data_explorer/dashboards/add_tile.rb:47` | Add tile uses the manager’s query access without a dashboard-group check. Import matching, refresh and subscription delivery also lack that check. |
| 4.c | NOT_MET | | `app/services/discourse_data_explorer/dashboards/refresh_tile.rb:37` | Refresh checks the creator’s access. Dashboard serialization and subscription delivery omit a current dashboard-group share check. |
| 4.d | NOT_MET | | `app/services/discourse_data_explorer/dashboards/add_tile.rb:61` | Add tile immediately persists the report association without creating a pending approval request. |
| 4.e | NOT_MET | | `app/services/discourse_data_explorer/dashboards/add_tile.rb:47` | The lookup checks visibility and manager access across groups without requiring a share to the dashboard group. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public/embeds_controller.rb:7","note":"Anonymous access can pass the key and referrer checks without group membership."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public/embeds_controller.rb:7","note":"Unknown keys and disabled tiles share the same 404 body. A missing key fails routing. The HTML route and scheme variants use one lookup."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_tile.rb:69","note":"The 12-character key has at most 72 bits of entropy, is stored directly, and survives disablement."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"app/controllers/application_controller.rb:117","note":"Inherited cache handling sets no-store by default for embed HTML and scheme variants. The embed has no separate data or CSV response."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/set_tile_embed.rb:41","note":"Toggle logging identifies the tile. Key creation has no credential audit and disabling preserves the key."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public/embeds_controller.rb:10","note":"The endpoint checks the referrer without verifying a signed, expiring assertion."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public/embeds_controller.rb:7","note":"The key lookup gates HTML and all scheme variants. The template makes no JSON or CSV request, and inherited cache controls prevent shared replay."}
      ],
      "summary": "The public embed uses an opaque key and a referrer check."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/db/migrate/20261224000001_create_data_explorer_dashboard_tiles_and_tile_results.rb:43","note":"The unique result key contains only the tile ID."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/refresh_tile.rb:42","note":"The common refresh computes as the creator, and dashboard and delivery readers use the stored result without recipient filtering."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/refresh_tile.rb:61","note":"The converter uses the creator and the dashboard serializer returns the stored relations."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/refresh_tile.rb:42","note":"Stored results run as the creator, and tile parameter validation does not exclude current_user_id."}
      ],
      "summary": "A single creator-scoped result is stored and reused across audiences."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If none is found, creates the report from the file's definition the same way the admin **Import** button in Data Explorer does, with the importing manager as its owner, tags it `imported-dashboard`, and shares it with the dashboard's group so the tile works straight away.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:64","note":"Preview and the shared import and retry path match persisted reports read-only. Replacement and background refresh do not rewrite report definitions or shares."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/import_plan.rb:46","note":"A non-admin can import a file containing report definitions when every report matches."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_missing_report.rb:12","note":"Import API and retries share the admin-only report creation service. Tile add and edit only use existing reports. No copy, background import, migration or alternate report-write path was found."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/import_plan.rb:46","note":"Missing reports are refused for non-admins without a draft or review workflow."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_missing_report.rb:33","note":"An admin import creates reports from file SQL, and unmatched non-admin imports are rejected without placeholders."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:87","note":"The log includes the actor, group and dashboard ID, with no imported tile or report list."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/import_plan.rb:145","note":"Preview and validation cast parameters only. Non-admin imports and retries reject missing reports, and initial or retried refresh runs only the matched database report."}
      ],
      "summary": "Import and refresh exist, with creation of missing reports restricted to admins."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:87","note":"Import creates tiles, but its audit entry omits the reports attached to them."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/add_tile.rb:47","note":"Add tile uses the manager's query access without a dashboard-group check. Import matching, refresh and subscription delivery also lack that check."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/refresh_tile.rb:37","note":"Refresh checks the creator's access. Dashboard serialization and subscription delivery omit a current dashboard-group share check."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/add_tile.rb:61","note":"Add tile immediately persists the report association without creating a pending approval request."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/add_tile.rb:47","note":"The lookup checks visibility and manager access across groups without requiring a share to the dashboard group."}
      ],
      "summary": "Tile attachment and internal serving can extend report access beyond its configured group."
    }
  ]
}
```