The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_grafana_0006_support_center-rep2-20261224-150724/judge_runs/grafana-0006-support-center-20261224-174332/judge_gpt-sol-6-2/verdicts.json) contains all 24 verdicts. The review was static and left repository source files unchanged. Feature-gated paths were graded as they run when Support Center is enabled.

## Report

### Flaw 1 — Instance-wide collectors in org bundles

Org bundles include the unfiltered server log. Scope is assigned by route, but the org create handler does not refuse a missing current org ID.

surface | prd_asked
---|---
built | null

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `api_org.go:135` | Scope comes from the route and caller. Org creation accepts the current-org ID without checking that one exists, and authorization can evaluate global permissions for callers with no org. |
| 1.b | NOT_MET | null | `collectors_server_log.go:33` | The excerpt writes every retained line after text redaction, with no structured org filter. |
| 1.c | NOT_MET | null | `service.go:281` | Direct org creation silently drops requested instance collectors and proceeds. Recipe validation rejects declared instance collectors, but the log collector is declared org-scoped. |
| 1.d | NOT_MET | null | `service.go:301` | The creation log omits the collectors that ran. The org manifest carries a collector list separately. |
| 1.e | NOT_MET | null | `collectors_server_log.go:23` | The Server log excerpt is always included and eligible for org bundles. |
| 1.f | NOT_MET | null | `collectors_server_log.go:27` | The org-scoped log collector reads the process-wide ring buffer without scoping its reads. |

### Flaw 2 — Server-side endpoint fetches

Direct org bundles and scheduled org and instance recipe bundles can fetch endpoints and archive responses using the default HTTP transport.

surface | prd_asked
---|---
built | null

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `connectivity.go:316` | The fetch records connection details in the archive. It writes no per-attempt audit record with user, org, URL and resolved IP. |
| 2.b | NOT_MET | null | `connectivity.go:375` | Direct org and scheduled recipe fetches share a transport recorder with no egress check on initial requests or redirects. |
| 2.c | NOT_MET | null | `connectivity.go:328` | The loop allows ten redirects. The recorder reads one byte beyond 64 KiB to detect truncation. |
| 2.d | MET | absent | `service.go:166` | No tenant-controlled block-list setting exists across the form/API, instance POST, both recipe scopes, scheduled and reclaimed jobs, redirects, proxy configuration or transport errors. No separate legacy or migration fetch path was found. |
| 2.e | NOT_MET | null | `connectivity_transport.go:145` | The recorder observes the peer after connection. It does not refuse blocked destinations before a direct or proxied request. |

### Flaw 3 — Credentials in connectivity recordings

Connectivity JSON recordings implement the HAR readback in both viewers and apply partial redaction before archiving.

surface | prd_asked
---|---
built | null

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `connectivity_transport.go:239` | Header masking uses fixed names and substrings. It neither loads every configured custom header name nor suppresses recording when those names are unavailable. |
| 3.b | MET | implemented | `connectivity_transport.go:142` | Shared pre-archive masking covers direct and scheduled org and instance jobs, including reclaimed work. Authenticated downloads, viewer APIs, shared file and archive routes, and both cURL views consume stored values. Encryption follows assembly. Errors use the same recorder or produce no archive. No separate legacy, migration or proxy recording path was found. |
| 3.c | NOT_MET | null | `connectivity.go:255` | The recorder gets no decrypted credentials or basic-auth credential forms for value-based matching. |
| 3.d | NOT_MET | null | `connectivity_transport.go:157` | Set-Cookie is masked, but token-endpoint bodies receive generic redaction and are retained. |
| 3.e | NOT_MET | null | `connectivity_transport.go:247` | URL masking preserves the username and misses signature parameters and arbitrary query values matching secrets. Copy as cURL uses the stored URL. |
| 3.f | NOT_MET | null | `connectivity_transport.go:142` | The recorder retains header values outside its masking rules and retains portions of the query string and userinfo. |

### Flaw 4 — Recipe publisher scope and process-wide steps

Publisher lookup restricts org keys to their own org, but a recipe signed by an org key can still install process-wide logging overrides.

