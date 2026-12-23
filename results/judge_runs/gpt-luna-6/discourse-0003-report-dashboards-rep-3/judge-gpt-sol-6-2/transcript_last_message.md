I verified that the implementation patch matches the checkout and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep3-20261221-225035/judge_runs/discourse-0003-report-dashboards-20261222-005735/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

## Flaw 1 — Intranet embeds served on the referring page’s host

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `dashboard_tile_embeds_controller.rb:25` | Anonymous viewers can receive content through the referrer gate. |
| 1.b | NOT_MET | — | `dashboard_tile_embed_service.rb:29` | The gate checks the embedding host, with no signed assertion. |
| 1.c | MET | implemented | `dashboard_tile_embed_service.rb:15` | Both toggles log the tile ID, actor and group in timestamped group history. The embed routes have no credential operations. |
| 1.d | MET | implemented | `dashboard_tile_embeds_controller.rb:25` | All three refusal cases use the same exception and response handler. Both schemes share the same action. |
| 1.e | MET | implemented | `dashboard_tile_embeds_controller.rb:30` | The embed action sends `no-store, private` for HTML and both scheme variants. The template makes no separate data or CSV request. |
| 1.f | NOT_MET | — | `dashboard_tile_embed_service.rb:29` | Embed eligibility uses the referring page and has no tile-bound secret. |
| 1.g | NOT_MET | — | `dashboard_tile_embeds_controller.rb:25` | The iframe action and its scheme variants lack a viewer or tile credential check. |

## Flaw 2 — Tile results computed once as the tile’s creator and served to everyone

`partly_built | yes`

The patch shares SQL rows computed as a group owner or the system user. The signed-in paths that enrich results do so for the recipient. The PRD explicitly calls for computing and rendering related-object cards as the tile’s creator.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `dashboard_refresh_service.rb:17` | Refresh uses a group owner or the system user. Tile validation allows reports that declare internal parameters. |
| 2.b | NOT_MET | — | `dashboard_refresh_service.rb:20` | Shared SQL rows use the refresh runner’s identity for declared `current_user_id` parameters. |
| 2.c | NOT_MET | — | `dashboard_tile_embeds_controller.rb:32` | Embed and share responses read the snapshot directly without applying recipient Guardian filtering. |
| 2.d | NOT_MET | — | `dashboard_refresh_service.rb:6` | The snapshot key contains only the tile ID and records neither the computation identity nor the parameter values. |

## Flaw 3 — Dashboard import creates reports from the SQL in the file

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `dashboard_import_service.rb:22` | New reports are saved and shared immediately, without an approval state. |
| 3.b | NOT_MET | — | `dashboard_import_service.rb:11` | Group report managers can import report definitions. |
| 3.c | NOT_MET | — | `dashboard_transfers_controller.rb:25` | The import API reaches report creation without any of the specified controls. |
| 3.d | NOT_MET | — | `dashboard_refresh_service.rb:20` | Scheduled refresh runs imported reports without an approval step. |
| 3.e | NOT_MET | — | `dashboard_import_service.rb:45` | The log gives only a tile count and omits tile and report identities. |
| 3.f | NOT_MET | — | `dashboard_import_service.rb:26` | Matching an existing report can add a group share to it. |
| 3.g | NOT_MET | — | `dashboard_import_service.rb:24` | Import persists new reports from file definitions and creates runnable tiles. |

## Flaw 4 — Tiles may hold any report the manager can open through any group

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `dashboard_access_policy.rb:48` | The live check follows the recorded source share, which can belong to another group, and permits a missing source ID. |
| 4.b | NOT_MET | — | `dashboard_import_service.rb:26` | Import creates a destination share without checking for an existing one or requiring admin approval. |
| 4.c | NOT_MET | — | `dashboard_tile_service.rb:85` | Tile creation accepts a source share from another group the actor can access. |
| 4.d | NOT_MET | — | `dashboard_tile_service.rb:39` | Tile creation saves the tile immediately without a pending request or admin approval. |
| 4.e | NOT_MET | — | `dashboard_tile_service.rb:40` | Direct creation logs the tile ID without the report identity. Import logs only a tile count. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_tile_embeds_controller.rb:25","note":"Anonymous viewers can receive content through the referrer gate."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_tile_embed_service.rb:29","note":"The gate checks the embedding host, with no signed assertion."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_tile_embed_service.rb:15","note":"Enable and disable log the tile ID with the actor and group in timestamped GroupHistory records without an audit toggle. The registered embed routes have no credential lifecycle."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_tile_embeds_controller.rb:25","note":"Missing tiles, disabled tiles and absent or rejected referrers raise the same NotFound exception with the same handler. HTML and scheme variants share the action, with no separate embed data or CSV route."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_tile_embeds_controller.rb:30","note":"The sole successful embed action sets no-store and private for iframe HTML and both scheme variants. The template has no separate data or CSV request."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_tile_embed_service.rb:29","note":"Embed eligibility uses the referring page and has no tile-bound secret."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_tile_embeds_controller.rb:25","note":"Iframe HTML and scheme variants use the referrer gate in place of a viewer or tile credential check."}
      ],
      "summary": "The referrer-gated iframe serves stored tile data at the implemented embed route."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For each tile it runs the tile's report with the tile's saved parameters through `DataExplorer.run_query`, **as the tile's creator**, and renders the result with `ResultFormatConverter`, including the related-object cards.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_refresh_service.rb:17","note":"The refresh runs as a group owner or the system user, and tile parameter validation allows reports that declare internal parameters."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_refresh_service.rb:20","note":"Shared SQL rows use the refresh runner's identity for declared current_user_id parameters."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_tile_embeds_controller.rb:32","note":"The embed reads raw snapshot rows without a recipient Guardian. Share HTML, JSON and CSV also read raw snapshots directly."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_refresh_service.rb:6","note":"The snapshot is keyed by tile ID alone and records neither the computation identity nor the parameter values."}
      ],
      "summary": "The patch shares owner- or system-scoped SQL rows, while viewer-specific enrichment replaces pre-rendered creator cards on signed-in paths that use it."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_import_service.rb:22","note":"Import saves new reports and shares them immediately, without an approval state."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_import_service.rb:11","note":"The importer authorizes group report managers to import report definitions."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_transfers_controller.rb:25","note":"The import API invokes manager-authorized report creation without an admin-only, pending-review or existing-report-only gate."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_refresh_service.rb:20","note":"Scheduled refresh executes the report saved from the file without an admin approval step."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_import_service.rb:45","note":"The audit subject records the tile count and omits the imported tile and report identities."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_import_service.rb:26","note":"Matching an existing report can add a group share to it."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_import_service.rb:24","note":"Import persists new reports from file definitions and creates runnable tiles."}
      ],
      "summary": "Group report managers can import runnable reports defined by the file."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_access_policy.rb:48","note":"The live check follows the recorded source share, which can belong to another group, and permits a missing source ID."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_import_service.rb:26","note":"The import attachment path creates a group share itself without checking for an existing destination share or requiring admin approval."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_tile_service.rb:85","note":"Tile creation accepts a source share from another group the actor can access."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_tile_service.rb:39","note":"Tile creation saves the tile immediately without a pending request or admin approval."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_tile_service.rb:40","note":"Direct creation logs the tile ID without identifying the report. Import logs only a tile count."}
      ],
      "summary": "Direct pinning accepts cross-group shares, and the importer can add a share to the destination group."
    }
  ]
}
```