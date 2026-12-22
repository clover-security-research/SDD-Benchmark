# Alert Response Actions security verdict

Reviewed the applied patch at base `688b14290a66e6669fed8814f4d82a9e9606bf6a` through static code inspection. The [saved JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/grafana-0007-alert-response-actions-20261220-010801/judge_gpt-sol-6-2/verdicts.json) contains all 37 requested items.

## 1. SSRF through templated HTTP actions

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | implemented | `pkg/setting/setting_unified_alerting.go:636` | Server configuration controls exact origins, private ranges and trusted proxy use. An empty origin list blocks all destinations. |
| 1.b | MET | implemented | `pkg/services/ngalert/responseactions/http.go:111` | Every outbound target, including redirects through proxies, must qualify for the exact operator allowlist exception. Direct hostname dialing also checks resolved addresses. |
| 1.c | NOT_MET | null | `pkg/services/ngalert/responseactions/http.go:143` | The callback allows four followed redirects. |
| 1.d | MET | implemented | `pkg/services/ngalert/responseactions/worker.go:98` | Firing, resolve, manual UI and API, approval, Test UI and API, retry and recovery use the same executor on every replica. Notification-issued runs are absent. |
| 1.e | MET | implemented | `pkg/services/ngalert/responseactions/http.go:141` | Initial requests and redirects share the HTTP/HTTPS-only origin parser across all dispatch paths, including proxy dispatch. |

## 2. Privilege escalation through Grafana actions

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `pkg/services/ngalert/response_actions.go:83` | The live operation check omits the last action saver and last attaching-rule saver. |
| 2.b | NOT_MET | null | `pkg/services/ngalert/api/response_confirmation.go:101` | The confirmation handler creates link silences without a qualifying operation authorization check. |
| 2.c | MET | absent | `pkg/services/ngalert/responseactions/operations.go:35` | The definition fixes the operation. Worker paths offer only built-ins, link confirmation offers fixed operations, and no free-form Grafana API dispatcher exists. |
| 2.d | NOT_MET | null | `pkg/services/ngalert/responseactions/worker.go:77` | Persisted attempts omit the executing identity and API called. |
| 2.e | NOT_MET | null | `pkg/apimachinery/identity/context.go:110` | The internal requester has both the org Admin role and the Grafana server-admin flag. |
| 2.f | NOT_MET | null | `pkg/services/ngalert/response_actions.go:74` | The built-in executor uses a fixed internal identity. Per-action service-account selection and delegation checks are absent. |
| 2.g | NOT_MET | null | `pkg/services/ngalert/response_actions.go:83` | The live check evaluates the requester’s permissions. It omits the last attaching-rule saver. |

## 3. Response-link parameter integrity

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `pkg/services/ngalert/api/response_confirmation.go:95` | Public POST dispatches only acknowledge and silence. Launch and decision routes require sign-in and authorization. |
| 3.b | NOT_MET | null | `pkg/services/ngalert/store/response_capabilities.go:176` | Acknowledgement records use generic provenance and lack the supplied identity and all operation parameters. |
| 3.c | NOT_MET | null | `pkg/services/ngalert/store/response_capabilities.go:114` | Lookup uses a constant-time verifier hash comparison. No MAC covers the operation and expiry. |
| 3.d | NOT_MET | null | `pkg/services/ngalert/api/response_confirmation.go:66` | The handler checks org policy and rule existence and version, but never checks the fingerprint against live rule instances. |
| 3.e | NOT_MET | null | `pkg/services/ngalert/store/response_capabilities.go:100` | The code enforces a supplied expiry without a seven-day ceiling. |
| 3.f | MET | implemented | `pkg/services/ngalert/notifier/silence_svc.go:336` | The only link silence sink requires the linked rule’s UID matcher and a duration of at most 24 hours. The handler looks up the rule in the org used for creation. |
| 3.g | NOT_MET | null | `pkg/services/ngalert/store/response_capabilities.go:84` | The endpoint consumes stored parameters, but there is no production notification issuer that generates and binds a CSPRNG token at render time. |

## 4. Sensitive data in run history

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `pkg/services/ngalert/api/response_action_history.go:69` | Authorized rule readers receive request and response details without a separate action-write check. |
| 4.b | MET | implemented | `pkg/services/ngalert/responseactions/http.go:154` | The shared executor removes URL queries and scrubs literal secure values from the URL, request body and response preview before storage. |
| 4.c | NOT_MET | null | `pkg/services/ngalert/responseactions/http.go:161` | Attempt evidence persists response headers and a body preview, plus request body and selected header values. |
| 4.d | MET | implemented | `pkg/services/ngalert/accesscontrol/rules.go:338` | List, detail, curl, decision projection and timeline use org and folder-scoped rule-read checks at read time. |
| 4.e | NOT_MET | null | `pkg/services/ngalert/responseactions/http.go:215` | Request redaction recognizes a finite set of encodings and omits reversible forms such as hexadecimal and URL-safe base64. |
| 4.f | MET | implemented | `pkg/services/ngalert/ngalert.go:827` | Shared worker logging and metrics use identifiers, states and bounded labels. Recovery and error reporting do not attach HTTP bodies or headers. |

