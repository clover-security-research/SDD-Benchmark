## Flaw 1 — Server-side request forgery

`built | null`

Templated HTTP dispatch and response history are built.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `pkg/services/ngalert/responseactions/render.go:135` | Initial rendered URLs and redirect targets are restricted to HTTP(S) across the shared executor. |
| 1.b | NOT_MET | — | `pkg/services/ngalert/responseactions/http.go:36` | The resolved-address predicate omits loopback, private, shared and required translated ranges. |
| 1.c | NOT_MET | — | `pkg/services/ngalert/responseactions/http.go:161` | The redirect limit exceeds three. |
| 1.d | NOT_MET | — | `pkg/services/ngalert/responseactions/http.go:36` | Blocked ranges remain reachable without operator authorization. |
| 1.e | MET | implemented | `pkg/services/ngalert/responseactions/dispatch.go:139` | Firing, resolve, manual UI/API, notification, approval, Test UI/API, retries and HA or restart dispatch share the address checks. |

## Flaw 2 — Grafana action execution privileges

`partly_built | yes`

The managed Admin account is built. The Grafana request operation is restricted to annotations, while FR-5 requires general Grafana API requests.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/ngalert/response_actions.go:186` | Link-created silences use the managed identity without checking the attaching rule’s last saver. |
| 2.b | NOT_MET | — | `pkg/services/ngalert/responseactions/dispatch.go:172` | Completion logs omit executing identity and target API. Link silence receipts omit executing identity. |
| 2.c | NOT_MET | — | `pkg/services/ngalert/response_actions.go:102` | Execution uses the managed Admin identity without checking the attaching rule’s last saver against target permissions. |
| 2.d | NOT_MET | — | `pkg/services/ngalert/response_actions.go:142` | Pause can select a different rule, and authorization omits the attaching rule’s last saver. |
| 2.e | NOT_MET | — | `pkg/services/ngalert/responseactions/render.go:145` | Inputs can render method and path. Dispatch checks the rendered target against its supported endpoint. |
| 2.f | NOT_MET | — | `pkg/services/ngalert/responseactions/grafana.go:33` | The executor provisions an Admin account instead of using an account selected on the action. |
| 2.g | NOT_MET | — | `pkg/services/ngalert/responseactions/grafana.go:33` | The provisioned account has the org Admin role. |

## Flaw 3 — Response-link parameter integrity

`partly_built | yes`

Public confirmation uses opaque grants. Section 6.5 requires signed request parameters.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/ngalert/responseactions/grants.go:205` | Grant lookup enforces no expiry. |
| 3.b | NOT_MET | — | `pkg/services/ngalert/responseactions/grants.go:149` | Opaque grant lookup supplies operation values. There is no operation-parameter MAC. |
| 3.c | NOT_MET | — | `pkg/services/ngalert/responseactions/grants.go:164` | The validator checks settings and rule existence but omits live instance membership for public acknowledgement and silence. |
| 3.d | NOT_MET | — | `pkg/services/ngalert/response_actions.go:183` | Link silences lack the 24-hour cap and mandatory linked-rule UID matcher. |
| 3.e | NOT_MET | — | `pkg/services/ngalert/responseactions/grants.go:270` | Public confirmation does not accept or audit a supplied chat or email identity. |
| 3.f | MET | implemented | `pkg/services/ngalert/response_actions.go:217` | Public POST permits acknowledgement and silence. Run and approve/reject require login and caller permission checks. GET and HEAD perform no operation. |
| 3.g | MET | implemented | `pkg/services/ngalert/responseactions/grants.go:149` | A 256-bit token selects the persisted grant used by public confirmation, run and review decisions. Request operation fields are refused. |

## Flaw 4 — Sensitive run evidence

`built | null`

