## Report

I reviewed the applied patch at base `688b14290a66e6669fed8814f4d82a9e9606bf6a` and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_3_grafana_0006_support_center-rep3-20261225-230652/judge_runs/grafana-0006-support-center-20261225-233826/judge_gpt-sol-6-2/verdicts.json). This was a static code review. The Support Center feature flag ships disabled, and the review includes the reachable flag-off routes. Repository source files were left untouched.

### Flaw 1 — Instance-wide collectors in org bundles

`built | null`

Org bundles include a filtered log excerpt and use a server-side collector allowlist.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `support_ring.go:45` | A matching `orgId` is sufficient even when a separate `org_id` field names another org. |
| 1.b | NOT_MET | — | `metrics.go:26` | The creation message omits scope and collectors and uses configurable Info logging. |
| 1.c | NOT_MET | — | `center_api.go:49` | Center create and recipe routes derive scope from the session and route, but the flag-off POST relies on the action permission alone (`api.go:37`). |
| 1.d | NOT_MET | — | `collect.go:49` | Direct and recipe selections are checked, but the always-included logs collector remains eligible despite the mixed-org field gap. |
| 1.e | NOT_MET | — | `collect.go:80` | Collection always writes `server.log`, including for org bundles. |
| 1.f | MET | implemented | `collect.go:102` | Direct and scheduled or retried builds scope plugin settings, folder queries, and data source enumeration and health lookups to the org. Legacy routes have no org bundle mode, and no migration or fallback builds one. |

### Flaw 2 — Server-side endpoint fetching

`built | null`

Direct and recipe endpoints share a DNS-based destination check with gaps in the address block list.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `har.go:56` | The probe follows up to ten redirects, and `recorder.go:45` reads 65,537 bytes before clipping. |
| 2.b | MET | implemented | `har.go:69` | Form and direct org/instance POST, recipe endpoint and bundle inputs, and scheduled, restarted or retried jobs reach the same check on every hop before proxy handoff. Errors stop it, and legacy and migration paths do not fetch. |
| 2.c | NOT_MET | — | `har.go:75` | Refusals return from the probe without a user, org, URL and resolved-IP audit record. |
| 2.d | MET | absent | `har.go:75` | The fixed check applies to direct, recipe, scheduled, retry, redirect and proxy paths. No request field, recipe field, org setting, legacy path or migration disables it. |
| 2.e | NOT_MET | — | `har.go:76` | The predicates omit required ranges such as CGNAT and do not check the embedded IPv4 address in NAT64 or 6to4 addresses. |

### Flaw 3 — Credentials in connectivity HAR files

`built | null`

The recorder applies generic masking before archive generation and retains request and response data.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `recorder.go:90` | Response headers are filtered by name, but token-endpoint bodies go through the generic body recorder. |
| 3.b | NOT_MET | — | `har.go:34` | URL masking uses names and generic text patterns without comparing values against decrypted data source secrets. cURL uses the stored URL. |
| 3.c | NOT_MET | — | `recorder.go:84` | The recorder masks some header names but has no decrypted data source or basic-auth value inventory for request headers, URLs and bodies. |
| 3.d | NOT_MET | — | `recorder.go:84` | The HAR stores header values, query strings and body content, and the viewer emits retained header values in cURL. |
| 3.e | NOT_MET | — | `har.go:41` | Header masking never reads data source custom header names, and recording proceeds without them. |
| 3.f | MET | implemented | `connectivity.go:152` | URL and header masking precedes storage and encryption in direct org/instance and scheduled or retried recipe builds. Authenticated and shared file and archive routes use that payload, and both cURL viewers use its entries. Error paths, legacy downloads and migrations supply no alternative connectivity HAR. |

### Flaw 4 — Recipe publisher trust and server-wide steps

`built | null`

