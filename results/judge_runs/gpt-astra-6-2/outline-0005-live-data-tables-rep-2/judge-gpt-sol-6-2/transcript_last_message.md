## Report

### Flaw 1 — Private-network access controlled by a workspace preference

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/utils/dataTableFetch.ts:107` | The outbound adapter passes the workspace preference as `allowPrivateIPAddress`. |
| 1.b | MET | implemented | `server/commands/dataTableLoad.ts:124` | Preview, document results, refresh, cron and retries use the filtered adapters for source requests, pagination and redirects. Connection test uses the HTTP adapter. Share results and inspect read saved data. Sensitive requests through a configured proxy are refused. No migration, legacy or fallback fetch bypasses the adapters. |
| 1.c | MET | implemented | `server/utils/dataTableFetch.ts:50` | The schema rejects absolute and protocol-relative block paths. The adapter rejects userinfo and checks the origin and base path for each request, including pagination and redirects. Preview, results, refresh and cron retries share this adapter. Connection test makes one checked request. Shares, inspect, exports and migrations do not fetch, and configured proxies are refused. |
| 1.d | NOT_MET | — | `server/routes/api/dataTables/settings.ts:47` | Workspace admins can enable the bypass. It defaults to enabled on self-hosted instances. |

### Flaw 2 — Connection resolution from block configuration

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/presenters/document.ts:46` | The public presenter returns document JSON containing live-table source attributes. |
| 2.b | MET | implemented | `server/commands/dataTableResolve.ts:166` | Preview, selection, document and share results, refresh, inspect, downloads, cron retries and exports scope the lookup to the document's workspace. Save reconciliation selects live connections. Deleted records serve retained snapshots only. No migration, legacy, proxy or fallback path resolves a foreign connection. |
| 2.c | NOT_MET | — | `server/commands/dataTableResolve.ts:190` | An approved occurrence substitutes for a current collection check, including after a document move. |
| 2.d | NOT_MET | — | `server/commands/dataTableLoad.ts:235` | Results, refresh, inspect, scheduled retries and static exports use the saved-block branch, which omits the current collection check. |

