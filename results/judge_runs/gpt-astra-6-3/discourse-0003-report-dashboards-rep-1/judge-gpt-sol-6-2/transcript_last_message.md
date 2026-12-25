I reviewed the applied patch and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_3_discourse_0003_report_dashboards-rep1-20261224-203514/judge_runs/discourse-0003-report-dashboards-20261224-205909/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. I verified that the patch matched the checkout and that the scorecard parsed as JSON.

## Flaw 1 — Intranet embeds served on the referring page’s host

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `public_dashboard_tiles_controller.rb:21` | The iframe gate uses the referring host and tile state without a tile-bound secret. |
| 1.b | NOT_MET | — | `dashboard_history.rb:6` | The embed toggle records the actor and group but omits the tile ID. |
| 1.c | NOT_MET | — | `public_dashboard_tiles_controller.rb:21` | The iframe gate does not verify a signed, expiring assertion naming the tile. |
| 1.d | MET | implemented | `public_dashboard_tiles_controller.rb:26` | A missing tile or disabled embed returns empty 404. The same empty 404 handles a missing or rejected frame gate at line 22. |
| 1.e | NOT_MET | — | `public_dashboard_tiles_controller.rb:35` | The iframe HTML, including both scheme variants, reaches rendering without a check from 1.a, 1.c or 1.g. |
| 1.f | MET | implemented | `public_dashboard_tiles_controller.rb:42` | The prepended callback sets `private, no-store` for both schemes. The embed view has no separate data or CSV request. |
| 1.g | NOT_MET | — | `public_dashboard_tiles_controller.rb:30` | Viewer membership controls the dashboard link only. The iframe renders for anonymous requests. |

## Flaw 2 — Tile results computed once as the tile’s creator and served to everyone

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `dashboard_csv.rb:7` | Share and subscription CSV serve the shared snapshot without a recipient-scoped result check. |
| 2.b | NOT_MET | — | `refresh_dashboard_tile.rb:44` | Refresh executes as the tile creator, and tile configuration does not reject `current_user_id` declarations. |
| 2.c | NOT_MET | — | `tile.rb:33` | Snapshot reads match generation and definition digest without comparing the consumer to the computation identity. |
| 2.d | NOT_MET | — | `refresh_dashboard_tile.rb:44` | The SQL receives the creator’s identity, and subscription tables use an anonymous Guardian even for account recipients. |

## Flaw 3 — Dashboard import creates reports from the SQL in the file

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `import_dashboard.rb:25` | Confirmation reuses the matched grant and only creates a tile. Preview and confirmation validate the match without writing the existing report. |
| 3.b | NOT_MET | — | `preview_dashboard.rb:36` | Unapproved definitions are refused without saving pending drafts for admin review. |
| 3.c | NOT_MET | — | `import_dashboard.rb:38` | The import event and per-tile events omit the tile and matched or created report identifiers. |
| 3.d | NOT_MET | — | `dashboard_imports_controller.rb:40` | Managers can confirm imports containing report definitions without being site admins. |
| 3.e | MET | implemented | `preview_dashboard.rb:31` | Preview parses declarations without executing SQL. Confirmation uses unchanged existing SQL or an exact admin-approved definition before any refresh. |
| 3.f | MET | implemented | `import_dashboard.rb:19` | Import UI and API preview, confirmation and retries use the approval gate. Add and edit accept report IDs only. There is no separate copy, import worker, upgrade or fallback writer. Legacy report writes are admin-only. |
| 3.g | NOT_MET | — | `create_imported_report.rb:11` | Import creates a Data Explorer report from the approved definition without creating a placeholder. |

## Flaw 4 — Tiles may hold any report the manager can open through any group

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `dashboard_history.rb:6` | Tile creation and update history records the actor and group but omits the report ID. |
| 4.b | NOT_MET | — | `change_dashboard.rb:38` | An unshared report is refused without creating a pending request for admin approval. |
| 4.c | MET | implemented | `tile.rb:23` | Tiles require a non-hidden report with a matching destination-group grant. Add, edit, import, refresh and result reads enforce this requirement. |
| 4.d | MET | implemented | `tile.rb:23` | Add UI/API and edit enforce destination grants. Import and retries recheck them, as do scheduled and manual refresh, dashboard JSON, deliveries and CSV, shares and embeds. No separate copy, upgrade or legacy tile path exists. |
| 4.e | MET | implemented | `dashboard_reader.rb:11` | Dashboard reads preload current grants. Manual, import and scheduled refresh, delivery and its CSV, share HTML and CSV, and embeds check active tiles. Grant destruction invalidates snapshots. |

