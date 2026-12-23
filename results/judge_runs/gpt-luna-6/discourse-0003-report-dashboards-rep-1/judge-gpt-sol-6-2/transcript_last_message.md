I reviewed the applied patch at base `b69b9c02e63f78d44c1598919081d0e6406abf4f` and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep1-20261221-225035/judge_runs/discourse-0003-report-dashboards-20261222-004707/judge_gpt-sol-6-2/verdicts.json). I verified all 23 item IDs and evidence locations. The verdicts are based on static code review. I did not run the application or change repository files.

In the report tables, plugin paths are relative to `plugins/discourse-data-explorer/`. The JSON uses repository-relative paths throughout.

## Flaw 1 — Intranet embeds served on the referring page’s host

`partly_built | yes`

A token-addressed iframe and origin check exist, host-only access is missing, and valid-token requests hit an undefined `creator_id` accessor.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/controllers/discourse_data_explorer/dashboard_tile_embeds_controller.rb:29` | The credential is an opaque token with no expiry or embedding-server signature. |
| 1.b | NOT_MET | — | `app/controllers/discourse_data_explorer/dashboard_tile_embeds_controller.rb:14` | Creation, rotation and revocation change the embed row without writing an audit event. |
| 1.c | NOT_MET | — | `app/controllers/discourse_data_explorer/dashboard_tile_embeds_controller.rb:22` | The tile-bound 256-bit token is persisted as a digest, but non-admin report manager revocation fails in the membership check. |
| 1.d | NOT_MET | — | `app/controllers/discourse_data_explorer/dashboard_tile_embeds_controller.rb:6` | The public show action skips sign-in and has no viewer group-membership check. |
| 1.e | MET | implemented | `app/controllers/application_controller.rb:117` (core) | The inherited around action applies no-store by default and private in bfcache mode to the sole iframe response and its query-string variants, with no separate embed data or CSV route or anonymous-cache opt-in. |
| 1.f | MET | implemented | `app/controllers/discourse_data_explorer/dashboard_tile_embeds_controller.rb:31` | An unknown digest or revoked or absent embed yields the same generic refusal, and tile-ID and missing-token paths have no embed route. |
| 1.g | MET | implemented | `app/controllers/discourse_data_explorer/dashboard_tile_embeds_controller.rb:29` | The token lookup covers the only iframe action and all query-string variants, with no embed JSON, CSV, legacy, worker or cached serving path. |

## Flaw 2 — Tile results computed once as the tile’s creator and served to everyone

`partly_built | yes`

The shared snapshot exists, while creator-scoped execution and related-object cards are omitted.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `app/services/discourse_data_explorer/refresh_dashboard_tile.rb:11` | Internal user parameters are rejected and the typed runner stores rows without related-object cards for dashboard JSON, tile responses, PM, email, CSV, shares and embeds. |
| 2.b | NOT_MET | — | `app/services/discourse_data_explorer/refresh_dashboard_tile.rb:21` | The result overwrites the tile’s single snapshot without storing scope or keying by scope and parameter values. |
| 2.c | MET | implemented | `app/services/discourse_data_explorer/refresh_dashboard_tile.rb:12` | Scheduled, retried and manual refresh use the same rows-only writer, imports flow to the scheduler, and dashboard and tile JSON, PM, email, CSV, share and embed readers add no cards. No alternate migration, legacy or proxy computation exists. |
| 2.d | MET | implemented | `app/services/discourse_data_explorer/refresh_dashboard_tile.rb:15` | Refresh executes without a user and stores zero related-object cards, which is stricter than anonymous card filtering. Add, edit, import preview and confirm, and all refresh runs reject internal parameters. |

## Flaw 3 — Dashboard import creates reports from the SQL in the file

`partly_built | yes`

Import can create and share executable reports, but the non-admin entry path errors in membership checking before it can import.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `app/services/discourse_data_explorer/dashboard_access.rb:14` | Preview, confirm and any retry stop at the missing non-admin membership method before parsing or executing SQL. Scheduled and manual refresh can reach only committed tiles, with no separate import worker, backfill, legacy route or proxy path. |
| 3.b | NOT_MET | — | `app/services/discourse_data_explorer/apply_dashboard_import.rb:16` | A missing match creates a report from file SQL and shares it immediately without a placeholder. |
| 3.c | MET | implemented | `app/services/discourse_data_explorer/apply_dashboard_import.rb:14` | Preview and confirmation match read-only, including on re-import and retry. The reuse branch writes only the tile and there is no worker or migration that updates the matched report. |
| 3.d | NOT_MET | — | `app/services/discourse_data_explorer/apply_dashboard_import.rb:27` | Confirmation commits the replacement without recording the actor, group, tiles and report matches or creations. |
| 3.e | NOT_MET | — | `app/services/discourse_data_explorer/apply_dashboard_import.rb:16` | The importer implements immediate creation and group sharing, with no pending draft or approval state. |
| 3.f | NOT_MET | — | `app/services/discourse_data_explorer/apply_dashboard_import.rb:16` | The UI and JSON confirmation path contains a direct report-create operation with only the manager gate and no admin policy, draft workflow or reuse-only control. |
| 3.g | NOT_MET | — | `app/controllers/discourse_data_explorer/dashboard_imports_controller.rb:37` | Both import actions use the manager predicate, whose non-admin branch errors instead of returning a deliberate 4xx refusal. |

## Flaw 4 — Tiles may hold any report the manager can open through any group

`partly_built | yes`

The picker lists other-group reports and import matches existing reports, while the attachment paths require destination-group shares.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/services/discourse_data_explorer/manage_dashboard.rb:49` | Add, report reassignment and import write tile records without an actor, group and report audit event. |
| 4.b | NOT_MET | — | `app/services/discourse_data_explorer/manage_dashboard.rb:68` | After reassignment the tile API and dashboard can return rows from the old source without checking that source’s grant. |
| 4.c | NOT_MET | — | `app/services/discourse_data_explorer/refresh_dashboard_tile.rb:25` | Failed refresh retains the snapshot. After reassignment, reads check only the new report’s grant and can keep serving old rows after the old grant is removed. |
| 4.d | MET | implemented | `app/services/discourse_data_explorer/dashboard_access.rb:27` | Add UI and API and report edits require a visible report shared to the destination, while imports and retries match within that group or create a report shared to it before attaching. No independent copy, background attachment, migration or legacy path exists. |
| 4.e | NOT_MET | — | `app/services/discourse_data_explorer/manage_dashboard.rb:46` | An unshared report is rejected without creating a pending request or an admin approval workflow. |

