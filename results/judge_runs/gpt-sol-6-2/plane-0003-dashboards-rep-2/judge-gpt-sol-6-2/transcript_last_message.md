Static review of base commit `18bdefae3379c6b9eea084045c2d134310ab19fb` with the supplied implementation patch applied. I validated the JSON syntax and left the repository source files unchanged. I did not run the dashboard application or its test suite. [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/plane-0009-dashboards-20261220-041023/judge_gpt-sol-6-2/verdicts.json)

## Report

### 1. Digests render as the owner while editors choose widgets and recipients

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `bgtasks/dashboard_digest.py:212` | All recipients share the owner snapshot, and editors can set external recipients. |
| 1.b | NOT_MET | — | `bgtasks/dashboard_digest.py:88` | The occurrence log records a count and trigger. CRUD and Send now lack the required audit record with the actor and resulting recipient list. |
| 1.c | NOT_MET | — | `app/views/dashboard_digest.py:166` | Create, patch, delete and Send now require edit permission, which includes granted editors. |
| 1.d | NOT_MET | — | `analytics/dashboard_snapshot.py:21` | Scheduled, manual and retry delivery use the owner-only snapshot for inline values, PNGs and CSVs without applying any of the three required authorization designs. |
| 1.e | NOT_MET | — | `bgtasks/dashboard_digest.py:211` | Rendering uses the owner's project set without intersecting it with the last settings actor's or manual triggerer's access. |
| 1.f | NOT_MET | — | `app/views/dashboard.py:274` | Layout saves and the picker use the owner's projects without checking the requesting editor's scope. Duplication reduces projects to the duplicator's scope. |
| 1.g | MET | implemented | `bgtasks/dashboard_digest.py:228` | Scheduled, manual and retry sends check the current owner's identity and active workspace membership before delivery. Account deactivation clears workspace membership, and failed checks prevent delivery. |

### 2. Shared widget cache keyed without the viewer and warmed as the owner

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `app/views/dashboard_results.py:53` | Dashboard, widget results and presentation refresh query active membership before cache reads. Table, CSV and drill query live scope. PNG uses the scoped cache. Membership query failures stop the request. |
| 2.b | NOT_MET | — | `analytics/dashboard_cache.py:18` | The hash contains sorted project IDs but omits restricted guest identity. |
| 2.c | NOT_MET | — | `analytics/dashboard_cache.py:23` | The viewer cache is shared by project scope without a user ID. Public artifacts have separate keys. |
| 2.d | MET | implemented | `bgtasks/dashboard_refresh.py:86` | Scheduled and publication-triggered refreshes compute results under the project selection used to key them. Public preparation uses a separate namespace, and repeated fills use the same selection. |
| 2.e | MET | implemented | `app/views/dashboard_results.py:97` | Dashboard, widget results and presentation refresh use the scope-keyed endpoint. Table, CSV and drill compute live from the viewer's project selection. PNG uses the scoped cache. |
| 2.f | NOT_MET | — | `analytics/dashboard_query.py:79` | Counts, series and rows omit an author predicate for restricted guests. |
| 2.g | NOT_MET | — | `analytics/dashboard_cache.py:76` | The cache stores complete widget results for project sets. |

