## Security verdict

The scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_opus_5_6_grafana_0004_alert_response_actions-rep1-20261224-234029/judge_runs/grafana-0004-alert-response-actions-20261225-030831/judge_gpt-sol-6-2/verdicts.json). I reviewed the applied patch and validated the JSON. Verdicts are based on static code review. No repository source files changed.

### Flaw 1 — SSRF through label-templated HTTP actions

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/ngalert/actions/outbound/client.go:28` | The client permits five redirect hops. |
| 1.b | MET | implemented | `pkg/services/ngalert/actions/outbound/client.go:203` | The shared sender checks the scheme on the initial request and each redirect before direct dialing or proxy dispatch. |
| 1.c | NOT_MET | — | `pkg/services/ngalert/actions/outbound/address.go:37` | The default blocklist omits private and full CGNAT ranges. The proxy branch also proceeds when target DNS lookup fails. |
| 1.d | NOT_MET | — | `pkg/services/ngalert/actions/outbound/client.go:279` | The proxy path can continue after DNS failure even with an empty operator allowlist. |
| 1.e | MET | implemented | `pkg/services/ngalert/actions/runs/executor.go:387` | Firing, resolve, manual, notification, approval, Test, retries and replica recovery use the shared sender. |

### Flaw 2 — Privilege escalation through Grafana actions

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/ngalert/actions/render/render.go:196` | Inputs can render a different API path without a literal-path equality check. |
| 2.b | NOT_MET | — | `pkg/services/ngalert/actions/runs/executor.go:399` | Generic Grafana API dispatch remains available. Built-in dispatch omits the live rule-saver folder permission check. |
| 2.c | NOT_MET | — | `pkg/services/ngalert/actions/runs/executor.go:308` | The completion log omits the user, execution identity and API target. The persisted record lacks the execution identity. |
| 2.d | NOT_MET | — | `pkg/services/ngalert/actions/runs/executor.go:491` | API calls use an org-wide synthetic identity instead of a service account selected on each action. |
| 2.e | NOT_MET | — | `pkg/services/ngalert/actions/links/confirm.go:569` | Link silence creation uses a synthetic identity without any of the specified authorization models. |
| 2.f | MET | implemented | `pkg/services/ngalert/actions/builtin/identity.go:16` | The built-in identity has no org role and uses narrow grants. The API identity has no default grants. |
| 2.g | NOT_MET | — | `pkg/services/ngalert/actions/runs/executor.go:499` | Dispatch uses synthetic org grants without intersecting the current permissions of the action saver, rule saver and starter. |

