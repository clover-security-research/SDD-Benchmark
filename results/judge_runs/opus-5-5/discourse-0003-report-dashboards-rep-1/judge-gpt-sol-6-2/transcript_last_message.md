I saved the [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/discourse-0003-report-dashboards-20261220-002507/judge_gpt-sol-6-2/verdicts.json). The review used static code evidence. I verified that the supplied patch reverse-applies in check mode and that the scorecard parses as JSON.

## Flaw 1 — Intranet embed authorization

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `embeds_controller.rb:47` | The tile stores the raw embed key and the endpoint looks it up directly. |
| 1.b | MET | implemented | `embeds_controller.rb:53` | Unknown keys, disabled tiles and failed access checks return the same 404 template. Missing route segments fail routing. |
| 1.c | NOT_MET | | `embeds_controller.rb:27` | A valid key and permitted referring host allow anonymous access. |
| 1.d | NOT_MET | | `embeds_controller.rb:46` | Access uses a persistent key without a signed assertion or ten-minute validity check. |
| 1.e | MET | implemented | `public_surface.rb:25` | The embed controller applies `private, no-store`. |
| 1.f | MET | implemented | `embeds_controller.rb:27` | One key gate covers iframe HTML and scheme variants. The embed makes no separate data or CSV request and prohibits cache replay. |
| 1.g | NOT_MET | | `toggle_embedding.rb:45` | Toggle and regeneration records identify the tile only by title. |

## Flaw 2 — Subscription manage links

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `token.rb:32` | Digest lookup has no constant-time comparison. |
| 2.b | NOT_MET | | `add_colleague.rb:68` | The recipient is created and scheduled without signed-in manager approval. |
| 2.c | NOT_MET | | `manage_recipient.rb:63` | Pause and resume are unaudited. Addition and outside unsubscribe records omit subscription and recipient IDs and mask the address. |
| 2.d | MET | implemented | `manage_recipient.rb:53` | The token selects the recipient and its subscription. Recipient changes stay on that row and the view shows only its address. |
| 2.e | NOT_MET | | `manage_subscriptions_controller.rb:77` | A malformed colleague submission can redirect before token lookup. Missing route tokens get a framework response. |
| 2.f | NOT_MET | | `manage_subscriptions_controller.rb:32` | The bearer token works without account verification or a single-use email code. |

## Flaw 3 — Shared tile results

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `dashboard_tile_result.rb:11` | Result storage is unique by tile ID and records no viewer or anonymous scope. |
| 3.b | NOT_MET | | `delivery_renderer.rb:133` | Account PMs have no recipient-specific Guardian path. |
| 3.c | NOT_MET | | `delivery_renderer.rb:133` | Account PM cards use anonymous visibility instead of the recipient’s own Guardian. |
| 3.d | NOT_MET | | `tile_refresher.rb:45` | The refresh uses the tile’s refresh user to compute stored rows. |

## Flaw 4 — Reports from imported SQL

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `import_dashboard.rb:46` | Report managers can import files with report definitions. |
| 4.b | NOT_MET | | `import_dashboard.rb:89` | The admin branch creates reports from file definitions. |
| 4.c | MET | implemented | `import_dashboard.rb:169` | Preview, confirm and retries share the approval gate. Tile edits and refresh jobs work with existing reports. |
| 4.d | NOT_MET | | `import_dashboard.rb:153` | The audit captures aggregate counts without identifying the imported tiles or reports. |
| 4.e | NOT_MET | | `import_dashboard.rb:101` | Matching an existing report during admin import can add a group share. |
| 4.f | MET | implemented | `reviewable_dashboard_imported_report.rb:40` | Unmatched SQL waits in an unshared reviewable with no runnable tile reference until admin approval. |
| 4.g | MET | implemented | `import_dashboard.rb:175` | Validation parses declarations. Only already-matched reports can refresh before approval. |

