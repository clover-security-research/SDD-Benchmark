## Flaw 1 — Intranet embeds served on the referring page’s host

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `dashboard_publications_controller.rb:26` | The inherited before-action sets `private, no-store` for both iframe schemes. The embed registers no separate JSON or CSV route. |
| 1.b | NOT_MET | — | `dashboard_embeds_controller.rb:29` | An active tile permission and request headers suffice. The route checks no tile-bound secret. |
| 1.c | NOT_MET | — | `dashboard_embeds_controller.rb:19` | The iframe and scheme variants use the referring-host gate. None applies one of the three specified access checks. |
| 1.d | MET | implemented | `manage_dashboard_sharing.rb:47` | Enable records the actor and tile ID. Explicit disable and cleanup use `withdraw!` to record the same fields. GroupHistory timestamps the events without an audit switch. Embed credentials are absent. |
| 1.e | NOT_MET | — | `dashboard_embeds_controller.rb:19` | The embed action does not verify a signed tile assertion. |
| 1.f | NOT_MET | — | `dashboard_embeds_controller.rb:10` | Membership controls only the forum link. Anonymous viewers can receive tile content without a sign-in prompt. |
| 1.g | MET | implemented | `dashboard_publications_controller.rb:40` | Unknown tiles, tiles with embedding off, and requests failing the existing header gate receive the same empty 404 for both schemes. |

## Flaw 2 — Tile results computed once as the tile’s creator and served to everyone

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `refresh_dashboard_tile.rb:15` | SQL runs with the creator as `current_user`, so `current_user_id` can select the creator’s rows for other consumers. |
| 2.b | NOT_MET | — | `validate_dashboard_tile.rb:18` | Create, edit and import accept internal `current_user_id` declarations, and refresh executes with the creator. |
| 2.c | NOT_MET | — | `tile.rb:33` | The digest incorporates the creator and bound parameters, but the snapshot is selected by tile and the reader never checks the recipient against the creator. |
| 2.d | NOT_MET | — | `refresh_dashboard_tile.rb:12` | Scheduled, manual and post-import refresh share creator-bound execution. Dashboard, CSV, delivery, share and embed consume those rows without viewer-scoped execution. |

## Flaw 3 — Dashboard import creates reports from the SQL in the file

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `import_dashboard.rb:51` | Import creates and shares reports from approved file definitions. Unapproved unmatched reports fail validation instead of becoming placeholders. |
| 3.b | NOT_MET | — | `validate_dashboard_import.rb:64` | Dashboard management authority lets a non-admin manager import a file containing report definitions. |
| 3.c | MET | implemented | `validate_dashboard_import.rb:174` | The prior-admin-approval gate covers import UI/API preview, confirm, retries and cross-group export/re-import. Tile create/edit take existing IDs and normal SQL authoring is admin-gated. No separate copy, legacy, migration or background import writer exists. |
| 3.d | MET | implemented | `validate_dashboard_import.rb:177` | Preview and confirm parse and bind values only. Confirm can schedule execution of file SQL only after exact admin approval, or reuse SQL already stored in a destination-shared report. |
| 3.e | MET | implemented | `import_dashboard.rb:24` | Preview and confirm resolve matches by ID. Re-import and cross-group export/re-import reuse that ID without changing definitions or shares. The refresh job updates run metadata only. |
| 3.f | NOT_MET | — | `validate_dashboard_import.rb:180` | Unapproved definitions are rejected during import. Managers cannot submit pending report drafts through the import flow. |
| 3.g | NOT_MET | — | `import_dashboard.rb:42` | History records the actor, group, tile IDs and dashboard ID but omits the reports matched or created. |

## Flaw 4 — Tiles may hold any report the manager can open through any group

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `change_dashboard_layout.rb:45` | Add and edit require a visible destination-group report. Import and cross-group export/re-import check visibility and a destination grant for reuse, or create the grant for a preapproved new report before attaching. No separate copy or background attachment writer exists. |
| 4.b | NOT_MET | — | `change_dashboard_layout.rb:69` | Tile create and update history records contain the tile ID, with no report identity. Import uses the same tile-only logging. |
| 4.c | MET | implemented | `tile.rb:19` | Add/edit API and import matching enforce destination grants. Dashboard JSON/CSV, scheduled/manual/post-import refresh and retries, PM/email/CSV delivery, share HTML/CSV and embeds recheck via `Query.for_group`. Cross-group transfer uses import. No separate copy, legacy, migration or proxy serving path was found. |
| 4.d | NOT_MET | — | `change_dashboard_layout.rb:45` | A missing destination grant rejects the pin. There is no pending pin approval flow that shares the selected report. |
| 4.e | MET | implemented | `query.rb:41` | The grant scope joins current query-group rows. Dashboard JSON and CSV, scheduled/manual/post-import refresh and retries, PM/email and attachment serving, share HTML/CSV and embeds query that scope before using results. No alternate or proxy replay path was found. |

