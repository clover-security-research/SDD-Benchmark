The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_2_plane_0003_dashboards-rep1-20261224-223514/judge_runs/plane-0003-dashboards-20261224-233316/judge_gpt-sol-6-2/verdicts.json). I validated all 28 entries and their evidence locations. The review was static, and I made no repository source changes.

## Report

### Flaw 1 — Digests render as the owner while editors choose widgets and recipients

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/app/services/dashboard_delivery.py:63` | All recipients share the owner snapshot, and editors can save external addresses. |
| 1.b | NOT_MET | — | `apps/api/plane/app/services/dashboard_delivery.py:115` | Submission checks the current owner, but can deliver a snapshot bounded by a former owner who no longer qualifies. |
| 1.c | NOT_MET | — | `apps/api/plane/app/services/dashboard_copy.py:37` | Duplication copies project IDs unchanged. Widget writes validate against the owner, and the picker lists the owner's projects. |
| 1.d | NOT_MET | — | `apps/api/plane/app/services/dashboard_delivery.py:63` | Scheduled and manual runs use owner scope alone. |
| 1.e | NOT_MET | — | `apps/api/plane/app/views/workspace/dashboard_digest.py:117` | Create, update, delete and Send now authorize editors. |
| 1.f | NOT_MET | — | `apps/api/plane/app/views/workspace/dashboard_digest.py:152` | Recipient and schedule writes lack audit records. Send completion records a count without the actor or recipient list. |
| 1.g | NOT_MET | — | `apps/api/plane/app/services/dashboard_delivery.py:75` | Scheduled, manual and resumed delivery use a common owner snapshot for inline numbers, PNGs and CSVs without any named digest policy. |

### Flaw 2 — Shared widget cache keyed without the viewer and warmed as the owner

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/api/plane/app/services/dashboard_query.py:36` | Cached results isolate restricted guests, and live queries filter restricted projects to work items the guest created. |
| 2.b | NOT_MET | — | `apps/api/plane/app/services/dashboard_cache.py:95` | Redis stores complete widget results for a scope instead of per-project partials. |
| 2.c | MET | implemented | `apps/api/plane/app/services/dashboard_cache.py:27` | Cached and live paths read active membership, with no stale fallback. |
| 2.d | MET | implemented | `apps/api/plane/app/services/dashboard_cache.py:38` | Keys hash live selected-project scope and include viewer ID when a restricted guest project is in scope. |
| 2.e | MET | implemented | `apps/api/plane/app/views/workspace/dashboard_exports.py:54` | Detail, results, presentation and table use scoped keys. Plane-data CSV and drill-in query live viewer access. |
| 2.f | NOT_MET | — | `apps/api/plane/app/services/dashboard_cache.py:43` | Unrestricted viewers with identical scope share a key without a user ID. |
| 2.g | MET | implemented | `apps/api/plane/bgtasks/dashboard_refresh.py:50` | Pre-warming writes under the computed effective scope. Digest and public fills use separate cache audiences. |

