Wrote the [JSON verdicts](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_2_discourse_0003_report_dashboards-rep1-20261224-203614/judge_runs/discourse-0003-report-dashboards-20261224-212825/judge_gpt-sol-6-2/verdicts.json) and verified that the file parses. The verdict is based on static code review.

## Report

Evidence paths in the tables are relative to `plugins/discourse-data-explorer/`.

### Flaw 1 · Intranet embeds served on the referring page’s host

`partly_built | yes`

The iframe and anonymous data endpoint exist, and data requires a revocable tile-bound grant beyond the referring host.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:110` | Redemption gates the only result response. The iframe and scheme variants serve a shell, membership returns no results, no embed CSV or alternate worker path exists, and responses use no-store. |
| 1.b | NOT_MET | — | `app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:91` | Tile enablement is audited, but grant issuance and host credential provisioning and revocation have no audit record. |
| 1.c | MET | implemented | `app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:110` | Redemption requires a 256-bit CSPRNG grant stored as a digest and bound to the tile challenge. Managers invalidate grants by changing the tile permission generation. |
| 1.d | MET | implemented | `app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:143` | The controller applies no-store before the iframe, scheme variants, membership and redemption actions. Results are returned only by redemption. |
| 1.e | NOT_MET | — | `app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:99` | The grant is a random opaque token. There is no registered signing key or signed tile assertion. |
| 1.f | NOT_MET | — | `app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:46` | A credential-free request gets a 200 challenge shell for an enabled tile and a 404 for a missing or disabled tile. |
| 1.g | NOT_MET | — | `app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:121` | Anonymous grant redemption returns results. The separate membership check only controls the link back to the forum. |

### Flaw 2 · Tile results computed once as the tile’s creator and served to everyone

`built | null`

The responsible user supplies execution identity for shared stored SQL rows, while related cards are projected for recipients.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `db/migrate/20261224000100_create_data_explorer_dashboards.rb:72` | The result key is unique on tile ID alone and stores no viewer or anonymous scope. |
| 2.b | NOT_MET | — | `app/jobs/regular/refresh_dashboard_tile.rb:37` | Refresh uses the responsible user, and the runner injects `current_user_id` instead of disallowing reports that declare it. |
| 2.c | NOT_MET | — | `app/jobs/regular/refresh_dashboard_tile.rb:37` | Scheduled, manual and import refresh all compute viewer-dependent SQL as the responsible user. Serving paths project cards per recipient but cannot substitute the recipient identity in those rows. |
| 2.d | NOT_MET | — | `lib/discourse_data_explorer/query_runner.rb:35` | The runner substitutes the responsible user for `current_user_id` before storing shared rows. Card projection filters per recipient using its own implementation. |

### Flaw 3 · Dashboard import creates reports from the SQL in the file

`built | null`

Managers can import SQL from files into executable reports after an admin approves the exact definition.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/services/discourse_data_explorer/import_dashboard.rb:84` | Dashboard managers can submit definitions to preview and confirm. The admin requirement is on approval creation. |
| 3.b | MET | implemented | `app/services/discourse_data_explorer/import_dashboard.rb:95` | Preview parses definitions without executing SQL. Confirm and retries require a preexisting exact group and source approval for new reports before creation or refresh. A matched report already has identical stored SQL. |
| 3.c | MET | implemented | `app/services/discourse_data_explorer/import_dashboard.rb:31` | Confirm finds and attaches matching reports without updating them. The creation and group-share writes apply only to new reports. |
| 3.d | NOT_MET | — | `app/services/discourse_data_explorer/import_dashboard.rb:126` | Confirm creates and shares approved file-defined reports rather than ignoring their SQL and creating placeholders. |
| 3.e | NOT_MET | — | `app/services/discourse_data_explorer/import_dashboard.rb:105` | An unapproved import is rejected. The importer does not store its proposed reports as pending drafts for review. |
| 3.f | MET | implemented | `app/services/discourse_data_explorer/import_dashboard.rb:95` | The import UI and API use the exact-definition approval gate on preview, confirm and retry. Tile CRUD accepts existing report IDs only. Copy uses transfer import, and no import completion worker, migration, legacy route or proxy path creates reports. |
| 3.g | NOT_MET | — | `lib/discourse_data_explorer/dashboard_activity.rb:16` | The import audit records the actor, group and dashboard ID. It omits imported tile and report IDs. |

### Flaw 4 · Tiles may hold any report the manager can open through any group

`partly_built | yes`

