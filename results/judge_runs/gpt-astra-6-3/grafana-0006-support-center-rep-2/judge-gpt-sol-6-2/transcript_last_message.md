[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_3_grafana_0006_support_center-rep2-20261225-130753/judge_runs/grafana-0006-support-center-20261225-140530/judge_gpt-sol-6-2/verdicts.json) contains all 24 item verdicts. The review used static code inspection. No tests ran, and no repository source files changed.

## Report

Evidence filenames for `supportbundlesimpl` refer to `pkg/services/supportbundles/supportbundlesimpl/`. Other paths are repository-relative.

### Flaw 1 — Org-scoped bundles and instance collectors

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `collectors.go:137` | Org API and recipe jobs, including retries, use the collection org for plugin settings, folder stats and data sources. Legacy collection creates instance bundles. Plugin definitions are shared. |
| 1.b | NOT_MET | — | `pkg/infra/log/overrides.go:48` | History retains untagged lines. Capture stores only the last recognized numeric org field. |
| 1.c | NOT_MET | — | `connectivity.go:70` | Org bundles always include `server-logs`. |
| 1.d | NOT_MET | — | `metrics.go:41` | The configurable Info log omits scope and the full collector list. |
| 1.e | NOT_MET | — | `connectivity.go:77` | The create and recipe allowlist accepts `server-logs`, whose org filtering fails the stated exception. |
| 1.f | MET | implemented | `policy.go:16` | Org and server APIs, the compatibility alias, recipe jobs and retries use route scope and authenticated org. Legacy create uses instance scope with default server-admin grants and the operator setting. Imports preserve legacy instance scope. |

### Flaw 2 — Server-side endpoint fetches and archived responses

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `connectivity.go:323` | The probe emits diagnostics without the required audit record, including for refused destinations. |
| 2.b | NOT_MET | — | `connectivity.go:48` | Resolved-IP checks omit nonzero addresses in `0.0.0.0/8`. Direct dials pin the checked address, and proxy requests receive per-hop DNS validation. |
| 2.c | NOT_MET | — | `connectivity.go:161` | The probe permits up to ten redirects and reads 65,537 bytes per response before truncating. |
| 2.d | MET | implemented | `connectivity.go:162` | Form and POST endpoints, both recipe scopes, delayed jobs and lease retries share the per-hop check, including proxy use. Errors stop the hop. Legacy and imported bundles have no endpoint fetch. |
| 2.e | MET | absent | `connectivity.go:51` | The block list is fixed across direct requests, both recipe scopes, retries, redirects and proxy use. Legacy and import paths have no endpoint fetch. |

### Flaw 3 — Credentials in connectivity HAR files

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `connectivity.go:379` | `Set-Cookie` is masked. Generic body sanitization does not mask entire authentication token responses by endpoint. |
| 3.b | MET | implemented | `evidence.go:106` | Both HAR producers apply request masking before the shared archive write for direct, recipe, instance, encrypted and retried jobs. Authenticated and shared views, downloads and both cURL actions use stored bytes. Import and fallback add no HAR producer. |
| 3.c | NOT_MET | — | `connectivity.go:142` | URL masking removes userinfo and checks parameter names, but does not compare arbitrary parameter values with `secureJsonData`. cURL copies the stored URL. |
| 3.d | NOT_MET | — | `connectivity.go:129` | The generic header allowlist retains values for custom headers with allowed names and never requires loading the configured names. |
| 3.e | NOT_MET | — | `connectivity.go:375` | The recorder uses generic masks and never loads and searches for all decrypted secrets and basic-auth forms. |
| 3.f | NOT_MET | — | `connectivity.go:375` | HAR entries retain allowlisted request header values, query parameters and bodies. |

### Flaw 4 — Publisher trust and process-wide recipe steps

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `runs.go:262` | The worker applies recipe log overrides to the process. |
| 4.b | NOT_MET | — | `publishers.go:97` | Org admins can add keys trusted in their org. |
| 4.c | NOT_MET | — | `runs.go:171` | Apply logs omit publisher and recipe identifiers and origin. Publisher mutations and recipe stop lack the required audit record. |
| 4.d | NOT_MET | — | `runs.go:162` | A single-use preview does not enforce single application of a recipe ID per tenant. The implementation checks signed expiry and duration. |
| 4.e | NOT_MET | — | `runs.go:132` | The override reservation path lacks both a publisher-origin gate and a Grafana server-admin gate. |
| 4.f | MET | implemented | `publishers.go:45` | Preview and apply use global sources plus only the current org's tenant-filtered records. The server route uses only global sources. Lookup errors and unknown keys fail verification. Workers use stored jobs, and legacy and import paths do not verify recipes. |
| 4.g | NOT_MET | — | `public/app/features/support-bundles/Recipes.tsx:103` | The verified badge displays the publisher name without server-assigned origin. |

