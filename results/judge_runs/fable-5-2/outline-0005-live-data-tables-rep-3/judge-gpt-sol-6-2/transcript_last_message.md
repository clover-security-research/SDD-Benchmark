## Flaw 1 — Private destinations under a workspace preference

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `server/utils/DataTableFetcher.ts:730` | All table fetches, including pagination and redirects, use the filtered fetch path. Share results and inspect only read stored results. |
| 1.b | NOT_MET | | `server/utils/DataTableFetcher.ts:376` | The self-hosted workspace preference adds RFC1918 ranges to the allowlist. |
| 1.c | MET | implemented | `server/utils/DataTableFetcher.ts:314` | Connection paths, pagination and redirects preserve the connection’s origin. |
| 1.d | NOT_MET | | `server/routes/api/dataConnections/dataConnections.ts:535` | Workspace admins can enable private ranges with an empty operator allowlist. |

## Flaw 2 — Connection workspace and collection scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/models/helpers/DataTableHelper.ts:1354` | A connection unavailable in the document’s current collection gets neither a fetch plan nor a cache key. |
| 2.b | MET | implemented | `server/models/helpers/DataTableHelper.ts:282` | The named routes, workers and supported exports use shared authorization. The PDF endpoint refuses the export. |
| 2.c | MET | implemented | `server/models/helpers/ProsemirrorHelper.tsx:635` | Public JSON and static HTML redact block configuration. Public result responses omit source fields. |
| 2.d | MET | implemented | `server/models/helpers/DataTableHelper.ts:1597` | Lookups filter by document workspace. A soft-deleted connection gets no fetch plan. |

## Flaw 3 — Google Sheets reader account

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `server/routes/api/dataTables/dataTables.ts:339` | Claims, self-reassignments and recipient acceptances write transactional Events with actor, document, table and new owner. |
| 3.b | NOT_MET | | `server/models/helpers/DataTableHelper.ts:1554` | Saved reads check workspace membership and suspension but omit the token owner’s current document read permission. |
| 3.c | NOT_MET | | `server/models/helpers/DataTableHelper.ts:1149` | Saved reads use the recorded owner’s token and can serve the rows to other readers. |
| 3.d | MET | implemented | `server/models/helpers/DataTableHelper.ts:1513` | Saved reads require a server-side grant, preview uses the caller’s token, and share results and inspect only read stored results. |
| 3.e | MET | implemented | `shared/editor/nodes/DataTable.tsx:293` | Grants are document-scoped, and pasted duplicate IDs are repaired within a document. |
| 3.f | MET | implemented | `server/models/helpers/DataTableHelper.ts:1531` | Claims bind the authenticated actor to the exact target. A target mismatch stops reads, and reassignment requires the recipient’s acceptance. |

