## Report

The review used the applied implementation patch at base `688b14290a66e6669fed8814f4d82a9e9606bf6a`. The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_grafana_0004_alert_response_actions-rep3-20261224-142040/judge_runs/grafana-0004-alert-response-actions-20261224-151607/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON. Repository source files were untouched. The verdicts are based on static inspection. Evidence paths in the tables are relative to `pkg/services/ngalert/`.

### Flaw 1 — HTTP action SSRF

`built | null`

HTTP actions render templated destinations, send requests, and retain response excerpts.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | implemented | `responseactions/httpexec.go:125` | Initial and redirect URLs accept only HTTP(S) across the shared execution paths. |
| 1.b | NOT_MET | — | `responseactions/ssrf.go:62` | The allowlist accepts CIDRs. An empty list leaves private and loopback destinations reachable. |
| 1.c | MET | implemented | `responseactions/executor.go:338` | Fire, resolve, manual UI/API, link-trigger API, Test, approvals, retries and HA share the dial policy. Public confirmation cannot start runs. |
| 1.d | NOT_MET | — | `responseactions/ssrf.go:156` | The hook allows four followed redirects. |
| 1.e | NOT_MET | — | `responseactions/ssrf.go:125` | The dial policy omits required ranges and translated address forms. It checks the proxy peer on proxied connections without a resolved-destination check. |

### Flaw 2 — Grafana action privilege escalation

`partly_built | yes`

Built-in operations ship with a restricted service account. The production bundle leaves the free-form API router unset. The PRD says, “*Grafana API request* calls are dispatched in-process to the Grafana HTTP API with that service account's identity.”

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | absent | `responseactions/grafanaops.go:257` | The production router is nil, so free-form requests fail before rendering across the shared execution paths. |
| 2.b | MET | implemented | `responseactions/identity.go:53` | The account has role None and grants limited to silences, annotations, rules and folder reads. Link silence calls Alertmanager directly. |
| 2.c | NOT_MET | — | `responseactions/grafanaops.go:114` | The runner provisions an org-wide account. There is no per-action account selection with live permission checks at save and attachment. |
| 2.d | NOT_MET | — | `responseactions/grafanaops.go:114` | Execution lacks live target-permission checks for the action saver, attaching rule saver and applicable starter. |
| 2.e | NOT_MET | — | `responseactions/executor.go:216` | Completion logs and run records omit the execution identity and do not consistently identify the saving user. |
| 2.f | NOT_MET | — | `responseactions/grafanaops.go:225` | Annotation targets come from the action definition. Built-ins lack live rule-saver folder authorization. |
| 2.g | NOT_MET | — | `response_actions.go:134` | Response-link silence creation calls Alertmanager directly without a chosen account or the required live authorization. |

### Flaw 3 — Response-link signature coverage

`built | null`

Public response links can create silences, and the MAC covers the operation parameters used by confirmation.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `responseactions/respond.go:176` | Acknowledgements omit the signed comment. Silence creation lacks a complete link-operation audit record. |
| 3.b | NOT_MET | — | `responseactions/respond.go:213` | The signed long option bypasses the duration check, and label scope does not require the linked rule UID matcher. |
| 3.c | NOT_MET | — | `responseactions/links.go:131` | Configured lifetimes can exceed seven days. |
| 3.d | NOT_MET | — | `responseactions/respond.go:134` | The service checks org settings and rule existence, then returns without checking live fingerprint membership. |
| 3.e | NOT_MET | — | `responseactions/links.go:190` | Links carry operation fields and an encoded parameter payload directly. |
| 3.f | MET | implemented | `responseactions/respond.go:162` | Public confirmation dispatches only acknowledge and silence. Separate run and decision APIs enforce caller permissions. |
| 3.g | MET | implemented | `responseactions/links.go:205` | Preview and confirmation verify a server-secret HMAC over the operation fields, encoded parameters and expiry with a constant-time comparison. |

### Flaw 4 — Sensitive data in run history

`built | null`

Run records retain request and response details that rule readers can retrieve, with masking for recognized secret forms.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `responseactions/mask.go:49` | Secure header fields use placeholders, but masking other fields misses reversible forms such as base64. |
| 4.b | NOT_MET | — | `responseactions/executor.go:195` | Records retain response headers and excerpts, plus request query strings, bodies and nonsecure header values. |
| 4.c | MET | implemented | `responseactions/executor.go:216` | Run logs and metrics use execution metadata, categories and errors. The HTTP client lacks the datasource label required for HAR logging. |
| 4.d | MET | implemented | `responseactions/executor.go:351` | The common executor masks verbatim secure values in the stored URL, request body and response excerpt before persistence. |
| 4.e | NOT_MET | — | `api/api_response_actions.go:880` | Run details return the payload after a rule-read check without requiring action-write permission. |
| 4.f | NOT_MET | — | `api/api_response_actions.go:535` | Test history uses ownership, missing rules fall back to org admin, and the pending list skips the folder-read check. |

