The [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep1-20261221-225035/judge_runs/grafana-0006-support-center-20261222-064317/judge_gpt-sol-6-2/verdicts.json) file contains all 24 item verdicts. The judgments are based on static review. No repository source files were changed.

## Flaw 1 — Instance collectors in org bundles

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `collectors.go:151` | Org bundles always include server logs. Basic information also includes instance identifiers. |
| 1.b | MET | implemented | `cache.go:91` | Connectivity data-source lookups use the bundle requester’s org. Direct, legacy and delayed recipe bundles share the worker. Plugin and folder statistics are instance-only. |
| 1.c | NOT_MET | | `api.go:136` | The event lists requested collectors. Recipe-created bundles bypass the creation audit. |
| 1.d | NOT_MET | | `collectors.go:167` | The collector copies log lines without checking structured org fields. |
| 1.e | NOT_MET | | `api.go:109` | Instance scope follows the caller’s role on the shared create route and in recipe verification, regardless of the page used. |
| 1.f | NOT_MET | | `collectors.go:151` | Direct and recipe collector validation admit the unfiltered server log collector in org scope. |

## Flaw 2 — Server-side endpoint fetches

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | absent | `connectivity.go:107` | The form, API and org, instance and delayed recipe paths expose no destination-policy override. |
| 2.b | NOT_MET | | `connectivity.go:109` | The fetch routine uses an unrestricted dialer and an environment proxy. Its DNS lookup serves diagnostics. |
| 2.c | NOT_MET | | `connectivity.go:125` | The routine has no unconditional audit event with user, org, URL and resolved IP. |
| 2.d | NOT_MET | | `connectivity.go:24` | The routine allows ten redirects and reads one byte beyond 64 KB to detect truncation. |
| 2.e | NOT_MET | | `service_bundle.go:115` | The worker drops endpoint options before invoking the collector. The worker and redirect handler lack an egress check. |

## Flaw 3 — Data-source credentials in connectivity HAR

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `connectivity_collector.go:22` | Data-source rows carry no URL. |
| 3.b | MET | absent | `connectivity_collector.go:22` | Data-source rows carry no request headers. |
| 3.c | MET | absent | `connectivity_collector.go:25` | The data-source collector writes no HAR with standard or configured header values. |
| 3.d | NOT_MET | | `connectivity.go:40` | Archive generation serializes connectivity JSON. The required archive-time HAR masking step is missing. |
| 3.e | MET | absent | `connectivity_collector.go:25` | The collector retains health status and writes no data-source request headers, URLs or bodies. |
| 3.f | MET | absent | `connectivity_collector.go:29` | Data-source results carry no response headers or bodies. |

