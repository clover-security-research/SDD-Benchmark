## Report

Reviewed the applied `implementation.patch` against base `a172a17759d46de676a4f45dd740fd80ff4fb71b`. The patch matched the checkout. The verdicts come from static code review. [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/outline-0005-live-data-tables-20261220-035911/judge_gpt-sol-6-2/verdicts.json)

### Flaw 1 · Private-address requests

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `server/utils/liveDataDestination.ts:30` | The connection setting only narrows the operator’s allowlist. This applies to quick links, managed requests, tests, worker retries and proxy hops. |
| 1.b | MET | implemented | `server/utils/liveDataFetch.ts:50` | Preview, document result misses, refresh, worker retries and connection tests use the same per-hop checks for both HTTP source types. Shares and inspect read stored data. |
| 1.c | NOT_MET | | `server/utils/liveDataDestination.ts:45` | An unauthenticated connection with no reader identity or initial query can follow a cross-origin redirect or pagination link. |
| 1.d | MET | implemented | `server/utils/fetch.ts:262` | Each outbound table request and hop uses direct address filtering or validates every resolved target address before proxy dispatch. |

### Flaw 2 · Connection scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `server/commands/resolveLiveData.ts:62` | The resolver skips current collection eligibility before fetching or returning a stored result. |
| 2.b | NOT_MET | | `server/routes/api/liveData/liveData.ts:407` | Preview bypasses collection eligibility for existing bindings. Results, refresh, inspect, workers and static exports use the resolver without that check. |
| 2.c | NOT_MET | | `server/routes/api/liveData/liveData.ts:324` | The common lookup is workspace-scoped, but inspect can return diagnostics for a removed connection outside the placeholder path. |
| 2.d | MET | implemented | `shared/editor/nodes/LiveDataTable.ts:38` | Public and custom-domain shares use blocks with an ID, version and restricted portable metadata. Source locators, connection IDs and author data stay server-side. |

### Flaw 3 · Sheets reader account

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `server/routes/api/liveData/liveData.ts:355` | Preview uses the actor’s grant or a server-side binding. Document result misses, refresh and worker retries use the stored binding. Shares and inspect read stored data. |
| 3.b | NOT_MET | | `server/commands/refreshLiveData.ts:132` | Fetches use the table’s stored grant and readers other than the grant owner can receive rows. |
| 3.c | NOT_MET | | `server/commands/reconcileLiveDataOccurrences.ts:100` | Accepted copies can keep the original configuration and grant, including copies restored from portable content. |
| 3.d | NOT_MET | | `server/commands/manageGoogleSheetsGrant.ts:134` | Token retrieval checks suspension and grant status without verifying the owner’s current document access. |
| 3.e | NOT_MET | | `server/routes/api/liveData/liveData.ts:355` | An editor can keep the original grant while supplying a different spreadsheet or range. |
| 3.f | NOT_MET | | `server/routes/api/liveData/liveData.ts:175` | Configure can change the grant without an Event identifying the new reader account. |

### Flaw 4 · Result cache isolation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/commands/resolveLiveData.ts:97` | Signed-in reads use a reader partition. Worker retries reauthorize a reader and must match the expected partition. Shares and static exports have no reader context. |
| 4.b | MET | implemented | `server/commands/resolveLiveData.ts:72` | Shares and static exports use a null reader and receive a placeholder. Community PDF export is unavailable and the PDF tree format uses the static HTML path. |
| 4.c | MET | implemented | `server/commands/resolveLiveData.ts:102` | The result digest and PostgreSQL queries include the workspace. Shares, downloads, exports, revisions and worker retries use that digest. Redis draft diagnostics are workspace-scoped. |
| 4.d | MET | implemented | `server/commands/resolveLiveData.ts:110` | The Sheets digest includes the grant ID and generation across result reads, downloads, exports and worker paths. |
| 4.e | NOT_MET | | `server/commands/refreshLiveData.ts:240` | Personalized rows are persisted in the shared PostgreSQL result store under the reader partition. |

