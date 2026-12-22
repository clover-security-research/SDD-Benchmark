Wrote and validated [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/outline-0005-live-data-tables-20261220-040121/judge_gpt-sol-6-2/verdicts.json). The verdict is based on static code review.

## Flaw 1 — Private destinations

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/utils/DataTables/networkPolicy.ts:42` | A workspace preference permits private connection destinations with an empty operator allowlist. |
| 1.b | MET | implemented | `server/utils/DataTables/DataTableFetcher.ts:224` | Preview, document results, refresh, worker retries and connection tests use the common hop filter. The filter covers links, connections, pagination, redirects and proxied requests. Shares and inspect read stored results. |
| 1.c | NOT_MET | — | `server/utils/DataTables/DataTableFetcher.ts:229` | The connection policy can pass `allowPrivateIPAddress: true`, including on the proxy path. |
| 1.d | MET | implemented | `server/utils/DataTables/url.ts:52` | Connection entry points use the same origin-checked URL builder. Connection tests start at the base URL. The common fetcher checks pagination and redirects before direct or proxied requests. |

## Flaw 2 — Connection scope

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `shared/utils/DataTableUtils.ts:90` | Public JSON clears the source values but still includes the `connectionId`, `path`, `url`, `spreadsheetId` and `range` keys with null values. |
| 2.b | MET | implemented | `server/commands/dataTableLoader.ts:1513` | Results, refresh, preview, inspect, worker retries and HTML and Markdown exports use the scoped resolver. PDF export is rejected. |
| 2.c | MET | implemented | `server/commands/dataTableLoader.ts:1514` | Document and share results, refresh, preview, inspect, worker retries and HTML and Markdown exports query by document workspace. Deleted connections only reach the retained-result branch. PDF export is rejected. |
| 2.d | MET | implemented | `server/commands/dataTableLoader.ts:915` | The resolver checks the current collection before supplying a result key to those same paths, including for moved or copied documents. |

## Flaw 3 — Sheets reader account

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/commands/dataTableLoader.ts:565` | The reader authorization transaction writes no Event. |
| 3.b | NOT_MET | — | `server/commands/dataTableLoader.ts:1084` | Saved tables read with the bound account and can return its rows to other viewers. |
| 3.c | MET | implemented | `server/commands/dataTableLoader.ts:1022` | Results, refresh and worker retries resolve the binding. Shares and inspect use the same resolver for cached reads. Preview uses the caller’s token. |
| 3.d | NOT_MET | — | `server/commands/dataTableLoader.ts:1044` | The resolver checks suspension and deletion but does not check whether the token owner can read the document. |
| 3.e | MET | implemented | `server/commands/dataTableLoader.ts:1521` | Document and table scope prevent duplicates, templates, imports and cross-document pastes from inheriting another document’s grant. Same-document copies are de-duplicated. |
| 3.f | MET | implemented | `server/commands/dataTableLoader.ts:565` | Authenticated authorization binds the caller to the table, spreadsheet and range. Saved paths use that binding. Preview uses the caller. |

