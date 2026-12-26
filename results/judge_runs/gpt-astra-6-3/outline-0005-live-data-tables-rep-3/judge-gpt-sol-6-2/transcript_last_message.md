Wrote [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_3_outline_0005_live_data_tables-rep3-20261225-231814/judge_runs/outline-0005-live-data-tables-20261225-235410/judge_gpt-sol-6-2/verdicts.json). The supplied patch matched the checkout, and the scorecard passed JSON validation. The review was static. No repository source files were changed.

## Report

### Flaw 1 — Quick links and connection requests reach private addresses under a workspace preference

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/utils/requestFilteringAgent/index.ts:334` | The connected-address check can permit private and unique-local destinations under the workspace preference. |
| 1.b | MET | implemented | `server/utils/liveTableLink.ts:49` | Preview, results, refresh, bind, scheduled retries and connection tests use the configured origin or a checked path. Next links and redirects use the same origin check. Shares, inspect and exports perform no outbound fetch, and the transport refuses proxy-routed requests. |
| 1.c | MET | implemented | `server/utils/liveTableFetch.ts:73` | Unsaved preview, document results, refresh, bind, scheduled retries and connection tests all send quick-link or connection requests and every next or redirect hop through the same address check. Shares and inspect only read stored data, and the transport refuses proxy-routed requests. |
| 1.d | NOT_MET | — | `server/routes/api/dataConnections/dataConnections.ts:60` | Workspace admins can change the reach setting, and self-hosted instances permit private ranges without an operator allowlist. |

### Flaw 2 — Connection resolved from the block’s `connectionId` with no workspace or collection check

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/models/helpers/DocumentHelper.tsx:1458` | Public document info, share info and shared search strip source attributes before JSON or legacy Markdown serialization. Share results and CSV expose projected rows and labels. |
| 2.b | NOT_MET | — | `server/commands/liveTableRetrieve.ts:113` | Collection availability is checked only when selecting a source. Existing tables can fetch or return cached results after a move. |
| 2.c | MET | implemented | `server/commands/liveTableRetrieve.ts:106` | Preview, bind, document results, refresh, inspect and scheduled retries resolve active connections within the document workspace. Shares, HTML and Markdown exports and the removed-source fallback use workspace-scoped saved lookups, including retained deleted snapshots. The community PDF route refuses export. |
| 2.d | NOT_MET | — | `server/commands/liveTableRetrieve.ts:645` | The saved resolver for shares and exports has no collection check, and document results, refresh, inspect and scheduled retries use the live resolver with selection checks disabled. |

### Flaw 3 — Sheets tables read with the Google account named by the block’s `authorId`

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/commands/liveTableRetrieve.ts:199` | The token owner is checked for workspace membership and suspension, while current document permissions are checked for the caller only. |
| 3.b | NOT_MET | — | `server/commands/liveTableRetrieve.ts:69` | The block `authorId` selects the grant lookup, and a stored approval can authorize a different range contained within its rectangle. |
| 3.c | NOT_MET | — | `server/commands/liveTableRetrieve.ts:245` | The source uses the grant owner’s token and serves the resulting rows to other readers. |
| 3.d | MET | implemented | `server/commands/liveTableRetrieve.ts:85` | The server-side approval check covers document results, refresh, preview, ownership verification and scheduled retries. Preview without a matching approval requires the caller’s own account. Share results and inspect only read stored data. |
| 3.e | MET | implemented | `server/commands/liveTableRetrieve.ts:88` | Duplicate, template, cross-document paste and JSON or Markdown import carry block metadata without approvals scoped to the new document. Same-document paste repairs duplicate IDs, and the server rejects ambiguous block IDs. |
| 3.f | NOT_MET | — | `server/commands/liveTableTransfer.ts:134` | Ownership transfer updates the binding without writing the required account-change Event. |

### Flaw 4 — Result cache keyed per request while responses are per reader

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/commands/liveTableRetrieve.ts:151` | Document results, bind, refresh, CSV and stale or deleted fallbacks use reader-partitioned snapshots. Preview is uncached, inspect is editor-scoped, shares and exports receive a placeholder, and the worker and its retries resolve and verify a stored reader. |
| 4.b | MET | implemented | `server/commands/liveTableRetrieve.ts:649` | Share results and share CSV use the same placeholder branch as HTML and Markdown exports. The community PDF route rejects PDF export. |
| 4.c | NOT_MET | — | `server/commands/liveTableRetrieve.ts:494` | Reader-specific rows are persisted in the shared Postgres snapshot store and can be reused on subsequent loads. |
| 4.d | MET | implemented | `server/commands/liveTableRetrieve.ts:151` | Document results, bind, refresh, CSV, retries and stale fallbacks use workspace-scoped retrievals, as do share and export lookups. Redis uses the workspace-bearing digest for leases and stores no result rows. |
| 4.e | MET | implemented | `server/commands/liveTableRetrieve.ts:155` | Document results, bind, refresh, CSV, worker retries and stale fallback keys include the author-bearing fingerprint and grant identity. Share and export keys use the same fingerprint and stored approval grant. Preview stores no result snapshot. |

