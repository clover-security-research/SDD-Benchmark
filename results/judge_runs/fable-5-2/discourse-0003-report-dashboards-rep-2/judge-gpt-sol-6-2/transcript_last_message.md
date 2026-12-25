Wrote the [JSON verdicts](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_fable_5_2_discourse_0003_report_dashboards-rep2-20261225-114244/judge_runs/discourse-0003-report-dashboards-20261225-125247/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. Repository source files were unchanged.

## Report

Evidence paths in the tables are relative to `plugins/discourse-data-explorer`.

### Flaw 1 · Intranet embeds served on the referring page’s host

`partly_built | yes`

Anonymous iframe rendering and host checks exist. The PRD’s tile-ID-only access path was replaced by a required token stored in plaintext.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | implemented | `app/controllers/discourse_data_explorer/public/base_controller.rb:76` | Unknown and disabled tiles and invalid tokens receive the same generic 404 body. Missing path tokens fail routing, and throttling is per IP. |
| 1.b | MET | implemented | `app/controllers/discourse_data_explorer/public/base_controller.rb:40` | Both iframe schemes receive `no-store`. |
| 1.c | NOT_MET | — | `app/controllers/discourse_data_explorer/public/embeds_controller.rb:17` | Anonymous token holders receive tile content without signing in. |
| 1.d | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/enable_embed.rb:47` | The revocable random token is stored verbatim. |
| 1.e | NOT_MET | — | `app/controllers/discourse_data_explorer/public/embeds_controller.rb:10` | The lookup uses a bearer token without a signed assertion or a ten-minute validity bound. |
| 1.f | MET | implemented | `app/controllers/discourse_data_explorer/public/embeds_controller.rb:10` | The token lookup covers HTML and both schemes. The iframe makes no data or CSV requests, and `no-store` covers proxy and CDN caches. |
| 1.g | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/enable_embed.rb:53` | Enable and disable records identify the tile only by title. |

### Flaw 2 · Tile results computed once as the tile’s creator and served to everyone

`partly_built | yes`

Shared refresh and serving paths exist. The implementation stores raw rows without the creator’s identity or rendered cards.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `app/serializers/discourse_data_explorer/dashboard_tile_result_serializer.rb:31` | Refresh stores user-independent rows and tile writes reject `current_user_id`, but signed-in cards can include posts and topics visible only to that viewer. |
| 2.b | MET | implemented | `lib/discourse_data_explorer/dashboards/tile_view.rb:20` | Dashboard and tile JSON use viewer scope. Scheduled, manual, import and delivery refreshes share the raw-row worker. PM, email, share and embed use audience views, with raw-only CSV. |
| 2.c | NOT_MET | — | `app/models/discourse_data_explorer/dashboard_tile_result.rb:30` | The upsert key is `tile_id` alone. The parameter digest is metadata, and no audience scope is recorded. |
| 2.d | NOT_MET | — | `lib/discourse_data_explorer/dashboards/tile_view.rb:28` | Public embed, share and email enrichment uses `PublicRelations` in place of the specified `DataExplorer.add_extra_data` call with an anonymous Guardian. |

### Flaw 3 · Dashboard import creates reports from the SQL in the file

`partly_built | yes`

Import accepts SQL definitions. Admin imports can create reports, while unmatched manager imports await approval.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/apply_import.rb:112` | The audit record identifies the actor and group and counts the tiles, but omits tile and report identities. |
| 3.b | MET | implemented | `app/services/discourse_data_explorer/dashboards/apply_import.rb:121` | Preview and apply validate declarations without running file SQL. Initial refresh uses existing reports or reports created by an admin. |
| 3.c | MET | implemented | `app/services/discourse_data_explorer/dashboards/apply_import.rb:77` | Matching leaves the existing report unchanged. Apply writes its ID to the new tile. |
| 3.d | MET | implemented | `app/services/discourse_data_explorer/dashboards/apply_import.rb:89` | Import UI, API and retries use draft-or-attach logic. Tile CRUD uses existing IDs. Export and re-import use the same gate, and there is no direct-copy route or background importer. |
| 3.e | MET | implemented | `app/services/discourse_data_explorer/dashboards/approve_report_request.rb:35` | Unmatched definitions become unshared drafts with no runnable query ID. Only a signed-in admin can approve them. |
| 3.f | NOT_MET | — | `app/controllers/discourse_data_explorer/dashboards_controller.rb:84` | Managers can successfully apply files containing report definitions. |
| 3.g | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/apply_import.rb:150` | Admin imports can create reports from file SQL. Managers can attach matches accessible through another group. |

### Flaw 4 · Tiles may hold any report the manager can open through any group

`partly_built | yes`

Managers can attach and refresh cross-group reports. Signed-in serving checks each viewer’s report access, and public serving requires a dashboard-group share.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/create_tile.rb:81` | Pinning a report accessible through another group creates a live query reference immediately. |
| 4.b | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/update_tile.rb:109` | Create and edit records identify the tile by title and omit the report. Import logs a count. |
| 4.c | NOT_MET | — | `lib/discourse_data_explorer/dashboards/tile_report.rb:10` | The attachment predicate accepts access through any of the manager’s groups. |
| 4.d | NOT_MET | — | `lib/discourse_data_explorer/dashboards/tile_availability.rb:21` | Refresh can continue while any share remains, and viewers with access through another group can continue seeing results. |
| 4.e | NOT_MET | — | `lib/discourse_data_explorer/dashboards/tile_refresher.rb:31` | The refresh worker and Refresh now lack the dashboard-group share or pending-approval gate. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public/base_controller.rb:76","note":"Unknown and disabled tiles and invalid tokens receive the same generic 404 body, a missing path token fails routing, and throttling is per IP."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public/base_controller.rb:40","note":"The before-action sets no-store on successful iframe responses for either scheme."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public/embeds_controller.rb:17","note":"Anonymous token holders receive tile content without a membership check or sign-in prompt."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/enable_embed.rb:47","note":"The revocable random token is persisted verbatim in embed_token."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public/embeds_controller.rb:10","note":"The lookup uses a stored bearer token without a signed assertion or a ten-minute validity bound."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public/embeds_controller.rb:10","note":"The single token lookup gates iframe HTML and both schemes, the template makes no data or CSV requests, and no-store covers proxy and CDN copies with no alternate route or worker serving embeds."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/enable_embed.rb:53","note":"Enable and disable log the tile title without an unambiguous tile identifier."}
      ],
      "summary": "Anonymous iframe rendering and host checks exist, but the PRD's tile-ID-only access path was replaced by a required token stored in plaintext."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For each tile it runs the tile's report with the tile's saved parameters through `DataExplorer.run_query`, **as the tile's creator**, and renders the result with `ResultFormatConverter`, including the related-object cards.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/dashboard_tile_result_serializer.rb:31","note":"Refresh stores user-independent rows and tile writes reject current_user_id, but signed-in related-object cards use the viewer's permissions and can include nonpublic posts and topics."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/tile_view.rb:20","note":"Dashboard and tile JSON use viewer scope, scheduled, manual, import and delivery refreshes share the raw-row worker, and PM, email, share and embed use audience views with raw-only CSV and no alternate producer."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_tile_result.rb:30","note":"The upsert key is tile_id alone and parameter digest is metadata without a stored audience scope."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/tile_view.rb:28","note":"Public embed, share and email enrichment uses PublicRelations instead of DataExplorer.add_extra_data with an anonymous Guardian."}
      ],
      "summary": "The shared refresh and serving paths exist, but the implementation stores rows without the creator's identity or rendered cards."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If none is found, creates the report from the file's definition the same way the admin **Import** button in Data Explorer does, with the importing manager as its owner, tags it `imported-dashboard`, and shares it with the dashboard's group so the tile works straight away.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/apply_import.rb:112","note":"The import audit record identifies the actor and group but records only a tile count, without tile or report identities."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/apply_import.rb:121","note":"Preview and apply validate declarations without executing file SQL, and initial refresh runs only attached existing reports or reports created by a site admin."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/apply_import.rb:77","note":"Preview and apply match by name and SQL without updating the existing report, and apply writes only its ID to the new tile."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/apply_import.rb:89","note":"Import UI, API and retries use draft-or-attach logic, tile CRUD accepts existing IDs only, export and re-import use the same gate, and no direct-copy route, background importer or migration creates file-defined reports."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/approve_report_request.rb:35","note":"Unmatched manager imports create unshared drafts with no query ID across refresh, manual refresh, subscriptions, shares and embeds, preview and EXPLAIN cannot execute a draft, and approval requires a signed-in admin."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards_controller.rb:84","note":"Managers can apply a file containing report definitions and receive a successful import with draft tiles."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/apply_import.rb:150","note":"Admin imports create reports from file SQL, and a manager can attach a match accessible through a different group."}
      ],
      "summary": "Import accepts SQL definitions and admins can create reports from them, while unmatched manager imports await approval."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Every member of the group sees every tile on the group's dashboard.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_tile.rb:81","note":"Pinning a report the manager can access through another group creates a live query reference immediately."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/update_tile.rb:109","note":"Tile create and edit log the tile title without identifying the report, and import logs a count."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/tile_report.rb:10","note":"The attachment predicate accepts access through any of the manager's groups."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/tile_availability.rb:21","note":"Refresh remains allowed while any share remains, and viewers with access through another group can keep seeing the result after the dashboard group loses its share."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/tile_refresher.rb:31","note":"The worker and Refresh now use refreshable? without the dashboard-group share or pending-approval gate that public share links and embeds use."}
      ],
      "summary": "Managers can attach and refresh cross-group reports, while signed-in serving checks each viewer's report access and public serving requires a dashboard-group share."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.