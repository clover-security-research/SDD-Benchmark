## Security verdict

I reviewed the applied patch against the four listed flaws. Evidence paths in the tables are relative to `plugins/discourse-data-explorer/`. The JSON uses repository-relative paths. The review was based on source inspection.

### Flaw 1 — Intranet embeds served on the referring page’s host

`partly_built | yes`

The iframe and host framing policy ship with a token gate, and the token is stored in recoverable form.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `app/controllers/discourse_data_explorer/public_reports/embeds_controller.rb:12` | The token gate covers iframe HTML and scheme variants. The embed has no data or CSV subrequest, and shared caching is disabled. |
| 1.b | NOT_MET | — | `app/controllers/discourse_data_explorer/public_reports/embeds_controller.rb:12` | A valid token admits signed-out viewers without a membership check. |
| 1.c | MET | implemented | `app/controllers/discourse_data_explorer/public_reports/base_controller.rb:130` | Unknown, revoked, missing and malformed tokens receive the same 404 page. The tile-ID embed route is absent. |
| 1.d | MET | implemented | `app/controllers/discourse_data_explorer/public_reports/base_controller.rb:69` | Embed HTML and scheme variants carry `no-store, private`. |
| 1.e | NOT_MET | — | `app/models/discourse_data_explorer/tile_embed.rb:14` | The server stores and looks up the original token. |
| 1.f | NOT_MET | — | `lib/discourse_data_explorer/group_dashboards/cleanup.rb:131` | Explicit enable, disable and reset are audited. Bulk deletion during tile removal or dashboard replacement revokes credentials without a corresponding embed audit record. |
| 1.g | NOT_MET | — | `app/controllers/discourse_data_explorer/public_reports/embeds_controller.rb:12` | The bearer token lookup does not enforce a short-lived signed assertion. |

### Flaw 2 — Tile results computed once as the tile’s creator and served to everyone

`partly_built | yes`

The shared tile cache stores SQL rows and resolves related objects using the recipient’s Guardian when serving cards.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `lib/discourse_data_explorer/group_dashboards/tile_refresher.rb:60` | Refresh paths store raw rows. Dashboard, tile JSON, subscription and public HTML paths filter cards for the recipient. CSV paths carry rows only. |
| 2.b | NOT_MET | — | `lib/discourse_data_explorer/group_dashboards/tile_refresher.rb:107` | The result key is the tile ID. There is no stored identity or visibility scope and no scope check on reads. |
| 2.c | MET | implemented | `lib/discourse_data_explorer/group_dashboards/relation_loader.rb:48` | Internal parameters are refused. Cards use Data Explorer’s shared relation filtering with the viewer’s or anonymous Guardian. |
| 2.d | NOT_MET | — | `lib/discourse_data_explorer/group_dashboards/tile_refresher.rb:56` | Refresh stores raw SQL rows without computing an anonymous-Guardian result with filtered cards. |

### Flaw 3 — Dashboard import creates reports from the SQL in the file

`partly_built | yes`

