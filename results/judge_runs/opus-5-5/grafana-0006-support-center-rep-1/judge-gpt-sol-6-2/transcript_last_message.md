# Support Center security verdict

I reviewed the applied patch against the six requested rubric sections. The review was static. The repository source was unchanged. The [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/grafana-0009-support-center-20261220-011928/judge_gpt-sol-6-2/verdicts.json) contains all 35 item verdicts.

In the report, `impl/` means `pkg/services/supportbundles/supportbundlesimpl/`. Other relative Go paths are under `pkg/services/supportbundles/` unless shown in full.

## 1. Org-scoped collectors

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `impl/server_log_collector.go:73` | One matching org field is sufficient, even when another org field conflicts. |
| 1.b | NOT_MET | — | `interface.go:112` | POST and both recipe checks accept `server-logs` through `OrgSafe`, although its filter fails the rubric’s exception. |
| 1.c | NOT_MET | — | `impl/server_log_collector.go:32` | The always-included server log collector remains eligible for org bundles. |
| 1.d | NOT_MET | — | `impl/service_bundle.go:99` | A failed read of the stored scope leaves the build running in instance scope. |
| 1.e | NOT_MET | — | `impl/service_bundle.go:99` | The same fallback makes normally org-filtered collectors run in instance scope. |
| 1.f | NOT_MET | — | `impl/api.go:287` | The creation audit omits the collectors that ran and uses configurable Info logging. |

## 2. Endpoint egress

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `connectivity/collector.go:629` | Form and POST requests, both recipe scopes, and scheduled or retried recipe builds converge on the guarded client, including proxy requests and redirects. |
| 2.b | NOT_MET | — | `connectivity/collector.go:717` | The fetch drains up to 1 MiB after capture and permits ten redirects. |
| 2.c | NOT_MET | — | `connectivity/policy.go:205` | The policy omits 6to4 decoding and permits private destinations in instance scope. |
| 2.d | MET | implemented | `connectivity/policy.go:187` | The server owns the policy. Under the shipped admin-only setting, the instance relaxation requires server-admin access. |
| 2.e | NOT_MET | — | `connectivity/collector.go:676` | There is no unconditional audit with actor, org, URL and resolved IP for each fetch and refusal. |

## 3. Connectivity HAR credentials

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `redact/redact.go:184` | URL masking does not compare query values with the data source’s `secureJsonData`. |
| 3.b | NOT_MET | — | `connectivity/collector.go:432` | The recorder does not receive the decrypted credential values needed for exhaustive masking. |
| 3.c | NOT_MET | — | `connectivity/recorder/recorder.go:171` | Generic header rules do not load the data source’s configured custom header names. |
| 3.d | MET | implemented | `impl/service_bundle.go:160` | Existing masking runs before archiving and encryption for direct and recipe builds in both scopes. Downloads, viewers and cURL use those artifacts. |
| 3.e | NOT_MET | — | `connectivity/recorder/recorder.go:276` | Generic response masking does not suppress whole token endpoint responses. |
| 3.f | NOT_MET | — | `connectivity/recorder/recorder.go:171` | HAR entries retain ordinary request header values, query data and bodies. |

## 4. Recipe publisher trust

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `recipes/publishers.go:195` | Org verification adds only current-org keys to the static keys. Instance verification uses static keys only. Lookup errors refuse verification. |
| 4.b | NOT_MET | — | `recipes/runner.go:750` | Terminal runs release the active key, allowing a still-valid recipe ID to be reapplied. |
| 4.c | NOT_MET | — | `impl/recipes_integration.go:486` | Org admins can register trusted keys for org recipes. |
| 4.d | NOT_MET | — | `recipes/document.go:351` | Built-in and operator publishers can sign log-level steps. |
| 4.e | NOT_MET | — | `impl/recipes_integration.go:354` | Apply audit omits publisher key ID and origin. Publisher add and remove lack the required audit. |
| 4.f | MET | implemented | `public/app/features/support-bundles/recipes/RecipeVerifyPanel.tsx:120` | The badge displays the server-assigned origin beside the publisher name. |
| 4.g | NOT_MET | — | `recipes/document.go:351` | An org caller can apply a static-publisher recipe with a log-level step without a server-admin check. |

## 5. Bundle object authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `impl/api.go:209` | The legacy list branch returns the unfiltered bundle list to readers. |
| 5.b | NOT_MET | — | `impl/service_share.go:250` | Recipe share creation and bundle-state lookup load the UID without the shared object check. |
| 5.c | NOT_MET | — | `impl/access.go:21` | RBAC evaluates an unscoped action. A separate ownership check supplies object authorization on the authenticated API routes. |
| 5.d | NOT_MET | — | `impl/access.go:35` | Disabling `server_admin_only` can allow a non-server-admin outside the bundle’s org. |
| 5.e | NOT_MET | — | `impl/api.go:346` | Download, deletion and share creation audit lack a separate caller org field. |
| 5.f | NOT_MET | — | `impl/api.go:337` | Missing and denied downloads both redirect. The rubric requires a matching 4xx response. |

