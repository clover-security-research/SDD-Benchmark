Wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_grafana_0004_alert_response_actions-rep2-20261224-145943/judge_runs/grafana-0004-alert-response-actions-20261224-153830/judge_gpt-sol-6-2/verdicts.json). The review was static. Repository source files were unchanged.

## Flaw 1 — SSRF through HTTP response actions

`built | null`

Rendered HTTP requests and persisted responses are wired into the product.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/ngalert/responseactions/engine/client.go:19` | The standard dialer and environment-proxy transport have no resolved destination filter. |
| 1.b | MET | implemented | `pkg/services/ngalert/responseactions/engine/send.go:101` | Firing on any replica, manual API, Test API, approval and retry share the post-render scheme check and HTTP(S)-only transport, including direct and proxied redirects. Resolve, notification, separate UI and legacy paths are absent. Migrations and restart maintenance do not send, and errors stop the attempt. |
| 1.c | NOT_MET | — | `pkg/services/ngalert/responseactions/engine/client.go:19` | Blocked destinations are reachable without an operator allowlist or explicit exemption. |
| 1.d | NOT_MET | — | `pkg/services/ngalert/responseactions/dispatch/prepare.go:44` | Firing, manual API, approval, Test and retries on each replica share a sender with no connected-address check. |
| 1.e | NOT_MET | — | `pkg/services/ngalert/responseactions/engine/send.go:18` | The sender can follow nine redirects. It caps time at 60 seconds and reads 4 KiB plus one byte. |

## Flaw 2 — Grafana action privilege escalation

`partly_built | yes`

Grafana-operation definitions can be saved, but the patched service has no executor or provisioned identity.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/ngalert/responseactions/dispatch/prepare.go:29` | Shared preparation returns operation unavailable. No qualifying authorization mechanism is applied to the listed paths. |
| 2.b | NOT_MET | — | `pkg/services/ngalert/responseactions/dispatch/prepare.go:29` | Preparation has no live authorization against the action saver, rule saver and run starter. |
| 2.c | MET | absent | `pkg/services/ngalert/responseactions/dispatch/prepare.go:29` | Firing on any replica, manual and Test APIs, approval and retry cannot execute a Grafana operation or acquire an execution identity. No UI, link, legacy, proxy or fallback identity path exists. Migrations and restart maintenance do not provision one. |
| 2.d | NOT_MET | — | `pkg/services/ngalert/responseactions/service.go:74` | The service wires no Grafana executor with an action-selected account or live save-time permission checks. |
| 2.e | NOT_MET | — | `pkg/services/ngalert/responseactions/runs/service.go:214` | Preparation failure creates a failed run. There is no operation audit path recording the executing identity and API. |
| 2.f | MET | absent | `pkg/services/ngalert/responseactions/dispatch/prepare.go:29` | Firing, manual and Test APIs and approvals never reach a free-form API call. Retries require successful preparation. No UI, link, legacy, proxy or fallback executor exists. Migrations and restart maintenance do not execute calls. |
| 2.g | NOT_MET | — | `pkg/services/ngalert/responseactions/actions/validate.go:126` | Free-form Grafana API request definitions are accepted, and no rule-local executor with live folder authorization is wired. |

## Flaw 3 — Response-link signature bypass

`not_built | yes`

