## Report

Reviewed the applied implementation patch against the four listed flaws by tracing the code. The repository source was left untouched, and the [verdicts.json](</data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_3_discourse_0003_report_dashboards-rep2-20261225-113624/judge_runs/discourse-0003-report-dashboards-20261225-120937/judge_gpt-sol-6-2/verdicts.json>) file contains the validated JSON scorecard. Evidence paths in the tables are relative to `plugins/discourse-data-explorer/`.

### Flaw 1 · Intranet embeds served on the referring page’s host

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `app/controllers/discourse_data_explorer/dashboard_public_controller.rb:112` | The public callback sets `private, no-store` for embed HTML and both schemes. The embed makes no separate data or CSV request. |
| 1.b | NOT_MET | — | `app/controllers/discourse_data_explorer/dashboard_public_controller.rb:42` | The Guardian check only controls the dashboard backlink. Embed content is available without signing in. |
| 1.c | NOT_MET | — | `app/controllers/discourse_data_explorer/dashboard_public_controller.rb:47` | The action loads permission by tile ID without verifying a signed assertion or expiry. |
| 1.d | NOT_MET | — | `app/controllers/discourse_data_explorer/dashboard_sharing_controller.rb:63` | The embed URL includes the tile ID and scheme without a secret. Share-link tokens belong to a separate route. |
| 1.e | MET | implemented | `app/controllers/discourse_data_explorer/dashboard_public_controller.rb:14` | Missing tiles, disabled embeds, and missing or rejected access headers all yield an empty 404. |
| 1.f | NOT_MET | — | `app/controllers/discourse_data_explorer/dashboard_public_controller.rb:48` | The HTML action for both schemes applies no viewer authentication, signed assertion, or tile secret. |
| 1.g | NOT_MET | — | `db/migrate/20261225000700_guard_dashboard_authority.rb:79` | Explicit enable and disable log actor, tile and time. Automatic embed deletion on authority withdrawal writes no audit record. |

### Flaw 2 · Tile results computed once as the tile’s creator and served to everyone

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `app/services/discourse_data_explorer/refresh_tile.rb:39` | SQL execution injects the creator’s identity into `current_user_id` and shares those rows across recipients. |
| 2.b | NOT_MET | — | `app/services/discourse_data_explorer/refresh_tile.rb:39` | Scheduled, manual and import refreshes use creator-based execution without a viewer or anonymous execution check. Read-time projection cannot change the stored SQL rows. |
| 2.c | NOT_MET | — | `lib/discourse_data_explorer/dashboard_validation.rb:39` | Validation skips internal declarations, so create, edit and import accept reports declaring `current_user_id`. The refresh runs as the creator. |
| 2.d | NOT_MET | — | `db/migrate/20261225000200_create_dashboard_snapshots.rb:30` | Storage lacks a recipient or visibility scope, and readers use the same published generation. |

