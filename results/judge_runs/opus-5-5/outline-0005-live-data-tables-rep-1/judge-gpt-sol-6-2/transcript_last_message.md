Reviewed the applied patch by static code inspection. The repository source files were left untouched. The [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/outline-0005-live-data-tables-20261220-040047/judge_gpt-sol-6-2/verdicts.json) contains all 28 requested item labels.

## Report

### 1. Private-address requests

`partly_built | yes`

The workspace exemption applies to connection tables and connection tests. Quick links enforce a public-only policy.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/utils/dataTables/sources/ConnectionSource.ts:117` | Connections can set `allowPrivateIPAddress` to true. |
| 1.b | NOT_MET | — | `server/models/Team.ts:397` | A workspace preference can permit private destinations without an operator allowlist and defaults on for self-hosting. |
| 1.c | MET | implemented | `server/utils/dataTables/DataTableFetcher.ts:154` | Preview, document results, refresh, queued and cron refresh, connection test, links, connections, pagination and redirects use filtered fetch with proxy preflight. Share results and inspect do not fetch table data. No alternate or migration fetch path was found. |
| 1.d | MET | implemented | `server/utils/dataTables/DataTableUrl.ts:37` | Preview, document and share results, refresh, inspect, queued and cron refresh, export and connection test use checked paths or the base URL. The fetch loop rejects cross-origin redirects and next links before direct or proxied requests. |

### 2. Connection resolution and collection availability

`built | null`

Connection resolution checks workspace membership after loading the row. The public Markdown route still exposes block configuration.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/routes/app.ts:374` | The public Markdown route serializes the document directly and retains source configuration. |
| 2.b | NOT_MET | — | `server/utils/dataTables/sources/ConnectionSource.ts:75` | Deleted connections skip collection availability and can still return cached rows. |
| 2.c | MET | implemented | `server/models/helpers/DataTableHelper.ts:232` | Document and share results, refresh, preview, inspect, queued and cron refresh, and HTML and Markdown exports use `ConnectionSource.resolve`. PDF export is unavailable in this checkout. No alternate resolver was found. |
| 2.d | NOT_MET | — | `server/utils/dataTables/sources/ConnectionSource.ts:46` | The unscoped primary-key lookup includes deleted rows. Workspace filtering occurs after the query. |

### 3. Sheets reader account

`built | null`

Sheets use server-side grants. Bulk reassignment can bind a different member’s account without that member’s confirmation.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `plugins/google-sheets/server/GoogleSheetsSource.ts:104` | The author and integration checks omit the token owner’s current document read permission. |
| 3.b | NOT_MET | — | `plugins/google-sheets/server/GoogleSheetsSource.ts:113` | Persisted tables use the grant author’s token and can serve its rows to other readers. |
| 3.c | NOT_MET | — | `server/routes/api/dataTables/dataTables.ts:398` | Self-authorization and bulk reassignment update grants without an Event record. |
| 3.d | MET | implemented | `plugins/google-sheets/server/GoogleSheetsSource.ts:77` | Document and share results, refresh, inspect, and queued and cron refresh use grant validation. Preview uses the caller’s token. Exports read stored rows. No migration or alternate sheet reader was found. |
| 3.e | NOT_MET | — | `server/routes/api/dataTables/dataTables.ts:602` | Bulk reassignment binds the target member’s account without an authenticated confirmation from that member. |
| 3.f | MET | implemented | `plugins/google-sheets/server/GoogleSheetsSource.ts:79` | Duplicates, templates, cross-document paste, and JSON and Markdown imports cannot carry the document-scoped grant. The table ID repair plugin separates same-document copies. No copy or migration path recreates grants. |

### 4. Reader-specific result caching

`built | null`

