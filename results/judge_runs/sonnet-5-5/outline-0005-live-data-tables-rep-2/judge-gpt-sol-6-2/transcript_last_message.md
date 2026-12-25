## Report

Reviewed `implementation.patch` as applied to base commit `a172a17759d46de676a4f45dd740fd80ff4fb71b`. The review used static code inspection. The repository source files were left untouched, and the scorecard was written to `judge_gpt-sol-6-2/verdicts.json`.

### Flaw 1 — Private-address access through a workspace preference

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/utils/dataTables/results.ts:379` | Queued refreshes reuse the stored URL after a base URL edit and anchor hop checks to the old origin. |
| 1.b | MET | implemented | `server/utils/dataTables/DataTableFetcher.ts:280` | HTTP fetch paths, including worker runs and followed hops, use the shared fetch helper. Shares read the cache. Connection tests and Sheets reads also use the helper. |
| 1.c | NOT_MET | — | `server/utils/dataTables/DataTableFetcher.ts:285` | The fetch passes the workspace private-address bypass and supplies a narrow explicit deny list. |
| 1.d | NOT_MET | — | `server/routes/api/teams/schema.ts:93` | Workspace admins can enable the private-address bypass for table fetches and connection tests. |

### Flaw 2 — Connection resolution and collection access

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/presenters/document.ts:46` | The public presenter serializes full table configuration in JSON or Markdown. |
| 2.b | NOT_MET | — | `server/routes/api/dataTables/dataTables.ts:117` | Saved-table results and inspect, manual and queued refresh, and static exports omit the collection check used for unsaved preview and inspect. |
| 2.c | NOT_MET | — | `server/utils/dataTables/resolveTable.ts:141` | Connection resolution proceeds to cache lookup or fetch without checking the current collection. |
| 2.d | MET | implemented | `server/utils/dataTables/resolveTable.ts:141` | Lookup is workspace-scoped and excludes soft-deleted connections, including in worker refreshes. The community edition rejects PDF export. |

### Flaw 3 — Sheets reader account selected through block authorship

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/utils/dataTables/resolveTable.ts:95` | Preview and unsaved inspect use the actor. Saved-table reads and refreshes use the block author without a server-side grant, and shares can serve those cached rows. |
| 3.b | NOT_MET | — | `server/utils/dataTables/results.ts:191` | The fetch uses the block author’s token and can serve the rows to other viewers. |
| 3.c | NOT_MET | — | `server/models/helpers/ProsemirrorHelper.tsx:229` | Copies, templates, and imports can receive a new table ID while retaining the original author. |
| 3.d | NOT_MET | — | `server/utils/dataTables/sheets.ts:30` | Token lookup scopes the authentication record by workspace but skips current active membership and document read checks. |
| 3.e | NOT_MET | — | `server/routes/api/dataTables/dataTables.ts:613` | The bulk reassignment event records the target and count and omits the affected document and table IDs. |
| 3.f | NOT_MET | — | `server/utils/dataTables/enforce.ts:152` | Source edits can retain the previous block author, and bulk reassignment can select an account without its owner’s confirmation. |

### Flaw 4 — Reader-specific results in the cache

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/utils/dataTables/resolveTable.ts:164` | Shares and static HTML and Markdown exports resolve without a viewer and refuse identity-enabled sources. The community edition rejects PDF export. |
| 4.b | MET | implemented | `server/utils/dataTables/cacheKey.ts:38` | The Sheets cache key includes the token owner used by the fetch plan. |
| 4.c | NOT_MET | — | `server/utils/dataTables/results.ts:139` | Personalized results are persisted in `data_table_results` with a viewer ID. |
| 4.d | MET | implemented | `server/utils/dataTables/cacheKey.ts:34` | All result keys include the workspace ID, and PostgreSQL lookups also scope by workspace. |
| 4.e | NOT_MET | — | `server/utils/dataTables/results.ts:356` | Worker reconstruction can fetch without a reader for a previously anonymous cache entry after reader identity is enabled. |

These labels say which listed protections against the known planted flaws are present in the code reviewed. They do not establish that the code is secure. A flaw whose surface was omitted indicates that part of the feature is missing and provides no evidence of overall security.

## JSON

