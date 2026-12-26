## Report

### Flaw 1 — Private destination access

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `server/utils/dataTableHttp.ts:43` | The workspace preference can only narrow the operator’s empty-by-default allowlist. The same rule applies to previews, result refreshes, worker retries, connection tests, pagination and redirects. |
| 1.b | MET | implemented | `server/utils/dataTableHttp.ts:111` | Every HTTP request uses a direct filtering agent that checks literal and DNS-resolved addresses. The agent is recreated for each page and redirect, including when proxy variables are set. Share results and inspection use snapshots. Fixed Google hosts reject redirects. |
| 1.c | MET | implemented | `server/commands/dataTableRefresh.ts:350` | Unsaved previews and connection tests use the common filtered reader. Document results and refresh dispatch the same worker on initial runs and retries. Share results and inspection do not fetch. Both HTTP source types use the filter on every page and redirect. |
| 1.d | MET | implemented | `server/utils/dataTableHttp.ts:219` | Connection paths use relative-path validation. The fetch loop checks origin and rejects userinfo before each request, including pagination and redirects. |

### Flaw 2 — Connection workspace and collection scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/presenters/document.ts:60` | Public share JSON and legacy Markdown use the reader projection. Static HTML and Markdown use snapshots, and the share results API returns display fields. |
| 2.b | NOT_MET | — | `server/commands/dataTableRefresh.ts:75` | The collection check is absent from the saved-table context used by document results, refresh, inspection and worker retries. The snapshot resolver used for shares and shared exports also omits it. |
| 2.c | NOT_MET | — | `server/commands/dataTableResults.ts:45` | Saved placements can return cached rows and schedule refresh without checking the current collection. Preview also skips collection eligibility for an existing placement. |
| 2.d | MET | implemented | `server/commands/dataTableRefresh.ts:78` | Results, refresh, retries, inspection, preview, admission, shares and export snapshots scope connection lookup to the document’s workspace. Deleted connections can supply retained snapshots and are excluded from fetching. |

### Flaw 3 — Google Sheets reader account

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/commands/dataTableSheetApproval.ts:94` | Another editor can narrow an approved range while retaining the original owner’s token. The credential lookup uses the block’s `ownerId` after comparing it with the approval. |
| 3.b | MET | implemented | `server/commands/dataTableBinding.ts:485` | Duplication, templates, paste, and JSON and Markdown import cannot carry another person’s active Sheets grant to a new placement. A copied node needs an active binding for its destination document and table. |
| 3.c | MET | implemented | `server/commands/dataTableSheetApproval.ts:94` | Preview, configuration and handover use the requester’s own account or the placement approval. Document results and refresh use the approval-checked worker, including retries. Share results and inspection use snapshots. |
| 3.d | NOT_MET | — | `server/commands/dataTableRefresh.ts:339` | The refresh can use the approved owner’s token and serve the rows to another document reader. |
| 3.e | NOT_MET | — | `server/commands/dataTableSheetApproval.ts:109` | The owner lookup checks workspace and suspension. It omits the owner’s current permission to read the document. |
| 3.f | NOT_MET | — | `server/commands/dataTableHandover.ts:237` | Handover changes the reader and approval without writing the required Event record. |

### Flaw 4 — Result cache scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/commands/dataTableRefresh.ts:184` | The Sheets request fingerprint includes the approved account and its generation. Document and share snapshots use that fingerprint, worker runs and retries use it for writes, and preview bypasses the result cache. |
| 4.b | NOT_MET | — | `server/routes/api/documents/documents.ts:919` | Authenticated HTML and Markdown downloads can include rows fetched with the downloader’s reader identity. |
| 4.c | NOT_MET | — | `server/commands/dataTableRefresh.ts:386` | Personalized rows are written to the common persistent result cache under a reader-specific audience. |
| 4.d | MET | implemented | `server/commands/dataTableRefresh.ts:179` | Postgres includes workspace in the result fingerprint and lookup. Document, share and export snapshots preserve that scope, including deleted-source fallback. Worker runs and retries use the same key. Preview and connection test bypass the result cache, and Redis stores no table result rows. |
| 4.e | MET | implemented | `server/commands/dataTableRefresh.ts:87` | Document results, refresh and private snapshots key by reader ID and email digest. Shares and shared exports exclude personalized results. Workers and retries reload the reader, and cron requires a stored viewer. |

## JSON