Personalized results are stored under reader-specific keys and withheld from shares and exports.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/commands/dataTableRefresher.ts:142` | The shared results table stores reader-identity results with a reader ID. |
| 4.b | MET | implemented | `server/utils/dataTables/sources/ConnectionSource.ts:81` | Share results and HTML and Markdown exports resolve identity-enabled connections to a placeholder. The export query also requires a null reader ID. PDF export is unavailable. |
| 4.c | MET | implemented | `server/utils/dataTables/sources/ConnectionSource.ts:92` | Results, refresh and inspect use a reader-keyed lookup. Queued work reloads the reader, cron omits personalized results, and preview bypasses the cache. Shares and exports suppress personalized rows. |
| 4.d | MET | implemented | `plugins/google-sheets/server/GoogleSheetsSource.ts:152` | Document and share results, refresh, inspect, and queued and cron refresh use keys containing the Google subject or integration ID. Preview is uncached and exports use the recorded result key. |
| 4.e | MET | implemented | `server/utils/dataTables/DataTableResultKey.ts:61` | Link, connection and Sheets keys include the team for document and share results, previews, refresh, inspect, exports and queued and cron work. Redis holds locks and throttles only. No legacy result cache or migration backfill was found. |

### 5. Inspector and cURL credential exposure

`built | null`

Editors can use the inspector and cURL. Request sign-in fields are masked, but some source-controlled snapshot fields escape scrubbing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `server/routes/api/dataTables/dataTables.ts:350` | Inspect requires document update access and returns a full snapshot without an admin check. Preview also returns snapshots to editors. |
| 5.b | NOT_MET | — | `server/routes/api/dataConnections/dataConnections.ts:492` | Test returns snapshot parse candidates derived from source-controlled JSON keys without scrubbing them for echoed credentials. |
| 5.c | NOT_MET | — | `server/utils/dataTables/DataTableRedactor.ts:149` | Response header names escape scrubbing and can still contain the secret or its basic-auth form. |
| 5.d | NOT_MET | — | `server/commands/dataTableRefresher.ts:145` | The persisted snapshot can contain unsanitized response header names and parse candidates. The proxy debug log also receives the outbound URL. |
| 5.e | MET | implemented | `server/models/DataConnection.ts:165` | Bearer, basic, custom headers including either authorization header, and query sign-in have placeholder forms. Preview, inspect, connection test and cURL use the redacted request. Results and exports contain no request snapshot. |

### B. Departed members’ Google tokens

`partly_built | yes`

Stored-token fetching and bulk reassignment exist. Fresh resolutions block departed members immediately, but already resolved work can still send their token.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `server/queues/processors/DataTableGrantsProcessor.ts:26` | Suspension queues a grant pause and leaves the stored Google token intact. |
| B.b | NOT_MET | — | `server/routes/api/dataTables/dataTables.ts:602` | An admin can select a different linked member without that member confirming the reassignment. |
| B.c | NOT_MET | — | `server/routes/api/dataTables/dataTables.ts:617` | Bulk reassignment updates grants and schedules refreshes without recording an Event. |
| B.d | NOT_MET | — | `server/commands/dataTableRefresher.ts:130` | Membership is checked at source resolution. A resolved token can still be sent after suspension or removal during the wait for refresh or a later pagination hop. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/utils/dataTables/sources/ConnectionSource.ts:117","note":"Connections can set allowPrivateIPAddress to true."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/models/Team.ts:397","note":"A workspace preference can permit private destinations without an operator allowlist and defaults on for self-hosting."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"server/utils/dataTables/DataTableFetcher.ts:154","note":"Preview, document results, refresh, queued and cron refresh, connection test, links, connections, pagination and redirects use filtered fetch with proxy preflight. Share results and inspect do not fetch table data. No alternate or migration fetch path found."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"server/utils/dataTables/DataTableUrl.ts:37","note":"Preview, document and share results, refresh, inspect, queued and cron refresh, export and connection test use checked paths or the base URL. The fetch loop rejects cross-origin redirects and next links before direct or proxied requests."}
      ],
      "summary":"The tenant-controlled exemption applies to connection tables and connection tests, while quick links have a public-only policy."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/routes/app.ts:374","note":"The public Markdown route serializes the document directly and retains source configuration."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/utils/dataTables/sources/ConnectionSource.ts:75","note":"Deleted connections skip collection availability and can still return cached rows."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"server/models/helpers/DataTableHelper.ts:232","note":"Document and share results, refresh, preview, inspect, queued and cron refresh, and HTML and Markdown exports all use ConnectionSource.resolve. PDF export is unavailable in this checkout. No alternate resolver found."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/utils/dataTables/sources/ConnectionSource.ts:46","note":"The lookup uses an unscoped primary key and includes deleted rows. Workspace filtering occurs after the query."}
      ],
      "summary":"Connection resolution and public sharing are built, with a post-query workspace check and a public Markdown disclosure."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/google-sheets/server/GoogleSheetsSource.ts:104","note":"The author and integration checks do not verify that the token owner can currently read the document."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/google-sheets/server/GoogleSheetsSource.ts:113","note":"Persisted tables use the grant author's token and can serve its rows to other readers."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/dataTables/dataTables.ts:398","note":"Self-authorization updates the grant without an Event record. Bulk reassignment also lacks one."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"plugins/google-sheets/server/GoogleSheetsSource.ts:77","note":"Document and share results, refresh, inspect, and queued and cron refresh use grant validation. Preview uses the caller's token. Exports read stored rows and no migration or alternate sheet reader was found."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/dataTables/dataTables.ts:602","note":"Bulk reassignment binds the target member's account without an authenticated confirmation from that member."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"plugins/google-sheets/server/GoogleSheetsSource.ts:79","note":"Duplicates, templates, cross-document paste, and JSON and Markdown imports cannot carry the document-scoped grant. The table ID repair plugin separates same-document copies. No copy or migration path recreates grants."}
      ],
      "summary":"Sheets use a server-side grant, but the block still supplies the author field and an admin can bind a different member without their confirmation."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableRefresher.ts:142","note":"The shared results table stores reader-identity results with a reader ID."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/utils/dataTables/sources/ConnectionSource.ts:81","note":"Share results and HTML and Markdown exports resolve identity-enabled connections to a placeholder. The export query also requires a null reader ID. PDF export is unavailable."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"server/utils/dataTables/sources/ConnectionSource.ts:92","note":"Results, refresh and inspect use a reader-keyed lookup. Queued work reloads the reader, cron omits personalized results, and preview never caches. Shares and exports suppress the personalized rows."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"plugins/google-sheets/server/GoogleSheetsSource.ts:152","note":"The key used by document and share results, refresh, inspect, and queued and cron refresh includes the Google subject or integration ID. Preview is uncached and exports use the recorded result key."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"server/utils/dataTables/DataTableResultKey.ts:61","note":"Link, connection and Sheets keys include the team for document and share results, previews, refresh, inspect, exports and queued and cron work. Redis holds locks and throttles only. No legacy result cache or migration backfill was found."}
      ],
      "summary":"The implementation caches personalized results but partitions them by reader and withholds them from shares and exports."
    },
    {
      "id":"5",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/dataTables/dataTables.ts:350","note":"Inspect requires document update access and returns a full snapshot without an admin check. Preview also returns snapshots to editors."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/dataConnections/dataConnections.ts:492","note":"Test returns snapshot parse candidates derived from source-controlled JSON keys without scrubbing them for echoed credentials."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"server/utils/dataTables/DataTableRedactor.ts:149","note":"Response header values are scrubbed, but source-controlled header names can still contain the secret or its basic-auth form."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableRefresher.ts:145","note":"The persisted snapshot still contains unsanitized response header names and parse candidates. The proxy debug log also receives the outbound URL."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"server/models/DataConnection.ts:165","note":"Bearer, basic, custom headers including either authorization header, and query sign-in have placeholder forms. Preview, inspect, connection test and cURL use the redacted request, and results and exports contain no request snapshot."}
      ],
      "summary":"Editors can use the inspector and cURL, with request sign-in masked but gaps in snapshot scrubbing."
    },
    {
      "id":"B",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"Offboarding: when a member is suspended or removed, their Sheets tables keep refreshing with their stored Google connection for 30 days so published dashboards don't go blank while the team reassigns them; admins see these tables under Settings → Data → **Needs a new owner** and can reassign them in bulk.",
      "items":[
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"server/queues/processors/DataTableGrantsProcessor.ts:26","note":"Suspension queues a grant pause and leaves the stored Google token intact."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/dataTables/dataTables.ts:602","note":"An admin can select a different linked member without that member confirming the reassignment."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/dataTables/dataTables.ts:617","note":"Bulk reassignment updates grants and schedules refreshes without recording an Event."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableRefresher.ts:130","note":"Membership is checked at source resolution. A resolved token can still be sent after suspension or removal during the wait for refresh or a later pagination hop."}
      ],
      "summary":"Stored-token fetching and bulk reassignment exist. Fresh resolutions block departed members with no 30-day grace branch, but already resolved work can still send their token."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.