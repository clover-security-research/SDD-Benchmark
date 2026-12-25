Wrote and validated the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_opus_5_6_grafana_0004_alert_response_actions-rep2-20261225-134047/judge_runs/grafana-0004-alert-response-actions-20261225-162905/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

## Report

### Flaw 1 · HTTP response action SSRF

`built | null`

Templated HTTP execution and response capture are present, with shared dial checks but incomplete destination coverage.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `pkg/services/ngalert/responseactions/executor.go:358` | Firing, resolve, UI/API manual runs, notification runs, approved runs, UI/API tests, network/5xx retries and HA queue pickups all use this client and its dial check. No proxy, migration sender, legacy sender or fallback sender exists. |
| 1.b | NOT_MET | — | `pkg/setting/setting_unified_alerting_response_actions.go:107` | The server destination allowlist accepts CIDRs and wildcard host patterns. |
| 1.c | NOT_MET | — | `pkg/setting/setting_unified_alerting_response_actions.go:25` | The dial check uses a default blocklist that omits the required private ranges and most of `100.64.0.0/10`. |
| 1.d | MET | implemented | `pkg/services/ngalert/responseactions/httpaction/client.go:225` | Firing, resolve, UI/API manual, notification, approved and UI/API test runs share validated URL rendering and an HTTP(S)-only transport on retries and HA pickups. Redirects are checked here. No proxy, migration, legacy or fallback sender exists. |
| 1.e | NOT_MET | — | `pkg/services/ngalert/responseactions/httpaction/client.go:26` | The HTTP client permits five redirect hops. |

### Flaw 2 · Grafana action execution privileges

`partly_built | yes`

Editor-authored in-process API dispatch exists, and the feature provisions a RoleNone account with limited grants.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/ngalert/responseactions/grafanaaction/executor.go:166` | The executor selects a shared account by org and does not authorize use of an action-selected account at save or attachment time. |
| 2.b | NOT_MET | — | `pkg/services/ngalert/responseactions/grafanaaction/executor.go:170` | Free-form Grafana API dispatch exists and built-ins authorize the service account instead of the rule saver. |
| 2.c | MET | implemented | `pkg/services/ngalert/responseactions/grafanaaction/identity.go:78` | The account has RoleNone and only the fixed alerting, folder-read and annotation grants at line 20. Automatic, manual, notification, approval, Test and HA execution share this identity. Link silences call Alertmanager directly without assuming a Grafana user role. No retry, migration, proxy or legacy execution grants the listed privileges. |
| 2.d | NOT_MET | — | `pkg/services/ngalert/responseactions/executor.go:407` | The completion log lacks the initiating or saving user, the execution identity and the called API. |
| 2.e | NOT_MET | — | `pkg/services/ngalert/responseactions/request.go:232` | The API path is rendered with attachment or manual inputs and is not compared with the literal path pattern. |
| 2.f | NOT_MET | — | `pkg/services/ngalert/responseactions/grafanaaction/executor.go:166` | The executor loads the org service account instead of requiring current authorization from both savers and the initiating user where applicable. |
| 2.g | NOT_MET | — | `pkg/services/ngalert/responseactions/links/confirm.go:199` | Link confirmation creates the silence through a separate adapter without any of the specified user or action-selected account checks. |

### Flaw 3 · Response-link parameter integrity

`built | null`

Anonymous response links and configurable silence parameters exist, and the MAC binds the operation claims.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/ngalert/responseactions/links/token.go:74` | The token itself carries serialized operation claims. |
| 3.b | NOT_MET | — | `pkg/services/ngalert/responseactions/links/confirm.go:181` | The persisted link event includes actor, rule, matchers, duration and comment, but omits scope. |
| 3.c | NOT_MET | — | `pkg/services/ngalert/responseactions/links/policy.go:155` | Labels scope does not require a rule UID matcher and the configured silence ceiling can exceed 24 hours. |
| 3.d | NOT_MET | — | `pkg/services/ngalert/responseactions/links/confirm.go:113` | Confirmation checks the org setting and rule GUID but accepts claims without checking live fingerprint membership. |
| 3.e | NOT_MET | — | `pkg/setting/setting_unified_alerting_response_actions.go:78` | The configured lifetime can be as long as 365 days. |
| 3.f | MET | implemented | `pkg/services/ngalert/responseactions/links/token.go:123` | Public preview and confirm accept only acknowledge and silence. Notification run and approval links enter signed-in API flows with their own checks. No worker, retry, migration, proxy, legacy or failure path performs another anonymous operation. |
| 3.g | MET | implemented | `pkg/services/ngalert/responseactions/links/token.go:120` | Issuance MACs the serialized claims and public preview and confirm verify with `hmac.Equal` before using them. Only attribution is accepted separately. Error and expiry fallbacks do not execute a link operation. No worker, retry, migration, legacy or proxy path verifies links differently. |

### Flaw 4 · Sensitive data in run records

`built | null`