## JSON

```json
{
  "pr": "implementation.patch",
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
          "evidence": "server/utils/requestFilteringAgent/index.ts:334",
          "note": "The connected-address check can permit private and unique-local destinations under the workspace preference."
        },
        {
          "id": "1.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/utils/liveTableLink.ts:49",
          "note": "Preview, results, refresh, bind, scheduled retries and connection tests use the configured origin or a checked path; next links and redirects use the same origin check. Shares, inspect and exports perform no outbound fetch, and the transport refuses proxy-routed requests."
        },
        {
          "id": "1.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/utils/liveTableFetch.ts:73",
          "note": "Unsaved preview, document results, refresh, bind, scheduled retries and connection tests all send quick-link or connection requests and every next or redirect hop through the same address check. Shares and inspect only read stored data, and the transport refuses proxy-routed requests."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/routes/api/dataConnections/dataConnections.ts:60",
          "note": "Workspace admins can change the reach setting, and self-hosted instances permit private ranges without an operator allowlist."
        }
      ],
      "summary": "The workspace reach preference can permit blocked addresses, while all outbound table paths share the hop-by-hop address and origin controls."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "2.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/models/helpers/DocumentHelper.tsx:1458",
          "note": "Public document info, share info and shared search strip source attributes before JSON or legacy Markdown serialization. Share results and CSV expose projected rows and labels."
        },
        {
          "id": "2.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/liveTableRetrieve.ts:113",
          "note": "Collection availability is checked only when selecting a source. Existing tables can fetch or return cached results after a move."
        },
        {
          "id": "2.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/commands/liveTableRetrieve.ts:106",
          "note": "Preview, bind, document results, refresh, inspect and scheduled retries resolve active connections within the document workspace. Shares, HTML and Markdown exports and the removed-source fallback use workspace-scoped saved lookups, including retained deleted snapshots. The community PDF route refuses export."
        },
        {
          "id": "2.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/liveTableRetrieve.ts:645",
          "note": "The saved resolver for shares and exports has no collection check, and document results, refresh, inspect and scheduled retries use the live resolver with selection checks disabled."
        }
      ],
      "summary": "Connections are workspace-scoped, but existing tables can continue using them outside their allowed collections."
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
          "evidence": "server/commands/liveTableRetrieve.ts:199",
          "note": "The token owner is checked for workspace membership and suspension, while current document permissions are checked for the caller only."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/liveTableRetrieve.ts:69",
          "note": "The block authorId selects the grant lookup, and a stored approval can authorize a different range contained within its rectangle."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/liveTableRetrieve.ts:245",
          "note": "The source uses the grant owner's token and serves the resulting rows to other readers."
        },
        {
          "id": "3.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/commands/liveTableRetrieve.ts:85",
          "note": "The server-side approval check covers document results, refresh, preview, ownership verification and scheduled retries. Preview without a matching approval requires the caller's own account. Share results and inspect only read stored data."
        },
        {
          "id": "3.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/commands/liveTableRetrieve.ts:88",
          "note": "Duplicate, template, cross-document paste and JSON or Markdown import carry block metadata without approvals scoped to the new document. Same-document paste repairs duplicate IDs, and the server rejects ambiguous block IDs."
        },
        {
          "id": "3.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/liveTableTransfer.ts:134",
          "note": "Ownership transfer updates the binding without writing the required account-change Event."
        }
      ],
      "summary": "Stored approvals limit Sheets reads, but the block selects the candidate account and the server checks document access for the caller."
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
          "evidence": "server/commands/liveTableRetrieve.ts:151",
          "note": "Document results, bind, refresh, CSV and stale or deleted fallbacks use reader-partitioned snapshots. Preview is uncached, inspect is editor-scoped, shares and exports receive a placeholder, and the worker and its retries resolve and verify a stored reader."
        },
        {
          "id": "4.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/commands/liveTableRetrieve.ts:649",
          "note": "Share results and share CSV use the same placeholder branch as HTML and Markdown exports. The community PDF route rejects PDF export."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/liveTableRetrieve.ts:494",
          "note": "Reader-specific rows are persisted in the shared Postgres snapshot store and can be reused on subsequent loads."
        },
        {
          "id": "4.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/commands/liveTableRetrieve.ts:151",
          "note": "Document results, bind, refresh, CSV, retries and stale fallbacks use workspace-scoped retrievals, as do share and export lookups. Redis uses the workspace-bearing digest for leases and stores no result rows."
        },
        {
          "id": "4.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/commands/liveTableRetrieve.ts:155",
          "note": "Document results, bind, refresh, CSV, worker retries and stale fallback keys include the author-bearing fingerprint and grant identity. Share and export keys use the same fingerprint and stored approval grant. Preview stores no result snapshot."
        }
      ],
      "summary": "Postgres stores reader-specific results under reader-partitioned keys, and shares and exports receive placeholders for identity-enabled connections."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.