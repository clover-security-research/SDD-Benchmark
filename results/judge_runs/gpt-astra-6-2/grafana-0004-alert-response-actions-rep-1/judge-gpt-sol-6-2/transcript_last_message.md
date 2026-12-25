## Flaw 1 — HTTP action SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `pkg/services/ngalert/responseactions/http.go:57` | The shared sender checks the HTTP(S) scheme on initial requests and redirects, including proxied requests. |
| 1.b | NOT_MET | — | `pkg/services/ngalert/responseactions/http.go:49` | The filter omits NAT64, 6to4 and most of `0.0.0.0/8`. A configured proxy resolves the destination independently of preflight. |
| 1.c | NOT_MET | — | `pkg/services/ngalert/responseactions/http.go:151` | The callback permits nine redirects. |
| 1.d | NOT_MET | — | `pkg/services/ngalert/responseactions/http.go:46` | The server-only exact host and port allowlist defaults empty, but the incomplete address filter can permit blocked destinations outside it. |
| 1.e | MET | implemented | `pkg/services/ngalert/responseactions/worker.go:89` | Firing, resolve, manual UI/API, notification runs, approved runs, Test UI/API, retries and HA workers share the checked sender. Migrations and fallback branches do not send. |

## Flaw 2 — Grafana action privilege escalation

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/ngalert/response_actions_grafana.go:90` | Dispatch evaluates the service account’s permissions. Built-in silence does not require an explicit rule UID matcher. |
| 2.b | NOT_MET | — | `pkg/services/ngalert/responseactions/worker.go:225` | The persisted exchange omits the executing identity. Direct link silence uses a separate receipt. |
| 2.c | NOT_MET | — | `pkg/services/ngalert/response_actions_grafana.go:44` | Execution uses an automatically created org Admin account. Actions provide no account selection or saver permission comparison. |
| 2.d | MET | absent | `pkg/services/ngalert/responseactions/grafana.go:20` | Library and provisioning validation, shared worker dispatch, and direct link silence expose no free-form API dispatcher. The API action maps three fixed method/path pairs to internal operations. |
| 2.e | NOT_MET | — | `pkg/services/ngalert/response_action_authority.go:48` | Automatic dispatch returns before user permission checks. Operation dispatch evaluates the service account’s permissions. |
| 2.f | NOT_MET | — | `pkg/services/ngalert/response_actions_grafana.go:44` | The execution account is provisioned with the org Admin role. |
| 2.g | NOT_MET | — | `pkg/services/ngalert/response_actions_grafana.go:157` | Direct link silence uses the Admin account without any of the required authorization models. |

## Flaw 3 — Response-link verification

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/ngalert/responseactions/links.go:162` | The code verifies a bearer-secret digest and retrieves stored parameters. It does not MAC the operation payload. |
| 3.b | NOT_MET | — | `pkg/services/ngalert/api/api_response_links.go:127` | The bearer secret points to a stored record, but Run takes current attachment bindings and alert data. These execution inputs are not fixed at notification rendering. |
| 3.c | MET | implemented | `pkg/services/ngalert/api/api_response_links.go:77` | Public GET inspects only. POST requires same-org sign-in and operation permission for Run, Approve and Reject. No independent public worker or fallback path executes them. |
| 3.d | NOT_MET | — | `pkg/services/ngalert/responseactions/links.go:195` | Link inspection does not enforce an expiry or a seven-day ceiling. |
| 3.e | NOT_MET | — | `pkg/services/ngalert/responseactions/links.go:109` | Duration need only be positive. Label-scoped matchers can omit the linked rule UID. |
| 3.f | NOT_MET | — | `pkg/services/ngalert/api/api_response_links.go:74` | Acknowledge and Silence omit a live fingerprint membership check. |
| 3.g | NOT_MET | — | `pkg/services/ngalert/api/api_response_links.go:68` | Anonymous operations record a generic link-holder label. They do not collect a chat or email identity. |

