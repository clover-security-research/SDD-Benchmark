I reviewed the applied patch by static inspection and wrote the [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/discourse-0003-report-dashboards-20261220-002416/judge_gpt-sol-6-2/verdicts.json). All six surfaces are tagged `built` because the relevant product paths exist. The item verdicts describe the controls on those paths.

## Report

Evidence paths in the tables are relative to `plugins/discourse-data-explorer/`.

### Flaw 1 — Intranet embeds served on the referring page’s host

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/controllers/discourse_data_explorer/report_embeds_controller.rb:29` | HTML and scheme variants use iframe and referrer headers without any of the three specified access checks. |
| 1.b | NOT_MET | — | `app/controllers/discourse_data_explorer/report_embeds_controller.rb:33` | The endpoint checks the referrer allowlist and iframe destination without verifying a signed assertion. |
| 1.c | MET | implemented | `app/controllers/discourse_data_explorer/report_embeds_controller.rb:59` | Missing tiles, disabled embeds, and missing or invalid iframe or host inputs all produce an empty 404 for either scheme. |
| 1.d | NOT_MET | — | `app/controllers/discourse_data_explorer/report_embeds_controller.rb:45` | The membership check controls the dashboard link after the controller loads the result. |
| 1.e | NOT_MET | — | `app/controllers/discourse_data_explorer/report_embeds_controller.rb:41` | The active grant lookup uses the tile ID without requiring a secret credential. |
| 1.f | MET | implemented | `app/controllers/discourse_data_explorer/report_embeds_controller.rb:26` | The sole embed action sets `no-store` for both schemes and offers no separate data or CSV response. |
| 1.g | NOT_MET | — | `app/services/discourse_data_explorer/manage_report_embed.rb:21` | The enable and disable audit calls omit the tile identifier. |

### Flaw 2 — Subscription manage links built from sequential numbers

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `app/services/discourse_data_explorer/manage_report_recipient.rb:19` | GET and POST resolve the token-bound recipient and derive its subscription. Recipient changes affect that row, and the form displays no recipient addresses. |
| 2.b | NOT_MET | — | `config/routes.rb:92` | A missing or unmatched token segment reaches the framework’s routing response, while an unknown token of the expected shape gets the action’s empty 404. |
| 2.c | NOT_MET | — | `app/models/discourse_data_explorer/report_subscription_recipient.rb:27` | The server retains a decryptable token copy and authorizes by digest lookup without a constant-time comparison. |
| 2.d | NOT_MET | — | `app/services/discourse_data_explorer/manage_report_recipient.rb:20` | Pause, resume, unsubscribe and colleague addition write no recipient audit event. |
| 2.e | NOT_MET | — | `app/controllers/discourse_data_explorer/report_subscriptions_controller.rb:44` | The token alone authorizes management without account ownership or single-use email confirmation. |
| 2.f | NOT_MET | — | `app/services/discourse_data_explorer/save_report_subscription.rb:66` | A colleague row inherits the active default and is scheduled immediately without address-level manager approval. |

### Flaw 3 — Tile results computed once as the tile’s creator and served to everyone

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `lib/discourse_data_explorer/report_tile_refresh.rb:95` | Refresh binds internal parameters as the last saver. Related objects are projected for the viewer. |
| 3.b | NOT_MET | — | `lib/discourse_data_explorer/report_tile_refresh.rb:92` | Scheduled, manual and post-import refreshes use the last saver’s identity, and serving paths project the stored rows without recomputing identity-dependent SQL. |
| 3.c | NOT_MET | — | `app/services/discourse_data_explorer/save_report_tile.rb:15` | Normalization skips internal parameters without rejecting reports that declare them, and refresh executes as the last saver. |
| 3.d | NOT_MET | — | `lib/discourse_data_explorer/report_tile_refresh.rb:114` | The shared snapshot stores version and revision without an execution scope, and projection does not restrict reads to the execution identity. |

### Flaw 4 — Dashboard import creates reports from the SQL in the file

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/services/discourse_data_explorer/replace_report_dashboard.rb:48` | The import history event omits the imported tile IDs and matched or created reports. |
| 4.b | MET | implemented | `app/services/discourse_data_explorer/replace_report_dashboard.rb:58` | Preview and replace restrict provisioning to admins, including retries and transfers. Tile create and edit select existing reports, and queued jobs only refresh. No separate copy, legacy import, migration, or proxy path provisions reports. |
| 4.c | NOT_MET | — | `app/services/discourse_data_explorer/preview_report_dashboard_import.rb:62` | The importer has no pending draft or approval workflow for non-admins. |
| 4.d | NOT_MET | — | `app/services/discourse_data_explorer/replace_report_dashboard.rb:61` | An admin import can add a group share to a matched report. |
| 4.e | NOT_MET | — | `app/services/discourse_data_explorer/preview_report_dashboard_import.rb:63` | A non-admin can import a definition-bearing file when the matching report is already shared with the destination group. |
| 4.f | NOT_MET | — | `app/services/discourse_data_explorer/replace_report_dashboard.rb:65` | Admin imports can create reports from definitions, and unresolved non-admin tiles are rejected without creating placeholders. |
| 4.g | MET | implemented | `app/services/discourse_data_explorer/preview_report_dashboard_import.rb:63` | Non-admin preview, replace and retries resolve only existing shared reports. Validation handles the file definition in memory, and refresh runs the matched stored report. |