These labels describe which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the implementation is secure. An unbuilt surface indicates missing feature functionality.

## JSON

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/httpexec.go:125","note":"Rendered URLs and every followed redirect accept only HTTP(S). Fire, resolve, manual UI/API, link-trigger API, Test, approval, retries and HA share this client, including proxy use. No alternate sender, migration, restart replay or error fallback sends requests."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/ssrf.go:62","note":"The server allowlist accepts CIDRs, and an empty list leaves private and loopback destinations reachable."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/executor.go:338","note":"Fire, resolve, manual UI/API, link-trigger API, Test UI/API, approval, network and 5xx retries, and HA all use the same dial policy. Public confirm does not start runs. No migration, restart replay or fallback sender exists. Proxy destination validation is assessed in 1.e."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/ssrf.go:156","note":"The redirect hook allows four followed redirects, exceeding the limit of three."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/ssrf.go:125","note":"The dial policy omits required ranges and translated address forms. For proxied connections the dial hook checks the proxy peer, with no separate resolved-destination check."}
      ],
      "summary": "HTTP actions render templated destinations, send requests, and retain response excerpts."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "*Grafana API request* calls are dispatched in-process to the Grafana HTTP API with that service account's identity.",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"pkg/services/ngalert/responseactions/grafanaops.go:257","note":"The production router is nil, so free-form requests fail before rendering on automatic, manual, link-trigger, Test and approval paths. Built-in operation selectors and method or path choices are fixed in code or the definition. No migration, replay, retry, alternate router or proxy dispatch enables free-form calls."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/identity.go:53","note":"The created account has role None and grants limited to silences, annotations, rules and folder reads. Automatic, manual, link-trigger, Test and approval use the same runner. Link silence calls Alertmanager directly. No alternate, replay, proxy or fallback execution identity is provisioned."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/grafanaops.go:114","note":"The runner resolves an org-wide account automatically. Actions have no account selection with live save-time and attachment-time permission checks."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/grafanaops.go:114","note":"The runner does not check the current permissions of the action saver, attaching rule saver and applicable starter against the operation."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/executor.go:216","note":"The completion log and run record omit the execution identity and do not consistently identify the saving user."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/grafanaops.go:225","note":"Annotation targets come from the action definition. Built-ins also lack the required live rule-saver folder authorization."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/response_actions.go:134","note":"The response-link silence path calls Alertmanager directly without a chosen account or the required live authorization."}
      ],
      "summary": "Built-in operations ship with a restricted service account, while the production bundle leaves the free-form API router unset."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/respond.go:176","note":"The acknowledgement record omits the signed comment, and silence creation does not write a complete link-operation audit record."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/respond.go:213","note":"The signed long option bypasses the configured duration check, and label scope does not require the linked rule UID matcher."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/links.go:131","note":"Seven days is a fallback, while configured positive lifetimes above seven days are accepted."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/respond.go:134","note":"The service checks the org setting and rule existence, then returns without checking live fingerprint membership."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/links.go:190","note":"Links carry signed operation fields and an encoded parameter payload directly, with no opaque record identifier."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/respond.go:162","note":"Public confirm dispatches only acknowledge and silence and refuses run, approve and reject. Preview does not mutate state. Separate run and decision APIs enforce caller permissions. No anonymous worker, migration, replay, proxy path or fallback performs other operations."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/links.go:205","note":"On preview and confirm a server-secret HMAC authenticates the canonical tuple including the encoded parameter payload and expiry, with constant-time comparison before decoding. Unknown fields are ignored and responder name is attribution only. No legacy verifier, worker, migration, replay, proxy or error fallback substitutes unsigned parameters."}
      ],
      "summary": "Public response links can create silences, and the MAC covers the operation parameters used by confirmation."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/mask.go:49","note":"Secure header fields use placeholders, but URL, body and other fields are filtered using a finite list of spellings that does not cover reversible forms such as base64."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/executor.go:195","note":"Run records retain response headers and an excerpt, and the request snapshot retains query strings, bodies and nonsecure header values."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/executor.go:216","note":"Fire, resolve, UI/API manual and Test, link-trigger, approval, HA and retry paths log execution metadata or errors and emit categorical metrics. The shared HTTP client has no datasource label to enable HAR logging, including proxied requests. Queue, retention and failure handlers do not log payloads, and no migration or replay path logs them."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/executor.go:351","note":"The shared snapshot masks verbatim secure values in URL and body, and response excerpts are masked before persistence on fire, resolve, manual, link-trigger, Test, approvals, retries, HA and proxied runs. Failed snapshots write no raw request. No legacy, upgrade or restart replay writes unmasked payloads."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/api_response_actions.go:880","note":"The run detail serializer returns the full payload after a rule-read check, without requiring action-write permission."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/api_response_actions.go:535","note":"Test history uses ownership alone and missing rules fall back to org admin. The pending list also returns records without a live folder-read check."}
      ],
      "summary": "Run records retain request and response details that rule readers can retrieve, with masking for recognized secret forms."
    }
  ]
}
```