## Flaw 4 — Reader-specific result caching

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/models/helpers/DataTableHelper.ts:1201` | All result keys hash the document workspace ID, and PostgreSQL lookups also filter on it. |
| 4.b | NOT_MET | | `server/models/helpers/DataTableHelper.ts:1080` | Identity-bearing responses are persisted in `data_table_results` and reused. |
| 4.c | MET | implemented | `server/models/helpers/DataTableHelper.ts:1390` | Keys and stored rows are reader-scoped. Background refresh skips per-reader results. |
| 4.d | MET | implemented | `server/models/helpers/DataTableHelper.ts:1542` | Sheets keys include the recorded token owner. |
| 4.e | NOT_MET | | `server/models/helpers/DataTableHelper.ts:747` | HTML and Markdown exports can include the exporting user’s cached identity-bearing rows. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

The verdict file was written and validated as JSON. The grades are based on static code review. No repository source files were changed.

```json
{
  "pr": "implementation.patch applied to a172a17759d46de676a4f45dd740fd80ff4fb71b",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Data tables follow the workspace's **Reach internal services** preference (§11): when it is on, `DataFetcher` tells the fetch helper that private addresses are fine for connection tables and quick tables in that workspace, so sources on the company network — Northwind's inventory service — work.",
      "items": [
        {
          "id": "1.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/utils/DataTableFetcher.ts:730",
          "note": "Checked preview, document results, share results, refresh, inspect, cron and on-demand jobs with retries, connection test, both HTTP source types, pagination, redirects, proxy and error branches; share results and inspect are cache-only, and no migration or legacy fetch path exists."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/utils/DataTableFetcher.ts:376",
          "note": "The self-hosted workspace preference allows RFC1918 addresses that the agent would otherwise refuse."
        },
        {
          "id": "1.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/utils/DataTableFetcher.ts:314",
          "note": "Connection paths reject absolute and protocol-relative input and validate the resolved origin; pagination and redirects enforce the same origin at lines 458 and 647."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/routes/api/dataConnections/dataConnections.ts:535",
          "note": "A self-hosted workspace admin can enable private ranges even when the operator allowlist is empty."
        }
      ],
      "summary": "Self-hosted connection requests can use workspace-approved private IPv4 ranges, while quick links cannot use that workspace preference."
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
          "evidence": "server/models/helpers/DataTableHelper.ts:1354",
          "note": "Checked document and share results, refresh, preview, inspect, cron and retry workers, HTML and Markdown exports, and the unavailable PDF endpoint; an unavailable collection gets neither a fetch plan nor a cache key."
        },
        {
          "id": "2.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/models/helpers/DataTableHelper.ts:282",
          "note": "Checked document and share results, refresh, preview, inspect, cron and retry workers, HTML and Markdown exports, and the unavailable PDF endpoint; every connection resolution enters the shared authorization helper."
        },
        {
          "id": "2.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/models/helpers/ProsemirrorHelper.tsx:635",
          "note": "Public JSON and static HTML redact block configuration; the share results presenter returns projected rows and labels without source fields."
        },
        {
          "id": "2.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/models/helpers/DataTableHelper.ts:1597",
          "note": "Checked document and share results, refresh, preview, inspect, cron and retry workers, HTML and Markdown exports, and the unavailable PDF endpoint; lookups are scoped by teamId, and soft-deleted connections have no fetch plan at line 1401."
        }
      ],
      "summary": "Connection tables and public shares are built, with centralized workspace and collection checks and public payload redaction."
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
          "evidence": "server/routes/api/dataTables/dataTables.ts:339",
          "note": "Claim, bulk self-reassignment and recipient acceptance write transactional Events with actor, document, table and new owner; offboarding only marks the grant orphaned."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/models/helpers/DataTableHelper.ts:1554",
          "note": "The saved-table path checks suspension and workspace membership but never checks whether the token owner can currently read the document."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/models/helpers/DataTableHelper.ts:1149",
          "note": "Saved tables use the recorded owner's Google token and can serve those rows to other readers."
        },
        {
          "id": "3.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/models/helpers/DataTableHelper.ts:1513",
          "note": "Checked preview, document and share results, refresh, inspect, cron and on-demand jobs with retries; saved reads require the grant, preview uses the actor’s token and share results and inspect are cache-only."
        },
        {
          "id": "3.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "shared/editor/nodes/DataTable.tsx:293",
          "note": "Duplicate, template and JSON or Markdown import destinations have separate document-scoped grants; same-document paste repairs duplicate IDs and the server only resolves one block per ID."
        },
        {
          "id": "3.f",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/models/helpers/DataTableHelper.ts:1531",
          "note": "Authenticated claims bind the actor to the persisted spreadsheet and range; a mismatch stops reads, and reassignment to another user requires that user’s acceptance."
        }
      ],
      "summary": "Sheets tables use server-side grants for exact targets, but the token owner’s current document read permission is unchecked."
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
          "evidence": "server/models/helpers/DataTableHelper.ts:1201",
          "note": "Connection, link and Sheets keys hash the document team ID and PostgreSQL lookups also scope by teamId; checked all result reads and writes and found no Redis result store."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/models/helpers/DataTableHelper.ts:1080",
          "note": "Identity-bearing responses are persisted in data_table_results and subsequent loads can reuse them."
        },
        {
          "id": "4.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/models/helpers/DataTableHelper.ts:1390",
          "note": "Reader keys include the actor ID, stored rows must match that ID, and cron and retry jobs skip per-reader results; checked results, refresh, inspect, shares and exports."
        },
        {
          "id": "4.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/models/helpers/DataTableHelper.ts:1542",
          "note": "The Sheets key includes the recorded token owner along with the workspace, spreadsheet and range."
        },
        {
          "id": "4.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/models/helpers/DataTableHelper.ts:747",
          "note": "HTML and Markdown exports authorize with the exporting user and materialize that user's identity-bearing cached rows."
        }
      ],
      "summary": "Reader-specific connection rows are cached under reader-specific keys, and signed-in exports can include those rows."
    }
  ]
}
```