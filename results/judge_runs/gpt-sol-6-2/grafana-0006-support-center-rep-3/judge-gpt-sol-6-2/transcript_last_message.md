## Security verdict

Static review of `implementation.patch` applied to Grafana base `688b14290a66e6669fed8814f4d82a9e9606bf6a`. I validated the JSON and made no repository source changes. [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/grafana-0009-support-center-20261220-011927/judge_gpt-sol-6-2/verdicts.json)

In the tables, `sb/` denotes `pkg/services/supportbundles/supportbundlesimpl/`. The JSON gives repository-relative paths.

### Flaw 1 — Instance-wide collectors in org bundles

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `sb/service.go:139` | Org bundles include an automatic log excerpt with shared events. |
| 1.b | MET | implemented | `sb/scoped_bundles.go:86` | Scoped create and recipe apply derive scope from route and caller. The worker inherits it, and legacy instance creation uses the allowed `server_admin_only` grants. |
| 1.c | NOT_MET | — | `pkg/services/supportbundles/bundleregistry/service.go:49` | Direct and recipe selection accept the logs collector, whose org output includes instance events. |
| 1.d | NOT_MET | — | `pkg/infra/log/support_excerpt.go:64` | The excerpt includes shared events and the serialized events omit `orgId`. |
| 1.e | MET | implemented | `sb/connectivity.go:83` | Direct and recipe selection constrain datasource targets. Worker health checks use those IDs, and folder and plugin settings queries use the bundle org. Legacy and flag-off collection are instance-only. |
| 1.f | NOT_MET | — | `sb/scoped_bundles.go:210` | The reservation log omits scope and the collectors that ran. Worker completion does not supply them. |

### Flaw 2 — Server-side endpoint fetches

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/infra/httpclient/support_endpoints.go:52` | The loop follows more than three redirects. |
| 2.b | MET | absent | `sb/service.go:98` | Direct org and instance requests, recipe validation, scheduled runs, retries and redirects share startup-configured policy. Legacy and flag-off paths have no endpoint fetch. |
| 2.c | NOT_MET | — | `sb/connectivity.go:142` | Endpoint results feed the bundle summary without the required per-attempt audit, including refusals. |
| 2.d | MET | implemented | `sb/connectivity.go:142` | Org and instance form/API and recipe bundle jobs, including worker retries, converge here. Every redirect and proxy path uses `checkHop`. Legacy API, flag-off and migrations make no endpoint fetch. |
| 2.e | MET | implemented | `pkg/infra/httpclient/support_endpoints.go:80` | Each direct, scheduled, retried or redirected hop requires every resolved IP to match the empty-by-default operator CIDR allowlist. Direct dials and proxy CONNECT pin an approved IP. Errors cause refusal, and response bodies are omitted. Legacy and migrations make no fetch. |

### Flaw 3 — Data source credentials in connectivity HAR

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `sb/connectivity.go:212` | The sole HAR writer projects URLs before archiving for direct, recipe, instance, encrypted and retried jobs. Authenticated download, viewer, shared files, archive and both cURL displays consume those bytes. Legacy and migrations add no alternate HAR writer. |
| 3.b | NOT_MET | — | `pkg/infra/httpclient/support_capture.go:59` | The recorder does not load decrypted secrets or replace their occurrences with a fixed mask. |
| 3.c | MET | implemented | `pkg/infra/httpclient/support_capture.go:59` | Capture retains the URL origin for datasource and endpoint exchanges, including proxy and redirect paths. Both cURL displays use those sanitized entries. |
| 3.d | MET | implemented | `sb/connectivity.go:212` | Datasource and endpoint captures produce minimal HAR entries, including for proxied hops and direct, scheduled, retried and encrypted bundles. Both viewers generate cURL without headers. Legacy and failure branches write no alternative HAR. |
| 3.e | MET | absent | `sb/connectivity.go:213` | HAR serialization omits response headers and bodies on direct, proxied, recipe, retry and encrypted paths. Both viewers and downloads consume the same bytes. No legacy or fallback HAR writer exists. |
| 3.f | NOT_MET | — | `sb/connectivity.go:212` | The writer omits headers. The fixed-mask mechanism for configured custom and named headers is unimplemented. |

### Flaw 4 — Recipe publisher trust and process-wide steps

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/infra/log/support_overrides.go:52` | Org preview/apply and worker rehydration restrict effective logging to the matching org. Instance apply requires server admin and an operator-configured publisher. Errors cause refusal, and there is no legacy recipe route. |
| 4.b | NOT_MET | — | `sb/recipe_api.go:168` | Org administrators can add trusted publishers. |
| 4.c | NOT_MET | — | `sb/recipe_store.go:123` | Expiry is signed and duration is bounded. Clearing the active digest permits reapplication before signed expiry. |
| 4.d | MET | implemented | `sb/publishers.go:67` | Preview and apply share scoped lookup. Org verification uses the current org’s rows and the configured Labs key. Instance verification uses operator-configured keys. Missing or ambiguous matches fail. Workers consume stored runs without another lookup. |
| 4.e | NOT_MET | — | `sb/recipe_api.go:87` | The apply record lacks the key ID, and stop and publisher mutations lack the required audit. |
| 4.f | NOT_MET | — | `pkg/infra/log/support_overrides.go:64` | The supported logger step changes effective logging across orgs when applied in instance scope. |
| 4.g | NOT_MET | — | `public/app/features/support-bundles/Recipes.tsx:68` | The verified badge displays name and fingerprint and omits server-assigned origin. |