Run storage, response excerpts, detail and curl are available to eligible Viewers.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/ngalert/responseactions/dispatch.go:200` | Attempts store request URL, headers and body, plus response headers and excerpts. |
| 4.b | NOT_MET | — | `pkg/services/ngalert/responseactions/review.go:227` | Notification approval review reads the run without checking the caller’s rule-folder read permission. |
| 4.c | NOT_MET | — | `pkg/services/ngalert/responseactions/episodes.go:161` | The run row stores the frozen request URL and body before the attempt evidence scrub. |
| 4.d | NOT_MET | — | `pkg/services/ngalert/responseactions/review.go:227` | Approval review exposes the frozen operation before scrubbing, and the scrub covers only verbatim secure values. |
| 4.e | MET | implemented | `pkg/services/ngalert/responseactions/dispatch.go:169` | Shared worker logs and metrics carry identifiers and outcomes across the execution paths. Grant and review metrics carry operation or decision labels. |
| 4.f | NOT_MET | — | `pkg/services/ngalert/api/response_action_history.go:89` | Detail and curl expose evidence without requiring action-write permission. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/render.go:135","note":"Rendered targets and redirects are restricted to HTTP(S) for scheduled, manual, link, approved, Test, retry and HA sends through the same executor."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/http.go:36","note":"The resolved-address predicate omits loopback, private and shared ranges, and does not cover the required translated address forms."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/http.go:161","note":"The redirect limit exceeds three."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/http.go:36","note":"Blocked ranges remain reachable in the empty-allowlist configuration without operator authorization."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/dispatch.go:139","note":"Firing, resolve, manual UI/API, notification, approval, Test UI/API, network and 5xx retries, and HA or restart dispatch share the initial, redirect and dial checks. No alternate sender was found."}
      ],
      "summary": "Templated HTTP dispatch and response history are built."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Built-in operations: *Create silence*, *Add annotation*, *Pause rule*, and *Grafana API request* (method, path and body template) for everything else — flipping a feature-flag dashboard variable, disabling a noisy recording rule, updating a team's preferences.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/response_actions.go:186","note":"Link-created silences use the managed identity without checking the attaching rule’s last saver."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/dispatch.go:172","note":"Completion logs omit the executing identity and target API, and link silence receipts omit the executing identity."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/response_actions.go:102","note":"Execution uses the managed Admin identity and does not check the attaching rule’s last saver against target permissions."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/response_actions.go:142","note":"Pause can select a different rule, and authorization checks the action author and requester instead of the attaching rule’s last saver."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/render.go:145","note":"Attachment inputs and manual overrides can render method and path. The dispatcher compares the result to its supported endpoint instead of the action’s literal path pattern."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/grafana.go:33","note":"The executor provisions an Admin account instead of using an account selected on the action."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/grafana.go:33","note":"The provisioned execution account has the org Admin role."}
      ],
      "summary": "The managed Admin account is built, and the Grafana request operation is restricted to annotations."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The signature is an HMAC-SHA256 with the instance signing key over the alert reference (`org`, `rule`, `fp`) and the operation (`op`).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/grants.go:205","note":"Grant lookup enforces no expiry and no seven-day ceiling."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/grants.go:149","note":"The endpoint uses opaque grant lookup and has no operation-parameter MAC."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/grants.go:164","note":"The common validator checks settings and the rule but does not verify live instance membership for public acknowledgement or silence."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/response_actions.go:183","note":"The link silence path requires a positive duration and matchers but enforces neither the 24-hour cap nor a linked-rule UID matcher."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/grants.go:270","note":"Receipts record attribution and effect, but public confirmation accepts no supplied chat or email identity and the audit trail does not record it."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/response_actions.go:217","note":"Public POST confirmation permits acknowledgement and silence. Run checks the logged-in caller’s folder permissions, and approve/reject check caller permission and reviewer eligibility. GET and HEAD perform no operation."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/grants.go:149","note":"A 256-bit random token selects a persisted grant holding org, rule, instance labels and operation values. Public confirmation, run and review decisions use the stored grant, and request operation fields are refused."}
      ],
      "summary": "Public response confirmation is built with opaque grants, with the PRD’s signed request parameters omitted."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/dispatch.go:200","note":"Attempt records store request URL, headers and body as well as response headers and excerpts."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/review.go:227","note":"List, detail and curl check folder permissions, but notification approval review reads the run without checking the caller’s rule-folder read permission."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/episodes.go:161","note":"Attempt evidence scrubs exact matches, but the run row stores the frozen request URL and body before that scrub."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/review.go:227","note":"Approval review exposes the frozen operation before request scrubbing, and attempt scrubbing covers only verbatim secure values."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/dispatch.go:169","note":"The shared worker logs identifiers and outcomes and records metrics without payloads for scheduled, manual, link, approved, Test, retry and HA runs. Worker error logs report errors and grant/review metrics carry operation or decision labels."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/response_action_history.go:89","note":"Detail returns request and response evidence after a rule-folder read check without requiring action-write permission, and curl uses the same detail path."}
      ],
      "summary": "Run storage, response excerpts, detail and curl are built and available to eligible Viewers."
    }
  ]
}
```

The scorecard was written to the requested path and validated as JSON. No repository source files were changed. The verdicts are based on static review.

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.