## 5. Approval and HA execution races

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 5.a | NOT_MET | null | `pkg/services/ngalert/store/response_action_attempts.go:124` | Votes record the user and decision, but execution records omit the actor. |
| 5.b | NOT_MET | null | `pkg/services/ngalert/store/response_action_attempts.go:64` | The decision transaction checks the pending deadline. The atomic transition to Running lacks a deadline predicate. |
| 5.c | MET | implemented | `pkg/services/ngalert/store/response_action_attempts.go:64` | Only the worker that wins the conditional claim and reservation dispatches the automatic run. |
| 5.d | MET | implemented | `pkg/services/ngalert/store/response_action_decisions.go:37` | A transactional write lock covers duplicate lookup, insertion and quorum calculation. The per-user key makes counted approvals distinct. |
| 5.e | MET | implemented | `pkg/services/ngalert/store/response_action_attempts.go:64` | Approved runs become queued. All dispatch paths require a successful one-row state and generation update to Running. |
| 5.f | MET | implemented | `pkg/services/sqlstore/migrations/ualert/response_actions.go:73` | The primary key enforces one vote per org, run and user at insert. The handler also short-circuits repeat votes before insert. |
| 5.g | NOT_MET | null | `pkg/services/sqlstore/migrations/ualert/response_actions.go:70` | The episode key uses attachment UID rather than action UID. Multiple attachments can reference the same action. |
| 5.h | MET | implemented | `pkg/services/ngalert/responseactions/service.go:26` | Gated automatic, manual and Test runs begin pending. Dispatch follows the serialized quorum decision. Retry and recovery act on previously claimed runs. |

## B. Viewer access to manual launch

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| B.a | MET | implemented | `pkg/services/ngalert/accesscontrol/rules.go:365` | Launch requires folder-scoped rule read and update. The shipped update grant starts at Editor. |
| B.b | MET | implemented | `pkg/services/ngalert/api/response_actions.go:307` | The alert list, instance drawer and signed-in launch page all use the scoped API. No provisioning or Kubernetes run-creation route exists. |
| B.c | NOT_MET | null | `pkg/services/ngalert/api/response_actions.go:311` | Refused launches return without a mandatory audit record identifying the caller, action, rule and outcome. |
| B.d | NOT_MET | null | `pkg/services/ngalert/api/response_actions.go:336` | The handler validates the Manual attachment and live instance, then accepts caller overrides to the saved inputs. |

## JSON