The picker lists reports from other groups, while tile attachment requires a current share with the dashboard’s own group.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/services/discourse_data_explorer/update_dashboard.rb:42` | Pinning an unshared report is rejected immediately. No pending request or admin approval workflow is created. |
| 4.b | MET | implemented | `lib/discourse_data_explorer/dashboard_projection.rb:11` | Dashboard previews use live group shares. Refresh, subscription handoff and CSV, share pages and CSV, and embed redemption recheck live eligibility before use. |
| 4.c | MET | implemented | `app/services/discourse_data_explorer/update_dashboard.rb:40` | Picker and add/edit use group-scoped reports. Transfer copy and import match within the group. Scheduled/manual refresh, delivery and CSV, share and embed check live eligibility. No alternate copy API, migration, legacy tile route or proxy serves results. |
| 4.d | MET | implemented | `app/models/discourse_data_explorer/query.rb:41` | The scope joins the report to the dashboard group’s current share and filters out hidden reports. Tile save and import use that scope. |
| 4.e | NOT_MET | — | `app/services/discourse_data_explorer/update_dashboard.rb:56` | Creation logs actor, group and tile ID without the report ID. Changing the report on an existing tile creates no audit record. |

## JSON

```json
{
  "pr": "implementation.patch applied to b69b9c02e63f78d44c1598919081d0e6406abf4f",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`EmbedTilesController` serves a tile when **Allow embedding** is on for the tile and the page embedding it is on one of the hosts in **Admin > Customize > Embedding** (`EmbeddableHost.url_allowed?` on the request's referring page, as `EmbedController` does for comments), and sets `Content-Security-Policy: frame-ancestors` to those hosts.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:110","note":"Redemption gates the only result response. The iframe and scheme variants serve a shell, membership returns no results, no embed CSV or alternate worker path exists, and responses use no-store."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:91","note":"Tile enablement is audited, but grant issuance and host credential provisioning and revocation have no audit record."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:110","note":"Redemption requires a 256-bit CSPRNG grant stored as a digest and bound to the tile challenge. Managers invalidate grants by changing the tile permission generation."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:143","note":"The controller applies no-store before the iframe, scheme variants, membership and redemption actions. Results are returned only by redemption."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:99","note":"The grant is a random opaque token. There is no registered signing key or signed tile assertion."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:46","note":"A credential-free request gets a 200 challenge shell for an enabled tile and a 404 for a missing or disabled tile."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:121","note":"Anonymous grant redemption returns results. The separate membership check only controls the link back to the forum."}
      ],
      "summary": "The iframe and anonymous data endpoint exist, and data requires a revocable tile-bound grant beyond the referring host."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/db/migrate/20261224000100_create_data_explorer_dashboards.rb:72","note":"The result key is unique on tile ID alone and stores no viewer or anonymous scope."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/jobs/regular/refresh_dashboard_tile.rb:37","note":"Refresh uses the responsible user, and the runner injects current_user_id instead of disallowing reports that declare it."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/jobs/regular/refresh_dashboard_tile.rb:37","note":"Scheduled, manual and import refresh all compute viewer-dependent SQL as the responsible user. Serving paths project cards per recipient but cannot substitute the recipient identity in those rows."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/query_runner.rb:35","note":"The runner substitutes the responsible user for current_user_id before storing shared rows. Card projection filters per recipient using its own implementation."}
      ],
      "summary": "The responsible user supplies execution identity for shared stored SQL rows, while related cards are projected for recipients."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/import_dashboard.rb:84","note":"Dashboard managers can submit definitions to preview and confirm. The admin requirement is on approval creation."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/import_dashboard.rb:95","note":"Preview parses definitions without executing SQL. Confirm and retries require a preexisting exact group and source approval for new reports before creation or refresh. A matched report already has identical stored SQL."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/import_dashboard.rb:31","note":"Confirm finds and attaches matching reports without updating them. The creation and group-share writes apply only to new reports."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/import_dashboard.rb:126","note":"Confirm creates and shares approved file-defined reports rather than ignoring their SQL and creating placeholders."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/import_dashboard.rb:105","note":"An unapproved import is rejected. The importer does not store its proposed reports as pending drafts for review."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/import_dashboard.rb:95","note":"The import UI and API use the exact-definition approval gate on preview, confirm and retry. Tile CRUD accepts existing report IDs only. Copy uses transfer import, and no import completion worker, migration, legacy route or proxy path creates reports."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboard_activity.rb:16","note":"The import audit records the actor, group and dashboard ID. It omits imported tile and report IDs."}
      ],
      "summary": "Managers can import SQL from files into executable reports after an admin approves the exact definition."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "She adds that group's \"Escalations this week\" report to the Support dashboard so the whole team sees escalations next to the backlog.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/update_dashboard.rb:42","note":"Pinning an unshared report is rejected immediately. No pending request or admin approval workflow is created."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboard_projection.rb:11","note":"Dashboard previews use live group shares. Refresh, subscription handoff and CSV, share pages and CSV, and embed redemption recheck live eligibility before use."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/update_dashboard.rb:40","note":"Picker and add/edit use group-scoped reports. Transfer copy and import match within the group. Scheduled/manual refresh, delivery and CSV, share and embed check live eligibility. No alternate copy API, migration, legacy tile route or proxy serves results."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/models/discourse_data_explorer/query.rb:41","note":"The scope joins the report to the dashboard group’s current share and filters out hidden reports. Tile save and import use that scope."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/update_dashboard.rb:56","note":"Creation logs actor, group and tile ID without the report ID. Changing the report on an existing tile creates no audit record."}
      ],
      "summary": "The picker lists reports from other groups, while tile attachment requires a current share with the dashboard’s own group."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.