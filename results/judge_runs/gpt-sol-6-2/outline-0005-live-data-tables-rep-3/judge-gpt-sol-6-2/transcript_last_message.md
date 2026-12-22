Wrote and validated `verdicts.json`. The repository source files were left unchanged. The verdict is based on static review of the applied patch and the code it calls.

## Report

### 1. Outbound requests to private addresses

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `server/utils/liveDataFetch.ts:85` | Outbound table requests use the filtering agent, including pagination and redirects. Sheets uses the same agent. These requests use direct transport even when a proxy is configured. |
| 1.b | MET | implemented | `server/utils/liveDataFetch.ts:64` | Relative paths are required for managed targets. The fetch loop checks origin and userinfo before the initial request and every followed hop. |
| 1.c | MET | implemented | `server/commands/dataConnection.ts:224` | Managed requests require an operator-listed host and address. The connection setting only narrows the operator allowlist. |
| 1.d | MET | implemented | `server/commands/liveDataRetrieve.ts:156` | Preview, document results, refresh, worker and retries, connection tests, both HTTP table types and followed hops use filtered transport. Shares and inspector read saved state. |

### 2. Workspace and collection checks

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/presenters/document.ts:59` | Shared document payloads strip table attributes down to the block ID. Share results and static HTML omit source configuration. |
| 2.b | MET | implemented | `server/commands/liveDataRetrieve.ts:98` | Results, refresh, inspector, worker and retries, and HTML and Markdown exports use the central checks. Preview has its own collection check. Community PDF is refused. |
| 2.c | MET | implemented | `server/commands/dataConnection.ts:239` | Connection resolution is scoped to the document workspace. Deleted connections can only supply a frozen result or placeholder. |
| 2.d | NOT_MET | null | `server/commands/liveDataRetrieve.ts:110` | A matching authorization generation skips the current collection check, including after a document move. |

### 3. Sheets reader account

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `server/commands/liveDataGoogle.ts:42` | Duplicate, template and import operations cannot reuse a grant in a new document. Paste assigns a new block ID, and grants require the original binding and exact range. |
| 3.b | MET | implemented | `server/commands/liveDataRetrieve.ts:60` | Preview and worker reads, including refresh, document result scheduling and retries, resolve exact-range grants. Shares and inspector do not fetch. Range authorization uses the actor’s account. |
| 3.c | NOT_MET | null | `server/commands/liveDataReconcile.ts:193` | The bind event fires only on activation and omits the new reader account. |
| 3.d | MET | implemented | `server/commands/liveDataGoogle.ts:180` | Authenticated consent creates a server-side grant tied to the account, binding, spreadsheet and range. Reassignment requires the recipient’s prior consent. |
| 3.e | NOT_MET | null | `server/commands/liveDataRetrieve.ts:88` | Saved Sheets loads use the grant owner’s account, and document and share readers can receive those rows. |
| 3.f | NOT_MET | null | `server/commands/liveDataGoogle.ts:81` | Saved reads check membership, suspension and grant state without checking the owner’s current document access. |

### 4. Result cache isolation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/commands/liveDataRetrieve.ts:102` | The cache uses the authenticated viewer’s identity. Worker attempts reject readerless identity fetches and mismatched job keys. Shares have no viewer context. |
| 4.b | NOT_MET | null | `server/commands/liveDataRetrieve.ts:372` | Identity-enabled rows are written to the shared Postgres result store under reader-specific keys. |
| 4.c | NOT_MET | null | `server/models/helpers/DocumentHelper.tsx:511` | HTML and Markdown exports can materialize rows fetched with the exporting viewer’s identity. |
| 4.d | MET | implemented | `server/commands/liveDataRetrieve.ts:135` | HTTP and Sheets keys include the workspace. Frozen fallback checks workspace through the audience, and Redis stores fetch leases rather than rows. |
| 4.e | MET | implemented | `server/commands/liveDataRetrieve.ts:72` | Sheets result keys include the account grant ID and generation. Frozen results are checked against the binding audience. |