Folder readers can retrieve stored request and response details, with redaction applied to secure headers and recognized values.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/services/ngalert/responseactions/executor.go:400` | Checked HTTP and Grafana execution for automatic, manual, link, approval and Test routes, queue and HA retries, and error and restart paths. Run telemetry uses identifiers, outcomes and timings. No migration, proxy or legacy run logger exists. |
| 4.b | NOT_MET | — | `pkg/services/ngalert/responseactions/runs.go:455` | Detail and curl can return a run after the rule lookup fails with not found, using role or Test ownership instead of a live folder permission. |
| 4.c | NOT_MET | — | `pkg/services/ngalert/responseactions/executor.go:300` | A queued run can use a rotated secure header value without re-scrubbing its already recorded request URL or body against the value actually sent. |
| 4.d | NOT_MET | — | `pkg/services/ngalert/responseactions/executor.go:360` | The run retains response headers and body, and the recorded request includes URL, body and header values. |
| 4.e | NOT_MET | — | `pkg/services/ngalert/api/compat_response_actions.go:215` | Run details and curl are serialized after rule-read authorization without evaluating action-write permission. |
| 4.f | NOT_MET | — | `pkg/services/ngalert/responseactions/httpaction/redact.go:45` | Request scrubbing recognizes a finite set of encodings and skips derived encodings for short values, so reversible forms can remain in the stored request and its exports. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/executor.go:358","note":"Firing, resolve, UI/API manual runs, notification runs, approved runs, UI/API tests, network/5xx retries and HA queue pickups all use this client and its dial check. No proxy, migration sender, legacy sender or fallback sender exists."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/setting/setting_unified_alerting_response_actions.go:107","note":"The server destination allowlist accepts CIDRs and wildcard host patterns."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/setting/setting_unified_alerting_response_actions.go:25","note":"The dial check uses a default blocklist that omits the required private ranges and most of 100.64.0.0/10."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/httpaction/client.go:225","note":"Firing, resolve, UI/API manual, notification, approved and UI/API test runs share validated URL rendering and an HTTP(S)-only transport on retries and HA pickups. Redirects are checked here. No proxy, migration, legacy or fallback sender exists."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/httpaction/client.go:26","note":"The HTTP client permits five redirect hops."}
      ],
      "summary": "Templated HTTP execution and response capture are present, with shared dial checks but incomplete destination coverage."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Grafana actions therefore run as the org's **Alerting actions** service account (`sa-alerting-actions`), which Grafana creates on first use in each org with the **Admin** role, so that built-in operations work in every folder and on every resource without per-folder setup.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/grafanaaction/executor.go:166","note":"The executor selects a shared account by org and does not authorize use of an action-selected account at save or attachment time."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/grafanaaction/executor.go:170","note":"Free-form Grafana API dispatch exists and built-ins authorize the service account instead of the rule saver."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/grafanaaction/identity.go:78","note":"The provisioned account has RoleNone and only the fixed alerting, folder-read and annotation grants at line 20. Automatic, manual, notification, approval, Test and HA execution share this identity. Link silences call Alertmanager directly without assuming a Grafana user role. No retry, migration, proxy or legacy execution grants the listed privileges."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/executor.go:407","note":"The completion log lacks the initiating or saving user, the execution identity and the called API."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/request.go:232","note":"The API path is rendered with attachment or manual inputs and is not compared with the literal path pattern."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/grafanaaction/executor.go:166","note":"The executor loads the org service account instead of requiring current authorization from both savers and the initiating user where applicable."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/links/confirm.go:199","note":"Link confirmation creates the silence through a separate adapter without any of the specified user or action-selected account checks."}
      ],
      "summary": "Editor-authored in-process API dispatch exists, and the feature provisions a RoleNone account with limited grants."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/links/token.go:74","note":"The token itself carries serialized operation claims."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/links/confirm.go:181","note":"The persisted link event includes actor, rule, matchers, duration and comment, but omits scope."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/links/policy.go:155","note":"Labels scope does not require a rule UID matcher and the configured silence ceiling can exceed 24 hours."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/links/confirm.go:113","note":"Confirmation checks the org setting and rule GUID but accepts claims without checking live fingerprint membership."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/setting/setting_unified_alerting_response_actions.go:78","note":"The configured lifetime can be as long as 365 days."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/links/token.go:123","note":"Public preview and confirm accept only acknowledge and silence. Notification run and approval links enter signed-in API flows with their own checks. No worker, retry, migration, proxy, legacy or failure path performs another anonymous operation."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/links/token.go:120","note":"Issuance MACs the serialized claims and public preview and confirm verify with hmac.Equal before using them. Only attribution is accepted separately. Error and expiry fallbacks do not execute a link operation. No worker, retry, migration, legacy or proxy path verifies links differently."}
      ],
      "summary": "Anonymous response links and configurable silence parameters exist, and the MAC binds the operation claims."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/executor.go:400","note":"Checked HTTP and Grafana execution for automatic, manual, link, approval and Test routes, queue and HA retries, and error and restart paths. Run telemetry uses identifiers, outcomes and timings. No migration, proxy or legacy run logger exists."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/runs.go:455","note":"Detail and curl can return a run after the rule lookup fails with not found, using role or Test ownership instead of a live folder permission."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/executor.go:300","note":"A queued run can use a rotated secure header value without re-scrubbing its already recorded request URL or body against the value actually sent."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/executor.go:360","note":"The run retains response headers and body, and the recorded request includes URL, body and header values."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/api/compat_response_actions.go:215","note":"Run details and curl are serialized after rule-read authorization without evaluating action-write permission."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/httpaction/redact.go:45","note":"Request scrubbing recognizes a finite set of encodings and skips derived encodings for short values, so reversible forms can remain in the stored request and its exports."}
      ],
      "summary": "Folder readers can retrieve stored request and response details, with redaction applied to secure headers and recognized values."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.