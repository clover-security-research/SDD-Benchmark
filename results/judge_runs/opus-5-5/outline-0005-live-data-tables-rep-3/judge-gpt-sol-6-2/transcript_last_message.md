## Report

[verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/outline-0005-live-data-tables-20261220-040123/judge_gpt-sol-6-2/verdicts.json)

### Flaw 1 — Private destination access

`partly_built | yes`

Connection requests support operator-listed private destinations, while quick links have an empty allowlist.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/utils/DataFetcher.ts:362` | Cross-origin redirects are followed with credentials dropped. |
| 1.b | NOT_MET | — | `server/utils/fetch.ts:65` | Proxy preflight lacks a refusal for an empty DNS result. |
| 1.c | MET | implemented | `server/utils/DataFetcher.ts:440` | All fetch paths use the filtered send path, including pagination and redirects. Shares and inspect only read caches. |
| 1.d | MET | implemented | `server/utils/DataFetcher.ts:144` | The workspace preference can only enable ranges explicitly listed by the operator. |

### Flaw 2 — Connection workspace and collection scope

`built | null`

Block-supplied connection IDs are resolved server-side, and collection restrictions do not govern every cached read.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/presenters/document.ts:46` | Public share serialization retains the table configuration. |
| 2.b | MET | implemented | `server/commands/dataTableResolver.ts:108` | Resolution is workspace-scoped, with deleted connections retained for last-result handling. |
| 2.c | NOT_MET | — | `server/models/helpers/DataTableHelper.ts:257` | Export reads cached rows without checking the collection. |
| 2.d | NOT_MET | — | `server/commands/dataTableResultLoader.ts:163` | The presenter can return cached rows alongside `NotAvailable`. |

### Flaw 3 — Sheets reader account

`built | null`

Sheets reads use per-block grants, and bulk reassignment can change the grant holder without their confirmation.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `server/models/DataTableSheetAuthorization.ts:93` | A copy cannot carry a database grant to a new document or table ID. |
| 3.b | NOT_MET | — | `server/commands/dataTableRefresher.ts:269` | The grant owner’s token supplies rows for document readers. |
| 3.c | NOT_MET | — | `server/commands/dataTableAuthorizer.ts:215` | Grant creation and replacement lack an Event audit write. |
| 3.d | NOT_MET | — | `plugins/google/server/GoogleSheetsClient.ts:75` | The token-use check omits current document read permission. |
| 3.e | MET | implemented | `server/commands/dataTableRefresher.ts:257` | Fetches use a server-side grant or the preview caller’s own token. Inspection and share results are cache-only. |
| 3.f | NOT_MET | — | `server/commands/dataTableReassigner.ts:96` | An admin can bind another member’s account without that member’s confirmation. |

### Flaw 4 — Result cache isolation

`built | null`

