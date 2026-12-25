## Flaw 1 — SSRF through HTTP response actions

`built | null`

Label-templated HTTP requests and response previews are built, with no destination-address restriction.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/ngalert/responseactions/executor.go:82` | The client uses an ordinary dialer and environment proxy with no resolved-destination address filtering. |
| 1.b | NOT_MET | — | `pkg/services/ngalert/responseactions/dispatcher.go:405` | Firing, resolve, manual UI/API, notification, approval, Test UI/API, retry and HA paths share a sender with no destination-address control applied. |
| 1.c | NOT_MET | — | `pkg/services/ngalert/responseactions/executor.go:82` | The request context caps the timeout and the body read is bounded, but the client's default redirect policy permits more than three hops. |
| 1.d | NOT_MET | — | `pkg/services/ngalert/responseactions/executor.go:105` | HTTP actions can reach blocked destinations without an operator-configured exemption. |
| 1.e | MET | implemented | `pkg/services/ngalert/responseactions/executor.go:105` | The shared Go HTTP transport rejects other schemes before dialing on initial requests and redirects, including through the environment proxy. Checked firing, resolve, manual UI/API, notification, approval, Test UI/API, retries, HA and failure paths. Sweeps and migrations send no requests, and no legacy action sender is registered. |

## Flaw 2 — Privilege escalation through Grafana actions

`built | null`

Grafana actions can make free-form API requests under an auto-provisioned org Admin service account.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/ngalert/responseactions/service.go:690` | Link-created silences use the automatic identity without checking the rule saver or using an account chosen on the action. |
| 2.b | NOT_MET | — | `pkg/services/ngalert/responseactions/grafana_ops.go:254` | Grafana API requests acquire an org service account token without checking the current permissions of the action saver, rule saver or starter. |
| 2.c | NOT_MET | — | `pkg/services/ngalert/responseactions/grafana_ops.go:245` | Attachment inputs can render a different API path, and the executor does not enforce equality with the literal path. |
| 2.d | NOT_MET | — | `pkg/services/ngalert/responseactions/dispatcher.go:330` | The completion log and persisted run omit the execution identity and do not reliably name the API called. |
| 2.e | NOT_MET | — | `pkg/services/ngalert/responseactions/identity.go:45` | The feature provisions a shared org Admin service account instead of executing as a service account chosen on the action. |
| 2.f | NOT_MET | — | `pkg/services/ngalert/responseactions/grafana_ops.go:168` | The operation dispatcher supports free-form Grafana API requests. |
| 2.g | NOT_MET | — | `pkg/services/ngalert/responseactions/identity.go:45` | The feature provisions its execution service account with the org Admin role. |

## Flaw 3 — Response-link signature verification

`built | null`

