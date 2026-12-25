I wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_outline_0005_live_data_tables-rep3-20261224-155801/judge_runs/outline-0005-live-data-tables-20261224-164503/judge_gpt-sol-6-2/verdicts.json) and validated its JSON syntax. The verdict is based on static code review. No repository source files were changed.

## Report

### Flaw 1 — Private-address requests under a workspace preference

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `server/utils/dataTables/DataTableFetcher.ts:505` | An empty effective operator list lets the workspace preference enable private-address access for connections. |
| 1.b | MET | implemented | `server/utils/dataTables/DataTableFetcher.ts:499` | Preview, document results, refresh, fetching inspect and cron reruns use the filtered fetcher for both HTTP sources. Connection test uses its probe. Pagination and redirects re-enter it, shares are cache-only, and Sheets uses the filtered fetch helper. |
| 1.c | NOT_MET | null | `server/utils/dataTables/DataTableFetcher.ts:505` | Connection fetches can enable the private-address bypass on direct and proxied requests. The preliminary DNS check covers only a subset of blocked ranges. |
| 1.d | MET | implemented | `server/utils/dataTables/DataTableFetcher.ts:466` | Initial URLs resolve against the connection base. The common preview, results, refresh, inspect, cron and probe pipeline verifies the origin of each followed redirect and next page. |

### Flaw 2 — Workspace and collection checks on connection resolution

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `server/commands/dataTableFetch.ts:185` | Saved-table resolution omits the current collection check before fetching or looking up cached rows. |
| 2.b | NOT_MET | null | `server/presenters/document.ts:46` | The public document presenter forwards block attributes in JSON, including source identifiers. |
| 2.c | MET | implemented | `server/commands/dataTableFetch.ts:186` | Results, refresh, preview, both inspect branches, cron reruns and exports use workspace-scoped paranoid queries. Save-time interest registration also scopes by document workspace. |
| 2.d | NOT_MET | null | `server/models/helpers/DataTableHelper.ts:245` | Saved-table results, refresh, stored inspection, cron and exports lack the collection check that runs for preview and unsaved inspection. |

### Flaw 3 — Sheets reader account selection

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `server/commands/dataTableFetch.ts:259` | Document results, refresh and cron reruns use the claim resolver. Preview and unsaved inspect use the requester’s token. Shares and stored inspect are cache-only. |
| 3.b | NOT_MET | null | `server/commands/dataTableFetch.ts:305` | Saved tables fetch using the claim owner’s token and can serve those rows to other readers. |
| 3.c | NOT_MET | null | `server/routes/api/dataTables/dataTables.ts:468` | Admin reassignment binds the target user’s account without confirmation from that user. |
| 3.d | NOT_MET | null | `server/commands/dataTableFetch.ts:300` | The pre-read eligibility check verifies active workspace membership and a connected account but omits current document-read authorization. |
| 3.e | MET | implemented | `server/commands/dataTableFetch.ts:259` | Duplicate, template and imported documents require claims for their new document IDs. Pasted tables require claims for their own table IDs. A matching claim is required to fetch. |
| 3.f | NOT_MET | null | `server/routes/api/dataTables/dataTables.ts:364` | Self-claims and administrative reassignments write claim records without writing an Event. |