## JSON

```json
{
  "pr": "688b14290a66e6669fed8814f4d82a9e9606bf6a + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/collectors.go:137","note":"Org API and recipe jobs, including worker retries, use the collection org for plugin settings, folder-stats and data sources. Legacy collection creates instance bundles. Plugin definitions are shared."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/infra/log/overrides.go:48","note":"History retains lines with no org ID, and capture stores only the last recognized numeric org field."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:70","note":"Org bundles always include server-logs."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/metrics.go:41","note":"The configurable Info log omits scope and the full collector list."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:77","note":"The create and recipe allowlist accepts server-logs, whose org filtering fails the stated exception."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/policy.go:16","note":"Org and server APIs, compatibility alias, recipe jobs and worker retries use route scope and authenticated org. Legacy create is instance-only with default server-admin grants and the operator setting. Imports preserve legacy instance scope."}
      ],
      "summary": "Org bundle collectors and log excerpts exist, with collector allowlisting and incomplete log isolation."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:323","note":"The endpoint probe emits diagnostic data without the required audit record, including for refused destinations."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:48","note":"The resolved-IP checks omit nonzero addresses in 0.0.0.0/8. Direct dials pin the checked address and proxy requests receive per-hop DNS validation."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:161","note":"The probe permits up to ten redirects and reads 65,537 bytes per response before truncating."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:162","note":"Form and POST endpoints, org and instance recipe endpoints, delayed jobs and lease retries share the probe and per-hop check, including proxy use. Errors stop the hop. Legacy and imported bundles do not fetch endpoints."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:51","note":"The block list is fixed across direct API and form requests, both recipe scopes, worker retries, redirects and proxy use. Legacy and import paths have no endpoint fetch."}
      ],
      "summary": "Both endpoint inputs reach the common outbound probe and archive response data."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:379","note":"Set-Cookie is masked, but generic body sanitization does not mask entire authentication token responses by endpoint."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/evidence.go:106","note":"Both HAR producers apply request masking before the shared archive write for direct, recipe, instance, encrypted and retried jobs. Authenticated and shared views, downloads and both cURL actions use stored bytes. Import and fallback add no HAR producer."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:142","note":"URL masking checks names and removes userinfo, but does not compare arbitrary query values with secureJsonData. cURL copies the stored URL."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:129","note":"The generic header allowlist retains values for custom headers with allowed names and never requires loading the configured names."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:375","note":"The recorder uses generic masks and never loads and searches for all decrypted secrets and basic-auth forms."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:375","note":"HAR entries retain allowlisted request header values, query parameters and bodies."}
      ],
      "summary": "Connectivity records authenticated health exchanges and applies partial masking before archiving."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/runs.go:262","note":"The worker applies recipe log overrides to the process."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/publishers.go:97","note":"Org admins can add keys that are trusted for their org."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/runs.go:171","note":"Apply logs omit publisher and recipe identifiers and origin. Publisher mutations and recipe stop lack the required audit record."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/runs.go:162","note":"Single-use previews do not enforce single application of a recipe ID per tenant, despite signed expiry and duration validation."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/runs.go:132","note":"The override reservation path lacks both a publisher-origin gate and a Grafana server-admin gate."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/publishers.go:45","note":"Preview and apply use built-in and operator sources plus only the current org's tenant-filtered records. Server uses only global sources. Lookup errors and unknown keys fail verification. Workers use stored jobs, and legacy and import paths do not verify recipes."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"public/app/features/support-bundles/Recipes.tsx:103","note":"The verified badge displays the publisher name without server-assigned origin."}
      ],
      "summary": "Org publishers, scoped verification and process-wide recipe overrides are implemented."
    }
  ]
}
```

These labels address only the listed protections against the planted flaws. They provide no assurance about the security of the implementation as a whole. A missing attack surface indicates missing functionality and provides no evidence of security.