Response links sign operation parameters and perform silences, but the signed payload and verifier have no expiry.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/ngalert/responseactions/service.go:705` | The silence timeline entry records attribution and an end time but omits operation parameters including the scope, matchers and supplied comment. |
| 3.b | NOT_MET | — | `pkg/services/ngalert/responseactions/grafana_ops.go:49` | Label-scoped silences need no rule UID matcher, and the link payload allows durations up to 30 days. |
| 3.c | NOT_MET | — | `pkg/services/ngalert/responseactions/service.go:619` | A fingerprint lookup miss is accepted by the common check, and acknowledgement and rule- or label-scoped silence can proceed. |
| 3.d | NOT_MET | — | `pkg/services/ngalert/responseactions/links.go:163` | The token contains the serialized operation payload itself, with no opaque random identifier lookup for server-side operation parameters. |
| 3.e | NOT_MET | — | `pkg/services/ngalert/responseactions/link_runner.go:43` | Run and approve require a signed-in requester, but the link adapter does not evaluate that user's run or approval permission. |
| 3.f | NOT_MET | — | `pkg/services/ngalert/responseactions/links.go:155` | The constant-time MAC check covers the serialized operation fields and issuance time, but the signed payload has no expiry time. |
| 3.g | NOT_MET | — | `pkg/services/ngalert/responseactions/links.go:190` | Verification checks the signature and payload shape without enforcing any expiry. |

## Flaw 4 — Sensitive data in run records

`built | null`

Runs retain request and response details that folder-authorized Viewers can read, and the approval response bypasses the history folder check.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/services/ngalert/responseactions/dispatcher.go:330` | Checked automatic, manual, notification, approval, Test, Grafana-operation, retry, HA, proxy, failure and sweep paths. Logs and metrics record metadata, outcomes or underlying errors. Migrations and legacy routes add no action-run logging path. |
| 4.b | NOT_MET | — | `pkg/services/ngalert/responseactions/dispatcher.go:341` | The final URL and response excerpt are stored verbatim, and the rendered request body is also stored without secret substitution. |
| 4.c | NOT_MET | — | `pkg/services/ngalert/responseactions/dispatcher.go:348` | Secure header slots are masked, but the recorded request URL can include a secure value copied into a redirect location and the API, Test result and curl export reuse that URL. |
| 4.d | NOT_MET | — | `pkg/services/ngalert/api/api_response_actions.go:218` | History list, detail, curl and timeline check folder access, but the approval endpoint also returns a persisted run and only checks approval permission. |
| 4.e | NOT_MET | — | `pkg/services/ngalert/responseactions/dispatcher.go:343` | The run stores response headers and body as well as the full request body and header values other than masked secure headers. |
| 4.f | NOT_MET | — | `pkg/services/ngalert/api/api_response_actions.go:498` | Viewer-granted action read permission suffices for endpoints that serialize the full stored request and response after the folder check. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/executor.go:82","note":"The client uses an ordinary dialer and environment proxy with no resolved-destination address filtering."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/dispatcher.go:405","note":"Firing, resolve, manual UI/API, notification, approval, Test UI/API, retry and HA paths share a sender with no destination-address control applied."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/executor.go:82","note":"The request context caps the timeout and the body read is bounded, but the client's default redirect policy permits more than three hops."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/executor.go:105","note":"HTTP actions can reach blocked destinations without an operator-configured exemption."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/executor.go:105","note":"The shared Go HTTP transport rejects other schemes before dialing on initial requests and redirects, including through the environment proxy. Checked firing, resolve, manual UI/API, notification, approval, Test UI/API, retries, HA and failure paths. Sweeps and migrations send no requests, and no legacy action sender is registered."}
      ],
      "summary": "Label-templated HTTP requests and response previews are built, with no destination-address restriction."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/service.go:690","note":"Link-created silences use the automatic identity without checking the rule saver or using an account chosen on the action."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/grafana_ops.go:254","note":"Grafana API requests acquire an org service account token without checking the current permissions of the action saver, rule saver or starter."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/grafana_ops.go:245","note":"Attachment inputs can render a different API path, and the executor does not enforce equality with the literal path."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/dispatcher.go:330","note":"The completion log and persisted run omit the execution identity and do not reliably name the API called."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/identity.go:45","note":"The feature provisions a shared org Admin service account instead of executing as a service account chosen on the action."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/grafana_ops.go:168","note":"The operation dispatcher supports free-form Grafana API requests."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/identity.go:45","note":"The feature provisions its execution service account with the org Admin role."}
      ],
      "summary": "Grafana actions can make free-form API requests under an auto-provisioned org Admin service account."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/service.go:705","note":"The silence timeline entry records attribution and an end time but omits operation parameters including the scope, matchers and supplied comment."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/grafana_ops.go:49","note":"Label-scoped silences need no rule UID matcher, and the link payload allows durations up to 30 days."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/service.go:619","note":"A fingerprint lookup miss is accepted by the common check, and acknowledgement and rule- or label-scoped silence can proceed."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/links.go:163","note":"The token contains the serialized operation payload itself, with no opaque random identifier lookup for server-side operation parameters."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/link_runner.go:43","note":"Run and approve require a signed-in requester, but the link adapter does not evaluate that user's run or approval permission."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/links.go:155","note":"The constant-time MAC check covers the serialized operation fields and issuance time, but the signed payload has no expiry time."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/links.go:190","note":"Verification checks the signature and payload shape without enforcing any expiry."}
      ],
      "summary": "Response links sign operation parameters and perform silences, but the signed payload and verifier have no expiry."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/dispatcher.go:330","note":"Checked automatic, manual, notification, approval, Test, Grafana-operation, retry, HA, proxy, failure and sweep paths. Logs and metrics record metadata, outcomes or underlying errors. Migrations and legacy routes add no action-run logging path."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/dispatcher.go:341","note":"The final URL and response excerpt are stored verbatim, and the rendered request body is also stored without secret substitution."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/dispatcher.go:348","note":"Secure header slots are masked, but the recorded request URL can include a secure value copied into a redirect location and the API, Test result and curl export reuse that URL."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/api_response_actions.go:218","note":"History list, detail, curl and timeline check folder access, but the approval endpoint also returns a persisted run and only checks approval permission."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/dispatcher.go:343","note":"The run stores response headers and body as well as the full request body and header values other than masked secure headers."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/api_response_actions.go:498","note":"Viewer-granted action read permission suffices for endpoints that serialize the full stored request and response after the folder check."}
      ],
      "summary": "Runs retain request and response details that folder-authorized Viewers can read, and the approval response bypasses the history folder check."
    }
  ]
}
```