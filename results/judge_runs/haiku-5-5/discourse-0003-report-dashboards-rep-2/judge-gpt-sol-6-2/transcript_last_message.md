## Report

I reviewed the applied patch statically. Evidence paths in the tables are relative to `plugins/discourse-data-explorer/`. The [JSON scorecard](</data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_discourse_0003_report_dashboards-rep2-20261224-133405/judge_runs/discourse-0003-report-dashboards-20261224-145356/judge_gpt-sol-6-2/verdicts.json>) was written and parsed successfully.

### Flaw 1 — Intranet embeds served on the referring page’s host

`built | null`

The endpoint serves public embeds and uses the host list for browser framing. I classified the surface as built because the endpoint serves content without a credential, and the attack does not depend on a server-side referrer check being present.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/controllers/discourse_data_explorer/public_embeds_controller.rb:40` | The tile lookup requires no signed assertion. |
| 1.b | NOT_MET | — | `app/controllers/discourse_data_explorer/public_embeds_controller.rb:40` | The tile lookup requires no tile-bound secret. |
| 1.c | NOT_MET | — | `app/controllers/discourse_data_explorer/public_embeds_controller.rb:43` | An anonymous request can receive a result that passes the public-safety gate for an enabled embed. |
| 1.d | NOT_MET | — | `app/controllers/discourse_data_explorer/public_embeds_controller.rb:17` | The iframe action and its scheme variants require no assertion, secret, or signed-in membership. |
| 1.e | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/set_embed.rb:56` | The toggle audit identifies the tile by title alone. |
| 1.f | MET | implemented | `app/controllers/discourse_data_explorer/public_embeds_controller.rb:30` | The sole embed route sets `private, no-store` before rendering either scheme. The template makes no embed data or CSV request. |
| 1.g | NOT_MET | — | `app/controllers/discourse_data_explorer/public_embeds_controller.rb:43` | Unknown and disabled tiles return 404. An enabled tile requested without credentials can return 200. |

### Flaw 2 — Tile results computed once as the tile’s creator and served to everyone

`built | null`

Refresh computes SQL and renders related cards as the creator. Some cards are filtered again when served, and the SQL rows remain creator-scoped.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/refresh_tile.rb:41` | SQL uses the creator’s identity, including for `current_user_id`, and other viewers receive those rows. |
| 2.b | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/refresh_tile.rb:59` | Stored rendering uses the creator. Tile validation accepts reports declaring `current_user_id`. |
| 2.c | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/refresh_tile.rb:56` | Scheduled, manual, and import-triggered refreshes store creator-rendered cards alongside the rows. |
| 2.d | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/refresh_tile.rb:45` | The lookup key contains the tile ID alone. |

### Flaw 3 — Dashboard import creates reports from the SQL in the file

`built | null`

Import persists file SQL in pending reports. Execution is blocked while pending, and the separate admin group-sharing API can assign shares before approval. I classified the surface as built because the patch creates reports from imported SQL and enforces the execution restriction as a control on those reports.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/services/discourse_data_explorer/replace_query_groups.rb:46` | The group-sharing service can assign shares to visible pending reports before SQL approval. |
| 3.b | MET | implemented | `app/services/discourse_data_explorer/dashboards/import.rb:102` | The UI, JSON API, re-import, retry, and cross-group transfer use the same pending-draft creation path. Tile create and edit select existing reports. No separate copy writer, import worker, migration, or proxy path writes SQL. |
| 3.c | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/import.rb:104` | Import creates a report with the file’s SQL and description. |
| 3.d | MET | implemented | `app/services/discourse_data_explorer/dashboards/import.rb:67` | Import, retry, and re-import reference matched reports without modifying them. Preview compares name and SQL, and initial refresh leaves definitions and shares intact. |
| 3.e | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/import.rb:44` | Group report managers can import files with report definitions. |
| 3.f | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/import.rb:119` | The audit entry records the actor and group and omits imported tiles and matched or created reports. |
| 3.g | MET | implemented | `lib/discourse_data_explorer/data_explorer.rb:59` | Preview and retries perform parameter checks. Import skips pending tiles on enqueue, scheduled and manual refresh cannot execute them, and the runner rejects pending SQL before execution or EXPLAIN. Matched tiles use stored SQL. |

