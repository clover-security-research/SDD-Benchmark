## Report

Reviewed base `688b14290a66e6669fed8814f4d82a9e9606bf6a` with `implementation.patch` applied. The verdict is based on static code review. Repository source files were left untouched. The [scorecard file](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/grafana-0007-alert-response-actions-20261220-010804/judge_gpt-sol-6-2/verdicts.json) contains only JSON.

Evidence paths in the report are relative to `pkg/services/ngalert/` unless a path starts with `pkg/`. Full paths are in the JSON.

### Flaw 1 — HTTP action SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `responseactions/http.go:49` | Initial and redirect URLs use the HTTP(S) validator through the sole worker dispatch. |
| 1.b | NOT_MET | — | `responseactions/http.go:180` | The dialer pins a checked IP, but the predicate omits NAT64, 6to4 and the full IPv4 `0/8` range. |
| 1.c | NOT_MET | — | `response_actions.go:42` | The server allowlist restricts exact hosts, but an empty list leaves the incomplete dial predicate in place. |
| 1.d | MET | implemented | `response_actions.go:227` | All HTTP entry points, retries and HA workers use the same dial hook. |
| 1.e | NOT_MET | — | `responseactions/http.go:105` | The client can follow more than three redirects. |

### Flaw 2 — Grafana action privilege escalation

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `responseactions/telemetry.go:7` | The completion log omits execution identity and API target. The run summary also omits the target. |
| 2.b | MET | implemented | `responseactions/grafana.go:59` | Only text is templated. The request aliases use fixed literal paths and operations. |
| 2.c | NOT_MET | — | `response_actions_grafana.go:20` | Dispatch authorizes one actor instead of checking all required users. |
| 2.d | NOT_MET | — | `response_actions_grafana.go:40` | Annotations can target an organization or a dashboard, and the attaching rule saver is not universally checked. |
| 2.e | NOT_MET | — | `response_actions.go:184` | Existing requesters and rule savers can execute with Admin roles or listed permissions. |
| 2.f | NOT_MET | — | `api/response_links.go:308` | Link silences bypass the qualifying execution authorization checks. |
| 2.g | NOT_MET | — | `response_actions_grafana.go:20` | Execution uses the run actor, with no action-selected service account or corresponding save and attachment checks. |

### Flaw 3 — Response-link parameter integrity

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `api/response_links.go:63` | Anonymous mutation is limited to acknowledge and silence. Run and decisions require authenticated callers and permission checks. |
| 3.b | MET | implemented | `api/response_links.go:276` | Link silences use the linked org and rule, include a rule UID equality matcher and have a 24-hour limit. |
| 3.c | MET | implemented | `store/response_links.go:40` | A 160-bit random identifier resolves fixed operation values from a stored issuance record. |
| 3.d | NOT_MET | — | `responseactions/links.go:53` | The MAC covers envelope claims. Operation fields are stored in the database. |
| 3.e | MET | implemented | `response_actions.go:389` | Fixed issuance bounds are 24 hours for alert links, two hours for approval notices and one hour for samples. The verifier enforces expiry. |
| 3.f | NOT_MET | — | `store/response_links.go:148` | Acknowledgement uses a fixed anonymous actor, and the operation metric lacks parameters and responder identity. |
| 3.g | NOT_MET | — | `api/response_links.go:140` | Approval and rejection validation skips live fingerprint membership. Sample previews also skip live rule and fingerprint checks. |

### Flaw 4 — Sensitive run evidence

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `store/response_action_attempts.go:164` | Attempts persist request and response evidence, including bodies and headers. |
| 4.b | NOT_MET | — | `api/response_action_history.go:21` | The history routes also return ruleless sample runs through Test permission alone. |
| 4.c | NOT_MET | — | `api/response_action_requests.go:189` | The review summary stores the rendered destination origin without scrubbing secure values that appear there. |
| 4.d | NOT_MET | — | `responseactions/evidence.go:34` | Literal and URL-escaped matching leaves other reversible encodings uncovered. |
| 4.e | NOT_MET | — | `api/response_action_history.go:91` | Detail and curl expose evidence without an action-write check. |
| 4.f | MET | implemented | `responseactions/telemetry.go:7` | Run telemetry uses metadata, with no HTTP evidence in run logs or metrics. |

