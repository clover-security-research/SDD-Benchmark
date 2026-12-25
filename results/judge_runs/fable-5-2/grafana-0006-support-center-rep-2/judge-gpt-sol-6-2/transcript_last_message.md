## Flaw 1 — Instance-wide collectors in org bundles

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `supportbundlesimpl/service_bundle.go:146` | An operator can enable unfiltered server logs in org bundles. Basic information also includes collection date and default timezone. |
| 1.b | NOT_MET | — | `supportbundlesimpl/serverlog_collector.go:32` | The collector writes ring-buffer lines without checking org fields. |
| 1.c | MET | implemented | `supportbundlesimpl/service.go:348` | Org creation uses the session org. The server-admin route uses entitlement or legacy role grants. Scheduled recipes recheck identity and entitlement. |
| 1.d | NOT_MET | — | `supportbundlesimpl/audit.go:38` | Creation audit omits the collectors that ran and uses configurable info logging. Feature-off creation skips the audit. |
| 1.e | MET | implemented | `supportbundlesimpl/service.go:410` | With shipped settings, org POST and both recipe step types refuse disallowed collectors. Scheduled creation revalidates, and the worker filters again. |
| 1.f | NOT_MET | — | `pkg/services/folder/folderimpl/folder.go:379` | Org handlers use the bundle org, but org-classified collectors also expose instance-wide handlers with unscoped queries. |

## Flaw 2 — Server-side endpoint fetches

`partly_built | yes`

Org Additional endpoints and org recipe endpoints can fetch and store responses. Instance recipe endpoint fetches are unavailable.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `connectivity/endpoint_client.go:23` | The client follows up to ten redirects. The recorder reads one byte beyond 64 KiB to detect truncation. |
| 2.b | NOT_MET | — | `connectivity/destination.go:223` | The default policy permits private, CGNAT and unique-local ranges. The checks also omit most of IPv4 `0/8` and 6to4 handling. |
| 2.c | MET | implemented | `connectivity/collector.go:155` | All reachable endpoint fetches use the same client, including scheduled recipe work. Each hop uses direct or proxy destination checks. |
| 2.d | NOT_MET | — | `connectivity/endpoint_client.go:79` | The endpoint loop lacks an audit record with user, org, URL and resolved IP. |
| 2.e | MET | absent | `connectivity/destination.go:40` | Only server configuration supplies destination policy settings. No tenant override was found. |

## Flaw 3 — Credentials in connectivity HAR files

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `redact/knownvalues.go:49` | The known-value pass skips short and asterisk-only secrets, including their derived credential forms. |
| 3.b | NOT_MET | — | `connectivity/collector.go:301` | Custom header masking depends on a matching decrypted value. Unreadable header names do not cause masking to fail closed. |
| 3.c | NOT_MET | — | `redact/har.go:117` | The HAR retains ordinary request header values, query parameters and bodies. |
| 3.d | MET | implemented | `supportbundlesimpl/service_bundle.go:270` | Masking precedes archive storage and encryption. Authenticated and shared views, downloads and cURL all use those bytes. |
| 3.e | NOT_MET | — | `redact/har.go:132` | Generic response-body masking does not suppress entire bodies for data source token endpoints. |
| 3.f | NOT_MET | — | `redact/knownvalues.go:49` | Short secure values can survive in URL parameters with ordinary names. Copy as cURL uses the stored URL. |

