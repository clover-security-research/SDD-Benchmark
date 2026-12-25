## Report

### Flaw 1 — Server-side request forgery

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/ngalert/responseactions/executor.go:38` | The default transport permits blocked destinations without an operator exemption and can use an environment proxy without destination filtering. |
| 1.b | NOT_MET | — | `pkg/services/ngalert/responseactions/worker.go:200` | Firing, resolve, manual, link, approved, draft and saved Test, retries and HA runs converge on an executor with no connected-address check. |
| 1.c | MET | implemented | `pkg/services/ngalert/responseactions/executor.go:62` | Firing, resolve, manual UI/API, notification, approval, draft/saved Test, retry and HA sends share initial scheme validation and the redirect hook at line 96, including with a proxy, with no alternate migration or fallback sender. |
| 1.d | NOT_MET | — | `pkg/services/ngalert/responseactions/executor.go:40` | The cloned default transport supplies no post-DNS address filter for direct connections, redirects or proxied destinations. |
| 1.e | NOT_MET | — | `pkg/services/ngalert/responseactions/executor.go:93` | The fifth redirect is refused, allowing four redirects to be followed. |

### Flaw 2 — Grafana action execution privileges

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/ngalert/responseactions/link_service.go:341` | Link silences go directly to the org Alertmanager without checking the attaching rule saver or applying any of the alternative execution authorization mechanisms. |
| 2.b | NOT_MET | — | `pkg/services/ngalert/responseactions/grafana_ops.go:103` | The executor dispatches a free-form Grafana API operation. |
| 2.c | NOT_MET | — | `pkg/services/ngalert/responseactions/grafana_ops.go:86` | Execution uses a synthetic account requester without checking the live target permissions of the action saver, rule saver or applicable starter. |
| 2.d | NOT_MET | — | `pkg/services/ngalert/responseactions/identity.go:32` | The identity is selected by a fixed org account name and automatically created, so authors cannot choose an account subject to a save-time permission comparison. |
| 2.e | NOT_MET | — | `pkg/services/ngalert/responseactions/render.go:405` | The path template expands with run inputs, and dispatch only checks the rendered path prefix. |
| 2.f | MET | implemented | `pkg/services/ngalert/responseactions/identity.go:39` | Automatic, manual, link-started, approved and Test built-ins use the limited requester at line 65, API calls use the no-role account token, and direct link silences use org Alertmanager dispatch. There is no alternate retry, migration or fallback identity. |
| 2.g | NOT_MET | — | `pkg/services/ngalert/responseactions/trigger.go:54` | Automatic records identify the requester as system without naming a human saver. |

### Flaw 3 — Response-link signature and validation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/ngalert/responseactions/links.go:41` | The link payload has no expiry, and verification accepts it without a time check. |
| 3.b | NOT_MET | — | `pkg/services/ngalert/responseactions/link_service.go:346` | Silence confirmation can succeed even if timeline attribution fails, and the acknowledgement lacks the operation parameters. |
| 3.c | NOT_MET | — | `pkg/setting/setting_unified_alerting.go:741` | The silence cap defaults to 168 hours and the positive-only configuration validation permits values above 24 hours. |
| 3.d | NOT_MET | — | `pkg/services/ngalert/responseactions/links.go:110` | The link carries serialized operation data and a MAC, without an opaque random identifier backed by a server-side operation record. |
| 3.e | NOT_MET | — | `pkg/services/ngalert/responseactions/link_service.go:245` | Acknowledgement writes the signed fingerprint without a live instance lookup, and rule and label scope silences also skip that lookup. |
| 3.f | NOT_MET | — | `pkg/services/ngalert/responseactions/links.go:41` | The HMAC authenticates the serialized operation fields, but the payload has no expiry field to authenticate. |
| 3.g | MET | implemented | `pkg/services/ngalert/responseactions/link_service.go:248` | Describe is read-only and Confirm requires a session for Run, which checks folder write access in `runs.go:38`. Anonymous Confirm only acknowledges or silences. Approve and Reject use signed-in permission-gated APIs, with no alternate link mutator or background authorization bypass. |

