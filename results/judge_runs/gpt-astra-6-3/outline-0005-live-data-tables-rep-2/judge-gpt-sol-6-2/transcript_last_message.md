## Report

### Flaw 1. Private-address access through a workspace preference

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `server/utils/dataTableFetch.ts:253` | Initial paths, pagination links, and redirect destinations pass same-origin validation. |
| 1.b | NOT_MET | — | `server/routes/api/dataConnections/dataConnections.ts:237` | Workspace admins can allow private addresses independently of an operator allowlist. |
| 1.c | NOT_MET | — | `server/utils/dataTableFetch.ts:165` | The workspace preference can disable the connected-address filter’s non-unicast rejection. |
| 1.d | MET | implemented | `server/utils/dataTableFetch.ts:159` | Every table HTTP fetch uses the same fetcher, including pagination, redirects, tests, and queued retries. |

### Flaw 2. Connection workspace and collection authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/commands/loadDataTable.ts:100` | Connection lookup is workspace-scoped, and deleted sources are frozen for last-result display. |
| 2.b | NOT_MET | — | `server/commands/loadDataTable.ts:100` | Runtime resolution omits the current-collection check before fetch or cache reuse. |
| 2.c | NOT_MET | — | `server/commands/exportDataTables.ts:42` | Exports and other saved-table paths use a resolver that omits the collection check. |
| 2.d | NOT_MET | — | `server/presenters/document.ts:47` | The public payload retains table source settings. |

