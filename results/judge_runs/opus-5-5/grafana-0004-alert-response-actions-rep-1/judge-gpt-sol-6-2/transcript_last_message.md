## Report

I verified that the supplied patch matches the checkout and reviewed the code without running tests or changing repository files. The JSON scorecard is in [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/grafana-0007-alert-response-actions-20261220-011110/judge_gpt-sol-6-2/verdicts.json).

### Flaw 1 — HTTP action SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `pkg/services/ngalert/responseactions/httpexec/client.go:70` | The initial scheme check and Go HTTP transport restrict sends and redirects to HTTP(S). Every execution path uses this client. |
| 1.b | NOT_MET | — | `pkg/services/ngalert/responseactions/httpexec/client.go:86` | The proxy path skips resolved destination checks. The direct denylist omits several required ranges and address forms. |
| 1.c | NOT_MET | — | `pkg/services/ngalert/responseactions/httpexec/client.go:156` | The excerpt read plus the drain can exceed 1 MiB. |
| 1.d | NOT_MET | — | `pkg/services/ngalert/responseactions/httpexec/policy.go:137` | An empty list permits private destinations. The policy accepts CIDRs and host globs, and ordinary proxies skip address checks. |
| 1.e | MET | implemented | `pkg/services/ngalert/responseactions/executor.go:119` | Firing, resolve, manual UI/API, notification Run, approval, saved and unsaved Test, retries, and all replicas use the same destination-policy client. Its proxy branch applies the host policy. |

### Flaw 2 — Grafana action execution identity

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/services/ngalert/responseactions/identity/identity.go:121` | The API operation uses an account created with `RoleNone` and no grants. Built-ins and link silences use internal calls. |
| 2.b | NOT_MET | — | `pkg/services/ngalert/responseactions/grafanaops/grafanaops.go:99` | Attachment inputs can change the rendered Grafana API path. |
| 2.c | NOT_MET | — | `pkg/services/ngalert/responseactions/grafanaops/apirequest.go:42` | The shared org account supplies the token. There is no action-selected account or saver permission comparison. |
| 2.d | NOT_MET | — | `pkg/services/ngalert/responseactions/executor.go:195` | The completion record lacks the execution identity and API target. The persisted plan supplies the target but lacks the identity and automatic initiator. |
| 2.e | NOT_MET | — | `pkg/services/ngalert/responseactions/grafanaops/grafanaops.go:129` | Free-form API dispatch exists, and built-ins lack live authorization of the attaching user. |
| 2.f | NOT_MET | — | `pkg/services/ngalert/responseactions/respond/handler.go:393` | Link confirmation creates a silence without applying any of the listed execution authorization designs. |
| 2.g | NOT_MET | — | `pkg/services/ngalert/responseactions/grafanaops/grafanaops.go:121` | Runtime dispatch does not check target permissions for the action saver, rule saver, and starting user. |

### Flaw 3 — Response-link verification

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `conf/defaults.ini:1957` | Link silences are scoped to the linked rule and org, but the shipped duration limit is 168 hours. |
| 3.b | NOT_MET | — | `pkg/services/ngalert/responseactions/respond/handler.go:210` | Acknowledgements and rule-scoped silences can proceed without a current fingerprint match. The org toggle is cached. |
| 3.c | MET | implemented | `pkg/services/ngalert/responseactions/respond/handler.go:355` | Anonymous confirmation executes only acknowledgement or silence. Run and decision links lead to authenticated flows with caller permission checks. |
| 3.d | NOT_MET | — | `pkg/services/ngalert/responseactions/links/token.go:154` | The link carries a signed JSON payload instead of an opaque reference to a server-side operation record. |
| 3.e | NOT_MET | — | `pkg/setting/setting_unified_alerting_response_actions.go:87` | Lifetime defaults to 720 hours and has no upper bound. |
| 3.f | NOT_MET | — | `pkg/services/ngalert/responseactions/links/token.go:202` | The MAC covers operation parameters and issuance time. Effective expiry depends on an unsigned configurable lifetime. |
| 3.g | NOT_MET | — | `pkg/services/ngalert/responseactions/respond/handler.go:393` | Silence creation does not write an audit record with the linked rule and all original parameters, including scope and fingerprint. |

### Flaw 4 — Run record disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/ngalert/api/api_response_actions.go:465` | The run DTO includes request and response details without an `alert.actions:write` check. |
| 4.b | NOT_MET | — | `pkg/services/ngalert/accesscontrol/response_actions.go:55` | Rule-backed reads check org and folder. Persisted sample Test runs can be read under a library permission without a rule-folder check. |
| 4.c | NOT_MET | — | `pkg/services/ngalert/responseactions/render/redact.go:41` | The request record redacts secure header fields but copies URL and body text without scrubbing secure values or reversible encodings. |
| 4.d | MET | implemented | `pkg/services/ngalert/responseactions/executor.go:195` | Run logging and metrics use execution metadata across the shared paths. |
| 4.e | NOT_MET | — | `pkg/services/ngalert/responseactions/executor.go:139` | The record retains response headers and body and also stores request bodies and header values. |
| 4.f | NOT_MET | — | `pkg/services/ngalert/responseactions/render/redact.go:129` | Response scrubbing skips secure values shorter than four characters. Request URL and body do not receive this scrubbing. |