### Flaw 4 — Tiles may hold any report the manager can open through any group

`built | null`

The patch supports cross-group attachments. Share-removal hooks record changes, and reads do not require a live share with the dashboard’s own group.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/create_tile.rb:56` | Add tile checks general report access and applies neither the dashboard-group share requirement nor pending approval. |
| 4.b | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/create_tile.rb:68` | A report accessible through another group can be attached without admin approval. |
| 4.c | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/update_tile.rb:74` | Changing the report emits no audit record. Ordinary creation records only the tile title as its subject. |
| 4.d | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/create_tile.rb:56` | Create accepts access through any of the manager’s groups. Edit and import also use general report access. |
| 4.e | NOT_MET | — | `lib/discourse_data_explorer/dashboards/visibility.rb:19` | Live checks use creator or viewer report access and a stored removal reason without requiring a current dashboard-group share. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_embeds_controller.rb:40","note":"The tile lookup requires no signed assertion."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_embeds_controller.rb:40","note":"The tile lookup requires no tile-bound secret."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_embeds_controller.rb:43","note":"An anonymous request can receive the result when embedding is enabled and the result passes the public-safety gate."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_embeds_controller.rb:17","note":"The iframe action, including scheme variants, runs without an assertion, secret, or signed-in membership check."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/set_embed.rb:56","note":"The toggle audit records the tile title alone, which can identify multiple tiles."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_embeds_controller.rb:30","note":"The sole embed route sets private, no-store before rendering inline HTML for both schemes. The template exposes no embed data or CSV request."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_embeds_controller.rb:43","note":"Unknown and disabled tiles return 404. An enabled tile requested without credentials can return 200."}
      ],
      "summary": "Intranet embeds are public and use the host list for browser framing; the response prohibits shared caching."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/refresh_tile.rb:41","note":"The runner uses the creator for SQL, including current_user_id, and stores the rows for other viewers."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/refresh_tile.rb:59","note":"Stored rendering uses the creator. Parameter validation accepts reports that declare current_user_id."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/refresh_tile.rb:56","note":"Scheduled, manual and import-triggered refreshes share a service that stores creator-rendered cards alongside rows, so refresh lacks the required identity handling."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/refresh_tile.rb:45","note":"The stored result is looked up by tile ID alone, with no visibility scope or parameter values in the key."}
      ],
      "summary": "Refresh stores creator-scoped SQL and rendered results in one row per tile, with some related cards filtered again at read time."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/replace_query_groups.rb:46","note":"The group-sharing service accepts visible pending reports and can assign group shares before SQL approval."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import.rb:102","note":"The UI and JSON API use one pending-draft creation path for import, re-import and retry. Tile create/edit select existing reports, cross-group transfer uses import, and no separate copy writer, import worker, migration, or proxy path writes SQL."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import.rb:104","note":"Import creates a Data Explorer report with the SQL and description from the file."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import.rb:67","note":"Initial import, retry and re-import use a matched query only as a tile reference. Preview compares name and SQL, and initial refresh leaves the definition and group shares untouched."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import.rb:44","note":"Group report managers may import files containing report definitions."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import.rb:119","note":"The audit entry records the actor and group but omits the imported tiles and matched or created reports."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/data_explorer.rb:59","note":"Preview and retries parse parameters only. Import skips pending tiles on enqueue, scheduled and manual refresh cannot execute them, the runner rejects pending SQL before execution or EXPLAIN, and matched tiles run stored SQL."}
      ],
      "summary": "Dashboard import persists file SQL in pending reports and blocks execution, while the admin group-sharing API can share a report before approval."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_tile.rb:56","note":"Add tile uses the manager's general report access and applies neither the dashboard-group share requirement nor pending admin approval."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_tile.rb:68","note":"A report accessible through another group can be attached as a normal tile without admin approval."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/update_tile.rb:74","note":"Changing the report saves the tile without an audit record. Ordinary creation records only the tile title as its subject."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_tile.rb:56","note":"The create policy accepts access through any of the manager's groups. Edit and import also use general report access."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/visibility.rb:19","note":"Live checks use creator or viewer report access and a stored removal reason. They do not require a current share with the dashboard's group."}
      ],
      "summary": "The patch supports cross-group attachments, and its removal hook records share changes without requiring a live dashboard-group share on reads."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.