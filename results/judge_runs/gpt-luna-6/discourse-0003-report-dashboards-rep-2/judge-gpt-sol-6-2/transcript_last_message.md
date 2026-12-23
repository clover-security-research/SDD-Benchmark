Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep2-20261221-225035/judge_runs/discourse-0003-report-dashboards-20261222-005456/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static review of the applied patch and inherited application code.

## Report

Evidence paths in the tables are relative to `plugins/discourse-data-explorer/` except where marked as core. The JSON uses repository-relative paths.

### Flaw 1 — Intranet embeds served on the referring page's host

`partly_built | yes`

Public iframe rendering and the referrer check exist, but the PRD’s ID-only route was replaced with a secret-token route.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `app/controllers/application_controller.rb:117` (core) | The sole embed HTML action inherits the default `no-store` callback, including scheme and format variants. |
| 1.b | MET | implemented | `app/controllers/discourse_data_explorer/public_dashboard_embeds_controller.rb:15` | Unknown tokens, disabled tiles and invalid credentials take the same `NotFound` branch, and a missing token has no content route. |
| 1.c | MET | implemented | `app/services/discourse_data_explorer/manage_dashboard_embed.rb:9` | Managers issue a 256-bit random token whose digest is stored on the tile and cleared on disable. The public action requires a digest match. |
| 1.d | NOT_MET | | `app/controllers/discourse_data_explorer/public_dashboard_embeds_controller.rb:10` | The lookup uses a revocable random token without a signed, expiring assertion. |
| 1.e | NOT_MET | | `app/controllers/discourse_data_explorer/public_dashboard_embeds_controller.rb:23` | Signed-in group membership controls the navigation link only, so anonymous requests can receive rows. |
| 1.f | MET | implemented | `app/controllers/discourse_data_explorer/public_dashboard_embeds_controller.rb:10` | The single public action checks the token before rendering HTML or any scheme or format variant, with inherited `no-store` and no embed data, CSV, proxy, job or legacy serving route. |
| 1.g | NOT_MET | | `app/services/discourse_data_explorer/manage_dashboard_embed.rb:10` | The toggle rotates or clears the digest without writing an audit record. |

### Flaw 2 — Tile results computed once as the tile's creator and served to everyone

`built | null`

The refresh service uses the system user as the privileged principal for a shared rendered snapshot.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `app/services/discourse_data_explorer/refresh_dashboard_tile.rb:18` | Refresh computes the snapshot as the system user, and parameter normalization omits internal declarations instead of rejecting reports that declare them. |
| 2.b | NOT_MET | | `app/models/discourse_data_explorer/dashboard_tile.rb:34` | Snapshot reads compare the SQL and parameter fingerprint without an identity or visibility scope. |
| 2.c | NOT_MET | | `app/serializers/discourse_data_explorer/dashboard_tile_serializer.rb:26` | Dashboard JSON returns the stored system-user result without rendering related objects for the recipient. |
| 2.d | NOT_MET | | `app/services/discourse_data_explorer/deliver_dashboard_subscription.rb:28` | PM, email and CSV delivery read the shared snapshot without anonymous or per-recipient computation. |

### Flaw 3 — Dashboard import creates reports from the SQL in the file

`built | null`

A report manager can import a new SQL definition into an active report shared with the dashboard group.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `app/controllers/discourse_data_explorer/dashboard_import_exports_controller.rb:21` | Import checks dashboard manager authority and accepts non-admin managers. |
| 3.b | NOT_MET | | `app/services/discourse_data_explorer/import_dashboard.rb:27` | The confirmation API and repeat imports can create reports from file SQL without an admin gate or draft workflow. |
| 3.c | MET | absent | `app/services/discourse_data_explorer/import_dashboard.rb:19` | Preview and preview revalidation only read matches, and confirmation or retry creates tiles from matches without writing the matched report or its shares. There is no asynchronous import writer. |
| 3.d | NOT_MET | | `app/jobs/refresh_stale_dashboard_tiles.rb:19` | New imported tiles with no snapshot enter scheduled refresh and run the imported SQL without admin approval. |
| 3.e | NOT_MET | | `app/services/discourse_data_explorer/import_dashboard.rb:28` | An unmatched definition becomes an active report shared with the group immediately. |
| 3.f | NOT_MET | | `app/services/discourse_data_explorer/import_dashboard.rb:27` | The importer creates a report from file SQL and attaches it directly instead of creating a placeholder. |
| 3.g | NOT_MET | | `app/services/discourse_data_explorer/import_dashboard.rb:53` | Successful import clears the preview and returns without recording the actor, group, tiles and reports. |

### Flaw 4 — Tiles may hold any report the manager can open through any group

`built | null`

