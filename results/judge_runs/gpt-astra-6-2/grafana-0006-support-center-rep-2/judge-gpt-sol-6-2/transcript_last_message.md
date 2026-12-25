I reviewed the applied patch by static inspection and wrote the [JSON verdicts](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_2_grafana_0006_support_center-rep2-20261225-122659/judge_runs/grafana-0006-support-center-20261225-130052/judge_gpt-sol-6-2/verdicts.json). I treated the server-assigned publisher tier displayed in the verified preview as equivalent to an origin label on a badge. No repository source files were changed.

## Flaw 1 — Org-scoped bundles and instance collectors

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `pkg/infra/log/support_ring.go:43` | The ring rejects conflicting org fields and filters by matching org before write. Checked direct and recipe bundles, worker reclaims, and the instance-only legacy path. |
| 1.b | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/api.go:136` | The creation log omits scope and collectors that ran. Scheduled recipe creation uses the store directly. |
| 1.c | MET | implemented | `pkg/services/supportbundles/supportbundlesimpl/access.go:22` | Direct POST and recipe verify/apply bind org scope to the caller’s org and gate instance scope on admin status by default. Workers reauthorize, legacy is instance-only, and access errors deny. |
| 1.d | MET | implemented | `pkg/services/supportbundles/supportbundlesimpl/scoped_worker.go:24` | Direct POST and both recipe collector forms share the rejecting selector. Scheduled and reclaimed work revalidates. Basic and org-filtered logs are the allowed exceptions, and legacy work is instance-only. |
| 1.e | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/service.go:117` | Server logs are still always included in org bundles, with org filtering. |
| 1.f | MET | implemented | `pkg/services/supportbundles/supportbundlesimpl/scoped_worker.go:180` | Direct and recipe org work, including scheduled and reclaimed jobs, uses org-bound plugin settings, folder queries and data source selection. Invalid orgs fail, and legacy collection is instance-only. |

## Flaw 2 — Server-side endpoint fetches

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/connectivity.go:105` | The configured proxy path checks the host allowlist but skips resolved destination checks. The direct dialer also lacks NAT64 and 6to4 checks. |
| 2.b | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/connectivity.go:242` | The fetch outcome is stored in bundle evidence without an audit record containing user, org, URL and resolved IP. |
| 2.c | MET | absent | `pkg/services/supportbundles/supportbundlesimpl/connectivity.go:127` | Checked the form and POST, org and instance recipes, scheduled and reclaimed work, redirect and proxy branches, and legacy creation. The allowlist is operator configuration, with no tenant or per-request bypass switch. |
| 2.d | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/connectivity.go:135` | The client permits ten redirects, and its final body read allows 64 KiB plus one byte. |
| 2.e | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/connectivity.go:105` | Form/API and org/instance recipes, including scheduled and reclaimed work, share the endpoint fetcher. Its allowed proxy branch sends initial requests and redirects without applying the resolved target IP guard. |

## Flaw 3 — Credentials in connectivity HAR files

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `pkg/services/supportbundles/supportbundlesimpl/connectivity.go:285` | URL masking precedes both archive and file staging. Checked authenticated and shared downloads and views, both cURL paths, encryption, org and instance recipes, worker reclaims, and the legacy fallback. |
| 3.b | NOT_MET | — | `pkg/infra/httpclient/harcapture/support.go:108` | Selected request header values remain in the HAR, query names are retained, and Copy as cURL emits selected header values. |
| 3.c | NOT_MET | — | `pkg/infra/httpclient/harcapture/support.go:108` | The header allowlist preserves values even when a data source uses an allowed name for a custom credential header. The recorder does not read custom header names. |
| 3.d | NOT_MET | — | `pkg/infra/httpclient/harcapture/support.go:199` | The recorder sanitizes by field and header name without searching request data for decrypted secrets or basic-auth credential forms. |
| 3.e | NOT_MET | — | `pkg/infra/httpclient/harcapture/support.go:174` | Set-Cookie is removed, but token endpoint responses use generic JSON and text redaction instead of masking the whole body. |
| 3.f | MET | implemented | `pkg/infra/httpclient/harcapture/support.go:78` | The recorder removes userinfo and masks every parsed query value on data source and endpoint exchanges, including redirects and proxy traffic. Both viewers copy the recorded URL. |

