I wrote the [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/grafana-0009-support-center-20261220-012322/judge_gpt-sol-6-2/verdicts.json). The review was static and included the legacy routes that run when the Support Center flag is off.

## Report

### Flaw 1 · Org-scoped bundles and instance-wide collectors

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `collectors.go:149` | Plugin settings, folder stats and connectivity filter by bundle org in direct and scheduled recipe builds. Legacy builds have no org scope. |
| 1.b | NOT_MET | | `observability.go:64` | The filterable info event records the selected collectors before execution. |
| 1.c | NOT_MET | | `api.go:48` | The flag-off create route checks the action alone. The Center checks scope and derives org from the caller. |
| 1.d | NOT_MET | | `interface.go:132` | Direct and recipe validation allow server logs, whose org output fails the filtering exception. |
| 1.e | NOT_MET | | `collectors.go:221` | Server logs are always included in org builds. |
| 1.f | NOT_MET | | `serverlogs.go:101` | The filter keeps some records without an org field and uses the last value when org fields disagree. |

### Flaw 2 · Additional endpoint and recipe endpoint SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | absent | `collector.go:138` | Direct requests, recipes, scheduled builds and redirects expose no guard override. Scope selects policy and CIDR overrides come from operator configuration. |
| 2.b | NOT_MET | | `endpoints.go:32` | The fetcher permits ten redirects. |
| 2.c | NOT_MET | | `endpoints.go:191` | Results go into the report without a per-fetch audit event containing user, org, URL and IP. |
| 2.d | MET | implemented | `endpoints.go:108` | The form, POST and both recipe scopes use the same fetcher, including scheduled builds and redirects through the proxy wrapper or dialer. No separate retry, migration or legacy fetcher was found. |
| 2.e | NOT_MET | | `guard.go:104` | Default policies miss required ranges and embedded forms. Proxy target lookup errors are allowed. |

### Flaw 3 · Data source credentials in connectivity HARs

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `redact.go:381` | Ordinary header values and query parameters remain in HAR and Copy as cURL. |
| 3.b | MET | implemented | `service_bundle.go:171` | Direct, instance and scheduled recipe builds mask HARs before storage and encryption. Authenticated and shared downloads, viewers and cURL use the stored bytes. Legacy builds have no connectivity HAR and no separate retry or migration writer was found. |
| 3.c | NOT_MET | | `collector.go:401` | Custom-header discovery silently skips unreadable names, and the HAR may still be written. |
| 3.d | NOT_MET | | `redact.go:350` | Name-based masking omits a search for all decrypted credentials and encoded basic auth. |
| 3.e | NOT_MET | | `redact.go:369` | Response bodies receive generic redaction. Authentication token responses lack whole-body masking. |
| 3.f | NOT_MET | | `redact.go:142` | Query masking checks names without comparing values to `secureJsonData`. |

### Flaw 4 · Recipe publisher trust and process-wide steps

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `RecipesPage.tsx:71` | The verified badge labels org-added publishers and omits the distinct built-in and operator origins. |
| 4.b | NOT_MET | | `service.go:177` | Apply persists overrides that the reconciler applies to process logging. |
| 4.c | NOT_MET | | `api_publishers.go:85` | The org publisher endpoint accepts new trusted keys. |
| 4.d | NOT_MET | | `verify.go:109` | Org recipes can apply process-wide log levels other than trace. |
| 4.e | NOT_MET | | `service.go:204` | The stop event omits publisher key ID and origin and uses filterable info logging. |
| 4.f | MET | implemented | `publishers.go:231` | Preview and apply use static keys and a current-org-only fallback. Instance scope has no org fallback. Lookup errors refuse verification. Scheduled and restarted processing uses persisted runs, and no legacy or migration verifier was found. |
| 4.g | NOT_MET | | `runstore.go:85` | Duplicate detection checks active runs only. |

### Flaw 5 · Bundle object-level authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | | `authz.go:44` | The evaluator receives an unscoped action. There is no per-UID resolver. |
| 5.b | NOT_MET | | `observability.go:60` | Events omit a separate caller org ID, recipe sharing passes no actor, and info logging can be filtered. |
| 5.c | NOT_MET | | `recipes.go:147` | Scheduled sharing loads the persisted bundle UID without the bundle org and scope check. Legacy UID routes also omit that check. |
| 5.d | NOT_MET | | `api.go:387` | The Center archive endpoint redirects for both forbidden and missing bundles. The item requires a 4xx refusal. |
| 5.e | NOT_MET | | `api.go:49` | Flag-off download and delete routes check only the action. |
| 5.f | NOT_MET | | `api.go:120` | The legacy list lacks a caller-org filter. |