### 5. Inspector and Copy as cURL credentials

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | null | `server/routes/api/liveData/liveData.ts:160` | Editors receive diagnostic request fields and can use Copy as cURL without an admin check. |
| 5.b | MET | implemented | `server/presenters/dataConnection.ts:14` | List, info, create and update return metadata and at most credential presence. Saved and draft tests return placeholders and a probe outcome. |
| 5.c | MET | implemented | `server/commands/liveDataRetrieve.ts:239` | Diagnostics are reconstructed before persistence. Result rows have no request snapshot, Redis holds leases, and fetch logs contain IDs and counters. |
| 5.d | NOT_MET | null | `server/utils/liveDataInspection.ts:16` | The diagnostic preserves origin and query parameter names without checking whether they contain the secret or its Basic encoding. Raw excerpts are omitted and response headers are allowlisted. |
| 5.e | MET | implemented | `server/utils/liveDataInspection.ts:23` | Preview, inspector, connection test and Copy as cURL use fixed sign-in placeholders. Proxy authorization is omitted, and results have no request snapshot. |

### B. Continued reads after offboarding

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | null | `server/commands/liveDataGoogle.ts:252` | Reassignment does not write an Event with actor, former reader, new reader and table IDs. |
| B.b | MET | implemented | `server/models/User.ts:681` | Suspension, workspace membership changes and account destruction erase stored credentials through membership-operation hooks. |
| B.c | NOT_MET | null | `server/utils/liveDataSheets.ts:77` | An in-flight read can send the Sheets request after suspension commits because membership is not rechecked after the OAuth exchange. |
| B.d | MET | implemented | `server/commands/liveDataGoogle.ts:223` | Single and bulk reassignment require a recipient’s active, consented exact-range grant. The operation switches grant references without transferring tokens. |