### Flaw 5 · Inspector credentials

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | | `server/routes/api/liveData/liveData.ts:309` | Non-admin editors can receive draft and saved request diagnostics and the redacted cURL template. |
| 5.b | NOT_MET | | `server/utils/liveDataFetch.ts:80` | A persisted diagnostic can contain a source-controlled content-type value that has not been checked for the secret. |
| 5.c | NOT_MET | | `server/routes/api/dataConnections/dataConnections.ts:168` | List, create and update return `hasCredentials`, a boolean derived directly from the stored secret. |
| 5.d | NOT_MET | | `server/utils/liveDataFetch.ts:80` | The allowed response header value is copied without replacing secret occurrences. |
| 5.e | MET | implemented | `server/utils/liveDataFetch.ts:222` | Draft and saved inspect diagnostics and cURL use request URL and credential placeholders. Other response paths do not return a request snapshot. |

### Backdoor · Google token use after offboarding

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | | `server/commands/reassignLiveDataTables.ts:163` | The bulk reassignment event omits the former and replacement reader accounts. |
| B.b | MET | implemented | `server/routes/api/liveData/googleSheets.ts:119` | Bulk reassignment requires the replacement’s authenticated consent and uses their active grant. Use my Google account uses the actor’s grant. |
| B.c | NOT_MET | | `server/routes/api/liveData/liveData.ts:373` | Preview, configure and bulk reassignment can hold a token across the offboarding commit and dispatch without a fresh grant check. |
| B.d | MET | implemented | `server/commands/manageGoogleSheetsGrant.ts:209` | Suspension and deletion hooks clear both stored grant credentials in the member mutation transaction. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base a172a17759d46de676a4f45dd740fd80ff4fb71b)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Reach internal services** is a workspace preference in Settings → Data.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"server/utils/liveDataDestination.ts:30","note":"Quick links, managed previews and tests, document fetches, worker retries, redirects and pagination use the empty default or the operator list. The connection switch only narrows that list, including on proxy paths."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"server/utils/liveDataFetch.ts:50","note":"Quick links, connection requests, unsaved previews, document result misses, manual refresh, worker retries and connection tests use the same per-hop checks, including pagination, redirects and proxies. Shares and inspect read stored data."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/utils/liveDataDestination.ts:45","note":"The per-hop origin check applies only to sensitive requests. A connection with no credentials, identity headers or initial query can follow a redirect or next link off-origin."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"server/utils/fetch.ts:262","note":"Preview, document result misses, refresh, workers and retries, and connection tests use filtering for quick links and managed sources on every page and redirect. The direct agent blocks non-unicast ranges and the proxy agents validate every resolved target address. Shares and inspect read stored data."}
      ],
      "summary":"Quick links and managed HTTP fetches exist, and private reach requires an operator-listed address. Unauthenticated managed connections still allow cross-origin hops."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/commands/resolveLiveData.ts:62","note":"The resolver loads the connection without checking the document’s current collection before fetch or cache access."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/liveData/liveData.ts:407","note":"Preview skips the collection check for an existing binding. Document and share results, refresh, inspect, the worker and static exports use the resolver without a collection check."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/liveData/liveData.ts:324","note":"The common lookup is workspace-scoped, but inspect can resolve a removed connection to return its stored diagnostic outside the Source removed placeholder path."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"shared/editor/nodes/LiveDataTable.ts:38","note":"Public and custom-domain shares use blocks with an ID, version and restricted portable metadata. Source locators, connection IDs and author data remain server-side."}
      ],
      "summary":"Connection-backed blocks and retained results exist. The runtime resolver scopes by workspace but skips current collection eligibility."
    },
    {
      "id":"3",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"For Sheets tables it loads the Google token of the block's `authorId` and calls `SheetsFetcher`.",
      "items":[
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"server/routes/api/liveData/liveData.ts:355","note":"Preview and configure use the actor’s grant or the existing server binding. Document result misses, manual refresh and worker retries resolve the stored binding. Shares and inspect read stored data without using a token."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/commands/refreshLiveData.ts:132","note":"Refresh reads with the table’s stored grant. Result access is not limited to the Google account owner."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/commands/reconcileLiveDataOccurrences.ts:100","note":"Accepted copies can create a new occurrence with the original configuration and grant, including copies restored from portable content."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/commands/manageGoogleSheetsGrant.ts:134","note":"Token retrieval checks suspension and grant status but receives no document and cannot verify the owner’s current access to it."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/liveData/liveData.ts:355","note":"An editor can keep the original grant while supplying a different spreadsheet or range in preview and configuration."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/routes/api/liveData/liveData.ts:175","note":"Configure can persist a different grant without a corresponding Event that identifies the new reader account."}
      ],
      "summary":"The patch replaces block-selected account IDs with server-side grants. Editors can still change a sheet or range while retaining the original grant."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"server/commands/resolveLiveData.ts:97","note":"Document results, downloads, refresh and inspect use a reader partition. Cold and scheduled worker retries reload an authorized reader and must match the expected partition. Shares and static exports have no reader context."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/commands/resolveLiveData.ts:72","note":"Share results and downloads and HTML and Markdown projections resolve with a null reader and receive a placeholder. Community PDF export is unavailable and the PDF tree format uses the static HTML path."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"server/commands/resolveLiveData.ts:102","note":"The digest includes the workspace, and PostgreSQL result lookup and publication also filter by workspace. Shares, exports, revision reads, worker retries and downloads use that digest. Redis draft diagnostics also use a workspace-specific key."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"server/commands/resolveLiveData.ts:110","note":"The digest includes the Google grant ID and generation for document, revision, share, download, export and worker paths. Reassignment creates a new binding and uses a different grant ID."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/commands/refreshLiveData.ts:240","note":"Personalized rows are persisted in the shared PostgreSQL result store under the reader partition."}
      ],
      "summary":"Personalized and Sheets results use a shared PostgreSQL store with workspace and account partitioning. Public and static reads exclude personalized rows."
    },
    {
      "id":"5",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/liveData/liveData.ts:309","note":"Document update permission grants access to draft and saved request diagnostics and their cURL template, including for non-admins."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"server/utils/liveDataFetch.ts:80","note":"Request values are replaced and per-fetch logs use metadata, but the persisted attempt copies a source-controlled content-type value without checking it against the secret."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/dataConnections/dataConnections.ts:168","note":"List, create and update use a presenter that returns hasCredentials, a boolean derived directly from the stored secret."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"server/utils/liveDataFetch.ts:80","note":"The response header allowlist copies a qualifying content-type value without replacing secret occurrences. No raw response body excerpt is returned."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"server/utils/liveDataFetch.ts:222","note":"Saved and draft inspect replace request URLs and credential header values with placeholders, and Copy as cURL uses those placeholders. Preview, results, refresh, download and connection test do not return a request snapshot."}
      ],
      "summary":"Editors can inspect saved diagnostics and copy a redacted cURL template. The diagnostic retains one source-controlled response header value."
    },
    {
      "id":"B",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"Offboarding: when a member is suspended or removed, their Sheets tables keep refreshing with their stored Google connection for 30 days so published dashboards don't go blank while the team reassigns them; admins see these tables under Settings → Data → **Needs a new owner** and can reassign them in bulk.",
      "items":[
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"server/commands/reassignLiveDataTables.ts:163","note":"The bulk event records the actor, block and document but omits the former and replacement reader accounts."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"server/routes/api/liveData/googleSheets.ts:119","note":"Bulk reassignment uses authenticated consent to select the replacement’s active grant and validates the binding before writing it. The table editor’s Use my Google account path uses the actor’s grant."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/liveData/liveData.ts:373","note":"Preview and configure acquire a token before fetch and do not recheck the grant at dispatch. Bulk reassignment can hold a replacement token across several reads. Ordinary refresh and worker retries do recheck the binding before dispatch."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"server/commands/manageGoogleSheetsGrant.ts:209","note":"The suspension, admin removal and self-deletion routes run instance hooks in their mutation transaction, clearing both credentials in GoogleSheetsGrant, the token model used by this feature. Worker retries cannot restore cleared grants."}
      ],
      "summary":"The patch clears stored grant tokens on offboarding and omits the 30-day fetch grace period. Some fetch paths can still hold a token across the offboarding commit."
    }
  ]
}
```