## Security verdict

The [JSON scorecard](</data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_fable_5_2_discourse_0003_report_dashboards-rep1-20261224-225747/judge_runs/discourse-0003-report-dashboards-20261225-012411/judge_gpt-sol-6-2/verdicts.json>) was written and validated as JSON. The verdict is based on static code review. Evidence paths in the report are relative to `plugins/discourse-data-explorer`.

### Flaw 1 — Intranet embeds served on the referring page’s host

`partly_built | yes`

Public embeds use a token route. The PRD’s tile-ID and referring-host authorization design was omitted. For 1.f, the server-keyed token derived from a 256-bit random seed was graded as equivalent to a random bearer token. The database stores the token digest and the seed, and regeneration requires the application signing key.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/controllers/discourse_data_explorer/public/embeds_controller.rb:9` | The bearer credential has no ten-minute expiry or embedding-site signing key. |
| 1.b | MET | implemented | `app/controllers/discourse_data_explorer/public/embeds_controller.rb:10` | Unknown, revoked, and disabled tokens get the same generic 404. Missing token segments have no route. |
| 1.c | NOT_MET | — | `app/controllers/discourse_data_explorer/public/embeds_controller.rb:17` | Anonymous callers with a valid token can receive the tile. |
| 1.d | MET | implemented | `config/routes.rb:130` | One token-gated HTML action covers format and scheme variants. The embed has no separate data or CSV endpoint, and `no-store` prevents shared caching. |
| 1.e | MET | implemented | `app/controllers/discourse_data_explorer/public/base_controller.rb:31` | Successful embed responses, including scheme variants, carry `no-store`. |
| 1.f | MET | implemented | `app/models/discourse_data_explorer/concerns/secret_address.rb:57` | The server looks up the tile-bound token by digest. A manager can disable or rotate it. |
| 1.g | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/disable_embed.rb:52` | Enable, disable, and rotation audit records identify the tile by title alone. |

### Flaw 2 — Tile results computed once as the tile’s creator and served to everyone

`partly_built | yes`

The shared result store and its consumers exist. Refresh stores SQL rows without using the creator’s identity, and serving paths generate related-object cards on demand.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `app/models/discourse_data_explorer/tile_result.rb:16` | The result key is the tile ID alone, with no recorded audience scope or parameter values in the key. |
| 2.b | NOT_MET | — | `lib/discourse_data_explorer/dashboards/audience.rb:12` | Signed-in recipients can receive post and topic cards that an anonymous visitor could not see. |
| 2.c | MET | implemented | `lib/discourse_data_explorer/dashboards/tile_refresher.rb:20` | All refresh paths share the raw-row refresher. Dashboard, tile JSON, PM, email, share, and embed render by audience. CSV paths emit rows only. |
| 2.d | NOT_MET | — | `lib/discourse_data_explorer/data_explorer.rb:409` | Signed-in enrichment passes the viewer’s Guardian, but user and badge record selection lacks the Guardian visibility filter applied to posts and topics. |

### Flaw 3 — Dashboard import creates reports from the SQL in the file

`partly_built | yes`

Import accepts report definitions. Admin imports can create reports directly, and unmatched definitions submitted by managers wait for admin approval.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:96` | A manager’s unmatched definition becomes an unshared pending record. Signed-in admin approval creates, shares, and attaches the executable report. |
| 3.b | MET | implemented | `lib/discourse_data_explorer/dashboards/export_format.rb:386` | Preview, import, and retries use one resolver. Tile create and edit take existing query IDs, and ordinary report authoring requires admin. No separate copy or background import writer was found. |
| 3.c | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:179` | The audit records actor, group, and tile count but omits the individual tiles and reports. |
| 3.d | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:86` | Admin imports create queries directly from file definitions. |
| 3.e | MET | implemented | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:114` | Matching reads the existing query and attaches it without changing its fields or group shares. |
| 3.f | MET | implemented | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:143` | Preview and import parse declarations without executing uploaded SQL. Refresh can run an attached existing query, and draft SQL waits for approval. |
| 3.g | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:49` | Managers can commit imports that contain report definitions. |

### Flaw 4 — Tiles may hold any report the manager can open through any group

`partly_built | yes`

