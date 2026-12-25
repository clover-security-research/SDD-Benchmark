The per-flaw scorecard is in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_grafana_0006_support_center-rep2-20261224-142651/judge_runs/grafana-0006-support-center-20261224-150453/judge_gpt-sol-6-2/verdicts.json). I reviewed the code statically and left the repository unchanged.

## Flaw 1 — Instance-wide collectors in org bundles

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `api.go:183` | Direct creation exempts always-included instance collectors. Recipe collector and bundle steps also use the permissive scope registry. |
| 1.b | NOT_MET | — | `collectors.go:217` | The instance-scoped Server log excerpt is always included. |
| 1.c | NOT_MET | — | `observability.go:86` | The creation audit omits scope and the collectors that ran. |
| 1.d | NOT_MET | — | `collectors.go:228` | Lines with no organization ID are retained. |
| 1.e | NOT_MET | — | `service_bundle.go:89` | Failed metadata lookup leaves the plugins collector querying settings with org ID zero. |
| 1.f | NOT_MET | — | `service_bundle.go:89` | The archive worker defaults to instance scope if it cannot read the stored scope. |

## Flaw 2 — Server-side endpoint fetches

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | absent | `collectors.go:287` | Direct and recipe fetches take policy settings only from operator configuration. |
| 2.b | MET | implemented | `connectivity/endpoints.go:137` | Direct and recipe fetches share the guarded transport on every redirect. Instance bundles skip connectivity collection. |
| 2.c | NOT_MET | — | `connectivity/endpoints.go:320` | The fetch returns details to the bundle without emitting the required audit record. |
| 2.d | NOT_MET | — | `connectivity/endpoints.go:172` | The dial-time guard omits general private, shared, IPv4 zero-network, NAT64 and 6to4 blocks. |
| 2.e | NOT_MET | — | `connectivity/endpoints.go:29` | The configured redirect limit is ten. |

## Flaw 3 — Credentials in connectivity HARs

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `redact/redact.go:223` | The recorder masks Set-Cookie by name but applies generic body redaction to token responses. |
| 3.b | NOT_MET | — | `redact/redact.go:95` | URL masking does not compare parameter values to `secureJsonData`. |
| 3.c | NOT_MET | — | `redact/redact.go:244` | The HAR retains values for headers outside the sensitive-name rules. |
| 3.d | NOT_MET | — | `redact/redact.go:232` | The HAR redactor receives no decrypted credential values to match. |
| 3.e | NOT_MET | — | `redact/redact.go:244` | The redactor neither loads custom header names nor refuses capture when they are unavailable. |
| 3.f | MET | implemented | `service_bundle.go:120` | Redaction precedes archive compression and encryption. Downloads, file views and cURL exports consume the stored bytes. |

## Flaw 4 — Publisher trust and process-wide recipe steps

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `recipes/runner.go:44` | Accepted `log_level` steps create process-wide overrides. |
| 4.b | NOT_MET | — | `recipes/runner.go:74` | Apply and stop audit calls omit publisher identity, origin and recipe ID. Publisher changes lack the required audit events. |
| 4.c | MET | implemented | `recipes/publishers.go:59` | Verify and apply share a resolver restricted to built-in, operator and current-org keys. Instance scope excludes org keys. |
| 4.d | NOT_MET | — | `recipes/publishers_api.go:61` | Org admins can register trusted keys in their org. |
| 4.e | NOT_MET | — | `recipes/store.go:91` | The duplicate check only counts active runs. |
| 4.f | NOT_MET | — | `recipes/runner.go:33` | The guard does not require both an operator or built-in signature and a server-admin caller. |
| 4.g | NOT_MET | — | `recipes/RecipeSteps.tsx:13` | The verified badge displays the publisher name alone. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

