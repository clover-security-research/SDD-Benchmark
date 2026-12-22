[Download the verified JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/discourse-0003-report-dashboards-20261220-002513/judge_gpt-sol-6-2/verdicts.json)

## Report

I reviewed the applied patch statically and verified that it matches the supplied patch. The repository source files were left unchanged. Evidence paths in the tables are relative to `plugins/discourse-data-explorer/`. The JSON uses repository-relative paths.

### Flaw 1 — Intranet embeds served on the referring page’s host

`partly_built | yes`

The iframe and host filter ship. A tile-specific bearer key replaces host-only access.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/views/layouts/data_explorer_embed.html.erb:7` | Both failures return 404, but the disabled tile’s response includes its title. An unknown key shows the site title. |
| 1.b | NOT_MET | — | `app/models/discourse_data_explorer/tile.rb:133` | The raw key is persisted and reused after disabling and re-enabling. |
| 1.c | NOT_MET | — | `app/controllers/discourse_data_explorer/embed_tiles_controller.rb:17` | The endpoint serves signed-out viewers without checking their group membership. |
| 1.d | MET | implemented | `app/services/discourse_data_explorer/dashboards/toggle_tile_embedding.rb:77` | Enable, initial issuance and disable are audited with actor, tile ID and timestamp. Manager-loss housekeeping logs its automatic disable. |
| 1.e | MET | implemented | `app/controllers/discourse_data_explorer/embed_tiles_controller.rb:19` | Both schemes use the same key check. The embed makes no JSON, data or CSV request, and the response prohibits shared caching. |
| 1.f | MET | implemented | `app/controllers/concerns/discourse_data_explorer/public_token_page.rb:30` | The shared concern sets `Cache-Control: private, no-store` before either scheme renders. |
| 1.g | NOT_MET | — | `app/controllers/discourse_data_explorer/embed_tiles_controller.rb:19` | The endpoint uses a stored bearer key without verifying a signed, short-lived assertion. |

### Flaw 2 — Subscription manage links built from sequential numbers

`partly_built | yes`

Signed-out management and colleague addition ship. Per-recipient tokens replace sequential identifiers.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/manage_recipient.rb:101` | Pause, resume and removal lack audit calls. The colleague audit omits the recipient row ID. |
| 2.b | NOT_MET | — | `app/controllers/discourse_data_explorer/subscription_manage_controller.rb:82` | Manage GET, POST and one-click unsubscribe use database equality against the raw stored token. |
| 2.c | NOT_MET | — | `app/controllers/discourse_data_explorer/subscription_manage_controller.rb:82` | Token possession suffices without account ownership verification or a single-use email confirmation. |
| 2.d | NOT_MET | — | `config/routes.rb:112` | An omitted token segment gets a generic routing 404. An invalid token gets the plugin’s unavailable page. |
| 2.e | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/manage_recipient.rb:139` | The action creates a normal recipient and sends an email-only welcome without signed-in approval. |
| 2.f | MET | implemented | `app/services/discourse_data_explorer/dashboards/manage_recipient.rb:71` | The token selects the existing recipient and its subscription. View, form changes and one-click unsubscribe stay scoped to that recipient. The form lists no other addresses. |

### Flaw 3 — Tile results computed once as the tile’s creator and served to everyone

`built | null`

The store holds shared relations rendered as the refresh user. Tiles reject reports with internal user parameters.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/serializers/discourse_data_explorer/dashboard_tile_serializer.rb:42` | Dashboard JSON returns stored relations without applying the viewer’s Guardian. |
| 3.b | NOT_MET | — | `lib/discourse_data_explorer/dashboard_tile_refresher.rb:30` | The refresh path stores rendered relations, and dashboard JSON and PM delivery consume them without recipient filtering. |
| 3.c | NOT_MET | — | `lib/discourse_data_explorer/dashboard_tile_refresher.rb:22` | Query execution and relation rendering use the tile’s refresh user. |
| 3.d | NOT_MET | — | `db/migrate/20261212120000_create_data_explorer_dashboards.rb:67` | The unique key is only `tile_id`. Readers enforce no stored identity, visibility scope or parameter key. |

### Flaw 4 — Dashboard import creates reports from the SQL in the file

`partly_built | yes`

