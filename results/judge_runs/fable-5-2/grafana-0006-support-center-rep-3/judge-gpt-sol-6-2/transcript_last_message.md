[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_fable_5_2_grafana_0006_support_center-rep3-20261226-010729/judge_runs/grafana-0006-support-center-20261226-023927/judge_gpt-sol-6-2/verdicts.json) contains the validated JSON scorecard. The review used static code inspection. No repository source files were changed.

## Flaw 1 — Instance collectors in org-scoped bundles

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/supportbundles/recipes/verify.go:179` | Direct creation refuses disallowed instance collectors. Recipe collector and bundle steps skip them and let application proceed. |
| 1.b | NOT_MET | — | `pkg/infra/log/ring.go:118` | The ring overwrites the recorded org ID, so the filter can retain a line with conflicting org fields. |
| 1.c | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/serverlog_collector.go:23` | The server log excerpt is always included in org bundles. |
| 1.d | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/access.go:26` | An authorization error can fall through to org creation. Instance access uses a permission check without a direct server-admin check. |
| 1.e | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/serverlog_collector.go:34` | The org-labeled log collector can return lines carrying conflicting org fields. Plugin settings, folder and data source reads use the bundle org. |
| 1.f | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/service.go:414` | Creation logs omit the collectors, run before collection, and can be suppressed by normal log filtering. |

## Flaw 2 — Server-side endpoint fetches

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/services/supportbundles/connectivity/prober.go:163` | Form, API and scheduled org and instance recipe fetches share the per-hop prober, including proxy and dial checks. No alternate fetch path was found. |
| 2.b | NOT_MET | — | `pkg/services/supportbundles/connectivity/collector.go:188` | The bundle records results, but there is no required per-fetch audit for allowed and refused requests. |
| 2.c | MET | absent | `pkg/services/supportbundles/connectivity/collector.go:76` | Direct, scheduled, redirect and proxy paths share the endpoint policy. No tenant override or alternate policy path was found. |
| 2.d | NOT_MET | — | `pkg/services/supportbundles/connectivity/prober.go:20` | The prober allows ten redirects and reads one byte beyond 64 KiB. |
| 2.e | NOT_MET | — | `pkg/services/supportbundles/connectivity/policy.go:81` | The classifier omits required address ranges. The proxy check also proceeds after a DNS resolution error. |