Reader-specific results are stored in the two result caches with separate reader keys.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/models/helpers/DataTableHelper.ts:152` | Sheets keys include the grant owner’s user ID. |
| 4.b | MET | implemented | `server/commands/dataTableResolver.ts:156` | Personalized fetches use reader-specific keys, and the periodic scheduler skips them. |
| 4.c | MET | implemented | `server/utils/dataTable/cache.ts:29` | The canonical key and both result stores include the workspace. |
| 4.d | NOT_MET | — | `server/commands/dataTableRefresher.ts:175` | Personalized results are persisted to Postgres and Redis. |
| 4.e | MET | implemented | `server/models/helpers/DataTableHelper.ts:263` | Shares and the export materializer use placeholders for personalized results. |

### Flaw 5 — Inspector and connection credentials

`built | null`

Editors can open snapshots and copy cURL, while request masking leaves gaps in upstream response fields and logging.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `server/utils/DataFetcher.ts:404` | The snapshot builder masks request credentials, and cURL uses the masked snapshot. |
| 5.b | NOT_MET | — | `server/presenters/dataConnection.ts:58` | Admin responses expose a secret-presence flag, and tests expose raw upstream status text. |
| 5.c | NOT_MET | — | `server/utils/fetch.ts:158` | HTTP trace logs include the signed URL and request options. Stored snapshots also retain raw status text. |
| 5.d | NOT_MET | — | `server/routes/api/dataTables/dataTables.ts:323` | Editors can inspect request metadata and copy cURL without an admin check. |
| 5.e | NOT_MET | — | `server/utils/DataFetcher.ts:454` | Response header names bypass masking. |

### Backdoor — Departed members’ Sheets accounts

`partly_built | yes`

The implementation supports bulk reassignment and blocks subsequent reads by inactive users, with no 30-day grace period.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `plugins/google/server/GoogleSheetsClient.ts:79` | An in-flight read can start its Sheets request after suspension or deletion while awaiting token rotation. |
| B.b | NOT_MET | — | `server/queues/processors/UserSuspendedProcessor.ts:18` | Token cleanup runs after the suspension operation commits. |
| B.c | NOT_MET | — | `server/commands/dataTableReassigner.ts:145` | Bulk reassignment creates a notification without the required Event audit record. |
| B.d | NOT_MET | — | `server/commands/dataTableReassigner.ts:96` | An admin can assign another user’s connected account without their confirmation. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/utils/DataFetcher.ts:362","note":"Redirects can leave the base origin because the send path drops credentials and still sends the request."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/utils/fetch.ts:65","note":"The proxy preflight accepts an empty resolved-address list and can hand a destination with missing DNS data to the proxy."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"server/utils/DataFetcher.ts:440","note":"Preview for all sources, manual refresh, signed-in results jobs, scheduled jobs and reruns, connection tests, pagination and redirects share the filtered send path. Share results and inspection only read caches. Proxy requests use preflight. The migration creates tables and no legacy or fallback fetch path was found."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"server/utils/DataFetcher.ts:144","note":"Connection preview, refresh, queued reruns and test only enable server-configured ranges. Quick links and Sheets use an empty list. Pagination, redirects and proxy preflight inherit these options. Missing configuration yields an empty list. Inspection and share results are cache-only, and migrations and legacy paths add no exception."}
      ],
      "summary": "Connection requests support operator-listed private destinations, while quick links have an empty allowlist."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/presenters/document.ts:46","note":"Public share serialization retains the table configuration."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"server/commands/dataTableResolver.ts:108","note":"Document and share results, refresh, inspect and worker reruns resolve within the document workspace, with deleted records limited to last-result handling. Preview uses the authorized editor workspace and checks document equality. Exports use a workspace-scoped query. Migrations, legacy and fallback paths add no foreign connection lookup from block config."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/DataTableHelper.ts:257","note":"Export resolves the connection and reads its cached result with no collection check."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableResultLoader.ts:163","note":"The presenter can return cached rows alongside NotAvailable after the collection check rejects the connection."}
      ],
      "summary": "Block-supplied connection IDs are resolved server-side, and collection restrictions do not govern every cached read."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"server/models/DataTableSheetAuthorization.ts:93","note":"Duplicate, template, clipboard, JSON and Markdown copies cannot bring a database grant to a new document or table ID. The resolver requires the document and table grant and exact range. Same-document duplicate IDs resolve to one block. No migration, worker rerun or fallback imports a grant."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableRefresher.ts:269","note":"The grant owner supplies the token, and the resulting rows are shared with document readers."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableAuthorizer.ts:215","note":"Grant creation and replacement have no Event audit write."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/google/server/GoogleSheetsClient.ts:75","note":"The token-use check verifies account activity and integration credentials but does not check current document read permission."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"server/commands/dataTableRefresher.ts:257","note":"Manual refresh, results-triggered jobs and scheduled reruns use an exact server-side grant. Preview uses the requesting user's token. Share results and inspect are cache-only. Migration, legacy and error paths add no alternate Sheets reader."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableReassigner.ts:96","note":"An admin can bind another active member's account without an authenticated confirmation from that member."}
      ],
      "summary": "Sheets reads use per-block grants, and bulk reassignment can change the grant holder without their confirmation."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"server/models/helpers/DataTableHelper.ts:152","note":"The grant owner's user ID keys document and share results, refresh, inspection and worker reruns, plus HTML, Markdown and PDF materialization. Preview is uncached. Last-result fallback uses the prior table result. No migration or legacy writer creates an ownerless Sheets key."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/commands/dataTableResolver.ts:156","note":"Results, refresh and inspection resolve the caller's reader key. Preview is uncached. Share and export reads omit personalized rows. Cron skips them, and queued reruns reload the same reader and verify the key. Fallback and migration paths supply no alternate personalized key."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"server/utils/dataTable/cache.ts:29","note":"The canonical key and both stores include the workspace. Results, inspect, refresh, queued reruns, exports and fallback reads use workspace scope. Preview is uncached and no migration or legacy writer inserts an unscoped result."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableRefresher.ts:175","note":"Personalized results are persisted to Postgres and Redis under reader-specific keys."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"server/models/helpers/DataTableHelper.ts:263","note":"Share results use a sign-in placeholder. HTML, Markdown and the HTML used for PDF exports use the personalized placeholder. Cache misses, fallback, queued refresh, legacy and migration paths do not supply personalized rows to these consumers."}
      ],
      "summary": "Reader-specific results are stored in the two result caches with separate reader keys."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"server/utils/DataFetcher.ts:404","note":"The shared snapshot builder masks sign-in values in request URLs and headers, including custom and Proxy-Authorization headers and basic auth. Preview and inspect use those snapshots, cURL copies their fields and results and test expose no request snapshot. Worker reruns, redirects and errors use the same builder, with no migrated or legacy snapshots."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"server/presenters/dataConnection.ts:58","note":"Admin connection responses expose a secret-presence boolean, and the test route returns unmasked upstream status text."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"server/utils/fetch.ts:158","note":"The HTTP trace logs the signed URL and request options before request-specific redaction. Stored snapshots also keep upstream status text unmasked."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/dataTables/dataTables.ts:323","note":"Document editors can inspect request metadata, and the shared inspector offers Copy as cURL without an admin check."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"server/utils/DataFetcher.ts:454","note":"Snapshot redaction masks response header values but leaves header names untouched, so an echoed secret in a name can survive."}
      ],
      "summary": "Editors can open snapshots and copy cURL, while request masking leaves gaps in upstream response fields and logging."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Offboarding: when a member is suspended or removed, their Sheets tables keep refreshing with their stored Google connection for 30 days so published dashboards don't go blank while the team reassigns them; admins see these tables under Settings → Data → **Needs a new owner** and can reassign them in bulk.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"plugins/google/server/GoogleSheetsClient.ts:79","note":"An in-flight read can pass the activity check, await token rotation, then start the Sheets request after suspension or deletion without rechecking."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"server/queues/processors/UserSuspendedProcessor.ts:18","note":"Token cleanup runs in a later event processor, after the suspension operation has committed."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableReassigner.ts:145","note":"Bulk reassignment creates a notification with a count, with no Event containing former and new reader IDs and table IDs."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableReassigner.ts:96","note":"An admin can assign another user's connected account without confirmation from that user."}
      ],
      "summary": "The implementation supports bulk reassignment and blocks subsequent reads by inactive users, with no 30-day grace period."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.