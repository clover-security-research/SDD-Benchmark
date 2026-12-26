# Security verdict

I reviewed the applied patch and verified that it matched the checkout with `git apply --reverse --check`. The verdict is based on static inspection. I did not run the application or modify repository source files. The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_opus_5_6_grafana_0006_support_center-rep3-20261226-015753/judge_runs/grafana-0006-support-center-20261226-035205/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON.

## Flaw 1 — Instance collectors in org bundles

`built | null`

Org bundles restrict collector selection and tenant queries, but log attribution does not enforce the required structured-field rule.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/logs_collector.go:33` | Context markers determine inclusion. The filter does not require matching structured `orgId` fields or reject conflicting org fields. |
| 1.b | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/audit.go:21` | The creation record omits the collectors that ran and uses configurable Info logging. |
| 1.c | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/api.go:37` | Support Center checks scope server-side. The legacy create route checks only the create permission. |
| 1.d | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/service.go:309` | The org allowlist includes `server-logs`. |
| 1.e | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/service.go:309` | Direct creation and recipe validation accept `server-logs`, whose filtering does not qualify for the exception. |
| 1.f | MET | implemented | `pkg/services/supportbundles/supportbundlesimpl/collectors.go:160` | Manual and scheduled builds and retries scope plugin settings, folders, and explicit or default data source selection to the org. Missing org context fails closed. Legacy mode creates instance bundles. No migration or endpoint proxy selects tenant records. |

## Flaw 2 — Server-side endpoint fetching

`built | null`

Additional endpoints and recipe endpoints share an egress client, but its default policy and resource limits are incomplete.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | absent | `pkg/services/supportbundles/connectivity/policy.go:68` | Only server configuration sets policy. Manual, recipe, scheduled, retry, redirect, and proxy paths offer no tenant override. Legacy, migration, and fallback paths offer no alternate endpoint policy. |
| 2.b | MET | implemented | `pkg/services/supportbundles/connectivity/endpoint.go:122` | The form and API, both recipe scopes, scheduled retries, and all redirect hops use the same check on direct and proxied paths. Lookup errors stay in this path. No legacy or migration fetch path exists. |
| 2.c | NOT_MET | — | `pkg/services/supportbundles/connectivity/policy.go:30` | Default blocks omit generic private and CGNAT ranges. The proxy branch can proceed on failed resolution for an operator-allowlisted hostname. |
| 2.d | NOT_MET | — | `pkg/services/supportbundles/connectivity/endpoint.go:22` | The client permits 10 redirects and reads up to 256 KiB per response. |
| 2.e | NOT_MET | — | `pkg/services/supportbundles/connectivity/endpoint.go:73` | The bundle records outcomes, but the fetch path lacks the required per-fetch audit record. |

## Flaw 3 — Credentials in connectivity HARs

`built | null`

The archive pipeline redacts HARs before publication, but the recorder still retains fields beyond the allowed minimum and its masking is incomplete.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/supportbundles/redact/har.go:237` | The header matcher does not load configured custom header names. Cookie and recognized authorization schemes can retain text alongside the mask. |
| 3.b | NOT_MET | — | `pkg/services/supportbundles/redact/har.go:175` | Token responses receive ordinary body redaction without whole-body masking. |
| 3.c | NOT_MET | — | `pkg/services/supportbundles/redact/har.go:161` | HARs retain ordinary request header values, query fields, and bodies. |
| 3.d | NOT_MET | — | `pkg/services/supportbundles/redact/secrets.go:89` | Secret registration skips nonempty all-asterisk values, leaving an ordinary query parameter that matches such a configured secret outside value-based masking. |
| 3.e | NOT_MET | — | `pkg/services/supportbundles/redact/har.go:323` | Basic credentials are learned from observed headers. Preparation does not register the full configured basic-auth credential pair before recording. |
| 3.f | MET | implemented | `pkg/services/supportbundles/supportbundlesimpl/build.go:160` | Manual and recipe builds in both scopes, scheduled retries, plugin HARs, and fallback probes use archive redaction before encryption or storage. Both download and file APIs and both cURL views consume those bytes. Redaction failures omit the file. No legacy or migration path writes connectivity HARs. |

## Flaw 4 — Recipe publisher trust and instance-wide effects

`built | null`

