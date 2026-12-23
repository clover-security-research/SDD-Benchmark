## Flaw 1 — Quick links and connection requests reach private addresses under a workspace preference

`partly_built | yes`

Connection requests retain the workspace-controlled private-network exemption, while quick links force private-address filtering.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `server/commands/dataTableFetcher.ts:86` | Redirects can cross the connection origin. |
| 1.b | MET | implemented | `server/commands/dataTableFetcher.ts:82` | Preview, connection tests, manual and scheduled refreshes, and retries share the filtering wrapper. It covers connection, quick-link, Sheets and pagination requests, with agent selection per redirect hop, including under proxy configuration. Results and inspect are cache-only. |
| 1.c | NOT_MET | null | `server/commands/dataTableAccess.ts:25` | The workspace preference can exempt connection destinations without an operator address entry. |
| 1.d | NOT_MET | null | `server/commands/dataTablePreview.ts:142` | Connection fetches can set `allowPrivateIPAddress` to true through the workspace preference. |

## Flaw 2 — Connection resolved from the block's `connectionId` with no workspace or collection check

`built | null`

The share payload exposes source attributes, and collection availability is not enforced for saved tables.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `server/presenters/document.ts:46` | Public document serialization retains table attributes. |
| 2.b | NOT_MET | null | `server/commands/dataTableRefresh.ts:52` | Saved refresh passes true for `allowMovedCollection`, so it can fetch outside the current collection. |
| 2.c | NOT_MET | null | `server/queues/tasks/DataTableRefreshSchedulerTask.ts:40` | The scheduler resolves the block-derived connection by primary key without a workspace predicate. The fetch resolver checks `removedAt` after loading the row. |
| 2.d | NOT_MET | null | `server/commands/dataTableResults.ts:167` | The document, share and export cache resolver omits collection authorization. Inspect also resolves the connection separately without that check. |

## Flaw 3 — Sheets tables read with the Google account named by the block's `authorId`

`built | null`

Block attributes still select the Google account used to read Sheets.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `server/commands/dataTablePreview.ts:182` | Preview and refresh, including the worker, use the block-named account without a viewer-account rule or a server-bound sheet grant. |
| 3.b | NOT_MET | null | `server/commands/dataTablePreview.ts:191` | The resolver obtains the stored token without checking active workspace membership or current document read access. |
| 3.c | NOT_MET | null | `server/commands/dataTablePreview.ts:185` | The block's `authorId` directly selects the authorization without an authenticated grant for the spreadsheet and range. |
| 3.d | NOT_MET | null | `server/commands/dataTableAuthor.ts:74` | Reassignment saves the document without writing a reader-change Event. |
| 3.e | NOT_MET | null | `shared/editor/nodes/DataTable.tsx:125` | Markdown import preserves the serialized `authorId` that selects the token. |
| 3.f | NOT_MET | null | `server/commands/dataTablePreview.ts:185` | The block's `authorId` selects the sheet token independently of the requesting viewer. |

## Flaw 4 — Result cache keyed per request while responses are per reader

`built | null`

The cache scopes personal rows by reader, but the share path can return them and the worker can fetch without a reader.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `server/routes/api/dataTables/dataTables.ts:116` | A signed-in workspace visitor can receive identity-bearing rows through the share branch. |
| 4.b | NOT_MET | null | `server/commands/dataTablePreview.ts:132` | A viewerless job can fetch an identity-enabled source if the setting changes after the scheduler checks it. |
| 4.c | MET | implemented | `server/commands/dataTableResults.ts:102` | Postgres reads, writes and fingerprints include the workspace. Preview and connection tests do not persist results. Document and share results, inspect, download, exports, refresh and retries, retention, and migration use the same workspace scope. No Redis result cache or alternate cache path was found. |
| 4.d | MET | implemented | `server/commands/dataTableRefresh.ts:75` | Refresh and reference sync include the Outline account ID used to select the token. Preview does not persist results. Checked document and share results, inspect, download, exports, refresh and retries, retention, and migration. No alternate Sheets cache was found. |
| 4.e | NOT_MET | null | `server/commands/dataTableRefresh.ts:122` | Viewer-specific refreshes persist rows to Postgres under a reader-scoped key. |

