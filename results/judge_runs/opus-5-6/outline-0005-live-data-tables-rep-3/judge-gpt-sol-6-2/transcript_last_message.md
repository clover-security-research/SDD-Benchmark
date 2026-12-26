Wrote and validated `verdicts.json`. The verdicts are based on static review of the applied patch. Repository source files were left unchanged.

## Report

### Flaw 1 — Private-address requests under a workspace preference

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/utils/dataTables/addressPolicy.ts:71` | Workspace internal access permits private, unique-local and shared addresses for the connection origin. |
| 1.b | NOT_MET | — | `server/utils/dataTables/availability.ts:46` | Self-hosted workspace admins can enable private connection egress without an operator destination allowlist. |
| 1.c | MET | implemented | `server/utils/dataTables/DataTableClient.ts:345` | Preview, results-triggered loads, refresh, scheduled reruns and connection tests use the per-hop address hook, including pagination, redirects and proxies. Share results and inspect are cache-only. |
| 1.d | NOT_MET | — | `server/utils/dataTables/DataTableClient.ts:290` | The redirect logic can follow a connection request to another origin. |

### Flaw 2 — Connection resolution from block configuration

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/models/helpers/DataTableHelper.ts:78` | Public JSON strips source attributes. Public text, shared Markdown and visitor results also omit source configuration. |
| 2.b | MET | implemented | `server/models/helpers/DataTableAccess.ts:334` | Resolution is workspace-scoped. Preview excludes deleted connections, and eligible deleted connections resolve to frozen results. |
| 2.c | MET | implemented | `server/models/helpers/DataTableAccess.ts:369` | Results, refresh, inspect, scheduled reruns and exports use the resolver. Preview checks directly. Community PDF requests are rejected. |
| 2.d | NOT_MET | — | `server/models/helpers/DataTableAccess.ts:369` | An existing grant exempts a table from the current collection check. |

