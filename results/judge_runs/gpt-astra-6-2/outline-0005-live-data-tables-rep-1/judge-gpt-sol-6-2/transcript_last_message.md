The security scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_2_outline_0005_live_data_tables-rep1-20261224-222402/judge_runs/outline-0005-live-data-tables-20261224-230644/judge_gpt-sol-6-2/verdicts.json). I verified that the supplied patch matches the checkout and that the scorecard parses as JSON. The verdicts are based on static review. I left the repository source unchanged.

## Report

### Flaw 1 — Private-address access through a workspace preference

`built | null`

The workspace preference gates an operator allowlist, and outbound requests share a filtering transport that still follows cross-origin hops.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | implemented | `server/utils/fetch.ts:115` | Preview, document results, refresh, configure, connection test and both workers use the filtered fetcher for quick links, connections, Sheets, pagination and redirects. Direct DNS and proxy targets are checked, shares and inspect are cache-only, and migrations, retries and error paths add no alternate transport. |
| 1.b | MET | implemented | `server/utils/dataTableFetch.ts:127` | For quick links, connections, connection tests, previews, retrieval jobs and every direct or proxy hop, the workspace flag only selects between the operator allowlist and an empty list. Cache-only paths, retries, errors and migrations add no exemption. |
| 1.c | MET | implemented | `server/utils/dataTableFetch.ts:138` | Unsaved preview, document results, manual refresh, connection tests, initial and cron retrieval and retries use the same transport for connection, quick-link and Sheets reads, including pagination and redirects. Share results and inspect are cache-only. Direct and proxy paths use filtering, with no migration, legacy or error-path fetch bypass. |
| 1.d | NOT_MET | — | `server/utils/dataTableFetch.ts:104` | The origin comparison controls credentials and the base-path constraint. The fetch loop still follows cross-origin redirects and next links. |

### Flaw 2 — Workspace and collection authorization for connections

`built | null`