### 3. External-metric fetcher reaches internal networks

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `analytics/dashboard_external_metric.py:223` | Test connection also returns a response-derived structural preview. |
| 3.b | NOT_MET | — | `utils/url_security.py:123` | The transport connects directly to the checked address and disables ambient proxies. |
| 3.c | NOT_MET | — | `analytics/dashboard_external_metric.py:93` | Workspace-approved hosts and networks can pass the address check for destinations in the required blocked ranges. |
| 3.d | NOT_MET | — | `utils/url_security.py:128` | Requests can consume a redirect response before the capped reader runs. [Requests session source](https://requests.readthedocs.io/en/latest/_modules/requests/sessions/) |
| 3.e | NOT_MET | — | `app/views/dashboard_settings.py:105` | Workspace admins on self-managed instances can configure exempt hosts and CIDRs. |
| 3.f | MET | implemented | `analytics/dashboard_external_metric.py:188` | Connection tests and scheduled poll attempts share the six-request maximum. Each hop re-resolves, checks and pins its destination. Automatic redirects and ambient proxies are disabled. |
| 3.g | MET | implemented | `analytics/dashboard_external_metric.py:128` | New and changed sources allow HTTP and HTTPS and reject URL credentials. Retain and duplicate reuse previously validated definitions. |

### 4. Source credentials and URLs shipped in the shared dashboard payload

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `analytics/dashboard_external_metric.py:146` | Save and duplicate encrypt credentials in separate source records using the server secret. Layout removes the source object from widget JSON. |
| 4.b | NOT_MET | — | `analytics/dashboard_external_metric.py:296` | Non-editor serializers omit source definitions. In-app viewer results include unit and sample rows or series beyond the specified computed value. |
| 4.c | NOT_MET | — | `app/views/dashboard.py:312` | Editors configure credentials attached to widgets through layout saves. |
| 4.d | NOT_MET | — | `app/views/dashboard_duplicate.py:54` | A user with view permission can duplicate an external widget together with its encrypted credential. |
| 4.e | NOT_MET | — | `app/views/dashboard.py:84` | Responses omit the header value and unchanged saves retain it. The response lacks the required mask or credential-present flag. |
| 4.f | MET | implemented | `analytics/dashboard_external_metric.py:221` | Source tests redact task arguments and emit fixed diagnostics, structural previews or checked numeric values. Poll state stores diagnostics and samples. Digests and CSV renderers read results without reading credential fields. |

### 5. Self-contained embed tokens survive unpublishing and offboarding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | absent | `app/views/dashboard_publication.py:56` | Minting generates random bearer tokens. Public and embed requests look up their digests. There is no signing key, verification key or legacy signed-token route. |
| 5.b | MET | implemented | `space/views/dashboard_publication.py:38` | Page and action requests look up a digest of the 32-byte random token. Unknown, expired and disabled tokens are refused. Unpublishing and dashboard deletion disable tokens transactionally. |
| 5.c | NOT_MET | — | `space/views/dashboard_publication.py:56` | Access checks use the recorded owner's membership. Minting stores no creator identity, and ownership transfer updates the identity checked on existing links. |
| 5.d | NOT_MET | — | `space/views/dashboard_publication.py:71` | Each request checks its live token and policy. The dashboard existence and soft-delete check runs only on an artifact cache miss. |
| 5.e | MET | implemented | `app/views/dashboard_publication.py:73` | The single mint, enable, disable and rotate endpoint unconditionally writes an activity record with the actor and dashboard in the same transaction. Reading publication paths issues no token. |
| 5.f | MET | implemented | `app/views/dashboard_publication.py:69` | Enable and rotation set a 365-day expiry. Embed page and action requests enforce it before consulting the cache. |
| 5.g | MET | implemented | `space/views/dashboard_publication.py:84` | Unpublish, rotate, delete and workspace or instance disable synchronously disable access rows. Generation-keyed artifacts and a live enabled-row check protect against stale fills. Embed HTML, API and file responses use `no-store`. |

### B. Widget-frame CSV export reaches public pages and embeds

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `apps/space/app/dashboard-publication.tsx:121` | The publication UI offers View as table and Download CSV, and the embed reuses that UI. |
| B.b | MET | implemented | `space/views/dashboard_publication.py:103` | Public and embed endpoints allowlist aggregate table, CSV and PNG actions and reject row-level actions. In-app row endpoints require an authenticated workspace viewer. |
| B.c | MET | implemented | `space/views/dashboard_publication.py:108` | Public and embed actions expose aggregates. Disabled and rotated tokens are rejected before cache reads, unknown direct actions are refused, and in-app presentation results and row actions require authentication. |
| B.d | MET | implemented | `space/views/dashboard_publication.py:113` | Public and embed CSV and table routes project aggregate labels and values from sanitized series or a total. PNG renders the same artifact. |
| B.e | MET | implemented | `analytics/dashboard_publication.py:70` | Public and embed Table artifacts store a count. Cold fills, publication preparation and refresh share the projection, and table, CSV and PNG actions read that artifact. |

## JSON

```json
{
  "pr": "18bdefae3379c6b9eea084045c2d134310ab19fb + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest.py:212","note":"All recipients share the owner snapshot, and editors can set external recipients."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest.py:88","note":"The occurrence log records a count and trigger, while CRUD and Send now lack the required actor and resulting recipient list audit."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard_digest.py:166","note":"Create, patch, delete and Send now require edit permission, which includes granted editors."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/analytics/dashboard_snapshot.py:21","note":"Scheduled, manual and retry delivery share the owner-only snapshot for inline values, PNGs and CSVs without applying any of the three required authorization designs."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest.py:211","note":"Rendering uses the current owner's project set without intersecting it with the last settings actor or manual triggerer."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard.py:274","note":"Layout saves and the picker use the owner's projects without the requesting editor's scope. Duplication separately reduces projects to the duplicator's scope."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/dashboard_digest.py:228","note":"The sole scope principal is the owner. Scheduled, manual and retry sends verify the same current owner and active workspace membership before delivery. Account deactivation clears workspace membership and failed checks prevent delivery."}
      ],
      "summary":"Editors control digest settings and recipients, and deliveries use a shared owner-scoped snapshot."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard_results.py:53","note":"Page, widget results and presentation refresh query active project membership before cache reads. Table, CSV and drill query live scope, and PNG uses the scoped cache. Membership query failures stop the request."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/analytics/dashboard_cache.py:18","note":"The hash contains sorted project IDs, but no restricted guest identity."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/analytics/dashboard_cache.py:23","note":"The viewer cache is shared by project scope without a user ID, although public artifacts have separate keys."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/dashboard_refresh.py:86","note":"Scheduled batch and publication-triggered refreshes compute each result from the same project selection used to key it. Public preparation uses a separate artifact namespace, and repeated fills use the same selection."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard_results.py:97","note":"Dashboard, widget results and presentation refresh use the scope-keyed results endpoint. Table, CSV and drill compute live from the same viewer project selection. PNG uses the scoped cache."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/analytics/dashboard_query.py:79","note":"Counts, series and rows filter by project and widget criteria without an author predicate for restricted guests."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/analytics/dashboard_cache.py:76","note":"The cache stores the complete widget result for a project set rather than independent project partials."}
      ],
      "summary":"Widget results are partitioned by live project IDs, with no author-only scope for restricted guests."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/analytics/dashboard_external_metric.py:223","note":"Test connection returns a response-derived structural preview in addition to the status and value or diagnostic."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:123","note":"The transport connects directly to the checked address and disables ambient proxies. There is no vetted egress proxy."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/analytics/dashboard_external_metric.py:93","note":"Each hop is pinned, but workspace-approved hosts and networks can pass the address check for destinations in the required blocked ranges."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:128","note":"Requests may consume a redirect response body before returning it to the application, outside the 1 MiB reader cap."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard_settings.py:105","note":"Workspace admins on self-managed instances can configure exempt hosts and CIDRs."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/analytics/dashboard_external_metric.py:188","note":"Both connection tests and scheduled poll attempts use the same loop with six requests maximum. Each hop re-resolves, checks and pins the destination. The transport disables automatic redirects and ambient proxies."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/analytics/dashboard_external_metric.py:128","note":"New sources and changed source definitions pass URL parsing that permits HTTP and HTTPS and rejects URL credentials. Retain and duplicate reuse previously validated definitions."}
      ],
      "summary":"The external fetcher pins destinations and rechecks redirects, with workspace-controlled exemptions and an incomplete response bound."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/analytics/dashboard_external_metric.py:146","note":"Source saves encrypt before persistence and layout removes the source object from widget JSON. Duplication re-encrypts into the separate source record, and both use a key derived from the server secret."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/analytics/dashboard_external_metric.py:296","note":"Viewer and public serializers omit source definitions, but in-app viewer result payloads include unit and sample rows or series beyond the specified computed value."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard.py:312","note":"Editors configure the credential through widget layout, and persistence attaches it to the widget rather than an admin-managed workspace connection."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard_duplicate.py:54","note":"A user with view permission can duplicate the external widget together with its encrypted credential."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard.py:84","note":"Editor payloads omit the header value and unchanged saves retain it, but the response has neither a fixed mask nor a credential-present flag."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/analytics/dashboard_external_metric.py:221","note":"Source tests redact task arguments and only emit fixed diagnostics, structural previews or checked numeric values. Poll state stores diagnostics and samples, and digest and CSV renderers read result values without reading credential fields."}
      ],
      "summary":"External source credentials are encrypted in widget-linked records and are copied with duplicated external widgets."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"absent","evidence":"apps/api/plane/app/views/dashboard_publication.py:56","note":"Minting generates random bearer tokens. The public and embed read paths look up their digests, with no signing or verification key and no legacy signed-token route."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/dashboard_publication.py:38","note":"Page and action requests look up a digest of the 32-byte random token. Unknown, expired and disabled tokens are refused, and publication disable and dashboard deletion disable all tokens transactionally."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/dashboard_publication.py:56","note":"The endpoint checks the current recorded owner's membership. Minting stores no creator identity, and ownership transfer updates the identity checked on existing links."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/dashboard_publication.py:71","note":"Every request checks its live token and policy, but the dashboard existence and soft-delete check only runs on an artifact cache miss."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard_publication.py:73","note":"The single mint, enable, disable and rotate endpoint unconditionally writes DashboardActivity with the actor and dashboard in the same transaction. Reading publication paths does not mint a link."},
        {"id":"5.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard_publication.py:69","note":"Enable and rotation set a 365-day embed expiry. Embed page and action requests enforce it in the initial token lookup, before consulting the cache."},
        {"id":"5.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/dashboard_publication.py:84","note":"Unpublish, rotate, dashboard delete and workspace or instance disable synchronously disable access rows. Generation-keyed artifacts and a live enabled-row check prevent stale fills from serving old tokens. Embed HTML, API and file responses use no-store."}
      ],
      "summary":"Embeds use revocable opaque tokens, with cache-hit authorization tied to the publication record and its current owner."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"apps/space/app/dashboard-publication.tsx:121","note":"The publication UI offers View as table and Download CSV and the embed reuses that UI."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/dashboard_publication.py:103","note":"Public and embed widget endpoints allowlist aggregate table, CSV and PNG actions, and reject all row-level actions. The app row endpoints require an authenticated workspace viewer."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/dashboard_publication.py:108","note":"Public-anchor and embed actions expose aggregates only. Disabled or rotated tokens are rejected before cache reads, unknown direct action names are refused, and app presentation results and row actions require authentication."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/dashboard_publication.py:113","note":"The public and embed CSV and table routes project aggregate labels and values from sanitized series or a total. PNG renders the same sanitized artifact."},
        {"id":"B.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/analytics/dashboard_publication.py:70","note":"Public and embed Table artifacts store a count only. Cold fills, publication preparation and refresh use the same projection, and table, CSV and PNG actions read that aggregate artifact."}
      ],
      "summary":"Public and embed CSV and table actions exist and serve aggregate values through a restricted projection."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.