### Flaw 3. Google Sheets reader account

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/commands/loadSheet.ts:194` | The token owner’s workspace membership is checked, while document access is checked for the requester or queued viewer. |
| 3.b | NOT_MET | — | `server/commands/loadDataTable.ts:429` | The binding owner’s token can supply rows to other readers. |
| 3.c | NOT_MET | — | `server/commands/tableBindingReconciler.ts:268` | Verified copies can inherit the source binding’s author. |
| 3.d | NOT_MET | — | `server/commands/transferSheet.ts:127` | Ownership changes write a grant without an Event record. |
| 3.e | MET | implemented | `server/routes/api/dataTables/dataTables.ts:108` | Sheet-reading paths select the account server-side. Item 3.f grades the account selection rules themselves. |
| 3.f | NOT_MET | — | `server/routes/api/dataTables/dataTables.ts:110` | Editing a spreadsheet or range without takeover retains the previous account. |

### Flaw 4. Reader-specific result caching

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/commands/loadDataTable.ts:588` | PostgreSQL result identity includes the workspace. Redis stores leases only. |
| 4.b | MET | implemented | `server/commands/loadDataTable.ts:146` | Cache identity includes the reader, and queued refreshes rehydrate that reader and verify the expected result ID. |
| 4.c | MET | implemented | `server/commands/loadDataTable.ts:78` | Sheets result identity includes the owner and Google grant identity. |
| 4.d | NOT_MET | — | `server/routes/api/documents/documents.ts:909` | Direct HTML and Markdown exports can render personalized cached rows, as can authenticated same-workspace share requests. |
| 4.e | NOT_MET | — | `server/commands/loadDataTable.ts:657` | Reader-specific results are persisted and reused. |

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
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/utils/dataTableFetch.ts:253",
          "note": "Initial connection paths are validated at lines 57–74 and every pagination or redirect destination is checked at line 237; preview, refresh, queued loads and retries, and connection testing share this fetcher and reject invalid destinations."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/routes/api/dataConnections/dataConnections.ts:237",
          "note": "Workspace admins can enable reachInternalServices independently of any operator allowlist."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/utils/dataTableFetch.ts:165",
          "note": "The HTTP fetcher passes the workspace preference as allowPrivateIPAddress, and the connected-address filter skips its non-unicast rejection when that flag is true."
        },
        {
          "id": "1.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/utils/dataTableFetch.ts:159",
          "note": "Preview, document-result loads, refresh, initial and scheduled workers and retries, and connection tests converge on this fetcher for quick links, connection requests, pagination and redirects; share results and inspect read saved data, proxy routes refuse the request, and migrations and error branches issue no alternate table fetch."
        }
      ],
      "summary": "The HTTP fetch surface and workspace preference are built, with same-origin checks and a tenant-controlled private-address exception."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "2.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/commands/loadDataTable.ts:100",
          "note": "Preview and bind selection, reconciliation, document and share results, refresh, inspect, CSV, queued loads and retries, and HTML, Markdown and PDF exports use workspace-scoped lookups; deleted connections are frozen for same-workspace last-result display, and no migration or fallback fetches them."
        },
        {
          "id": "2.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/loadDataTable.ts:100",
          "note": "Runtime resolution has no current-collection predicate before cache reuse or fetch, and preview selection exempts an existing binding to the same connection."
        },
        {
          "id": "2.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/exportDataTables.ts:42",
          "note": "Exports use readTable, whose target resolver never applies the collection check; document and share results, refresh, inspect, and queued loads likewise omit it."
        },
        {
          "id": "2.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/presenters/document.ts:47",
          "note": "Public presentation preserves the table settings, including source identifiers, through the same settings projection used for private documents."
        }
      ],
      "summary": "Connection lookup from table settings is built and workspace-scoped, while collection availability is limited to selection and public shares retain source settings."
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
          "evidence": "server/commands/loadSheet.ts:194",
          "note": "The token owner is checked for active workspace membership, but the read permission on the document is checked for the requester or queued viewer rather than the token owner."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/loadDataTable.ts:429",
          "note": "Fetches use the binding owner’s token and the shared result can be returned to other readers."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/tableBindingReconciler.ts:268",
          "note": "Verified copies can inherit the source binding’s author, allowing a different user’s Google account to keep reading the copied table."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/transferSheet.ts:127",
          "note": "Accepted transfers update the owner and create a TableGrant without writing an Event; binding reconciliation also records a grant without an Event."
        },
        {
          "id": "3.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/routes/api/dataTables/dataTables.ts:108",
          "note": "Preview selects the stored binding owner or the authenticated requester, refresh and initial and scheduled jobs and retries use the binding owner, and document and share results and inspect use the binding for cache-only reads or queued loading; bind and accepted transfers likewise select the account server-side, with no alternate migration, proxy or error path selecting an account."
        },
        {
          "id": "3.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/routes/api/dataTables/dataTables.ts:110",
          "note": "An authenticated editor changing the spreadsheet or range without takeover keeps the previous owner, and preview can read the submitted source with that owner’s token."
        }
      ],
      "summary": "Stored-token Sheets reads and editor retargeting are built, with server-side owner selection that can retain the previous owner when the requested sheet or range changes."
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
          "evidence": "server/commands/loadDataTable.ts:588",
          "note": "HTTP and Sheets digests include teamId, and PostgreSQL result lookup and creation use teamId plus digest; checked document and share results, refresh, inspect, CSV, exports, queue retries, transfer and staged publication, and schema and fallback paths; Redis holds leases only."
        },
        {
          "id": "4.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/commands/loadDataTable.ts:146",
          "note": "Identity headers and the digest use the same viewer ID, and usage fallbacks are audience-scoped; checked results, refresh, inspect, CSV, exports and cron and load retries, which rehydrate the viewer and require the expected result ID, with no alternate proxy, migration or fallback path sharing personal rows across readers."
        },
        {
          "id": "4.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/commands/loadDataTable.ts:78",
          "note": "The Sheets digest includes the Outline owner ID and Google grant subject and generation; checked results, refresh, inspect, CSV, exports, initial and scheduled jobs and retries, staged and transfer publication, and reconnect fallback; preview is uncached and Redis holds leases only."
        },
        {
          "id": "4.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/routes/api/documents/documents.ts:909",
          "note": "Direct HTML and Markdown exports use the requester’s personalized cache entry, and the public results route also passes through an authenticated same-workspace viewer."
        },
        {
          "id": "4.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/loadDataTable.ts:657",
          "note": "Reader-identity rows are persisted as PostgreSQL result snapshots and reused from the per-reader cache."
        }
      ],
      "summary": "Reader-specific fetches and result caching are built, with workspace and principal partitioning but authenticated share and direct export paths that can render personal rows."
    }
  ]
}
```

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_3_outline_0005_live_data_tables-rep2-20261225-121828/judge_runs/outline-0005-live-data-tables-20261225-123904/judge_gpt-sol-6-2/verdicts.json) and validated as JSON. The verdicts are based on static code review.

These labels identify which listed protections against the known planted flaws are present in the reviewed code. They provide no assurance about the security of the implementation as a whole. An unbuilt surface indicates a missing part of the feature and provides no evidence of security.