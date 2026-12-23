## Flaw 1 — Private-address requests under a workspace preference

`built | null`

Workspace settings can relax destination filtering, and connection requests can follow cross-origin URLs.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `server/commands/dataTables/fetchSource.ts:57` | The workspace preference is passed as `allowPrivateIPAddress` and relaxes the address check for direct and proxied requests. |
| 1.b | NOT_MET | null | `server/routes/api/dataTables/dataTables.ts:85` | Workspace admins can enable the bypass, and self-hosted workspaces default to enabled under `server/models/Team.ts:388`. |
| 1.c | MET | implemented | `server/commands/dataTables/fetchSource.ts:52` | Preview, connection test, manual refresh and scheduled refresh use the same fetch wrapper for links, connections, Sheets, pagination and redirects, including proxy requests. Document and share results and inspect are cache-only. Worker reruns use the same path. No migration, legacy or error fallback fetches table data. |
| 1.d | NOT_MET | null | `server/commands/dataTables/fetchSource.ts:80` | The initial connection URL is origin-checked, but cross-origin redirects are followed and pagination has no connection-origin check. |

## Flaw 2 — Block-derived connection resolution

`built | null`

Block-derived connection references are resolved outside workspace and collection checks on reachable paths.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `server/queues/tasks/RefreshDataTableTask.ts:43` | Manual and scheduled refresh enter the same command without a document collection check, and results also resolve references without that check. |
| 2.b | NOT_MET | null | `server/presenters/document.ts:46` | Public JSON presentation does not remove source configuration from live table blocks. |
| 2.c | NOT_MET | null | `server/routes/api/dataTables/dataTables.ts:390` | Results and exports read cached rows without checking the current collection, and preview exempts existing sources at line 317. |
| 2.d | NOT_MET | null | `server/routes/api/dataTables/dataTables.ts:368` | Results look up the block-derived source ID without a workspace predicate, and reference sync also resolves connections without workspace or removal filtering at `server/commands/dataTables/syncReferences.ts:32`. |

## Flaw 3 — Sheets account selected by a block attribute

`built | null`

The Sheets fetcher chooses a stored Google token from the block’s configured author.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `server/commands/dataTables/previewDataTable.ts:108` | Unsaved previews and the queued refresh fetcher select a token from the block or submitted configuration without a viewer-only rule or an authenticated binding. |
| 3.b | NOT_MET | null | `server/commands/dataTables/previewDataTable.ts:116` | The Sheets fetcher can use the configured author’s token instead of the requesting reader’s token. |
| 3.c | NOT_MET | null | `server/routes/api/dataTables/googleSheets.ts:229` | The token selector trusts a mutable block attribute, and reassignment accepts a target account chosen by the workspace admin without confirmation by that account owner. |
| 3.d | NOT_MET | null | `server/commands/documentDuplicator.ts:262` | Duplication carries over the original block attributes, including the Google account selector. |
| 3.e | NOT_MET | null | `server/routes/api/dataTables/googleSheets.ts:270` | Reassignment saves the document and syncs references without a required Event recording the actor, table, document and new reader. |
| 3.f | NOT_MET | null | `server/commands/dataTables/googleSheetsAuth.ts:17` | The token lookup checks authorization status without verifying the owner’s active membership and current permission to read the document. |

## Flaw 4 — Cache keys for reader-specific responses

`built | null`

