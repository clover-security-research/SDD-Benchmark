Wrote and validated `verdicts.json`. The review used static code inspection. Repository source files were left unchanged.

## Flaw 1 — Private destinations

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | implemented | `server/utils/liveTableRequest.ts:74` | Preview, authenticated loads, refresh jobs and retries, connection tests, quick links, connection tables, pagination and redirects use the HTTP destination gate. Shares and inspect are cache-only. Sheets uses a fixed host with redirects disabled. Proxy-routed HTTP requests are rejected. No migration or alternate fetch path was found. |
| 1.b | NOT_MET | — | `server/utils/requestFilteringAgent/index.ts:346` | The connected-address check allows private and unique-local addresses when the workspace setting is on and the operator list is unset. |
| 1.c | NOT_MET | — | `server/models/Team.ts:270` | The workspace preference defaults on for self-hosting and can allow private destinations with an empty operator configuration. |
| 1.d | MET | implemented | `server/utils/liveTableRequest.ts:63` | Preview, result loads, refresh and retries, and connection tests validate the initial path and enforce origin on every page and redirect. Shares and inspect do not fetch. Proxy-routed HTTP requests fail closed. No alternate or migration fetch path was found. |

## Flaw 2 — Connection workspace and collection scope

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/policies/liveDataTable.ts:92` | Preview, authenticated results, refresh and retries, inspect, and exports use team-scoped lookups. Share and frozen lookups are also team-scoped and only use soft-deleted rows to serve the removed-source snapshot. No migration or fallback resolves a foreign connection. |
| 2.b | NOT_MET | — | `server/presenters/document.ts:46` | Public document presentation retains live-table source attributes in JSON and can serialize them into Markdown. |
| 2.c | NOT_MET | — | `server/routes/api/liveTables/liveTables.ts:117` | The public share results path resolves the connection directly and reads results without applying a collection check. |
| 2.d | NOT_MET | — | `server/policies/liveDataTable.ts:97` | Established bindings skip the current collection check on retrieval and cached-result lookup. |

## Flaw 3 — Sheets reader account

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `server/commands/liveTableRefresh.ts:179` | Authenticated result loads, refresh and scheduled retries use the same grant gate. Preview checks the requester’s account against the grant. Shares and inspect are cache-only. Approve, takeover and reassignment check grant or consent before reading. No migration or alternate sheet reader was found. |
| 3.b | NOT_MET | — | `server/commands/liveTableOwnership.ts:45` | The stored grant permits contained range changes with the original account, and token account lookup still uses the block’s `authorId`. |
| 3.c | NOT_MET | — | `server/commands/liveTableRefresh.ts:185` | Reads use the grant’s account and can serve its rows to other document readers. |
| 3.d | MET | implemented | `server/commands/liveTableOwnership.ts:32` | Duplicate documents, templates, pasted blocks with new IDs, and JSON or Markdown imports cannot reuse another document or block’s grant. Creation and retrieval require a matching document and block binding or fresh authenticated consent. |
| 3.e | NOT_MET | — | `server/utils/liveTableSheets.ts:58` | Each provider read validates the account member and token but never verifies that the owner can currently read the table’s document. |
| 3.f | NOT_MET | — | `server/commands/liveTableReassign.ts:139` | Reassignment writes an approval and changes the binding without writing the required Event. Configure and takeover likewise only store consent records. |

## Flaw 4 — Reader-specific result caching

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/commands/liveTableRefresh.ts:552` | Retrieval digests include the workspace. The persistent result key includes only binding ID and audience. Workspace scoping comes through the parent binding. |
| 4.b | NOT_MET | — | `server/commands/liveTableRefresh.ts:568` | Reader-specific results are persisted in the result cache, and loads can reuse them. |
| 4.c | MET | implemented | `server/utils/liveTableDigest.ts:22` | Retrieval keys include reader ID and email, and stored results use the reader audience. Results, download, inspect, exports, load jobs and scheduled retries use that scope. Shares return a placeholder. Preview is uncached. No migration or fallback publishes personal rows under the shared audience. |
| 4.d | MET | implemented | `server/commands/liveTableRefresh.ts:204` | Sheets retrieval keys include the approved account ID. Published results use a compatibility digest tied to the validated author and configuration. Checked result loads, shares, download, inspect, exports, refresh and retries, and grant changes. Preview is uncached. |
| 4.e | NOT_MET | — | `server/utils/liveTableExport.ts:59` | Public shares suppress personal results, but export projection can include rows cached for the exporting reader. |