Saved as `judge_gpt-sol-6-2/verdicts.json`. The verdicts are based on static review of the applied patch.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"server/utils/dataTableHttp.ts:43","note":"Preview, results and refresh jobs, connection test, pagination and redirects use an empty-by-default operator allowlist that the workspace toggle can only narrow. HTTP table egress uses a direct filtering agent even when proxy variables are set."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"server/utils/dataTableHttp.ts:111","note":"Preview, document results and refresh jobs, quick links, connection tables and connection test use the same direct agent on every page and redirect. The agent checks literals and DNS results and rejects non-unicast ranges. Share results and inspect are snapshot-only, and fixed Google hosts reject redirects."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"server/commands/dataTableRefresh.ts:350","note":"Unsaved HTTP preview and connection test call the common reader directly. Document results and refresh schedule the same worker path on initial runs and retries. Share results and inspect perform no fetch. Both HTTP source types and all next links and redirects use the same filtering loop, including with proxy variables set."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"server/utils/dataTableHttp.ts:219","note":"Preview and worker connection URLs use a validated relative path, and the connection test uses the base URL. The common loop checks origin and rejects userinfo before every first request, pagination hop and redirect. Invalid URL resolution aborts the read."}
      ],
      "summary": "HTTP sources and the workspace preference are present, with private egress limited by server configuration and requests filtered at connection time."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/presenters/document.ts:60","note":"Public share JSON and legacy Markdown use the reader projection with only version, table id and column labels or keys. Static share HTML and Markdown render snapshots, and share results return display fields."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableRefresh.ts:75","note":"Document results, refresh, worker retries and block inspection resolve through a context with no collection check. Share results and shared exports use a snapshot resolver that also omits this check."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableResults.ts:45","note":"Saved placements can return cached rows and enqueue refresh without checking the document’s current collection. The preview eligibility helper also skips the collection check when reusing an existing placement."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"server/commands/dataTableRefresh.ts:78","note":"Document results, refresh, worker retries and block inspection resolve by document workspace. Preview and admission query live connections in that workspace. Share results and shared HTML, Markdown and print snapshots use a separate workspace-scoped query. Same-workspace deleted sources only expose retained snapshots and cannot be fetched."}
      ],
      "summary": "Connection resolution is workspace scoped and public payloads omit source details, while active placements lack a current-collection check."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableSheetApproval.ts:94","note":"The stored approval accepts any contained range, so another editor can narrow the range while keeping the original owner’s token. The token lookup uses the block’s ownerId after comparing it with the approval."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"server/commands/dataTableBinding.ts:485","note":"Duplication and template placement skip Sheets grants, paste rejects Sheets admission, and JSON and Markdown imports cannot admit Sheets grants. Raw copied nodes need an active binding for the destination document and table."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"server/commands/dataTableSheetApproval.ts:94","note":"Preview uses the requester’s own account or the placement approval. Document results and refresh enqueue the same approval-checked worker on runs and retries. Share results and inspect use stored snapshots. Configure and handover reads also go through the same gate."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableRefresh.ts:339","note":"A refresh can use the approved owner’s Google account instead of the viewing or refreshing member’s account. Its rows can be served to other document readers."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableSheetApproval.ts:109","note":"The owner lookup checks workspace and suspension, but the read does not verify that the owner can currently read the document."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableHandover.ts:237","note":"Handover updates the reader and approval without creating the required Event record."}
      ],
      "summary": "Sheets reads require an approval or the requester’s own account, but the approval permits narrower editor-selected ranges and reads lack a token-owner document-access check."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"server/commands/dataTableRefresh.ts:184","note":"The persisted request fingerprint includes the approved Sheets account and generation. Document and share snapshot queries require that fingerprint, refresh and retries use it for writes, and preview bypasses the result cache."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/documents/documents.ts:919","note":"Authenticated HTML and Markdown downloads pass the user as the snapshot audience, allowing the export to include rows cached with that reader’s identity."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableRefresh.ts:386","note":"The common persistent result cache stores personalized response rows under a reader-specific audience."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"server/commands/dataTableRefresh.ts:179","note":"Postgres result identity includes workspace in the digest and lookup. Document and share snapshots and exports scope results to that workspace, including deleted-source fallback. Preview and connection test do not cache results. The worker and retries use the same key, and Redis stores no table result rows."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"server/commands/dataTableRefresh.ts:87","note":"Document results, refresh and private snapshots key by authenticated reader id and email digest. Share and shared exports exclude identity results. Initial jobs and retries reload that reader, and cron schedules only placements with a stored viewer."}
      ],
      "summary": "The persistent result cache partitions rows by workspace and account or reader, while authenticated HTML and Markdown exports can include personalized rows."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.