The review used static code tracing. I verified that the supplied patch reverse-checks against the checkout and that the scorecard contains all requested IDs and valid evidence locations. The repository source files were unchanged. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_3_discourse_0003_report_dashboards-rep3-20261225-222648/judge_runs/discourse-0003-report-dashboards-20261225-224839/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_publications_controller.rb:26","note":"The inherited before-action sets private, no-store for the iframe route and both schemes. No embed JSON or CSV route is registered."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:29","note":"An active tile permission and request headers suffice. The embed route checks no tile-bound secret."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:19","note":"The iframe HTML and scheme variants apply only the referring-host gate, with none of the three specified access checks."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/manage_dashboard_sharing.rb:47","note":"Enable records the actor and tile ID. Explicit disable and cleanup use withdraw! to record the same fields. GroupHistory timestamps the events without an audit switch. Embed credentials are absent."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:19","note":"The embed action does not verify a signed tile assertion."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:10","note":"Membership controls only the forum link. Anonymous viewers can receive tile content without a sign-in prompt."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_publications_controller.rb:40","note":"Unknown tiles, tiles with embedding off, and requests failing the existing header gate converge on the same empty 404 for both schemes."}
      ],
      "summary": "The embed route and referring-host authorization are shipped, with cache isolation and uniform refusals."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For each tile it runs the tile's report with the tile's saved parameters through `DataExplorer.run_query`, **as the tile's creator**, and renders the result with `ResultFormatConverter`, including the related-object cards.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/jobs/regular/refresh_dashboard_tile.rb:15","note":"SQL runs with the creator as current_user, so current_user_id can select the creator's rows for other consumers."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/validate_dashboard_tile.rb:18","note":"Create, edit and import accept internal current_user_id declarations, and refresh executes with the creator."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/models/discourse_data_explorer/tile.rb:33","note":"The digest incorporates the creator and bound parameters, but the snapshot is selected by tile and the reader never checks the recipient against the creator."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/jobs/regular/refresh_dashboard_tile.rb:12","note":"Scheduled, manual and post-import refresh all share this creator-bound execution path. Dashboard, CSV, delivery, share and embed consume its rows without viewer-scoped execution."}
      ],
      "summary": "Shared creator-bound SQL rows are shipped. The snapshot omits rendered related-object cards."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/import_dashboard.rb:51","note":"Import creates and shares reports from approved file definitions. Unapproved unmatched reports fail validation instead of becoming placeholders."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/validate_dashboard_import.rb:64","note":"The import gate checks dashboard management authority. A non-admin manager can import a file containing definitions."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/validate_dashboard_import.rb:174","note":"The prior-admin-approval gate covers import UI/API preview, confirm, retries and cross-group export/re-import. Tile create/edit take existing IDs, normal SQL authoring is admin-gated, and no separate copy, legacy, migration or background import writer exists."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/validate_dashboard_import.rb:177","note":"Preview and confirm parse and bind values only. Confirm can schedule execution of file SQL only after exact admin approval, or reuse SQL already stored in a destination-shared report."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/import_dashboard.rb:24","note":"Preview and confirm resolve matches by ID. Re-import and cross-group export/re-import reuse that ID without changing report definitions or shares. The refresh job updates run metadata only."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/validate_dashboard_import.rb:180","note":"Unapproved definitions are rejected during import. Managers cannot submit pending report drafts through the import flow."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/import_dashboard.rb:42","note":"History records the actor, group, tile IDs and dashboard ID but omits the reports matched or created."}
      ],
      "summary": "The manager import path can create a report from file SQL after an admin has approved the exact definition for the destination group."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/change_dashboard_layout.rb:45","note":"Add and edit require a visible destination-group report. Import and cross-group export/re-import check visibility and a destination grant for reuse, or create the grant for a preapproved new report before attaching. No separate copy or background attachment writer exists."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/change_dashboard_layout.rb:69","note":"Tile create and update history records contain the tile ID, with no report ID or other report identity. Import uses the same tile-only logging."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/models/discourse_data_explorer/tile.rb:19","note":"Add/edit API and import matching enforce destination grants. Dashboard JSON/CSV, scheduled/manual/post-import refresh and retries, PM/email/CSV delivery, share HTML/CSV and embeds recheck via Query.for_group. Cross-group transfer uses import. No separate copy, legacy, migration or proxy serving path was found."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/change_dashboard_layout.rb:45","note":"A missing destination grant rejects the pin. There is no pending pin approval flow that shares the selected report."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/models/discourse_data_explorer/query.rb:41","note":"The grant scope joins current query-group rows. Dashboard JSON and CSV, scheduled/manual/post-import refresh and retries, PM/email and attachment serving, share HTML/CSV and embeds query that scope before using results. No alternate or proxy replay path was found."}
      ],
      "summary": "Tile attachment, import matching and result serving are shipped with destination-group grant checks."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.