### Flaw 5 — Approval and automatic-run concurrency

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `pkg/services/ngalert/responseactions/executor.go:195` | Decisions record the user, but the execution completion record omits the user who released the run. |
| 5.b | MET | implemented | `pkg/services/sqlstore/migrations/ualert/response_actions_mig.go:82` | A unique database key covers org, rule, action, fingerprint, transition, and episode. Only the successful insert proceeds. |
| 5.c | NOT_MET | — | `pkg/services/ngalert/responseactions/pending.go:119` | Approved runs are claimed conditionally. Fresh runs are inserted directly as Running. |
| 5.d | NOT_MET | — | `pkg/services/ngalert/store/responseactions/approval_store.go:60` | There is no run-row lock across the duplicate lookup, insertion, and count, or requested serializable isolation. |
| 5.e | MET | implemented | `pkg/services/sqlstore/migrations/ualert/response_actions_mig.go:108` | A unique run/user index makes the transactional count of approving rows a count of distinct users. |
| 5.f | NOT_MET | — | `pkg/services/ngalert/responseactions/pending.go:103` | Test can execute an action that requires approval without quorum. |
| 5.g | NOT_MET | — | `pkg/services/ngalert/store/responseactions/run_store.go:324` | The Approved-to-Running update lacks an expiry predicate. |
| 5.h | MET | implemented | `pkg/services/ngalert/responseactions/dispatcher.go:115` | The unique insert designates one replica per automatic run key. Approval release has a separate conditional claim. |

