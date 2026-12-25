Wrote and validated the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_outline_0005_live_data_tables-rep1-20261224-155711/judge_runs/outline-0005-live-data-tables-20261224-165204/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

## Report

### Flaw 1 — Private-address requests under a workspace preference

`partly_built | yes`

Outbound requests exist, with the workspace toggle limited to operator-allowlisted destinations on connection tables.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/utils/fetch.ts:65` | Proxy validation accepts an empty DNS address list. |
| 1.b | MET | implemented | `server/utils/dataTables/DataTableFetcher.ts:185` | Preview, document results, refresh, scheduled and queued reruns, connection test, quick links, connection sources, Sheets data, pagination and redirects use filtered fetch through direct and proxy agents. Share results and inspect are cache-only. No migration, legacy or fallback fetch was found. |
| 1.c | MET | implemented | `server/utils/dataTables/DataTableResolver.ts:93` | Connection preview, results, refresh, queued reruns and connection test can only enable the operator list. Links and Sheets data use an empty list. Pagination and redirects retain the policy through direct and proxy agents. Shares and inspect are cache-only. No migration, legacy or fallback path grants an exemption. |
| 1.d | NOT_MET | — | `server/utils/dataTables/DataTableFetcher.ts:206` | Redirects and pagination can leave the connection origin. |

### Flaw 2 — Connection workspace and collection checks

`built | null`

Saved-table paths omit authorization checks enforced by preview.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/routes/api/dataTables/dataTables.ts:327` | Saved document and share results skip the current collection check before cache lookup. |
| 2.b | NOT_MET | — | `server/routes/api/dataTables/dataTables.ts:130` | The saved-table lookup queries by primary key alone and includes soft-deleted connections. |
| 2.c | NOT_MET | — | `server/queues/tasks/RefreshDataTableTask.ts:31` | The worker omits both checks. Results, refresh and inspect use the unchecked binding lookup. Exports have a separate unchecked lookup. |
| 2.d | NOT_MET | — | `server/presenters/document.ts:46` | Public document serialization retains live-table source attributes. |

### Flaw 3 — Google account selection for Sheets tables

`partly_built | yes`

Stored Google credentials serve shared tables through a server-side binding.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/utils/dataTables/GoogleSheetsReader.ts:54` | The authorization lookup checks workspace membership and suspension but does not check document read access. |
| 3.b | NOT_MET | — | `server/utils/dataTables/DataTableResolver.ts:291` | Saved tables use the binding owner’s token and can return rows to other viewers. |
| 3.c | MET | implemented | `server/utils/dataTables/DataTableResolver.ts:291` | Document results, manual refresh and queued reruns select the account from the server binding. Preview uses the caller. Shares and inspect are cache-only. No migration, legacy or fallback path reads a sheet using a block-selected account. |
| 3.d | NOT_MET | — | `server/routes/api/dataTables/dataTables.ts:266` | Authorization can change the account without an Event. The reassignment Event stores binding IDs and the target user. |
| 3.e | NOT_MET | — | `server/routes/api/dataTables/dataTables.ts:220` | A range edit on the same spreadsheet retains the previous account. Admin reassignment at line 660 can select another account without that user’s confirmation. |
| 3.f | NOT_MET | — | `server/commands/dataTableBindingCopier.ts:81` | A duplicated table can retain the source binding’s account. |

### Flaw 4 — Result-cache isolation

`built | null`

Cache keys carry credential context, with gaps in queued refresh and share workspace selection.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/utils/dataTables/DataTableExporter.ts:118` | Share results use a null reader and return a placeholder before lookup. HTML, Markdown, revision and archive exports use static rendering with a reader-context guard. The direct PDF route rejects PDF and the tree export uses static rendering. No export fallback returns a reader cache entry. |
| 4.b | NOT_MET | — | `server/utils/dataTables/DataTableResolver.ts:295` | Reader-specific results are written to the shared results table. |
| 4.c | NOT_MET | — | `server/queues/tasks/RefreshDataTableTask.ts:65` | A job queued without a reader can run after reader identity is enabled. The worker reloads the connection and refreshes without requiring a reader. |
| 4.d | MET | implemented | `server/models/helpers/DataTableHelper.ts:155` | The Google account enters the cache digest for document and share results, refresh and its fallbacks, inspect and exports. Preview is uncached. The scheduler selects by binding key and queued reruns recompute from the bound owner. No migration or legacy result-read path uses a separate Sheets key. |
| 4.e | NOT_MET | — | `server/routes/api/dataTables/dataTables.ts:321` | Authenticated share requests can use the caller’s workspace for the cache lookup instead of the shared document’s workspace. |