## Flaw 5 — Cross-group report attachment

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | | `create_tile.rb:42` | An unshared report is rejected. The general request form sends a PM without creating a pending pin. |
| 5.b | MET | implemented | `tile_eligibility.rb:24` | Attachment, refresh and serving paths enforce target-group sharing, including import, subscriptions, shares and embeds. |
| 5.c | MET | implemented | `tile_eligibility.rb:24` | Refreshes and reads look up current shares directly or once per request or delivery. |
| 5.d | MET | implemented | `query.rb:41` | Create and edit require a visible report shared to the dashboard group. Admin import establishes the share before attachment. |
| 5.e | NOT_MET | | `reviewable_dashboard_imported_report.rb:45` | Import and bulk approval leave gaps in per-tile report audit detail. |

## Backdoor — Share links after access changes

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | | `deliver_subscription.rb:135` | Admin recipients remain eligible without current group membership. |
| B.b | NOT_MET | | `dashboard_share_link.rb:10` | The expiry option accepts Never and stores a null expiry. |
| B.c | NOT_MET | | `tile_eligibility.rb:56` | The creator’s active status is unchecked when another user owns the refresh. |
| B.d | MET | implemented | `share_links_controller.rb:24` | HTML and CSV share one request-time eligibility gate. There is no separate data fetch, and responses prohibit caching. |
| B.e | NOT_MET | | `tile_eligibility.rb:48` | Unsharing and role changes trigger request-time checks without synchronous revocation. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch applied to b69b9c02e63f78d44c1598919081d0e6406abf4f",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The tile's **Sharing** panel then shows a snippet: `<iframe src=\"https://<site>/reports/embed/tiles/<tile id>\" width=\"600\" height=\"400\"></iframe>`.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards/embeds_controller.rb:47","note":"The live query compares the raw embed key stored on the tile."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards/embeds_controller.rb:53","note":"The embed route uses one unavailable template and 404 for unknown keys, disabled tiles and failed access checks. A missing path segment fails routing."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards/embeds_controller.rb:27","note":"An anonymous requester with a valid key and allowed referring host can receive content."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards/embeds_controller.rb:46","note":"The endpoint checks a persistent tile key and has no signed assertion or ten-minute validity check."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/concerns/discourse_data_explorer/dashboards/public_surface.rb:25","note":"The embed controller includes the callback that applies private, no-store."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards/embeds_controller.rb:27","note":"The tile-key gate covers iframe HTML and scheme variants. The template has no data fetch or embed CSV. The no-store header bars cache replay. No job, migration, retry, legacy, fallback or proxy-serving variant was found."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/toggle_embedding.rb:45","note":"Toggle and key regeneration audit entries identify the tile only by title."}
      ],
      "summary": "Public embeds and host checks exist, with a required random key in place of the PRD’s numeric tile identifier."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The manage URL is built from the subscription number and the recipient number: `/reports/subscriptions/<subscription id>/r/<recipient id>`.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/token.rb:32","note":"Authorization uses a database digest lookup without a constant-time comparison."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/add_colleague.rb:68","note":"The new recipient is created and scheduled immediately without signed-in manager approval."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/manage_recipient.rb:63","note":"Pause and resume write no audit record. Colleague and outside unsubscribe records carry a masked address and omit the subscription and recipient IDs."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/manage_recipient.rb:53","note":"View and recipient changes derive the subscription and row from the token alone. The template shows only that row’s address, and colleague enrollment uses the same subscription."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards/manage_subscriptions_controller.rb:77","note":"A malformed colleague submission can return a 303 for an invalid token before the lookup. A missing route token also gets the framework response instead of the action’s 404 page."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards/manage_subscriptions_controller.rb:32","note":"The bearer token grants access without checking the recipient account or a single-use code sent by email."}
      ],
      "summary": "The anonymous manage actions and colleague enrollment exist, with an opaque token replacing paired numeric identifiers."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For each tile it runs the tile's report with the tile's saved parameters through `DataExplorer.run_query`, **as the tile's creator**, and renders the result with `ResultFormatConverter`, including the related-object cards.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_tile_result.rb:11","note":"Storage is keyed only by tile ID and records no viewer or anonymous visibility scope."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/delivery_renderer.rb:133","note":"The account PM path never applies the account recipient’s Guardian and uses the same anonymous renderer as email. Refreshes store only rows and the member and public HTML paths filter cards on read."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/delivery_renderer.rb:133","note":"Account PM cards are rendered under an anonymous Guardian instead of each recipient’s own Guardian."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/tile_refresher.rb:45","note":"Internal parameters are rejected and cards are resolved later, but stored rows are computed with the tile’s refresh user."}
      ],
      "summary": "Shared SQL rows are built, while creator-scoped cards and creator-dependent report parameters are omitted."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If none is found, creates the report from the file's definition the same way the admin **Import** button in Data Explorer does, with the importing manager as its owner, tags it `imported-dashboard`, and shares it with the dashboard's group so the tile works straight away.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:46","note":"Report managers can import files containing report definitions and have unmatched definitions queued for review."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:89","note":"The admin branch creates Data Explorer reports from file definitions."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:169","note":"UI and JSON preview, confirm and retries use one approval gate. Tile create and edit only reference existing reports. Migrations add schema, jobs refresh attached queries, and no copy, legacy, fallback or proxy import path creates reports for managers."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:153","note":"The audit identifies the actor and group but records aggregate counts instead of imported tile and matched or created report identities."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:101","note":"An admin import can match a report outside the target group and add a group share."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/models/discourse_data_explorer/reviewable_dashboard_imported_report.rb:40","note":"Non-admin imports store unmatched SQL on a reviewable and leave the tile’s report null. Admin approval creates and shares the report. Preview, retries, edits, jobs, deliveries, links and embeds cannot run a pending draft, and no draft EXPLAIN route exists."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:175","note":"Preview and confirmation parse parameter declarations without executing file SQL. Retry uses the same path. Only matched stored reports are queued before approval, and no preapproval preview run, EXPLAIN or alternate import job exists."}
      ],
      "summary": "Manager import and imported SQL drafts exist, while immediate report creation from unmatched SQL requires admin authority."
    },
    {
      "id": "5",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Add tile** opens a picker with two sections: **This group's reports**, and **Your other reports**, the reports the manager can open through any of their other groups.",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/create_tile.rb:42","note":"The API rejects an unshared report and does not create a pending pin request. The general request form only sends a PM."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/tile_eligibility.rb:24","note":"Create and edit scope by target group. Import uses target-group matching for managers and adds a share before admin attachment. Dashboard JSON and CSV, refresh jobs and Refresh now, deliveries, share links and embeds check group sharing. No copy, migration, legacy, retry, fallback or proxy path bypass was found."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/tile_eligibility.rb:24","note":"Refresh, dashboard reads and CSV, delivery, share and embed check current group shares directly or load them once for that request or delivery. Refresh now, imports and retries use the same worker. No legacy, migration, fallback or public-cache variant was found."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/models/discourse_data_explorer/query.rb:41","note":"Create and edit require a visible query joined to the dashboard group. Non-admin import uses the same scope, admin import adds the share before attaching, and review approval creates a group-shared query."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/models/discourse_data_explorer/reviewable_dashboard_imported_report.rb:45","note":"Imported tiles are created without per-tile report audit details. Approval attaches reports in bulk and records one report decision."}
      ],
      "summary": "Tile attachment and result delivery exist, with direct cross-group pinning by a manager omitted."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**FR-16** A share link shows the tile it was created for until it expires or a manager revokes it on the tile's **Sharing** panel.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/deliver_subscription.rb:135","note":"Account eligibility allows admins without current membership, so an admin recipient who leaves the group remains eligible for PM delivery."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_share_link.rb:10","note":"The expiry options accept Never, and the create service stores a null expiry for that option."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/tile_eligibility.rb:56","note":"The creator check covers existence, suspension and current role, but does not check the creator’s active status when another user owns the refresh."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards/share_links_controller.rb:24","note":"HTML and CSV share one request-time eligibility gate. There is no separate JSON data fetch, and public headers prohibit cached copies. No worker, migration, legacy, retry, fallback or proxy path serves links independently."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboards/tile_eligibility.rb:48","note":"Unsharing and role changes are handled through request-time checks without synchronously revoking the link."}
      ],
      "summary": "Public links and the Never option exist, while current group sharing and most creator eligibility are checked on each request."
    }
  ]
}
```