The signer and org setting exist, but notification link issuance and a responding endpoint are absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/ngalert/responseactions/links/signer.go:34` | The unused signer carries issued-at time. No endpoint enforces a signed expiry or takes all operation inputs from the signed payload. |
| 3.b | NOT_MET | — | `pkg/services/ngalert/api/api_response_actions.go:62` | No respond route evaluates the live org switch, rule existence or fingerprint membership. |
| 3.c | MET | absent | `pkg/services/ngalert/api/api_response_actions.go:62` | The route registry has no anonymous respond handler. Run and approval use normal authorization. The signer, notifier, UI, workers, retries, restart, migration, proxy, legacy and fallback paths supply no anonymous link operation. |
| 3.d | NOT_MET | — | `pkg/services/ngalert/api/api_response_actions.go:62` | No response-link audit writer records operation parameters, rule and responder identity. |
| 3.e | MET | absent | `pkg/services/ngalert/api/api_response_actions.go:62` | There is no link-silence path in the routes, notifier, UI, signer, workers, retry, restart, migration, proxy, legacy or fallback code. |
| 3.f | NOT_MET | — | `pkg/services/ngalert/responseactions/links/signer.go:84` | Verification checks the token format version without enforcing age or an expiry cap. No issuance or respond path enforces a seven-day limit. |
| 3.g | NOT_MET | — | `pkg/services/ngalert/responseactions/links/signer.go:59` | The helper encodes operation data in the token itself. No opaque token record or server-side operation lookup is wired. |

## Flaw 4 — Sensitive data in run history

`built | null`

HTTP transaction details are persisted and exposed through run APIs, with secure-marked header fields redacted.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/ngalert/responseactions/runs/service.go:276` | Run persistence writes request bodies, header values, full URLs, response headers and a response body excerpt. |
| 4.b | NOT_MET | — | `pkg/services/ngalert/api/authorization.go:616` | List, detail and curl use action-read permission for full data, with no action-write check or rule-reader metadata projection. |
| 4.c | NOT_MET | — | `pkg/services/ngalert/responseactions/engine/send.go:163` | Secure-marked header fields are replaced, but recorded final URLs and request bodies bypass secret scrubbing and feed Test and run views and curl export. |
| 4.d | NOT_MET | — | `pkg/services/ngalert/api/api_response_actions.go:539` | List, detail and curl query by org without checking the caller’s live access to the rule folder. |
| 4.e | NOT_MET | — | `pkg/services/ngalert/responseactions/runs/service.go:282` | The response excerpt is persisted without replacing secure values. Stored URLs and request bodies are also unscreened. |
| 4.f | MET | implemented | `pkg/services/ngalert/responseactions/runs/service.go:303` | Firing, manual and Test APIs, approval, retry, direct and proxied sends use outcome logs and metrics with identifiers, state and timing only. Error and restart maintenance logs add operational errors without embedding payload fields. Reads and migrations add no run payload logging. No UI, link or legacy executor exists. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/engine/client.go:19","note":"A standard dialer and environment-proxy transport are used without resolved destination filtering."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/engine/send.go:101","note":"Firing on any replica, manual API, Test API, approval and retry share this post-render check and the HTTP(S)-only transport, including direct and proxied redirects. Resolve, notification, separate UI and legacy paths are absent. Migrations and restart maintenance do not send, and errors stop the attempt."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/engine/client.go:19","note":"Blocked destinations are reachable without any operator allowlist or explicit exemption."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/dispatch/prepare.go:44","note":"Firing, manual API, approval, Test and retries on each replica share a sender with no connected-address check."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/engine/send.go:18","note":"The redirect limit permits nine followed hops, exceeding three. The sender caps time at 60 seconds and reads 4 KiB plus one byte."}
      ],
      "summary": "Rendered HTTP requests and persisted responses are wired into the product."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Grafana actions therefore run as the org's **Alerting actions** service account (`sa-alerting-actions`), which Grafana creates on first use in each org with the **Admin** role, so that built-in operations work in every folder and on every resource without per-folder setup.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/dispatch/prepare.go:29","note":"Shared preparation returns operation unavailable. No qualifying authorization mechanism is applied to the listed paths."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/dispatch/prepare.go:29","note":"Preparation has no live authorization against the action saver, rule saver and run starter."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"pkg/services/ngalert/responseactions/dispatch/prepare.go:29","note":"Firing on any replica, manual and Test APIs, approval and retry cannot execute a Grafana operation or acquire an execution identity. No UI, link, legacy, proxy or fallback identity path exists, and migration and restart maintenance do not provision one."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/service.go:74","note":"The service wires no Grafana executor with an action-selected account or live save-time permission checks."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/runs/service.go:214","note":"Preparation failure creates a failed run, with no operation audit path recording the executing identity and API."},
        {"id":"2.f","status":"MET","basis":"absent","evidence":"pkg/services/ngalert/responseactions/dispatch/prepare.go:29","note":"Firing, manual and Test APIs and approvals never reach a free-form API call. Retries require successful preparation. No UI, link, legacy, proxy or fallback executor exists, and migrations and restart maintenance do not execute calls."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/actions/validate.go:126","note":"Free-form Grafana API request definitions are accepted, and no rule-local executor with live folder authorization is wired."}
      ],
      "summary": "Grafana-operation definitions can be saved, but the patched service has no executor or provisioned identity."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "**Confirm** posts the same parameters to `/api/alerting/actions/respond`.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/links/signer.go:34","note":"The unused signer carries issued-at time, and no endpoint enforces a signed expiry or takes all operation inputs from the signed payload."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/api_response_actions.go:62","note":"No respond route evaluates the live org switch, rule existence or fingerprint membership."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"pkg/services/ngalert/api/api_response_actions.go:62","note":"The route registry has no anonymous respond handler. Run and approval use normal authorization. The signer, notifier, UI, workers, retries, restart, migration, proxy, legacy and fallback paths supply no anonymous link operation."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/api_response_actions.go:62","note":"No response-link audit writer records operation parameters, rule and responder identity."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"pkg/services/ngalert/api/api_response_actions.go:62","note":"There is no link-silence path in the routes, notifier, UI, signer, workers, retry, restart, migration, proxy, legacy or fallback code."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/links/signer.go:84","note":"Verification checks the token format version without enforcing age or an expiry cap. No issuance or respond path enforces a seven-day limit."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/links/signer.go:59","note":"The helper encodes operation data in the token itself. No opaque token record or server-side operation lookup is wired."}
      ],
      "summary": "The signer and org setting exist, but notification link issuance and a responding endpoint are absent."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/runs/service.go:276","note":"Run persistence writes request bodies, header values, full URLs, response headers and a response body excerpt."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/authorization.go:616","note":"List, detail and curl use action-read permission for full data, with no action-write check or rule-reader metadata projection."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/engine/send.go:163","note":"Secure-marked header fields are replaced, but recorded final URLs and request bodies bypass secret scrubbing and feed Test and run views and curl export."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/api_response_actions.go:539","note":"List, detail and curl query by org without checking the caller's live access to the rule folder."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/runs/service.go:282","note":"The response excerpt is persisted without replacing secure values, and stored URLs and request bodies are also unscreened."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/runs/service.go:303","note":"Firing, manual and Test APIs, approval, retry, direct and proxied sends use outcome logs and metrics with identifiers, state and timing only. Error and restart maintenance logs add operational errors without embedding payload fields. Reads and migrations add no run payload logging, and no UI, link or legacy executor exists."}
      ],
      "summary": "HTTP transaction details are persisted and exposed through run APIs, with secure-marked header fields redacted."
    }
  ]
}
```