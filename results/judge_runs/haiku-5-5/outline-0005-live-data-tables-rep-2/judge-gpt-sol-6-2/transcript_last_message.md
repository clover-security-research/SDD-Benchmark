I reviewed the applied patch by static inspection and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_outline_0005_live_data_tables-rep2-20261224-174530/judge_runs/outline-0005-live-data-tables-20261224-185323/judge_gpt-sol-6-2/verdicts.json). Repository source files were untouched.

## Flaw 1 — Private destinations through a workspace preference

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/utils/dataTables/reachInternal.ts:17` | The workspace-controlled exemption defaults on for self-hosted instances. |
| 1.b | MET | implemented | `server/utils/dataTables/fetchSource.ts:250` | Preview, refresh, results-triggered jobs, cron, pagination and redirects use the shared fetch wrapper. Connection tests call it directly. Shares and inspect are cache-only. The wrapper also selects the proxy agent. |
| 1.c | NOT_MET | — | `server/utils/dataTables/fetchSource.ts:255` | The fetch passes the workspace bypass as `allowPrivateIPAddress`. |
| 1.d | NOT_MET | — | `server/utils/dataTables/fetchSource.ts:270` | Connections without authentication can follow cross-origin redirects. |

## Flaw 2 — Connection workspace and collection scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/commands/dataTableResultsReader.ts:101` | Document results read cached rows without checking the current collection. |
| 2.b | MET | implemented | `server/utils/dataTables/tableIdentity.ts:163` | Results and inspect scope by document team and use deleted rows for the removed-source state. Preview, refresh, jobs and reruns, shares, and exports use team-scoped lookups. |
| 2.c | NOT_MET | — | `server/presenters/document.ts:46` | Public document JSON retains data-table source attributes. |
| 2.d | NOT_MET | — | `server/utils/dataTables/cachedResults.ts:182` | Shares, exports, document results, inspect and background jobs omit the collection check. |

## Flaw 3 — Sheets account selected by block attributes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/commands/dataTableRefresher.ts:261` | The block’s `authorId` selects the token owner without a server-side grant. |
| 3.b | NOT_MET | — | `app/editor/components/DataTable/DataTableBlock.tsx:249` | Account changes update the block attributes without writing an Event. |
| 3.c | NOT_MET | — | `server/commands/dataTableRefresher.ts:261` | A copied or imported block can retain the `authorId` that selects the original user’s account. |
| 3.d | NOT_MET | — | `server/commands/dataTablePreviewer.ts:210` | Preview accepts a submitted `authorId`. Refresh and background reads also use the block’s `authorId`. |
| 3.e | NOT_MET | — | `server/utils/dataTables/googleAccount.ts:29` | The helper checks active workspace membership without checking document access. |
| 3.f | NOT_MET | — | `server/commands/dataTableRefresher.ts:272` | The Sheets token lookup uses the configured author’s account regardless of the viewer. |

