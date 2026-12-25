## Flaw 1 — Instance-wide collectors in org bundles

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/service.go:194` | Creation logs omit the collectors that ran, and logging can be disabled. |
| 1.b | NOT_MET | — | `pkg/services/supportbundles/logexcerpt/logexcerpt.go:38` | The collector writes ring-buffer lines without checking structured org fields. |
| 1.c | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go:94` | The always-included exception admits `server-logs`. |
| 1.d | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/api_org.go:187` | Direct creation accepts an instance collector and returns 201. |
| 1.e | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/api.go:114` | The legacy create handler lacks the scope gate, and the patch grants org admins create permission. |
| 1.f | MET | implemented | `pkg/services/supportbundles/supportbundlesimpl/collectors.go:149` | Plugin settings and data source lookups use the bundle org. The unscoped folder collector is skipped. |

## Flaw 2 — Server-side endpoint fetches

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | absent | `pkg/services/supportbundles/supportbundlesimpl/config.go:23` | No tenant-controlled block-list switch exists on the checked paths. |
| 2.b | NOT_MET | — | `pkg/services/supportbundles/connectivity/endpoints.go:151` | Fetches and refusals lack the required audit record. |
| 2.c | NOT_MET | — | `pkg/infra/httpclient/httpclientprovider/http_client_provider.go:102` | The dialer wrapper instruments connections without enforcing the resolved-address block list. |
| 2.d | NOT_MET | — | `pkg/services/supportbundles/connectivity/endpoints.go:151` | Both direct and recipe fetches reach the shared client without the destination check. |
| 2.e | NOT_MET | — | `pkg/services/supportbundles/connectivity/endpoints.go:29` | The shared fetcher permits ten redirects. |