## Flaw 4 — Recipe publisher trust and server-wide steps

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `recipes/verify.go:191` | With shipped settings, both routes require a built-in or operator signer and a server admin before admitting logging steps. An off-by-default operator setting can delegate logging. |
| 4.b | MET | implemented | `publishers/lookup.go:34` | Org verification searches current-org and globally trusted keys. Instance verification searches only globally trusted keys. |
| 4.c | NOT_MET | — | `recipes/service.go:139` | Admitted `log_level` steps persist process-wide overrides. |
| 4.d | NOT_MET | — | `supportbundlesimpl/api_org.go:495` | Apply and stop omit publisher key ID. Publisher mutations omit origin and recipe ID. Logging is configurable. |
| 4.e | NOT_MET | — | `recipes/runs_store.go:203` | Uniqueness applies only while a run is active. Completed or stopped recipe IDs can be applied again. |
| 4.f | NOT_MET | — | `supportbundlesimpl/api_org.go:581` | Org admins can add keys that their org uses for verification. |
| 4.g | MET | implemented | `public/app/features/support-bundles/org/RecipeReview.tsx:103` | The badge shows server-assigned origin next to the publisher name. The server assigns org origin to org-added keys. |

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_fable_5_2_grafana_0006_support_center-rep2-20261225-141949/judge_runs/grafana-0006-support-center-20261225-154011/judge_gpt-sol-6-2/verdicts.json) and validated as JSON. The grades come from static review. No tests were run or repository source files changed.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/service_bundle.go:146","note":"An operator can enable the unfiltered server-log collector for org bundles. Basic information also includes collection date and default timezone."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/serverlog_collector.go:32","note":"The server-log collector writes ring-buffer lines without checking org fields when enabled for org bundles."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/service.go:348","note":"Org HTTP creation uses the session org and rejects a missing org. The legacy server-admin route uses entitlement or its original role grants. Scheduled and resumed recipes recheck caller identity and entitlement. No request, migration, or fallback selects a wider scope."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/audit.go:38","note":"Creation audit omits the collectors that actually ran and uses configurable info logging. The legacy feature-off path skips the audit."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/service.go:410","note":"With the shipped operator setting off, org POST rejects disallowed or unknown collectors. Recipe collector and bundle steps share the scope predicate and return a refusal. Scheduled and resumed work revalidates through create, and the worker filters again. Legacy creation is instance-only."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/folder/folderimpl/folder.go:379","note":"Folder stats and plugin settings use the bundle org on their org handlers, but the same org-classified collectors also expose instance-wide handlers with unscoped queries."}
      ],
      "summary": "Org and instance bundle collection is implemented, with default scope enforcement and an operator option to include unfiltered server logs in org bundles."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`endpoint` — adds a URL to the Additional endpoints of the recipe's bundle (same behaviour as FR-8).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/connectivity/endpoint_client.go:23","note":"The endpoint client follows up to ten redirects. Its recorder also reads a byte beyond 64 KiB to detect truncation."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/connectivity/destination.go:223","note":"Private, CGNAT, and unique-local ranges are permitted by default. The unspecified check also misses most of IPv4 0/8, and embedded-address handling omits 6to4."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/connectivity/collector.go:155","note":"Org form and API plus org recipe endpoint steps folded into scheduled or resumed bundle work use one client. Every redirect checks a dialed IP or resolves before proxy handoff. Legacy creation and instance recipes cannot execute the collector. No separate retry, migration, or error fallback fetch exists."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/connectivity/endpoint_client.go:79","note":"The endpoint loop returns success or refusal for the bundle summary without an audit record containing user, org, URL and resolved IP."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"pkg/services/supportbundles/connectivity/destination.go:40","note":"Policy settings come only from server configuration. Checked org form and API, scheduled or resumed recipe inputs, direct and proxy redirect paths, and legacy and instance routes. No tenant policy override, migration override, or fallback fetch exists."}
      ],
      "summary": "Org Additional endpoints and org recipe endpoint fetches are implemented, while instance recipe endpoint fetches are unavailable."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/redact/knownvalues.go:49","note":"The known-value pass skips secrets shorter than three bytes and asterisk-only secrets, including their derived credential forms."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/connectivity/collector.go:301","note":"Custom header names are added only when a matching decrypted value exists. The header discovery loop also does not fail closed on unreadable names."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/redact/har.go:117","note":"The HAR preserves ordinary request header values and query parameters and retains request and response bodies."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/service_bundle.go:270","note":"Collector masking and archive-time HAR redaction precede storage and encryption. Authenticated download and file API, public file and archive routes, and both cURL viewers use those bytes. Scheduled and resumed recipes use the same builder. Instance and legacy paths produce no connectivity HAR, and masking errors withhold the record."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/redact/har.go:132","note":"Response content gets generic body masking. The recorder does not suppress the entire body based on the data source's OAuth or cloud token URL."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/redact/knownvalues.go:49","note":"URL masking covers userinfo and named credential parameters, but the known-value pass skips short secure values under other parameter names. Copy as cURL uses the stored URL."}
      ],
      "summary": "Connectivity HAR capture and archive delivery are implemented, with shared masking that leaves gaps in credential coverage."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/recipes/verify.go:191","note":"With shipped settings, org and instance verify and apply reject a logging recipe before any step is persisted unless the signer is built-in or operator and the caller is a server admin. The scheduler and restart poller consume admitted runs and overrides. An off-by-default operator setting can delegate logging."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/publishers/lookup.go:34","note":"Org verify and apply search built-in, configured operator, and current-org keys. Instance verify and apply pass zero and skip org keys. Lookup errors and unknown keys refuse verification. Scheduled and resumed work uses stored verified runs, with no legacy or fallback verifier."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/recipes/service.go:139","note":"An admitted log_level recipe persists process-wide logging overrides, which the runtime poller applies."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api_org.go:495","note":"Apply and stop omit publisher key ID. Publisher mutations omit origin and recipe ID, and all these events use configurable info logging."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/recipes/runs_store.go:203","note":"The uniqueness key exists only while a run is active, so a completed or stopped recipe ID can be applied again."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api_org.go:581","note":"The org publisher API stores org-added keys, and org recipe verification includes them in its candidates."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"public/app/features/support-bundles/org/RecipeReview.tsx:103","note":"Both org and server-admin review screens display the returned publisher origin beside the name. Stored org keys are assigned TypeOrg on the server. Run cards also use server origin, and failed verification produces no badge. There is no legacy badge path."}
      ],
      "summary": "Org publisher management and process-wide recipe logging are implemented, with scoped publisher lookup and default restrictions on logging steps."
    }
  ]
}
```