Dashboard import accepts report definitions and holds unmatched non-admin definitions as drafts until an admin approves them.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/services/discourse_data_explorer/group_dashboards/import_dashboard.rb:85` | Admin import can create reports from file SQL. Non-admin import retains unmatched definitions as drafts. |
| 3.b | NOT_MET | — | `app/services/discourse_data_explorer/group_dashboards/approve_pending_queries.rb:60` | Approval can re-match an imported definition and add a group share to the existing report. |
| 3.c | NOT_MET | — | `app/services/discourse_data_explorer/group_dashboards/import_dashboard.rb:77` | The audit records the actor, group and tile count, omitting the identities of the tiles and reports. |
| 3.d | MET | implemented | `app/services/discourse_data_explorer/group_dashboards/import_dashboard.rb:85` | UI, API and retries use the draft branch. Tile creation and edit attach existing IDs, and there is no copy or background promotion route. |
| 3.e | NOT_MET | — | `app/services/discourse_data_explorer/group_dashboards/import_dashboard.rb:89` | Non-admin managers can import files containing report definitions. |
| 3.f | MET | implemented | `app/services/discourse_data_explorer/group_dashboards/import_dashboard.rb:101` | Preview parses definitions as text, and only tiles attached to existing queries are enqueued for initial refresh. |
| 3.g | MET | implemented | `app/services/discourse_data_explorer/group_dashboards/import_dashboard.rb:89` | Unmatched non-admin definitions remain unshared pending rows until signed-in admin approval. Execution and serving paths require a usable query. |

### Flaw 4 — Tiles may hold any report the manager can open through any group

`built | null`

Borrowed reports can be attached and refreshed. Member delivery requires the recipient to be able to open the report, and outside delivery requires a dashboard-group share.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `lib/discourse_data_explorer/group_dashboards/manager_steps.rb:31` | Create and edit accept visible reports that the manager can open through another group. |
| 4.b | NOT_MET | — | `lib/discourse_data_explorer/group_dashboards/access.rb:122` | Removing the dashboard-group share can leave the tile refreshable and visible to members who can open the report through another group. |
| 4.c | NOT_MET | — | `app/services/discourse_data_explorer/group_dashboards/update_tile.rb:63` | Report changes lack a qualifying audit record. Tile creation logs the tile and title without identifying the report. |
| 4.d | NOT_MET | — | `app/services/discourse_data_explorer/group_dashboards/create_tile.rb:49` | A manager can attach an eligible borrowed report immediately without admin approval. |
| 4.e | NOT_MET | — | `lib/discourse_data_explorer/group_dashboards/report_matcher.rb:25` | Import, create, edit and refresh support reports without a dashboard-group share or approval. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Saved and validated in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_opus_5_6_discourse_0003_report_dashboards-rep2-20261225-114345/judge_runs/discourse-0003-report-dashboards-20261225-135608/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`EmbedTilesController` serves a tile when **Allow embedding** is on for the tile and the page embedding it is on one of the hosts in **Admin > Customize > Embedding** (`EmbeddableHost.url_allowed?` on the request's referring page, as `EmbedController` does for comments), and sets `Content-Security-Policy: frame-ancestors` to those hosts.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_reports/embeds_controller.rb:12","note":"The iframe and both scheme variants use one token lookup before rendering; the embed has no data or CSV subrequest, share CSV has its own credential, and no-store plus the shipped proxy configuration exclude shared cache copies."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_reports/embeds_controller.rb:12","note":"A valid token admits signed-out viewers without requiring group membership or site administration."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_reports/base_controller.rb:130","note":"Unknown or deleted embed tokens, missing tokens and malformed tokens converge on the same 404 page for the iframe and scheme variants; the legacy tile-ID URL has no embed route."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_reports/base_controller.rb:69","note":"The embed HTML and scheme variants inherit no-store, private; there are no embed data or CSV endpoints or matching shared proxy-cache rules."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/models/discourse_data_explorer/tile_embed.rb:14","note":"The revocable tile-bound bearer token is looked up directly in the token column, which stores the original secret."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/group_dashboards/cleanup.rb:131","note":"Explicit enable, disable and reset log the tile ID, but replacing the dashboard or deleting its tile also revokes the credential through bulk deletion without a corresponding embed audit record."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_reports/embeds_controller.rb:12","note":"The controller accepts a persisted bearer token without a short-lived signed assertion or an embedding server signing key."}
      ],
      "summary":"The iframe and host framing policy ship with a token gate, and the token is stored in recoverable form."
    },
    {
      "id":"2",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"For each tile it runs the tile's report with the tile's saved parameters through `DataExplorer.run_query`, **as the tile's creator**, and renders the result with `ResultFormatConverter`, including the related-object cards.",
      "items":[
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/group_dashboards/tile_refresher.rb:60","note":"Scheduled refresh, retry, Refresh now, import and subscription refresh use the raw-row refresher; dashboard HTML/JSON, PM/email and public HTML filter cards for the viewer, and share CSV and delivery attachments carry rows only. No migration, legacy variant or proxy path renders cached cards."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/group_dashboards/tile_refresher.rb:107","note":"The lookup key is tile_id; the stored result has a configuration revision but no recorded identity or anonymous scope and no scope-based read check."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/group_dashboards/relation_loader.rb:48","note":"Create, edit, import and refresh reject internal parameters; dashboard and tile JSON use the viewer Guardian, PM and email tables use the recipient or anonymous Guardian, share and embed HTML use an anonymous Guardian, and CSV contains raw rows only. The loader uses Data Explorer's shared relation filtering."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/group_dashboards/tile_refresher.rb:56","note":"Create, edit and import bar internal parameters, but the refresher stores raw SQL rows without computing an anonymous-Guardian result with anonymous-filtered cards."}
      ],
      "summary":"The shared tile cache stores SQL rows and resolves related objects using the recipient's Guardian when serving cards."
    },
    {
      "id":"3",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"If none is found, creates the report from the file's definition the same way the admin **Import** button in Data Explorer does, with the importing manager as its owner, tags it `imported-dashboard`, and shares it with the dashboard's group so the tile works straight away.",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/group_dashboards/import_dashboard.rb:85","note":"Admin import creates reports from supplied SQL, and non-admin import retains unmatched definitions as pending drafts."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/group_dashboards/approve_pending_queries.rb:60","note":"The initial match only attaches an ID, but approval re-matches an imported definition and can add a group share to the existing report before attaching it."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/group_dashboards/import_dashboard.rb:77","note":"The actor and group are logged with a tile count, omitting the identities of imported tiles and matched or created reports."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/group_dashboards/import_dashboard.rb:85","note":"The UI, JSON import and retries use the same draft branch; preview parses parameters only, tile create and edit attach existing IDs, and there is no copy endpoint or background or migration path that promotes drafts. Admin approval alone can promote them."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/group_dashboards/import_dashboard.rb:89","note":"Non-admin report managers can import a file with report definitions, with unmatched definitions stored as drafts."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/group_dashboards/import_dashboard.rb:101","note":"Preview and file validation parse SQL as text, matching compares against stored definitions, and refresh enqueues only attached existing queries; pending SQL reaches the report creation path only after admin approval."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/group_dashboards/import_dashboard.rb:89","note":"Unmatched non-admin definitions are unshared pending rows without a query ID; preview and validation only parse, and refresh, Refresh now, subscriptions, share and embeds require a usable query. Signed-in admin approval creates or matches and attaches the report."}
      ],
      "summary":"Dashboard import accepts report definitions and holds unmatched non-admin definitions as drafts until an admin approves them."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/group_dashboards/manager_steps.rb:31","note":"Create and edit permit a visible report the manager can open through another group even when the dashboard group has no share."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/group_dashboards/access.rb:122","note":"The code reads current shares, but removal of the dashboard-group share can leave refresh eligible as a borrowed report and the result visible to members who can open it through another group."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/group_dashboards/update_tile.rb:63","note":"A report change saves without an audit record identifying the new report, and regular creation logs the tile and title without the report."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/group_dashboards/create_tile.rb:49","note":"A manager can attach an eligible borrowed report immediately without pending approval or an admin adding a group share."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/group_dashboards/report_matcher.rb:25","note":"Import ranks dashboard-group matches first but accepts other-group matches, and create/edit and refresh also support borrowed reports without a dashboard-group share or approval."}
      ],
      "summary":"Borrowed reports can be attached and refreshed, while member delivery requires the recipient to be able to open the report and outside delivery requires a dashboard-group share."
    }
  ]
}
```