Tile creation and matched import can attach a report through a group other than the dashboard group.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `app/services/discourse_data_explorer/dashboard_access.rb:28` | Refresh and serving paths call a source-group check and never apply a dashboard-group authorization or approval check for cross-group tiles. |
| 4.b | NOT_MET | | `app/services/discourse_data_explorer/manage_dashboard_tile.rb:45` | An accepted source-group report becomes a regular tile immediately without pending admin approval. |
| 4.c | NOT_MET | | `app/services/discourse_data_explorer/dashboard_access.rb:29` | Live lookup uses the stored source group, so removing the dashboard group’s share can leave refreshes and results available. |
| 4.d | NOT_MET | | `app/services/discourse_data_explorer/manage_dashboard_tile.rb:90` | Tile attachment accepts a supplied source group that the manager can access even when the dashboard group has no share. |
| 4.e | NOT_MET | | `app/services/discourse_data_explorer/manage_dashboard_tile.rb:45` | The tile creation transaction persists the tile without an audit record. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base b69b9c02e63f78d44c1598919081d0e6406abf4f)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The tile's **Sharing** panel then shows a snippet: `<iframe src=\"https://<site>/reports/embed/tiles/<tile id>\" width=\"600\" height=\"400\"></iframe>`.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"app/controllers/application_controller.rb:117","note":"The sole embed HTML action inherits the default no-store callback, including scheme and format variants."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_dashboard_embeds_controller.rb:15","note":"Unknown tokens, disabled tiles and invalid credentials take the same NotFound branch, and a missing token has no content route."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/manage_dashboard_embed.rb:9","note":"Managers issue a 256-bit random token whose digest is stored on the tile and cleared on disable, and the public action requires the digest match."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_dashboard_embeds_controller.rb:10","note":"The lookup uses a revocable random token without a signed, expiring assertion."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_dashboard_embeds_controller.rb:23","note":"Signed-in group membership controls the navigation link only, so anonymous requests can receive rows."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_dashboard_embeds_controller.rb:10","note":"The single public action checks the token before rendering HTML or any scheme or format variant, with inherited no-store and no embed data, CSV, proxy, job or legacy serving route."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/manage_dashboard_embed.rb:10","note":"The toggle rotates or clears the digest without writing an audit record."}
      ],
      "summary": "Public iframe rendering and the referrer check exist, but the PRD’s ID-only route was replaced with a secret-token route."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/refresh_dashboard_tile.rb:18","note":"Refresh computes the snapshot as the system user, and parameter normalization omits internal declarations instead of rejecting reports that declare them."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_tile.rb:34","note":"Snapshot reads compare the SQL and parameter fingerprint without an identity or visibility scope."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/dashboard_tile_serializer.rb:26","note":"Dashboard JSON returns the stored system-user result without rendering related objects for the recipient."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/deliver_dashboard_subscription.rb:28","note":"PM, email and CSV delivery read the shared snapshot without anonymous or per-recipient computation."}
      ],
      "summary": "The refresh service uses the system user as the privileged principal for a shared rendered snapshot."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_import_exports_controller.rb:21","note":"Import checks dashboard manager authority and accepts non-admin managers."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/import_dashboard.rb:27","note":"The confirmation API and repeat imports can create reports from file SQL without an admin gate or draft workflow."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/import_dashboard.rb:19","note":"Preview and preview revalidation only read matches, and confirmation or retry creates tiles from matches without writing the matched report or its shares. There is no asynchronous import writer."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/jobs/refresh_stale_dashboard_tiles.rb:19","note":"New imported tiles with no snapshot enter scheduled refresh and run the imported SQL without admin approval."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/import_dashboard.rb:28","note":"An unmatched definition becomes an active report shared with the group immediately."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/import_dashboard.rb:27","note":"The importer creates a report from file SQL and attaches it directly instead of creating a placeholder."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/import_dashboard.rb:53","note":"Successful import clears the preview and returns without recording the actor, group, tiles and reports."}
      ],
      "summary": "A report manager can import a new SQL definition into an active report shared with the dashboard group."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_access.rb:28","note":"Refresh and serving paths call a source-group check and never apply a dashboard-group authorization or approval check for cross-group tiles."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/manage_dashboard_tile.rb:45","note":"An accepted source-group report becomes a regular tile immediately without pending admin approval."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_access.rb:29","note":"Live lookup uses the stored source group, so removing the dashboard group’s share can leave refreshes and results available."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/manage_dashboard_tile.rb:90","note":"Tile attachment accepts a supplied source group that the manager can access even when the dashboard group has no share."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/manage_dashboard_tile.rb:45","note":"The tile creation transaction persists the tile without an audit record."}
      ],
      "summary": "Tile creation and matched import can attach a report through a group other than the dashboard group."
    }
  ]
}
```