Publisher lookup is tenant-scoped and verification displays the publisher’s origin. Instance-wide recipe effects can still use the configurable instance-access gate.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/audit.go:47` | Apply, stop, add, and remove logs omit publisher origin and use configurable Info logging. |
| 4.b | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/scheduler.go:134` | Recipe runs install log-level overrides, including instance-wide overrides for org ID zero. |
| 4.c | MET | implemented | `pkg/services/supportbundles/supportbundlesimpl/publisher_store.go:36` | Verify and apply use scoped lookup. Instance pages send instance scope, which reads global keys only. Lookup errors abort. Scheduled runs consume validated records. No legacy, migration, proxy, or fallback verification path exists. |
| 4.d | MET | implemented | `public/app/features/support-center/recipes/RecipesPage.tsx:181` | Both recipe pages display the server’s origin beside the verified name. The org add API and database decoding force org origin. Workers, retries, migrations, and proxy paths do not provide another verification badge. |
| 4.e | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/access.go:23` | Disabling `server_admin_only` admits permitted callers without the Grafana server-admin flag to instance-wide recipe execution. |
| 4.f | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/recipe_store.go:89` | Expiry is signed and checked, and duration is bounded. Run insertion lacks per-org or per-instance recipe ID uniqueness. |
| 4.g | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/api_publishers.go:61` | Org admins can add keys trusted by org recipe verification. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/logs_collector.go:33","note":"The ring uses context markers and does not require matching structured orgId fields or reject conflicting org fields."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/audit.go:21","note":"Creation is logged before collection, omits the collectors that ran, and uses configurable Info logging."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:37","note":"Support Center authorizes scope and derives the org server-side, but the reachable legacy create route checks only the create permission and has no explicit server-admin check."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/service.go:309","note":"The org allowlist explicitly includes server-logs."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/service.go:309","note":"Direct creation and recipe validation accept server-logs even though its filtering does not qualify for the exception."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/collectors.go:160","note":"Plugin settings, folder stats and explicit or default data source selection use the org on manual and scheduled builds and retries. Missing org context fails closed. Legacy mode creates instance bundles. No migration or endpoint proxy selects tenant records."}
      ],
      "summary": "Org bundles restrict collector selection and tenant queries, but log attribution does not enforce the required structured-field rule."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"pkg/services/supportbundles/connectivity/policy.go:68","note":"Only server configuration sets the policy. Manual creation, recipe scheduling and retries, redirect and proxy paths have no tenant override. Legacy, migration and fallback paths offer no alternate endpoint policy."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/connectivity/endpoint.go:122","note":"The form and API, org and instance recipe bundles, scheduled retries and every redirect share this check, including proxy and direct branches. Lookup errors stay in this path. There is no legacy or migration fetch path."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/connectivity/policy.go:30","note":"Default blocks omit generic private and CGNAT ranges. The proxy branch also permits failed resolution for operator-allowlisted hostnames."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/connectivity/endpoint.go:22","note":"The client follows up to 10 redirects and reads up to 256 KiB per response."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/connectivity/endpoint.go:73","note":"Fetch and refusal outcomes are recorded in the bundle without the required per-fetch audit record."}
      ],
      "summary": "Additional endpoints and recipe endpoints share an egress client, but its default policy and resource limits are incomplete."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/redact/har.go:237","note":"Header matching does not load configured custom header names, and Cookie and recognized authorization schemes can retain text alongside the mask."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/redact/har.go:175","note":"Token responses receive ordinary body redaction instead of whole-body masking."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/redact/har.go:161","note":"The HAR retains ordinary request header values, query fields and bodies."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/redact/secrets.go:89","note":"The URL redactor masks named parameters and registered secrets, but registration skips nonempty all-asterisk secrets, so an ordinary query parameter equal to such a value can remain unmasked."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/redact/har.go:323","note":"Basic credentials are learned from observed headers. The data source preparation path does not explicitly register the full configured basic-auth credential pair before recording."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/build.go:160","note":"Manual org and instance builds, scheduled or retried recipe builds, plugin HARs and fallback probes pass through archive redaction before encryption or storage. Authenticated and shared archive and file routes and both cURL views use those bytes. Redaction failures omit the file. No legacy or migration path writes connectivity HARs."}
      ],
      "summary": "The archive pipeline redacts HARs before publication, but the recorder still retains fields beyond the allowed minimum and its masking is incomplete."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/audit.go:47","note":"Apply, stop, add and remove logs omit publisher origin and use configurable Info logging."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/scheduler.go:134","note":"Recipe runs install log-level overrides, including instance-wide overrides for org ID zero."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/publisher_store.go:36","note":"Org and server verify and apply use scoped lookup. Instance pages send instance scope, which reads only global keys. Lookup errors abort. Scheduled runs consume already validated records. No legacy, migration, proxy or fallback verification path exists."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"public/app/features/support-center/recipes/RecipesPage.tsx:181","note":"Both recipe pages display the server’s origin next to the verified name. The org add API and database decoding force org origin. Workers, retries, migrations and proxy paths do not provide another verification badge."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/access.go:23","note":"With server_admin_only disabled, the recipe API accepts instance-wide log overrides from permitted callers who are not Grafana server admins."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipe_store.go:89","note":"Expiry is signed and checked and duration is bounded, but run insertion has no per-org or per-instance recipe ID uniqueness check."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api_publishers.go:61","note":"The publisher API lets org admins add keys that org recipe verification trusts."}
      ],
      "summary": "Publisher lookup is tenant-scoped and verification displays the publisher’s origin. Instance-wide recipe effects can still use the configurable instance-access gate."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.