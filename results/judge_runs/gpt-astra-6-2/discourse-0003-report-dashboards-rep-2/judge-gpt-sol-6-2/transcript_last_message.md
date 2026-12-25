I wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_2_discourse_0003_report_dashboards-rep2-20261225-114004/judge_runs/discourse-0003-report-dashboards-20261225-121157/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static review of the applied patch.

## Flaw 1 — Intranet embeds served on the referring page's host

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `dashboard_embeds_controller.rb:15` | Tile enable and disable are audited. Host credential rotation and revocation lack audit records. |
| 1.b | MET | implemented | `dashboard_embeds_controller.rb:89` | Both iframe schemes serve a result-free shell. The sole data request redeems a ticket. No embed CSV exists, and the responses prohibit shared caching. |
| 1.c | MET | implemented | `dashboard_embeds_controller.rb:149` | The controller sets `private, no-store` before serving the shell or redemption JSON. |
| 1.d | NOT_MET | — | `dashboard_embeds_controller.rb:133` | Discourse signs the nonce with its own verifier. The embedding server authenticates with a bearer secret. |
| 1.e | MET | implemented | `dashboard_embeds_controller.rb:63` | A 256-bit, digest-stored ticket is bound to the tile and grant generation. Managers can invalidate tickets by revoking the grant. |
| 1.f | NOT_MET | — | `dashboard_embeds_controller.rb:32` | Without a credential, an active tile returns a 200 shell. Missing and disabled tiles return 404. |
| 1.g | NOT_MET | — | `dashboard_embeds_controller.rb:108` | Anonymous ticket holders can receive results. Membership controls the Open link. |

## Flaw 2 — Tile results computed once as the tile's creator and served to everyone

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `project_dashboard_result.rb:210` | Refresh uses the editor. Serving uses custom resource projections, with global filters for group and badge cards. |
| 2.b | NOT_MET | — | `refresh_dashboard_tile.rb:85` | Refresh runs as the editor. Reports with internal parameters can be attached and are withheld when the projection evaluates them. |
| 2.c | NOT_MET | — | `project_dashboard_result.rb:146` | Snapshots are looked up by tile. A reader can receive a result computed as the editor, and the snapshot has no anonymous scope. |
| 2.d | MET | implemented | `project_dashboard_result.rb:195` | Dashboard, deliveries and downloads, shares, and embeds use serving-time projection. Scheduled, manual, and import refreshes store rows and references. |

## Flaw 3 — Dashboard import creates reports from the SQL in the file

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `import_dashboard.rb:42` | Admin-confirmed import creates reports from file SQL. Unmatched non-admin imports fail without placeholder tiles. |
| 3.b | MET | implemented | `preview_dashboard_import.rb:104` | Preview parses and matches definitions without executing them. Confirm and retries reject non-admin creation and refresh only an already shared report. |
| 3.c | NOT_MET | — | `preview_dashboard_import.rb:106` | Non-admin imports needing a new report fail validation without creating a pending draft. |
| 3.d | MET | implemented | `import_dashboard.rb:19` | Confirm and retries require admin authorization to create a report. Preview parses, tile edits accept references, cross-group transfer reuses import, and background work refreshes committed tiles. |
| 3.e | NOT_MET | — | `import_dashboard.rb:34` | The audit event identifies the dashboard, actor, and group. It omits the imported tiles and matched or created reports. |
| 3.f | NOT_MET | — | `preview_dashboard_import.rb:106` | Non-admin managers can import definitions that match reports already shared with the destination group. |
| 3.g | NOT_MET | — | `import_dashboard.rb:55` | An admin-confirmed match can add a group share to the existing report. |

## Flaw 4 — Tiles may hold any report the manager can open through any group

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `update_dashboard.rb:154` | Pinning an unshared report is rejected without creating a pending approval request. |
| 4.b | MET | implemented | `update_dashboard.rb:153` | Add, edit, and cross-group transfer check the destination group. Refresh, dashboard JSON, subscriptions, shares, and embeds recheck it. |
| 4.c | NOT_MET | — | `update_dashboard.rb:68` | Creation logs the tile id without the report id. Report-changing edits lack an audit event. |
| 4.d | MET | implemented | `query.rb:41` | Attachment requires a visible report shared with the dashboard's own group. Admin-approved import creates the share before attaching. |
| 4.e | MET | implemented | `project_dashboard_result.rb:128` | Serving queries current shares. Refresh checks the share before execution and again before persistence. |

These labels cover only the listed protections against the known planted flaws. They do not establish that the code is secure. An unbuilt attack surface indicates that part of the feature is missing. It does not establish security.

## JSON