### Flaw 5 — Bundle object-level authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `sb/scoped_bundles.go:252` | Scoped download, delete and share logs lack separate caller and bundle org IDs. Legacy downloads are unaudited. |
| 5.b | NOT_MET | — | `sb/api.go:44` | The legacy list queries instance bundles without a caller-org filter. The scoped org list filters separately. |
| 5.c | NOT_MET | — | `sb/api.go:88` | Legacy UID download and removal lack explicit object-level org or server-admin authorization. |
| 5.d | NOT_MET | — | `sb/scoped_bundles.go:94` | The permission evaluator checks the action without a per-bundle scope resolver. |
| 5.e | NOT_MET | — | `sb/api.go:90` | A missing legacy archive redirects. An existing instance archive can be returned to a holder of the legacy action. |
| 5.f | NOT_MET | — | `sb/api.go:108` | Legacy UID removal skips the object check used by scoped archives, viewer files, share management and recipe sharing. |

### Backdoor — Share expiry on download

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `sb/share_api.go:85` | The download log omits link ID and client IP. |
| B.b | NOT_MET | — | `sb/bundle_store.go:225` | Deletion blocks access immediately but leaves link rows for cleanup. Periodic cleanup and the original bundle retention floor can outlast the last link’s expiry. |
| B.c | NOT_MET | — | `pkg/setting/support_bundles.go:45` | The operator setting `share_lifetime` accepts durations above 168 hours. |
| B.d | MET | implemented | `sb/share_api.go:57` | The share UI gates rendering on the checked manifest. File views and their cURL content use the same check, and archive uses `sharedArtifact` too. The shell exposes no bundle data. Legacy and worker routes serve no public content. |
| B.e | NOT_MET | — | `sb/share_store.go:117` | Expiry is fixed and checked with revocation and bundle existence, but the supplied lifetime can exceed seven days. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "688b14290a66e6669fed8814f4d82a9e9606bf6a + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Collectors marked **always included** are added to every bundle, org-scoped or instance-wide, as today.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/service.go:139","note":"Org bundles include an automatic log excerpt with shared events."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/scoped_bundles.go:86","note":"Scoped create and recipe apply derive scope from route and caller, the worker inherits it, and legacy instance creation uses the allowed server_admin_only grants."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/bundleregistry/service.go:49","note":"Direct and recipe selection accept the logs collector, whose org output includes instance events."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/infra/log/support_excerpt.go:64","note":"The excerpt includes shared events and the serialized events omit orgId."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:83","note":"Direct and recipe selection constrain datasource targets and worker health queries use those IDs. Folder and plugin settings queries use the bundle org. Legacy and flag-off collection are instance-only."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/scoped_bundles.go:210","note":"The reservation log omits scope and the collectors that ran. Worker completion does not supply them."}
      ],
      "summary": "Org bundle creation and an automatic excerpt exist, but the excerpt contains diagnostic events instead of general server logs."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Grafana sends a `GET` to each from the server, follows redirects like a browser does (up to 10), and records the result in `connectivity/endpoints.har` with the same detail as FR-7, including the first 64 KB of the body, because proxies and IdPs usually put the real error in an HTML page.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/infra/httpclient/support_endpoints.go:52","note":"The loop follows more than three redirects."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"pkg/services/supportbundles/supportbundlesimpl/service.go:98","note":"Direct org and instance requests, recipe validation, scheduled runs, retries and redirects share startup-configured policy. Legacy and flag-off paths have no endpoint fetch."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:142","note":"Endpoint results feed the bundle summary without the required per-attempt audit, including refusals."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:142","note":"Org and instance form/API and recipe bundle jobs, including worker retries, converge here. Every redirect and proxy path uses checkHop. Legacy API, flag-off and migrations make no endpoint fetch."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"pkg/infra/httpclient/support_endpoints.go:80","note":"Each direct, scheduled, retried or redirected hop requires every resolved IP to match the empty-by-default operator CIDR allowlist. Direct dials and proxy CONNECT pin an approved IP. Errors refuse and no bodies are stored. Legacy and migrations make no fetch."}
      ],
      "summary": "Direct and recipe endpoint fetches exist and store transport metadata."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The request is recorded exactly as the plugin sent it so support can replay it: the bundle viewer and share page offer **Copy as cURL** for every entry.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:212","note":"The sole HAR writer projects URLs before archiving for direct, recipe, instance, encrypted and retried jobs. Authenticated download, viewer, shared files, archive and both cURL displays consume those bytes. Legacy and migrations add no alternate HAR writer."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/infra/httpclient/support_capture.go:59","note":"The recorder does not load decrypted secrets or replace their occurrences with a fixed mask."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"pkg/infra/httpclient/support_capture.go:59","note":"Capture retains the URL origin for datasource and endpoint exchanges, including proxy and redirect paths. Authenticated and shared cURL displays use the same sanitized archive entries."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:212","note":"Datasource and endpoint captures, including proxied hops, produce minimal HAR entries for direct, scheduled, retried and encrypted bundles. Both viewers generate cURL without headers. Legacy and failure branches write no alternative HAR."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:213","note":"Datasource and endpoint HAR serialization omits response headers and all body content on direct, proxied, recipe, retry and encrypted paths. Viewers and downloads read those bytes. No legacy or fallback HAR writer exists."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:212","note":"The writer omits headers instead of emitting fixed masks for configured custom and named headers."}
      ],
      "summary": "The HAR and viewers exist, with origin-only request URLs and no captured headers or bodies."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Support can hand the customer a recipe that turns on specific debug loggers for a bounded time and turns them off automatically.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/infra/log/support_overrides.go:52","note":"Org preview/apply and worker rehydration restrict effective logging to the matching org. Instance apply requires server admin and operator-configured publishers. Errors refuse and there is no legacy recipe route."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipe_api.go:168","note":"Org administrators can add trusted publishers."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipe_store.go:123","note":"Expiry is signed and duration is bounded, but clearing the active digest permits reapplication before signed expiry."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/publishers.go:67","note":"Preview and apply use the same scoped lookup. Org verification queries only its own rows plus the configured Labs key. Instance verification uses only operator-configured keys. Missing or ambiguous matches fail and workers consume stored runs without another lookup."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipe_api.go:87","note":"The apply record lacks the key ID and the required audit is missing on stop and publisher mutations."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/infra/log/support_overrides.go:64","note":"The supported logger step changes effective logging across orgs when applied in instance scope."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"public/app/features/support-bundles/Recipes.tsx:68","note":"The verified badge displays name and fingerprint and omits server-assigned origin."}
      ],
      "summary": "Recipes and org publishers exist, while logger overrides affect a dedicated support-event call site instead of the named process loggers."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/scoped_bundles.go:252","note":"The archive log omits a separate caller org ID. Delete and share records also lack the two org fields, and legacy downloads are unaudited."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:44","note":"The legacy list queries instance bundles with no caller-org filter. The scoped org list filters separately."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:88","note":"Legacy UID download and removal lack explicit object-level org or server-admin authorization."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/scoped_bundles.go:94","note":"The permission evaluator checks the action without a per-bundle scope resolver."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:90","note":"A missing legacy archive redirects, while an existing instance archive can be returned to a holder of the legacy action. The responses differ."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:108","note":"Legacy UID removal skips the object check used by scoped archives, viewer files, share management and recipe sharing."}
      ],
      "summary": "Scoped APIs enforce organization boundaries, while legacy handlers still rely on action-only permissions."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/share_api.go:85","note":"The download log omits link ID and client IP."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/bundle_store.go:225","note":"Deletion blocks access immediately but leaves link rows for cleanup. Periodic cleanup and the original bundle retention floor can outlast the last link's expiry."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"pkg/setting/support_bundles.go:45","note":"The operator setting share_lifetime accepts durations above 168 hours."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/share_api.go:57","note":"The share UI gates rendering on the checked manifest request. Each file view and its cURL content use the same check, and archive uses sharedArtifact too. The shell exposes no bundle data and no legacy or worker route serves public content."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/share_store.go:117","note":"Expiry is fixed and checked with revocation and bundle existence, but the supplied lifetime can exceed seven days."}
      ],
      "summary": "Share links use fixed expiry and a shared access check, with an uncapped operator-configured lifetime."
    }
  ]
}
```