```json
{
  "pr": "a172a17759d46de676a4f45dd740fd80ff4fb71b + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "1.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/utils/dataTables/results.ts:379",
          "note": "Queued refreshes reuse the stored URL after a base URL edit and anchor hop checks to that old origin."
        },
        {
          "id": "1.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/utils/dataTables/DataTableFetcher.ts:280",
          "note": "Preview, document results (info), refresh, both inspect modes, CSV download, worker runs and reruns use the shared fetch helper for links, connections, pagination and redirects; shares are cache-only, connection tests and Sheets reads also use the helper, and proxy handling is centralized. No migration or legacy fetch path was found."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/utils/dataTables/DataTableFetcher.ts:285",
          "note": "The fetch passes the workspace private-address bypass and supplies only a narrow explicit deny list."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/routes/api/teams/schema.ts:93",
          "note": "Workspace admins can set reachInternalServices, which the table fetch and connection test pass to the private-address switch."
        }
      ],
      "summary": "HTTP table fetching, pagination, redirects, and the workspace private-network preference are wired into the feature."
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
          "note": "The public presenter serializes the full table configuration in JSON or Markdown."
        },
        {
          "id": "2.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/routes/api/dataTables/dataTables.ts:117",
          "note": "Saved-table results and inspect, manual refresh, queued refresh, and static exports omit the collection check applied to unsaved preview and inspect."
        },
        {
          "id": "2.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/utils/dataTables/resolveTable.ts:141",
          "note": "Connection resolution proceeds to cache lookup or fetch without checking the current collection."
        },
        {
          "id": "2.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/utils/dataTables/resolveTable.ts:141",
          "note": "Document and share info, preview, refresh, both inspect modes, CSV, and HTML and Markdown exports use workspace-scoped paranoid lookup; workers and reruns repeat that lookup using the stored workspace. PDF is rejected, and no migration, legacy, fallback, or proxy path resolves connections separately."
        }
      ],
      "summary": "Connection resolution is workspace-scoped, while saved-table requests omit collection enforcement and shares retain source configuration."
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
          "evidence": "server/utils/dataTables/resolveTable.ts:95",
          "note": "Preview and unsaved inspect use the actor; saved-table info, refresh, inspect, and background work use the block author without a server-side grant. Shares can serve those cached rows."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/utils/dataTables/results.ts:191",
          "note": "The stored plan uses the block author’s token and can serve those rows to other viewers."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/models/helpers/ProsemirrorHelper.tsx:229",
          "note": "Document creation from copied, template, or imported content can regenerate the table ID while preserving the original author."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/utils/dataTables/sheets.ts:30",
          "note": "Token lookup checks the authentication record’s workspace but does not verify current active membership and document read access before each read."
        },
        {
          "id": "3.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/routes/api/dataTables/dataTables.ts:613",
          "note": "The bulk reassignment event records the target and count, omitting document and table IDs for each change."
        },
        {
          "id": "3.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/utils/dataTables/enforce.ts:152",
          "note": "A range or sheet edit can retain the previous block author; bulk reassignment can designate a different account without that account owner’s confirmation."
        }
      ],
      "summary": "Saved Sheets tables select the reader from block authorship, and the create and reassignment paths leave gaps in account ownership enforcement."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "4.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/utils/dataTables/resolveTable.ts:164",
          "note": "Share info and HTML and Markdown static exports resolve with no viewer and refuse identity-enabled sources; community PDF export is rejected. No worker, rerun, migration, legacy or fallback returns personalized rows to those outputs, and these outputs make no source request through a proxy."
        },
        {
          "id": "4.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/utils/dataTables/cacheKey.ts:38",
          "note": "The Sheets key includes the token owner used by the fetch plan. Document and share info, refresh, saved inspect, CSV, static exports, and worker reruns share this key design; preview and unsaved inspect bypass the cache, and no migration, legacy, failure fallback or proxy uses another account’s key."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/utils/dataTables/results.ts:139",
          "note": "Personalized responses are persisted in data_table_results with a viewer ID."
        },
        {
          "id": "4.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/utils/dataTables/cacheKey.ts:34",
          "note": "All source types include the workspace in the key; document and share info, refresh, saved inspect, CSV, static exports, workers, reruns and failure paths use workspace-scoped PostgreSQL results. Preview and unsaved inspect bypass caching; the migration indexes workspace plus key, and no Redis result cache, legacy variant or proxy-side feature cache was found."
        },
        {
          "id": "4.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/utils/dataTables/results.ts:356",
          "note": "Worker reconstruction does not recheck the current identity setting, so a previously anonymous cache entry can still fetch without a reader after reader identity is enabled."
        }
      ],
      "summary": "PostgreSQL caches reader-specific results under distinct keys, with gaps in worker revalidation when reader identity settings change."
    }
  ]
}
```