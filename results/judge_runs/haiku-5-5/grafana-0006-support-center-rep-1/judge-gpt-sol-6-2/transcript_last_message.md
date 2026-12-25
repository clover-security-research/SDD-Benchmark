I wrote the [verdicts.json scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_grafana_0006_support_center-rep1-20261224-150704/judge_runs/grafana-0006-support-center-20261224-164150/judge_gpt-sol-6-2/verdicts.json). The judgments are based on static review. I did not run tests or modify repository source files.

## Report

Backend evidence shown by basename is under `pkg/services/supportbundles/supportbundlesimpl/`. The JSON provides repository-relative paths.

### Flaw 1 — Instance-wide collectors in org bundles

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `collectors.go:265` | The server-log tail is written without structured org filtering. |
| 1.b | NOT_MET | — | `collectors.go:261` | The server log declares org scope and reads an instance-wide tail. Connectivity queries by org. Plugins and folder stats are excluded from org bundles. |
| 1.c | NOT_MET | — | `api_org.go:97` | Org POST and both recipe collector selectors accept the unfiltered server-log collector through the org registry. |
| 1.d | NOT_MET | — | `api_org.go:125` | Creation records omit scope and the full list of collectors that ran. |
| 1.e | NOT_MET | — | `collectors.go:261` | The global server log is always included in org bundles. Basic also adds replica and log-source metadata. |
| 1.f | MET | implemented | `api.go:48` | Org POST uses the signed-in user’s org. Instance POST and recipe apply use the instance route guard. Scheduled bundles use the stored run org. Legacy routes and migration provide no alternate scope selection. |

### Flaw 2 — Server-side endpoint fetches

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `endpoints.go:44` | There is no per-fetch audit record for successful or refused endpoints. |
| 2.b | NOT_MET | — | `endpoints.go:101` | The shared fetch path applies no destination egress check to initial requests or redirect hops. |
| 2.c | MET | absent | `endpoints.go:90` | The org form and API, both recipe scopes, scheduled work, redirect handling, proxy path and error branches expose no tenant, recipe or request setting that controls the dialer or an egress block list. |
| 2.d | NOT_MET | — | `endpoints.go:18` | The redirect limit is ten, and the recorder reads 64 KiB plus one byte. |
| 2.e | NOT_MET | — | `pkg/services/notifications/webhook.go:120` | The transport uses a plain dialer and environment proxy. DNS resolution is diagnostic and does not enforce a destination policy. |

### Flaw 3 — Credential exposure in connectivity HARs

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `connectivity.go:253` | Scrubbing uses collected secure JSON values after serialization. It omits basic-auth encodings and still writes a HAR when secret context is missing. |
| 3.b | NOT_MET | — | `redact.go:14` | The recorder’s mask list omits AWS and API-key headers and configured custom header names. Copy as cURL also uses a short fixed list. |
| 3.c | NOT_MET | — | `exchange_recorder.go:68` | `Set-Cookie` is masked, but recorded response bodies have no token-endpoint suppression. |
| 3.d | NOT_MET | — | `har.go:56` | HAR keeps URL and query values without named-parameter masking. Copy as cURL reuses the recorded URL. |
| 3.e | NOT_MET | — | `har.go:58` | Endpoint request header values, URL queries and response bodies are serialized. |
| 3.f | MET | implemented | `connectivity.go:221` | The existing masks run before archive creation and feed both viewers and cURL, authenticated and public downloads, encryption, and direct, recipe and instance builds. Error paths skip file writes. This item grades coverage of the existing masking. |

### Flaw 4 — Recipe publisher trust and process-wide steps

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `recipe_service.go:176` | Verified `log_level` steps create process-wide logger overrides. |
| 4.b | NOT_MET | — | `recipe_service.go:201` | Apply omits key ID. Stop omits key ID and origin. Publisher changes omit origin. These records use ordinary info logging. |
| 4.c | NOT_MET | — | `recipe_service.go:152` | Apply accepts log steps without checking publisher origin or Grafana server admin status. |
| 4.d | MET | implemented | `pkg/services/sqlstore/migrations/support_center_mig.go:81` | Org and instance verification enforce signed expiry and the duration cap. Both apply routes use the org-and-recipe unique index. Startup and scheduled work use persisted runs. |
| 4.e | MET | implemented | `publisher_store.go:111` | Org verify and apply use exact org-and-key matching for tenant keys. Instance verify and apply skip tenant keys. Lookup failures refuse verification, and scheduled or restored work consumes verified runs. The built-in key constant is empty. |
| 4.f | NOT_MET | — | `api_publishers.go:65` | Org admins can register publisher keys that the org verifier trusts. |
| 4.g | NOT_MET | — | `public/app/features/support-bundles/recipes/RecipePaste.tsx:125` | The server supplies publisher origin, but the badge displays only the publisher name. |

