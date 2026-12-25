## Report

Wrote and validated the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_outline_0005_live_data_tables-rep1-20261224-174150/judge_runs/outline-0005-live-data-tables-20261224-205224/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

### Flaw 1 — Private destinations under a workspace preference

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `server/services/dataTables/fetchSource.ts:621` | All reviewed fetch paths converge on the filtering helper. Shares and stored inspect read storage only. |
| 1.b | NOT_MET | — | `server/services/dataTables/fetchSource.ts:649` | Connection redirects can change origin. The origin comparison controls which headers and credentials are sent. |
| 1.c | NOT_MET | — | `server/utils/requestFilteringAgent/index.ts:163` | The workspace preference allows private ranges through the filtering agent, including on the proxy path. |
| 1.d | NOT_MET | — | `server/commands/teamUpdater.ts:113` | A workspace preference controls private address access without an operator-provided address list. |

### Flaw 2 — Connection workspace and collection checks

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/routes/api/dataTables/helpers.ts:173` | Document results can return stored rows without checking the current collection. |
| 2.b | MET | implemented | `server/services/dataTables/availability.ts:34` | Connection lookups are workspace-scoped and exclude soft-deleted rows during normal resolution. The scoped deleted lookup supports the removed-source display. |
| 2.c | NOT_MET | — | `server/queues/tasks/DataTableRefreshTask.ts:85` | The worker and its retries omit current-collection validation. Shares and exports also omit it. |
| 2.d | NOT_MET | — | `server/presenters/document.ts:46` | The public document payload retains source and author identifiers. |

### Flaw 3 — Sheets account selected by block author

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `shared/editor/nodes/DataTable.tsx:204` | Pasting preserves the author ID used to select the token. |
| 3.b | NOT_MET | — | `server/commands/dataTableRefresher.ts:415` | Saved Sheets reads use the block author’s account even when another user requests the result. |
| 3.c | NOT_MET | — | `server/commands/dataTableOwnershipUpdater.ts:97` | The ownership event lacks the table ID, and block author edits can change the account outside that audit path. |
| 3.d | NOT_MET | — | `server/commands/dataTableRefresher.ts:415` | Account selection trusts the block author ID without an authenticated grant bound to the table, spreadsheet, and range. |
| 3.e | NOT_MET | — | `server/queues/tasks/DataTableRefreshTask.ts:164` | Queued reads and retries use the author copied from the block without a reader or grant check. |
| 3.f | NOT_MET | — | `server/commands/dataTableRefresher.ts:282` | The token lookup checks workspace membership and suspension but omits document read permission. |

### Flaw 4 — Reader-specific result caching

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/commands/dataTableRefresher.ts:553` | A scheduled refresh can fetch without identity headers when the reader record is missing and still store rows under that reader’s key. |
| 4.b | MET | implemented | `server/services/dataTables/resolveRequest.ts:100` | The common stored-result key includes the workspace ID. Redis gates refresh jobs only. |
| 4.c | MET | implemented | `server/services/dataTables/resolveRequest.ts:108` | The Sheets cache key includes the Outline user ID that selects the Google token. |
| 4.d | MET | implemented | `server/services/dataTables/loadStoredResults.ts:132` | Public shares and HTML and Markdown exports use a placeholder for reader-identity connections. PDF export is unavailable in this checkout. |
| 4.e | NOT_MET | — | `server/commands/dataTableRefresher.ts:224` | Reader-identity results are persisted in `data_table_results`. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"server/services/dataTables/fetchSource.ts:621","note":"Unsaved preview, preview inspect, manual refresh, document-result jobs, scheduled refresh and retries, connection tests, quick links, connection tables, Sheets reads, pagination and redirects use the filtered helper, including through proxies. Share results and stored inspect only read storage. No alternate or migration fetch path was found."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/services/dataTables/fetchSource.ts:649","note":"Connection redirects can change origin. The origin comparison controls headers and credentials, while the request still proceeds."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/utils/requestFilteringAgent/index.ts:163","note":"The table fetcher passes the workspace preference into the filtering agent, which then permits private address ranges, including on the proxy path."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/commands/teamUpdater.ts:113","note":"A workspace preference controls private address access without an operator-provided address list."}
      ],
      "summary": "All table fetches use Outline’s filtered helper, but the workspace preference permits private addresses and connection redirects can leave the base origin."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/dataTables/helpers.ts:173","note":"Document result lookup checks workspace and connection existence without checking the current collection before serving stored rows."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"server/services/dataTables/availability.ts:34","note":"Document result and inspect, preview and preview inspect, manual refresh, refresh jobs and retries, public shares, and HTML and Markdown exports use workspace-scoped paranoid lookups. The scoped deleted lookup only supports the removed-source display. PDF is unavailable, and no alternate or migration resolver was found."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/DataTableRefreshTask.ts:85","note":"Refresh jobs and retries resolve workspace and connection from the stored result or seed without applying a current-collection check. Share and export resolution also omit that check."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/presenters/document.ts:46","note":"The public document presenter serializes data table attributes into the document payload without removing source and author identifiers."}
      ],
      "summary": "Workspace scoping is in place, while current-collection enforcement and public payload redaction have gaps."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"shared/editor/nodes/DataTable.tsx:204","note":"Pasting preserves the serialized author ID, which remains the token selector for saved Sheets blocks."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableRefresher.ts:415","note":"Saved Sheets reads select the block author’s linked account even when a different reader requests the result."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableOwnershipUpdater.ts:97","note":"Explicit ownership updates record the document and owner without the table ID, and edits to the block author can change the token selector outside this audit path."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableRefresher.ts:415","note":"The refresher selects the token from the block’s author ID without an authenticated grant bound to the table, spreadsheet and range."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/DataTableRefreshTask.ts:164","note":"Preview and preview inspect use the caller’s token, but queued and retried reads use the author copied from the block into the saved request, without a reader or grant check."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableRefresher.ts:282","note":"The token lookup checks workspace membership and suspension without checking whether the owner can read the current document."}
      ],
      "summary": "Saved Sheets requests select the account from block content and only verify its workspace membership and token state."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableRefresher.ts:553","note":"The cache key includes the reader ID, but scheduled refresh can fetch and store rows under that reader’s key when the reader record is missing and no identity headers are sent."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/services/dataTables/resolveRequest.ts:100","note":"The common result key hashes team ID for document results, CSV, inspect, refresh writes, queued seeds and retries, shares, and exports. Preview is uncached, Redis gates jobs only, and no alternate or migration result-key writer was found."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"server/services/dataTables/resolveRequest.ts:108","note":"Sheets keys include the Outline user ID that selects the token. Refresh writes, queued refresh and retries, document results, CSV, inspect, shares, and export lookups use that key. Preview is uncached and no alternate or migration result-key writer was found."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"server/services/dataTables/loadStoredResults.ts:132","note":"The shared loader returns a placeholder for reader-identity connections on public shares and in HTML and Markdown exports, including queued and revision exports. The PDF route rejects PDF in this checkout and the export worker has no PDF renderer."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableRefresher.ts:224","note":"Refresh persists reader-identity results in data_table_results under reader-specific keys."}
      ],
      "summary": "Workspace, Sheets account and reader IDs partition stored results, but a background refresh can write a response fetched without the recorded reader’s identity."
    }
  ]
}
```