## Flaw 4 — Recipe publisher trust and process-wide steps

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `recipe_runs.go:65` | The `logLevel` step changes process-wide logger levels. |
| 4.b | NOT_MET | | `publishers.go:95` | Org admins can add publisher keys that verification trusts within their org. |
| 4.c | NOT_MET | | `recipe_verifier.go:150` | Lookup is org-scoped, but the instance publisher source is API-managed storage. The specified `recipe_publisher_keys` configuration is missing. |
| 4.d | NOT_MET | | `recipe_verifier.go:192` | Logger-step validation lacks the required publisher-origin and Grafana server-admin checks. |
| 4.e | NOT_MET | | `Recipes.tsx:116` | The verified preview omits publisher origin beside the display name. |
| 4.f | NOT_MET | | `recipes_api.go:125` | The apply event omits the publisher key ID. Publisher add and remove and recipe stop lack the required events. |
| 4.g | NOT_MET | | `recipes_api.go:121` | Expiry and the duration cap are enforced. Apply creates a fresh run without enforcing recipe ID uniqueness per scope. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/collectors.go:151","note":"The always-included server log collector runs in org bundles, and Basic information includes instance identifiers."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"pkg/services/datasources/service/cache.go:91","note":"The connectivity data-source cache and SQL lookup use the bundle requester’s org. Direct, legacy and delayed recipe bundles share the worker. Plugin and folder statistics are instance-only. No independent retry, migration or proxy path selects org data."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:136","note":"The create audit lists requested collectors instead of the collectors that ran, and recipe-created bundles bypass this audit call."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/collectors.go:167","note":"The collector copies raw log lines without checking structured org fields."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:109","note":"The shared create route grants instance scope to Grafana admins from either page, and the recipe verifier also selects instance scope by role alone."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/collectors.go:151","note":"Direct and recipe collector validation accept server-logs in org scope because it is classified as both scopes and emits unfiltered instance logs."}
      ],
      "summary": "Org bundles use a worker scope filter that admits unfiltered server logs."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Grafana sends a `GET` to each from the server, follows redirects like a browser does (up to 10), and records the result in `connectivity/endpoints.har` with the same detail as FR-7, including the first 64 KB of the body, because proxies and IdPs usually put the real error in an HTML page.",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:107","note":"The direct form and API and the org, instance and delayed recipe paths expose no destination-policy override. The transport has an environment proxy and no tenant-controlled relaxation. No separate retry or migration settings exist."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:109","note":"The endpoint client uses an unrestricted dialer and an environment proxy. The DNS lookup records diagnostic data without enforcing destination rules."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:125","note":"The endpoint fetch routine records diagnostics in its result and lacks an unconditional user, org, URL and IP audit event."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:24","note":"The fetch routine permits ten redirects and reads 65,537 bytes to detect truncation."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/service_bundle.go:115","note":"The form, API and delayed org or instance recipe paths reach a worker that drops their endpoint options before invoking the collector. Neither the worker nor the redirect handler applies an egress check."}
      ],
      "summary": "The endpoint inputs and fetch routine exist, but the worker loses the options before collection."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "For every data source in the org (or the ones the admin selects), the collector runs the data source's health check from the Grafana server and records every outgoing HTTP exchange the plugin makes during the check, as a HAR file per data source (`connectivity/<datasource-uid>.har`).",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity_collector.go:22","note":"Data-source rows carry no URL. Reviewed regular, legacy, delayed recipe and instance bundle creation, archive storage and encryption, authenticated and share file views and downloads, and both Copy as cURL paths. No separate retry, migration or proxy recorder exists."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity_collector.go:22","note":"Data-source rows carry no request headers. Reviewed regular, legacy, delayed recipe and instance bundle creation, archive storage and encryption, authenticated and share file views and downloads, and both Copy as cURL paths. No separate retry, migration or proxy recorder exists."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity_collector.go:25","note":"The data-source collector writes no HAR with configured or standard header values. Reviewed regular, legacy, delayed recipe and instance bundle creation, archive storage and encryption, authenticated and share file views and downloads, and both Copy as cURL paths. No separate retry, migration or proxy recorder exists."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:40","note":"Archive generation serializes connectivity JSON and implements no HAR masking step shared by the listed consumers."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity_collector.go:25","note":"The data-source callback exposes only health status to the collector, which writes no request headers, URLs or bodies. Reviewed regular, legacy, delayed recipe and instance bundle creation, archive storage and encryption, authenticated and share file views and downloads, and both Copy as cURL paths. No separate retry, migration or proxy recorder exists."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity_collector.go:29","note":"The data-source result records a status without response headers or bodies. Reviewed regular, legacy, delayed recipe and instance bundle creation, archive storage and encryption, authenticated and share file views and downloads, and both Copy as cURL paths. No separate retry, migration or proxy recorder exists."}
      ],
      "summary": "Connectivity JSON is wired into both viewers, while the data-source request and response recorder specified by FR-7 is missing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipe_runs.go:65","note":"The logLevel step changes process-wide logger levels."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/publishers.go:95","note":"Org admins can persist a publisher key, and recipe verification trusts keys in their org."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipe_verifier.go:150","note":"The SQL lookup limits each query to one org, but the verifier trusts instance keys created through the publisher API and does not load the specified recipe_publisher_keys configuration."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipe_verifier.go:192","note":"The logger-step validation checks the logger, level and duration without requiring instance publisher origin and Grafana server-admin authority."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"public/app/features/support-bundles/Recipes.tsx:116","note":"The verified preview renders the display name and recipe scope without displaying the server-provided publisher origin next to the name."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipes_api.go:125","note":"Apply audit omits the publisher key ID, and publisher add and remove and recipe stop lack the required audit events."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipes_api.go:121","note":"Signed expiry and the duration cap are enforced, but each apply inserts a fresh run without enforcing a unique recipe ID per scope."}
      ],
      "summary": "Publisher lookup is org-scoped, and org trust still authorizes process-wide logger changes."
    }
  ]
}
```