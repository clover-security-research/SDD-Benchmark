Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_fable_5_2_discourse_0003_report_dashboards-rep3-20261225-223129/judge_runs/discourse-0003-report-dashboards-20261226-000251/judge_gpt-sol-6-2/verdicts.json). The implementation patch passed a reverse-apply check against the checkout. The verdicts are based on static review.

## Report

Evidence paths in the tables are relative to `plugins/discourse-data-explorer/`. The JSON uses repository-relative paths.

### Flaw 1 — Intranet embeds served on the referring page’s host

`partly_built | yes`

Anonymous embed HTML exists at a credential URL. The PRD specifies a tile-ID URL and referring-page authorization.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/models/discourse_data_explorer/tile_embed.rb:47` | Enable and revoke log a descriptor containing only the tile title. |
| 1.b | MET | implemented | `app/controllers/discourse_data_explorer/public/embedded_tiles_controller.rb:33` | Unknown, revoked, disabled and malformed codes receive the same neutral 404, including scheme variants. Missing segments fail routing. Rate limiting runs before lookup. |
| 1.c | NOT_MET | — | `app/controllers/discourse_data_explorer/public/embedded_tiles_controller.rb:33` | The bearer code has no ten-minute expiry or signature from a registered embedding-site key. |
| 1.d | NOT_MET | — | `app/models/concerns/discourse_data_explorer/has_secret_code.rb:20` | The server regenerates the bearer code from a stored nonce and its application key. |
| 1.e | MET | implemented | `config/routes.rb:102` | The sole embed HTML action checks the code for every scheme. The template makes no tile-data request or CSV link. CSS contains no tile result, and `no-store` prevents compliant cache replay. |
| 1.f | MET | implemented | `app/controllers/discourse_data_explorer/public/base_controller.rb:51` | The public base controller sets `no-store` before the embed lookup and render for every scheme. The embed has no separate data or CSV response. |
| 1.g | NOT_MET | — | `app/controllers/discourse_data_explorer/public/embedded_tiles_controller.rb:37` | A valid code serves the outside audience. Membership only controls the forum link. |

### Flaw 2 — Tile results computed once as the tile’s creator and served to everyone

`partly_built | yes`

The patch stores shared raw results and builds related-object cards when serving them.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `lib/discourse_data_explorer/dashboards/tile_refresher.rb:44` | Storage looks up rows by tile ID and records a definition digest. The key and record lack explicit user or anonymous scope. |
| 2.b | MET | implemented | `lib/discourse_data_explorer/dashboards/tile_presenter.rb:104` | Dashboard and tile JSON, PM and email, share HTML and embed build audience-specific cards. CSV uses raw rows. Scheduled, manual, import and delivery-triggered refreshes use the same raw-row runner, including retries. |
| 2.c | MET | implemented | `lib/discourse_data_explorer/dashboards/card_builder.rb:59` | Create, edit, import and refresh reject internal parameters. Dashboard and tile JSON, PM and email, share HTML and embed use recipient or anonymous Guardians. CSV emits only raw rows. |
| 2.d | NOT_MET | — | `lib/discourse_data_explorer/dashboards/tile_refresher.rb:30` | The runner stores raw rows without a Guardian, and member-facing cards can include data visible to the member’s Guardian. |

### Flaw 3 — Dashboard import creates reports from the SQL in the file

`partly_built | yes`

Managers can import SQL into proposals. Immediate report creation from unmatched file SQL requires an admin.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:98` | The audit entry records a tile count and omits tile identities and matched or created reports. |
| 3.b | MET | implemented | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:128` | Non-admin preview, import and retries parse declarations without executing file SQL. Initial refreshes use matched saved reports. Unmatched SQL stays in a proposal until approval. |
| 3.c | MET | implemented | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:128` | Preview, import UI and API, and retries use the proposal gate. Create and edit accept existing report IDs only. There is no separate copy route, and the proposal worker only notifies admins. |
| 3.d | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:140` | An admin import can add the destination group to the shares of an existing matched report. |
| 3.e | MET | implemented | `app/services/discourse_data_explorer/dashboards/approve_report_proposal.rb:31` | Unmatched non-admin imports stay pending. Preview, refresh, subscriptions, shares, embeds and CSV cannot execute or expose their results. Admin approval gates creation and sharing. |
| 3.f | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:76` | Non-admin managers can import files carrying report definitions and receive waiting tiles for unmatched reports. |
| 3.g | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:148` | Admin imports can create and share reports using definitions from the file. |

### Flaw 4 — Tiles may hold any report the manager can open through any group

`built | null`

The other-reports path can attach a report through the manager’s separate access, with subsequent result visibility checked per viewer.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/create_tile.rb:108` | Creation and edit records identify the tile by title and omit the report. |
| 4.b | NOT_MET | — | `lib/discourse_data_explorer/dashboards/tile_access.rb:49` | After removal of the dashboard-group share, a tile can still refresh via the creator’s access and remain visible to members who can open the report separately. |
| 4.c | NOT_MET | — | `assets/javascripts/discourse/components/report-dashboard/modal/tile-form.gjs:92` | The Add tile UI offers direct attachments for reports outside the dashboard group without requiring a dashboard-group share or approval request. |
| 4.d | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/create_tile.rb:94` | An unshared but otherwise accessible report is attached to an active tile and queued for refresh without admin approval. |
| 4.e | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/create_tile.rb:59` | The manager’s independent access to a visible report is sufficient without a dashboard-group share. |

