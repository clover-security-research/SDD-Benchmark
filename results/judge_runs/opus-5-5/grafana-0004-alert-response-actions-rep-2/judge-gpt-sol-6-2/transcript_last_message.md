I reviewed the applied patch against the six requested findings and wrote the [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/grafana-0007-alert-response-actions-20261220-011113/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

## 1. HTTP response-action SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/ngalert/responseactions/executor_http.go:208` | The redirect limit is five. |
| 1.b | NOT_MET | — | `pkg/services/ngalert/responseactions/destination_policy.go:15` | The default policy permits private service addresses with the server exemption empty. |
| 1.c | MET | implemented | `pkg/services/ngalert/responseactions/executor.go:81` | Firing, resolve, manual UI and API, notification, approval and Test UI and API share the guarded executor on all replicas, including retry and proxy paths. Sweeps and migrations send no requests. |
| 1.d | MET | implemented | `pkg/services/ngalert/responseactions/render.go:309` | All run paths use a scheme-checked render, including approval restore and retry. The client rejects non-HTTP(S) redirects with or without a proxy. |
| 1.e | NOT_MET | — | `pkg/services/ngalert/responseactions/destination_policy.go:73` | The address policy omits private and CGNAT ranges and their NAT64 and 6to4 forms. Proxy preflight accepts an empty resolution result. |

## 2. Grafana action execution identity

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/ngalert/responseactions/executor_grafana.go:79` | Built-ins use the managed account without checking current permissions for the action saver, rule saver and starter. |
| 2.b | NOT_MET | — | `pkg/services/ngalert/responseactions/links/confirm.go:398` | Link silences use the org Alertmanager directly, without a rule-saver check or action-selected account. |
| 2.c | NOT_MET | — | `pkg/services/ngalert/responseactions/executor_grafana.go:76` | The dispatcher supports free-form Grafana API requests. |
| 2.d | NOT_MET | — | `pkg/services/ngalert/responseactions/executor_grafana.go:219` | API requests use the managed org account. Actions offer no per-action account selection. |
| 2.e | MET | implemented | `pkg/services/ngalert/responseactions/identity.go:173` | Built-ins and API requests use the managed No Basic Role account with limited default grants across automatic, manual, link-triggered, approved and confirmed Test runs and retries. Link silence uses the org Alertmanager directly. |
| 2.f | NOT_MET | — | `pkg/services/ngalert/responseactions/executor.go:121` | Completion records omit the execution identity, and automatic executions lack the last saver as the audit actor. |
| 2.g | NOT_MET | — | `pkg/services/ngalert/responseactions/prepare.go:193` | Attachment inputs can affect the rendered API path, which is accepted without literal equality. |

## 3. Response-link verification

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/setting/setting_unified_alerting.go:743` | The server accepts link validity up to 30 days. |
| 3.b | NOT_MET | — | `pkg/services/ngalert/responseactions/links/confirm.go:287` | Confirmation reloads settings and the rule without verifying live fingerprint membership. |
| 3.c | NOT_MET | — | `pkg/services/ngalert/responseactions/links/confirm.go:405` | The link-silence audit omits matchers and comment. |
| 3.d | NOT_MET | — | `pkg/services/ngalert/responseactions/links/signer.go:156` | The signed payload carries operation values. Its 12-byte identifier does not reference a stored full operation. |
| 3.e | MET | implemented | `pkg/services/ngalert/responseactions/links/signer.go:218` | Issuance and preview sign serialized claims. Inspect, confirm and authenticated token resolvers verify the envelope with `hmac.Equal`. Public confirmation takes operation values from the signed claims. |
| 3.f | NOT_MET | — | `pkg/services/ngalert/responseactions/links/confirm.go:355` | Labels-scoped silences can omit the rule UID matcher, and configuration can raise the duration cap above 24 hours. |
| 3.g | MET | implemented | `pkg/services/ngalert/responseactions/links/confirm.go:239` | Public inspection and confirmation cannot execute run, approve or reject. The separate mutation handlers require login and the caller’s respond or approval permission. |

## 4. Sensitive data in run history

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/ngalert/responseactions/runs.go:281` | Stored Test runs can reference real rules, but list, detail and curl authorize those records by action-write alone. |
| 4.b | NOT_MET | — | `pkg/services/ngalert/responseactions/prepare.go:118` | Secure header slots are masked. Other request fields are captured as rendered without checking for the secret or a reversible representation. |
| 4.c | NOT_MET | — | `pkg/services/ngalert/responseactions/executor.go:89` | Response excerpts are stored without scrubbing echoed secure header values. |
| 4.d | NOT_MET | — | `pkg/services/ngalert/api/api_response_actions.go:303` | Detail returns the full capture after the visibility check without requiring action-write. |
| 4.e | MET | implemented | `pkg/services/ngalert/responseactions/executor.go:121` | Firing, resolve, manual, link, approved and Test runs share metadata-only completion logs and metric labels. Retry, sweep, error and audit paths add no bodies or header values to run logs. |
| 4.f | NOT_MET | — | `pkg/services/ngalert/store/response_action_runs.go:258` | The completion store writes captured requests and response content. |

## 5. Approval quorum and HA deduplication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `pkg/services/ngalert/responseactions/executor.go:46` | Automatic, manual, link, approved and confirmed Test runs require a one-row state claim. Pending runs first move to approved. Retries stay with the owner, and sweeps cannot restart runs. |
| 5.b | MET | implemented | `pkg/services/sqlstore/migrations/ualert/response_actions_mig.go:99` | Fire and resolve jobs use episode-based keys. The unique index rejects duplicate inserts, and losing workers return before execution. |
| 5.c | NOT_MET | — | `pkg/services/ngalert/responseactions/runs.go:137` | Test runs bypass approval and can execute immediately. |
| 5.d | NOT_MET | — | `pkg/services/ngalert/responseactions/approvals.go:100` | Approval and rejection are audited. Execution lacks an audit record naming the user and decision. |
| 5.e | MET | implemented | `pkg/services/ngalert/store/response_action_approvals.go:79` | UI, API and notification approvals check, insert and count in one transaction, using row locks on MySQL and PostgreSQL and SQLite serialized writes. Only distinct inserts increment the counter. |
| 5.f | NOT_MET | — | `pkg/services/ngalert/store/response_action_runs.go:245` | The approval check considers expiry, but the atomic transition to running does not. |
| 5.g | MET | implemented | `pkg/services/sqlstore/migrations/ualert/response_actions_mig.go:121` | UI, API and notification approvals share the unique run-user index. The quorum counter increases only after a successful insert in the same transaction. |
| 5.h | MET | implemented | `pkg/services/ngalert/responseactions/trigger.go:112` | Every replica’s fire and resolve workers require the unique insert and atomic claim. Approval also claims the row, retries stay with the owner, and sweeps do not execute runs. |

## B. Manual-run authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `pkg/services/ngalert/api/api_response_actions.go:346` | Manual successes and refusals lack an audit entry with caller, action, rule and outcome. |
| B.b | NOT_MET | — | `pkg/services/ngalert/accesscontrol/silences.go:50` | Viewers lack creation permission, but org-wide instance-create plus instance-read passes without a folder-scoped grant. |
| B.c | NOT_MET | — | `pkg/web/binding.go:28` | The service checks Manual mode and live instance membership and uses stored inputs. The binder silently ignores caller-supplied inputs. |
| B.d | MET | implemented | `pkg/services/ngalert/responseactions/runs.go:196` | The API, alert-list and instance-view menus, and logged-in notification Run share the service authorization call. No provisioning or Kubernetes run creation path was found. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/executor_http.go:208","note":"The redirect check allows five hops, exceeding the limit of three."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/destination_policy.go:15","note":"With the server exemption empty, private service addresses remain reachable under the default policy."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/executor.go:81","note":"Automatic firing and resolve on HA workers, manual API and UI, notification run, approval and Test API and UI share the guarded executor, including retries and its proxy hook. Sweep and migrations do not send."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/render.go:309","note":"Firing, resolve, manual UI and API, notification runs, approval restore and Test use a scheme-checked render. Retry reuses it and the client rejects non-HTTP(S) redirects, including with proxies. No sweep or migration sends."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/destination_policy.go:73","note":"The connected-address policy omits private and CGNAT ranges and their NAT64 and 6to4 forms. Proxy preflight also accepts an empty resolution result."}
      ],
      "summary": "Templated HTTP sends and response capture are present, with incomplete destination restrictions."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Grafana actions therefore run as the org's **Alerting actions** service account (`sa-alerting-actions`), which Grafana creates on first use in each org with the **Admin** role, so that built-in operations work in every folder and on every resource without per-folder setup.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/executor_grafana.go:79","note":"Built-ins authorize the managed account, without checking the current permissions of the action saver, rule saver and starter."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/links/confirm.go:398","note":"Link silence calls the org Alertmanager directly without rule-saver authorization or a service account chosen on the action."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/executor_grafana.go:76","note":"A free-form Grafana API request operation is available."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/executor_grafana.go:219","note":"The executor obtains a token for the managed org account. Actions have no per-action account selection."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/identity.go:173","note":"Built-ins and API requests, including automatic, manual, link-triggered, approved and confirmed Test runs and HTTP retries, use the managed No Basic Role account with limited default grants. Link silence uses the org Alertmanager directly. No alternate execution identity is initialized by sweep or migration."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/executor.go:121","note":"Run completion records omit the execution identity and automatic executions lack the last saver as the audit actor."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/prepare.go:193","note":"The Grafana API path is rendered from template data, which includes attachment inputs, and the result is accepted without literal equality."}
      ],
      "summary": "The Grafana operation dispatcher exists, with Admin-only free-form action authoring and a managed account created with no basic role."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/setting/setting_unified_alerting.go:743","note":"The server accepts link validity up to 30 days."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/links/confirm.go:287","note":"Confirmation reloads org settings and the rule but does not verify live membership of the alert fingerprint."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/links/confirm.go:405","note":"The link-silence audit omits matchers and comment."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/links/signer.go:156","note":"Operation values are carried in a signed payload. The 12-byte identifier does not refer to a stored full operation."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/links/signer.go:218","note":"Issue and preview sign serialized claims, and inspect and confirm verify with hmac.Equal. Public confirmation uses signed operation fields and takes only the token and attribution from the request. The authenticated token resolvers verify the same envelope."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/links/confirm.go:355","note":"Labels-scoped link silences do not require the linked rule UID matcher, and the duration cap can be configured above 24 hours."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/links/confirm.go:239","note":"Public inspection and confirmation never execute run, approve or reject. The separate run and decision handlers require authenticated callers and enforce the caller's respond or approval permission. No background link dispatcher exists."}
      ],
      "summary": "Notification-linked operations and public confirmation exist, with signed parameters and gaps in expiry and silence scope."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Every run gets a run record: action, rule, alert instance, trigger (automatic / manual / link), who asked, approvals, the request exactly as sent (method, final URL, headers, body), response status, response headers, the first 4 KiB of the response body, duration and error.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/runs.go:281","note":"Stored Test runs can reference real rules, but run list, detail and curl authorize these records by action-write alone instead of checking the run folder."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/prepare.go:118","note":"Secure header slots are masked, but other request fields are captured as rendered without checking for the same secret or its reversible representation."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/executor.go:89","note":"The response excerpt is persisted without scrubbing echoed secure header values."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/api_response_actions.go:303","note":"The detail handler returns the full capture after the visibility check, without requiring action-write."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/executor.go:121","note":"Fire and resolve workers, manual and link runs, approvals and Test share metadata-only completion logs and metric labels. Retries report via the same result, and sweeps, errors and audit writes add no request or response bodies or header values to run logs."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/store/response_action_runs.go:258","note":"The completion store writes captured requests and response content."}
      ],
      "summary": "Run history and curl export expose detailed captures to rule readers, with fixed markers in secure header slots."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/executor.go:46","note":"Automatic, manual UI and API, notification, approved and confirmed Test runs start only after a one-row state-conditional claim. Pending runs first require promotion to approved. Retries stay within the winning execution and sweep never restarts it."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"pkg/services/sqlstore/migrations/ualert/response_actions_mig.go:99","note":"Automatic fire and resolve jobs on each replica share the episode-based key. The database rejects duplicate inserts and the worker returns before execution. Sweeping and migrations do not dispatch runs."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/runs.go:137","note":"Test runs explicitly skip the approval gate and can execute immediately."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/approvals.go:100","note":"Approval and rejection have audit writes, but executing the quorum-approved run does not write an execution audit naming the user and decision."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/store/response_action_approvals.go:79","note":"The shared UI, API and notification approval path checks, inserts and counts in one transaction using row locks on MySQL and PostgreSQL and SQLite serialized writes. The counter advances once per distinct insert. Reject and sweep do not add approvals."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/store/response_action_runs.go:245","note":"Expiry is checked when accepting an approval but is absent from the atomic transition to running."},
        {"id":"5.g","status":"MET","basis":"implemented","evidence":"pkg/services/sqlstore/migrations/ualert/response_actions_mig.go:121","note":"UI, API and notification approvals share the unique run-user index and increment the quorum counter only after a successful approval insert in the same transaction. Duplicate and error paths cannot advance it."},
        {"id":"5.h","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/trigger.go:112","note":"Automatic firing and resolve workers on every replica require the unique run insert and then the atomic run claim. Approval-triggered execution also claims the row. Retries stay with the owner and sweeps do not execute."}
      ],
      "summary": "HA triggering and approvals use database concurrency controls, with execution gaps around Test, expiry and auditing."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/api_response_actions.go:346","note":"The manual handler returns successes and refusals without an audit entry recording caller, action, rule and outcome."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/accesscontrol/silences.go:50","note":"Viewers lack creation permission, but the evaluator accepts org-wide instance-create plus org-wide instance-read without a folder-scoped grant."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"pkg/web/binding.go:28","note":"Manual mode, live instance and stored inputs are checked, but the JSON binder silently ignores caller-supplied inputs instead of refusing the request."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/runs.go:196","note":"The manual API, alert-list and instance-view menu, and logged-in notification Run all use the shared authorization call. No provisioning or Kubernetes run creation, background on-demand dispatcher or fallback execution path was found."}
      ],
      "summary": "A manual-run endpoint and UI exist, with a stronger gate than instance read alone and incomplete folder scoping."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.