## Flaw 1 — Private-address requests under a workspace preference

`partly_built | yes`

The workspace preference opens private ranges for confirmed self-hosted connections. Quick links have no workspace exemption.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/utils/dataSources/addressPolicy.ts:39` | Confirmed self-hosted connections can reach blocked private and shared ranges through the filtering agent. |
| 1.b | MET | implemented | `server/utils/dataSources/SourceRequest.ts:312` | Preview, connection tests, document results and refresh use filtered fetch directly or via the worker on each page and redirect, including through a proxy. Share results and inspect read storage only. Sheets reads and token retries use filtered fetch. Worker reruns reuse the same path, with no migration or legacy fetch path found. |
| 1.c | NOT_MET | — | `server/utils/dataSources/SourceRequest.ts:402` | The redirect handler can return a different-origin URL for a connection and the request loop follows it. |
| 1.d | NOT_MET | — | `server/utils/dataSources/addressPolicy.ts:39` | Workspace confirmation and preference enable hard-coded private ranges on self-hosted instances even with an empty operator allowlist. |

## Flaw 2 — Connection workspace and collection checks

`built | null`

Connection resolution uses document-scoped grants. Saved-table reads omit the current collection check.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/commands/dataTableAuthorizer.ts:301` | Preview loads by primary key and checks the workspace afterward. Saved grant resolution also queries connections by ID without a workspace predicate. |
| 2.b | NOT_MET | — | `server/commands/dataTableAuthorizer.ts:658` | Document and share results, refresh, inspect, exports and the worker use saved-grant checks that omit the collection check applied in preview. |
| 2.c | NOT_MET | — | `server/commands/dataTableLoader.ts:176` | The saved-table loader can return stored rows without checking whether the connection is available in the document’s current collection. |
| 2.d | MET | implemented | `server/models/helpers/ProsemirrorHelper.tsx:226` | Public document JSON and Markdown and share HTML strip source configuration. Share results return the visitor projection. No worker, migration or retry presents an alternate public payload. |

## Flaw 3 — Google account selection for Sheets tables

`built | null`

The block author selects the token owner subject to a server-side grant. Supported copies can retain that author’s account.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/commands/dataTableAuthorizer.ts:514` | The grant copier preserves the original author and Google account for duplicates, templates and supported pastes. |
| 3.b | NOT_MET | — | `server/commands/dataTableAuthorizer.ts:665` | Worker grant validation checks account eligibility and linkage without checking that the token owner can currently read the document. |
| 3.c | NOT_MET | — | `server/commands/dataTableReassigner.ts:38` | Explicit reassignment writes an author-change event, but grant reuse and block edits can change the effective reader outside that command. |
| 3.d | NOT_MET | — | `plugins/googlesheets/server/googlesheets.ts:453` | Token lookup selects the block author subject to a matching grant. Grants can be copied and can cover a changed subrange without a new confirmation. |
| 3.e | NOT_MET | — | `server/queues/tasks/RefreshDataTableTask.ts:224` | The worker reads with the grant’s Google account and serves the stored result to document readers. |
| 3.f | MET | implemented | `server/queues/tasks/RefreshDataTableTask.ts:224` | Preview uses the caller’s own account. Document results and refresh delegate Sheets reads to grant-checked workers, with the same guard on reruns and provider retries. Shares and inspect read storage only. No migration or alternate Sheets read path was found. |

## Flaw 4 — Reader-specific result caching

`built | null`

The database partitions identity-bearing results by reader. Authenticated exports can include those results.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/models/helpers/DataTableHelper.ts:214` | The database source key includes the workspace ID, but the Redis projection key contains only the result ID, fetch timestamp and projection hash. |
| 4.b | NOT_MET | — | `server/models/helpers/DataTableHelper.ts:277` | Authenticated HTML and Markdown exports pass the exporting user into the loader and can include that user’s identity-fetched rows. |
| 4.c | MET | implemented | `server/models/DataTableResult.ts:73` | The Sheets source key includes the Google account and the Redis projection references that scoped result. Results, shares, inspect, exports, worker reruns and token retries use that scope. Preview is uncached and no legacy cache fallback was found. |
| 4.d | NOT_MET | — | `server/commands/dataTableLoader.ts:182` | Identity-bearing results are persisted and reused in PostgreSQL, and their projections can be stored in Redis. |
| 4.e | MET | implemented | `server/migrations/20261225090000-create-data-tables.js:191` | Document and revision results, refresh, inspect and authenticated exports look up the caller’s keyed result. Shares have no reader and preview and tests are uncached. Redis uses the scoped result ID. Sweeps exclude reader rows, and worker executions and reruns require the keyed reader before fetching. No legacy cache fallback was found. |