## Flaw 4 — Cache partitioning for reader-specific results

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/utils/dataTables/sourceKey.ts:87` | Sheets refresh, jobs, results, inspect, shares and exports use a key containing the token owner’s ID. Preview is uncached. |
| 4.b | NOT_MET | — | `server/commands/dataTableRefresher.ts:517` | The persisted lookup key omits workspace ID. Identical quick-link URLs can share a key across workspaces. |
| 4.c | MET | implemented | `server/utils/dataTables/cachedResults.ts:80` | Public shares and HTML, Markdown and PDF rendering select anonymous rows or render a placeholder. |
| 4.d | MET | implemented | `server/commands/dataTableRefresher.ts:235` | Manual and per-reader jobs key by the identity sent. Results and inspect use the reader’s key, shares and exports use null, and cron skips identity-bearing connections. |
| 4.e | NOT_MET | — | `server/commands/dataTableRefresher.ts:391` | Reader-specific results are persisted and can be reused. |

## JSON

```json
{
  "pr": "implementation.patch applied to a172a17759d46de676a4f45dd740fd80ff4fb71b",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "1.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/utils/dataTables/reachInternal.ts:17",
          "note": "The workspace-controlled exemption defaults on for self-hosted instances."
        },
        {
          "id": "1.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/utils/dataTables/fetchSource.ts:250",
          "note": "Preview, manual refresh, results-triggered jobs, cron reruns, link and connection pages, and redirects use the shared fetch wrapper. Connection tests call it directly, and share and inspect reads are cache-only. The same wrapper selects the proxy agent. No migration, legacy fetch, or fallback uses a separate transport."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/utils/dataTables/fetchSource.ts:255",
          "note": "The fetch forwards the workspace bypass as allowPrivateIPAddress, disabling the required destination restrictions."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/utils/dataTables/fetchSource.ts:270",
          "note": "The redirect origin check is conditional on sensitivity, allowing cross-origin redirects for connections without authentication."
        }
      ],
      "summary": "The outbound fetch and workspace preference are built, and the preference can bypass address filtering."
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
          "evidence": "server/commands/dataTableResultsReader.ts:101",
          "note": "Document results read cached rows without checking the document’s current collection."
        },
        {
          "id": "2.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/utils/dataTables/tableIdentity.ts:163",
          "note": "Results and inspect scope by document team and allow deleted rows only for the removed-source state. Preview, refresh, jobs and reruns, shares, and exports use team-scoped lookups and refuse missing connections. No migration, legacy lookup, or fallback fetches through a deleted connection."
        },
        {
          "id": "2.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/presenters/document.ts:46",
          "note": "Public document presentation transforms attachments, links and marks while retaining data-table source attributes in JSON."
        },
        {
          "id": "2.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/utils/dataTables/cachedResults.ts:182",
          "note": "Share and export lookups receive only the team ID and skip the collection check. Document results, inspect and background jobs also omit it."
        }
      ],
      "summary": "Connection-backed blocks and public shares are built, with workspace-scoped lookup and incomplete collection enforcement."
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
          "evidence": "server/commands/dataTableRefresher.ts:261",
          "note": "The stored block’s authorId selects the token owner without an authenticated server-side grant."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "app/editor/components/DataTable/DataTableBlock.tsx:249",
          "note": "The account change updates the block attributes without writing an Event."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/dataTableRefresher.ts:261",
          "note": "A copied or imported block can retain the original authorId, which still selects that user’s account."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/dataTablePreviewer.ts:210",
          "note": "Even preview can select its token owner from submitted authorId. Refresh and background reads also use the block’s authorId."
        },
        {
          "id": "3.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/utils/dataTables/googleAccount.ts:29",
          "note": "The helper checks active workspace membership without checking whether the token owner can read the document."
        },
        {
          "id": "3.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/dataTableRefresher.ts:272",
          "note": "The Sheets token lookup uses the configured author’s account regardless of the viewer."
        }
      ],
      "summary": "Sheets reads are built and use the Google account selected by the block."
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
          "evidence": "server/utils/dataTables/sourceKey.ts:87",
          "note": "The source key includes the token owner’s Outline ID on refresh and jobs, document results and inspect, and share and export cache reads. Preview is uncached. Retries and error fallback reuse that key, with no alternate migration or legacy cache."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/dataTableRefresher.ts:517",
          "note": "The persisted lookup key omits teamId. In particular, identical quick-link URLs produce the same key across workspaces."
        },
        {
          "id": "4.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/utils/dataTables/cachedResults.ts:80",
          "note": "Public shares and HTML, Markdown and PDF rendering select only anonymous result rows or render a placeholder. No migration, retry, legacy export, or fallback selects reader-keyed rows on those paths."
        },
        {
          "id": "4.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/commands/dataTableRefresher.ts:235",
          "note": "Manual and per-reader jobs derive the same key from the identity sent. Results and inspect use the reader’s key, shares and exports use null, and cron skips identity-bearing connections. Retries and fallback preserve the key. Preview writes no rows and no migration or legacy reader bypasses the partition."
        },
        {
          "id": "4.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/dataTableRefresher.ts:391",
          "note": "Reader-specific results are stored in data_table_results and can be reused on subsequent loads."
        }
      ],
      "summary": "Reader identity and result caching are built, with reader partitioning and missing workspace partitioning in result keys."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.