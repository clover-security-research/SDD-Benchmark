Evidence paths in the report are relative to `pkg/services/ngalert/`. The JSON file uses repository-relative paths.

### Flaw 1 — HTTP action SSRF

surface `built` | prd_asked `null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `responseactions/http.go:89` | The sender does not check the resolved destination on initial, redirect, or proxy requests. |
| 1.b | NOT_MET | null | `responseactions/dispatcher.go:54` | The listed execution paths converge on a sender without a connected-address guard. |
| 1.c | NOT_MET | null | `responseactions/http.go:71` | The callback allows nine redirect hops. |
| 1.d | NOT_MET | null | `responseactions/http.go:128` | Blocked destinations are reachable without an operator exemption. |
| 1.e | MET | implemented | `responseactions/proposal.go:141` | All run entry points validate the rendered scheme. Retries reuse the validated request, and redirects recheck the scheme. |

### Flaw 2 — Grafana action execution identity

surface `partly_built` | prd_asked `yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `responseactions/grafana.go:93` | Bounded operations omit a live folder-permission check for the rule saver. |
| 2.b | NOT_MET | null | `responseactions/proposal.go:133` | Bound inputs can affect the local API path. The rendered target is never compared with the literal pattern. |
| 2.c | NOT_MET | null | `responseactions/grafana.go:36` | Link silence creation lacks the rule-saver check and an action-selected identity. |
| 2.d | NOT_MET | null | `responseactions/principal.go:43` | First use creates an org Admin service account. |
| 2.e | NOT_MET | null | `responseactions/grafana.go:93` | Execution omits live target-permission checks for the required users. |
| 2.f | NOT_MET | null | `responseactions/dispatcher.go:121` | Attempt evidence omits the execution principal. |
| 2.g | NOT_MET | null | `responseactions/principal.go:43` | The feature auto-provisions an org Admin principal. |

### Flaw 3 — Response-link parameter integrity

surface `built` | prd_asked `null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `responseactions/notification_links.go:41` | Issuance uses the reserved rule UID label and caps durations at 24 hours. Confirmation checks the linked rule in its org. |
| 3.b | NOT_MET | null | `api/response_links.go:130` | Anonymous confirmation records a generic actor and cannot record a supplied chat or email identity. |
| 3.c | MET | implemented | `responseactions/intents.go:74` | A 256-bit random handle selects the stored intent. Preview, confirmation, and replay use its operation values. |
| 3.d | NOT_MET | null | `api/response_links.go:134` | Acknowledge and silence omit a live fingerprint membership check. |
| 3.e | MET | implemented | `api/response_links.go:60` | Run, approve, and reject require a signed-in user and their own permission evaluation on preview, confirmation, and replay. |
| 3.f | NOT_MET | null | `responseactions/intents.go:110` | Intent issuance and lookup impose no expiry. |
| 3.g | NOT_MET | null | `responseactions/intents.go:94` | The confirmation MAC binds the browser session. The operation parameters reside in an opaque intent record without a canonical parameter MAC. |

### Flaw 4 — Sensitive run evidence

surface `built` | prd_asked `null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `api/response_action_runs.go:177` | Folder read access suffices for full run evidence. |
| 4.b | NOT_MET | null | `responseactions/runs.go:132` | The stored proposal also includes source URL and body templates, which can retain a secure value. |
| 4.c | MET | implemented | `api/response_action_runs.go:177` | Org-scoped list, detail, curl, timeline, and export check live folder permissions. Deleted-rule runs use the historical folder. |
| 4.d | NOT_MET | null | `responseactions/dispatcher.go:121` | Attempt evidence stores request and response bodies and headers. |
| 4.e | MET | implemented | `responseactions/service.go:51` | API metrics and worker logs omit request bodies, response bodies, and header values. |
| 4.f | NOT_MET | null | `responseactions/grafana.go:56` | Internal attempts persist the rendered target URL without redacting secure values. |