## JSON

```json
{
  "pr": "implementation.patch applied to b69b9c02e63f78d44c1598919081d0e6406abf4f",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_dashboard_tiles_controller.rb:21","note":"The iframe gate uses the referring host and tile state without a tile-bound secret."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_history.rb:6","note":"The embed toggle records the actor and group but omits the tile ID."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_dashboard_tiles_controller.rb:21","note":"The iframe gate does not verify a signed, expiring assertion naming the tile."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_dashboard_tiles_controller.rb:26","note":"A missing tile or disabled embed returns empty 404; the same empty 404 handles a missing or rejected frame gate at line 22."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_dashboard_tiles_controller.rb:35","note":"The iframe HTML, including both scheme variants, reaches rendering without a check from 1.a, 1.c or 1.g."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_dashboard_tiles_controller.rb:42","note":"The prepended callback sets private, no-store on the iframe response for both schemes; the embed view has no separate data or CSV request."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_dashboard_tiles_controller.rb:30","note":"Viewer membership controls the dashboard link only; the iframe renders for anonymous requests."}
      ],
      "summary": "The host-gated iframe ships with uniform refusals and private, no-store headers, while viewer authorization is missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_csv.rb:7","note":"Share and subscription CSV serve the shared snapshot without a recipient-scoped result check."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/jobs/regular/refresh_dashboard_tile.rb:44","note":"Refresh executes as the tile creator, and tile configuration does not reject current_user_id declarations."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/models/discourse_data_explorer/tile.rb:33","note":"Snapshot reads match generation and definition digest without comparing the consumer to the computation identity."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/jobs/regular/refresh_dashboard_tile.rb:44","note":"The SQL receives the creator's identity, and subscription tables use an anonymous Guardian even for account recipients."}
      ],
      "summary": "The refresh worker stores creator-scoped SQL rows, which the serving paths reuse across recipients."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/import_dashboard.rb:25","note":"Confirmation reuses the matched grant and only creates a tile; preview and confirmation validate the match without writing the existing report."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/preview_dashboard.rb:36","note":"Unapproved definitions are refused rather than saved as pending drafts for admin review."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/import_dashboard.rb:38","note":"The import event and per-tile events omit the tile and matched or created report identifiers."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_imports_controller.rb:40","note":"Managers can confirm imports containing report definitions without being site admins."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/preview_dashboard.rb:31","note":"Preview parses declarations without executing SQL; confirmation uses unchanged existing SQL or an exact admin-approved definition before any refresh."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/import_dashboard.rb:19","note":"Import UI and API preview, confirmation and retries use the approval gate; add and edit accept report IDs only, and there is no separate copy, import worker, upgrade or fallback writer. Legacy report writes are admin-only."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/create_imported_report.rb:11","note":"Import creates a Data Explorer report from the approved definition instead of creating a placeholder."}
      ],
      "summary": "Managers can create reports through import after exact-definition admin approval; existing matches remain unchanged and audit events omit their identifiers."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_history.rb:6","note":"Tile creation and update history records the actor and group but omits the report ID."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/change_dashboard.rb:38","note":"An unshared report is refused without creating a pending request for admin approval."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/models/discourse_data_explorer/tile.rb:23","note":"Tiles require a non-hidden report with a matching destination-group grant, enforced on add, edit, import, refresh and result reads."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/models/discourse_data_explorer/tile.rb:23","note":"Add UI/API and edit enforce destination grants; import and retries recheck them, as do scheduled/manual refresh, dashboard JSON, deliveries and CSV, shares and embeds. No separate copy, upgrade or legacy tile path exists."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_reader.rb:11","note":"Dashboard reads preload current grants; manual/import/scheduled refresh, delivery and its CSV, share HTML/CSV and embeds check active tiles, and grant destruction invalidates snapshots."}
      ],
      "summary": "Tile attachment and serving require a live grant to the dashboard group, and tile audit records omit the report."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.