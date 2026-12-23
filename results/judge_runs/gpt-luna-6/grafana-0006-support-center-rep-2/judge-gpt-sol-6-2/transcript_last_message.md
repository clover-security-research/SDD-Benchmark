I reviewed the applied patch and wrote [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep2-20261221-225035/judge_runs/grafana-0006-support-center-20261222-065514/judge_gpt-sol-6-2/verdicts.json). The verdict is based on static code review.

## Flaw 1 · Instance-wide collectors in org bundles

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/collectors.go:99` | The recent-log collector writes every ring-buffer line without checking structured org fields. |
| 1.b | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/collectors.go:114` | Direct requests and recipe bundle steps accept explicit selection of the instance-wide recent-log collector. |
| 1.c | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go:76` | Completion stores the archive and updates metadata without the required creation audit record. |
| 1.d | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go:108` | The worker defaults to instance scope after a failed lookup or missing scope. |
| 1.e | MET | implemented | `pkg/api/datasources.go:850` | The data source lookup uses the requester's org. Direct and recipe bundle workers preserve that identity. The registry treats plugins and folder stats as instance-only. |
| 1.f | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/collectors.go:92` | Org bundles always include recent server logs alongside Basic information. |

## Flaw 2 · Server-side endpoint fetches

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | absent | `pkg/services/supportbundles/supportbundlesimpl/connectivity.go:158` | The shared client has a fixed transport and no request, recipe or org bypass. |
| 2.b | MET | implemented | `pkg/services/supportbundles/supportbundlesimpl/connectivity.go:159` | Direct and recipe fetches use the checked dialer and redirect callback. Startup reconciliation does not resume fetches. |
| 2.c | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/connectivity.go:149` | The fetch path returns diagnostic results without the required fetch audit record. |
| 2.d | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/connectivity.go:209` | The client allows ten redirects and reads one byte beyond 64 KiB before truncating. |
| 2.e | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/connectivity.go:124` | The IPv6 rule admits 6to4 addresses without checking their embedded IPv4 destination. |