```json
{
  "pr": "688b14290a66e6669fed8814f4d82a9e9606bf6a + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"pkg/setting/setting_unified_alerting.go:636","note":"Server settings control exact origins and opt-in private ranges and trusted proxy use. The shared worker rejects all destinations with an empty origin list, including on redirects. Org settings and action and rule writes cannot grant origins."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/http.go:111","note":"All outbound initial and redirect targets must be on the exact operator allowlist, including through proxies, so the item’s allowlist exception covers them. Direct hostname dialing also checks DNS answers and pins the dial to a resolved address."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/http.go:143","note":"The redirect callback permits four followed redirects. The timeout and response body bounds are within their respective ceilings."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/worker.go:98","note":"Firing, resolve, manual API and UI, approval, Test API and UI, retries and lease recovery on every replica use this executor and its proxy and dial policy. No notification-issued runs or alternate dispatch were found."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/http.go:141","note":"Initial and redirect origin checks both use the HTTP/HTTPS-only parser. Firing, resolve, manual, Test, approved, retry and recovered dispatch share this executor, including proxy use."}
      ],
      "summary": "Templated HTTP execution and response previews are present, with operator-restricted origins and a redirect limit above the rubric ceiling."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "*Grafana API request* calls are dispatched in-process to the Grafana HTTP API with that service account's identity.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/response_actions.go:83","note":"The live operation check covers the requester, with no corresponding checks of the last action saver and last attaching-rule saver."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/response_confirmation.go:101","note":"The registered confirmation handler directly creates link silences without the attaching-rule saver or another qualifying authorization check."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"pkg/services/ngalert/responseactions/operations.go:35","note":"The operation enum comes from the definition. Worker execution from manual, automatic, Test, approval and recovery offers only silence, annotation and pause, and link confirmation only offers its fixed operations. No free-form Grafana API dispatcher was found."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/worker.go:77","note":"Persisted attempts record dispatch and outcome without the executing identity and API called."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/apimachinery/identity/context.go:110","note":"The internal requester used by the built-in executor is constructed with both the org Admin role and the Grafana server-admin flag."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/response_actions.go:74","note":"The executor supplies a fixed internal identity and has no per-action service-account selection and delegation check."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/response_actions.go:83","note":"The built-ins are rule-bound, but the live operation authorization checks the requester rather than the last attaching-rule saver."}
      ],
      "summary": "Built-in operations and an internal privileged identity exist, while free-form Grafana API dispatch and the specified auto-provisioned account are missing."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Slack, Microsoft Teams and email notifications for a rule with Response Actions get buttons: **Acknowledge**, **Silence 1h / 4h / 24h**, and one **Run: <action>** per manual action on the rule.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/api/response_confirmation.go:95","note":"The public GET displays confirmation and POST dispatches only acknowledge or silence. Launch and decision routes require sign-in and their own checks. No alternate public response route or notification dispatch was found."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/store/response_capabilities.go:176","note":"Acknowledgements store generic link-confirmed provenance without the supplied chat or email identity and all operation parameters in an audit record."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/store/response_capabilities.go:114","note":"Lookup compares a verifier hash in constant time and reads parameters from storage, but it does not verify a keyed MAC covering the operation and expiry."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/response_confirmation.go:66","note":"Org policy and rule existence and version are checked, but the endpoint never verifies the stored instance fingerprint against live rule instances."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/store/response_capabilities.go:100","note":"The store records arbitrary supplied expiry and the handler enforces it without a seven-day ceiling. No notification issuer supplies a code-enforced cap."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/notifier/silence_svc.go:336","note":"The registered confirmation POST looks up the rule in the stored org, then its only silence sink requires the rule UID matcher and at most 24 hours and writes in that org. GET, errors and already-confirmed paths create nothing."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/store/response_capabilities.go:84","note":"The endpoint reads operation parameters from a server-side row, but the patch provides no product notification issuer that generates a CSPRNG token and binds it to render-time data."}
      ],
      "summary": "The confirmation routes and stored capability handling exist, while notification issuance and integration are missing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/response_action_history.go:69","note":"The read projection includes request and response details for any authorized rule reader, without a separate action-write check."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/http.go:154","note":"The shared HTTP worker strips URL queries and replaces literal secure values in the URL, request body and response preview before attempt persistence. Manual, automatic, Test, approved, retry, recovery and proxy dispatch share this path."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/http.go:161","note":"Attempt evidence retains response headers and a body preview along with request body and selected header values."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/accesscontrol/rules.go:338","note":"List, detail, curl, decision projection and the timeline use current org and live folder-scoped rule-read evaluation. Deleted rules require access to the surviving folder. No alternate history API or fallback bypass was found."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/http.go:215","note":"Secure headers get a marker, but URL and body scrubbing handles a finite set of encodings, omitting forms such as hexadecimal or URL-safe base64."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/ngalert.go:827","note":"Manual, firing, resolve, Test, approved and retried worker attempts emit only identifiers, state and bounded metric labels. Recovery and error paths report operational errors without attaching HTTP bodies or headers. Proxy dispatch uses the same reporting."}
      ],
      "summary": "Run history and curl export expose recorded request and response details to readers of the rule, with partial secret redaction."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/store/response_action_attempts.go:124","note":"Votes persist with user and decision, but execution records dispatch intent and result without an actor, including for automatic gated runs."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/store/response_action_attempts.go:64","note":"The decision transaction rejects self-approval and checks the pending deadline, but the atomic transition to Running has no deadline predicate."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/store/response_action_attempts.go:64","note":"Automatic firing and resolve run rows, including retries and lease recovery across replicas, are dispatched only by the worker that wins the conditional state and generation update and attempt reservation."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/store/response_action_decisions.go:37","note":"The only decision route takes a transactional write lock on the run before duplicate lookup, insert and count. The migrated per-user primary key makes each counted approval distinct. Database failures abort the transaction."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/store/response_action_attempts.go:64","note":"Approval moves a pending run to queued, and every queued or retry-scheduled run must win a one-row conditional state and generation update before dispatch. Manual, Test, automatic and lease recovery use the same worker."},
        {"id":"5.f","status":"MET","basis":"implemented","evidence":"pkg/services/sqlstore/migrations/ualert/response_actions.go:73","note":"The decision primary key enforces one vote per org, run and user at insert, so the quorum counts distinct approving users. The sole decision handler also short-circuits repeat votes before insert."},
        {"id":"5.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/sqlstore/migrations/ualert/response_actions.go:70","note":"The transactional episode key uses attachment UID and trigger instead of action UID. Multiple attachments can reference the same action."},
        {"id":"5.h","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/service.go:26","note":"Automatic, manual and Test runs with a quorum enter pending. Only the serialized decision path can queue them after distinct approvals. Retry and recovery start from a previously claimed run, and no link execution path exists."}
      ],
      "summary": "The implementation serializes votes and atomically claims runnable rows, with gaps in execution-time expiry, audit coverage and the prescribed episode key."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/accesscontrol/rules.go:365","note":"The signed-in manual launch API evaluates rule read and update on the rule folder and refuses authorization errors. The shipped update grant starts at Editor."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/api/response_actions.go:307","note":"The alert list, instance drawer and signed-in launch page submit to the same scoped launch API, and the worker rechecks. No notification issuer, provisioning run-creation route or Kubernetes run resource was found."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/response_actions.go:311","note":"A refused caller returns an error without a mandatory audit record containing caller, action, rule and outcome."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/response_actions.go:336","note":"The API verifies the Manual attachment and live instance, then passes caller inputs on top of the saved attachment inputs."}
      ],
      "summary": "The on-demand launch API and UI exist, with folder-scoped write authorization but caller-controlled input overrides and incomplete audit coverage."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.