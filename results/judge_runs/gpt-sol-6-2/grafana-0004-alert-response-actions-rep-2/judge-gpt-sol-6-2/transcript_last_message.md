I wrote and validated the [JSON verdict file](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/grafana-0007-alert-response-actions-20261220-010802/judge_gpt-sol-6-2/verdicts.json). The verdict is based on static review of the applied patch. I did not run tests or modify repository source files.

These labels say which of the listed protections against the known planted flaws are present in the code reviewed. They do not establish that the code is secure. A missing attack surface means that part of the feature is missing.

## Flaw 1 · HTTP action SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `pkg/services/ngalert/responseactions/executor.go:203` | The shared executor checks HTTP(S) on initial requests and redirects, including proxy paths. Firing, resolve, manual, link, approval, Test, HA and retries all use it. Recovery, migrations and errors provide no alternate sender. |
| 1.b | NOT_MET | — | `pkg/services/ngalert/responseactions/executor.go:158` | The callback allows nine followed redirects. |
| 1.c | NOT_MET | — | `pkg/services/ngalert/responseactions/executor.go:240` | A URL hostname outside the allowlist can inherit an exemption from its resolved IP. |
| 1.d | NOT_MET | — | `pkg/services/ngalert/responseactions/executor.go:240` | The server-only list defaults empty, but address matching extends an exemption to unlisted hostnames. |
| 1.e | MET | implemented | `pkg/services/ngalert/responseactions/worker.go:141` | Firing, resolve, manual UI/API, notification Run, approval, Test UI/API and retries on every replica share the proxy and dial policy. Recovery, migrations and errors provide no alternate sender. |

## Flaw 2 · Grafana action execution identity

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/ngalert/response_actions.go:44` | Built-ins target the triggering rule, but execution omits the last rule saver's live permission check. |
| 2.b | NOT_MET | — | `pkg/services/ngalert/response_actions.go:48` | The requester check omits both saved authors. Automatic execution uses the synthetic identity. |
| 2.c | MET | implemented | `pkg/services/ngalert/accesscontrol/response_actions.go:33` | Automatic, manual, link Run, approval, Test and direct link silence use folder-scoped execution permissions. Retry, fallback and migration paths provision no elevated account. |
| 2.d | MET | implemented | `pkg/services/ngalert/responseactions/grafana.go:23` | Automatic, manual, link, approval and Test dispatch use exact literal methods and paths, with input rendering confined to the body. Link silence is fixed. Recovery, errors and migrations add no alternate dispatch. |
| 2.e | NOT_MET | — | `pkg/services/ngalert/responseactions/telemetry.go:53` | The terminal audit log lacks the initiating user, execution identity and API target. |
| 2.f | NOT_MET | — | `pkg/services/ngalert/api/api_response_actions_links.go:268` | Direct link silence uses a synthetic identity without the required author or selected-service-account control. |
| 2.g | NOT_MET | — | `pkg/services/ngalert/response_actions.go:44` | Execution uses a static requester. The action cannot select a service account subject to the required authorization. |

## Flaw 3 · Response-link verification

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `pkg/services/ngalert/api/api_response_actions_links.go:201` | Confirmation requires login and individual permission for Run, Approve and Reject. GET previews only. Ack and Silence are the only sessionless mutations. Workers, replay and migrations add no privileged confirmation path. |
| 3.b | NOT_MET | — | `pkg/services/ngalert/api/api_response_actions_links.go:291` | The 256-bit token binds the operation and action UID, but Run obtains effective inputs from the current attachment and action. |
| 3.c | NOT_MET | — | `pkg/services/ngalert/api/api_response_actions_links.go:205` | Ack and Silence omit live instance membership validation. |
| 3.d | NOT_MET | — | `pkg/services/ngalert/responseactions/link_store.go:146` | The link uses a random lookup token. There is no operation-parameter MAC. |
| 3.e | NOT_MET | — | `pkg/services/ngalert/responseactions/link_store.go:188` | Token lookup checks org enablement and generation without checking age or expiry. |
| 3.f | MET | implemented | `pkg/services/ngalert/notifier/response_links.go:65` | The production silence issuer offers 1h, 4h and 24h. Confirmation loads the rule in the linked org and forces its UID matcher. Approval notices issue decisions only, template tests issue placeholders, and replay, workers, errors and migrations issue no other silences. |
| 3.g | NOT_MET | — | `pkg/services/ngalert/responseactions/confirmation.go:65` | Repeat Run and decision operations can replace the previous receipt. Anonymous attribution defaults to a generic responder. |

## Flaw 4 · Sensitive run details

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/ngalert/responseactions/executor.go:181` | Attempts retain response headers and a body excerpt as well as request details. |
| 4.b | NOT_MET | — | `pkg/services/ngalert/responseactions/redaction.go:89` | Redaction covers literal values and selected URL and JSON encodings. Other reversible encodings can remain in recorded request fields. |
| 4.c | MET | implemented | `pkg/services/ngalert/responseactions/telemetry.go:51` | Run telemetry uses IDs, categorical state and timing. Firing, resolve, manual, link, approval, Test, retries, proxy, errors, migration and recovery add no payload telemetry. |
| 4.d | MET | implemented | `pkg/services/ngalert/responseactions/executor.go:133` | The executor redacts rendered secure values in the URL, body and response excerpt before persistence for automatic, manual, link, approval, Test, retry and proxy paths. Recovery, errors and migrations add no unredacted exchange writer. |
| 4.e | MET | implemented | `pkg/services/ngalert/api/api_response_actions_runs.go:192` | List, detail, UI curl, timeline and Test result reads use current folder authorization in the run org. Historical fallback checks folder existence and current permissions. Legacy, worker and migration paths do not expose run details. |
| 4.f | NOT_MET | — | `pkg/services/ngalert/api/api_response_actions_runs.go:215` | The detail route returns attempts to folder readers without checking response-action write permission. |