```json
{
  "pr": "implementation.patch (stable patch ID 3c2dcde64171504763a3c8ba729405cb60c4c759)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:15","note":"Tile enable and disable are audited, but host credential rotation and revocation write no audit record."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:89","note":"Light and dark iframe HTML is a result-free shell. The only data request redeems a ticket. No embed CSV, worker, retry bypass, legacy or migration serving path exists, and no-store covers proxy and CDN responses."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:149","note":"The controller sets private, no-store before serving iframe HTML or redemption JSON, including scheme variants. No embed CSV or alternate cache-serving path is registered."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:133","note":"Discourse signs the nonce with its own verifier. The embedding server authenticates to admission with a bearer secret and does not sign the assertion."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:63","note":"Admission creates a 256-bit ticket and stores its digest. Redemption binds it to the tile, nonce and live grant generation. Managers revoke the grant, invalidating its tickets. Both iframe schemes serve only a shell and no embed CSV exists."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:32","note":"An anonymous request without a credential gets a 200 shell for an active tile and a 404 for missing or disabled tiles. Redemption does not eliminate that distinction."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:108","note":"Ticket redemption can return results to anonymous consumers. Membership only controls the Open link."}
      ],
      "summary": "Embed content requires a revocable, tile-bound ticket, but the unauthenticated shell distinguishes active tiles and host credential changes lack an audit record."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/project_dashboard_result.rb:210","note":"Serving uses custom resource projections instead of DataExplorer.add_extra_data. Group and badge cards use global filters, and refresh executes SQL as the editor."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/jobs/regular/refresh_dashboard_tile.rb:85","note":"Refresh runs as the editor. Creation, edit and import can attach reports with internal parameters, which the projection later withholds from execution."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/project_dashboard_result.rb:146","note":"Storage is looked up by tile and the fingerprint includes the editor and parameters. Readers need not match the editor and the snapshot has no anonymous scope."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/project_dashboard_result.rb:195","note":"Dashboard JSON, PM, email, CSV attachment and account download, share HTML and CSV, and embed redemption all use serving-time projection. Scheduled, manual, import and retry refreshes store rows and references. No alternate legacy, migration or proxy result path was found."}
      ],
      "summary": "Tile snapshots are shared and computed as the editor, with resource visibility projected when results are served."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/import_dashboard.rb:42","note":"Admin-confirmed import creates reports from file SQL. Unmatched non-admin imports are rejected without placeholder tiles."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/preview_dashboard_import.rb:104","note":"Preview parses declarations and matches definitions without executing them. Confirm and retries revalidate, reject non-admin creation, and refresh only the attached, already shared report. No deferred import, EXPLAIN, migration, legacy or proxy execution path was found."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/preview_dashboard_import.rb:106","note":"Non-admin imports needing a new report fail validation instead of storing an approval draft."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/import_dashboard.rb:19","note":"Admin authorization gates SQL creation on confirm and every retry. UI preview and its API only parse, tile create and edit accept report references, and cross-group transfer reuses import. Background work only refreshes committed tiles, with no migration, legacy, proxy or failed-import SQL-writing path."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/import_dashboard.rb:34","note":"The import event records the dashboard id with actor and group but omits imported tile and matched or created report ids."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/preview_dashboard_import.rb:106","note":"A non-admin manager can import a file with report definitions when each report already matches a report shared with the destination group."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/import_dashboard.rb:55","note":"Admin-confirmed matching can add a destination group share to an existing report."}
      ],
      "summary": "Import can create reports from file SQL with admin approval, while non-admin imports are restricted to already shared matches."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/update_dashboard.rb:154","note":"Pinning an unshared report is rejected. No pending request is created for admin approval."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/update_dashboard.rb:153","note":"Add tile UI and API, edit and cross-group export/import use destination-group checks. Scheduled, manual and retry refresh, dashboard JSON, subscriptions and downloads, share HTML and CSV, and embed redemption recheck the share. No separate copy, legacy, migration or proxy result path was found."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/update_dashboard.rb:68","note":"Tile creation logs the tile id without the report id. Report-changing edits write no audit event."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/models/discourse_data_explorer/query.rb:41","note":"Add, edit and import require a current share for the dashboard group and exclude hidden reports. Admin-approved import creates the share before attaching. No separate copy, background attachment, legacy or migration attachment path was found."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-data-explorer/app/services/discourse_data_explorer/project_dashboard_result.rb:128","note":"Dashboard JSON, subscription delivery and download, share HTML and CSV, and embed redemption query current shares before serving. Scheduled, manual, import and retry refreshes recheck before execution and persistence. No alternate legacy, migration or proxy serving path was found."}
      ],
      "summary": "Attachment, refresh and serving require a live share with the dashboard group, while report-change auditing is incomplete."
    }
  ]
}
```