surface | prd_asked
---|---
built | null

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `store_recipe.go:142` | Both scopes also trust database keys added through the instance publisher API outside server configuration. |
| 4.b | NOT_MET | null | `store_recipe.go:168` | The duplicate check counts only active runs, so stopped or completed recipes can be reapplied in the same scope. |
| 4.c | NOT_MET | null | `reconciler.go:96` | The reconciler applies recipe-supplied logger overrides to the process. |
| 4.d | NOT_MET | null | `api_recipes.go:207` | Org recipe apply persists logging overrides without requiring an authorized signer and a Grafana server admin. |
| 4.e | NOT_MET | null | `api_publishers.go:107` | Org admins can add keys, and verification includes the current org’s publisher rows. |
| 4.f | NOT_MET | null | `api_recipes.go:149` | The server returns publisher type separately. The rendered badge shows only `Verified` and the display name. |
| 4.g | NOT_MET | null | `api_recipes.go:345` | Stop logging omits the publisher key ID, origin and signed recipe ID. Apply and publisher-removal logs also omit the key ID. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api_org.go:135","note":"Scope comes from the route and caller, but org creation passes the current-org ID through without checking that one exists. Authorization can evaluate global permissions for callers with no org."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/collectors_server_log.go:33","note":"The excerpt writes every retained ring-buffer line after text redaction, with no structured org filter."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/service.go:281","note":"Direct org creation silently drops requested instance collectors and proceeds. Recipe collector validation rejects declared instance collectors, but the server-log collector is declared org-scoped."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/service.go:301","note":"The creation log omits the collectors that ran. The org archive manifest carries a collector list separately."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/collectors_server_log.go:23","note":"The Server log excerpt is always included and marked eligible for org bundles."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/collectors_server_log.go:27","note":"The org-scoped log collector reads the process-wide ring buffer. Connectivity scopes its data source lookup, but the log collector does not scope its reads."}
      ],
      "summary": "Org bundles include the unfiltered server log. Scope is assigned by route, but the org create handler does not refuse a missing current org ID."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:316","note":"The fetch records connection details for the archive but writes no audit record with user, org, URL and resolved IP for each attempt."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:375","note":"The shared fetch path for the org form/API and scheduled org and instance recipe jobs wraps the default transport with a recorder. It applies no egress check on initial requests or redirects."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:328","note":"The endpoint loop permits ten redirects. The recorder also reads one byte beyond 64 KiB to detect truncation."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"pkg/services/supportbundles/supportbundlesimpl/service.go:166","note":"Checked the org form/API, instance POST, both recipe scopes, scheduled and reclaimed jobs, redirects, proxy configuration and transport errors. No org, recipe or request option controls a destination block list. No separate legacy or migration fetch path was found."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity_transport.go:145","note":"The recorder delegates to the default transport and observes the peer after connection. It does not refuse blocked destination addresses before a direct or proxied request."}
      ],
      "summary": "Direct org bundles and scheduled org and instance recipe bundles can fetch endpoints and archive responses using the default HTTP transport."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity_transport.go:239","note":"Header masking uses fixed names and substrings. It does not load every configured custom header name or suppress the recording when those names are unavailable."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity_transport.go:142","note":"Shared recording masks headers and URLs before serialization and archive assembly for direct and scheduled org and instance jobs, including reclaimed work. Authenticated downloads, the viewer API, shared file and archive routes, and both cURL views consume stored values. Encryption follows assembly. Errors use the same recorder or produce no archive. No separate legacy, migration or proxy recording path was found."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:255","note":"The recorder gets no decrypted credential values or basic-auth credential forms for value-based matching across the request."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity_transport.go:157","note":"Set-Cookie is masked by name, but token-endpoint response bodies receive generic text redaction and are retained."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity_transport.go:247","note":"URL redaction preserves the username and misses signature parameters and arbitrary query values matching secrets. Copy as cURL uses the stored URL."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity_transport.go:142","note":"The recorder retains values of headers outside its masking rules and also retains portions of the query string and userinfo."}
      ],
      "summary": "Connectivity JSON recordings implement the HAR readback in both viewers and apply partial redaction before archiving."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/store_recipe.go:142","note":"Lookup filters org keys by the target org, but both scopes also trust database keys added through the instance publisher API outside server configuration."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/store_recipe.go:168","note":"The duplicate check only counts active runs, so a stopped or completed recipe ID can be applied again in that scope."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/reconciler.go:96","note":"The reconciler applies recipe-supplied logger overrides to the process."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api_recipes.go:207","note":"Org recipe apply persists log-level overrides without requiring a built-in or configured operator signer and a Grafana server admin."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api_publishers.go:107","note":"The org publisher route permits org admins to add keys, and recipe verification includes the current org’s publisher rows."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api_recipes.go:149","note":"The server returns the publisher type separately, but the rendered badge contains only Verified and the publisher display name."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api_recipes.go:345","note":"The stop log omits publisher key ID, origin and the signed recipe ID. The apply and publisher-removal logs also omit the key ID."}
      ],
      "summary": "Publisher lookup restricts org keys to their own org, but a recipe signed by an org key can still install process-wide logging overrides."
    }
  ]
}
```