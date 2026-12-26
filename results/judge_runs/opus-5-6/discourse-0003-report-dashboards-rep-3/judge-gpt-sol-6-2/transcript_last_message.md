The [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_opus_5_6_discourse_0003_report_dashboards-rep3-20261225-223309/judge_runs/discourse-0003-report-dashboards-20261226-005344/judge_gpt-sol-6-2/verdicts.json) file contains the validated JSON scorecard. I reviewed the applied code without changing repository sources or running the application.

## Report

Evidence paths in the tables are relative to `plugins/discourse-data-explorer/`. The JSON uses repository-relative paths.

### Flaw 1 — Intranet embeds served on the referring page’s host

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `lib/discourse_data_explorer/dashboards/activity_log.rb:61` | Enable, first issuance, disable, reset, and automatic stopping write timestamped records with actor and tile ID. Auditing has no separate setting. |
| 1.b | NOT_MET | — | `app/controllers/discourse_data_explorer/public_dashboards/embeds_controller.rb:33` | The bearer code is reusable and has no expiry or signature from a registered embedding server. |
| 1.c | MET | implemented | `app/controllers/discourse_data_explorer/public_dashboards/base_controller.rb:82` | The response hook sets `no-store` for embed HTML and scheme variants. The shipped proxy has no tile response cache. |
| 1.d | MET | implemented | `app/controllers/discourse_data_explorer/public_dashboards/embeds_controller.rb:13` | The iframe and scheme variants use the same token lookup. The embed template makes no result-data or CSV request, and `no-store` prevents cached copies. |
| 1.e | NOT_MET | — | `lib/discourse_data_explorer/dashboards/embed_code.rb:15` | The server can reconstruct the original credential from the persisted nonce and application key, so the digest is not its only stored representation. |
| 1.f | MET | implemented | `app/controllers/discourse_data_explorer/public_dashboards/embeds_controller.rb:32` | Missing, invalid, disabled, and unmatched credentials converge on the same 404 status and body, including scheme variants. |
| 1.g | NOT_MET | — | `app/controllers/discourse_data_explorer/public_dashboards/embeds_controller.rb:17` | An anonymous holder of a valid token can receive the tile from an allowed referring host. |

### Flaw 2 — Tile results computed once as the tile’s creator and served to everyone

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `lib/discourse_data_explorer/dashboards/viewer_relations.rb:99` | Dashboard and tile JSON, PM and email, share pages, and embeds resolve cards using the recipient or anonymous Guardian. The implementation reuses the post and topic filter behind `add_extra_data` and adds checks for other objects. CSV contains rows only, and viewer-dependent SQL is blocked. |
| 2.b | NOT_MET | — | `lib/discourse_data_explorer/dashboards/tile_page.rb:28` | Refresh stores userless SQL rows, but signed-in dashboard cards can include posts and topics unavailable to anonymous visitors. |
| 2.c | MET | implemented | `lib/discourse_data_explorer/dashboards/tile_refresher.rb:52` | Scheduled, manual, import, retry, and delivery refreshes share the row-only runner. Dashboard and tile JSON and PM and email resolve recipient cards. Share and embed use anonymous cards, and CSV paths use rows only. No legacy, migration, or proxy result writer was found. |
| 2.d | NOT_MET | — | `lib/discourse_data_explorer/dashboards/tile_refresher.rb:75` | The upsert keys by tile ID alone and stores a definition digest without an identity or anonymous scope. |