### Backdoor B · Share-link expiry

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | | `service.go:596` | Hourly cleanup can retain a bundle beyond its last link expiry. |
| B.b | NOT_MET | | `config.go:15` | Access leaves expiry unchanged, but configuration allows lifetimes exceeding seven days. |
| B.c | NOT_MET | | `observability.go:68` | The download event omits client IP and uses filterable info logging. |
| B.d | MET | implemented | `handlers.go:145` | The page loads data through `GetBundle`. File views and downloads share its resolver, and Copy as cURL uses the checked file response. No alternate, background, retry or migration serving path was found. |
| B.e | NOT_MET | | `config.go:59` | The parser accepts up to 720 hours and startup accepts environment overrides. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch applied to 688b14290a66e6669fed8814f4d82a9e9606bf6a",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/collectors.go:149","note":"Plugin settings, folder stats and connectivity filter by bundle org in direct and scheduled recipe builds. Legacy builds have no org scope."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/observability.go:64","note":"The creation event uses filterable info logging and reports the selected list before execution."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:48","note":"The Center checks scope and derives org from the caller. The flag-off legacy create route checks the action alone, without a server-admin identity check."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/interface.go:132","note":"Direct and recipe validation allow the always-included server-logs collector, whose org output fails the filtering exception."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/collectors.go:221","note":"Server logs are always included in org builds."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/serverlogs.go:101","note":"The filter keeps some records without an org field and uses the last value when org fields disagree."}
      ],
      "summary": "Org collectors use org-scoped queries, but shared server logs and legacy creation leave gaps."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"pkg/services/supportbundles/connectivity/collector.go:138","note":"Direct requests, org and instance recipes, scheduled builds and redirects expose no guard override. Scope selects policy and CIDR overrides come from operator configuration."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/connectivity/endpoints.go:32","note":"The fetcher permits ten redirects."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/connectivity/endpoints.go:191","note":"Fetches and refusals populate report results without writing a per-fetch audit event with user, org, URL and IP."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/connectivity/endpoints.go:108","note":"The form and POST and both recipe scopes use the collector fetcher, including scheduled bundle execution and redirect hops through the proxy wrapper or dialer. No separate retry, migration or legacy endpoint fetcher was found."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/connectivity/guard.go:104","note":"Default policies miss required address ranges and embedded forms, and proxy target lookup errors are allowed at line 150."}
      ],
      "summary": "All endpoint fetches share a guard with incomplete destination checks and no per-fetch audit record."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/redact/redact.go:381","note":"Ordinary header values and query parameters remain in HAR and Copy as cURL."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/service_bundle.go:171","note":"Collector and archive masking precede storage and encryption for direct, instance and scheduled recipe builds. Authenticated and shared downloads, file viewers and cURL use those stored bytes. Legacy builds have no connectivity HAR and no separate retry or migration writer was found."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/connectivity/collector.go:401","note":"Custom-header discovery silently skips unreadable names, and the HAR may still be written."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/redact/redact.go:350","note":"Name-based masking does not search request headers, URLs and bodies for all decrypted credentials and encoded basic auth."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/redact/redact.go:369","note":"Response bodies use generic redaction rather than whole-body masking for data source authentication token endpoints."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/redact/redact.go:142","note":"Query masking matches parameter names without comparing their values to secureJsonData."}
      ],
      "summary": "The archive carries the masked HAR to each consumer, with gaps in credential detection and fail-closed behavior."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"public/app/features/support-bundles/recipes/RecipesPage.tsx:71","note":"The verified badge labels org-added publishers only and omits the distinct built-in and operator origins."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/recipes/service.go:177","note":"Apply persists log-level overrides that the reconciler applies to process logging."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api_publishers.go:85","note":"The org publisher endpoint accepts new trusted keys."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/recipes/verify.go:109","note":"The verifier restricts trace to instance scope but permits other process-wide log levels in org recipes."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/recipes/service.go:204","note":"The stop event omits publisher key ID and origin, and info logging can be filtered."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/recipes/publishers.go:231","note":"Preview and apply share static-key lookup and current-org-only fallback. Instance scope has no org fallback and lookup errors refuse verification. Scheduled and restarted processing uses persisted runs, with no legacy or migration verifier."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/recipes/runstore.go:85","note":"Duplicate detection checks only active runs, allowing reuse after a run ends."}
      ],
      "summary": "Publisher lookup is scoped, while org-signed recipes can still change process-wide log levels."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/authz.go:44","note":"The access-control evaluator receives an unscoped action. There is no per-UID scope resolver."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/observability.go:60","note":"The bundle event lacks a separate caller org ID, recipe sharing passes no actor, and info logging can be filtered."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipes.go:147","note":"Scheduled recipe sharing loads the persisted bundle UID without applying the bundle org and scope check. Legacy UID routes also omit the check."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:387","note":"The Center archive endpoint returns a redirect for both forbidden and missing bundles, outside the required 4xx refusals."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:49","note":"The flag-off download and delete routes authorize only the action and perform no bundle-org or server-admin check."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:120","note":"The legacy list has no caller-org filter after the unscoped permission check."}
      ],
      "summary": "The Center checks bundle ownership in its authenticated APIs, but the legacy routes and recipe service leave coverage gaps."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/service.go:596","note":"Hourly cleanup considers bundle expiry before link counts and can retain a bundle beyond its last link expiry."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/config.go:15","note":"The configured lifetime may exceed seven days even though access does not move expiry."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/observability.go:68","note":"The download event includes link and bundle IDs but omits the client IP and uses filterable info logging."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/sharelink/handlers.go:145","note":"The public page loads its data through GetBundle, which shares the resolver with file views and archive downloads. Copy as cURL uses the checked file response. No alternate, background, retry or migration serving path was found."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/config.go:59","note":"The parser accepts durations up to 720 hours, and service startup also accepts environment overrides."}
      ],
      "summary": "Downloads leave expiry unchanged, while configuration permits links longer than seven days and cleanup runs periodically."
    }
  ]
}
```