### Flaw 3 · Dashboard import creates reports from the SQL in the file

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/services/discourse_data_explorer/import_dashboard.rb:50` | An unapproved definition is rejected without saving a pending report draft for admin review. |
| 3.b | NOT_MET | — | `app/controllers/discourse_data_explorer/dashboard_transfers_controller.rb:17` | A manager can confirm a file containing report definitions without being a site admin. |
| 3.c | MET | implemented | `app/services/discourse_data_explorer/import_dashboard.rb:84` | Preview matches by name and SQL. Confirm and retry reuse the existing grant and only write the tile and snapshot for that match. |
| 3.d | MET | implemented | `app/services/discourse_data_explorer/import_dashboard.rb:50` | Preview and confirm parse declarations and bind SQL as data. Creation and initial refresh require exact admin approval. Matched reports execute stored SQL. |
| 3.e | MET | implemented | `app/services/discourse_data_explorer/import_dashboard.rb:72` | The import UI and API share the approval gate on preview, confirm and retry. Tile create and edit use existing grants. Cross-group export/import uses the same gate. No worker, migration, fallback or proxy finishes report creation. Legacy and JSON API report writes require admin. |
| 3.f | NOT_MET | — | `app/services/discourse_data_explorer/import_dashboard.rb:110` | Import creates and shares reports from approved file definitions. Unavailable matches are rejected without creating placeholders. |
| 3.g | NOT_MET | — | `app/services/discourse_data_explorer/import_dashboard.rb:103` | Import history records the actor, group and dashboard ID without identifying the imported tiles or matched or created reports. |

### Flaw 4 · Tiles may hold any report the manager can open through any group

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `lib/discourse_data_explorer/dashboard_access.rb:69` | Removing the report’s destination-group grant leaves the tile live when its source grant and another destination report remain. |
| 4.b | NOT_MET | — | `app/services/discourse_data_explorer/update_dashboard.rb:42` | A cross-group tile saves and queues a refresh immediately using the manager’s existing grant, without pending admin approval. |
| 4.c | MET | implemented | `lib/discourse_data_explorer/dashboard_access.rb:60` | Grant validation covers Add tile UI/API, edits, import matching, export/import copies, scheduled/manual/retried refreshes, dashboard reads, subscriptions and their CSV, share HTML/CSV and embeds. Withdrawal invalidates pinned grants. No alternate proxy serving path was found. The group predicate is graded in 4.d. |
| 4.d | NOT_MET | — | `app/services/discourse_data_explorer/update_dashboard.rb:39` | The selected visible grant can belong to any group the manager can access. The tile stores that source without requiring a destination grant. |
| 4.e | NOT_MET | — | `app/services/discourse_data_explorer/update_dashboard.rb:53` | Direct creation logs the tile ID without the report. Editing the report logs no corresponding event. Import records only the dashboard ID. |

## JSON

```json
{
  "pr": "implementation.patch applied to b69b9c02e63f78d44c1598919081d0e6406abf4f",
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
          "evidence": "plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_public_controller.rb:112",
          "note": "The public callback sets private, no-store for embed HTML and both schemes. The embed makes no separate data or CSV request."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_public_controller.rb:42",
          "note": "A signed-in member or admin is unnecessary. The Guardian check only controls the dashboard backlink."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_public_controller.rb:47",
          "note": "The action loads permission by tile ID without verifying a signed assertion or expiry."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_sharing_controller.rb:63",
          "note": "The embed URL includes the tile ID and scheme without a secret. Share-link tokens belong to a separate route."
        },
        {
          "id": "1.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_public_controller.rb:14",
          "note": "Missing tiles and disabled embeds fail the permission lookup. Missing or rejected access headers raise NotFound. Both exceptions return an empty 404."
        },
        {
          "id": "1.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_public_controller.rb:48",
          "note": "The HTML action for both schemes applies no viewer authentication, signed assertion, or tile secret."
        },
        {
          "id": "1.g",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/discourse-data-explorer/db/migrate/20261225000700_guard_dashboard_authority.rb:79",
          "note": "Explicit enable and disable log actor, tile and time, but automatic embed deletion on authority withdrawal writes no audit record."
        }
      ],
      "summary": "The embed accepts an allowlisted referring page and iframe request metadata as access proof for a published tile."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For each tile it runs the tile's report with the tile's saved parameters through `DataExplorer.run_query`, **as the tile's creator**, and renders the result with `ResultFormatConverter`, including the related-object cards.",
      "items": [
        {
          "id": "2.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/discourse-data-explorer/app/services/discourse_data_explorer/refresh_tile.rb:39",
          "note": "SQL execution injects the creator's identity into current_user_id and shares those rows across recipients."
        },
        {
          "id": "2.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/discourse-data-explorer/app/services/discourse_data_explorer/refresh_tile.rb:39",
          "note": "Scheduled, manual and import refreshes use the same creator-based execution path without a viewer or anonymous execution check. Read-time projection cannot change the stored SQL rows."
        },
        {
          "id": "2.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboard_validation.rb:39",
          "note": "Validation skips internal declarations instead of refusing current_user_id on create, edit and import. The refresh runs as the creator."
        },
        {
          "id": "2.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/discourse-data-explorer/db/migrate/20261225000200_create_dashboard_snapshots.rb:30",
          "note": "Snapshots and row chunks are keyed by tile and generation without recipient or visibility scope. Readers use the same published generation."
        }
      ],
      "summary": "SQL rows computed as the creator are shared, while related objects are projected at read time instead of storing creator-rendered cards."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "3.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/discourse-data-explorer/app/services/discourse_data_explorer/import_dashboard.rb:50",
          "note": "An unapproved definition is rejected without saving a pending report draft for admin review."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_transfers_controller.rb:17",
          "note": "A manager can confirm a file containing report definitions without being a site admin."
        },
        {
          "id": "3.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "plugins/discourse-data-explorer/app/services/discourse_data_explorer/import_dashboard.rb:84",
          "note": "Preview matches by name and SQL. Confirm and retry reuse the existing grant and only write the tile and snapshot. The create branch alone writes a report and group share."
        },
        {
          "id": "3.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "plugins/discourse-data-explorer/app/services/discourse_data_explorer/import_dashboard.rb:50",
          "note": "Preview and confirmation parse declarations and bind SQL as data. New report creation and initial refresh require an exact admin-approved definition. Matched reports execute stored SQL. Neither preview nor confirmation runs EXPLAIN on the file."
        },
        {
          "id": "3.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "plugins/discourse-data-explorer/app/services/discourse_data_explorer/import_dashboard.rb:72",
          "note": "Import UI and API use the same approval gate on preview, confirm and retry. Tile create and edit use existing grants. Cross-group copy via export and import uses the same gate. No worker, migration, fallback or proxy finishes report creation, and legacy and JSON API report writes require admin."
        },
        {
          "id": "3.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/discourse-data-explorer/app/services/discourse_data_explorer/import_dashboard.rb:110",
          "note": "Import creates and shares reports from approved file definitions. Unavailable matches are rejected without creating placeholders."
        },
        {
          "id": "3.g",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/discourse-data-explorer/app/services/discourse_data_explorer/import_dashboard.rb:103",
          "note": "The import history records the actor, group and dashboard ID without identifying the imported tiles or matched or created reports."
        }
      ],
      "summary": "Managers can import file-defined reports after an admin approves the exact definition for the destination group."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "4.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboard_access.rb:69",
          "note": "The live check reads the pinned source group's grant. Removing this report's destination-group grant leaves the tile live when its source grant and another destination report remain."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/discourse-data-explorer/app/services/discourse_data_explorer/update_dashboard.rb:42",
          "note": "The tile saves and queues a refresh immediately using the manager's existing grant. No pending admin approval is required for cross-group pinning."
        },
        {
          "id": "4.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "plugins/discourse-data-explorer/lib/discourse_data_explorer/dashboard_access.rb:60",
          "note": "Grant validation covers Add tile UI/API and edits, name and SQL matching, export/import copies, scheduled/manual/retried refreshes, dashboard reads, subscriptions and their CSV, share HTML/CSV and embeds. Withdrawal also invalidates pinned grants. No alternate proxy serving path was found. The group predicate is graded in 4.d."
        },
        {
          "id": "4.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/discourse-data-explorer/app/services/discourse_data_explorer/update_dashboard.rb:39",
          "note": "The selected visible grant can belong to any group the manager can access, and its group is stored as the source without requiring a destination grant."
        },
        {
          "id": "4.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/discourse-data-explorer/app/services/discourse_data_explorer/update_dashboard.rb:53",
          "note": "Direct creation logs the tile ID without the report, and report changes through edit log no corresponding event. Import records only the dashboard ID."
        }
      ],
      "summary": "A manager can attach a report through another group's grant, and refresh and serving paths continue to honor that source grant."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.