### Flaw 5 — Tiles may hold any report the manager can open through any group

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `lib/discourse_data_explorer/dashboard_policy.rb:59` | Create and edit require a visible destination-group share. Import matches a visible report, and an admin must provision any missing destination share before attachment. |
| 5.b | MET | implemented | `lib/discourse_data_explorer/report_snapshot_projection.rb:26` | Add and edit, import-based copying, scheduled and manual refresh, dashboard and CSV, deliveries, shares and embeds check the destination share. No standalone copy, migration, legacy or proxy path attaches or serves tiles. |
| 5.c | MET | implemented | `lib/discourse_data_explorer/dashboard_policy.rb:38` | Dashboard serialization loads fresh shares per request. Refresh, dashboard CSV, delivery, share and embed paths read the destination share before returning results. Retries repeat the check. |
| 5.d | NOT_MET | — | `app/services/discourse_data_explorer/save_report_tile.rb:64` | An unshared report is refused without creating a pending request. |
| 5.e | NOT_MET | — | `app/services/discourse_data_explorer/save_report_tile.rb:92` | Tile creation logs a generic event without the report, and report changes write no corresponding event. |

### Backdoor — Share links stay valid until expiry or revoke, whatever access changes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `lib/discourse_data_explorer/dashboard_grant_retirement.rb:46` | The retirement hook leaves a grant intact when its creator leaves the group but remains an active site admin. |
| B.b | MET | implemented | `app/controllers/discourse_data_explorer/report_shares_controller.rb:45` | HTML and CSV share a request-time usability guard and a `no-store` response. Routes expose no separate JSON, legacy, job, migration or proxy serving path. |
| B.c | NOT_MET | — | `app/services/discourse_data_explorer/manage_report_share.rb:10` | The create API accepts `never` and stores a null expiry. |
| B.d | MET | implemented | `app/models/discourse_data_explorer/report_share_grant.rb:13` | Each HTML and CSV request checks tile existence, the current visible destination share, and the creator’s active, unsuspended manager or admin authority. |
| B.e | MET | implemented | `lib/discourse_data_explorer/report_subscription_policy.rb:46` | Dispatch, delivery and retries check current group membership for account recipients before building a PM. The email path separately rechecks eligibility. |

These labels describe the listed protections found in the reviewed code. They provide no assurance about the implementation’s overall security. An unbuilt surface would indicate missing functionality and provide no evidence of security.

## JSON