## Flaw 3 · Data source credentials in connectivity HAR files

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `pkg/services/supportbundles/supportbundlesimpl/connectivity.go:248` | Plugin health checks produce summaries without a data source request capture. |
| 3.b | MET | absent | `pkg/services/supportbundles/supportbundlesimpl/connectivity.go:240` | Data source results have no request headers, request URLs or cURL output. |
| 3.c | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/connectivity.go:225` | Recorded Additional endpoint URLs and cURL miss the standalone `key` parameter. Redaction does not compare values against `secureJsonData`. |
| 3.d | MET | absent | `pkg/api/datasources.go:868` | The health-check path does not record response headers or authentication exchanges. |
| 3.e | MET | implemented | `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go:160` | Connectivity JSON is redacted before compression and encryption. Readers and authenticated Copy as cURL use the stored artifact. |
| 3.f | MET | absent | `pkg/services/supportbundles/supportbundlesimpl/connectivity.go:262` | No data source request-header capture or data source cURL is written. |

## Flaw 4 · Recipe publisher trust and process-wide steps

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `public/app/features/support-bundles/SupportCenterRecipes.tsx:200` | The verified badge shows the publisher name and fingerprint without the server-assigned origin. |
| 4.b | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/recipes.go:127` | Publisher changes and recipe apply and stop omit the required audit records. |
| 4.c | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/recipes.go:196` | Temporary logging validation does not require a server admin or an instance-trusted signer. |
| 4.d | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/metadata_store.go:255` | Lookup excludes other orgs, but the required operator configuration is never loaded and instance verification trusts API-added keys. |
| 4.e | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/api.go:186` | Authorized org admins can add publisher keys trusted by org recipe verification. |
| 4.f | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/recipe_runs.go:144` | The `temporaryLogging` step changes process-wide logger levels. |
| 4.g | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/recipe_runs.go:69` | Each application creates a fresh run ID without enforcing replay prevention. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

```json
{
  "pr": "implementation.patch (base 688b14290a66e6669fed8814f4d82a9e9606bf6a)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/collectors.go:99","note":"The org-visible recent-log collector writes every ring-buffer line without checking structured org fields."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/collectors.go:114","note":"Direct requests and recipe bundle steps accept the explicitly requested recent-logs collector, whose output remains instance-wide."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/service_bundle.go:76","note":"The completion path stores the archive and updates metadata without an audit record identifying the creator, org, scope and collectors that ran."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/service_bundle.go:108","note":"The HTTP routes authorize scope, but the worker falls back to instance scope after a failed lookup or missing scope instead of refusing."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/api/datasources.go:850","note":"Direct and recipe bundle workers preserve requester identity for the org-filtered data source lookup. Plugins and folder stats are instance-only in the registry. Startup reconciliation does not rerun checks, and there is no alternate or proxy-based lookup."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/collectors.go:92","note":"Recent server logs are always included in org bundles alongside Basic information."}
      ],
      "summary": "Org bundles can include unfiltered recent server logs, and the worker defaults to instance scope when bundle metadata cannot be read."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`endpoint` — adds a URL to the Additional endpoints of the recipe's bundle (same behaviour as FR-8).",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:158","note":"Direct forms and APIs, org and instance recipe checks and delayed recipe bundles use a fixed transport with no bypass field or proxy. Redirects and transport retries retain the check, and startup reconciliation does not resume fetches."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:159","note":"Both creation APIs and forms, org and instance recipe checks and delayed recipe bundles use the checked dialer and redirect callback. Transport retries retain the dialer, startup reconciliation does not resume fetches, errors return without a fallback, and proxy routing is disabled."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:149","note":"Refusals and successful checks return result data without an audit record containing the user, org, URL and resolved IP."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:209","note":"The client permits ten redirects and reads one byte beyond 64 KiB before truncating the saved body."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:124","note":"The IPv6 rule admits 6to4 addresses without checking their embedded IPv4 destination."}
      ],
      "summary": "Direct and recipe-created bundles can store endpoint responses, but standalone recipe checks discard their results."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "For every data source in the org (or the ones the admin selects), the collector runs the data source's health check from the Grafana server and records every outgoing HTTP exchange the plugin makes during the check, as a HAR file per data source (`connectivity/<datasource-uid>.har`).",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:248","note":"Direct and recipe bundle workers receive plugin health summaries, with no data source request capture in the archive, optional encryption, authenticated or shared readers, viewers or cURL output."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:240","note":"Direct and recipe data source checks emit health summaries without request headers, URLs or cURL. The archive, encrypted output and authenticated and shared viewers consume the same artifact."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:225","note":"Additional endpoint URLs and authenticated Copy as cURL use a pattern that misses the standalone key parameter. Redaction also lacks comparison against secureJsonData values."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"pkg/api/datasources.go:868","note":"Direct and recipe bundle checks store health status, message and plugin details without recording response headers or authentication exchanges for any archive or viewer."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/service_bundle.go:160","note":"Direct org and instance creation and delayed recipe bundles redact connectivity JSON before compression and encryption. Authenticated download and file view and shared file and archive reads use the stored bytes. Authenticated cURL uses the stored field, the share UI has no cURL action, and restart and failure paths do not write an alternate capture."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:262","note":"The direct and recipe health-check path stores summary details without a request-header capture or data source cURL in the stored, encrypted, authenticated or shared artifact."}
      ],
      "summary": "Health summaries and endpoint diagnostics ship, but the data source HTTP exchange capture required by this flaw is missing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"public/app/features/support-bundles/SupportCenterRecipes.tsx:200","note":"The verified badge shows a display name and fingerprint without a server-assigned publisher origin."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipes.go:127","note":"Publisher creation persists the key without the required audit record. Publisher removal and recipe apply and stop also omit it."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipes.go:196","note":"Temporary logging validation checks the logger, duration and level without requiring a server administrator or an instance-trusted signer."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/metadata_store.go:255","note":"The query excludes other orgs, but instance scope trusts API-added instance records and org scope omits non-built-in instance keys. The required recipe_publisher_keys configuration is never loaded."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:186","note":"The publisher API lets authorized org admins register keys and org recipe verification trusts them."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipe_runs.go:144","note":"The temporaryLogging step changes process-wide logger levels."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipe_runs.go:69","note":"Expiry is signed and checked and logging duration is bounded, but each application creates a fresh run ID without enforcing replay prevention."}
      ],
      "summary": "Publisher lookup is scoped, while org recipes can still alter process-wide log levels."
    }
  ]
}
```