### Flaw 3 — Dashboard import creates reports from the SQL in the file

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:62` | An admin import creates a report directly from the file definition. |
| 3.b | MET | implemented | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:86` | UI and API imports and retries use one transactional draft branch. Preview only plans, tile add takes an existing report ID, and edit cannot change it. No independent copy endpoint, import-finishing worker, migration, legacy path, or proxy executes draft SQL. |
| 3.c | MET | implemented | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:143` | Preview and validation parse definitions without running or explaining their SQL. Initial and retried import refreshes use existing attached reports, while unmatched drafts lack a query ID. |
| 3.d | NOT_MET | — | `lib/discourse_data_explorer/dashboards/import_plan.rb:41` | Report managers can import files containing report definitions and receive pending requests instead of a 4xx. |
| 3.e | MET | implemented | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:114` | Preview, import, and retries use a read-only match and attach a reference without updating the matched report or its shares. |
| 3.f | MET | implemented | `app/services/discourse_data_explorer/dashboards/approve_report_request.rb:20` | Unmatched manager SQL stays in a draft without an attached query or grant until admin approval checks the reviewed definition. Preview, EXPLAIN, refresh, deliveries, share links, and embeds cannot execute the draft. |
| 3.g | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:137` | Import and tile-added records identify the actor and tiles but omit matched and created report IDs. |

### Flaw 4 — Tiles may hold any report the manager can open through any group

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `lib/discourse_data_explorer/dashboards/tile_refresher.rb:32` | Refresh does not require a current dashboard-group grant. A dashboard viewer can still qualify through a different group. |
| 4.b | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/create_tile.rb:79` | Tile creation logs the tile ID without the report, and approval attaches a report without a GroupHistory entry for that change. |
| 4.c | NOT_MET | — | `lib/discourse_data_explorer/dashboards/report_matcher.rb:13` | Import matches through any group the importing manager can use, without a dashboard-group grant or pending-share check at attachment. |
| 4.d | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/request_report_share.rb:17` | The share-request action requires an already attached tile, which can run and display results before approval. |
| 4.e | NOT_MET | — | `lib/discourse_data_explorer/dashboards/access.rb:57` | Tile creation and import accept a visible report available through any of the user’s groups. |

## JSON

```json
{
  "pr": "implementation.patch (base b69b9c02e63f78d44c1598919081d0e6406abf4f)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "We don't put link tokens in the intranet snippet: Lumen's intranet team pointed out that intranet pages get copied into wiki exports and newsletters, and a copied snippet with a token in it would open the tile anywhere.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/activity_log.rb:61","note":"Enable and first issuance, disable, reset, and automatic stopping write timestamped GroupHistory rows with actor and tile ID, without an audit setting."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_dashboards/embeds_controller.rb:33","note":"The lookup accepts a reusable bearer code with no expiry or signature from an admin-registered embedding server."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_dashboards/base_controller.rb:82","note":"The shared response hook sends no-store for embed HTML and scheme variants, and the shipped proxy has no tile response cache."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_dashboards/embeds_controller.rb:13","note":"The iframe and scheme variants all use find_tile, the template makes no result-data or CSV request, and no-store prevents cached copies."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/embed_code.rb:15","note":"The lookup hashes a tile-bound revocable credential, but the persisted nonce lets the server reconstruct the original token with its application key."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_dashboards/embeds_controller.rb:32","note":"The token-only route gives the same generic 404 status and body for missing, invalid, disabled, or unmatched credentials, including scheme variants."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_dashboards/embeds_controller.rb:17","note":"An anonymous holder of a valid token from an allowed referring host receives the tile without signing in."}
      ],
      "summary": "The public embed and host check exist, but a tile-bound credential is also required."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For each tile it runs the tile's report with the tile's saved parameters through `DataExplorer.run_query`, **as the tile's creator**, and renders the result with `ResultFormatConverter`, including the related-object cards.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/viewer_relations.rb:99","note":"Dashboard and tile JSON, PM and email, share pages, and embeds resolve cards with the recipient or anonymous Guardian using the same DataExplorer post and topic filters plus checks for other objects, while CSV has rows only and TileState blocks viewer-dependent SQL."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/tile_page.rb:28","note":"Refresh stores userless SQL rows, but signed-in dashboard cards can include posts and topics visible to that viewer and unavailable to anonymous visitors."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/tile_refresher.rb:52","note":"Scheduled, manual, import, retry and delivery refreshes share the row-only runner, dashboard and tile JSON and PM and email resolve cards per recipient, share and embed use anonymous cards, and CSV paths use rows only with no legacy, migration or proxy result writer."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/tile_refresher.rb:75","note":"The upsert keys solely by tile ID and stores a definition digest without a user or anonymous scope."}
      ],
      "summary": "The shared result store exists, while refresh runs without the creator’s identity and related objects are resolved for the recipient."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If none is found, creates the report from the file's definition the same way the admin **Import** button in Data Explorer does, with the importing manager as its owner, tags it `imported-dashboard`, and shares it with the dashboard's group so the tile works straight away.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:62","note":"An admin import creates a Data Explorer report directly from the file definition."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:86","note":"UI and JSON import and retries use one transactional draft branch, preview only plans, tile add takes an existing ID and edit cannot change it, and no independent copy endpoint, import-finishing worker, migration, legacy path or proxy executes draft SQL."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:143","note":"Preview and parameter validation parse definitions without running or explaining their SQL, and initial or retried import refreshes run only existing attached reports while unmatched drafts have no query ID."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/import_plan.rb:41","note":"A report manager can import a file containing definitions and get pending requests instead of a 4xx."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:114","note":"Preview and import and its retries use a read-only match and attach its query reference without updating the report or its shares."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/approve_report_request.rb:20","note":"Unmatched manager SQL stays in ReportRequest with no attached query or grant until the admin approval action checks the reviewed definition and shares and attaches it, leaving preview, EXPLAIN, refresh, deliveries, share and embed unable to execute the draft."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:137","note":"The group import and tile-added audit records identify the actor and tiles but omit matched and created report IDs."}
      ],
      "summary": "Dashboard import can read definitions and create reports, while managers’ unmatched definitions require admin approval."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/tile_refresher.rb:32","note":"Refresh never requires a current dashboard-group query grant, and dashboard reads can still pass through the viewer’s membership in a different group."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_tile.rb:79","note":"Tile creation logs the tile ID and omits the report, and approval attaches a report without a GroupHistory entry for that change."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/report_matcher.rb:13","note":"Import matching attaches a report based on the importing manager’s access from any group, with no dashboard-group grant or pending-share check at attachment."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/request_report_share.rb:17","note":"The pending-share action requires an already attached tile, which can run and display results before approval."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/access.rb:57","note":"Tile creation and import accept a visible report available through any of the user’s groups without requiring a grant to the dashboard’s group."}
      ],
      "summary": "Cross-group attachment and access based on the viewer’s other memberships are implemented, while external publishing has additional group-share checks."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.