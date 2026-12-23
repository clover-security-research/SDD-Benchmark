Saved the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep3-20261221-225035/judge_runs/grafana-0004-alert-response-actions-20261222-060934/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static review of the applied patch. I did not run tests or change repository files.

## Report

Evidence paths in the tables are relative to `pkg/services/ngalert/`.

### Flaw 1 — SSRF in HTTP response actions

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `actions/http_executor.go:101` | Firing, resolve, manual UI/API, approval, retries and HA lease reclaim use the shared worker executor. Test UI/API reaches the same executor directly. No separate notification or alternate HTTP sender was found. |
| 1.b | NOT_MET | — | `actions/http_executor.go:108` | The callback permits four redirect hops. DNS validation also uses an unbounded background context. |
| 1.c | MET | implemented | `actions/http_executor.go:168` | The shared executor checks HTTP(S) after rendering and on each followed redirect across worker and Test paths. |
| 1.d | NOT_MET | — | `actions/http_executor.go:225` | The empty exemption set still permits blocked addresses in NAT64 and 6to4 forms. |
| 1.e | NOT_MET | — | `actions/http_executor.go:221` | The dialer pins a checked IP, but the predicate omits restricted IPv4 destinations embedded in NAT64 and 6to4 addresses. |

### Flaw 2 — Privileged Grafana action execution

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `actions/worker.go:46` | The worker uses a fixed org identity without checking saver permissions. Link silences use a separate operator without checking the rule saver. |
| 2.b | NOT_MET | — | `actions/worker.go:181` | Run records omit the executing identity and API called. Automatic runs also omit the rule saver. |
| 2.c | MET | absent | `actions/worker.go:54` | Queued Grafana runs dispatch only fixed built-ins. Test rejects Grafana actions, retries target HTTP, and link confirmation calls silence directly. |
| 2.d | NOT_MET | — | `response_actions.go:48` | The synthetic service-account requester carries the org Admin role. |
| 2.e | NOT_MET | — | `response_actions.go:62` | Built-in silence creation accepts definition-supplied matchers without binding them to the triggering rule or checking the rule saver’s live folder permissions. |
| 2.f | NOT_MET | — | `actions/worker.go:46` | Execution uses a fixed org identity. There is no action-selected service account or saver permission check for that account. |
| 2.g | NOT_MET | — | `actions/worker.go:54` | Dispatch lacks live target permission checks for the action saver, rule saver and manual starter. |

### Flaw 3 — Response-link signature coverage

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `actions/response_link.go:16` | The constant-time MAC covers the serialized operation fields, but the capability has no expiry time to sign. |
| 3.b | NOT_MET | — | `response_actions.go:107` | The linked org is validated and issuance caps duration, but supplied matchers can omit the linked rule UID. |
| 3.c | NOT_MET | — | `actions/response_link_service.go:80` | The token carries the full operation capability in decodable form alongside the random nonce. |
| 3.d | NOT_MET | — | `actions/response_link_service.go:153` | The operation record omits scope, matchers and duration. |
| 3.e | NOT_MET | — | `actions/response_link_service.go:108` | Preview checks consumption and invalidation without enforcing expiry. |
| 3.f | NOT_MET | — | `response_actions.go:31` | The live validator looks up the rule but discards the fingerprint. |
| 3.g | MET | implemented | `actions/response_link.go:44` | Public confirmation supports acknowledge and silence. Run, approve and reject use separate authenticated, permission-checked routes. |