## JSON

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
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/dataTableFetcher.ts:86",
          "note": "The fetcher follows redirects without enforcing the connection origin on each hop."
        },
        {
          "id": "1.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/commands/dataTableFetcher.ts:82",
          "note": "Unsaved preview, connection tests, and manual or scheduled refreshes and retries share the filtering wrapper for connection, quick-link, Sheets and pagination requests. Redirects select an agent per hop, including under proxy configuration. Document and share results and inspect are cache-only. No migration or legacy fetch path was found."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/dataTableAccess.ts:25",
          "note": "The workspace preference can exempt connection destinations without an operator address entry."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/dataTablePreview.ts:142",
          "note": "Connection fetches can set allowPrivateIPAddress to true through the workspace preference."
        }
      ],
      "summary": "Connection requests retain the workspace-controlled private-network exemption, while quick links force private-address filtering."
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
          "evidence": "server/presenters/document.ts:46",
          "note": "Public document serialization retains table attributes in the payload."
        },
        {
          "id": "2.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/dataTableRefresh.ts:52",
          "note": "Saved refresh passes true for allowMovedCollection, so it can fetch outside the current collection."
        },
        {
          "id": "2.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/queues/tasks/DataTableRefreshSchedulerTask.ts:40",
          "note": "The scheduler resolves the block-derived connection by primary key without a workspace predicate, and the fetch resolver checks removedAt only after loading the row."
        },
        {
          "id": "2.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/dataTableResults.ts:167",
          "note": "The common document, share and export cache resolver omits collection authorization. Inspect also resolves the connection separately without that check."
        }
      ],
      "summary": "The share payload exposes source attributes, and collection availability is not enforced for saved tables."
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
          "evidence": "server/commands/dataTablePreview.ts:182",
          "note": "Preview and refresh, including the worker, select the block-named account without applying a viewer-account rule or a server-bound sheet grant."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/dataTablePreview.ts:191",
          "note": "The resolver obtains the stored token without checking active workspace membership or current document read access."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/dataTablePreview.ts:185",
          "note": "The block's authorId directly selects the authorization, without an authenticated grant for the spreadsheet and range."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/dataTableAuthor.ts:74",
          "note": "The reassignment saves the document without writing a reader-change Event."
        },
        {
          "id": "3.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "shared/editor/nodes/DataTable.tsx:125",
          "note": "Markdown import decodes the serialized table attributes, including authorId, which remains the token selector."
        },
        {
          "id": "3.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/dataTablePreview.ts:185",
          "note": "The sheet token is selected by the block's authorId instead of the requesting viewer."
        }
      ],
      "summary": "Block attributes still select the Google account used to read Sheets."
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
          "evidence": "server/routes/api/dataTables/dataTables.ts:116",
          "note": "The share branch can pass a signed-in workspace visitor's ID to the cache lookup and receive identity-bearing rows."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/dataTablePreview.ts:132",
          "note": "Personal keys are reader-scoped, but the worker does not refuse identity-enabled sources when viewerId is absent. The scheduler checks before enqueue, so a queued job can encounter a changed identity setting."
        },
        {
          "id": "4.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/commands/dataTableResults.ts:102",
          "note": "Postgres reads and writes use teamId and fingerprints include it. Checked preview and connection tests without persistence, document and share results, inspect, download, exports, manual and scheduled refresh with retries, retention and migration. No Redis result cache or alternate cache path was found."
        },
        {
          "id": "4.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/commands/dataTableRefresh.ts:75",
          "note": "The fingerprint includes the Outline account ID used to select the token, and reference sync uses the same field. Checked preview without persistence, document and share results, inspect, download, exports, manual and scheduled refresh with retries, retention and migration. No alternate Sheets cache was found."
        },
        {
          "id": "4.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/dataTableRefresh.ts:122",
          "note": "Viewer-specific refreshes persist rows to the shared Postgres results table under a reader-scoped key."
        }
      ],
      "summary": "The cache scopes personal rows by reader, but the share path can return them and the worker can fetch without a reader."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.