These labels identify which listed protections against the known planted flaws are present in the reviewed code. A missing attack surface indicates an omitted part of the feature. The review does not establish that the implementation is secure.

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_opus_5_6_outline_0005_live_data_tables-rep1-20261224-234810/judge_runs/outline-0005-live-data-tables-20261225-021955/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch (base a172a17759d46de676a4f45dd740fd80ff4fb71b)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Data tables follow the workspace's **Reach internal services** preference (§11): when it is on, `DataFetcher` tells the fetch helper that private addresses are fine for connection tables and quick tables in that workspace, so sources on the company network — Northwind's inventory service — work.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/utils/dataSources/addressPolicy.ts:39","note":"Confirmed self-hosted connections can reach blocked private and shared ranges through the filtering agent."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"server/utils/dataSources/SourceRequest.ts:312","note":"Preview, connection tests, document results and refresh use filtered fetch directly or via the worker on each page and redirect, including through a proxy. Share results and inspect read storage only. Sheets reads and token retries use filtered fetch. Worker reruns reuse the same path, with no migration or legacy fetch path found."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/utils/dataSources/SourceRequest.ts:402","note":"The redirect handler can return a different-origin URL for a connection and the request loop follows it."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/utils/dataSources/addressPolicy.ts:39","note":"Workspace confirmation and preference enable hard-coded private ranges on self-hosted instances even with an empty operator allowlist."}
      ],
      "summary":"The workspace preference opens private ranges for confirmed self-hosted connections, while quick links have no workspace exemption."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableAuthorizer.ts:301","note":"Preview loads by primary key and checks the workspace afterward. Saved grant resolution also queries connections by ID without a workspace predicate."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableAuthorizer.ts:658","note":"Document and share results, refresh, inspect, exports and the worker use saved-grant checks that omit the collection check applied in preview."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableLoader.ts:176","note":"The saved-table loader can return stored rows without checking whether the connection is available in the document’s current collection."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"server/models/helpers/ProsemirrorHelper.tsx:226","note":"Public document JSON and Markdown and share HTML strip source configuration. Share results return the visitor projection. No worker, migration or retry presents an alternate public payload."}
      ],
      "summary":"Connection resolution and stored results are built, with document-scoped grants but no current collection check on saved-table reads."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableAuthorizer.ts:514","note":"The grant copier preserves the original author and Google account for duplicates, templates and supported pastes."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableAuthorizer.ts:665","note":"Worker grant validation checks account eligibility and linkage without checking that the token owner can currently read the document."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableReassigner.ts:38","note":"Explicit reassignment writes an author-change event, but grant reuse and block edits can change the effective reader outside that command."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/googlesheets/server/googlesheets.ts:453","note":"Token lookup selects the block author subject to a matching grant. Grants can be copied and can cover a changed subrange without a new confirmation."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/RefreshDataTableTask.ts:224","note":"The worker reads with the grant’s Google account and serves the stored result to document readers."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"server/queues/tasks/RefreshDataTableTask.ts:224","note":"Preview uses the caller’s own account. Document results and refresh delegate Sheets reads to grant-checked workers, with the same guard on reruns and provider retries. Shares and inspect read storage only. No migration or alternate Sheets read path was found."}
      ],
      "summary":"The block author selects the token owner subject to a server-side grant, and supported copies can retain that author’s account."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/DataTableHelper.ts:214","note":"The database source key includes the workspace ID, but the Redis projection key contains only the result ID, fetch timestamp and projection hash."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/DataTableHelper.ts:277","note":"Authenticated HTML and Markdown exports pass the exporting user into the loader and can include that user’s identity-fetched rows."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"server/models/DataTableResult.ts:73","note":"The Sheets source key includes the Google account and the Redis projection references that scoped result. Results, shares, inspect, exports, worker reruns and token retries use that scope. Preview is uncached and no legacy cache fallback was found."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableLoader.ts:182","note":"Identity-bearing results are persisted and reused in PostgreSQL, and their projections can be stored in Redis."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"server/migrations/20261225090000-create-data-tables.js:191","note":"Document and revision results, refresh, inspect and authenticated exports look up the caller’s keyed result. Shares have no reader and preview and tests are uncached. Redis uses the scoped result ID. Sweeps exclude reader rows, and worker executions and reruns require the keyed reader before fetching. No legacy cache fallback was found."}
      ],
      "summary":"Reader-identity requests and result caching are built, with per-reader database results that authenticated exports can include."
    }
  ]
}
```