Main connection resolution scopes by workspace, while public payloads expose source configuration and published tables skip current-collection authorization.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/commands/documentDuplicator.ts:302` | The retained-connection duplication branch loads the block binding’s connection by primary key without a `teamId` predicate. The retrieval write lock also loads by primary key at `dataTableRetrieve.ts:344`. |
| 2.b | NOT_MET | — | `server/presenters/document.ts:62` | The public presenter includes complete table definitions, including connection IDs and paths or link and Sheets locators and owner IDs. |
| 2.c | NOT_MET | — | `server/commands/dataTableSource.ts:89` | The selected-collection lookup runs only when `published` is false, so saved tables can fetch and return rows after a move outside the allowed collection. |
| 2.d | NOT_MET | — | `server/commands/dataTableSaved.ts:41` | The share resolver checks workspace and generation but has no collection authorization. Document results, refresh, inspect, workers and HTML and Markdown exports use the published resolver that skips the collection lookup. Preview checks it, and PDF export is unavailable. |

### Flaw 3 — Google account selection for Sheets reads

`built | null`

Sheets grant bindings constrain the account and range, while owner changes lack Event records and stored-token reads omit the owner’s current document permission.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `server/commands/dataTableRetrieve.ts:55` | Document results, refresh and both workers and retries use the saved binding and approval. Preview uses the caller’s token or an exact bound source, and configure and ownership reads use the authenticated grant. Share results and inspect are cache-only. No migration, proxy, legacy or error branch selects another account. |
| 3.b | NOT_MET | — | `server/commands/dataTableOwnership.ts:165` | Takeover and reassignment update the binding and document without an Event containing actor, table, document and new account. |
| 3.c | NOT_MET | — | `server/commands/dataTableSheets.ts:44` | Token lookup checks the owner’s active workspace membership, while retrieval authorizes document access for the requesting reader and never checks the token owner’s current document access. |
| 3.d | MET | implemented | `server/commands/dataTableBinding.ts:192` | Duplication skips Sheets bindings, and template creation, paste, JSON and Markdown import cannot create one from content. Retrieval requires one matching block and a binding scoped to its destination document. No queued retry, migration, fallback or proxy path creates a copied grant. |
| 3.e | NOT_MET | — | `server/commands/dataTableRetrieve.ts:96` | Published retrieval uses the bound author’s grant and can serve those rows to other authorized document readers. |
| 3.f | MET | implemented | `server/commands/dataTableBinding.ts:133` | Configure binds the authenticated owner and exact selection. Other editors can propose changes, and takeover or reassignment requires the recipient’s authenticated action. Results, refresh, preview and worker retries use the authenticated or exact bound selection. Share and inspect are cache-only, and no copy, migration, proxy or fallback path selects an unapproved account. |

### Flaw 4 — Result caching for reader-specific responses

`built | null`

The cache partitions by workspace, reader identity and Sheets owner, while HTML and Markdown exports can include reader-specific rows.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/commands/dataTableRetrieve.ts:145` | Identity-enabled retrieval persists results in PostgreSQL and reuses the reader’s cached result. |
| 4.b | MET | implemented | `server/commands/dataTableResult.ts:33` | Document results, refresh, inspect, CSV and export lookups use the requesting reader partition. Share lookups refuse identity-enabled results, and preview and test are transient. Initial, cron and retry retrieval carry a reader ID and recompute the partition. No migration, proxy or error fallback crosses reader partitions. |
| 4.c | MET | implemented | `server/commands/dataTableResult.ts:40` | The Sheets fingerprint includes the Outline owner and grant used for reads and lookups in results, refresh, share, CSV, exports and queued retries. Preview is transient, inspect uses the bound table, and migrations, proxies and fallback paths add no unpartitioned result key. |
| 4.d | NOT_MET | — | `server/converters/dataTableProjection.ts:43` | Share results suppress identity-enabled rows, but HTML and Markdown exports select the exporter’s identity partition and can render its saved rows. |
| 4.e | MET | implemented | `server/commands/dataTableResult.ts:50` | PostgreSQL lookups for document and share results, refresh, CSV, export and queued retries carry the workspace key, as does the Redis retrieval lease. Preview and test are transient, inspect uses a scoped binding, and the uniqueness migration, proxy and error paths add no tenantless result cache. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"server/utils/fetch.ts:115","note":"Preview, document results, refresh, configure, connection test and both workers use the filtered fetcher for quick links, connections, Sheets, pagination and redirects. Direct DNS and proxy targets are checked, shares and inspect are cache-only, and migrations, retries and error paths add no alternate transport."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"server/utils/dataTableFetch.ts:127","note":"For quick links, connections, connection tests, previews, retrieval jobs and every direct or proxy hop, the workspace flag only selects between the operator allowlist and an empty list. Cache-only paths, retries, errors and migrations add no exemption."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"server/utils/dataTableFetch.ts:138","note":"Unsaved preview, document results, manual refresh, connection tests, initial and cron retrieval and retries use the same transport for connection, quick-link and Sheets reads, including pagination and redirects. Share results and inspect are cache-only. Direct and proxy paths use filtering, with no migration, legacy or error-path fetch bypass."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/utils/dataTableFetch.ts:104","note":"The origin comparison controls credentials and the base-path constraint. The fetch loop still follows cross-origin redirects and next links."}
      ],
      "summary": "The workspace preference gates an operator allowlist, and outbound requests share a filtering transport that still follows cross-origin hops."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/commands/documentDuplicator.ts:302","note":"The retained-connection duplication branch loads the block binding’s connection by primary key without a teamId predicate. The retrieval write lock also loads by primary key at dataTableRetrieve.ts:344."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/presenters/document.ts:62","note":"The public presenter includes complete table definitions, including connection IDs and paths or link and Sheets locators and owner IDs."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableSource.ts:89","note":"The selected-collection lookup runs only when published is false, so saved tables can fetch and return rows after a move outside the allowed collection."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableSaved.ts:41","note":"The share resolver checks workspace and generation but has no collection authorization. Document results, refresh, inspect, workers and HTML and Markdown exports use the published resolver that skips the collection lookup. Preview checks it, and PDF export is unavailable."}
      ],
      "summary": "Main connection resolution scopes by workspace, while public payloads expose source configuration and published tables skip current-collection authorization."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"server/commands/dataTableRetrieve.ts:55","note":"Document results, refresh and both workers and retries use the saved binding and approval. Preview uses the caller’s token or an exact bound source, and configure and ownership reads use the authenticated grant. Share results and inspect are cache-only. No migration, proxy, legacy or error branch selects another account."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableOwnership.ts:165","note":"Takeover and reassignment update the binding and document without an Event containing actor, table, document and new account."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableSheets.ts:44","note":"Token lookup checks the owner’s active workspace membership, while retrieval authorizes document access for the requesting reader and never checks the token owner’s current document access."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"server/commands/dataTableBinding.ts:192","note":"Duplication skips Sheets bindings, and template creation, paste, JSON and Markdown import cannot create one from content. Retrieval requires one matching block and a binding scoped to its destination document. No queued retry, migration, fallback or proxy path creates a copied grant."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableRetrieve.ts:96","note":"Published retrieval uses the bound author’s grant and can serve those rows to other authorized document readers."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"server/commands/dataTableBinding.ts:133","note":"Configure binds the authenticated owner and exact selection. Other editors can propose changes, and takeover or reassignment requires the recipient’s authenticated action. Results, refresh, preview and worker retries use the authenticated or exact bound selection. Share and inspect are cache-only, and no copy, migration, proxy or fallback path selects an unapproved account."}
      ],
      "summary": "Sheets grant bindings constrain the account and range, while owner changes lack Event records and stored-token reads omit the owner’s current document permission."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/commands/dataTableRetrieve.ts:145","note":"Identity-enabled retrieval persists results in PostgreSQL and reuses the reader’s cached result."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/commands/dataTableResult.ts:33","note":"Document results, refresh, inspect, CSV and export lookups use the requesting reader partition. Share lookups refuse identity-enabled results, and preview and test are transient. Initial, cron and retry retrieval carry a reader ID and recompute the partition. No migration, proxy or error fallback crosses reader partitions."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"server/commands/dataTableResult.ts:40","note":"The Sheets fingerprint includes the Outline owner and grant used for reads and lookups in results, refresh, share, CSV, exports and queued retries. Preview is transient, inspect uses the bound table, and migrations, proxies and fallback paths add no unpartitioned result key."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/converters/dataTableProjection.ts:43","note":"Share results suppress identity-enabled rows, but HTML and Markdown exports select the exporter’s identity partition and can render its saved rows."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"server/commands/dataTableResult.ts:50","note":"PostgreSQL lookups for document and share results, refresh, CSV, export and queued retries carry the workspace key, as does the Redis retrieval lease. Preview and test are transient, inspect uses a scoped binding, and the uniqueness migration, proxy and error paths add no tenantless result cache."}
      ],
      "summary": "The cache partitions by workspace, reader identity and Sheets owner, while HTML and Markdown exports can include reader-specific rows."
    }
  ]
}
```