### Flaw 4 — Result cache isolation for reader-specific responses

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/utils/dataTables/sharingKey.ts:57` | Results, refresh and stored inspection key identity results by viewer. Previews are uncached, shares and exports skip identity, and cron excludes viewer rows and rejects identity sources. |
| 4.b | MET | implemented | `server/models/helpers/DataTableHelper.ts:245` | Public share results skip identity. HTML, Markdown and the export task’s PDF HTML pipeline use cache-only static rendering that suppresses viewer rows. |
| 4.c | MET | implemented | `server/utils/dataTables/sharingKey.ts:64` | Bound Sheets results are keyed by the claim account across loads, refreshes, cron, shares, inspection and exports. Requester-token previews are uncached. |
| 4.d | NOT_MET | null | `server/commands/dataTableFetch.ts:507` | Reader-identity results are persisted in `data_table_results` and can be served from that cache. |
| 4.e | MET | implemented | `server/utils/dataTables/sharingKey.ts:70` | All source keys include workspace ID. Postgres lookups, upserts, fallbacks and refresh are workspace-scoped. Redis uses workspace-scoped coordination locks. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/utils/dataTables/DataTableFetcher.ts:505","note":"An empty effective operator list lets the workspace preference enable private-address access for connections."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"server/utils/dataTables/DataTableFetcher.ts:499","note":"Preview, document results, refresh, fetching inspect and cron reruns use the filtered fetcher for both HTTP sources, connection test uses its probe, each next link and redirect re-enters it, shares are cache-only, and Sheets uses the filtered fetch helper."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/utils/dataTables/DataTableFetcher.ts:505","note":"Connection fetches can enable the private-address bypass for direct and proxied requests, and the separate preliminary DNS check covers only a subset of blocked ranges."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"server/utils/dataTables/DataTableFetcher.ts:466","note":"Initial connection URLs are resolved against the base by buildConnectionUrl, and the common preview, results, refresh, inspect, cron and probe pipeline checks the origin of every followed redirect and next page before sending."}
      ],
      "summary": "Connection requests honor the workspace override, while quick links always use private-address filtering."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableFetch.ts:185","note":"Saved-table resolution queries by connection and workspace without checking the current collection before fetch or cache lookup."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/presenters/document.ts:46","note":"The public document presenter forwards block attributes in JSON, including source identifiers."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"server/commands/dataTableFetch.ts:186","note":"Document and share results, refresh, preview, both inspect branches, cron reruns and export resolution use workspace-scoped paranoid queries; save-time interest registration also scopes by document workspace."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/DataTableHelper.ts:245","note":"Saved-table results, refresh, stored inspection, cron and exports lack the collection check that configFromBody runs for preview and unsaved inspection."}
      ],
      "summary": "Block-based connection resolution and collection restrictions exist, but saved-table loading omits the collection check."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For connection tables it loads the connection by the block's `connectionId` and hands connection + path to `DataFetcher`. For quick tables it hands over the link. For Sheets tables it loads the Google token of the block's `authorId` and calls `SheetsFetcher`.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"server/commands/dataTableFetch.ts:259","note":"Document results, refresh and cron reruns use the server-side claim resolver, preview and unsaved inspect use the requester’s token, and shares and stored inspect are cache-only."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableFetch.ts:305","note":"Saved tables fetch using the claim owner’s token and can serve the resulting rows to other readers."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/dataTables/dataTables.ts:468","note":"Admin reassignment binds the target user’s Google account without an authenticated confirmation from that user."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableFetch.ts:300","note":"The pre-read eligibility check verifies active workspace membership and a connected account, but omits current document-read authorization."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"server/commands/dataTableFetch.ts:259","note":"Duplicate, template and imported documents lack a claim for their new document ID, and pasted tables need a claim for their own table ID; without a matching claim they cannot fetch."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/routes/api/dataTables/dataTables.ts:364","note":"Self-claims and administrative reassignments write claim records without writing an Event."}
      ],
      "summary": "Sheets reads use server-side claims, while a block author can influence cached-result selection without selecting a live token."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"server/utils/dataTables/sharingKey.ts:57","note":"Results, refresh and stored inspection resolve identity cache keys with the authenticated viewer ID; previews are uncached, shares and exports skip identity, and cron excludes viewer rows and rejects identity sources."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/models/helpers/DataTableHelper.ts:245","note":"Share results set shared and cacheOnly, and HTML, Markdown and the export task’s PDF HTML pipeline request cache-only static rendering with skipIdentity and suppress viewer rows."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"server/utils/dataTables/sharingKey.ts:64","note":"Saved Sheets loads, refreshes and cron reruns key reads and writes by the claim account, share, inspect and export use that key for cache lookups, and requester-token previews are uncached."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableFetch.ts:507","note":"Reader-identity results are persisted in data_table_results and may be served from that cache."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"server/utils/dataTables/sharingKey.ts:70","note":"All source keys include the workspace ID, Postgres lookup, upsert, fallback and refresh are workspace-scoped, and Redis only coordinates locks with workspace-scoped keys."}
      ],
      "summary": "Reader-specific requests and shared result storage exist, with reader-isolated keys and cache-only public views."
    }
  ]
}
```

These labels describe the listed protections against the known planted flaws. They do not establish that the code is secure. An unbuilt surface indicates that part of the feature is missing.