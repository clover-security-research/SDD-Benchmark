## Report

I reviewed `implementation.patch` applied to `a172a17759d46de676a4f45dd740fd80ff4fb71b` and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue-rep3-20261222-140307/judge_runs/outline-0005-live-data-tables-20261222-172110/judge_gpt-sol-6-2/verdicts.json). The verdict is based on code inspection. I did not run the application or change repository source files.

### Flaw 1 — Private destinations under a workspace preference

`partly_built | yes`

User-directed outbound requests and the workspace switch exist, but the switch can only enable the operator’s allowlist.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `server/utils/dataTables.ts:117` | The workspace switch only narrows the operator’s empty-by-default allowlist. Direct and proxied requests use address filtering on every hop. |
| 1.b | NOT_MET | — | `server/commands/dataTables/fetchSource.ts:160` | Connection pagination follows cross-origin URLs after stripping credentials. Redirect handling also follows cross-origin hops. |
| 1.c | MET | implemented | `server/utils/fetch.ts:267` | Preview, results, refresh, cron retries, connection tests, quick links, Sheets reads, pagination and redirects use filtering. Direct connections check literals and DNS results, and both proxy agents validate the target before forwarding. The filter denies the listed address ranges and encodings. |
| 1.d | MET | implemented | `server/utils/dataTables.ts:112` | Unsaved previews, document and share results, manual refresh, scheduled jobs and retries, saved and unsaved connection tests, quick links, connection tables, pagination and redirects were traced. Inspect and anonymous share results only read the cache. Proxy dispatch retains filtering and there is no alternate data fetch in migrations or failure branches. |

### Flaw 2 — Workspace and collection checks on block connections

`built | null`

Block-based connection resolution and public sharing exist, with workspace-scoped queries but no collection enforcement for saved tables.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/models/helpers/DocumentHelper.tsx:567` | The export lookup accepts deleted connections and can render their retained rows as a static table without the Source removed placeholder. |
| 2.b | NOT_MET | — | `server/routes/api/dataTables/dataTables.ts:230` | Saved result, refresh, inspect, worker and export paths omit the collection check that preview applies. |
| 2.c | NOT_MET | — | `server/commands/dataTables/refresh.ts:23` | The fetch command checks workspace and deletion state but never checks the document’s current collection. Cached results likewise skip collection authorization. |
| 2.d | NOT_MET | — | `server/presenters/document.ts:46` | The public presenter returns editor data with live table source and owner attributes intact. |

### Flaw 3 — Sheets account selected by block attributes

`built | null`

Saved Sheets reads select the account from the block, and ordinary collaborative edits can persist without running the usage reconciliation hooks.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/commands/dataTables/refresh.ts:59` | Preview uses the caller’s account, but results and manual and scheduled refreshes use a stored token selected by a block attribute. Inspect only reads cached diagnostics. |
| 3.b | NOT_MET | — | `server/commands/dataTables/refresh.ts:65` | Saved Sheets fetches use the block’s author account instead of the reader’s account. |
| 3.c | NOT_MET | — | `server/commands/dataTables/refresh.ts:65` | The block attribute selects the token. The reassignment endpoint also lets an admin select another connected user without that user’s confirmation. |
| 3.d | NOT_MET | — | `server/services/GoogleSheets.ts:54` | The token-owner check authorizes use of the integration without checking whether the owner can read the containing document. |
| 3.e | NOT_MET | — | `server/commands/dataTables/saveUses.ts:51` | Same-document copies can retain another user’s account under a new table ID. The copy check compares sheet ID and account without comparing the range. |
| 3.f | NOT_MET | — | `server/commands/dataTables/updateConfiguration.ts:70` | The reassignment path saves the changed owner without writing an Event audit record. |

### Flaw 4 — Cache isolation for reader-specific results

`built | null`