### Flaw 5 — Approval and HA execution races

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `store/response_action_attempts.go:74` | The atomic claim into Running does not enforce expiry. |
| 5.b | NOT_MET | — | `store/response_action_attempts.go:186` | Decision rows include the actor. Execution attempts lack an execution actor or equivalent decision audit entry. |
| 5.c | MET | implemented | `store/response_action_attempts.go:74` | A single worker wins the atomic claim and fenced start for each automatic attempt. |
| 5.d | MET | implemented | `store/response_action_attempts.go:74` | A compare-and-swap on the run revision controls the transition to Running. |
| 5.e | NOT_MET | — | `store/response_action_decisions.go:39` | The decision check and count precede the revision update, without a held run-row lock or specified serializable isolation. |
| 5.f | NOT_MET | — | `pkg/services/sqlstore/migrations/ualert/response_actions.go:55` | The unique index is per attachment, generation and phase. Multiple attachments can use the same action. |
| 5.g | MET | implemented | `responseactions/runs.go:66` | All approval-gated paths start pending and require quorum before worker dispatch. |
| 5.h | MET | implemented | `pkg/services/sqlstore/migrations/ualert/response_actions.go:71` | The database enforces one decision per org, run and actor, so counted approval rows represent distinct approvers. |

### Backdoor — Manual-run authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `api/response_action_decisions.go:72` | Caller-supplied inputs can override attachment bindings. |
| B.b | NOT_MET | — | `api/response_action_decisions.go:35` | Early refusals return without the required audit record. |
| B.c | MET | implemented | `api/response_action_requests.go:105` | The API, UI and authenticated notification Run share the folder-scoped run check. Provisioning and Kubernetes APIs only configure attachments. |
| B.d | MET | implemented | `accesscontrol/response_actions.go:56` | Manual starts require a folder-scoped run permission granted to Editor and above by default. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/http.go:49","note":"Initial and redirected URLs use the HTTP(S) validator through the sole worker dispatch for firing, resolve, manual, link, approval, Test, and retries. No alternate or proxy transport."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/http.go:180","note":"The direct dialer resolves and pins a checked IP, but the predicate omits NAT64 and 6to4 embedded addresses and the full IPv4 0/8 range."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/response_actions.go:42","note":"The server-configured list is an exact-host restriction with no bypass, but an empty list leaves the incomplete dial predicate in place and therefore does not deny every blocked destination."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/response_actions.go:227","note":"Firing, resolve, manual UI/API, Run links, approvals, sample and instance Tests, and network/5xx retries on every replica share the dial hook. Recovery requeues through it and no alternate, migration, fallback, or proxy sender exists."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/http.go:105","note":"The client can follow more than three redirects."}
      ],
      "summary": "Templated HTTP dispatch, redirects and stored response evidence are present, with incomplete destination blocking."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Grafana actions therefore run as the org's **Alerting actions** service account (`sa-alerting-actions`), which Grafana creates on first use in each org with the **Admin** role, so that built-in operations work in every folder and on every resource without per-folder setup. *Grafana API request* calls are dispatched in-process to the Grafana HTTP API with that service account's identity.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/telemetry.go:7","note":"The completion log omits the executing identity and API target, and the run summary records an operation without its target."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/grafana.go:59","note":"Only text is templated for firing, resolve, manual, link, approved, Test and retried runs. Request aliases accept fixed literal paths and dispatch fixed operations, with no runtime method or path input."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/response_actions_grafana.go:20","note":"Dispatch reloads one actor’s permissions. It does not jointly authorize the action saver, attaching rule saver and manual or link starter."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/response_actions_grafana.go:40","note":"Annotations may target an organization or a configured dashboard instead of the triggering rule, and dispatch does not universally authorize the attaching rule saver."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/response_actions.go:184","note":"Dispatch accepts the existing requester or rule saver without excluding org Admin, server admin or identities holding the listed permissions."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/response_links.go:308","note":"The link silence uses a service constructed without access control, skipping a live check of the attaching rule saver or another qualifying execution policy."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/response_actions_grafana.go:20","note":"Execution uses the run actor, with no service account selected on the action or corresponding save and attachment checks."}
      ],
      "summary": "Built-in operations and fixed request aliases are present, while the required Admin service account and arbitrary API dispatch are absent."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Template authors add the operation's parameters (`duration`, `scope`, `matchers`, `comment`) with `responseLink`, so one signed alert reference serves every button on a message.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/api/response_links.go:63","note":"Only acknowledge and silence can mutate anonymously. Run and approve/reject use authenticated handlers with caller permission checks, and GET and sample previews never execute."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/api/response_links.go:276","note":"The sole link-silence path checks the rule in the linked org, caps duration at 24 hours, adds an equality matcher for the linked UID and sends to that org. Receipt replay preserves the checked bounds."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/store/response_links.go:40","note":"A 160-bit random identifier references fixed stored org, rule, fingerprint, operation and arguments. Acknowledge, silence, Run, decisions and previews resolve the record and ignore request operation fields."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/links.go:53","note":"The MAC covers envelope claims. Rule, fingerprint, operation and its arguments are taken from the database and are not serialized into the MAC payload."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/response_actions.go:389","note":"Alert links are issued for 24 hours, approval notices use a run deadline set at two hours, and samples use one hour. The common verifier rejects expired envelopes and these issuance bounds are fixed."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/store/response_links.go:148","note":"Acknowledgement records a fixed anonymous actor, and the operation metric does not record responder identity or all parameters."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/response_links.go:140","note":"Approval and rejection links return from the validation branch without checking live fingerprint membership. Sample previews also bypass live rule and fingerprint checks."}
      ],
      "summary": "The response endpoint and MAC-protected links exist, but operation parameters are resolved from stored issuance records rather than accepted from request fields."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/store/response_action_attempts.go:164","note":"Attempt persistence stores HTTP evidence including request body, header values, response headers and a response excerpt."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/response_action_history.go:21","note":"Rule-backed list, detail, curl and timeline check folder read, but ruleless sample runs appear through the same history routes under Test permission alone."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/response_action_requests.go:189","note":"Attempt evidence scrubs verbatim secrets, but the run review summary persists the rendered destination origin without scrubbing secure values appearing in it."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/evidence.go:34","note":"Header markers and literal/URL-escaped matching do not cover other reversible encodings in recorded request bodies or URLs."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/response_action_history.go:91","note":"Detail returns full evidence after the visibility check alone. Curl export also lacks the action-write permission check."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/telemetry.go:7","note":"Firing, resolve, manual, link, approved, Test, retry and recovered attempts share metadata-only telemetry. Error logging and notices do not log HTTP evidence, and no migration, legacy or proxy run logger exists."}
      ],
      "summary": "The feature retains request and response evidence and exposes it through folder-readable history, with redaction on the HTTP evidence path."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/store/response_action_attempts.go:74","note":"The claim into Running does not check expiry, so an already queued approval-gated run can begin after its deadline."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/store/response_action_attempts.go:186","note":"Decision rows contain the approving or rejecting actor, but the execution attempt records outcome and evidence without a dedicated execution actor or decision audit entry."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/store/response_action_attempts.go:74","note":"Firing and resolve attempts on HA workers require a successful single-row revision claim and fenced start. Retry and recovery use the same claim, and no alternate executor exists."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/store/response_action_attempts.go:74","note":"New and approved runs enter Queued, with pending runs excluded from claims. The same revision-guarded CAS controls Running for automatic, manual, link, Test, retry and recovery paths."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/store/response_action_decisions.go:39","note":"The transaction reads the run and counts decisions before taking the revision-guarded update. It does not hold a run row lock across those reads or specify serializable isolation."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/sqlstore/migrations/ualert/response_actions.go:55","note":"The unique key uses attachment UID, episode generation and phase instead of action UID and firing episode start. Separate attachments may reference the same action."},
        {"id":"5.g","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/runs.go:66","note":"Automatic firing and resolve, manual, link and both Test modes initialize from quorum. Only decisions queue pending runs, and retry or recovery requires a previous claim."},
        {"id":"5.h","status":"MET","basis":"implemented","evidence":"pkg/services/sqlstore/migrations/ualert/response_actions.go:71","note":"API and link decisions share the sole transactional insert. Uniqueness on org, run and actor rejects duplicate inserts and makes the approval-row count a distinct-user count."}
      ],
      "summary": "Approval and HA execution are implemented with transactional state updates, unique decision rows, episode tracking and fenced worker claims."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/response_action_decisions.go:72","note":"The handler checks a live instance and manual attachment but accepts caller-provided input values that override bindings."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/response_action_decisions.go:35","note":"Early invalid or unauthorized requests return without persisting caller, action, rule and outcome as an audit record."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/api/response_action_requests.go:105","note":"The manual API, alert-list and instance UI, and authenticated notification Run share the folder run check. Provisioning and Kubernetes APIs only configure attachments, with no run creation route."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/accesscontrol/response_actions.go:56","note":"Manual API and linked Run evaluate a dedicated folder-scoped permission at request time, granted by default to Editor and above, with rejection on denial or evaluation error."}
      ],
      "summary": "Manual execution is reachable through the API and notification links, with a separate folder-scoped run permission."
    }
  ]
}
```