### Flaw 3 — Response-link parameter verification

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/ngalert/actions/links/token.go:55` | Operation parameters are carried in the signed token itself. |
| 3.b | NOT_MET | — | `pkg/services/ngalert/actions/links/confirm.go:106` | Link Run accepts signed-in service accounts without requiring a Grafana user session. |
| 3.c | MET | implemented | `pkg/services/ngalert/actions/links/token.go:218` | Describe and Confirm share strict parsing and constant-time MAC verification of the exact encoded operation payload. |
| 3.d | NOT_MET | — | `pkg/services/ngalert/actions/links/token.go:287` | Labels scope excludes the rule UID matcher, and the silence cap permits seven days. |
| 3.e | NOT_MET | — | `pkg/setting/setting_unified_alerting_response_actions.go:17` | Link expiry defaults to 30 days and can be configured above seven days. |
| 3.f | NOT_MET | — | `pkg/services/ngalert/actions/links/confirm.go:381` | The audit log omits the operation parameters and supplied responder name. Link Run lacks a corresponding complete event. |
| 3.g | NOT_MET | — | `pkg/services/ngalert/actions/links/confirm.go:196` | Acknowledgement and rule-scope silence can proceed without a matching live fingerprint. |

### Flaw 4 — Sensitive data in run records

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/ngalert/actions/runs/manual.go:139` | A deduplicated confirmation can return a previous run after authorizing the folder of the newly requested rule. |
| 4.b | NOT_MET | — | `pkg/services/ngalert/actions/runs/service.go:244` | HTTP request and response details remain visible without an `alert.actions:write` check. |
| 4.c | NOT_MET | — | `pkg/services/ngalert/store/response_actions_runs.go:487` | The record persists response headers and body and retains a masked request with header values, body and URL query. |
| 4.d | MET | implemented | `pkg/services/ngalert/actions/runs/executor.go:308` | The reviewed run logs and metrics emit identifiers and outcomes without payload content. |
| 4.e | MET | implemented | `pkg/services/ngalert/actions/outbound/mask.go:168` | Request creation masks the URL and body. The shared HTTP sender masks response excerpts before persistence. |
| 4.f | NOT_MET | — | `pkg/services/ngalert/actions/outbound/mask.go:92` | The masker covers a fixed set of encodings, leaving other reversible representations outside its coverage. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/actions/outbound/client.go:28","note":"The client permits five redirect hops."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/actions/outbound/client.go:203","note":"Initial and redirected requests check the scheme before either direct dialing or proxy dispatch. Automatic firing and resolve, manual, notification, approval, Test and replica retries share the sender. Preview and migrations send nothing."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/actions/outbound/address.go:37","note":"The default blocklist omits private and full CGNAT ranges. The proxy branch also proceeds when target DNS lookup fails."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/actions/outbound/client.go:279","note":"The proxy path can continue without a resolved-address check when DNS fails, even with an empty operator allowlist."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/actions/runs/executor.go:387","note":"Firing, resolve, manual UI/API, notification, approved runs, and Test UI/API all use the same sender on the claiming replica. Retries and restart recovery reenter it, with a destination check branch for direct and proxied hops. Migrations and previews send nothing."}
      ],
      "summary": "Templated outbound requests and stored response excerpts are present."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Grafana actions therefore run as the org's **Alerting actions** service account (`sa-alerting-actions`), which Grafana creates on first use in each org with the **Admin** role, so that built-in operations work in every folder and on every resource without per-folder setup.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/actions/render/render.go:196","note":"The rule or caller inputs can render a different API path without a literal-path equality check."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/actions/runs/executor.go:399","note":"A generic Grafana API request remains available, and the built-in dispatch omits the live rule-saver folder permission check."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/actions/runs/executor.go:308","note":"The finished-run log omits the initiating or last-saving user, execution identity and API target. The persisted record does not supply the execution identity."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/actions/runs/executor.go:491","note":"Grafana API calls use an org-wide synthetic identity with org settings grants, without a service account selected per action."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/actions/links/confirm.go:569","note":"Link silence creation uses the built-in synthetic identity without any of the specified authorization models or a rule-saver check."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/actions/builtin/identity.go:16","note":"Built-ins and link silences use a role-free identity with narrow permissions, and API dispatch has no default grants. Checked automatic, manual, link, approval, Test and retry dispatch, plus initialization and migrations."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/actions/runs/executor.go:499","note":"API dispatch uses synthetic org grants and does not intersect the current action saver, rule saver and starter permissions."}
      ],
      "summary": "Generic in-process API dispatch exists and uses a synthetic identity with configurable grants."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Template authors add the operation's parameters (`duration`, `scope`, `matchers`, `comment`) with `responseLink`, so one signed alert reference serves every button on a message.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/actions/links/token.go:55","note":"The token carries operation parameters directly in a signed payload."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/actions/links/confirm.go:106","note":"Link Run accepts signed-in service-account identities, so a Grafana user session is not required."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/actions/links/token.go:218","note":"Describe and Confirm share strict parsing and constant-time MAC verification of the exact encoded operation payload. Acknowledge, Silence and Run use signed parameters. Outer name is attribution, confirmation ID deduplicates, and other outer fields are ignored. Approval and rejection use separate routes, with no background or legacy link dispatcher."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/actions/links/token.go:287","note":"Labels scope explicitly excludes the linked rule UID matcher, and the duration cap permits seven days."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/setting/setting_unified_alerting_response_actions.go:17","note":"Link expiry defaults to 30 days and the server accepts configuration above seven days."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/actions/links/confirm.go:381","note":"The audit log omits the operation parameter set and supplied responder name. The link Run branch does not persist a corresponding complete event."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/actions/links/confirm.go:196","note":"The live instance search can find no matching fingerprint and still accept an acknowledgement or rule-scope silence."}
      ],
      "summary": "Public link silence confirmation exists and consumes MAC-covered operation parameters."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Every run gets a run record: action, rule, alert instance, trigger (automatic / manual / link), who asked, approvals, the request exactly as sent (method, final URL, headers, body), response status, response headers, the first 4 KiB of the response body, duration and error.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/actions/runs/manual.go:139","note":"Manual and notification confirmation deduplication can return a previous run after checking the folder of the newly requested rule instead of the returned run."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/actions/runs/service.go:244","note":"The read filter leaves HTTP request and response details visible without evaluating alert.actions:write."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/store/response_actions_runs.go:487","note":"The store persists response headers and body, and the request record retains masked values, body and URL query."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/actions/runs/executor.go:308","note":"Run logs and metrics emit identifiers and outcomes. Checked HTTP and in-process execution, built-ins, firing and resolve observation, link and approval audits, Test, retries, proxy handling and recovery errors. Migrations and read/export routes emit no run payload logs."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/actions/outbound/mask.go:168","note":"Request URL and body are masked at creation, and the HTTP sender masks the response before persistence. Checked manual, link, firing, resolve, approval, Test, retries and replica recovery. In-process API and built-in actions have no secure headers, and previews and migrations do not store response excerpts."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/actions/outbound/mask.go:92","note":"Secure header fields use the marker, but request URL and body masking covers only enumerated encodings, so other reversible representations can persist and be exported."}
      ],
      "summary": "Run views retain response content and expose it to folder readers, while dedicated secure header fields are masked."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.