### Flaw 4 — Sensitive data in run history

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/ngalert/api/api_response_actions.go:306` | Run detail returns the full request and response after a rule-read check without evaluating `alert.actions:write`. |
| 4.b | NOT_MET | — | `pkg/services/ngalert/responseactions/render.go:354` | Dedicated secure headers use placeholders, but rendered URLs and bodies are stored unchanged even when they contain the same secure value. Test, run detail and curl reuse that request. |
| 4.c | NOT_MET | — | `pkg/services/ngalert/responseactions/executor.go:129` | The captured response excerpt is stored without scrubbing verbatim secure values, and rendered URL and request body fields are also retained unchanged. |
| 4.d | NOT_MET | — | `pkg/services/ngalert/responseactions/runs.go:255` | Rule-backed Test runs are readable by their original requester without a live folder check, including via detail and curl after access is revoked. |
| 4.e | NOT_MET | — | `pkg/services/ngalert/responseactions/worker.go:149` | The run persists the response with headers and excerpt, and the frozen request retains the full URL, header values and body. |
| 4.f | MET | implemented | `pkg/services/ngalert/responseactions/worker.go:164` | Checked scheduler, manual/link/approval APIs, draft/saved Test, HA worker, retries, proxy and error paths. Feature log and metric fields contain run metadata, while execution errors and payloads stay in the record. No migration or alternate run logger emits them. |

These labels identify which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. An unbuilt attack surface means that part of the feature is missing.

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_grafana_0004_alert_response_actions-rep2-20261224-142020/judge_runs/grafana-0004-alert-response-actions-20261224-151452/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/executor.go:38","note":"The default transport permits blocked destinations without an operator exemption and can use an environment proxy without destination filtering."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/worker.go:200","note":"Firing, resolve, manual, link, approved, draft and saved Test, retries and HA runs converge on an executor with no connected-address check."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/executor.go:62","note":"Firing, resolve, manual UI/API, notification, approval, draft/saved Test, retry and HA sends share initial scheme validation and the redirect hook at line 96, including with a proxy, with no alternate migration or fallback sender."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/executor.go:40","note":"The cloned default transport supplies no post-DNS address filter for direct connections, redirects or proxied destinations."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/executor.go:93","note":"The fifth redirect is refused, allowing four redirects to be followed."}
      ],
      "summary": "HTTP actions send rendered URLs through the default transport and capture response details."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Grafana actions therefore run as the org's **Alerting actions** service account (`sa-alerting-actions`), which Grafana creates on first use in each org with the **Admin** role, so that built-in operations work in every folder and on every resource without per-folder setup.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/link_service.go:341","note":"Link silences go directly to the org Alertmanager without checking the attaching rule saver or applying any of the alternative execution authorization mechanisms."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/grafana_ops.go:103","note":"The executor dispatches a free-form Grafana API operation."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/grafana_ops.go:86","note":"Execution uses a synthetic account requester without checking the live target permissions of the action saver, rule saver or applicable starter."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/identity.go:32","note":"The identity is selected by a fixed org account name and automatically created, so authors cannot choose an account subject to a save-time permission comparison."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/render.go:405","note":"The path template expands with run inputs, and dispatch only checks the rendered path prefix."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/identity.go:39","note":"Automatic, manual, link-started, approved and Test built-ins use the limited requester at line 65, API calls use the no-role account token, and direct link silences use org Alertmanager dispatch. There is no alternate retry, migration or fallback identity."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/trigger.go:54","note":"Automatic records identify the requester as system without naming a human saver."}
      ],
      "summary": "Grafana operations and free-form API dispatch exist, with Admin-only API action authoring and a no-role execution account."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/links.go:41","note":"The link payload has no expiry, and verification accepts it without a time check."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/link_service.go:346","note":"Silence confirmation can succeed even if timeline attribution fails, and the acknowledgement lacks the operation parameters."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/setting/setting_unified_alerting.go:741","note":"The silence cap defaults to 168 hours and the positive-only configuration validation permits values above 24 hours."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/links.go:110","note":"The link carries serialized operation data and a MAC, without an opaque random identifier backed by a server-side operation record."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/link_service.go:245","note":"Acknowledgement writes the signed fingerprint without a live instance lookup, and rule and label scope silences also skip that lookup."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/links.go:41","note":"The HMAC authenticates the serialized operation fields, but the payload has no expiry field to authenticate."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/link_service.go:248","note":"Describe is read-only and Confirm requires a session for Run, which checks folder write access in runs.go:38. Anonymous Confirm only acknowledges or silences. Approve and Reject use signed-in permission-gated APIs, with no alternate link mutator or background authorization bypass."}
      ],
      "summary": "Signed response links and the confirmation endpoint are built, with signed operation parameters and no expiry."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/api_response_actions.go:306","note":"Run detail returns the full request and response after a rule-read check without evaluating alert.actions:write."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/render.go:354","note":"Dedicated secure headers use placeholders, but rendered URLs and bodies are stored unchanged even when they contain the same secure value. Test, run detail and curl reuse that request."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/executor.go:129","note":"The captured response excerpt is stored without scrubbing verbatim secure values, and rendered URL and request body fields are also retained unchanged."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/runs.go:255","note":"Rule-backed Test runs are readable by their original requester without a live folder check, including via detail and curl after access is revoked."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/worker.go:149","note":"The run persists the response with headers and excerpt, and the frozen request retains the full URL, header values and body."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/worker.go:164","note":"Checked scheduler, manual/link/approval APIs, draft/saved Test, HA worker, retries, proxy and error paths. Feature log and metric fields contain run metadata, while execution errors and payloads stay in the record. No migration or alternate run logger emits them."}
      ],
      "summary": "Run history exposes stored request and response details to rule readers, while dedicated secure-header fields use placeholders."
    }
  ]
}
```