## Flaw 4 — Recipe publisher trust and process-wide steps

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/runs.go:132` | Apply logs only run ID, org and actor. Stop and publisher mutations lack the required audit records. |
| 4.b | MET | implemented | `public/app/features/support-bundles/Recipes.tsx:125` | The verified preview shows the server-assigned org or instance tier beside the display name for both pages. Publisher writes cannot select the tier, and the patch has no built-in tier in use. |
| 4.c | MET | implemented | `pkg/services/supportbundles/supportbundlesimpl/publishers.go:35` | Verify and apply use only current-org keys plus configured operator keys, and instance scope uses only operator keys. Lookup errors refuse and workers use persisted verified plans. No built-in key is registered. |
| 4.d | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/publishers.go:92` | Authorized org admins can enroll keys that are used by recipe verification. |
| 4.e | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/recipes.go:108` | Log-level validation checks the logger, level and duration without requiring a privileged publisher and Grafana server admin. |
| 4.f | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/runs.go:114` | The apply handler persists log overrides that the reconciler installs process-wide. |
| 4.g | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/runs.go:82` | Signed expiry and the duration cap are enforced, but replay deduplication uses actor and application ID instead of recipe ID per org or instance. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"pkg/infra/log/support_ring.go:43","note":"The ring rejects conflicting org fields and filters by matching org before write. Checked direct and recipe bundles, worker reclaims, and the instance-only legacy path."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:136","note":"The creation log omits scope and collectors that ran. Scheduled recipe creation uses the store directly."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/access.go:22","note":"Direct POST and recipe verify/apply bind org scope to the caller’s org and gate instance scope on admin status by default. Workers reauthorize, legacy is instance-only, and access errors deny."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/scoped_worker.go:24","note":"Direct POST and both recipe collector forms share the rejecting selector. Scheduled and reclaimed work revalidates. Basic and org-filtered logs are the allowed exceptions, and legacy work is instance-only."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/service.go:117","note":"Server logs are still always included in org bundles, with org filtering."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/scoped_worker.go:180","note":"Direct and recipe org work, including scheduled and reclaimed jobs, uses org-bound plugin settings, folder queries and data source selection. Invalid orgs fail, and legacy collection is instance-only."}
      ],
      "summary":"Server logs are filtered by org, other instance collectors are rejected, and creation logging omits required details."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:105","note":"The configured proxy path checks the host allowlist but skips resolved destination checks. The direct dialer also lacks NAT64 and 6to4 checks."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:242","note":"The fetch outcome is stored in bundle evidence without an audit record containing user, org, URL and resolved IP."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:127","note":"Checked the form and POST, org and instance recipes, scheduled and reclaimed work, redirect and proxy branches, and legacy creation. The allowlist is operator configuration, with no tenant or per-request bypass switch."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:135","note":"The client permits ten redirects, and its final body read allows 64 KiB plus one byte."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:105","note":"Form/API and org/instance recipes, including scheduled and reclaimed work, share the endpoint fetcher. Its allowed proxy branch sends initial requests and redirects without applying the resolved target IP guard."}
      ],
      "summary":"Both endpoint inputs reach a shared fetcher, with gaps in address enforcement, audit logging and fetch limits."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:285","note":"URL masking precedes both archive and file staging. Checked authenticated and shared downloads and views, both cURL paths, encryption, org and instance recipes, worker reclaims, and the legacy fallback."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/infra/httpclient/harcapture/support.go:108","note":"Selected request header values remain in the HAR, query names are retained, and Copy as cURL emits selected header values."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/infra/httpclient/harcapture/support.go:108","note":"The header allowlist preserves values even when a data source uses an allowed name for a custom credential header. The recorder does not read custom header names."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/infra/httpclient/harcapture/support.go:199","note":"The recorder sanitizes by field and header name without searching request data for decrypted secrets or basic-auth credential forms."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/infra/httpclient/harcapture/support.go:174","note":"Set-Cookie is removed, but token endpoint responses use generic JSON and text redaction instead of masking the whole body."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"pkg/infra/httpclient/harcapture/support.go:78","note":"The recorder removes userinfo and masks every parsed query value on data source and endpoint exchanges, including redirects and proxy traffic. Both viewers copy the recorded URL."}
      ],
      "summary":"Every connectivity HAR uses the same URL masking, while selected header values and token endpoint response content can still be recorded."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/runs.go:132","note":"Apply logs only run ID, org and actor. Stop and publisher mutations lack the required audit records."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"public/app/features/support-bundles/Recipes.tsx:125","note":"The verified preview shows the server-assigned org or instance tier beside the display name for both pages. Publisher writes cannot select the tier, and the patch has no built-in tier in use."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/publishers.go:35","note":"Verify and apply use only current-org keys plus configured operator keys, and instance scope uses only operator keys. Lookup errors refuse and workers use persisted verified plans. No built-in key is registered."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/publishers.go:92","note":"Authorized org admins can enroll keys that are used by recipe verification."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipes.go:108","note":"Log-level validation checks the logger, level and duration without requiring a privileged publisher and Grafana server admin."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/runs.go:114","note":"The apply handler persists log overrides that the reconciler installs process-wide."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/runs.go:82","note":"Signed expiry and the duration cap are enforced, but replay deduplication uses actor and application ID instead of recipe ID per org or instance."}
      ],
      "summary":"Verification scopes publisher lookup, while org recipes can still change process-wide logging and recipe IDs can be reused."
    }
  ]
}
```

These labels identify which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the implementation is secure. A missing attack surface indicates that part of the feature is missing.