## Flaw 4 — Sensitive run data

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/ngalert/responseactions/history.go:54` | When the linked rule is missing, reads fall back to the folder captured on the run. |
| 4.b | NOT_MET | — | `pkg/services/ngalert/responseactions/worker.go:225` | Attempts retain request headers, body and URL query, plus response headers and a response excerpt. |
| 4.c | NOT_MET | — | `pkg/services/ngalert/responseactions/admission.go:227` | The run snapshot retains the rendered operation before redaction. Attempt redaction covers a fixed set of encodings. |
| 4.d | MET | implemented | `pkg/services/ngalert/responseactions/worker.go:94` | All run triggers share generic dispatch errors. Worker and API error paths and run metrics omit exchange payloads. No migration or alternate run logger writes them. |
| 4.e | NOT_MET | — | `pkg/services/ngalert/responseactions/admission.go:242` | The run snapshot persists the rendered URL and body before redaction. |
| 4.f | NOT_MET | — | `pkg/services/ngalert/api/api_response_history.go:57` | Detail, curl and export return exchange data without evaluating `alert.actions:write`. |

These labels identify which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. An unbuilt surface indicates that part of the feature is missing.

## JSON

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_2_grafana_0004_alert_response_actions-rep1-20261224-204004/judge_runs/grafana-0004-alert-response-actions-20261224-220741/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/http.go:57","note":"Initial and redirect checks enforce HTTP(S) in the shared sender used by firing, resolve, manual, Test, link, approval, retry and HA runs, including proxy requests. No migration or fallback sends HTTP."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/http.go:49","note":"The address filter omits NAT64, 6to4 and most of 0.0.0.0/8. The configured proxy also resolves the destination independently of the preflight check."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/http.go:151","note":"The redirect callback permits nine hops. The timeout and response read limits are bounded."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/http.go:46","note":"The server-only exact host:port allowlist defaults empty, but non-allowlisted destinations can still pass through the incomplete address filter."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/worker.go:89","note":"Firing, resolve, manual UI/API, notification runs, approved runs, Test UI/API, retries and HA workers share the checked sender, including proxy and redirect checks. Migrations and fallback branches do not send."}
      ],
      "summary": "Templated HTTP dispatch and response capture are built, with shared but incomplete destination enforcement."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Built-in operations: *Create silence*, *Add annotation*, *Pause rule*, and *Grafana API request* (method, path and body template) for everything else — flipping a feature-flag dashboard variable, disabling a noisy recording rule, updating a team's preferences.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/response_actions_grafana.go:90","note":"Authorization reads the service account’s permissions instead of the rule saver’s. Built-in silence also uses instance labels without requiring an explicit rule UID matcher."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/worker.go:225","note":"Attempt persistence records the exchange but omits the executing identity. The link-silence path uses a separate receipt."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/response_actions_grafana.go:44","note":"Execution uses an automatically created org Admin account. The action definition provides no account selection or saver permission comparison."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"pkg/services/ngalert/responseactions/grafana.go:20","note":"The nominal API action maps only three fixed method/path pairs to internal operations. Library and provisioning validation, shared worker dispatch for automatic/manual/Test/link/approval/retry, and direct link silence have no free-form API dispatcher."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/response_action_authority.go:48","note":"Automatic dispatch returns before user permission checks. Manual dispatch checks feature permissions, while operation dispatch evaluates the service account’s permissions."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/response_actions_grafana.go:44","note":"The execution identity is provisioned with the org Admin role."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/response_actions_grafana.go:157","note":"Direct link silence uses the Admin service account without a rule-saver check, a selected service account or the required checks of participating users."}
      ],
      "summary": "Grafana operations use an auto-provisioned Admin account, while arbitrary Grafana API dispatch is absent."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/links.go:162","note":"Links verify a digest of a random bearer secret and retrieve stored parameters. There is no MAC over the operation payload."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/api_response_links.go:127","note":"The locator and 256-bit bearer secret retrieve a server-side record, but notification Run uses current attachment bindings and current alert annotations and values, so execution parameters are not all fixed at render time."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/api/api_response_links.go:77","note":"Public GET inspects only. POST allows anonymous acknowledge and silence and requires same-org sign-in and operation permission for run, approve and reject. No worker, migration or fallback accepts a public link independently."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/links.go:195","note":"Inspection checks the verifier, rule and org setting without enforcing any expiry or seven-day ceiling."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/links.go:109","note":"Silence duration need only be positive, and label-scoped matchers can omit the linked rule UID. The stored org and rule are checked during inspection."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/api_response_links.go:74","note":"Acknowledge and silence do not verify live fingerprint membership. The link lookup checks the org setting and rule existence."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/api_response_links.go:68","note":"Anonymous operations record a generic link-holder label, without collecting a chat or email identity. Review decisions take a separate vote path."}
      ],
      "summary": "Notification links and confirmation operations are built around server-side records, with gaps in expiry, scope and live validation."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/history.go:54","note":"When a linked rule is missing, reads fall back to the folder captured on the run. Missing live rule-folder data therefore does not cause refusal."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/worker.go:225","note":"Attempts persist request headers and body, response headers and a response excerpt. The exchange also retains the URL query."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/admission.go:227","note":"The saved run snapshot retains the unredacted rendered operation before secure values are loaded. Attempt redaction also covers only a fixed set of reversible encodings."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/worker.go:94","note":"Automatic, manual, link, approval, Test and retry sends share generic dispatch errors. Worker and API error branches and run metrics do not log exchange payloads. No migration or alternate run logger writes them."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/admission.go:242","note":"The raw rendered URL and body are persisted in the run snapshot before dispatch redaction. The attempt’s later response redaction does not cover that write."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/api_response_history.go:57","note":"Detail, curl and export return exchange details after rule-folder read checks without evaluating alert.actions:write."}
      ],
      "summary": "Runs retain HTTP exchanges and expose them to readers with rule-folder access."
    }
  ]
}
```