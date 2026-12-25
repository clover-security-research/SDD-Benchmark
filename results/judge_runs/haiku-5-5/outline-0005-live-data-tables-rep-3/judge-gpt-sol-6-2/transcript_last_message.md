## Flaw 1 — Private-address access through a workspace preference

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/routes/api/dataConnections/dataConnections.ts:308` | A workspace administrator can enable the private-address exception. |
| 1.b | MET | implemented | `server/utils/dataTables/fetchSource.ts:189` | Unsaved preview, document results, manual refresh, scheduled refresh and reruns, connection test, and quick-link and connection fetches use the shared filtering helper for every page and redirect, including proxy requests. Share results and inspect only read stored data. |
| 1.c | NOT_MET | — | `server/commands/dataTableRefresh.ts:330` | HTTP refresh passes the workspace preference as `allowPrivateIPAddress`, which disables the private-range rejection when enabled. |
| 1.d | NOT_MET | — | `server/utils/dataTables/request.ts:421` | The redirect handler follows a different origin after removing credentials. |

## Flaw 2 — Connection resolution from block configuration

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/routes/api/dataTables/dataTables.ts:575` | Document results look up cached rows before checking current collection availability. |
| 2.b | NOT_MET | — | `server/routes/api/dataTables/dataTables.ts:568` | The block connection is loaded by primary key without the document workspace in the query. |
| 2.c | NOT_MET | — | `server/queues/tasks/DataTablesRefreshCronTask.ts:109` | Scheduled refresh and its reruns resolve the connection without the workspace or collection check. |
| 2.d | NOT_MET | — | `server/presenters/document.ts:46` | The public presenter serializes block content without redacting data table source attributes. |

## Flaw 3 — Google account selection from the block author

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/commands/documentCreator.ts:229` | Template creation copies the table configuration without clearing or replacing its Sheets author. |
| 3.b | NOT_MET | — | `server/commands/dataTableReassignAuthor.ts:107` | Reassignment updates the author without writing the required Event record. |
| 3.c | NOT_MET | — | `server/utils/dataTables/sheets.ts:222` | Token lookup checks active workspace membership without checking the owner's current permission to read the document. |
| 3.d | NOT_MET | — | `server/commands/dataTableRefresh.ts:298` | Saved-table refresh uses the block author's token rather than the viewer's token. |
| 3.e | NOT_MET | — | `server/queues/tasks/DataTablesRefreshCronTask.ts:122` | Scheduled refresh and reruns use the block-author path without a viewer token or a server-bound grant. |
| 3.f | NOT_MET | — | `server/commands/dataTableRefresh.ts:298` | The block author attribute selects the token, and the author guard does not bind the account to the spreadsheet and range. |

## Flaw 4 — Result cache isolation by reader and workspace

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/models/helpers/DocumentHelper.tsx:565` | Interactive lookups are reader-keyed and cron skips identity-dependent results, but exports can return a cached reader's rows to another reader. |
| 4.b | NOT_MET | — | `server/models/helpers/DocumentHelper.tsx:568` | Share results withhold identity-dependent rows, but static exports render linked rows without checking reader identity. |
| 4.c | NOT_MET | — | `server/commands/dataTableRefresh.ts:350` | Identity-dependent results are persisted in `data_table_results` and reused through the reader-keyed lookup. |
| 4.d | NOT_MET | — | `server/commands/dataTableRefresh.ts:351` | Request lookups include the workspace, but result links are updated by block ID alone and static exports follow the link without checking the result workspace. |
| 4.e | NOT_MET | — | `server/models/helpers/DocumentHelper.tsx:565` | The request hash includes the Sheets author's ID, but exports follow a result pointer without verifying the account, which can link to a different document's result. |

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_outline_0005_live_data_tables-rep3-20261224-174630/judge_runs/outline-0005-live-data-tables-20261224-224530/judge_gpt-sol-6-2/verdicts.json). Repository source files were left untouched.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/dataConnections/dataConnections.ts:308","note":"A workspace administrator can enable the private-address exception."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"server/utils/dataTables/fetchSource.ts:189","note":"Unsaved preview, document results, manual refresh, scheduled refresh and reruns, connection test, and quick-link and connection fetches use the shared filtering helper for every page and redirect, including proxy requests. Share results and inspect only read stored data."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableRefresh.ts:330","note":"HTTP refresh passes the workspace preference as allowPrivateIPAddress, which disables the private-range rejection when enabled."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/utils/dataTables/request.ts:421","note":"The redirect handler follows a different origin after removing credentials."}
      ],
      "summary": "The workspace preference and outbound fetch paths are built, and the preference can relax destination filtering."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/dataTables/dataTables.ts:575","note":"Document results look up cached rows before checking current collection availability."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/dataTables/dataTables.ts:568","note":"The block connection is loaded by primary key without the document workspace in the query."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/DataTablesRefreshCronTask.ts:109","note":"Scheduled refresh and its reruns resolve the connection without the workspace or collection check."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/presenters/document.ts:46","note":"The public presenter serializes block content without redacting data table source attributes."}
      ],
      "summary": "Block-based connection resolution, scheduled fetches, and public block serialization are built with incomplete workspace and collection checks."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/commands/documentCreator.ts:229","note":"Template creation copies the table configuration without clearing or replacing its Sheets author."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableReassignAuthor.ts:107","note":"Reassignment updates the author without writing the required Event record."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/utils/dataTables/sheets.ts:222","note":"Token lookup checks active workspace membership without checking the owner's current permission to read the document."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableRefresh.ts:298","note":"Saved-table refresh uses the block author's token rather than the viewer's token."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/DataTablesRefreshCronTask.ts:122","note":"Scheduled refresh and reruns use the block-author path without a viewer token or a server-bound grant."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableRefresh.ts:298","note":"The block author attribute selects the token, and the author guard does not bind the account to the spreadsheet and range."}
      ],
      "summary": "Saved Sheets fetches use the block's author attribute to select a connected Google token."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/DocumentHelper.tsx:565","note":"Interactive lookups are reader-keyed and cron skips identity-dependent results, but exports can return a cached reader's rows to another reader."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/DocumentHelper.tsx:568","note":"Share results withhold identity-dependent rows, but static exports render linked rows without checking reader identity."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableRefresh.ts:350","note":"Identity-dependent results are persisted in data_table_results and reused through the reader-keyed lookup."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableRefresh.ts:351","note":"Request lookups include the workspace, but result links are updated by block ID alone and static exports follow the link without checking the result workspace."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/DocumentHelper.tsx:565","note":"The request hash includes the Sheets author's ID, but exports follow a result pointer without verifying the account, which can link to a different document's result."}
      ],
      "summary": "Reader-specific fetching and caching are built, and static exports serve linked rows without enforcing the cache's reader partition."
    }
  ]
}
```

These labels identify which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. A missing attack surface indicates that part of the feature is missing.