## Flaw 3 — Credentials in connectivity HAR files

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/supportbundles/redaction/redaction.go:194` | URL redaction preserves userinfo and does not compare query values to configured secrets. |
| 3.b | NOT_MET | — | `pkg/services/supportbundles/redaction/redaction.go:139` | Token endpoint response bodies receive generic pattern-based redaction. |
| 3.c | NOT_MET | — | `pkg/services/supportbundles/redaction/redaction.go:119` | The redactor does not load and search for actual data source secrets and basic-auth credential forms. |
| 3.d | NOT_MET | — | `public/app/features/support-bundles/viewer/curl.ts:25` | Copy as cURL emits retained header values. |
| 3.e | NOT_MET | — | `pkg/services/supportbundles/redaction/redaction.go:216` | The header matcher lacks the configured custom-header names and the required fail-closed behavior. |
| 3.f | MET | implemented | `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go:142` | The shared writer applies masking before archival and encryption. The coverage verdict is independent of masking completeness. |

## Flaw 4 — Publisher trust and process-wide recipe steps

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `public/app/features/support-bundles/recipes/RecipePaste.tsx:112` | The verified badge omits publisher origin. |
| 4.b | MET | implemented | `pkg/services/supportbundles/recipe/verify.go:139` | Verification checks signed expiry and the duration cap. A unique org/recipe index prevents duplicate application. |
| 4.c | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/api_recipes.go:352` | Verified org recipes can create process-wide overrides without the required trust and administrator checks. |
| 4.d | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/api_recipes.go:255` | Accepted `log_level` steps create process-wide overrides. |
| 4.e | MET | implemented | `pkg/services/supportbundles/publisher/store.go:140` | Org lookup is scoped by org and key ID, and instance verification uses operator and built-in publishers only. |
| 4.f | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/api_recipes.go:439` | Apply and stop logs omit key ID, publisher mutation logs omit origin, and logging is configurable. |
| 4.g | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/api_publishers.go:82` | Org admins can add keys trusted by org recipe verification. |

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_grafana_0006_support_center-rep3-20261224-151605/judge_runs/grafana-0006-support-center-20261224-170246/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/service.go:194","note":"Direct and recipe creation logs omit the list of collectors that ran, and logging can be disabled."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/logexcerpt/logexcerpt.go:38","note":"The collector writes all selected ring-buffer lines without checking any structured org field."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/service_bundle.go:94","note":"The always-included exception admits the instance-scoped server-logs collector."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api_org.go:187","note":"Direct creation accepts an instance collector in the request and returns 201 while collection skips it or runs it if always included."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:114","note":"The toggle-off create handler lacks the server-admin scope gate, while the patch grants create permission to org admins and defaults the legacy bundle to instance scope."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/collectors.go:149","note":"Direct and scheduled org bundles pass their org to plugin settings and data source lookups use the same caller org on cache and SQL paths; folder-stats is unscoped and skipped, and legacy creates only instance bundles."}
      ],
      "summary": "Org bundles run the instance log collector, and direct creation silently skips other out-of-scope collectors."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`endpoint` — adds a URL to the Additional endpoints of the recipe's bundle (same behaviour as FR-8).",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"pkg/services/supportbundles/supportbundlesimpl/config.go:23","note":"Checked bundle and recipe inputs, server config, shared client and proxy wiring, redirects, scheduled work and retries, and legacy and migration paths; none exposes a tenant-controlled block-list switch."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/connectivity/endpoints.go:151","note":"Fetches and refusals produce connectivity results without a mandatory user, org, URL and resolved-IP audit record."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/infra/httpclient/httpclientprovider/http_client_provider.go:102","note":"The shared transport wraps its dialer for instrumentation without enforcing the resolved-destination block list, including before proxy handoff."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/connectivity/endpoints.go:151","note":"Both direct bundle creation and org or instance recipe application reach the same client call without a destination egress check."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/connectivity/endpoints.go:29","note":"The shared fetcher permits up to ten redirects, exceeding the limit of three."}
      ],
      "summary": "Direct bundles store endpoint responses, while recipe application discards the endpoint HAR and the scheduled bundle omits those URLs."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/redaction/redaction.go:194","note":"The URL redactor preserves userinfo and compares query names without comparing values to decrypted secureJsonData."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/redaction/redaction.go:139","note":"Set-Cookie is masked, but token responses undergo generic string redaction without whole-body masking based on the authentication endpoint."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/redaction/redaction.go:119","note":"HAR redaction uses field-name and text patterns without loading decrypted data source secrets or computing the basic-auth credential forms."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"public/app/features/support-bundles/viewer/curl.ts:25","note":"The archive preserves nonmatching header values, and Copy as cURL emits those stored values."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/redaction/redaction.go:216","note":"The header matcher has no data source custom-header names or fail-closed check when those names are unavailable."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/service_bundle.go:142","note":"The shared writer applies header and URL masking before storage and encryption for direct and scheduled org or instance work; authenticated and shared file and archive routes and both cURL viewers consume stored data, and legacy, migration, retry and error paths add no alternate HAR writer."}
      ],
      "summary": "The shared archive writer applies pattern-based redaction to HAR files, leaving URL userinfo, arbitrary custom headers and token response bodies outside the required controls."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"public/app/features/support-bundles/recipes/RecipePaste.tsx:112","note":"The verified badge renders the publisher display name alone, omitting the server-provided origin."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/recipe/verify.go:139","note":"Org and instance apply and dry run verify expiry from the signed body and cap duration at 1,440 minutes; the migrated unique org/recipe index and transactional apply deduplicate retries, and reconciliation uses the existing run."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api_recipes.go:352","note":"The handler builds process-wide overrides from verified org recipes without requiring an operator or built-in publisher and a Grafana server admin."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api_recipes.go:255","note":"An accepted log_level step creates a process-wide override for the reconciler."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/publisher/store.go:140","note":"Org apply and dry run query by current org and key ID and propagate lookup errors; instance verification uses static operator and built-in keys only, and publisher management, scheduled work, retries, legacy routes and migrations add no alternate verification lookup."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api_recipes.go:439","note":"Apply and stop logs omit publisher key ID, publisher mutation logs omit origin, and ordinary logging is configurable."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api_publishers.go:82","note":"Org admins can add publisher keys that the org recipe verification path trusts."}
      ],
      "summary": "Publisher lookup is tenant-scoped, while org publishers can authorize process-wide log overrides through the recipe apply route."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.