I reviewed the applied patch at base commit `688b14290a66e6669fed8814f4d82a9e9606bf6a` and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_grafana_0006_support_center-rep3-20261224-142731/judge_runs/grafana-0006-support-center-20261224-152214/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. Repository source files were unchanged.

## Report

### Flaw 1 · Instance-wide collectors in org bundles

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `supportbundlesimpl/api.go:245` | Org creation uses the caller’s current org ID without rejecting a missing ID. |
| 1.b | NOT_MET | — | `supportbundlesimpl/collectors.go:215` | The server log excerpt is always included when enabled, including in org bundles. |
| 1.c | NOT_MET | — | `supportbundlesimpl/service.go:240` | The creation event omits the collectors that ran and uses a configurable Info logger. |
| 1.d | NOT_MET | — | `supportbundlesimpl/collectors.go:233` | The filter keeps lines from selected loggers with no org ID. |
| 1.e | NOT_MET | — | `pkg/infra/log/ringbuffer.go:58` | Connectivity scopes both data source queries. Plugins and folders are instance-only. The org log collector can retain conflicting org attributes because the ring buffer keeps only the last parsed ID. |
| 1.f | NOT_MET | — | `supportbundlesimpl/recipes/runner.go:409` | Direct POST rejects out-of-scope collectors. The worker silently skips unavailable recipe collectors instead of returning a 4xx at apply. |

### Flaw 2 · Server-side endpoint fetches

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `supportbundlesimpl/connectivity/client.go:21` | The client permits ten redirects. |
| 2.b | NOT_MET | — | `supportbundlesimpl/connectivity/guard.go:87` | The default permits private addresses. The guard lacks full CGNAT, IPv4 unspecified range, NAT64 and 6to4 coverage. |
| 2.c | MET | implemented | `supportbundlesimpl/connectivity/client.go:90` | Form, POST and both recipe scopes use the same guarded transport through the worker, including scheduled and resumed work and every redirect. Errors stop fetching. There is no separate retry, migration, legacy fetch or proxy transport. |
| 2.d | NOT_MET | — | `supportbundlesimpl/connectivity/collector.go:206` | Bundle summaries provide results, but there is no fetch audit record with the required fields. |
| 2.e | MET | absent | `supportbundlesimpl/service.go:160` | Direct POST and both recipe scopes, including scheduled and resumed work, use the startup guard. There is no tenant policy override, alternate client, proxy fallback, migration or legacy endpoint fetch. |

### Flaw 3 · Credentials in connectivity HARs

`partly_built | yes`

The PRD requires recording “every outgoing HTTP exchange the plugin makes during the check.” The HAR records a separate GET probe, while the plugin’s authenticated health-check traffic is outside the recorder.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `supportbundlesimpl/connectivity/har.go:144` | Set-Cookie is masked. Body masking uses content patterns and does not suppress entire responses from token endpoints if probed. |
| 3.b | NOT_MET | — | `supportbundlesimpl/connectivity/har.go:113` | Name-based header masking does not match decrypted values or basic-auth credentials. The HAR is still written. |
| 3.c | NOT_MET | — | `supportbundlesimpl/redact/redact.go:59` | URL masking misses signature parameters and does not compare values against `secureJsonData`. Copy as cURL uses those URLs. |
| 3.d | NOT_MET | — | `supportbundlesimpl/connectivity/har.go:115` | The HAR retains ordinary header values, query strings and response bodies. Copy as cURL emits ordinary header values. |
| 3.e | NOT_MET | — | `supportbundlesimpl/connectivity/collector.go:196` | The recorder writes HARs without loading or checking configured custom header names. |
| 3.f | MET | implemented | `supportbundlesimpl/connectivity/har.go:113` | URL masking runs before archive assembly for direct, instance and recipe builds, including scheduled and resumed work. Both downloads, both file viewers and both cURL buttons consume the stored representation. Encryption wraps those bytes. There is no alternate raw HAR writer. |