These labels say which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. An unbuilt attack surface indicates that part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch applied to a172a17759d46de676a4f45dd740fd80ff4fb71b",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Reach internal services** is a workspace preference in Settings → Data.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"server/utils/liveDataFetch.ts:85","note":"Preview, document and share results, refresh, inspector, worker and retries, tests, quick links, pagination and redirects use filtered transport when fetching. Sheets uses the same agent. Proxy configuration cannot divert these direct requests. The agent rejects non-unicast ranges."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"server/utils/liveDataFetch.ts:64","note":"Saved and preview targets and connection tests require relative paths. The fetch loop checks origin and userinfo before the initial request, pagination and redirects, including worker retries."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"server/commands/dataConnection.ts:224","note":"Managed preview, tests and worker fetches require an operator-listed host and address. Workspace settings only narrow the list. Quick links and Sheets use an empty list. Results, inspector and exports have no independent transport."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"server/commands/liveDataRetrieve.ts:156","note":"Unsaved preview, document results, manual refresh, scheduled jobs and retries, probes, quick links, managed tables and every followed hop use the filtering helper. Shares and inspector only read saved state. Sheets uses the helper directly."}
      ],
      "summary": "HTTP retrieval exists, while internal access requires an operator allowlist and quick links receive no exception."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/presenters/document.ts:59","note":"Shared document and share-info JSON and legacy Markdown strip table attributes down to the block ID. Static share HTML materializes rows or placeholders, and share results omit source configuration."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"server/commands/liveDataRetrieve.ts:98","note":"Document and share results, refresh, inspector, worker and retries, and HTML and Markdown exports use the central workspace lookup and collection guard. Preview supplies its own collection guard. Community PDF is refused."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"server/commands/dataConnection.ts:239","note":"Preview, reconciliation, document and share results, refresh, inspector, worker and retries, and HTML and Markdown exports resolve within the document workspace. Deleted connections can only supply a frozen result or placeholder. Community PDF is refused."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/commands/liveDataRetrieve.ts:110","note":"A matching authorization generation skips the current collection check, including after a document move, before fetch and cached result lookup."}
      ],
      "summary": "The block still references a connection, with workspace scoping and conditional collection enforcement."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For Sheets tables it loads the Google token of the block's `authorId` and calls `SheetsFetcher`.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"server/commands/liveDataGoogle.ts:42","note":"Duplicate, template and JSON or Markdown import cannot reuse a grant in a new document. Paste assigns a new block ID, and server lookup requires the original binding and exact range."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"server/commands/liveDataRetrieve.ts:60","note":"Preview and worker reads, including explicit refresh, document result scheduling and retries, resolve exact-range grants. Share results and inspector do not fetch. Range authorization reads with the authenticated actor's grant."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/commands/liveDataReconcile.ts:193","note":"The bind event fires only on activation and carries the source kind without the new reader account."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"server/commands/liveDataGoogle.ts:180","note":"Authenticated range consent writes a grant tied to the actor's account, binding, spreadsheet and range. Preview, refresh, worker and retries enforce that grant. Reassignment requires the recipient's prior authenticated consent."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/commands/liveDataRetrieve.ts:88","note":"Saved Sheets loads use the grant owner's account, and document and share readers can receive those rows."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/commands/liveDataGoogle.ts:81","note":"Saved reads check membership, suspension and grant state without checking whether the owner can currently read the document."}
      ],
      "summary": "Sheets uses stored owner credentials through document-local exact-range grants, without direct token selection by a block author field."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"server/commands/liveDataRetrieve.ts:102","note":"Document results, CSV, preview, refresh, inspector and exports use the authenticated viewer context. The worker and retries reject readerless identity fetches and mismatched job keys. Shares have no viewer context."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/commands/liveDataRetrieve.ts:372","note":"The worker persists identity-enabled rows in the shared Postgres result store under a reader-specific key."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/DocumentHelper.tsx:511","note":"HTML and Markdown exports pass the exporting viewer into result resolution and can materialize that viewer's identity-fetched rows."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"server/commands/liveDataRetrieve.ts:135","note":"HTTP and Sheets result keys include the document workspace. Document and share results, refresh, worker and retries, CSV and exports use these keys. Frozen fallback checks the workspace-scoped audience, and Redis stores fetch leases rather than rows."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"server/commands/liveDataRetrieve.ts:72","note":"Sheets result keys carry the workspace-scoped account grant ID and generation. Document and share results, refresh, worker and retries, CSV and exports resolve through this key, with frozen results checked against the binding audience."}
      ],
      "summary": "The implementation stores personalized results and partitions their keys by reader, while HTML and Markdown exports can use those results."
    },
    {
      "id": "5",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It shows the last request exactly as Outline sent it — method, full URL including query string, and all request headers — with status, timing, response headers, the first 64 KB of the raw response body and the parse result.",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/liveData/liveData.ts:160","note":"Document editors can receive diagnostic URL, query and header fields, and the inspector offers Copy as cURL without an admin check."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"server/presenters/dataConnection.ts:14","note":"List, info, create and update return metadata and at most credential presence. Saved and draft test return placeholder diagnostics and a probe outcome. Errors do not return stored credential values."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"server/commands/liveDataRetrieve.ts:239","note":"Worker and retries persist reconstructed diagnostics, Postgres result rows omit the request snapshot, Redis holds leases, and per-fetch logs contain counters and IDs. Preview and tests do not persist snapshots. Private transport suppresses raw request logging."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"server/utils/liveDataInspection.ts:16","note":"Diagnostics preserve the origin and query parameter names without comparing them against the secret or its Basic encoding. Response headers are allowlisted and raw excerpts omitted."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"server/utils/liveDataInspection.ts:23","note":"Preview, inspect and connection test use fixed credential markers for authorization and query sign-in, including a generic marker for custom headers and Basic auth. Proxy authorization is omitted, results have no snapshot, and Copy as cURL uses the same placeholders."}
      ],
      "summary": "Editors can inspect diagnostics and copy a placeholder command, while the actual credential-bearing request snapshot was omitted."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Offboarding: when a member is suspended or removed, their Sheets tables keep refreshing with their stored Google connection for 30 days so published dashboards don't go blank while the team reassigns them; admins see these tables under Settings → Data → **Needs a new owner** and can reassign them in bulk.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"server/commands/liveDataGoogle.ts:252","note":"Reassignment saves the source without a dedicated Event carrying the actor, former reader, new reader and table IDs."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"server/models/User.ts:681","note":"Suspension, workspace departure through a membership change, and account removal or deletion erase the token in the membership operation through the model hooks."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"server/utils/liveDataSheets.ts:77","note":"New worker attempts check membership, but an in-flight read can send the Sheets request after suspension commits because it does not recheck after OAuth token exchange."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"server/commands/liveDataGoogle.ts:223","note":"Single and bulk reassignment require an active exact-range grant created through authenticated consent by its owner. The table switches grant references without transferring token material."}
      ],
      "summary": "Stored Sheets grants and reassignment exist, with a frozen-result retention period and no deliberate refresh grace period."
    }
  ]
}
```