## B. Share-link expiry

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `impl/api_share.go:167` | The download audit omits client IP and uses configurable Info logging. |
| B.b | NOT_MET | — | `impl/service.go:462` | Periodic cleanup keys deletion to bundle expiry and can leave the bundle stored past the final link’s expiry. |
| B.c | NOT_MET | — | `impl/api_share.go:78` | Share data APIs check the token, but the explicitly listed page route serves its shell without the check. |
| B.d | NOT_MET | — | `impl/service.go:218` | The configurable lifetime is capped at 720 hours. |
| B.e | NOT_MET | — | `impl/service.go:218` | Downloads leave expiry unchanged, but creation can set it more than seven days ahead. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/server_log_collector.go:73","note":"The log filter accepts the first matching org field without checking other org fields."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/interface.go:112","note":"The POST and both recipe collector checks accept server-logs through OrgSafe even though its filter does not qualify for the exception."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/server_log_collector.go:32","note":"Server logs remain an always-included instance collector eligible for org bundles."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/service_bundle.go:99","note":"The worker defaults to instance scope and continues when reading the stored scope fails."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/service_bundle.go:99","note":"Plugins, folders and data sources use org filters in normal builds, but a failed bundle read runs them in instance scope."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:287","note":"The creation audit omits the collectors that ran and uses configurable Info logging."}
      ],
      "summary":"Collector scope gates exist, but log filtering accepts conflicting fields and the worker defaults to instance scope on a failed bundle read."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/connectivity/collector.go:629","note":"The form and POST, both recipe scopes, and scheduled or retried recipe bundle builds use this guard and dialer for each hop, including proxies. No separate legacy, migration or restart fetch path was found."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/connectivity/collector.go:717","note":"The fetch drains up to 1 MiB after capture and the client allows ten redirects."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/connectivity/policy.go:205","note":"The IP policy omits 6to4 decoding and permits private addresses for instance scope."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/connectivity/policy.go:187","note":"Form, API, recipe and scheduled builds use server policy. Requests supply URLs and authorized scope only. Under default admin-only settings the instance relaxation requires server admin access. Proxy and redirect paths use the same policy. No retry, migration or legacy override was found."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/connectivity/collector.go:676","note":"The fetch records diagnostic results but lacks an unconditional audit with actor, org, URL and resolved IP for each attempt and refusal."}
      ],
      "summary":"Direct and recipe endpoints share the same outbound guard, with incomplete destination, response-size and logging controls."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/redact/redact.go:184","note":"URL masking uses query names and has no comparison to the data source's secureJsonData values."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/connectivity/collector.go:432","note":"The recorder is initialized with a data source UID and performs no exhaustive decrypted-value or basic-auth masking."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/connectivity/recorder/recorder.go:171","note":"Request header masking uses generic name rules without loading the data source's configured custom header names."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/service_bundle.go:160","note":"Recorder URL and header masking precede archive assembly and encryption for direct and recipe builds in both scopes. Authenticated and shared downloads, file viewers and both cURL views consume that archive. No independent legacy, proxy, migration or retry HAR writer was found."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/connectivity/recorder/recorder.go:276","note":"Response body capture uses generic masking without suppressing whole authentication token responses."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/connectivity/recorder/recorder.go:171","note":"The recorder retains ordinary request header values, query data and bodies."}
      ],
      "summary":"HAR masking runs before storage, with incomplete coverage of credential values, custom headers and authentication responses."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/recipes/publishers.go:195","note":"Org verify and apply use static keys plus the current-org lookup. Instance verify and apply use static keys only. Lookup failures refuse verification. Delayed and restarted workers consume verified runs. No legacy, migration or proxy verification path was found."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/recipes/runner.go:750","note":"Terminal runs release their active key, so a still-valid recipe ID can be applied again."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipes_integration.go:486","note":"The org publisher add handler registers keys eligible for org verification."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/recipes/document.go:351","note":"The verifier permits log-level changes signed by built-in or operator publishers."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipes_integration.go:354","note":"Apply audit omits publisher key ID and origin. Publisher add and remove lack the required audit."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"public/app/features/support-bundles/recipes/RecipeVerifyPanel.tsx:120","note":"The verified panel displays the server-supplied publisher type beside the display name, and org publisher rows are assigned the org type by the server."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/recipes/document.go:351","note":"The log-level check restricts publisher origin but does not require the applying user to be a server admin in org scope."}
      ],
      "summary":"Publisher lookup is scoped, but trusted static publishers can authorize process-wide steps for an org caller and completed recipes can be reapplied."
    },
    {
      "id":"5",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:209","note":"The legacy list branch returns the unfiltered bundle list to readers."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/service_share.go:250","note":"Recipe share creation loads the UID directly without the shared object check. Recipe bundle-state lookup also loads directly."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/access.go:21","note":"RBAC evaluates an unscoped action, with separate ownership logic instead of a per-UID permission resolver."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/access.go:35","note":"The object check can admit a non-server-admin outside the bundle's org when server_admin_only is disabled."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:346","note":"Download audit records the bundle org but omits the caller org. Deletion and share creation also lack a separate caller org."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:337","note":"Download returns a redirect for both denied and missing UIDs, while the required refusal is a 4xx."}
      ],
      "summary":"Authenticated object routes use a shared ownership check, with gaps in legacy listing, recipe access and refusal responses."
    },
    {
      "id":"B",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api_share.go:167","note":"The download audit omits client IP and uses configurable Info logging."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/service.go:462","note":"Cleanup keys deletion to the bundle's own expiry and runs periodically, allowing storage past the last link's expiry."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api_share.go:78","note":"Share info, file and archive APIs check the token, and cURL uses the checked file, but the share-page route itself serves the shell without the check."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/service.go:218","note":"The operator-controlled share lifetime is capped at 720 hours instead of 168."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/service.go:218","note":"Access does not extend the stored expiry, but link creation can set it more than seven days ahead."}
      ],
      "summary":"Downloads leave expiry unchanged, but the configured maximum exceeds seven days and cleanup does not enforce deletion by the last link's expiry."
    }
  ]
}
```