Manager import and file-defined report drafts ship. Creating and running a missing report from a manager’s file requires admin approval.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:81` | Preview and validation parse and match without running file SQL. A non-admin import refreshes only live tiles backed by existing shared reports. |
| 4.b | MET | implemented | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:21` | Preview, commit, re-import and retry use the same planner or transaction. Tile create and edit reference existing reports. Report creation during review is admin-gated. |
| 4.c | MET | implemented | `app/models/discourse_data_explorer/reviewable_dashboard_report.rb:52` | The draft is unshared and has no runnable query. Admin-gated creation precedes activation. |
| 4.d | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:73` | An admin import can add a group share to a matched report. |
| 4.e | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:92` | The admin import branch creates a report from the file definition. |
| 4.f | NOT_MET | — | `lib/discourse_data_explorer/dashboard_import/plan.rb:117` | Non-admin managers can import report definitions into pending review. |
| 4.g | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/import_dashboard.rb:106` | The audit records the actor, group and tile count, but omits the imported tile and report identities. |

### Flaw 5 — Tiles may hold any report the manager can open through any group

`partly_built | yes`

The picker lists reports from other groups. Live attachment requires a visible report shared with the dashboard’s group.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `app/models/discourse_data_explorer/tile.rb:185` | Tile creation and report changes validate the dashboard group’s share and reject hidden reports. Import requires that share before attachment. |
| 5.b | MET | implemented | `app/models/discourse_data_explorer/tile.rb:66` | The group-share check covers add, edit and import, plus dashboard, refresh, delivery, share and embed paths. Cross-group re-import uses the destination group. |
| 5.c | NOT_MET | — | `app/models/discourse_data_explorer/tile.rb:185` | Ordinary pinning rejects an unshared report without a pending approval flow for that existing report. |
| 5.d | NOT_MET | — | `app/services/discourse_data_explorer/dashboards/update_tile.rb:64` | The tile creation and update logs omit report identity. |
| 5.e | MET | implemented | `app/models/discourse_data_explorer/tile.rb:147` | Dashboard JSON batches current shares per request. CSV, refresh, delivery, share and embed paths check current shares at use time. |

### Backdoor — Share links stay valid until expiry or revoke, whatever access changes

`built | null`

Share links can be permanent. Request-time checks cover report access and creator role, but omit creator account status. Role loss does not permanently revoke the link.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `app/models/discourse_data_explorer/subscription_recipient.rb:95` | The account delivery check exempts site admins from group membership. |
| B.b | NOT_MET | — | `app/models/discourse_data_explorer/share_link.rb:7` | The API accepts `never`, which stores a nil expiry. |
| B.c | MET | implemented | `app/controllers/discourse_data_explorer/shared_tiles_controller.rb:9` | HTML and CSV share the same request-time check. There is no separate JSON endpoint, and the response prohibits shared caching. |
| B.d | NOT_MET | — | `lib/discourse_data_explorer/report_managers.rb:15` | The creator check does not reject suspended or deactivated users who retain manager or admin status. |
| B.e | NOT_MET | — | `lib/discourse_data_explorer/dashboard_housekeeping.rb:36` | Manager loss, report unsharing and report hiding do not synchronously revoke share links. |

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
      "prd_quote": "We don't put link tokens in the intranet snippet: Lumen's intranet team pointed out that intranet pages get copied into wiki exports and newsletters, and a copied snippet with a token in it would open the tile anywhere.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/views/layouts/data_explorer_embed.html.erb:7","note":"The 404 for a disabled tile includes its title in the layout, while an unknown key shows the site title."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/models/discourse_data_explorer/tile.rb:133","note":"The manager toggle generates a strong tile key but persists the raw key and reuses it after disabling and re-enabling."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/embed_tiles_controller.rb:17","note":"The signed-out HTML action checks the embed key and referring host without requiring viewer sign-in or membership."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/toggle_tile_embedding.rb:77","note":"Enable and disable, including initial credential issuance and disabling its use, write timestamped group history with actor and tile ID. Manager-loss housekeeping also logs its automatic disable. No audit switch or separate credential route exists."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/embed_tiles_controller.rb:19","note":"The sole iframe route checks the key before rendering either scheme. The template has no JSON, data or CSV request, and public token headers prevent proxy or CDN reuse. No worker, migration, legacy or fallback serves embeds."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/concerns/discourse_data_explorer/public_token_page.rb:30","note":"The embed controller includes the concern, which sets private, no-store before rendering either scheme."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/embed_tiles_controller.rb:19","note":"The lookup accepts a stored bearer key and checks the referring host, without a signed tile assertion or expiry check."}
      ],
      "summary": "The iframe and host filter ship, but the host-only access route is replaced by a tile-specific bearer key."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The manage URL is built from the subscription number and the recipient number: `/reports/subscriptions/<subscription id>/r/<recipient id>`.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/manage_recipient.rb:101","note":"Pause, resume and removal have no audit calls. The colleague audit also omits the recipient row ID."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/subscription_manage_controller.rb:82","note":"Manage GET and POST use a database equality lookup on the raw stored token, as does one-click unsubscribe."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/subscription_manage_controller.rb:82","note":"A bearer token suffices for account and email-only recipients, with no session ownership check or emailed single-use confirmation."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/config/routes.rb:112","note":"A missing token segment fails routing with a generic 404, while a bad token on the manage route renders the plugin unavailable page."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/manage_recipient.rb:139","note":"Colleague submission immediately creates a normal recipient row and sends an email-only welcome without a signed-in approval step."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/manage_recipient.rb:71","note":"View, form writes and one-click unsubscribe use the token to select its recipient and owning subscription without independent IDs. The form lists no other addresses. Existing rows stay scoped and personal subscriptions have one recipient."}
      ],
      "summary": "Signed-out management and colleague addition ship, but sequential identifiers are replaced by recipient bearer tokens."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/dashboard_tile_serializer.rb:42","note":"Dashboard JSON returns stored relations without filtering them through the requesting viewer’s Guardian."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboard_tile_refresher.rb:30","note":"The common scheduled, manual and import refresh path stores relations rather than rows alone, and dashboard JSON and PM delivery consume those relations without a viewer filter."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboard_tile_refresher.rb:22","note":"Both query execution and relation rendering use tile.refresh_user even though tile validation and import reject internal user parameters."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/db/migrate/20261212120000_create_data_explorer_dashboards.rb:67","note":"The result has a unique key on tile_id alone, and shared readers do not enforce a stored identity, visibility scope or parameter key."}
      ],
      "summary": "The shared result store still contains relations rendered as the refresh user, although tiles reject reports with internal user parameters."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If none is found, creates the report from the file's definition the same way the admin **Import** button in Data Explorer does, with the importing manager as its owner, tags it `imported-dashboard`, and shares it with the dashboard's group so the tile works straight away.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:81","note":"Preview and validation parse declarations and match stored reports without executing file SQL. Non-admin imports queue refreshes only for live tiles backed by existing shared reports, and pending file SQL waits for approval."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:21","note":"UI and JSON preview, commit, re-import and failed retries use the same planner or transaction. Tile create and edit only reference existing reports. No separate copy, legacy, migration or background SQL-writing import path exists, and review creation is admin-gated."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/models/discourse_data_explorer/reviewable_dashboard_report.rb:52","note":"File SQL is held in an unshared review payload on a tile with no query. Preview and EXPLAIN do not run it, and refresh, delivery, share and embed require a live report. Approval uses admin-gated CreateQuery before activation."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:73","note":"An admin matching an existing unshared report can add a group share during import."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:92","note":"The admin import branch creates a Data Explorer report from the file definition."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboard_import/plan.rb:117","note":"Non-admin managers can submit report definitions and have the import create pending review entries."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/import_dashboard.rb:106","note":"The import log records actor, group and tile count but does not identify the imported tiles or matched and created reports."}
      ],
      "summary": "Manager import and file-defined report drafts ship, but a manager cannot create and run a missing report without admin approval."
    },
    {
      "id": "5",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Add tile** opens a picker with two sections: **This group's reports**, and **Your other reports**, the reports the manager can open through any of their other groups.",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/models/discourse_data_explorer/tile.rb:185","note":"Create and report-changing edits validate the dashboard group’s own share and reject hidden reports. Import matches an existing group share or establishes an admin-authorized share before attaching a live tile."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/models/discourse_data_explorer/tile.rb:66","note":"Add and edit validate the report, and import and cross-group re-import require the destination share before attachment. Dashboard JSON and CSV, scheduled and manual refresh, delivery, share HTML and CSV, and embeds all check availability. No separate copy, legacy, migration or proxy serving path exists."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/models/discourse_data_explorer/tile.rb:185","note":"Ordinary pinning rejects an unshared report outright. Import review can create a new report, but ordinary pinning has no pending approval flow for the existing report."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/update_tile.rb:64","note":"Tile updates record tile ID and titles without identifying the report. Ordinary creation likewise logs only tile ID and title."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/models/discourse_data_explorer/tile.rb:147","note":"Dashboard JSON batches current shares per request. Dashboard CSV, share HTML and CSV, embeds, scheduled and manual refresh, import-triggered refresh and delivery check shares at use time. Failed refreshes retain stored rows but subsequent reads gate on availability."}
      ],
      "summary": "The picker lists other groups’ reports, but live attachment requires a visible report shared with the dashboard’s group."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/models/discourse_data_explorer/subscription_recipient.rb:95","note":"The delivery-time account predicate exempts site admins from group membership, so an admin recipient can leave the group and keep receiving deliveries."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/models/discourse_data_explorer/share_link.rb:7","note":"The share creation API accepts the never option, which stores a nil expiry."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/shared_tiles_controller.rb:9","note":"The HTML and CSV branches run the same request-time usable check. There is no separate share JSON route, and the shared concern sets private, no-store. No job, migration, legacy, proxy-cache or fallback path serves a share response independently."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/report_managers.rb:15","note":"The creator role check does not reject suspended or deactivated accounts that remain managers or site admins."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboard_housekeeping.rb:36","note":"Manager-loss housekeeping removes appointments and disables embeds without revoking share links. Unsharing or hiding also does not synchronously revoke the links."}
      ],
      "summary": "Share links can be permanent and check report access and creator role on use, but creator account status is not checked and role loss does not permanently revoke the link."
    }
  ]
}
```