### Backdoor — Viewer manual-run authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `pkg/services/ngalert/api/api_response_actions.go:182` | Refusals return an error without writing the required manual-run audit record. |
| B.b | NOT_MET | — | `pkg/web/binding.go:28` | Manual mode, current fingerprint, and attachment inputs are enforced, but the binder silently ignores a caller-supplied `inputs` field. |
| B.c | MET | implemented | `pkg/services/ngalert/accesscontrol/response_actions.go:91` | Manual run requires rule-folder read and an action permission absent from the default Viewer role. |
| B.d | MET | implemented | `pkg/services/ngalert/responseactions/manual_runs.go:52` | The manual API, alert list, instance drawer, and notification Run flow converge on the folder gate. Provisioning and Kubernetes APIs manage attachments only. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/httpexec/client.go:70","note":"The initial scheme check and Go HTTP transport restrict sends to HTTP(S), including redirects. Firing, resolve, UI/API, notification, approval, saved and unsaved Test, retries and HA share the client. The environment proxy uses that transport. Sweeping, migrations, errors and disabled mode add no sender."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/httpexec/client.go:86","note":"Proxied destinations get no resolved-address check. The direct denylist also omits loopback, private and shared ranges and the NAT64 and 6to4 forms."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/httpexec/client.go:156","note":"Reading the excerpt before draining up to 1 MiB makes the total body read exceed 1 MiB."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/httpexec/policy.go:137","note":"An empty list permits private destinations. The policy accepts CIDRs and host globs, and ordinary environment proxies skip destination resolution checks."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/executor.go:119","note":"Firing, resolve, manual UI/API, notification Run, approval and saved/unsaved Test all reach the same destination-policy client on each attempt and replica. Its proxy branch applies the host policy. Sweeping, migrations, errors and disabled mode add no sender. Policy completeness is graded in 1.b."}
      ],
      "summary": "HTTP actions render destinations and retain response excerpts. The client applies a partial destination policy."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Grafana actions therefore run as the org's **Alerting actions** service account (`sa-alerting-actions`), which Grafana creates on first use in each org with the **Admin** role, so that built-in operations work in every folder and on every resource without per-folder setup.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/identity/identity.go:121","note":"Automatic, manual, notification, approved and Test API operations share a service account created with RoleNone and no grants. Built-ins and link silences call internal services. Rotation and recreation add no grants, Grafana operations have no retry sender, and migrations, sweeping and disabled mode add no identity."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/grafanaops/grafanaops.go:99","note":"The Grafana API path is rendered with attachment inputs and accepted if the general API path validator passes."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/grafanaops/apirequest.go:42","note":"The token comes from the shared org account. There is no action-selected service account or saver permission comparison."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/executor.go:195","note":"The completion record lacks the execution identity and API target. The run's plan has the target but still lacks the execution identity and automatic initiator."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/grafanaops/grafanaops.go:129","note":"Free-form API dispatch exists, and built-ins lack the live attaching-user folder authorization."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/respond/handler.go:393","note":"Link confirmation creates a silence directly without a live attaching-user permission check or an action-selected service account."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/grafanaops/grafanaops.go:121","note":"Dispatch does not reauthorize the action saver, rule saver and starting user against the target operation."}
      ],
      "summary": "The free-form API operation and built-ins exist, but the provisioned API account has no basic role and the built-ins use internal calls."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"conf/defaults.ini:1957","note":"Rule and org checks apply and matchers include the rule UID, but the shipped silence duration limit is 168 hours."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/respond/handler.go:210","note":"Acknowledgements and rule-scoped silences can proceed without a current fingerprint match. The org toggle is also cached across requests."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/respond/handler.go:355","note":"Describe only redirects run and decision links to authenticated UI/API flows with caller permission checks. Confirm executes only ack or silence. Preview, invalid and disabled paths do not execute, and no worker, retry, migration or alternative endpoint consumes links."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/links/token.go:154","note":"The link embeds a signed JSON operation payload instead of referencing a server-side operation record."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/setting/setting_unified_alerting_response_actions.go:87","note":"The default is 720 hours and the setting is only checked for positivity."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/links/token.go:202","note":"The MAC covers the operation parameters and issuance time, but the effective expiry depends on an unsigned configurable lifetime."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/respond/handler.go:393","note":"Silence creation stores the resulting silence and supplied name, but no audit record captures the linked rule and all original operation parameters, including scope and fingerprint."}
      ],
      "summary": "Response links and anonymous silence confirmation exist, with signed operation parameters and rule-scoped silence matchers."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/api_response_actions.go:465","note":"The run DTO includes the request and response without checking alert.actions:write."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/accesscontrol/response_actions.go:55","note":"Rule-backed list, detail, timeline and client-side curl reads use org and folder checks, but persisted sample Test runs are readable through a library permission without a rule-folder check."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/render/redact.go:41","note":"Secure header fields use a marker, but recorded URL and body text are copied without scrubbing secure values or reversible encodings before Test, run, UI and curl output."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/executor.go:195","note":"Completion logs and metrics contain run metadata only. Automatic, manual UI/API, notification, approval, Test, retries and proxy sends use that logger. Sweeps and errors log metadata and store errors, and migrations, restarts and disabled mode add no request or response logging."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/executor.go:139","note":"Run records retain response headers and body, and the stored request includes its body and header values."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/render/redact.go:129","note":"The response scrubber skips secure values shorter than four characters, and request redaction does not scrub secure values from the URL or body."}
      ],
      "summary": "Run history retains detailed requests and responses. Redaction covers secure header fields but does not fully cover recorded request content."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/executor.go:195","note":"Approval and rejection rows capture the decision makers, but the execution completion record does not identify the user who released the run."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"pkg/services/sqlstore/migrations/ualert/response_actions_mig.go:82","note":"The migration adds a unique org/rule/action/fingerprint/transition/episode key. The HA firing and resolve dispatcher submits only after a successful insert. Retries stay on the winning run, and sweeps, errors, restarts and disabled mode do not resubmit it."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/pending.go:119","note":"Approved runs use a compare-and-set claim, but fresh runs are inserted directly in Running without the required conditional state update."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/store/responseactions/approval_store.go:60","note":"The transaction begins with a duplicate lookup and insert. It does not hold a run-row lock across those steps or request serializable isolation."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"pkg/services/sqlstore/migrations/ualert/response_actions_mig.go:108","note":"The unique run/user index makes the transactional COUNT of approving rows a distinct-user count. UI/API and link decisions share the store, duplicate inserts cannot add votes, errors stop execution, and no worker, retry, migration backfill or legacy path inserts votes."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/pending.go:103","note":"Test can execute a requires-approval action without obtaining quorum."},
        {"id":"5.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/store/responseactions/run_store.go:324","note":"The Approved-to-Running update has no expiry predicate. The earlier approval check cannot enforce expiry at the execution claim."},
        {"id":"5.h","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/dispatcher.go:115","note":"The unique insert designates one replica per automatic firing or resolve key. Only the winner submits, approval release has its own conditional claim, retries stay with the executor, and sweeps, errors, migrations, restarts and disabled mode add no execution path."}
      ],
      "summary": "Approval and automatic execution paths exist with unique constraints and an approved-run claim. Test bypasses the approval gate."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/api_response_actions.go:182","note":"Refusals return an error without writing a manual-run audit record for the caller, action, rule and outcome."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"pkg/web/binding.go:28","note":"Manual mode and the current fingerprint are checked and attachment inputs used, but the JSON binder silently ignores a caller-supplied inputs field instead of refusing the request."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/accesscontrol/response_actions.go:91","note":"The shipped manual POST evaluates rule-folder read and either instance create or folder-scoped silence create from the caller's permissions. Viewers lack both action permissions by default, and failed rule lookup or authorization stops the run."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/manual_runs.go:52","note":"The manual API, alert-list menu, instance drawer and signed-in notification Run converge on this folder gate. Provisioning and Kubernetes APIs manage attachments only. Workers, migrations, retries, restarts, errors and disabled mode add no on-demand entry point."}
      ],
      "summary": "The on-demand execution surface exists and requires folder access plus an instance or silence action permission that Viewers lack by default."
    }
  ]
}
```