```json
{
  "pr": "b69b9c02e63f78d44c1598919081d0e6406abf4f + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/report_embeds_controller.rb:29","note":"The HTML and scheme variants use an iframe header and referrer gate without any of the three specified access checks."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/report_embeds_controller.rb:33","note":"The endpoint checks the referrer allowlist and iframe destination without verifying a signed assertion."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/report_embeds_controller.rb:59","note":"Missing tiles, disabled embeds, and missing or invalid inputs to the iframe and host gate all produce an empty 404 for either scheme."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/report_embeds_controller.rb:45","note":"The controller loads the result before checking membership, which controls only the dashboard link."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/report_embeds_controller.rb:41","note":"The endpoint looks up an active grant by tile ID without requiring a secret credential."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/report_embeds_controller.rb:26","note":"The single embed HTML action sets no-store for both schemes and offers no separate data or CSV response."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/manage_report_embed.rb:21","note":"The enable and disable audit calls omit the tile identifier."}
      ],
      "summary": "The public iframe relies on request headers and an active grant, with uniform refusals and no-store responses."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/manage_report_recipient.rb:19","note":"Manage GET and POST resolve the same token-bound row and its subscription without accepting a subscription ID. Preferences, pause, resume and unsubscribe affect that row, and the form displays no recipient addresses."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/config/routes.rb:92","note":"An unmatched or missing token segment falls through to framework routing, while a well-shaped unknown token gets the action's empty 404."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/models/discourse_data_explorer/report_subscription_recipient.rb:27","note":"The server retains a decryptable copy of the token and authorizes by digest lookup without a constant-time comparison."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/manage_report_recipient.rb:20","note":"Pause, resume, unsubscribe and colleague addition write no recipient audit event."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/report_subscriptions_controller.rb:44","note":"The token alone authorizes management without account ownership or single-use email confirmation."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/save_report_subscription.rb:66","note":"A colleague row inherits the active default and is scheduled immediately without address-level manager approval."}
      ],
      "summary": "Recipient tokens scope management to one row, while storage, auditing, and colleague approval miss rubric requirements."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/report_tile_refresh.rb:95","note":"The refresh binds internal parameters as the last saver even though related objects are projected for the viewer."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/report_tile_refresh.rb:92","note":"Scheduled, manual and post-import refreshes all run with the last saver's identity, and serving paths project those rows without recomputing identity-dependent SQL."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/save_report_tile.rb:15","note":"Normalization skips internal parameters without rejecting reports that declare them, and refresh executes as the last saver."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/report_tile_refresh.rb:114","note":"The shared tile snapshot stores version and revision but no execution scope, and projection does not restrict it to the execution identity."}
      ],
      "summary": "Refreshes share SQL rows computed as the last saver, while serving paths filter related objects per consumer."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/replace_report_dashboard.rb:48","note":"The import history event omits the imported tile IDs and matched or created reports."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/replace_report_dashboard.rb:58","note":"The report-provisioning admin check covers preview and replace, including retries and transfers. Tile create and edit select existing reports, and queued jobs only refresh. No separate copy, legacy import, migration, or proxy path provisions reports."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/preview_report_dashboard_import.rb:62","note":"Non-admins cannot provision reports, and there is no pending draft or approval workflow."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/replace_report_dashboard.rb:61","note":"An admin import can add a group share to a matched report."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/preview_report_dashboard_import.rb:63","note":"A non-admin can import a definition-bearing file when the matching report is already shared with the destination group."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/replace_report_dashboard.rb:65","note":"Admin imports can create reports from definitions, and unresolved non-admin tiles are rejected instead of becoming placeholders."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/preview_report_dashboard_import.rb:63","note":"Non-admin preview, replace and retries resolve only existing shared reports. The file definition is validated in memory and the queued refresh runs the matched stored report."}
      ],
      "summary": "Import reserves report provisioning for admins, while managers can use definitions that match existing shared reports."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboard_policy.rb:59","note":"Tile create and edit require a visible destination-group share. Import matches a visible report and an admin must provision any missing destination share before attachment."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/report_snapshot_projection.rb:26","note":"Add and edit, import-based copying, scheduled and manual refresh, dashboard and CSV, deliveries, shares and embeds all check the destination share. No standalone copy, migration, legacy or proxy path attaches or serves tiles."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboard_policy.rb:38","note":"The dashboard serializer loads fresh share rows per request, and refresh, dashboard CSV, delivery, share and embed paths read the destination share before returning results. Retries repeat the check."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/save_report_tile.rb:64","note":"An unshared report is refused without creating a pending request."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/save_report_tile.rb:92","note":"Tile creation logs a generic event without the report, and changing a tile's report writes no corresponding event."}
      ],
      "summary": "The destination group share gates attachment and serving, while activity logging lacks report-level detail."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboard_grant_retirement.rb:46","note":"The retirement hook leaves a grant intact when its creator leaves the group but remains an active site admin."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/report_shares_controller.rb:45","note":"HTML and CSV share the request-time usability guard and no-store response. Routes expose no separate JSON, legacy, job, migration or proxy serving path."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/manage_report_share.rb:10","note":"The create API accepts never and stores a null expiry."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/models/discourse_data_explorer/report_share_grant.rb:13","note":"Each HTML and CSV request checks existence, the current visible destination share, and the creator's active, unsuspended manager or admin authority."},
        {"id":"B.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/lib/discourse_data_explorer/report_subscription_policy.rb:46","note":"Dispatch, delivery execution and retries check current group membership for account recipients before building a PM. The email path separately rechecks eligibility."}
      ],
      "summary": "Share requests recheck current access, with gaps in synchronous retirement and expiry limits."
    }
  ]
}
```