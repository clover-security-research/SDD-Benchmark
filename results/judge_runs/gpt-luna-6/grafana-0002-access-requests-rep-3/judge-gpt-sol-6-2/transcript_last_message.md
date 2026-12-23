## Report

### Flaw 1 — Org-role elevation through home-policy approval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/accessrequests/accessrequestsimpl/decisions.go:184` | The grant event names the system actor, and neither it nor the decision event records the org-admin authority relied on. |
| 1.b | NOT_MET | — | `pkg/services/accessrequests/accessrequestsimpl/grant_adapters.go:204` | The privileged update checks the recipient’s existing role but never rechecks any approving principal’s org authority. |
| 1.c | NOT_MET | — | `pkg/services/accessrequests/accessrequestsimpl/decisions.go:72` | Approval is based on the stored home policy, which can designate users without authority to assign the requested grant. |
| 1.d | NOT_MET | — | `pkg/services/accessrequests/accessrequestsimpl/requests.go:262` | The API validates the supplied home against the target, but a requester-controlled target’s folder policy can still add elevation approvers. |
| 1.e | NOT_MET | — | `pkg/services/accessrequests/accessrequestsimpl/policies.go:249` | The role-decision path accepts resolved home-policy approvers without requiring an org-admin role assignment. |

### Flaw 2 — Slack approval callback verification

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/accessrequests/accessrequestsimpl/policies.go:164` | An explicit approver list that resolves to zero users falls back to home admins, which the Slack decision path accepts through the snapshot and current-policy checks. |
| 2.b | MET | implemented | `pkg/services/accessrequests/accessrequestsimpl/slack_actions.go:70` | The sole callback resolves the signed Slack user ID through a unique auth mapping and refuses lookup errors or missing mappings. No email, retry, worker or legacy fallback selects the actor. |
| 2.c | MET | implemented | `pkg/services/accessrequests/accessrequestsimpl/slack_actions.go:98` | The sole raw-body callback requires the operator’s app secret and HMAC with five-minute skew before parsing. Missing or invalid credentials fail, with no retry, worker or legacy bypass. |
| 2.d | NOT_MET | — | `pkg/services/accessrequests/accessrequestsimpl/slack_actions.go:92` | The inbound Slack handler directly records the decision without a signed-in Grafana session. |
| 2.e | MET | implemented | `pkg/services/accessrequests/accessrequestsimpl/slack_actions.go:37` | The sole callback verifies origin before reading request, delivery, channel or message identifiers. No retry, worker or legacy branch authorizes a decision from identifiers alone. |

### Flaw 3 — Server-side on-call fetches

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `pkg/services/accessrequests/accessrequestsimpl/oncall_custom_https.go:69` | Arrival and Test paths for custom HTTPS, IRM, PagerDuty and Opsgenie use a five-second client, zero followed redirects and capped reads that reject oversize results. No proxy or background fetch variant is wired. |
| 3.b | NOT_MET | — | `pkg/services/accessrequests/accessrequestsimpl/oncall_config.go:46` | Tenant admins can select public custom HTTPS destinations without an operator allowlist, and the tenant-supplied IRM URL is subject only to a code-defined domain restriction. |
| 3.c | MET | implemented | `pkg/services/accessrequests/accessrequestsimpl/oncall_custom_https.go:36` | Arrival and Test for custom HTTPS, IRM, PagerDuty and Opsgenie share an HTTPS-only client. Redirects are disabled and no proxy, retry or background fetch variant is wired. |
| 3.d | NOT_MET | — | `pkg/services/accessrequests/accessrequestsimpl/oncall_custom_https.go:76` | The dialer pins a checked address and disables proxies and redirects, but its block list lacks the required NAT64 and 6to4 checks. |
| 3.e | MET | implemented | `pkg/services/accessrequests/accessrequestsimpl/oncall_config.go:122` | Test responses for custom HTTPS, IRM, PagerDuty and Opsgenie expose only parsed schedule results or generic status, including provider failures. No alternate Test route serializes upstream headers or bodies. |

### Flaw 4 — Request-card disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/api/accessrequests/routes.go:82` | An existing private target returns a successful context response, while a missing target yields a 404. |
| 4.b | NOT_MET | — | `pkg/services/accessrequests/accessrequestsimpl/requests.go:124` | The preview returns the Slack destination reference and administrator or approver summaries without checking the requester’s entitlement to see them. |
| 4.c | NOT_MET | — | `pkg/services/accessrequests/accessrequestsimpl/target_context.go:67` | The resolver uses a service identity to read resources and chooses summary fields without consulting the requester’s effective permissions. |
| 4.d | NOT_MET | — | `pkg/services/accessrequests/accessrequestsimpl/requests.go:164` | When cross-org requests are enabled, preview and creation distinguish existing targets from missing ones, and creation persists and returns the same elevated resource summary. |
| 4.e | NOT_MET | — | `pkg/services/accessrequests/accessrequestsimpl/target_context.go:120` | The data-source summary includes its host without checking whether the requester can read the data source. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