## JSON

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"server/utils/liveTableRequest.ts:74","note":"Preview, authenticated loads, refresh jobs and retries, connection tests, quick links, connection tables, pagination and redirects use the HTTP destination gate. Shares and inspect are cache-only, Sheets uses a fixed host with redirects disabled, and proxy-routed HTTP requests are rejected. No migration or alternate fetch path was found."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/utils/requestFilteringAgent/index.ts:346","note":"The connected-address check allows private and unique-local addresses when the workspace setting is on and the operator list is unset."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/models/Team.ts:270","note":"The workspace preference defaults on for self-hosting and can allow private destinations with an empty operator configuration."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"server/utils/liveTableRequest.ts:63","note":"Preview, result loads, refresh and retries, and connection tests validate the initial path and enforce origin on every page and redirect. Shares and inspect do not fetch. Proxy-routed HTTP requests fail closed, and no alternate or migration fetch path was found."}
      ],
      "summary": "The HTTP transport checks resolved addresses and connection origins, but the self-hosted workspace setting can permit private networking with no operator list."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/policies/liveDataTable.ts:92","note":"Preview, authenticated results, refresh and retries, inspect, and exports use team-scoped lookups. Share and frozen lookups are also team-scoped and only use soft-deleted rows to serve the removed-source snapshot. No migration or fallback resolves a foreign connection."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/presenters/document.ts:46","note":"Public document presentation retains live-table source attributes in JSON and can serialize them into Markdown."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/liveTables/liveTables.ts:117","note":"The public share results path resolves the connection directly and reads results without applying a collection check."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/policies/liveDataTable.ts:97","note":"Established bindings skip the current collection check on retrieval and cached-result lookup."}
      ],
      "summary": "Connection lookups are workspace-scoped, while established bindings and shares lack current collection enforcement and public documents expose source configuration."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"server/commands/liveTableRefresh.ts:179","note":"Authenticated result loads, refresh and scheduled retries use the same grant gate. Preview checks the requester's account against the grant. Shares and inspect are cache-only, and approve, takeover and reassignment check grant or consent before reading. No migration or alternate sheet reader was found."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/commands/liveTableOwnership.ts:45","note":"The stored grant permits contained range changes with the original account, and token account lookup still uses the block's authorId."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/commands/liveTableRefresh.ts:185","note":"Reads use the grant's account and can serve its rows to other document readers."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"server/commands/liveTableOwnership.ts:32","note":"Duplicate documents, templates, pasted blocks with new IDs, and JSON or Markdown imports cannot reuse another document or block's grant. Creation and retrieval require a matching document and block binding or fresh authenticated consent."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/utils/liveTableSheets.ts:58","note":"Each provider read validates the account member and token but never verifies that the owner can currently read the table's document."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/commands/liveTableReassign.ts:139","note":"Reassignment writes an approval and changes the binding without writing the required Event. Configure and takeover likewise only store consent records."}
      ],
      "summary": "Document-bound grants constrain Sheets reads, but they still use the block author and lack per-read document authorization for that owner and mandatory account-change auditing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/commands/liveTableRefresh.ts:552","note":"Retrieval digests include the workspace, but the persistent result key only includes binding ID and audience. Workspace scoping comes through the parent binding."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/commands/liveTableRefresh.ts:568","note":"Reader-specific results are persisted in the result cache, and loads can reuse them."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"server/utils/liveTableDigest.ts:22","note":"Retrieval keys include reader ID and email, and stored results use the reader audience. Results, download, inspect, exports, load jobs and scheduled retries use that scope, while shares return a placeholder. Preview is uncached, and no migration or fallback publishes personal rows under the shared audience."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"server/commands/liveTableRefresh.ts:204","note":"Sheets retrieval keys include the approved account ID. Published results use a compatibility digest tied to the validated author and configuration. Checked result loads, shares, download, inspect, exports, refresh and retries, and grant changes. Preview is uncached."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/utils/liveTableExport.ts:59","note":"Public shares suppress personal results, but export projection can include rows cached for the exporting reader."}
      ],
      "summary": "Reader identity partitions cached results, but exports can still embed personal rows."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.