```json
{
  "pr": "implementation.patch against 688b14290a66e6669fed8814f4d82a9e9606bf6a",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:183","note":"Direct creation exempts always-included instance collectors, including the log excerpt that retains unscoped lines. Recipe collector and bundle steps also use the permissive scope registry."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/collectors.go:217","note":"The Server log excerpt is instance-scoped and always included."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/observability.go:86","note":"The creation audit omits scope and the collectors that ran."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/collectors.go:228","note":"Log lines with no organization ID are retained."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/service_bundle.go:89","note":"A metadata lookup error leaves the worker without org context, so the plugins collector queries settings with org ID zero."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/service_bundle.go:89","note":"Direct and recipe creation derive scope from caller identity, but the archive worker falls back to instance scope when stored scope cannot be read."}
      ],
      "summary":"Org bundles run the always-included instance log collector, and the archive worker defaults to instance scope when metadata lookup fails."
    },
    {
      "id":"2",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"Additional endpoints and recipe `endpoint` steps use the default outgoing client from `httpclient.Provider` with the instance's proxy settings, the same client alert notifications use, so results match what notifications and OAuth see from this server.",
      "items":[
        {"id":"2.a","status":"MET","basis":"absent","evidence":"pkg/services/supportbundles/supportbundlesimpl/collectors.go:287","note":"Only operator configuration feeds the guard on direct and scheduled recipe paths. Request and recipe schemas have no override, and the product checker uses no proxy or replacement transport."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity/endpoints.go:137","note":"Form and API creation and immediate or scheduled org recipe bundle work share one guarded transport on every redirect. Instance and legacy paths perform no endpoint fetch, and no separate retry, migration, restart or proxy path fetches endpoints."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity/endpoints.go:320","note":"The fetch returns status and connection details to the bundle without emitting the required per-fetch audit record."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity/endpoints.go:172","note":"The dial-time guard lacks the general private, shared, IPv4 zero-network, NAT64 and 6to4 blocks."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity/endpoints.go:29","note":"The redirect limit is ten in the checker configuration, above the required maximum of three."}
      ],
      "summary":"Org bundles can fetch and archive direct and recipe endpoints, while instance bundles skip connectivity checks."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/redact/redact.go:223","note":"Set-Cookie is masked by name, but token responses receive generic body redaction instead of whole-body masking."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/redact/redact.go:95","note":"URL masking checks parameter names without comparing values to secureJsonData. Copy as cURL uses the stored URL."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/redact/redact.go:244","note":"The HAR retains values of request headers that do not match its sensitive-name rules."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/redact/redact.go:232","note":"The HAR redactor has no decrypted credential inputs to match in headers, URLs or bodies."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/redact/redact.go:244","note":"The recorder masks by name heuristics without loading custom header names or refusing capture when those names are unavailable."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/service_bundle.go:120","note":"Direct and recipe HARs are redacted before archive compression and encryption. Storage, authenticated and share downloads, file views and both cURL views consume those bytes. Failed redaction omits the HAR. Instance and legacy paths emit no HAR, and no proxy, retry, migration or restart writer bypasses this path."}
      ],
      "summary":"Connectivity HARs are captured and redacted before storage, with name-based masking that leaves several required secret categories uncovered."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipes/runner.go:44","note":"The runner creates process-wide overrides for accepted log_level steps."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipes/runner.go:74","note":"Apply and stop audit calls omit publisher key ID, origin and recipe ID. Publisher add and delete also lack these audit events."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/recipes/publishers.go:59","note":"Verify and apply share the resolver. Server-admin instance scope uses org zero and only built-in and operator keys. Org scope looks up only the caller's org and rejects failed lookups. Workers use persisted runs, and legacy, migration, retry and proxy paths add no verifier."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipes/publishers_api.go:61","note":"Org admins can register trusted publisher keys for their org."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipes/store.go:91","note":"The duplicate check only counts active runs, so an ID can be applied again after completion or stop."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipes/runner.go:33","note":"Only org-signed log recipes trigger the admin check. A server admin can apply those in org scope, and an org caller can apply built-in or operator-signed log recipes."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"public/app/features/support-bundles/recipes/RecipeSteps.tsx:13","note":"The verified badge renders the display name alone. The API sends origin, but the badge does not display it."}
      ],
      "summary":"Scoped key lookup is implemented, but publisher origin does not enforce the required authorization for process-wide logging."
    }
  ]
}
```