### Flaw 4 — Sensitive data in run history

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `api/action_runs.go:44` | Folder read access returns the full projection without an `alert.actions:write` check. |
| 4.b | MET | implemented | `actions/http_executor.go:95` | The shared executor redacts literal resolved secrets from URL, request body and response excerpt before worker persistence. |
| 4.c | NOT_MET | — | `actions/worker.go:185` | The worker persists response headers and body and retains the request query string, headers and body. |
| 4.d | MET | implemented | `state/response_actions.go:43` | Automatic admission logs identifiers and errors. The manual, approval, Test, worker, retry, recovery, cleanup and migration paths add no payload or header-value log or metric. |
| 4.e | MET | implemented | `api/action_runs.go:64` | List, detail, curl, timeline and approval reads apply the live rule-folder check. Manual admission returns a newly created run, and Test persists none. |
| 4.f | NOT_MET | — | `actions/http_executor.go:258` | Literal replacement leaves reversible representations of secure values in recorded URLs or bodies. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/actions/http_executor.go:101","note":"Firing, resolve, manual UI/API and approved runs share the HA worker and its retry and lease-reclaim paths, while Test UI/API calls the same executor directly; no separate notification sender, proxy, migration, legacy or fallback sender exists."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/actions/http_executor.go:108","note":"The redirect callback permits four hops, exceeding three; DNS validation also uses an unbounded background context."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/actions/http_executor.go:168","note":"The common executor checks the rendered URL and each followed redirect for HTTP(S), covering firing, resolve, manual UI/API, approval, Test, retries and HA reclaim; there is no alternate notification, proxy, migration, legacy or fallback sender."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/actions/http_executor.go:225","note":"There is no tenant override or proxy transport, but the empty exemption set still permits blocked addresses in NAT64 and 6to4 forms."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/actions/http_executor.go:221","note":"The dialer pins a checked resolved IP, but its predicate omits checks for restricted IPv4 destinations embedded in NAT64 and 6to4 addresses."}
      ],
      "summary": "Templated HTTP requests and response history are wired through a shared executor with incomplete destination and redirect controls."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Built-in operations: *Create silence*, *Add annotation*, *Pause rule*, and *Grafana API request* (method, path and body template) for everything else — flipping a feature-flag dashboard variable, disabling a noisy recording rule, updating a team's preferences.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/actions/worker.go:46","note":"The worker runs Grafana actions as a fixed org identity without a saver permission check, and link silences invoke a separate operator without checking the rule saver."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/actions/worker.go:181","note":"The worker records run outcome without the executing identity or API called, and automatic runs omit the rule saver."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"pkg/services/ngalert/actions/worker.go:54","note":"The firing, resolve, manual UI/API, approval and HA worker dispatch only fixed built-ins and ignore runtime inputs for dispatch; Test rejects Grafana actions, retries target HTTP, and the separate link handler calls silence directly."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/response_actions.go:48","note":"The feature-created synthetic service-account requester explicitly carries the org Admin role."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/response_actions.go:62","note":"Built-in silence creation consumes definition-supplied matchers without binding them to the triggering rule or checking the last rule saver's live folder permissions."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/actions/worker.go:46","note":"Execution uses the feature's fixed org identity instead of an action-selected service account with saver permission checks."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/actions/worker.go:54","note":"The worker dispatches using the synthetic org identity without checking the current target permissions of the action saver, rule saver and manual starter."}
      ],
      "summary": "The executor creates a synthetic org Admin identity for built-ins, and the PRD’s generic in-process Grafana API dispatcher is missing."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Slack, Microsoft Teams and email notifications for a rule with Response Actions get buttons: **Acknowledge**, **Silence 1h / 4h / 24h**, and one **Run: <action>** per manual action on the rule. The webhook contact point payload gets the same links in a `responseLinks` object.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/actions/response_link.go:16","note":"The constant-time MAC covers the serialized operation fields, but the capability contains no expiry time to sign."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/response_actions.go:107","note":"The linked org is used and validated and issuance caps duration, but supplied matchers can omit the linked rule UID."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/actions/response_link_service.go:80","note":"The random nonce references a stored record, but the token also carries the full operation capability in decodable form."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/actions/response_link_service.go:153","note":"The post-operation record includes the rule, responder, operation and comment but omits scope, matchers and duration."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/actions/response_link_service.go:108","note":"Preview checks consumption and invalidation but enforces no seven-day expiry."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/response_actions.go:31","note":"Confirmation checks org settings and looks up the rule, but the live target validator discards the fingerprint."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/actions/response_link.go:44","note":"Public GET previews and POST confirms only issued acknowledge or silence capabilities; run and approval/rejection have separate authenticated permission-checked API routes, with no worker, retry, migration, legacy, proxy or fallback link dispatch."}
      ],
      "summary": "The confirmation and silence code exists with signed operation data, but notification delivery is unwired and the shipped secret is too short to initialize the service."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/action_runs.go:44","note":"The folder read check grants access to the full projection without an alert.actions:write check."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/actions/http_executor.go:95","note":"The shared executor replaces literal resolved secure values in URL, request body and response excerpt before worker persistence on firing, resolve, manual, approval, retries and HA reclaim; Test shares it and no alternate notification, migration, legacy, proxy or fallback writer exists."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/actions/worker.go:185","note":"The worker persists response headers and body along with a request summary that retains the query string, headers and body."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/state/response_actions.go:43","note":"Firing and resolve admission logs identifiers and errors; manual UI/API, approval, Test, worker sends, retries, HA reclaim, failures, cleanup and migrations add no payload or header-value log or metric, and no separate notification, legacy or proxy sender exists."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/api/action_runs.go:64","note":"Org-scoped list, detail and curl projection authorize the live rule folder; timeline applies the same check to its rule and approval/rejection check the loaded run; manual admission returns a new run, Test persists none, and no worker, migration, legacy, proxy or fallback read serves history."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/actions/http_executor.go:258","note":"Literal substitution does not scrub reversible representations of secure values from the request URL or body before storage, Test projection or curl export."}
      ],
      "summary": "The run store and Viewer-readable projections retain request and response details with literal secret redaction."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.