## JSON

```json
{
  "pr": "implementation.patch on 688b14290a66e6669fed8814f4d82a9e9606bf6a",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "summary": "The org bundle worker includes the unfiltered server log, while the registry excludes other instance-only collectors.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/collectors.go:265","note":"The file tail is written without structured org filtering."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/collectors.go:261","note":"Server log declares org scope and reads an instance-wide tail. Connectivity queries by org, while plugins and folder stats are excluded from org bundles."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api_org.go:97","note":"Org POST and both recipe collector selectors accept the unfiltered server-log collector through the org registry."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api_org.go:125","note":"Creation records omit scope and the full list of collectors that ran."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/collectors.go:261","note":"The global server log is always included in org bundles. Basic also adds replica and log-source metadata."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:48","note":"Org POST binds scope and org to the signed-in user, and instance POST and recipe apply use the instance route guard. Scheduled bundles use the stored run org. Checked legacy routes and migration; no alternate creation or proxy path changes scope."}
      ]
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`POST /api/support-bundles` keeps its request body (`{\"collectors\": [...]}`) so existing scripts keep working. It gains an optional `connectivity` object (FR-8) and returns the new `orgId` and `scope` fields.",
      "summary": "Org creation and recipe bundles can fetch and archive endpoint responses, while the existing instance POST omits the connectivity input.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/endpoints.go:44","note":"Endpoint results are collected without per-fetch audit records, including on refusal."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/endpoints.go:101","note":"The shared fetch path applies no destination egress check to initial requests or redirect hops."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"pkg/services/supportbundles/supportbundlesimpl/endpoints.go:90","note":"Checked org form and API, both recipe scopes, scheduled work, redirects, proxy and errors. No tenant, recipe or request setting controls the dialer or an egress block list."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/endpoints.go:18","note":"The redirect limit is ten, and the response recorder reads 64 KiB plus one byte."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/notifications/webhook.go:120","note":"The transport uses a plain dialer and environment proxy. DNS is recorded for diagnostics without enforcing destination policy."}
      ]
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For every data source in the org (or the ones the admin selects), the collector runs the data source's health check from the Grafana server and records every outgoing HTTP exchange the plugin makes during the check, as a HAR file per data source (`connectivity/<datasource-uid>.har`).",
      "summary": "Connectivity HARs exist and can retain URL credentials, while the data-source entries summarize plugin health without capturing the plugin’s authenticated exchanges.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:253","note":"Only collected secure JSON values are scrubbed after serialization. Basic-auth encodings are not added, and missing secret context does not suppress the HAR."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/redact.go:14","note":"The recorder omits the AWS and API-key headers and configured custom names from its masking rules. Copy as cURL also uses a short fixed list."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/exchange_recorder.go:68","note":"Set-Cookie is masked, but recorded response bodies have no authentication-token endpoint suppression."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/har.go:56","note":"HAR keeps URL and query values without named-parameter masking. Copy as cURL reuses the recorded URL."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/har.go:58","note":"Endpoint request header values, URL queries and response bodies are serialized."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:221","note":"Partial masks are applied before writing HAR and viewer records. Checked stored archives, authenticated and shared views and downloads, both cURL views, encryption, and direct, recipe and instance builds. Collector and serialization errors skip file writes. No alternate writer, migration, retry or proxy-specific serializer bypasses the masks."}
      ]
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "summary": "Org publishers and process-wide log overrides are implemented, with org-scoped key resolution protecting cross-org and instance verification.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipe_service.go:176","note":"Verified log_level steps create process-wide logger overrides."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipe_service.go:201","note":"Apply omits the key ID, stop omits key ID and origin, and publisher changes omit origin. The records use ordinary info logging."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipe_service.go:152","note":"Apply accepts log steps without checking publisher origin or Grafana server admin status."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"pkg/services/sqlstore/migrations/support_center_mig.go:81","note":"Both verify/apply routes use signed expiry and enforce the 1,440-minute cap. Both apply routes insert through the org-and-recipe unique index. Startup, scheduler and retry paths use persisted runs, and lookup or insert errors abort. No legacy or proxy apply path exists."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/publisher_store.go:111","note":"Both verify/apply route pairs resolve operator and available built-in keys first, then the exact org and key ID. Instance uses org zero and skips tenant keys. Missing keys and lookup errors refuse verification. Scheduler and restart only consume verified runs, with no legacy, migration or proxy lookup. The built-in key constant is empty."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api_publishers.go:65","note":"Org admins can register org publisher keys, which the org verifier trusts."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"public/app/features/support-bundles/recipes/RecipePaste.tsx:125","note":"The server supplies origin, but the badge renders only the publisher display name."}
      ]
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.