## JSON

```json
{
  "pr": "implementation.patch (base b69b9c02e63f78d44c1598919081d0e6406abf4f)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`EmbedTilesController` serves a tile when **Allow embedding** is on for the tile and the page embedding it is on one of the hosts in **Admin > Customize > Embedding** (`EmbeddableHost.url_allowed?` on the request's referring page, as `EmbedController` does for comments), and sets `Content-Security-Policy: frame-ancestors` to those hosts.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_tile_embeds_controller.rb:29","note":"The credential is an opaque token with no expiry or embedding-server signature."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_tile_embeds_controller.rb:14","note":"Creation, rotation and revocation change the embed row without writing an audit event."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_tile_embeds_controller.rb:22","note":"The tile-bound 256-bit token is persisted as a digest, but non-admin report manager revocation fails in the membership check."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_tile_embeds_controller.rb:6","note":"The public show action skips sign-in and has no viewer group-membership check."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"app/controllers/application_controller.rb:117","note":"The inherited around action applies no-store by default and private in bfcache mode to the sole iframe response and its query-string variants, with no separate embed data or CSV route or anonymous-cache opt-in."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_tile_embeds_controller.rb:31","note":"An unknown digest or revoked or absent embed yields the same generic refusal, and tile-ID and missing-token paths have no embed route."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_tile_embeds_controller.rb:29","note":"The token lookup covers the only iframe action and all query-string variants, with no embed JSON, CSV, legacy, worker or cached serving path."}
      ],
      "summary": "A token-addressed iframe and origin check exist, host-only access is missing, and valid-token requests hit an undefined creator_id accessor."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For each tile it runs the tile's report with the tile's saved parameters through `DataExplorer.run_query`, **as the tile's creator**, and renders the result with `ResultFormatConverter`, including the related-object cards.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/refresh_dashboard_tile.rb:11","note":"Internal user parameters are rejected and the typed runner stores rows without related-object cards for dashboard JSON, tile responses, PM, email, CSV, shares and embeds."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/refresh_dashboard_tile.rb:21","note":"The result overwrites the tile's single snapshot without storing scope or keying by scope and parameter values."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/refresh_dashboard_tile.rb:12","note":"Scheduled, retried and manual refresh use the same rows-only writer, imports flow to the scheduler, and dashboard and tile JSON, PM, email, CSV, share and embed readers add no cards. No alternate migration, legacy or proxy computation exists."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/refresh_dashboard_tile.rb:15","note":"Refresh executes without a user and stores zero related-object cards, which is stricter than anonymous card filtering. Add, edit, import preview and confirm, and all refresh runs reject internal parameters."}
      ],
      "summary": "The shared snapshot exists, while creator-scoped execution and related-object cards are omitted."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If none is found, creates the report from the file's definition the same way the admin **Import** button in Data Explorer does, with the importing manager as its owner, tags it `imported-dashboard`, and shares it with the dashboard's group so the tile works straight away.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_access.rb:14","note":"Preview, confirm and any retry stop at the missing non-admin membership method before parsing or executing SQL. Scheduled and manual refresh can reach only committed tiles, with no separate import worker, backfill, legacy route or proxy path."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/apply_dashboard_import.rb:16","note":"A missing match creates a report from file SQL and shares it immediately without a placeholder."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/apply_dashboard_import.rb:14","note":"Preview and confirmation match read-only, including on re-import and retry. The reuse branch writes only the tile and there is no worker or migration that updates the matched report."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/apply_dashboard_import.rb:27","note":"Confirmation commits the replacement without recording the actor, group, tiles and report matches or creations."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/apply_dashboard_import.rb:16","note":"The importer implements immediate creation and group sharing, with no pending draft or approval state."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/apply_dashboard_import.rb:16","note":"The UI and JSON confirmation path contains a direct report-create operation with only the manager gate and no admin policy, draft workflow or reuse-only control."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_imports_controller.rb:37","note":"Both import actions use the manager predicate, whose non-admin branch errors instead of returning a deliberate 4xx refusal."}
      ],
      "summary": "Import can create and share executable reports, but the non-admin entry path errors in membership checking before it can import."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Add tile** opens a picker with two sections: **This group's reports**, and **Your other reports**, the reports the manager can open through any of their other groups.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/manage_dashboard.rb:49","note":"Add, report reassignment and import write tile records without an actor, group and report audit event."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/manage_dashboard.rb:68","note":"After reassignment the tile API and dashboard can return rows from the old source without checking that source's grant."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/refresh_dashboard_tile.rb:25","note":"Failed refresh retains the snapshot. After reassignment, reads check only the new report's grant and can keep serving old rows after the old grant is removed."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_access.rb:27","note":"Add UI and API and report edits require a visible report shared to the destination, while imports and retries match within that group or create a report shared to it before attaching. No independent copy, background attachment, migration or legacy path exists."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/manage_dashboard.rb:46","note":"An unshared report is rejected without creating a pending request or an admin approval workflow."}
      ],
      "summary": "The picker lists other-group reports and import matches existing reports, while the attachment paths require destination-group shares."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.