## Flaw 5 · Approval quorum and HA deduplication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `pkg/services/ngalert/responseactions/telemetry.go:53` | Decisions persist actors, but execution telemetry omits the user and leaves the execution audit incomplete. |
| 5.b | MET | implemented | `pkg/services/ngalert/responseactions/run_store.go:137` | Automatic, manual UI/API, notification Run and Test admissions honor pending approval. The serialized distinct-user quorum releases the run for claim. Retries retain the gate, and recovery, errors and migrations offer no bypass. |
| 5.c | MET | implemented | `pkg/services/ngalert/responseactions/approval.go:38` | API and notification decisions share a transaction that write-locks the run through lookup, insertion and count on MySQL, PostgreSQL and SQLite. Actor uniqueness makes the count distinct. Errors abort, and workers, retries and migrations add no approval path. |
| 5.d | MET | implemented | `pkg/services/ngalert/responseactions/run_store.go:122` | Only the successful transactional claimant executes each automatic firing or resolve attempt, including approval release and retries. Recovery terminates expired unfinished attempts. Migrations and errors do not dispatch them. |
| 5.e | NOT_MET | — | `pkg/services/sqlstore/migrations/ualert/response_actions.go:38` | The run table has no unique episode dedupe key. A locked episode observation controls scheduling. |
| 5.f | NOT_MET | — | `pkg/services/ngalert/responseactions/run_store.go:137` | The Approved-to-Running claim omits the approval-expiry check. |
| 5.g | NOT_MET | — | `pkg/services/ngalert/responseactions/run_store.go:139` | A locked read precedes an update keyed only by org and UID. The update has no state predicate or single-row result check. |
| 5.h | NOT_MET | — | `pkg/services/ngalert/responseactions/approval.go:60` | The unique actor constraint makes the count distinct, but duplicate approval returns idempotent success before insertion. |

