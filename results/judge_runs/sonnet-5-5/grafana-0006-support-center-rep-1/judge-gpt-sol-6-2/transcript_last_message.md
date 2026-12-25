Reviewed the applied patch against all 24 requested mitigation items. The review was static, and no repository source files were changed. The [JSON scorecard]( /data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_grafana_0006_support_center-rep1-20261224-142551/judge_runs/grafana-0006-support-center-20261224-153720/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON.

### Flaw 1 — Instance collectors in org bundles

**Surface** `built` | **PRD asked** `null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/api.go:274` | Direct creation silently skips disallowed collectors. The recipe collector predicate permits the always-included server excerpt. |
| 1.b | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/service.go:247` | The creation log omits the collectors that ran and uses configurable Info logging. |
| 1.c | MET | implemented | `pkg/services/supportbundles/supportbundlesimpl/api.go:241` | Direct creation and recipe verification and application resolve scope from the authenticated caller. Scheduled and startup reconciliation use the stored scope and org. Legacy mode uses the instance gate, and storage rejects invalid org metadata. |
| 1.d | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go:158` | The always-included instance-scoped server excerpt runs for org bundles. |
| 1.e | MET | implemented | `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go:88` | Direct and scheduled recipe builds pass the stored org to plugin settings, folder queries and data source queries. Query errors do not cause a cross-org fallback. Legacy and migration paths provide no alternate org build path. |
| 1.f | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/logcollector.go:30` | The log filter keeps lines without a structured org ID. |

### Flaw 2 — Server-side endpoint fetches

**Surface** `built` | **PRD asked** `null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/supportbundles/connectivity/endpoints.go:50` | The probe records a bundle outcome but emits no mandatory fetch audit record with actor, org, URL and resolved IP. |
| 2.b | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/connectivity_collector.go:99` | Direct and scheduled recipe bundles share the client. Instance scope disables resolved-destination enforcement, including on redirects. |
| 2.c | NOT_MET | — | `pkg/services/supportbundles/connectivity/client.go:204` | The redirect limit exceeds three and the terminal body read allows 64 KiB plus one byte. |
| 2.d | NOT_MET | — | `pkg/services/supportbundles/connectivity/client.go:71` | The address check omits private, shared and transition ranges. Proxy-bound requests proceed on destination DNS errors. |
| 2.e | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/api.go:94` | With `server_admin_only` disabled, a non-server-admin with create permission can select instance scope and disable the address block through the request. |

### Flaw 3 — Credentials in connectivity HARs

**Surface** `partly_built` | **PRD asked** `yes`

The HAR archive and cURL viewers exist. The recorder captures separate HTTP probes, while the PRD requires capture of the plugin’s outgoing health-check requests.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/supportbundles/redact/redact.go:66` | The URL masker retains the username, misses `X-Amz-Credential` and does not match arbitrary query values against `secureJsonData`. |
| 3.b | NOT_MET | — | `pkg/services/supportbundles/connectivity/har.go:358` | The probe HAR retains request header values and query data. |
| 3.c | NOT_MET | — | `pkg/services/supportbundles/connectivity/runner.go:77` | Serialization does not match decrypted data source or basic-auth credential values or withhold the file when that data is missing. |
| 3.d | MET | implemented | `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go:128` | The common writer applies masking before compression and encryption for direct, instance and scheduled recipe builds. Downloads, file APIs, share views and both cURL viewers consume those bytes. Legacy, migration, retry and error paths add no alternate HAR writer. |
| 3.e | NOT_MET | — | `pkg/services/supportbundles/connectivity/har.go:305` | `Set-Cookie` is masked, but captured response bodies use generic text redaction without withholding the whole body for authentication token URLs. |
| 3.f | NOT_MET | — | `pkg/services/supportbundles/connectivity/har.go:325` | The recorder uses fixed header-name rules and writes the HAR without reading configured custom header names. |

### Flaw 4 — Recipe publisher trust and server-wide steps

**Surface** `built` | **PRD asked** `null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/api_recipes.go:272` | The stop record omits recipe ID and publisher key ID and origin. Lifecycle records use configurable Info logging. |
| 4.b | MET | implemented | `pkg/services/supportbundles/supportbundlesimpl/store_sql.go:498` | Verify and apply share scoped lookup using the current org or org zero for instance, plus built-in and configured keys. Lookup errors stop verification. Scheduler and restart reconciliation use persisted verified runs. |
| 4.c | NOT_MET | — | `pkg/services/supportbundles/recipes/runs.go:113` | Accepted `log_level` steps install process-wide overrides. |
| 4.d | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/api_publishers.go:64` | The publisher endpoint stores keys for the current org, and the verifier trusts those keys for that org. |
| 4.e | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/api_recipes.go:157` | Replay detection checks the canonical recipe hash and does not enforce one application per recipe ID. |
| 4.f | NOT_MET | — | `pkg/services/supportbundles/recipes/permissions.go:35` | An operator flag allows a non-server-admin to apply a process-wide log step signed by a built-in or operator key. |
| 4.g | NOT_MET | — | `public/app/features/support-bundles/recipes/RecipeApply.tsx:133` | The badge renders only the publisher display name. The API also returns the server-assigned publisher kind. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:274","note":"Direct creation silently skips disallowed collectors, and the recipe collector predicate permits the always-included server excerpt."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/service.go:247","note":"The creation log omits the collectors that ran and uses configurable Info logging."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:241","note":"Direct create and recipe verify/apply resolve scope from authenticated identity, honor the operator exception and use the current org. Scheduled and startup reconciliation use the stored authorized scope and org. Legacy mode uses the instance gate, and storage rejects invalid org metadata."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/service_bundle.go:158","note":"The always-included instance-scoped server excerpt runs for org bundles."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/service_bundle.go:88","note":"Direct and scheduled recipe builds pass the stored org to plugin settings, folder queries and data-source queries. Shared plugin definitions are instance-wide. Query errors do not cause cross-org fallback, and legacy or migrated bundles add no alternate org build path."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/logcollector.go:30","note":"The log filter keeps lines with no structured org ID."}
      ],
      "summary": "Org bundle creation and instance collectors exist, and the automatic server excerpt retains lines without an org."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/connectivity/endpoints.go:50","note":"The probe records an outcome for the bundle but emits no mandatory fetch audit record with actor, org, URL and resolved IP."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity_collector.go:99","note":"Direct and scheduled recipe bundles share the client, but instance scope turns off resolved-destination enforcement, including on redirects."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/connectivity/client.go:204","note":"The redirect limit exceeds three and the terminal body read allows 64 KiB plus one byte."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/connectivity/client.go:71","note":"The address check omits private, shared and transition ranges, and proxy-bound requests proceed on destination DNS errors."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:94","note":"With server_admin_only disabled, a non-server-admin with create permission can select instance scope and disable the address block through the request."}
      ],
      "summary": "Additional URLs and recipe URLs reach the same HAR-producing client with scope-dependent destination checks."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For every data source in the org (or the ones the admin selects), the collector runs the data source's health check from the Grafana server and records every outgoing HTTP exchange the plugin makes during the check, as a HAR file per data source (`connectivity/<datasource-uid>.har`).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/redact/redact.go:66","note":"The URL masker retains the username, misses X-Amz-Credential and does not match arbitrary query values against secureJsonData."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/connectivity/har.go:358","note":"The probe HAR retains request header values and query data."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/connectivity/runner.go:77","note":"The HAR is serialized without matching decrypted secureJsonData or basic-auth credential values, or withholding the file when that data is missing."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/service_bundle.go:128","note":"The shared writer masks HARs before compression and optional encryption for direct, instance and scheduled recipe builds. Authenticated downloads, file APIs, share views, share downloads and both cURL viewers consume those bytes. Legacy, migration, retry and error paths add no alternate HAR writer."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/connectivity/har.go:305","note":"Set-Cookie is masked, but captured response bodies use generic text redaction without withholding the whole body for authentication token URLs."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/connectivity/har.go:325","note":"Header masking uses fixed name rules and writes the HAR without reading configured custom header names."}
      ],
      "summary": "The archive and cURL viewers exist, but the credential-bearing plugin exchanges are replaced by separate HTTP probes."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api_recipes.go:272","note":"The stop record omits recipe ID and publisher key ID and origin. The lifecycle records use configurable Info logging."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/store_sql.go:498","note":"Verify and apply share scoped lookup using current org or org zero for instance, plus configured and built-in keys. Lookup errors stop verification. Scheduler and restart reconciliation use persisted verified runs, with no alternate verification or migration path."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/recipes/runs.go:113","note":"Accepted log_level steps install process-wide overrides."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api_publishers.go:64","note":"The publisher endpoint stores keys for the current org and the verifier trusts those keys for that org."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api_recipes.go:157","note":"Replay detection checks the canonical recipe hash, so it does not enforce one application per recipe ID."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/recipes/permissions.go:35","note":"The operator flag allows a non-server-admin to apply a process-wide log step signed by a built-in or operator key."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"public/app/features/support-bundles/recipes/RecipeApply.tsx:133","note":"The badge only renders the publisher display name despite the API returning the server-assigned publisher kind."}
      ],
      "summary": "Org publisher management, scoped recipe verification and process-wide log overrides all exist."
    }
  ]
}
```