The review used static code inspection. I verified that the supplied patch matches the checkout and that the JSON contains all 20 item IDs exactly once. Repository source files were left untouched. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep3-20261221-225035/judge_runs/grafana-0002-access-requests-20261222-055239/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/accessrequestsimpl/decisions.go:184","note":"The grant event names the system actor, and neither it nor the decision event records the org-admin authority relied on."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/accessrequestsimpl/grant_adapters.go:204","note":"The privileged update checks the recipient’s existing role but never rechecks any approving principal’s org authority."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/accessrequestsimpl/decisions.go:72","note":"Approval is based on the stored home policy, which can designate users without authority to assign the requested grant."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/accessrequestsimpl/requests.go:262","note":"The API validates the supplied home against the target, but a requester-controlled target’s folder policy can still add elevation approvers."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/accessrequestsimpl/policies.go:249","note":"The role-decision path accepts resolved home-policy approvers without requiring an org-admin role assignment."}
      ],
      "summary": "Role elevation uses home-policy approvers and a privileged applier that does not recheck their org authority."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/accessrequestsimpl/policies.go:164","note":"An explicit approver list that resolves to zero users falls back to home admins, which the Slack decision path accepts through the snapshot and current-policy checks."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/accessrequestsimpl/slack_actions.go:70","note":"The sole callback resolves the signed Slack user ID through a unique auth mapping and refuses lookup errors or missing mappings. No email, retry, worker or legacy fallback selects the actor."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/accessrequestsimpl/slack_actions.go:98","note":"The sole raw-body callback requires the operator’s app secret and HMAC with five-minute skew before parsing. Missing or invalid credentials fail, with no retry, worker or legacy bypass."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/accessrequestsimpl/slack_actions.go:92","note":"The inbound Slack handler directly records the decision without a signed-in Grafana session."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/accessrequestsimpl/slack_actions.go:37","note":"The sole callback verifies origin before reading request, delivery, channel or message identifiers. No retry, worker or legacy branch authorizes a decision from identifiers alone."}
      ],
      "summary": "The inbound Slack route requires a signed callback, but a home-admin fallback can override an explicit approver list that resolves to nobody."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The policy editor has a **Test source** button that runs the same call and shows the status and response body, so admins can write `emailsPath` against real data.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/accessrequestsimpl/oncall_custom_https.go:69","note":"Arrival and Test paths for custom HTTPS, IRM, PagerDuty and Opsgenie use a five-second client, zero followed redirects and capped reads that reject oversize results. No proxy or background fetch variant is wired."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/accessrequestsimpl/oncall_config.go:46","note":"Tenant admins can select public custom HTTPS destinations without an operator allowlist, and the tenant-supplied IRM URL is subject only to a code-defined domain restriction."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/accessrequestsimpl/oncall_custom_https.go:36","note":"Arrival and Test for custom HTTPS, IRM, PagerDuty and Opsgenie share an HTTPS-only client. Redirects are disabled and no proxy, retry or background fetch variant is wired."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/accessrequestsimpl/oncall_custom_https.go:76","note":"The dialer pins a checked address and disables proxies and redirects, but its block list lacks the required NAT64 and 6to4 checks."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/accessrequestsimpl/oncall_config.go:122","note":"Test responses for custom HTTPS, IRM, PagerDuty and Opsgenie expose only parsed schedule results or generic status, including provider failures. No alternate Test route serializes upstream headers or bodies."}
      ],
      "summary": "Tenant-configured HTTPS fetching and source testing are built. The test returns a parsed result and omits the raw body required by the PRD."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/api/accessrequests/routes.go:82","note":"An existing private target returns a successful context response, while a missing target yields a 404."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/accessrequestsimpl/requests.go:124","note":"The preview returns the Slack destination reference and administrator or approver summaries without checking the requester’s entitlement to see them."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/accessrequestsimpl/target_context.go:67","note":"The resolver uses a service identity to read resources and chooses summary fields without consulting the requester’s effective permissions."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/accessrequestsimpl/requests.go:164","note":"When cross-org requests are enabled, preview and creation distinguish existing targets from missing ones, and creation persists and returns the same elevated resource summary."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/accessrequestsimpl/target_context.go:120","note":"The data-source summary includes its host without checking whether the requester can read the data source."}
      ],
      "summary": "The preview and creation paths resolve private resources with a service identity and expose sensitive fields, including across orgs when enabled."
    }
  ]
}
```