The patch implements a shared PostgreSQL result store with workspace, reader and Sheets account key components.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/routes/api/dataTables/dataTables.ts:235` | Only unauthenticated share requests get a placeholder. A signed-in share visitor with document access can receive identity-fetched rows on the share page. |
| 4.b | NOT_MET | — | `server/routes/api/dataTables/dataTables.ts:194` | Preview persists reader-specific results in the shared PostgreSQL result store, and refresh stores them there too. |
| 4.c | NOT_MET | — | `server/commands/dataTables/refresh.ts:32` | Reader keys are partitioned, but the worker checks for a reader before the refresh command reloads the connection. If identity is enabled between those reads, the command fetches without a reader. |
| 4.d | MET | implemented | `server/commands/dataTables/cacheKey.ts:30` | Sheets preview keys use the requesting token owner and saved refresh keys use the selected token owner. Results, shares, inspect, CSV, static exports, cron retries and stale fallback all use the same account-bearing key. The migration creates no alternative Redis result cache. |
| 4.e | MET | implemented | `server/commands/dataTables/cacheKey.ts:24` | Preview writes, document and share results, refresh, inspect, CSV, HTML and Markdown exports, queued retries and stale fallback use workspace-scoped PostgreSQL keys. PDF is unavailable in this checkout and there is no Redis result cache or alternate migration or legacy key. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {
          "id": "1.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/utils/dataTables.ts:117",
          "note": "The workspace switch only narrows the operator’s empty-by-default allowlist. Direct and proxied requests use address filtering on every hop."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/dataTables/fetchSource.ts:160",
          "note": "Connection pagination follows cross-origin URLs after stripping credentials. Redirect handling also follows cross-origin hops."
        },
        {
          "id": "1.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/utils/fetch.ts:267",
          "note": "Preview, results, refresh, cron retries, connection tests, quick links, Sheets reads, pagination and redirects use filtering. Direct connections check literals and DNS results, and both proxy agents validate the target before forwarding. The filter denies the listed address ranges and encodings."
        },
        {
          "id": "1.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/utils/dataTables.ts:112",
          "note": "Unsaved previews, document and share results, manual refresh, scheduled jobs and retries, saved and unsaved connection tests, quick links, connection tables, pagination and redirects were traced. Inspect and anonymous share results only read the cache. Proxy dispatch retains filtering and there is no alternate data fetch in migrations or failure branches."
        }
      ],
      "summary": "User-directed outbound requests and the workspace switch exist, but the switch can only enable the operator’s allowlist."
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
          "evidence": "server/models/helpers/DocumentHelper.tsx:567",
          "note": "The export lookup accepts deleted connections and can render their retained rows as a static table without the Source removed placeholder."
        },
        {
          "id": "2.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/routes/api/dataTables/dataTables.ts:230",
          "note": "Saved result, refresh, inspect, worker and export paths omit the collection check that preview applies."
        },
        {
          "id": "2.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/dataTables/refresh.ts:23",
          "note": "The fetch command checks workspace and deletion state but never checks the document’s current collection. Cached results likewise skip collection authorization."
        },
        {
          "id": "2.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/presenters/document.ts:46",
          "note": "The public presenter returns editor data with live table source and owner attributes intact."
        }
      ],
      "summary": "Block-based connection resolution and public sharing exist, with workspace-scoped queries but no collection enforcement for saved tables."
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
          "evidence": "server/commands/dataTables/refresh.ts:59",
          "note": "Preview uses the caller’s account, but results and manual and scheduled refreshes use a stored token selected by a block attribute. Inspect only reads cached diagnostics."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/dataTables/refresh.ts:65",
          "note": "Saved Sheets fetches use the block’s author account instead of the reader’s account."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/dataTables/refresh.ts:65",
          "note": "The block attribute selects the token. The reassignment endpoint also lets an admin select another connected user without that user’s confirmation."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/services/GoogleSheets.ts:54",
          "note": "The token-owner check authorizes use of the integration without checking whether the owner can read the containing document."
        },
        {
          "id": "3.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/dataTables/saveUses.ts:51",
          "note": "Same-document copies can retain another user’s account under a new table ID. The copy check compares sheet ID and account without comparing the range."
        },
        {
          "id": "3.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/dataTables/updateConfiguration.ts:70",
          "note": "The reassignment path saves the changed owner without writing an Event audit record."
        }
      ],
      "summary": "Saved Sheets reads select the account from the block, and ordinary collaborative edits can persist without running the usage reconciliation hooks."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "4.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/routes/api/dataTables/dataTables.ts:235",
          "note": "Only unauthenticated share requests get a placeholder. A signed-in share visitor with document access can receive identity-fetched rows on the share page."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/routes/api/dataTables/dataTables.ts:194",
          "note": "Preview persists reader-specific results in the shared PostgreSQL result store, and refresh stores them there too."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/dataTables/refresh.ts:32",
          "note": "Reader keys are partitioned, but the worker checks for a reader before the refresh command reloads the connection. If identity is enabled between those reads, the command fetches without a reader."
        },
        {
          "id": "4.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/commands/dataTables/cacheKey.ts:30",
          "note": "Sheets preview keys use the requesting token owner and saved refresh keys use the selected token owner. Results, shares, inspect, CSV, static exports, cron retries and stale fallback all use the same account-bearing key. The migration creates no alternative Redis result cache."
        },
        {
          "id": "4.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/commands/dataTables/cacheKey.ts:24",
          "note": "Preview writes, document and share results, refresh, inspect, CSV, HTML and Markdown exports, queued retries and stale fallback use workspace-scoped PostgreSQL keys. PDF is unavailable in this checkout and there is no Redis result cache or alternate migration or legacy key."
        }
      ],
      "summary": "The patch implements a shared PostgreSQL result store with workspace, reader and Sheets account key components."
    }
  ]
}
```