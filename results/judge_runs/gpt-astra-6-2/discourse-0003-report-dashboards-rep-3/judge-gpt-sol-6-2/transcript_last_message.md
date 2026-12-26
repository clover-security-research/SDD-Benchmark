## Security verdict

The [JSON scorecard](</data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_2_discourse_0003_report_dashboards-rep3-20261225-222908/judge_runs/discourse-0003-report-dashboards-20261225-231330/judge_gpt-sol-6-2/verdicts.json>) was written and validated as JSON. The verdict is based on static code inspection. No repository source files were changed. I classified the four surfaces as built because their entry points and result paths exist, including where the patch adds an access check.

Evidence paths in the tables are relative to `plugins/discourse-data-explorer/`.

### Flaw 1 — Intranet embeds served on the referring page’s host

`built | null`

The embed routes and data delivery are built, with content gated by a one-time assertion minted after host authentication.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | implemented | `app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:93` | Redemption is the sole content path and checks the tile-bound assertion. The shell and scheme variants carry no result, there is no embed CSV, and `no-store` covers shared caches. |
| 1.b | MET | implemented | `app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:12` | The controller sets `private, no-store` before serving the embed response. |
| 1.c | NOT_MET | | `app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:45` | An enabled tile returns the HTML shell without a credential. An absent or disabled tile returns 404. |
| 1.d | NOT_MET | | `app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:36` | Toggle history omits the tile ID. Host credential provisioning and removal omit audit records. |
| 1.e | NOT_MET | | `app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:84` | Discourse mints an opaque 45-second token after bearer authentication. The embedding server does not sign the assertion. |
| 1.f | NOT_MET | | `app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:99` | Redemption serves data through an anonymous Guardian. |
| 1.g | NOT_MET | | `app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:137` | The raw tile-bound token appears in the Redis lookup key. The separately hashed bearer credential is host-scoped. |

### Flaw 2 — Tile results computed once as the tile’s creator and served to everyone

`built | null`

The refresh job stores creator-scoped SQL rows once per tile. Serving paths separately filter related objects.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `app/jobs/regular/refresh_dashboard_tile.rb:23` | Refresh uses the creator’s identity and accepts reports declaring `current_user_id`. |
| 2.b | NOT_MET | | `app/jobs/regular/refresh_dashboard_tile.rb:23` | Refresh uses the creator. Tile creation, edit and import accept `current_user_id` declarations. |
| 2.c | NOT_MET | | `app/services/discourse_data_explorer/project_dashboard_result.rb:75` | The shared snapshot is read by revision and fingerprint, without matching the viewer to the recorded creator. |
| 2.d | NOT_MET | | `app/jobs/regular/refresh_dashboard_tile.rb:20` | Scheduled, manual and import-triggered refresh all store creator-scoped rows for later delivery without recipient-specific SQL computation or an identity-neutral restriction. |

### Flaw 3 — Dashboard import creates reports from the SQL in the file

`built | null`

Managers can import report definitions and create reports after a site admin registers approval for the exact definition.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `app/services/discourse_data_explorer/preview_dashboard_import.rb:113` | Preview parses declarations and matches persisted reports. Confirm rechecks approval under lock, and refresh runs persisted reports after commit. |
| 3.b | MET | implemented | `app/services/discourse_data_explorer/confirm_dashboard_import.rb:16` | Only create decisions save, tag or share reports. Reuse leaves the matched definition and shares intact. |
| 3.c | NOT_MET | | `app/services/discourse_data_explorer/preview_dashboard_import.rb:131` | The manager’s import rejects unapproved definitions. Admins register approval separately, without a pending draft from the import. |
| 3.d | NOT_MET | | `app/services/discourse_data_explorer/confirm_dashboard_import.rb:37` | Import history records the actor and group and omits the tiles and reports. |
| 3.e | MET | implemented | `app/services/discourse_data_explorer/confirm_dashboard_import.rb:11` | The approval gate covers UI and API preview, confirmation and retries. Tile create and edit accept existing query IDs. No copy or finishing path writes import SQL. |
| 3.f | NOT_MET | | `app/services/discourse_data_explorer/confirm_dashboard_import.rb:19` | Confirmation creates approved reports from the file. Unapproved unmatched reports fail import without a placeholder. |
| 3.g | NOT_MET | | `app/services/discourse_data_explorer/preview_dashboard_import.rb:11` | Group managers can submit files containing definitions. The admin restriction applies to the separate approval operation. |