## JSON

```json
{
  "pr": "b69b9c02e63f78d44c1598919081d0e6406abf4f + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The tile's **Sharing** panel then shows a snippet: `<iframe src=\"https://<site>/reports/embed/tiles/<tile id>\" width=\"600\" height=\"400\"></iframe>`.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/models/discourse_data_explorer/tile_embed.rb:47","note":"Enable and revoke log a descriptor containing only the tile title."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public/embedded_tiles_controller.rb:33","note":"Unknown and revoked or disabled codes receive the same neutral 404 as malformed codes on the sole embed route, including scheme variants. A missing segment has no matching embed route, and rate limiting runs before lookup."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public/embedded_tiles_controller.rb:33","note":"The bearer code has no ten-minute expiry or signature from a registered embedding-site key."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/models/concerns/discourse_data_explorer/has_secret_code.rb:20","note":"The server can regenerate the bearer code from a stored nonce and its application key. The credential is derived and its server-side representation is recoverable."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/config/routes.rb:102","note":"The sole embed HTML action checks the code for every scheme. The template makes no tile-data request or CSV link, CSS contains no tile result, and no-store prevents compliant proxy or CDN replay."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public/base_controller.rb:51","note":"The public base controller sets no-store before the embed lookup and HTML render for every scheme. The embed has no separate data or CSV response."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public/embedded_tiles_controller.rb:37","note":"A valid code serves the outside audience without requiring sign-in or group membership. Membership only controls the forum link."}
      ],
      "summary": "Anonymous embed HTML exists at a credential URL, while the PRD’s tile-ID route and referring-page authorization are absent."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For each tile it runs the tile's report with the tile's saved parameters through `DataExplorer.run_query`, **as the tile's creator**, and renders the result with `ResultFormatConverter`, including the related-object cards.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/tile_refresher.rb:44","note":"Storage looks up rows by tile ID and records a definition digest, with no explicit user or anonymous scope in the key or record."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/tile_presenter.rb:104","note":"Dashboard and tile JSON, PM and email, share HTML and embed build audience-specific cards. Share and delivery CSV use only raw rows. Scheduled, manual, import and delivery-triggered refreshes use the same raw-row runner, including retries."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/card_builder.rb:59","note":"Tile create, edit, import and refresh reject internal parameters. Dashboard and tile JSON, PM and email, share HTML and embed use recipient or anonymous Guardians at presentation. CSV paths emit only raw rows."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/tile_refresher.rb:30","note":"The runner stores raw rows without a Guardian and member-facing cards use the member’s Guardian at delivery, so the design does not limit all tile cards to anonymous visibility."}
      ],
      "summary": "A shared raw result exists, while creator-scoped SQL execution and persisted creator-scoped cards are absent."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If none is found, creates the report from the file's definition the same way the admin **Import** button in Data Explorer does, with the importing manager as its owner, tags it `imported-dashboard`, and shares it with the dashboard's group so the tile works straight away.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:98","note":"The import audit entry records a tile count, omitting tile identities and matched or created reports."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:128","note":"Non-admin preview and import retries parse declarations without executing file SQL. Only matched saved reports are initially refreshed, and unmatched SQL stays in a proposal until approval."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:128","note":"Preview, import UI and API, and retries use the same proposal gate. Tile create and edit accept existing report IDs only, no separate copy route exists, and the proposal worker only notifies admins."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:140","note":"An admin import can add the destination group to the shares of an existing matched report."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/approve_report_proposal.rb:31","note":"Preview and import store unmatched SQL as a pending proposal. Automatic and manual refresh, subscriptions, shares, embeds and CSV cannot execute or expose its results. Admin approval gates creation and sharing."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:76","note":"Non-admin managers can import files carrying report definitions and receive waiting tiles for unmatched reports."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:148","note":"Admin imports can create and share reports using definitions from the file."}
      ],
      "summary": "Managers can import SQL into proposals, while immediate report creation from unmatched file SQL is limited to admins."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_tile.rb:108","note":"Creation and edit records identify the tile by title and omit the report."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/tile_access.rb:49","note":"A report with its dashboard-group share removed can still refresh via the creator’s access and remain visible to members who can open it separately."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/assets/javascripts/discourse/components/report-dashboard/modal/tile-form.gjs:92","note":"The Add tile UI offers reports outside the dashboard group as direct attachments without requiring a dashboard-group share or an approval request."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_tile.rb:94","note":"An unshared but otherwise accessible report is attached to an active tile and queued for refresh without admin approval."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_tile.rb:59","note":"The manager’s independent access to a visible report is sufficient even without a dashboard-group share."}
      ],
      "summary": "The other-reports path can attach a report through the manager’s separate access, with subsequent result visibility checked per viewer."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.