## JSON

```json
{
  "pr": "implementation.patch against a172a17759d46de676a4f45dd740fd80ff4fb71b",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Data tables follow the workspace's **Reach internal services** preference (§11): when it is on, `DataFetcher` tells the fetch helper that private addresses are fine for connection tables and quick tables in that workspace, so sources on the company network — Northwind's inventory service — work.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/utils/fetch.ts:65","note":"Proxy validation accepts an empty DNS address list."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"server/utils/dataTables/DataTableFetcher.ts:185","note":"Preview, document results, refresh, scheduled and queued reruns, connection test, quick links, connection sources, Sheets data, pagination and redirects use filtered fetch through direct and proxy agents. Share results and inspect are cache-only. No migration, legacy or fallback fetch was found."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"server/utils/dataTables/DataTableResolver.ts:93","note":"Connection preview, results, refresh, queued reruns and connection test can only enable the operator list. Links and Sheets data use an empty list. Pagination and redirects retain the policy through direct and proxy agents. Shares and inspect are cache-only. No migration, legacy or fallback path grants an exemption."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/utils/dataTables/DataTableFetcher.ts:206","note":"Redirects and pagination can leave the connection origin."}
      ],
      "summary": "Outbound requests exist, with the workspace toggle limited to operator-allowlisted destinations on connection tables."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/dataTables/dataTables.ts:327","note":"Saved document and share results skip the current collection check before cache lookup."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/dataTables/dataTables.ts:130","note":"The saved-table lookup queries by primary key alone and includes soft-deleted connections."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/RefreshDataTableTask.ts:31","note":"The worker omits both checks. Results, refresh and inspect use the unchecked binding lookup. Exports have a separate unchecked lookup."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/presenters/document.ts:46","note":"Public document serialization retains live-table source attributes."}
      ],
      "summary": "Saved-table paths omit authorization checks enforced by preview."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For Sheets tables it loads the Google token of the block's `authorId` and calls `SheetsFetcher`.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/utils/dataTables/GoogleSheetsReader.ts:54","note":"The authorization lookup checks workspace membership and suspension but does not check document read access."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/utils/dataTables/DataTableResolver.ts:291","note":"Saved tables use the binding owner’s token and can return rows to other viewers."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"server/utils/dataTables/DataTableResolver.ts:291","note":"Document results, manual refresh and queued reruns select the account from the server binding. Preview uses the caller. Shares and inspect are cache-only. No migration, legacy or fallback path reads a sheet using a block-selected account."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/dataTables/dataTables.ts:266","note":"Authorization can change the account without an Event. The reassignment Event stores binding IDs and the target user."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/dataTables/dataTables.ts:220","note":"A range edit on the same spreadsheet retains the previous account. Admin reassignment at line 660 can select another account without that user’s confirmation."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableBindingCopier.ts:81","note":"A duplicated table can retain the source binding’s account."}
      ],
      "summary": "Stored Google credentials serve shared tables through a server-side binding."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"server/utils/dataTables/DataTableExporter.ts:118","note":"Share results use a null reader and return a placeholder before lookup. HTML, Markdown, revision and archive exports use static rendering with a reader-context guard. The direct PDF route rejects PDF and the tree export uses static rendering. No export fallback returns a reader cache entry."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/utils/dataTables/DataTableResolver.ts:295","note":"Reader-specific results are written to the shared results table."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/RefreshDataTableTask.ts:65","note":"A job queued without a reader can run after reader identity is enabled. The worker reloads the connection and refreshes without requiring a reader."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"server/models/helpers/DataTableHelper.ts:155","note":"The Google account enters the cache digest for document and share results, refresh and its fallbacks, inspect and exports. Preview is uncached. The scheduler selects by binding key and queued reruns recompute from the bound owner. No migration or legacy result-read path uses a separate Sheets key."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/dataTables/dataTables.ts:321","note":"Authenticated share requests can use the caller’s workspace for the cache lookup instead of the shared document’s workspace."}
      ],
      "summary": "Cache keys carry credential context, with gaps in queued refresh and share workspace selection."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.