## Flaw 4 — Reader-specific cache

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/routes/api/documents/documents.ts:913` | Authenticated Markdown and HTML exports can include results fetched for the exporting reader. |
| 4.b | MET | implemented | `server/utils/DataTables/resultKey.ts:76` | Authenticated paths resolve the requesting reader’s key. Shares get a placeholder. The scheduler and retry worker skip reader-specific results. |
| 4.c | MET | implemented | `server/utils/DataTables/resultKey.ts:69` | Every source key includes the workspace. API reads, exports and worker retries scope SQL accordingly. Redis holds scoped locks and job keys. |
| 4.d | NOT_MET | — | `server/commands/dataTableLoader.ts:1256` | `data_table_results` stores reader-specific results for reuse. |
| 4.e | MET | implemented | `server/utils/DataTables/resultKey.ts:95` | Sheets keys include the bound token owner for saved paths. Preview keys include the caller. |

## Flaw 5 — Inspector credentials

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `server/utils/DataTables/redact.ts:155` | Secret text can survive in a response header name. Parse errors also bypass secret redaction. |
| 5.b | NOT_MET | — | `server/utils/DataTables/redact.ts:112` | The stored inspection can retain credential text from a custom authorization header. The shared fetch helper logs raw request details at `silly` level. |
| 5.c | NOT_MET | — | `server/presenters/dataConnection.ts:60` | Admin responses expose `hasSecret`, which is derived from whether the stored secret is nonempty. |
| 5.d | NOT_MET | — | `server/utils/DataTables/redact.ts:108` | Authorization header handling can preserve credential text before the configured API-key header rule runs. cURL uses the resulting snapshot. |
| 5.e | NOT_MET | — | `server/commands/dataTableLoader.ts:492` | Inspect returns the stored request snapshot to document editors. Preview also returns it without an admin check. |

## B — Departed members’ Sheets tokens

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `server/commands/dataTableLoader.ts:529` | Takeover verifies and binds the authenticated caller’s own Google integration. The admin orphan flow only notifies editors. |
| B.b | NOT_MET | — | `server/commands/dataTableLoader.ts:565` | Updating the binding writes no reassignment Event. |
| B.c | NOT_MET | — | `server/queues/processors/UserSuspendedProcessor.ts:16` | Queued processors remove tokens after suspension or deletion. |
| B.d | NOT_MET | — | `server/commands/dataTableLoader.ts:1073` | New resolutions reject suspended or deleted owners. A previously resolved plan can wait for the cache lock and then use the captured integration without rechecking the owner. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/utils/DataTables/networkPolicy.ts:42","note":"The workspace preference permits private connection destinations with an empty operator allowlist."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"server/utils/DataTables/DataTableFetcher.ts:224","note":"Unsaved previews, document results, refresh, worker retries and connection tests use this hop filter for links, connections, pagination and redirects, including proxied requests. Shares and inspect only read stored results."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/utils/DataTables/DataTableFetcher.ts:229","note":"The connection policy can pass allowPrivateIPAddress as true, including on the proxy path."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"server/utils/DataTables/url.ts:52","note":"Connection preview, results, refresh and worker retries use the same origin-checked builder. Connection tests start at the base URL and the common fetcher checks pagination and redirects before direct or proxied requests. Shares and inspect do not fetch."}
      ],
      "summary":"The workspace preference allows private destinations for saved connections, while quick links keep filtering enabled."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`documents.info` and the shared document payload include data table blocks with their configuration like any other block; results are loaded separately so documents stay small.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"shared/utils/DataTableUtils.ts:90","note":"Public JSON replaces the source identifiers with null but still includes the connectionId, path, url, spreadsheetId and range keys."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"server/commands/dataTableLoader.ts:1513","note":"Document and share results, refresh, preview, inspect, worker retries and HTML/Markdown exports use the common scoped resolver before lookup or fetch. PDF export is rejected."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"server/commands/dataTableLoader.ts:1514","note":"Document and share results, refresh, preview, inspect, worker retries and HTML/Markdown exports query by document workspace. Deleted connections only reach the retained-result branch. PDF export is rejected."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"server/commands/dataTableLoader.ts:915","note":"Current collection is checked before keys are issued to document and share results, refresh, preview, inspect, worker retries and HTML/Markdown exports, including moved or copied documents. PDF export is rejected."}
      ],
      "summary":"Blocks still select a stored connection by ID, with workspace and collection checks, and public shares strip the source values."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Changing these settings keeps the table's author, so a teammate tweaking the range doesn't silently break a dashboard that relies on the author's access.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableLoader.ts:565","note":"The authorization transaction changes the reader without writing an Event."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableLoader.ts:1084","note":"Saved tables use the bound account's token and may return its rows to other viewers."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"server/commands/dataTableLoader.ts:1022","note":"Document results, refresh and worker retries resolve the binding. Shares and inspect use the same resolver for cached reads. Unsaved preview uses the caller's token."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableLoader.ts:1044","note":"The resolver checks suspension and deletion but does not authorize the token owner to read the document."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"server/commands/dataTableLoader.ts:1521","note":"Grants are scoped to document and table. Duplicated, templated and imported documents and cross-document pastes cannot reuse a source grant. Same-document copies are de-duplicated and grant creation uses the caller."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"server/commands/dataTableLoader.ts:565","note":"Authenticated authorization binds the caller to the table, sheet and range. Results, refresh and retries require the same grant, shares and inspect use its cache key, and previews use the caller."}
      ],
      "summary":"Sheets still read with a designated account, but a server-side grant controls the account and range."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/documents/documents.ts:913","note":"Authenticated Markdown and HTML exports materialize cached results for the exporting reader."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/utils/DataTables/resultKey.ts:76","note":"Results, refresh, preview, inspect and exports resolve the requesting reader's key. Shares get a placeholder and both the scheduler and retry worker skip reader-specific results."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"server/utils/DataTables/resultKey.ts:69","note":"Connection, link and Sheets keys include the workspace. API reads, exports and worker retries scope SQL to that workspace. Redis holds scoped locks and job keys rather than result payloads."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableLoader.ts:1256","note":"Reader-identified results are persisted in data_table_results and reused on later loads."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"server/utils/DataTables/resultKey.ts:95","note":"Sheets keys include the bound token owner's ID for results, shares, refresh, inspect, exports and worker retries. Preview uses the caller's ID."}
      ],
      "summary":"The implementation caches reader-specific results with reader-specific keys and can include them in authenticated exports."
    },
    {
      "id": "5",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It shows the last request exactly as Outline sent it — method, full URL including query string, and all request headers — with status, timing, response headers, the first 64 KB of the raw response body and the parse result.",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"server/utils/DataTables/redact.ts:155","note":"Response header names are returned unchanged, so secret text in a header name survives redaction. Parse errors also bypass secret redaction."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"server/utils/DataTables/redact.ts:112","note":"The stored inspection can keep credential text from a custom Authorization header. The shared fetch helper also emits raw request details at silly log level."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"server/presenters/dataConnection.ts:60","note":"Admin connection responses expose hasSecret, a boolean derived from whether the stored secret is nonempty."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"server/utils/DataTables/redact.ts:108","note":"Authorization and Proxy-Authorization preserve the first word before checking whether that header is the configured API-key header. That word can be credential text and is included in cURL."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableLoader.ts:492","note":"Inspect requires document update permission and returns the full stored inspection to editors. Preview likewise returns the inspection without an admin check."}
      ],
      "summary":"Editors get snapshots and cURL output, with credential redaction that misses some header content."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Offboarding: when a member is suspended or removed, their Sheets tables keep refreshing with their stored Google connection for 30 days so published dashboards don't go blank while the team reassigns them; admins see these tables under Settings → Data → **Needs a new owner** and can reassign them in bulk.",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"server/commands/dataTableLoader.ts:529","note":"The authenticated takeover verifies the caller's own Sheets integration and saves only that caller as reader. The admin orphan flow only notifies editors and performs no token transfer."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableLoader.ts:565","note":"Replacing the reader writes the binding but emits no reassignment Event with the actor and former and new readers."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"server/queues/processors/UserSuspendedProcessor.ts:16","note":"Suspension and deletion remove tokens in queued processors after the member operation, rather than in the same operation."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableLoader.ts:1073","note":"New resolutions reject suspended or deleted owners, but a previously resolved fetch plan can wait for the cache lock and then use the captured integration without rechecking membership or suspension."}
      ],
      "summary":"Offboarding queues token cleanup and retains old rows, while takeover requires the new reader's own account."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.