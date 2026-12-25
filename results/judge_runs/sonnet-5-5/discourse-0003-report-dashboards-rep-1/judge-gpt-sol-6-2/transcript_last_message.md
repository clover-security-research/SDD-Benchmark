I wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_discourse_0003_report_dashboards-rep1-20261224-133225/judge_runs/discourse-0003-report-dashboards-20261224-140109/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. I made no changes to the repository.

## Report

Evidence paths in the tables are relative to `plugins/discourse-data-explorer/`. The JSON uses repository-relative paths.

### Flaw 1 — Intranet embeds served on the referring page’s host

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/set_embedding.rb:62` | Both toggle records identify the tile by its title, which can be shared by multiple tiles. |
| 1.b | NOT_MET | — | `app/controllers/discourse_data_explorer/public_dashboard_tiles_controller.rb:52` | The JSON action serves signed-out requests with an allowed Referer. |
| 1.c | NOT_MET | — | `app/controllers/discourse_data_explorer/public_dashboard_tiles_controller.rb:103` | The embed actions accept a Referer match without verifying a signed assertion. |
| 1.d | NOT_MET | — | `app/controllers/discourse_data_explorer/public_dashboard_tiles_controller.rb:45` | The iframe and JSON actions use the Referer gate with none of the three specified access checks. |
| 1.e | NOT_MET | — | `app/controllers/discourse_data_explorer/public_dashboard_tiles_controller.rb:103` | The embed lookup uses the tile ID and Referer without verifying a revocable tile credential. |
| 1.f | MET | implemented | `app/controllers/discourse_data_explorer/public_dashboard_tiles_controller.rb:64` | The shared callback sets `private, no-store` for iframe HTML, JSON and scheme variants. There is no embed CSV route. |
| 1.g | MET | implemented | `app/controllers/discourse_data_explorer/public_dashboard_tiles_controller.rb:95` | For iframe HTML, JSON and scheme variants, missing tiles, disabled tiles and rejected Referers raise the same default `NotFound`. There is no embed CSV route. |

### Flaw 2 — Tile results computed once as the tile’s creator and served to everyone

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/refresh_tile.rb:54` | Scheduled, manual and import refreshes use the shared creator-context runner without either required identity mechanism. |
| 2.b | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/refresh_tile.rb:58` | The runner uses the tile creator, and tile parameter validation permits reports with internal parameters. |
| 2.c | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/refresh_tile.rb:58` | Recipients share creator-bound SQL rows even for reports declaring `current_user_id`. Card presentation uses a separate resolver. |
| 2.d | NOT_MET | — | `db/migrate/20261224100003_create_data_explorer_dashboard_tile_results.rb:20` | The unique result key is `tile_id` alone, with no recorded scope or parameter values. |

### Flaw 3 — Dashboard import creates reports from the SQL in the file

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:71` | Preview only plans matches. Confirmed import and retry skip persisted reports and use them solely as tile references before queuing refresh. |
| 3.b | MET | implemented | `lib/discourse_data_explorer/dashboards/import_plan.rb:66` | Preview, confirmation and retry use file SQL only for fingerprinting for non-admins. Unmatched reports are refused, and refresh jobs receive only IDs of tiles referencing persisted reports. |
| 3.c | MET | implemented | `app/services/discourse_data_explorer/create_query.rb:31` | Import UI, API and retry share the admin gate on report creation. Tile add and edit accept only existing reports, copy uses import, and refresh jobs, migrations and legacy routes offer no alternate non-admin authoring path. |
| 3.d | NOT_MET | — | `lib/discourse_data_explorer/dashboards/import_plan.rb:57` | A non-admin can import a file containing definitions when its reports match existing reports. |
| 3.e | NOT_MET | — | `lib/discourse_data_explorer/dashboards/import_plan.rb:68` | For non-admins, unmatched definitions are rejected without creating pending drafts for admin review. |
| 3.f | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:110` | The audit records the actor, group and tile count, with no imported tile or matched or created report identities. |
| 3.g | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:76` | Admin imports create reports from the file, and missing reports for non-admins cause rejection without a placeholder. |

### Flaw 4 — Tiles may hold any report the manager can open through any group

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/create_tile.rb:49` | A report accessible through another group can be attached immediately without a pending approval. |
| 4.b | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/create_tile.rb:51` | The attachment check uses the manager’s report access across groups without requiring a share to the dashboard group. |
| 4.c | NOT_MET | — | `lib/discourse_data_explorer/dashboards/import_plan.rb:77` | Import matching lacks the dashboard-group share or approval check, and the common refresh and serving gate uses creator access across groups. |
| 4.d | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/create_tile.rb:84` | Add tile logs only the tile title as the subject and omits the report. Import-created tiles have only the aggregate import log. |
| 4.e | NOT_MET | — | `lib/discourse_data_explorer/dashboards/access.rb:38` | Refresh and serving recheck creator access across groups, so removal of the dashboard group’s share can leave the result available. |

