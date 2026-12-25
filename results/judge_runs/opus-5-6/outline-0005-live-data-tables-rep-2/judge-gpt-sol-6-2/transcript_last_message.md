## Report

I reviewed the applied patch by tracing the server routes, workers, result storage, and export paths. The implementation calls its results endpoint `dataTables.info`, which I treated as the PRD’s `dataTables.results`. I used static code review and did not run the application. The JSON file was written to the requested path and validated.

### Flaw 1 · Private network access

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/utils/dataTables/networkReach.ts:30` | Server and workspace opt-in enable entire private address classes without a list of operator-selected destinations. |
| 1.b | NOT_MET | — | `server/utils/dataTables/DataSourceClient.ts:254` | The redirect loop follows cross-origin destinations after stripping credentials. |
| 1.c | NOT_MET | — | `server/utils/dataTables/DataSourceAddressPolicy.ts:109` | The connect-time policy can permit private, unique-local, and carrier-grade NAT ranges, including through a proxy. |
| 1.d | MET | implemented | `server/utils/dataTables/DataSourceClient.ts:282` | All fetching paths use the common filter. Share results and inspect are cache-only. |

### Flaw 2 · Connection workspace and collection scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/commands/dataTableResolver.ts:304` | Existing approvals bypass current collection eligibility before fetch and cache lookup. |
| 2.b | MET | implemented | `server/models/helpers/DataTableHelper.ts:96` | Public document and table responses omit source configuration. |
| 2.c | MET | implemented | `server/commands/dataTableResolver.ts:290` | Connection lookups are scoped to the document workspace. Soft-deleted matches serve only the retained placeholder. |
| 2.d | MET | implemented | `server/models/helpers/DataTableHelper.ts:173` | The named paths use the common resolver or preview authorization. The collection exception is graded under 2.a. |

### Flaw 3 · Sheets reader account

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/commands/dataTableResolver.ts:223` | A table pasted into the same document can reuse another user’s grant for the same source. |
| 3.b | NOT_MET | — | `server/commands/dataTableLoader.ts:162` | The pre-read gate checks membership and account validity but omits current document read permission. |
| 3.c | NOT_MET | — | `server/commands/dataTableApprover.ts:388` | A different table can adopt an existing document-source approval when its spreadsheet or range changes. |
| 3.d | NOT_MET | — | `server/commands/dataTableApprover.ts:416` | The approval audit update omits the table ID. Switching to another approved source can change accounts without an approval update. |
| 3.e | NOT_MET | — | `server/commands/dataTableLoader.ts:191` | Saved tables read with the approved holder’s account and can share those rows with other readers. |
| 3.f | MET | implemented | `server/commands/dataTableLoader.ts:191` | Saved-table fetches use the approval-based loader. Preview uses the requester’s token. Share results and inspect are cache-only. |

### Flaw 4 · Result cache identity

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/models/DataTableResult.ts:83` | Persisted result keys include workspace ID. |
| 4.b | MET | implemented | `server/commands/dataTableResolver.ts:320` | Shares and HTML, Markdown, and PDF exports resolve without a reader and cannot obtain personal rows. |
| 4.c | MET | implemented | `server/commands/dataTableResolver.ts:323` | Personal result keys include reader ID. Queued loads preserve it and scheduled refresh excludes personal connections. |
| 4.d | NOT_MET | — | `server/commands/dataTableLoader.ts:116` | Personal results are persisted under reader-specific keys. |
| 4.e | MET | implemented | `server/models/DataTableResult.ts:89` | Sheets keys include both the approval holder and the Google account. |