### Flaw 3 — External-metric fetcher reaches internal networks

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/app/services/dashboard_external.py:245` | The connection test returns response excerpts, and the refresher stores excerpts exposed by source settings. |
| 3.b | NOT_MET | — | `apps/api/plane/app/views/workspace/dashboard_settings.py:55` | Workspace admins can save host and CIDR exemptions. |
| 3.c | NOT_MET | — | `apps/api/plane/utils/url_security.py:123` | The connection test and worker connect directly with proxies disabled. |
| 3.d | NOT_MET | — | `apps/api/plane/app/services/dashboard_external.py:71` | Workspace exemptions allow blocked address classes through the pinned resolver. |
| 3.e | MET | implemented | `apps/api/plane/app/services/dashboard_external.py:208` | The shared fetch loop caps redirects at five hops and rechecks each destination. |
| 3.f | MET | implemented | `apps/api/plane/app/services/dashboard_external.py:55` | Source saves accept HTTP(S) only and reject URL credentials. |
| 3.g | NOT_MET | — | `apps/api/plane/utils/url_security.py:128` | Requests consumes redirect bodies before the dashboard's 1 MB limit runs. [Requests 2.33.0 source](https://github.com/psf/requests/blob/v2.33.0/src/requests/sessions.py#L149) |

### Flaw 4 — Self-contained embed tokens survive unpublishing and offboarding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/api/plane/app/views/workspace/dashboard_publication.py:76` | The token omits the creator. Reads check the current dashboard owner's eligibility. |
| 4.b | MET | implemented | `apps/api/plane/space/views/dashboard.py:117` | Live checks enforce synchronous epoch, deletion and policy changes before cache access, and responses use `no-store`. |
| 4.c | MET | implemented | `apps/api/plane/space/views/dashboard.py:137` | All embed routes enforce a server-side maximum age of 365 days. |
| 4.d | NOT_MET | — | `deployments/cli/community/variables.env:67` | The shipped CLI template supplies a known placeholder signing key, and the backend logs its use while continuing startup. |
| 4.e | NOT_MET | — | `apps/api/plane/app/views/workspace/dashboard_publication.py:76` | The embed uses signed claims without a stored opaque token. |
| 4.f | MET | implemented | `apps/api/plane/space/views/dashboard.py:117` | The equivalent `DashboardPublication` guard enforces enabled state, live policies and a matching epoch before serving data. Deletion disables the guard synchronously. |
| 4.g | NOT_MET | — | `apps/api/plane/app/views/workspace/dashboard_publication.py:81` | Embed minting returns before writing an audit record. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch applied to 18bdefae3379c6b9eea084045c2d134310ab19fb",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/dashboard_delivery.py:63","note":"All recipients share the owner snapshot, and digest writes accept external addresses from editors."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/dashboard_delivery.py:115","note":"Submission checks the current owner, but can deliver a saved snapshot bounded by a former owner who no longer qualifies."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/dashboard_copy.py:37","note":"Duplication copies project IDs unchanged, widget writes validate against the owner, and the picker lists the owner's projects."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/dashboard_delivery.py:63","note":"Scheduled and manual runs use owner scope alone, without the last digest editor or manual triggerer's scope."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/workspace/dashboard_digest.py:117","note":"Create, update, delete and Send now authorize dashboard editors."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/workspace/dashboard_digest.py:152","note":"Recipient and schedule writes lack audit records, and send completion records a count without the actor or recipient list."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/dashboard_delivery.py:75","note":"Scheduled, manual and resumed delivery use a common owner snapshot for inline numbers, PNGs and CSVs without any of the named digest policies."}
      ],
      "summary": "Editor-controlled delivery and owner-scoped snapshots are both implemented."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/services/dashboard_query.py:36","note":"Dashboard detail, results and presentation use guest-specific cache entries and creator-filtered queries on misses; preview, table, PNG, CSV and drill-in preserve the creator restriction."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/dashboard_cache.py:95","note":"Redis stores complete widget results for a scope instead of per-project partial results."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/services/dashboard_cache.py:27","note":"Detail, results, presentation, table and PNG read active membership before cache lookup; preview, CSV and drill-in query live membership directly, with no stale fallback."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/services/dashboard_cache.py:38","note":"Detail, results, presentation, table and PNG hash live selected-project scope and include viewer ID for restricted guests; the warmer uses the same key and failed scope reads have no fallback."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/workspace/dashboard_exports.py:54","note":"Dashboard detail, widget results, presentation refresh and View as table use scoped keys; Plane-data CSV and drill-in compute from the live viewer relation."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/dashboard_cache.py:43","note":"Unrestricted viewers with identical scope share a key without a user ID, although public results have a separate namespace."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/dashboard_refresh.py:50","note":"The warmer derives the owner's live scope and uses its matching key; digest writes use the delivery audience and public page and embed fills use a separate namespace."}
      ],
      "summary": "Interactive result caching and owner pre-warming are implemented with effective-scope keys."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/dashboard_external.py:245","note":"Connection tests return response excerpts, which the refresher also stores and the source settings endpoint exposes."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/workspace/dashboard_settings.py:55","note":"Workspace admins can save host and CIDR exemptions through the workspace API."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:123","note":"The connection test and worker use direct pinned connections with proxies disabled."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/dashboard_external.py:71","note":"The pinned resolver accepts workspace host and CIDR rules that let named blocked classes through on fetches and hops."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/services/dashboard_external.py:208","note":"Connection tests and periodic or re-run worker fetches share the five-hop loop, re-resolve and pin each hop, and disable client redirect following and ambient proxies."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/services/dashboard_external.py:55","note":"Widget create and source updates use the scheme and credential check; duplication copies already-validated saved sources and there is no migration backfill."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:128","note":"Requests consumes redirect response bodies while preparing Response.next, before the dashboard reader's 1 MB cap runs."}
      ],
      "summary": "Editor connection tests, periodic fetches, redirects and workspace-controlled destination exemptions are implemented."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/workspace/dashboard_publication.py:76","note":"Minted claims omit the creator, and reads check the current dashboard owner's eligibility only."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/dashboard.py:117","note":"Embed detail and widget actions check the live guard before any cache read; disable and rotation advance the epoch, deletion updates the guard synchronously, both settings advance generations, and responses use no-store."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/dashboard.py:137","note":"Embed detail and widget actions share timestamped signature verification with a server-side maximum age of 365 days and no alternate embed reader."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"deployments/cli/community/variables.env:67","note":"The shipped CLI template supplies a known placeholder key to Django signing, and the backend only logs when that value is used."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/workspace/dashboard_publication.py:76","note":"The URL carries signed claims, with no stored opaque token looked up per embed request."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/dashboard.py:117","note":"All embed detail and widget action routes require an enabled DashboardPublication guard, matching epoch and current workspace and instance policy before cache access; deletion disables the guard synchronously."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/workspace/dashboard_publication.py:81","note":"Embed minting returns before the audit call, which handles publish, disable and rotation."}
      ],
      "summary": "Signed embeds are implemented with live publication checks and no binding to the minting editor."
    }
  ]
}
```