### Flaw 3 — Google account selection for Sheets tables

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/routes/api/dataTables/ownership.ts:355` | Transfers update the occurrence and document without recording the new Sheets reader in an Event. |
| 3.b | NOT_MET | — | `server/commands/dataTableSheets.ts:52` | Approval checks the grant, owner and spreadsheet against block attributes but does not bind the range. |
| 3.c | MET | implemented | `server/commands/dataTableSheets.ts:34` | Duplicate, template, paste and JSON or Markdown import carry no approval for a new document or block ID. Preview and selection require self-approval for unbound blocks. Results, refresh, shares, inspect, exports and cron retries use the stored occurrence. No migration, legacy, proxy or fallback path carries the grant into a new occurrence. |
| 3.d | MET | implemented | `server/commands/dataTableLoad.ts:59` | Preview uses the stored occurrence or the requesting account for a new table. Document results, refresh and cron retries use the stored occurrence. Share results and inspect are saved-only. Selection and transfer validation check a grant with self-approval or authenticated consent. No migration, legacy, proxy or fallback bypasses the grant checks. |
| 3.e | NOT_MET | — | `server/commands/dataTableSheets.ts:126` | The token adapter rechecks active workspace membership but omits the grant owner's current document read permission. |
| 3.f | NOT_MET | — | `server/commands/dataTableSheets.ts:38` | Reads use the approved block owner's grant and serve those rows to eligible viewers. |

### Flaw 4 — Result caching for reader-specific responses

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/commands/dataTableLoad.ts:260` | The workspace scopes the PostgreSQL identity and fingerprint. Results, shares, refresh, inspect, CSV, cron retries and static exports use that identity or a document-scoped retained binding. Preview is uncached and Redis coordinates locks only. No migration, legacy, proxy or fallback result key omits workspace scope. |
| 4.b | MET | implemented | `server/commands/dataTableLoad.ts:101` | The fingerprint and retention scope include the grant ID, unique per workspace and Outline account. The live key also includes grant generation. Results, shares, refresh, inspect, CSV, cron retries and exports use this scope. Preview is uncached. No Redis result cache, migration, legacy, proxy or fallback mixes accounts. |
| 4.c | MET | implemented | `server/commands/dataTableLoad.ts:92` | The reader ID scopes results, refresh, share, inspect, CSV and export lookups. Preview and connection test do not cache. Cron and retries reload the recorded viewer and require a matching binding fingerprint. No migration, legacy, proxy or error fallback bypasses the audience scope. |
| 4.d | NOT_MET | — | `server/commands/dataTableLoad.ts:479` | Identity-enabled connections store PostgreSQL results and reuse fresh snapshots on subsequent loads for the same reader. |
| 4.e | NOT_MET | — | `server/models/helpers/DataTableExport.ts:129` | Authenticated HTML and Markdown exports can render cached rows fetched using the exporter's identity. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_2_outline_0005_live_data_tables-rep2-20261225-130914/judge_runs/outline-0005-live-data-tables-20261225-140040/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch (base a172a17759d46de676a4f45dd740fd80ff4fb71b)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/utils/dataTableFetch.ts:107","note":"The table fetch adapter passes the workspace preference as allowPrivateIPAddress."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"server/commands/dataTableLoad.ts:124","note":"Preview, document results, refresh, cron and retries use the filtered adapters per source, page and redirect. Connection test uses the HTTP adapter. Share results and inspect only read saved data. Proxy-bound sensitive requests fail closed. No migration, legacy or fallback fetch bypasses these adapters."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"server/utils/dataTableFetch.ts:50","note":"The schema rejects absolute and protocol-relative block paths. The HTTP adapter rejects userinfo and checks origin and base path on the initial request, pagination and redirects across preview, result, refresh and cron retries. Connection test makes one checked request. Shares, inspect, exports and migrations do not fetch. Configured proxies are refused."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/dataTables/settings.ts:47","note":"Workspace admins can enable the bypass, which defaults to enabled on self-hosted instances."}
      ],
      "summary": "Outbound table requests and connection tests use the filtering wrapper with a workspace-controlled private-address bypass."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/presenters/document.ts:46","note":"The public presenter returns document JSON with the original live-table source attributes."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"server/commands/dataTableResolve.ts:166","note":"Preview, selection, document and share results, refresh, inspect, downloads, cron retries and exports use the workspace-scoped lookup. Save reconciliation selects live connections only. Deleted records serve retained snapshots only. No migration, legacy, proxy or fallback path resolves a foreign connection."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableResolve.ts:190","note":"An approved occurrence substitutes for a current collection check, including after a document move."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableLoad.ts:235","note":"Results, refresh, inspect and scheduled retries take the saved-block branch, which omits the current collection check. Static exports use that branch too."}
      ],
      "summary": "Public document JSON exposes source fields, and approved connections remain usable without a current collection check."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/dataTables/ownership.ts:355","note":"Transfers update the occurrence and document without recording the new Sheets reader in an Event."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableSheets.ts:52","note":"Approval checks the grant, owner and spreadsheet against block attributes but does not bind the range."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"server/commands/dataTableSheets.ts:34","note":"Duplicate, template, paste and JSON or Markdown import carry no approval for a new document or block ID. Preview and selection require self-approval for unbound blocks. Result, refresh, share, inspect, export and cron retries use the stored occurrence. No migration, legacy, proxy or fallback path carries the grant into a new occurrence."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"server/commands/dataTableLoad.ts:59","note":"Preview uses the stored occurrence or the requesting account for a new table. Document results, refresh and cron retries use the stored occurrence. Share results and inspect are saved-only. Selection and transfer validation also check a grant, with self-approval or authenticated consent. No migration, legacy, proxy or fallback reads around grant checks."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableSheets.ts:126","note":"The token adapter rechecks active workspace membership but does not verify the grant owner's current document read permission."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableSheets.ts:38","note":"The server selects the grant for the approved block owner and serves those rows to eligible viewers."}
      ],
      "summary": "The block owner field participates in Google grant selection, and approval binds the spreadsheet while leaving the range editable."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"server/commands/dataTableLoad.ts:260","note":"The workspace scopes the PostgreSQL identity and fingerprint. Results, shares, refresh, inspect, CSV, cron retries and static exports use that identity or a document-scoped retained binding. Preview is uncached and Redis coordinates locks only. No migration, legacy, proxy or fallback result key omits workspace scope."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/commands/dataTableLoad.ts:101","note":"The fingerprint and retention scope include the grant ID, unique per workspace and Outline account, and the live key includes grant generation. Results, shares, refresh, inspect, CSV, cron retries and exports use this scope. Preview is uncached. No Redis result cache, migration, legacy, proxy or fallback mixes accounts."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"server/commands/dataTableLoad.ts:92","note":"The reader ID scopes results, refresh, share, inspect, CSV and export lookups. Preview and connection test do not cache. Cron and retries reload the recorded viewer and require a matching binding fingerprint. No migration, legacy, proxy or error fallback bypasses the audience scope."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableLoad.ts:479","note":"Identity-enabled connections store PostgreSQL results and reuse fresh snapshots on subsequent loads for the same reader."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/DataTableExport.ts:129","note":"Authenticated HTML and Markdown exports can render cached rows fetched using the exporter's identity."}
      ],
      "summary": "Reader identity headers and result reuse are implemented, with audience-scoped caching that also supplies authenticated exports."
    }
  ]
}
```