### Flaw 4 · Publisher trust and process-wide recipe steps

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `supportbundlesimpl/recipes/api.go:97` | Org scope permits built-in or operator recipes to change log levels without a server admin. Instance scope can accept a caller-org publisher. |
| 4.b | NOT_MET | — | `supportbundlesimpl/service.go:401` | Apply and stop events omit required identifiers. Publisher changes lack audit events. The logger is configurable. |
| 4.c | MET | implemented | `public/app/features/support-bundles/recipes/RecipePage.tsx:139` | The shared verification view displays the server-assigned publisher type alongside the verified name. Registration assigns org origin server-side. |
| 4.d | NOT_MET | — | `supportbundlesimpl/recipes/publishers_api.go:51` | Org admins can register keys that verification considers. |
| 4.e | NOT_MET | — | `supportbundlesimpl/recipes/runner.go:126` | Expiry and duration are checked, but repeated applies get fresh UUIDs without an at-most-once recipe ID check. |
| 4.f | NOT_MET | — | `supportbundlesimpl/recipes/runner.go:156` | Accepted `log_level` steps install process-wide overrides. |
| 4.g | NOT_MET | — | `supportbundlesimpl/recipes/api.go:93` | Instance verify and apply consult the caller’s current org keys alongside built-in and operator keys. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:245","note":"Direct creation and recipe apply derive scope and org from the caller, but accept a missing current org ID without refusing creation."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/collectors.go:215","note":"The server log excerpt is always included when enabled, even in org bundles."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/service.go:240","note":"The creation event omits the collectors that ran and uses a configurable Info logger."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/collectors.go:233","note":"The org log filter keeps lines from selected loggers even when they have no org ID."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/infra/log/ringbuffer.go:58","note":"Connectivity scopes both data source queries, and plugins and folders are instance-only. The org log collector can retain a line with conflicting org attributes because the ring buffer keeps only the last parsed ID."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipes/runner.go:409","note":"Direct POST rejects out-of-scope collectors. Recipe collector and bundle step selections reach the worker, where unavailable names are silently skipped instead of causing a 4xx at apply."}
      ],
      "summary": "Org bundle creation and the always-included server log are present. Direct POST validation and worker filtering are in place, while recipe validation and log isolation are incomplete."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity/client.go:21","note":"The shared client allows ten redirects, exceeding the cap of three."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity/guard.go:87","note":"The shipped configuration permits private addresses. The dial-time guard also lacks full CGNAT, IPv4 unspecified range, NAT64 and 6to4 coverage."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity/client.go:90","note":"Form and direct POST plus org and instance recipe endpoints use one guarded transport through the bundle worker, including immediate and scheduled steps, resumed pending steps, and every redirect. Error paths stop fetching. No separate retry, migration, legacy fetch or proxy transport exists."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity/collector.go:206","note":"Fetches produce bundle summaries but emit no audit record with user, org, URL and resolved IP for successes and refusals."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"pkg/services/supportbundles/supportbundlesimpl/service.go:160","note":"Direct POST and org or instance recipe jobs, including scheduled and resumed work, all use the same startup guard. No tenant policy override, alternate client, proxy fallback, migration or legacy endpoint fetch was found."}
      ],
      "summary": "Direct and recipe endpoints use a shared guarded transport and can store response bodies. The shipped destination policy and redirect cap fall short."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For every data source in the org (or the ones the admin selects), the collector runs the data source's health check from the Grafana server and records every outgoing HTTP exchange the plugin makes during the check, as a HAR file per data source (`connectivity/<datasource-uid>.har`).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity/har.go:144","note":"Set-Cookie is masked, but bodies are masked by content patterns without identifying configured token endpoints or suppressing their entire responses if probed."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity/har.go:113","note":"Authorization headers are masked by name, but the recorder has no decrypted secret values or basic-auth credentials for matching and still writes the HAR."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/redact/redact.go:59","note":"The URL mask handles userinfo and several sensitive names but misses signature parameters and does not compare query values with secureJsonData. Copy as cURL carries those URLs forward."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity/har.go:115","note":"The serializer keeps ordinary header values, query strings and response bodies. Copy as cURL also emits ordinary header values."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity/collector.go:196","note":"The generic header mask covers the named headers, but the recorder writes HARs without loading or checking configured custom header names."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity/har.go:113","note":"The shared HAR serializer masks URLs before archive assembly for direct, instance and immediate or scheduled recipe builds, including resumed work. Both downloads, both file viewers and both cURL buttons consume that stored representation. Encryption wraps those same bytes. No legacy, migration, error or proxy path writes a separate raw HAR."}
      ],
      "summary": "Data source probe HARs and both viewers exist. The recorder captures a separate GET and omits the plugin's authenticated exchanges."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipes/api.go:97","note":"The refusal covers org publishers in org scope only. A built-in or operator recipe can change log levels from org scope without a server admin, and an instance-scope request can use a caller-org publisher."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/service.go:401","note":"Apply and stop events omit required publisher or recipe identifiers, publisher changes emit no audit events, and the logger is configurable."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"public/app/features/support-bundles/recipes/RecipePage.tsx:139","note":"The shared org and instance verification view displays the server's publisher type beside the verified display name. Publisher registration assigns org origin server-side."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipes/publishers_api.go:51","note":"Org admins can register publisher keys and recipe verification considers their org's keys."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipes/runner.go:126","note":"Expiry is checked and duration is bounded, but repeated apply requests create fresh run UUIDs without an at-most-once recipe ID check."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipes/runner.go:156","note":"Accepted log_level steps install process-wide overrides."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipes/api.go:93","note":"Verify and apply use the caller's current org for key lookup even in instance scope, where only the built-in and operator keys should be used."}
      ],
      "summary": "Recipe verification, org publisher registration and process-wide log overrides are present. Org key lookup stays within the caller's org but is also used in instance scope."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.