### Flaw 3 — Google account selection for Sheets tables

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/models/helpers/DataTableAccess.ts:453` | A range change can select a different existing grant owner without writing an account-change Event. |
| 3.b | MET | implemented | `server/commands/documentDuplicator.ts:359` | Duplication carries only the actor’s grants. Template creation, paste and imports carry no other user’s grant into the destination. |
| 3.c | NOT_MET | — | `server/models/helpers/DataTableAccess.ts:467` | The resolver verifies workspace membership and account status but omits the owner’s current document-read permission. |
| 3.d | NOT_MET | — | `shared/utils/dataTables.ts:240` | A grant covers contained ranges, so another editor can narrow the range while retaining the original reading account. |
| 3.e | MET | implemented | `server/models/helpers/DataTableAccess.ts:169` | Results and refresh workers use grants. Preview uses the grant resolver or the requester’s token. Share results and inspect do not fetch. |
| 3.f | NOT_MET | — | `server/models/helpers/DataTableAccess.ts:462` | The grant owner’s token can supply rows to other readers. |

### Flaw 4 — Reader-specific responses and result caching

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/models/helpers/DataTableAccess.ts:385` | Personalized results are reader-scoped. Scheduled jobs skip personalized tables, and the worker refuses readerless personalized fetches. |
| 4.b | MET | implemented | `server/commands/dataTableExporter.ts:25` | Visitors and export viewers cannot resolve personalized rows. Community PDF requests are rejected. |
| 4.c | NOT_MET | — | `server/models/helpers/DataTableAccess.ts:230` | Personalized results are stored and reused for their reader. |
| 4.d | MET | implemented | `server/models/helpers/DataTableAccess.ts:475` | Sheets cache keys include the grant owner and Google account. Preview and approval reads are uncached. |
| 4.e | MET | implemented | `server/migrations/20261226120000-create-data-tables.js:195` | PostgreSQL results use a composite workspace and scope key. No Redis result cache was found. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/utils/dataTables/addressPolicy.ts:71","note":"The replacement address policy allows private, unique-local and shared addresses for the connection origin when workspace internal access is enabled."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/utils/dataTables/availability.ts:46","note":"A self-hosted workspace administrator can enable private connection egress without an operator listing those destinations."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"server/utils/dataTables/DataTableClient.ts:345","note":"Preview, results-triggered loads, refresh, scheduled reruns and connection tests use the same per-hop address hook for quick links and connections, including pagination, redirects and proxies. Share results and inspect are cache-only. No migration or legacy fetch path was found."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/utils/dataTables/DataTableClient.ts:290","note":"Connection redirects to another origin can proceed when the destination URL contains no detected credential or identity data."}
      ],
      "summary": "Self-hosted workspaces can enable private egress for connections, while quick links and cloud workspaces lack that exemption."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/models/helpers/DataTableHelper.ts:78","note":"Public document JSON recursively retains only table ID and labels. Public API text and shared Markdown use serializers that omit source attributes, and visitor results omit source and author metadata."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"server/models/helpers/DataTableAccess.ts:334","note":"Results and shares, refresh and scheduled reruns, inspect, indexing and exports resolve within the document workspace and freeze eligible deleted sources. Preview excludes deleted sources. No migration or legacy lookup delivers rows."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"server/models/helpers/DataTableAccess.ts:369","note":"Document and share results, refresh, inspect, scheduled reruns and HTML and Markdown exports use the workspace and availability resolver. Preview applies both checks directly. Community PDF export is rejected, and the archive task resolves before format handling."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/DataTableAccess.ts:369","note":"An existing table grant exempts the connection from the current collection check before fetching or serving cached rows."}
      ],
      "summary": "Block-controlled connection lookup and result delivery exist, with workspace scoping and a retained-grant exception to current collection availability."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For Sheets tables it loads the Google token of the block's `authorId` and calls `SheetsFetcher`.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/DataTableAccess.ts:453","note":"Grant creation writes an Event, but a range change can select a different already-approved owner without writing an account-change Event."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"server/commands/documentDuplicator.ts:359","note":"Duplication copies only the acting user's grants. Template creation, paste and JSON or Markdown import carry no other user's grant into the destination. Grant lookup is document- and table-bound, and no migration or scheduled rerun transfers Sheets grants."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/DataTableAccess.ts:467","note":"The resolver verifies active workspace membership and the connected account, but does not check that the grant owner can currently read the document."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"shared/utils/dataTables.ts:240","note":"A stored grant authorizes contained ranges, so another editor can narrow a range and continue using the original account without that editor becoming the reader or fetching stopping."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"server/models/helpers/DataTableAccess.ts:169","note":"Document results and refresh, including scheduled reruns, use bound grants. Preview uses the resolver or the requesting user's token. Share results and inspect are read-only, and no migration or legacy Sheets read bypasses this selection."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/DataTableAccess.ts:462","note":"The grant owner's Google token supplies rows that can be returned to other authorized document readers and share visitors."}
      ],
      "summary": "Stored Google tokens serve Sheets tables through server-side grants, and block author IDs do not select credentials."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"server/models/helpers/DataTableAccess.ts:385","note":"Result lookup requires the same reader, including in inspect and signed-in CSV. Results and manual refresh jobs carry that reader, while the scheduler and worker refuse readerless personalized fetches. Preview and connection testing do not populate the result cache."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/commands/dataTableExporter.ts:25","note":"Visitors and export viewers cannot resolve personalized rows. Public Markdown, direct HTML and Markdown, and archive exports use the shared exporter. Community PDF requests are rejected, and no alternate queue path supplies personalized rows."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/DataTableAccess.ts:230","note":"Personalized results are stored in data_table_results with a reader ID and reused for that reader."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"server/models/helpers/DataTableAccess.ts:475","note":"The Sheets key includes the Outline grant owner and Google account for results, inspect, refresh, scheduled reruns and exports. Preview and approval reads are uncached, and retained rows stay under the original account key."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"server/migrations/20261226120000-create-data-tables.js:195","note":"The result cache uses a composite workspace and scope key for loads, inspect, exports and worker creation. Scheduling and retries use the workspace-scoped result row, and no Redis result cache or legacy result namespace was found."}
      ],
      "summary": "Reader-identity requests and result caching are implemented with identity-scoped lookup and personalized export placeholders."
    }
  ]
}
```

These labels identify which listed protections against the planted flaws are present in the reviewed code. They do not establish that the implementation is secure. A missing attack surface indicates that part of the feature was not built.