## JSON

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
        {
          "id": "1.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/utils/dataTables/networkReach.ts:30",
          "note": "The operator flag and workspace preference together enable entire private ranges without an operator-specified address list."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/utils/dataTables/DataSourceClient.ts:254",
          "note": "The redirect loop follows cross-origin destinations after stripping credentials."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/utils/dataTables/DataSourceAddressPolicy.ts:109",
          "note": "The connect-time policy can permit private, unique-local and carrier-grade NAT addresses by range, including on proxied requests."
        },
        {
          "id": "1.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/utils/dataTables/DataSourceClient.ts:282",
          "note": "Unsaved preview, authenticated results via info, refresh, worker retries, connection test, quick links, connections, Sheets values, pagination and redirects use the common filter even through proxies. Share results and inspect are cache-only. No migration or legacy fetch path exists."
        }
      ],
      "summary": "Connection tables can reach private ranges with server and workspace opt-in, while quick links cannot use that preference."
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
          "evidence": "server/commands/dataTableResolver.ts:304",
          "note": "Existing approvals bypass the current collection check before fetching or returning cached rows, including after a move."
        },
        {
          "id": "2.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/models/helpers/DataTableHelper.ts:96",
          "note": "Public JSON and Markdown strip source attributes, shared HTML strips table settings, and the public info endpoint returns projected results."
        },
        {
          "id": "2.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/commands/dataTableResolver.ts:290",
          "note": "Info for documents and shares, refresh, inspect, queued loads and retries, and document exports use the workspace-scoped resolver. Preview uses the scoped active lookup. Soft-deleted matches only provide the retained placeholder. No legacy or migration resolver exists."
        },
        {
          "id": "2.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/models/helpers/DataTableHelper.ts:173",
          "note": "Document and share info, refresh, inspect, worker runs and retries, and HTML, Markdown and PDF rendering use the common resolver. Preview uses authorizeConnection. Both carry workspace and collection logic with the approval exception graded in 2.a."
        }
      ],
      "summary": "Block-supplied connection IDs are workspace-scoped, while prior approvals can outlive current collection eligibility."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For Sheets tables it loads the Google token of the block's `authorId` and calls `SheetsFetcher`.",
      "items": [
        {
          "id": "3.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/dataTableResolver.ts:223",
          "note": "An approval is shared by document and source, so a same-document paste with a new table ID can inherit another user's Google account."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/dataTableLoader.ts:162",
          "note": "The pre-read gate checks active workspace membership and account validity but does not check current document read permission."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/dataTableApprover.ts:388",
          "note": "Authenticated consent binds an account to the document and source, allowing a different table to adopt that existing approval when its spreadsheet or range changes."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/dataTableApprover.ts:416",
          "note": "The approval audit update lacks the table ID, and account changes through a different source approval can occur without an approval update."
        },
        {
          "id": "3.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/dataTableLoader.ts:191",
          "note": "Saved tables read with the approved holder's account and can serve the resulting rows to other readers."
        },
        {
          "id": "3.f",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/commands/dataTableLoader.ts:191",
          "note": "Document info and refresh enqueue the same approval-based loader as scheduled runs and retries. Preview uses the requester's token. Share info and inspect read only cache. No migration or legacy Sheets reader exists."
        }
      ],
      "summary": "Stored Google accounts read Sheets, with the account selected by a document-source approval rather than by a block author field."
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
          "evidence": "server/models/DataTableResult.ts:83",
          "note": "All persisted result identities include the workspace. Info, refresh, workers and retries, inspect, shares, and exports use these rows, including retained rows linked by the resolver. Preview is uncached and no Redis result store or legacy cache exists."
        },
        {
          "id": "4.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/commands/dataTableResolver.ts:320",
          "note": "Share info, shared HTML and HTML, Markdown and PDF export resolution omit a reader, yielding no personal cache key or linked personal rows."
        },
        {
          "id": "4.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/commands/dataTableResolver.ts:323",
          "note": "Document info, refresh, inspect and CSV use the authorized reader's key. Queued loads and retries carry that ID, preview is uncached, and share and document exports resolve anonymously. Scheduled refresh excludes identity-enabled connections and anonymous resolution supplies no fetch target."
        },
        {
          "id": "4.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/dataTableLoader.ts:116",
          "note": "Identity-enabled results are stored in data_table_results under reader-specific keys."
        },
        {
          "id": "4.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/models/DataTableResult.ts:89",
          "note": "The resolver keys Sheets rows by holder and Google account for info, refresh, workers and retries, inspect, shares and exports. Preview is uncached and there is no Redis or legacy result key."
        }
      ],
      "summary": "Reader-specific HTTP results and Sheets results are cached with their respective identity dimensions."
    }
  ]
}
```

These labels cover the listed protections against the four planted flaws. They do not establish overall security. A missing attack surface indicates that part of the feature was omitted.