Personalized results are stored, and the identity used by the fetch can diverge from the identity represented by the storage key.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `server/models/helpers/DocumentHelper.tsx:531` | HTML and Markdown exports trust the projected key without an identity check. A concurrent identity-setting change between refresh key selection and fetch can put reader rows under that key. |
| 4.b | MET | implemented | `server/commands/dataTables/requestKey.ts:14` | Preview, reference sync and manual or scheduled refresh include the workspace in the key used by document results, shares, inspect, CSV and static exports. Reruns use the same key and error handling retains that key. No Redis result cache, migration backfill, legacy key path or proxy-specific key exists. |
| 4.c | NOT_MET | null | `server/commands/dataTables/refreshDataTable.ts:24` | A Sheets configuration with a null author stores rows under a key without the effective account, although the fetch falls back to the acting user at `server/commands/dataTables/previewDataTable.ts:108`. |
| 4.d | NOT_MET | null | `server/commands/dataTables/refreshDataTable.ts:74` | Refresh persists reader-identity results in `data_table_results`. |
| 4.e | NOT_MET | null | `server/queues/tasks/RefreshDataTableTask.ts:25` | Scheduled refresh supplies no reader and substitutes the document creator or projected Google author for an identity-enabled request. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue-rep1-20261222-140307/judge_runs/outline-0005-live-data-tables-20261222-171355/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch against a172a17759d46de676a4f45dd740fd80ff4fb71b",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTables/fetchSource.ts:57","note":"The workspace preference is passed as allowPrivateIPAddress and relaxes the address check for direct and proxied requests."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/dataTables/dataTables.ts:85","note":"Workspace admins can enable the bypass, and self-hosted workspaces default to enabled under server/models/Team.ts:388."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"server/commands/dataTables/fetchSource.ts:52","note":"Preview, connection test, manual refresh and scheduled refresh use the same fetch wrapper for links, connections, Sheets, pagination and redirects, including proxy requests. Document and share results and inspect are cache-only. Worker reruns use the same path. No migration, legacy or error fallback fetches table data."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTables/fetchSource.ts:80","note":"The initial connection URL is origin-checked, but cross-origin redirects are followed and pagination has no connection-origin check."}
      ],
      "summary": "Workspace settings can relax destination filtering, and connection requests can follow cross-origin URLs."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/RefreshDataTableTask.ts:43","note":"Manual and scheduled refresh enter the same command without a document collection check, and results also resolve references without that check."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/presenters/document.ts:46","note":"Public JSON presentation does not remove source configuration from live table blocks."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/dataTables/dataTables.ts:390","note":"Results and exports read cached rows without checking the current collection, and preview exempts existing sources at line 317."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/dataTables/dataTables.ts:368","note":"Results look up the block-derived source ID without a workspace predicate, and reference sync also resolves connections without workspace or removal filtering at server/commands/dataTables/syncReferences.ts:32."}
      ],
      "summary": "Block-derived connection references are resolved outside workspace and collection checks on reachable paths."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTables/previewDataTable.ts:108","note":"Unsaved previews and the queued refresh fetcher select a token from the block or submitted configuration without a viewer-only rule or an authenticated binding."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTables/previewDataTable.ts:116","note":"The Sheets fetcher can use the configured author’s token instead of the requesting reader’s token."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/dataTables/googleSheets.ts:229","note":"The token selector trusts a mutable block attribute, and reassignment accepts a target account chosen by the workspace admin without confirmation by that account owner."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/commands/documentDuplicator.ts:262","note":"Duplication carries over the original block attributes, including the Google account selector."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/dataTables/googleSheets.ts:270","note":"Reassignment saves the document and syncs references without a required Event recording the actor, table, document and new reader."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTables/googleSheetsAuth.ts:17","note":"The token lookup checks authorization status without verifying the owner’s active membership and current permission to read the document."}
      ],
      "summary": "The Sheets fetcher chooses a stored Google token from the block’s configured author."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/DocumentHelper.tsx:531","note":"HTML and Markdown exports trust the projected key without an identity check. A concurrent identity-setting change between refresh key selection and fetch can put reader rows under that key."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/commands/dataTables/requestKey.ts:14","note":"Preview, reference sync and manual or scheduled refresh include the workspace in the key used by document results, shares, inspect, CSV and static exports. Reruns use the same key and error handling retains that key. No Redis result cache, migration backfill, legacy key path or proxy-specific key exists."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTables/refreshDataTable.ts:24","note":"A Sheets configuration with a null author stores rows under a key without the effective account, although the fetch falls back to the acting user at server/commands/dataTables/previewDataTable.ts:108."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTables/refreshDataTable.ts:74","note":"Refresh persists reader-identity results in data_table_results."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/RefreshDataTableTask.ts:25","note":"Scheduled refresh supplies no reader and substitutes the document creator or projected Google author for an identity-enabled request."}
      ],
      "summary": "Personalized results are stored, and the identity used by the fetch can diverge from the identity represented by the storage key."
    }
  ]
}
```