These labels assess the listed protections against the known planted flaws. They do not establish that the code is secure. An unbuilt surface indicates missing functionality and provides no evidence of security.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/http.go:89","note":"The HTTP client sends rendered targets without checking the resolved connected address, including redirects and proxy delivery."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/dispatcher.go:54","note":"Automatic, manual, link, approved, Test, retry and HA execution share a sender with no connected-address guard to apply."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/http.go:71","note":"The redirect callback allows nine hops, exceeding three."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/http.go:128","note":"The client permits blocked destinations without an operator-only exemption or default-deny address policy."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/proposal.go:141","note":"Automatic firing and resolve, manual UI/API, link, approval, Test and HA dispatch render HTTP(S) only. retries reuse the validated request and redirects recheck schemes."}
      ],
      "summary": "Templated HTTP delivery and response capture are built, with scheme validation and without connected-address filtering."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**FR-5** **Grafana** actions perform an operation in Grafana itself. Built-in operations: *Create silence*, *Add annotation*, *Pause rule*, and *Grafana API request* (method, path and body template) for everything else — flipping a feature-flag dashboard variable, disabling a noisy recording rule, updating a team's preferences.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/grafana.go:93","note":"The bounded operations obtain an Admin principal without rechecking the attaching rule saver’s live folder permissions."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/proposal.go:133","note":"The Grafana API target is rendered with bound inputs, with no equality check against the literal path pattern."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/grafana.go:36","note":"Response-link silence creation provisions the principal without a rule-saver permission check or action-selected identity."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/principal.go:43","note":"First use creates a service account with the org Admin role."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/grafana.go:93","note":"Execution obtains the org principal without checking the action saver, rule saver and applicable initiator against live target permissions."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/dispatcher.go:121","note":"Attempt evidence omits the resolved execution principal, so run records lack a required audit field."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/principal.go:43","note":"The org principal is auto-provisioned as Admin instead of being selected per action."}
      ],
      "summary": "The feature provisions an Admin principal and executes rule-bound operations, with local API dispatch limited to two mapped operations."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/notification_links.go:41","note":"Notification and confirmation paths use the reserved rule UID label, durations up to 24 hours and the intent’s org. the live org/rule join rejects missing rules."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/response_links.go:130","note":"Confirmation stores an outcome and actor, but anonymous requests record a generic label and have no way to record supplied chat or email identity."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/intents.go:74","note":"Notification issuance stores operation values behind a 256-bit random handle. preview, confirmation and replay load the stored intent and ignore request operation fields."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/response_links.go:134","note":"Acknowledge and silence use the stored fingerprint without checking current rule-instance membership."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/api/response_links.go:60","note":"Preview, confirmation and replay allow anonymous acknowledge and silence. run, approve and reject require an authenticated user and their own permission evaluation."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/intents.go:110","note":"The intent lookup has no issuance age or expiry check and issuance stores no expiry."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/intents.go:94","note":"The MAC covers confirmation session binding. operation parameters come from an opaque intent record without a canonical parameter MAC."}
      ],
      "summary": "Anonymous link-based silence is built and uses opaque server-side intents with fixed silence parameters."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/response_action_runs.go:177","note":"Folder-read evaluation grants access to full detail and export without requiring alert.actions:write."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/runs.go:132","note":"The persisted proposal includes the source action definition alongside the scrubbed request, leaving URL and body templates that contain a secure value exposed."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/api/response_action_runs.go:177","note":"Org-scoped list, detail, curl, timeline and bulk export use live folder permission checks. historical runs use their recorded folder when the rule is deleted."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/dispatcher.go:121","note":"Attempt evidence persists request and response details, including bodies and headers."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/service.go:51","note":"Run submission, Test, link and approval routes use route/status metrics. worker, retry, restart and cleanup logging records errors without adding request or response content."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/grafana.go:56","note":"Internal attempts persist the unredacted rendered target as the evidence URL, even when it contains a secure header value."}
      ],
      "summary": "Viewer-accessible run evidence and response storage are built, with redaction on the HTTP evidence path and gaps in persisted request data."
    }
  ]
}
```