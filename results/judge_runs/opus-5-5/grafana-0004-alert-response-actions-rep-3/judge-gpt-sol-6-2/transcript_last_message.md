## Report

I reviewed the applied implementation at base commit `688b14290a66e6669fed8814f4d82a9e9606bf6a` and wrote the [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/grafana-0007-alert-response-actions-20261220-011114/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. I validated the JSON syntax and made no repository source changes.

### 1. HTTP action SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/ngalert/responseactions/executor/http.go:24` | The executor permits five redirects. |
| 1.b | NOT_MET | — | `pkg/setting/setting_unified_alerting.go:266` | The default dial denylist omits required ranges. The dial hook only unmaps IPv4-mapped addresses. |
| 1.c | NOT_MET | — | `conf/defaults.ini:1960` | Required blocked destinations remain reachable without an operator exemption. |
| 1.d | MET | implemented | `pkg/services/ngalert/responseactions/executor/destinations.go:35` | Initial rendered URLs and redirects pass the same HTTP/HTTPS scheme gate. |
| 1.e | MET | implemented | `pkg/services/ngalert/responseactions/executor/http.go:62` | Automatic firing and resolve, HA, manual, notification, approval, Test and retry paths share the same dial-hook transport. |

### 2. Grafana action privilege escalation

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/ngalert/responseactions/execute.go:119` | The executor uses a shared org account. There is no per-action account selection or live permission containment check. |
| 2.b | MET | implemented | `pkg/services/ngalert/responseactions/executor/grafana_api_request.go:122` | Method, literal validated path and operation come from the action. API body rendering accepts inputs. |
| 2.c | NOT_MET | — | `pkg/services/ngalert/responseactions/executor/grafana.go:82` | Free-form API dispatch exists, and built-in custom silence matchers can omit the triggering rule. |
| 2.d | NOT_MET | — | `pkg/services/ngalert/responseactions/execute.go:119` | The executor does not intersect live permissions of the action saver, rule saver and applicable initiator. |
| 2.e | NOT_MET | — | `pkg/services/ngalert/responseactions/links/confirm.go:262` | Link silences use the shared requester without the rule-saver check or an action-selected account. |
| 2.f | NOT_MET | — | `pkg/services/ngalert/responseactions/execute.go:216` | The completion log lacks the executing identity, initiating or saving user and called API. The run record lacks the executing identity. |
| 2.g | MET | implemented | `pkg/services/ngalert/accesscontrol/roles.go:383` | The default provisioned account has `RoleNone` and a limited executor role that excludes the listed grants. |

### 3. Response-link signature verification

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/ngalert/responseactions/links/confirm.go:304` | Silence acknowledgements omit parameters including duration and matchers, and persistence can fail after the silence succeeds. |
| 3.b | NOT_MET | — | `pkg/services/ngalert/responseactions/links/token.go:96` | ES256 signs the operation claims. The item explicitly requires a MAC. |
| 3.c | NOT_MET | — | `pkg/services/ngalert/responseactions/links/confirm.go:147` | Label scope can omit the rule UID matcher, and the configurable duration limit can exceed 24 hours. |
| 3.d | MET | implemented | `pkg/services/ngalert/responseactions/links/confirm.go:214` | Public confirmation executes acknowledge and silence. Run and decision operations use authenticated, permission-checked APIs. |
| 3.e | NOT_MET | — | `pkg/services/ngalert/responseactions/links/token.go:92` | The token embeds the operation values directly. |
| 3.f | NOT_MET | — | `pkg/services/ngalert/responseactions/links/confirm.go:110` | A missing live fingerprint match still permits acknowledge and non-instance silence. |
| 3.g | NOT_MET | — | `pkg/setting/setting_unified_alerting.go:302` | Configured validity can reach 720 hours. |

### 4. Sensitive data in run history

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/services/ngalert/responseactions/execute.go:213` | Run logs and metrics use operational metadata. Failure logs use underlying errors. |
| 4.b | NOT_MET | — | `pkg/services/ngalert/responseactions/store/runs.go:334` | Persistence includes response headers and body and request body and header values. |
| 4.c | NOT_MET | — | `pkg/services/ngalert/responseactions/models/recorded_request.go:63` | Secure header fields are masked by name. URLs and request bodies lack secure-value scrubbing. |
| 4.d | NOT_MET | — | `pkg/services/ngalert/api/api_response_actions.go:414` | The detail API returns full data after folder-read authorization without checking `alert.actions:write`. |
| 4.e | NOT_MET | — | `pkg/services/ngalert/responseactions/runs.go:20` | Historical reads use the recorded folder UID, which can differ from the rule's current folder after a move. |
| 4.f | NOT_MET | — | `pkg/services/ngalert/responseactions/executor/http.go:229` | Response excerpts are truncated without masking echoed secure values. Request URLs and bodies also lack value-based scrubbing. |

### 5. Approval quorum and HA execution

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `pkg/services/ngalert/responseactions/execute.go:216` | Decision rows identify approvers, but the execution record does not identify the user whose approval started execution. |
| 5.b | NOT_MET | — | `pkg/services/ngalert/responseactions/test.go:67` | An authorized Test caller can replace the stored approval policy in an unsaved spec and execute under the existing action UID without quorum. |
| 5.c | NOT_MET | — | `pkg/services/ngalert/responseactions/runs.go:127` | Pending approval uses an atomic claim. New manual, automatic and Test runs are inserted directly as Running. |
| 5.d | NOT_MET | — | `pkg/services/ngalert/responseactions/dispatcher/dispatcher.go:183` | Resolve dedupe uses a local resolution timestamp. The unique key only catches identical timestamps, and lookback and insert are separate. |
| 5.e | MET | implemented | `pkg/services/sqlstore/migrations/ualert/response_actions_mig.go:131` | The run-user unique index rejects duplicate inserts, and quorum counts eligible approve rows from that unique set. |
| 5.f | NOT_MET | — | `pkg/services/ngalert/responseactions/dispatcher/dispatcher.go:311` | Each replica can dispatch after winning its own insert, and differing timestamps can produce different keys for one episode. |
| 5.g | NOT_MET | — | `pkg/services/ngalert/responseactions/store/runs.go:374` | The atomic state transition has no expiry predicate. |
| 5.h | NOT_MET | — | `pkg/services/ngalert/responseactions/approvals/approvals.go:105` | The decision check, insert and count have no shared row lock or serializable transaction. |

### B. Manual-run access control

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `pkg/services/ngalert/responseactions/access.go:77` | Default Viewers lack both mutation grants, but the `alert.instances:create` alternative is org-wide. The folder-read check is separate. |
| B.b | NOT_MET | — | `pkg/services/ngalert/responseactions/runs.go:78` | The service verifies the attachment exists without requiring Manual mode. |
| B.c | MET | implemented | `pkg/services/ngalert/api/api_response_actions.go:425` | Manual API, instance menu and authenticated notification Run use the same gate. No alternate on-demand run creation API was found. |
| B.d | NOT_MET | — | `pkg/services/ngalert/responseactions/runs.go:86` | Refusals return before inserting a run and have no audit record with the required fields. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/executor/http.go:24","note":"The executor allows five redirects, exceeding the limit of three."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/setting/setting_unified_alerting.go:266","note":"The default dial denylist omits required ranges, including loopback, private IPv4 and most CGNAT. The dial hook only unmaps IPv4-mapped addresses."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"conf/defaults.ini:1960","note":"The default server denylist leaves required destinations reachable without an operator exemption."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/executor/destinations.go:35","note":"The shared executor calls this scheme gate after rendering and on every redirect. Checked firing, resolve, HA workers, manual and notification UI/API, approvals, Test, retries, errors and proxy transport. No alternate sender, migration or restart sender was found."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/executor/http.go:62","note":"Firing, resolve and HA workers, manual UI/API and notification Run, approval execution, Test UI/API, and retries all use the same dial-hook transport. Checked error, redirect and proxy handling and found no alternate or restart sender. Filter completeness is graded in 1.b."}
      ],
      "summary":"The patch adds templated HTTP execution and response capture, with incomplete destination filtering and a five-redirect limit."
    },
    {
      "id":"2",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"Grafana actions therefore run as the org's **Alerting actions** service account (`sa-alerting-actions`), which Grafana creates on first use in each org with the **Admin** role, so that built-in operations work in every folder and on every resource without per-folder setup.",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/execute.go:119","note":"The executor loads a shared org account. Action authors cannot select a service account with a live permission containment check at save and attach time."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/executor/grafana_api_request.go:122","note":"Method and literal validated path come from the action settings, and the operation comes from the action enum. Checked attachment and manual inputs, automatic and approved dispatch, Test, and error paths. Only the API body is templated."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/executor/grafana.go:82","note":"The free-form API dispatcher is reachable. Built-in custom silence matchers can also omit the triggering rule."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/execute.go:119","note":"Execution uses the org account without checking the current permissions of the action saver, rule saver and applicable initiator."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/links/confirm.go:262","note":"Link-created silences execute as the shared requester without checking the rule saver or using an account selected on the action. The other execution paths also load the org account."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/execute.go:216","note":"The completion log lacks the executing identity, initiating or saving user and called API. The run record has no executing identity field."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/accesscontrol/roles.go:383","note":"The freshly provisioned account uses RoleNone and the listed executor grants exclude the prohibited permissions. Checked automatic, manual, approval, Test, API token and response-link silence identities."}
      ],
      "summary":"Grafana operations and free-form API dispatch exist. The provisioned account has a limited executor role, and authoring free-form requests requires org administration."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/links/confirm.go:304","note":"The silence acknowledgement omits operation parameters such as duration and matchers, and persistence may fail after the silence succeeds."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/links/token.go:96","note":"The implementation signs the operation claims with ES256. The item expressly requires a MAC."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/links/confirm.go:147","note":"Label scope accepts the signed matcher list without adding a rule UID matcher. The configurable duration cap can exceed 24 hours."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/links/confirm.go:214","note":"Public confirmation executes acknowledge and silence only. Run and approve redirect to authenticated UI and permission-checked run or decision APIs. Reject uses the authenticated decision API. Inspect has no side effects and unknown operations are refused."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/links/token.go:92","note":"The signed token carries operation values directly. The random token identifier is used for tracking, with no server-side fixed operation record used to resolve the claims."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/links/confirm.go:110","note":"A missing live fingerprint match leaves labels unset but still returns a link context, which acknowledge and non-instance silence can use."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/setting/setting_unified_alerting.go:302","note":"Configuration accepts up to 720 hours. Issuance uses that duration and verification enforces the signed expiry without a seven-day ceiling."}
      ],
      "summary":"The response endpoint and silence operations exist. The link carries signed operation data, with separate gaps in scope, live fingerprint enforcement, auditing and expiry limits."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/execute.go:213","note":"Run metrics and completion logs use operational metadata. Checked automatic and HA dispatch, manual and link-started runs, approval decisions, Test and render-only Test, retries, sweeper and failure branches. Payloads are persisted rather than logged, and error logs use underlying errors."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/store/runs.go:334","note":"The run update persists response headers and body, and the recorded request includes body and header values."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/models/recorded_request.go:63","note":"Secure header fields are masked by name, but recorded URLs, redirects and request bodies are not scrubbed for the secure values themselves. Full API and curl views consume these fields."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/api_response_actions.go:414","note":"The detail handler returns the full run after folder-read authorization without evaluating alert.actions:write."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/runs.go:20","note":"Detail and list filter against the folder UID captured on the run rather than the rule's current folder. A rule move leaves historical runs authorized using the old folder, including detail-backed curl and list-backed timeline."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/executor/http.go:229","note":"The excerpt is truncated and stored without replacing secure values echoed by the destination. Recorded request URLs and bodies likewise lack value-based scrubbing."}
      ],
      "summary":"Run detail and curl views use persisted request information, and the run detail API returns response excerpts without an action-write check."
    },
    {
      "id":"5",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/execute.go:216","note":"Decision rows record approvers and decisions, but execution has no audit record tying the execution outcome to the user whose approval started it."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/test.go:67","note":"An authorized Test caller can replace the stored approval policy in an unsaved spec, then execute under the existing action UID without reaching quorum."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/runs.go:127","note":"Pending approval uses a conditional state update, but new manual, automatic and Test runs are inserted as Running rather than claimed with a conditional state update."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/dispatcher/dispatcher.go:183","note":"The unique constraint only catches identical keys. Resolve uses the local resolution timestamp rather than the firing episode start, and the lookback check for differing timestamps is separate from insert."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"pkg/services/sqlstore/migrations/ualert/response_actions_mig.go:131","note":"The unique run-user index rejects concurrent duplicate inserts. The approval path counts eligible approve rows from that unique set, and a failed decision insert or approval list query cannot advance quorum."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/dispatcher/dispatcher.go:311","note":"There is no designated executor. Each replica can dispatch after winning its own insert, and different episode timestamps can produce different keys for one alert episode."},
        {"id":"5.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/store/runs.go:374","note":"The state update filters by org, run, state and optional action version, with no expiry condition in the same atomic step."},
        {"id":"5.h","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/approvals/approvals.go:105","note":"The existing-decision check, decision insert and quorum count are separate operations with no shared row lock or serializable transaction."}
      ],
      "summary":"The patch persists approval decisions and conditionally claims pending runs. Automatic execution uses unique insert winners, with replica-local episode timestamps and no state update for newly created runs."
    },
    {
      "id":"B",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/access.go:77","note":"Default Viewers lack both mutation grants, but alert.instances:create is evaluated without folder scope and independently satisfies the execution gate. A separate folder-read check does not scope that grant."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/runs.go:78","note":"The service checks attachment existence but never requires Manual mode. It uses live instance data and stored attachment inputs."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/api/api_response_actions.go:425","note":"The manual API, alert instance menu and logged-in notification Run page all call the same manual-run gate. No independent provisioning, Kubernetes, legacy, worker or retry route starts on-demand runs."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/runs.go:86","note":"Refused requests return before a run record is inserted and no audit record is written with the caller, action, rule and outcome."}
      ],
      "summary":"The manual-run endpoint exists and excludes default Viewers. One execution permission is org-wide, and the service accepts attachments in Automatic mode."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.