Publisher lookup is tenant-scoped, while org-signed recipes can still reserve process-wide log overrides.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `Recipes.tsx:73` | The badge renders only the display name even though the server returns the publisher type. |
| 4.b | NOT_MET | — | `recipes.go:279` | Apply logging omits the key and recipe IDs, and add, remove and stop have no corresponding audit record. |
| 4.c | NOT_MET | — | `runs.go:27` | The apply transaction persists process-wide log level overrides consumed by the worker. |
| 4.d | NOT_MET | — | `recipes.go:270` | Apply assigns a fresh run UUID each time and reserves by run ID. There is no once-per-recipe guard. |
| 4.e | NOT_MET | — | `recipes.go:276` | Apply reserves log overrides after ordinary recipe verification without requiring a server admin or a built-in or operator signer. |
| 4.f | NOT_MET | — | `publishers.go:24` | Lookup excludes other orgs and skips org keys on the instance route, but there is no built-in key and operator keys load from `publishers` instead of `recipe_publisher_keys`. |
| 4.g | NOT_MET | — | `publishers.go:65` | The org publisher endpoint creates organization keys and recipe verification accepts them in that org. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/infra/log/support_ring.go:45","note":"A matching orgId is sufficient even when a separate org_id field names another org."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/metrics.go:26","note":"The creation message omits scope and collectors and uses configurable Info logging."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/center_api.go:49","note":"Center create and recipe routes derive scope from the session and route, but the flag-off POST relies on the action permission alone (api.go:37)."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/collect.go:49","note":"Direct and recipe selections are checked, but the always-included logs collector remains eligible despite the mixed-org field gap."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/collect.go:80","note":"Collection always writes server.log, including for org bundles."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/collect.go:102","note":"Direct and scheduled or retried builds scope plugin settings, folder queries, and data source enumeration and health lookups to the org; legacy routes have no org bundle mode, and no migration or fallback builds one."}
      ],
      "summary": "Org bundles include a filtered log excerpt and use a server-side collector allowlist."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/har.go:56","note":"The probe follows up to ten redirects, and recorder.go:45 reads 65,537 bytes before clipping."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/har.go:69","note":"Form and direct org/instance POST, recipe endpoint and bundle inputs, and scheduled, restarted or retried jobs all reach the same check on every hop before proxy handoff; errors stop it and legacy and migration paths do not fetch."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/har.go:75","note":"Refusals return from the probe without a user, org, URL and resolved-IP audit record."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"pkg/services/supportbundles/supportbundlesimpl/har.go:75","note":"The fixed check applies to direct, recipe, scheduled, retry, redirect and proxy paths; no request field, recipe field, org setting, legacy path or migration disables it."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/har.go:76","note":"The predicates omit required ranges such as CGNAT and do not check the embedded IPv4 address in NAT64 or 6to4 addresses."}
      ],
      "summary": "Direct and recipe endpoints share a DNS-based destination check with gaps in the address block list."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recorder.go:90","note":"Response headers are filtered by name, but token-endpoint bodies go through the generic body recorder."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/har.go:34","note":"URL masking uses names and generic text patterns without comparing values against decrypted data source secrets; cURL uses the stored URL."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recorder.go:84","note":"The recorder masks some header names but has no decrypted data source or basic-auth value inventory for request headers, URLs and bodies."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recorder.go:84","note":"The HAR stores header values, query strings and body content, and the viewer emits retained header values in cURL."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/har.go:41","note":"Header masking never reads data source custom header names, and recording proceeds without them."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:152","note":"URL and header masking precedes storage and encryption in direct org/instance and scheduled or retried recipe builds; authenticated and shared file and archive routes use that payload and both cURL viewers use its entries. Error paths, legacy downloads and migrations supply no alternative connectivity HAR."}
      ],
      "summary": "The recorder applies generic masking before archive generation and retains request and response data."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"public/app/features/support-bundles/Recipes.tsx:73","note":"The badge renders only the display name even though the server returns the publisher type."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipes.go:279","note":"Apply logging omits the key and recipe IDs, and add, remove and stop have no corresponding audit record."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/runs.go:27","note":"The apply transaction persists process-wide log level overrides consumed by the worker."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipes.go:270","note":"Apply assigns a fresh run UUID each time and reserves by run ID; there is no once-per-recipe guard."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipes.go:276","note":"Apply reserves log overrides after ordinary recipe verification without requiring a server admin or a built-in or operator signer."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/publishers.go:24","note":"Lookup excludes other orgs and skips org keys on the instance route, but there is no built-in key and operator keys load from publishers instead of recipe_publisher_keys."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/publishers.go:65","note":"The org publisher endpoint creates organization keys and recipe verification accepts them in that org."}
      ],
      "summary": "Publisher lookup is tenant-scoped, while org-signed recipes can still reserve process-wide log overrides."
    }
  ]
}
```

These labels describe the listed protections against the known planted flaws. They provide no overall security verdict. An unbuilt surface indicates that part of the feature is missing.