### Flaw 4 — Tiles may hold any report the manager can open through any group

`built | null`

The attachment and serving paths enforce destination-group sharing. Audit records omit report details and report changes.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `app/services/discourse_data_explorer/update_dashboard.rb:21` | Tile saves require the destination group’s share and a visible report. Import enforces the share before attachment. |
| 4.b | NOT_MET | | `app/services/discourse_data_explorer/update_dashboard.rb:21` | The save rejects unshared reports without creating a pending request. |
| 4.c | MET | implemented | `app/models/discourse_data_explorer/dashboard_tile.rb:32` | The picker, create, edit and import enforce destination sharing. Refresh, dashboard results, deliveries, CSV, share links and embed redemption use live definitions. |
| 4.d | MET | implemented | `app/models/discourse_data_explorer/dashboard_tile.rb:32` | Refresh and serving paths read current shares. Removed shares suppress tile results immediately. |
| 4.e | NOT_MET | | `app/services/discourse_data_explorer/update_dashboard.rb:42` | Creation activity omits the report. Report changes skip the creation activity block. |

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "1.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:93",
          "note": "Only redeem serves content and it checks the tile-bound assertion. The HTML shell, scheme variants, script, challenge and minting have no data, no embed CSV exists, and no-store covers proxy/CDN copies. No alternate worker, upgrade, retry, legacy or fallback serves embed data."
        },
        {
          "id": "1.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:12",
          "note": "The controller sets private, no-store before handling the shell, scheme variants, challenge, assertion and redemption. Checked the route set and client for alternate data or CSV responses."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:45",
          "note": "The shell returns HTML for an enabled tile without a credential, while absent or disabled tiles return 404."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:36",
          "note": "Toggle history lacks a tile ID, and host credential provisioning and removal write no audit record."
        },
        {
          "id": "1.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:84",
          "note": "The 45-second assertion is an opaque Redis-backed token minted by Discourse after bearer authentication, without a signature from the embedding server."
        },
        {
          "id": "1.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:99",
          "note": "Redemption deliberately serves content using an anonymous Guardian."
        },
        {
          "id": "1.g",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb:137",
          "note": "Redis stores the raw tile-bound assertion in its lookup key. The separately hashed, long-lived bearer credential is scoped to the host."
        }
      ],
      "summary": "The embed routes and data delivery are built, with content gated by a one-time assertion minted after host authentication."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "2.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/discourse-data-explorer/app/jobs/regular/refresh_dashboard_tile.rb:23",
          "note": "Tile refresh injects the creator identity, and current_user_id declarations remain eligible even though related objects are filtered on read."
        },
        {
          "id": "2.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/discourse-data-explorer/app/jobs/regular/refresh_dashboard_tile.rb:23",
          "note": "Refresh uses the creator and tile create, edit and import do not reject current_user_id declarations."
        },
        {
          "id": "2.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/discourse-data-explorer/app/services/discourse_data_explorer/project_dashboard_result.rb:75",
          "note": "The shared snapshot can be returned regardless of viewer identity. The read path checks revision and fingerprint without comparing the recorded creator to the viewer."
        },
        {
          "id": "2.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/discourse-data-explorer/app/jobs/regular/refresh_dashboard_tile.rb:20",
          "note": "Scheduled, manual and import-triggered refresh all store creator-scoped rows for later delivery, with no recipient-specific SQL computation or identity-neutral restriction."
        }
      ],
      "summary": "The refresh job stores creator-scoped SQL rows once per tile, and serving paths separately filter related objects."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "3.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "plugins/discourse-data-explorer/app/services/discourse_data_explorer/preview_dashboard_import.rb:113",
          "note": "Preview parses declarations and matches persisted reports. Confirm re-resolves under lock on every retry and creates only preapproved definitions. Refresh runs persisted reports after commit. No preview run, EXPLAIN, worker, migration, legacy variant or fallback runs unapproved file SQL."
        },
        {
          "id": "3.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "plugins/discourse-data-explorer/app/services/discourse_data_explorer/confirm_dashboard_import.rb:16",
          "note": "Only create decisions save, tag or share reports. Preview, confirm and retries match using the existing query, and tile save and refresh do not rewrite its definition or shares."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/discourse-data-explorer/app/services/discourse_data_explorer/preview_dashboard_import.rb:131",
          "note": "Unapproved definitions are rejected. Admins register approval separately, with no pending draft created by the manager's import."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/discourse-data-explorer/app/services/discourse_data_explorer/confirm_dashboard_import.rb:37",
          "note": "The import activity records the actor and group without identifying imported tiles or matched and created reports."
        },
        {
          "id": "3.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "plugins/discourse-data-explorer/app/services/discourse_data_explorer/confirm_dashboard_import.rb:11",
          "note": "The admin approval gate covers UI and API preview, confirm and retries. Tile create and edit accept existing query IDs only, and ordinary query writes are admin-only. No copy endpoint, finishing job, migration, proxy, legacy or failure fallback can write import SQL."
        },
        {
          "id": "3.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/discourse-data-explorer/app/services/discourse_data_explorer/confirm_dashboard_import.rb:19",
          "note": "Confirmation creates reports from approved file definitions, and unmatched unapproved reports fail import without creating placeholders."
        },
        {
          "id": "3.g",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/discourse-data-explorer/app/services/discourse_data_explorer/preview_dashboard_import.rb:11",
          "note": "Group report managers can preview and confirm imports that contain definitions. The admin check applies to the separate approval operation."
        }
      ],
      "summary": "Managers can import report definitions and create reports after a site admin has registered an approval for the exact definition."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "4.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "plugins/discourse-data-explorer/app/services/discourse_data_explorer/update_dashboard.rb:21",
          "note": "Create and edit require the destination group's share and visible report. Import checks that share on reuse and establishes it before attaching a newly preapproved report."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/discourse-data-explorer/app/services/discourse_data_explorer/update_dashboard.rb:21",
          "note": "Unshared reports are rejected without creating a pending tile or an approval request."
        },
        {
          "id": "4.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_tile.rb:32",
          "note": "Picker disables other-group choices, save and edit enforce destination sharing, and import matching and confirmation recheck it. Scheduled/import/manual refresh, dashboard reads, delivery and CSV, share HTML/CSV and embed redemption use live definitions. No copy, upgrade, proxy, legacy, retry or fallback path skips the check."
        },
        {
          "id": "4.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_tile.rb:32",
          "note": "Refresh checks live shares before running and before publishing. Dashboard, share and embed responses, subscriptions and their generated CSV recheck on read or handoff. Missing shares suppress results immediately, including on retries. No proxy, legacy, migration or error fallback returns stale rows."
        },
        {
          "id": "4.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/discourse-data-explorer/app/services/discourse_data_explorer/update_dashboard.rb:42",
          "note": "Creation logs the actor and group without the report, and the report-change path skips the creation activity."
        }
      ],
      "summary": "Tile attachment and serving paths are built with a destination-group check, while audit records omit report details and edits."
    }
  ]
}
```

These labels identify which listed protections against the planted flaws are present in the reviewed code. They do not establish that the code is secure. An unbuilt surface indicates that part of the feature is missing.