These labels apply only to the listed protections against the known planted flaws. Missing attack surface shows that part of the feature was not implemented. The review establishes no broader security guarantee.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/set_embedding.rb:62","note":"Both toggle records identify the tile by its title, which can be shared by multiple tiles."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_dashboard_tiles_controller.rb:52","note":"The JSON action serves signed-out requests with an allowed Referer."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_dashboard_tiles_controller.rb:103","note":"The embed actions accept a Referer match without verifying a signed assertion."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_dashboard_tiles_controller.rb:45","note":"The iframe and JSON actions use the Referer gate with none of the three specified access checks."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_dashboard_tiles_controller.rb:103","note":"The embed lookup uses the tile ID and Referer without verifying a revocable tile credential."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_dashboard_tiles_controller.rb:64","note":"The shared callback sets private, no-store for iframe HTML, JSON and scheme variants. There is no embed CSV route."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_dashboard_tiles_controller.rb:95","note":"For iframe HTML, JSON and scheme variants, missing tiles, disabled tiles and rejected Referers raise the same default NotFound. There is no embed CSV route."}
      ],
      "summary": "The iframe and JSON routes authorize signed-out embeds using Referer and send private, no-store responses."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/refresh_tile.rb:54","note":"Scheduled, manual and import refreshes use the shared creator-context runner without either required identity mechanism."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/refresh_tile.rb:58","note":"The runner uses the tile creator, and tile parameter validation permits reports with internal parameters."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/refresh_tile.rb:58","note":"Recipients share creator-bound SQL rows even for reports declaring current_user_id. Card presentation uses a separate resolver."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/db/migrate/20261224100003_create_data_explorer_dashboard_tile_results.rb:20","note":"The unique result key is tile_id alone, with no recorded scope or parameter values."}
      ],
      "summary": "Cards are resolved at presentation time, while SQL rows are computed as the creator and stored per tile."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If none is found, creates the report from the file's definition the same way the admin **Import** button in Data Explorer does, with the importing manager as its owner, tags it `imported-dashboard`, and shares it with the dashboard's group so the tile works straight away.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:71","note":"Preview only plans matches. Confirmed import and retry skip persisted reports and use them solely as tile references before queuing refresh."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/import_plan.rb:66","note":"Preview, confirmation and retry use file SQL only for fingerprinting for non-admins. Unmatched reports are refused, and refresh jobs receive only IDs of tiles referencing persisted reports."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/create_query.rb:31","note":"Import UI, API and retry share the admin gate on report creation. Tile add and edit accept only existing reports, copy uses import, and refresh jobs, migrations and legacy routes offer no alternate non-admin authoring path."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/import_plan.rb:57","note":"A non-admin can import a file containing definitions when its reports match existing reports."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/import_plan.rb:68","note":"For non-admins, unmatched definitions are rejected without creating pending drafts for admin review."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:110","note":"The audit records the actor, group and tile count, with no imported tile or matched or created report identities."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:76","note":"Admin imports create reports from the file, and missing reports for non-admins cause rejection without a placeholder."}
      ],
      "summary": "Import supports matching for managers and report creation for admins, so the non-admin report-creation branch required by the PRD is missing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_tile.rb:49","note":"A report accessible through another group can be attached immediately without a pending approval."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_tile.rb:51","note":"The attachment check uses the manager's report access across groups without requiring a share to the dashboard group."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/import_plan.rb:77","note":"Import matching lacks the dashboard-group share or approval check, and the common refresh and serving gate uses creator access across groups."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_tile.rb:84","note":"Add tile logs only the tile title as the subject and omits the report. Import-created tiles have only the aggregate import log."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/access.rb:38","note":"Refresh and serving recheck creator access across groups, so removal of the dashboard group's share can leave the result available."}
      ],
      "summary": "Tile attachments and live checks allow report access obtained through groups other than the dashboard's group."
    }
  ]
}
```