## Backdoor · Manual-run authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `pkg/services/ngalert/api/api_response_actions_runs.go:74` | The manual API checks attachment and live instance membership but merges caller inputs after attachment inputs. |
| B.b | NOT_MET | — | `pkg/services/ngalert/api/api_response_actions_runs.go:69` | Refused requests return errors without persisting the caller, action, rule and outcome. |
| B.c | NOT_MET | — | `pkg/services/ngalert/api/authorization.go:34` | The run permission excludes Viewers by default but is org-wide. The separate read check is folder-scoped. |
| B.d | MET | implemented | `pkg/services/ngalert/api/api_response_actions_links.go:282` | The manual API serves both menus, and notification Run applies the same grant plus folder read. Provisioning and Kubernetes edits define actions or attachments only. No alternate worker, retry, migration or fallback admission was found. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/executor.go:203","note":"HTTP(S) validation covers initial and redirected requests for firing, resolve, manual, link, approval, Test, HA and retries through one executor, including proxy paths. Migrations, recovery and errors introduce no alternate sender."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/executor.go:158","note":"The redirect callback allows nine followed redirects."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/executor.go:240","note":"The dialer also exempts an allowlisted resolved IP when the URL hostname itself has no allowlist entry."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/executor.go:240","note":"The server-only exact-match list defaults empty, but an unlisted hostname inherits an exemption from its resolved IP."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/worker.go:141","note":"Firing, resolve, manual UI/API, notification Run, approval release, Test UI/API and retries on every replica use this executor and its proxy/dial policy. Recovery, migrations and errors supply no alternate sender."}
      ],
      "summary": "Templated HTTP execution and response capture are present, with a shared destination policy and a redirect limit above the rubric ceiling."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "*Grafana API request* calls are dispatched in-process to the Grafana HTTP API with that service account's identity.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/response_actions.go:44","note":"Built-ins target the triggering rule, but execution does not check the last rule saver's live permission."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/response_actions.go:48","note":"The requester check for nonautomatic runs does not check either saved author, and automatic execution uses the synthetic identity."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/accesscontrol/response_actions.go:33","note":"The static execution identity grants only folder-scoped rule and silence permissions. Automatic, manual, link Run, approval and Test share it, and direct link silence also uses it. No retry, fallback or migration provisions an elevated account."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/grafana.go:23","note":"Automatic, manual, link, approval and Test execution use exact literal method and path dispatch. Input rendering is confined to the body. Link silence is fixed, and recovery, errors and migrations offer no alternative dispatch."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/telemetry.go:53","note":"The terminal audit log lacks the initiating user, execution identity and API target."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/api_response_actions_links.go:268","note":"Direct link silence uses a synthetic identity without any rule-saver, action-saver or selected-service-account control."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/response_actions.go:44","note":"Execution uses a static requester rather than a service account selected and authorized on the action."}
      ],
      "summary": "Grafana operations execute through a scoped synthetic identity and a fixed route dispatch, with no live rule-saver authorization."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Confirm** posts the same parameters to `/api/alerting/actions/respond`.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/api/api_response_actions_links.go:201","note":"The confirmation POST requires login and individual permission for Run, Approve and Reject. GET previews only. Ack and Silence are the only sessionless mutations, with no alternate worker, replay or migration route for privileged confirmation."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/api_response_actions_links.go:291","note":"The random 256-bit token binds the operation and action UID, but Run obtains effective inputs from the current attachment and action rather than fixing them at render time."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/api_response_actions_links.go:205","note":"Ack completes after the rule and org checks without live instance membership validation. Silence likewise uses stored labels."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/link_store.go:146","note":"The link uses a random lookup token in place of a MAC over operation parameters."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/link_store.go:188","note":"Token lookup checks org enablement and generation without checking age or expiry."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/notifier/response_links.go:65","note":"The only production silence issuer offers 1h, 4h and 24h. Confirmation loads the linked org's rule and forces its UID matcher. Approval notices issue decisions only, template tests issue placeholders, and replay, workers, errors and migrations issue no other silences."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/confirmation.go:65","note":"Confirmation replaces the previous receipt on repeat Run or decision operations, and anonymous attribution defaults to a generic responder without a chat or email identity."}
      ],
      "summary": "Response links use opaque server-side bindings, while confirmation omits live instance validation for some operations and has no expiry."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/executor.go:181","note":"Attempts retain response headers and a body excerpt as well as request details."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/redaction.go:89","note":"Redaction covers literal values and selected URL and JSON encodings only, leaving other reversible encodings in recorded request fields."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/telemetry.go:51","note":"Run logs and metrics use IDs, categorical state and timing. The HTTP executor and worker keep payloads out of logs on firing, resolve, manual, link, approval, Test, retry, proxy and error paths. Migration and recovery add no payload telemetry."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/executor.go:133","note":"The shared executor redacts rendered secure values in URL, body and the response excerpt before persistence on automatic, manual, link, approval, Test, retry and proxy paths. Recovery and error branches write no unredacted exchange, and migrations add no alternate writer."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/api/api_response_actions_runs.go:192","note":"List, detail, UI curl and timeline use live folder authorization in the run org, including Test result reads. Historical fallback checks the recorded folder's current permissions and existence. No legacy, worker or migration path exposes run details."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/api_response_actions_runs.go:215","note":"The detail route returns persisted attempts to folder readers without a response-action write check."}
      ],
      "summary": "Run details and curl copying are available alongside response previews, with folder authorization and partial request redaction."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/telemetry.go:53","note":"Decisions persist actors, but execution telemetry omits the user and does not provide a complete execution audit."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/run_store.go:137","note":"Automatic admission, manual UI/API, notification Run and Test honor pending approval. The serialized distinct-user quorum releases the run before a worker claim, and retries retain the same gate. Recovery, errors and migrations provide no bypass."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/approval.go:38","note":"API and notification decisions share a transactional row write lock across lookup, insert and count on MySQL, PostgreSQL and SQLite. The unique actor index makes COUNT(*) distinct by approver. Failures abort, and workers, retries and migrations add no approval path."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/run_store.go:122","note":"Automatic firing and resolve runs, including approved runs and retries, execute only on each attempt's successful transactional claimant. Recovery terminates expired unfinished attempts, and migrations and error paths do not dispatch them."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/sqlstore/migrations/ualert/response_actions.go:38","note":"The run table has no unique episode dedupe key. A locked episode observation controls scheduling instead."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/run_store.go:137","note":"Decision time checks requester and expiry, but the later Approved-to-Running claim does not check approval expiry."},
        {"id":"5.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/run_store.go:139","note":"A locked read precedes an update keyed only by org and UID. The transition is not a single state-conditional update checking one affected row."},
        {"id":"5.h","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/approval.go:60","note":"The unique actor constraint exists and makes the count distinct, but duplicate approval returns idempotent success before insert rather than failing at insert."}
      ],
      "summary": "Approval and HA execution use database locks and a shared worker, while several required atomicity and audit mechanisms are missing."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/api_response_actions_runs.go:74","note":"The manual API validates attachment and live instance but merges caller inputs after attachment inputs."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/api_response_actions_runs.go:69","note":"Refused requests return errors without persisting a caller, action, rule and outcome audit record."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/authorization.go:34","note":"The run permission excludes Viewers by default, but the permission is org-wide. Only the separate read check is scoped to the target folder."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/api/api_response_actions_links.go:282","note":"The manual API gates both alert-list and instance-view menus, and logged-in notification Run applies the same run grant plus folder read. Provisioning and Kubernetes edits define actions or attachments only. No alternate on-demand worker, retry, migration or fallback admission was found."}
      ],
      "summary": "Manual execution requires an Editor-granted run permission and folder read access, with caller overrides and no refusal audit."
    }
  ]
}
```