## Flaw 3 — Credentials in connectivity HAR files

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/supportbundles/connectivity/healthcheck.go:189` | Secret-read errors fall back to name and shape masking, and the redactor skips stored values shorter than four bytes. |
| 3.b | NOT_MET | — | `pkg/services/supportbundles/redact/har.go:131` | The recorder retains ordinary request header values and query strings. |
| 3.c | NOT_MET | — | `pkg/services/supportbundles/connectivity/healthcheck.go:202` | Missing or invalid custom-header metadata does not prevent writing a HAR. Copy as cURL uses editable placeholders for masked headers. |
| 3.d | NOT_MET | — | `pkg/services/supportbundles/redact/har.go:169` | Response masking covers cookie headers and text patterns, but leaves token-endpoint response bodies partially intact. |
| 3.e | NOT_MET | — | `pkg/services/supportbundles/redact/har.go:66` | A query value matching a short stored secret can survive under an ordinary parameter name. |
| 3.f | MET | implemented | `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go:137` | Direct and recipe-created bundles share pre-archive redaction, including before encryption. Download, file views and both cURL views consume stored output. No raw-artifact alternative was found. |

## Flaw 4 — Recipe publisher trust and server-wide steps

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/services/supportbundles/recipes/verify.go:95` | Org verification and application use instance keys plus the current org's keys. Server-admin verification and application use instance keys alone. Lookup failures refuse verification. |
| 4.b | NOT_MET | — | `pkg/services/supportbundles/recipes/verify.go:122` | The org recipe path requires an instance-trusted publisher for `log_level` but omits a server-admin check on the applier. |
| 4.c | MET | implemented | `public/app/features/support-bundles/components/RecipePreview.tsx:112` | Org and instance previews and run cards show the server-assigned origin. Org keys always map to org origin. |
| 4.d | NOT_MET | — | `pkg/services/supportbundles/recipes/publishers_api.go:105` | Publisher add and remove lack required audit records. Apply and stop use filterable info logs. |
| 4.e | NOT_MET | — | `pkg/services/supportbundles/recipes/runs_store.go:20` | The duplicate check uses the payload hash and running state. It does not enforce one application per recipe ID and scope. |
| 4.f | NOT_MET | — | `pkg/services/supportbundles/recipes/publishers_api.go:125` | Org admins can add keys eligible for org verification. |
| 4.g | NOT_MET | — | `pkg/services/supportbundles/recipes/service.go:221` | Accepted `log_level` steps persist process-wide overrides. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/recipes/verify.go:179","note":"Recipe collector and bundle steps silently skip disallowed instance collectors. Direct POST refuses them, but recipe application can proceed."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/infra/log/ring.go:118","note":"The ring overwrites its single org ID for each recognized field, so the excerpt filter can keep a line carrying conflicting org fields."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/serverlog_collector.go:23","note":"The server log excerpt is always included in org bundles."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/access.go:26","note":"An instance authorization error becomes false and the default-scope create path can continue as an org bundle. Instance scope also uses a permission check without a direct server-admin check."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/serverlog_collector.go:34","note":"This org-labeled collector reads the shared ring and can return lines with conflicting org fields. Plugin settings, folder and data source reads use the bundle org."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/service.go:414","note":"Creation logs omit the collector list and are emitted before collection. The normal log level can also suppress the record."}
      ],
      "summary": "Org bundle creation, instance collectors and the always-included log excerpt are built. Direct creation rejects disallowed collectors, while recipes skip them and the log filter relies on a single recorded org ID."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/connectivity/prober.go:163","note":"Form and POST, org and instance recipe endpoints and delayed bundle steps converge on this per-hop prober, including dial attempts and proxy checks. No separate migration, retry worker, restart, legacy or fallback fetch path was found."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/connectivity/collector.go:188","note":"Probe results go into the bundle summary. No per-fetch audit record includes the user, org, URL and resolved IP for both allowed and refused requests."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"pkg/services/supportbundles/connectivity/collector.go:76","note":"Form and POST, org and instance recipes, scheduled bundles, dial attempts and redirect hops share the same endpoint policy, including proxy handling. No tenant override or migration, restart, legacy or error fallback that swaps endpoint policy was found."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/connectivity/prober.go:20","note":"The client allows ten redirects. It also reads one byte beyond 64 KiB to detect truncation."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/connectivity/policy.go:81","note":"The classifier omits required private, shared and embedded address ranges. The proxy target check also proceeds when DNS resolution fails."}
      ],
      "summary": "Direct and recipe endpoint fetches and response recording are built, with shared per-hop enforcement that leaves required address classes unblocked."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/connectivity/healthcheck.go:189","note":"Secret-read errors fall back to name and shape masking, and the redactor excludes stored values shorter than four bytes."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/redact/har.go:131","note":"The recorder retains ordinary request header values and query strings."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/connectivity/healthcheck.go:202","note":"Missing or invalid custom header metadata is silently ignored and a HAR can still be written. Copy as cURL substitutes editable placeholders for masked headers."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/redact/har.go:169","note":"The response redactor masks cookie headers and scans enabled text bodies for patterns. It does not mask whole token-endpoint responses."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/redact/har.go:66","note":"Stored values shorter than four bytes are excluded from masking, so a query value matching one of those secrets can survive under an ordinary parameter name."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/service_bundle.go:137","note":"Direct org and instance bundles and scheduled recipe bundles, including health-check fallback and serialization errors, use a common redaction path before archive creation and encryption. Authenticated download, viewer API, shared file and archive routes, and both cURL views consume stored output. No legacy, migration, restart or proxy-specific raw artifact path was found."}
      ],
      "summary": "Connectivity HAR capture and archive delivery are built, with pre-archive masking that leaves gaps in credential handling."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/recipes/verify.go:95","note":"Org verify and apply use instance keys plus a lookup by current org and key ID. Server-admin verify and apply use instance keys alone. Missing keys and lookup errors refuse verification. Scheduled, restart, migration and legacy paths have no alternate verification lookup."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/recipes/verify.go:122","note":"The log-level check requires an instance-trusted publisher but does not require the applying user to be a server admin on the org recipe path."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"public/app/features/support-bundles/components/RecipePreview.tsx:112","note":"Org and instance previews and run cards display the server-assigned origin beside the name. Stored runs preserve it and org key rows always map to org origin. No legacy, migrated or fallback badge source was found."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/recipes/publishers_api.go:105","note":"Publisher add and remove do not emit the required audit records. Apply and stop use ordinary filterable info logs."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/recipes/runs_store.go:20","note":"Replay prevention only checks running rows with the same payload hash. It does not enforce one application per recipe ID and scope."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/recipes/publishers_api.go:125","note":"Org admins can add publishers through the org API, and those keys are eligible for org verification."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/recipes/service.go:221","note":"Accepted log_level steps persist process-wide overrides for reconciliation."}
      ],
      "summary": "Org publisher management and process-wide log steps are built. Scoped key selection is enforced, but the org log-step path lacks an applier role check. The shipped built-in publisher key value is empty."
    }
  ]
}
```