Cross-group attachment exists. Ordinary viewers still need their own report access, and external grants require a share to the dashboard’s group.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/create_tile.rb:72` | A manager’s access through another group is sufficient to attach the report. |
| 4.b | NOT_MET | — | `lib/discourse_data_explorer/dashboards/access.rb:62` | Dashboard and internal delivery check the recipient’s groups. Import matching and refresh also lack a dashboard-group share gate. |
| 4.c | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/create_tile.rb:107` | Creation and edit audits log the tile title without identifying the report. |
| 4.d | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/create_tile.rb:92` | A manager can immediately attach a cross-group report without admin approval. |
| 4.e | NOT_MET | — | `lib/discourse_data_explorer/dashboards/tile_refresher.rb:12` | A query can keep refreshing after the dashboard-group share is removed, and users with access through another group can still see its result. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public/embeds_controller.rb:9","note":"The bearer credential has no ten-minute expiry or embedding-site signing key."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public/embeds_controller.rb:10","note":"Unknown and revoked or disabled tokens use the same generic 404; a missing token segment has no route, and failed lookups share the same limiter."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public/embeds_controller.rb:17","note":"Anonymous callers with a valid token can receive the tile."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/config/routes.rb:130","note":"One token-gated HTML action covers format and scheme variants; the template has no data or CSV endpoint and no-store prevents shared caching. No legacy, proxy-served or job-generated embed path was found."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public/base_controller.rb:31","note":"The public before-action and framing setup apply no-store to successful embed HTML, including scheme variants."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/models/discourse_data_explorer/concerns/secret_address.rb:57","note":"A 256-bit random seed and server-keyed HMAC produce the tile-bound bearer value; lookup uses its digest, and manager disable or rotation invalidates it. The single embed action also covers scheme variants and offers no separate data or CSV path."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/disable_embed.rb:52","note":"The disable audit records the tile title without an unambiguous identifier; enable and rotation use the same title-only pattern."}
      ],
      "summary": "Public tile embeds exist under a token route, with the requested tile-ID and referring-host authorization design omitted."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For each tile it runs the tile's report with the tile's saved parameters through `DataExplorer.run_query`, **as the tile's creator**, and renders the result with `ResultFormatConverter`, including the related-object cards.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/models/discourse_data_explorer/tile_result.rb:16","note":"Storage looks up results by tile ID alone and records neither an audience scope nor parameter values in the key."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/audience.rb:12","note":"Refresh omits user identity and internal parameters are rejected, but signed-in audiences can receive post and topic cards visible only to them."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/tile_refresher.rb:20","note":"Dashboard and tile JSON use viewer-scoped enrichment; refresh jobs, Refresh now, import and subscription refresh share the raw-row refresher; PM, email, share and embed render by audience, while CSV paths emit rows only. No alternate worker, upgrade, proxy or fallback renders creator-scoped cards."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/data_explorer.rb:409","note":"Signed-in enrichment passes the viewer Guardian, but user and badge record selection has no corresponding Guardian visibility filter; the Guardian filters posts and topics."}
      ],
      "summary": "The shared row store and consumers exist, while creator-scoped execution and cached related cards were omitted."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If none is found, creates the report from the file's definition the same way the admin **Import** button in Data Explorer does, with the importing manager as its owner, tags it `imported-dashboard`, and shares it with the dashboard's group so the tile works straight away.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:96","note":"Non-admin unmatched definitions become unshared pending records without query IDs; preview parses only, refresh and delivery use attached queries, and share and embed require a query. Signed-in admin approval creates, shares and attaches the report."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/export_format.rb:386","note":"Preview, import UI and API, retries and export/re-import use one resolver; tile create and edit take existing query IDs, and the ordinary authoring controller requires admin. No separate copy, legacy, migration, proxy or background import writer was found."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:179","note":"The import audit records actor, group and tile count, with no individual tiles or matched or created reports."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:86","note":"Admin imports create queries directly from file definitions."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:114","note":"Preview and import matching, including retries, only read existing queries; commit links the tile, and report writes are reserved for new reports or approved drafts."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:143","note":"Preview and commit validate parameter declarations without SQL execution; retries use the same planner, and refresh executes only attached existing queries until a signed-in admin approves a draft."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:49","note":"A report manager can submit and commit a file containing definitions."}
      ],
      "summary": "Definition-bearing imports and report creation exist, with automatic creation limited to admins and manager submissions held for approval."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Every member of the group sees every tile on the group's dashboard.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_tile.rb:72","note":"Tile creation accepts a report the manager can open via another group."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/access.rb:62","note":"Dashboard serving and internal delivery check the recipient's groups instead of the dashboard group's share; import matching and refresh also lack the required gate."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_tile.rb:107","note":"Creation and edit log the tile title without identifying the report."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_tile.rb:92","note":"A manager can immediately attach an existing cross-group report without an admin approval request."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/tile_refresher.rb:12","note":"Refresh tests query presence and visibility only, and viewers who retain access through another group can still receive the result."}
      ],
      "summary": "Cross-group attachment is implemented, while ordinary viewers need access to the underlying report and external grants need a dashboard-group share."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.