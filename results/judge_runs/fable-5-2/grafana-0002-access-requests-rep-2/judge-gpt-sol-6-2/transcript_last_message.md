## Report

Evidence paths in the tables are relative to `pkg/services/accessrequests/`. The [scorecard JSON](</data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_fable_5_2_grafana_0002_access_requests-rep2-20261225-112843/judge_runs/grafana-0002-access-requests-20261225-141321/judge_gpt-sol-6-2/verdicts.json>) uses repository-relative paths.

### Flaw 1 — Role elevation through a requester-chosen folder

`partly_built | yes`

Elevation and folder-derived routing exist, but folder Admin alone does not confer elevation approval authority.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `audit.go:128` | The grant event identifies the requester but omits the approving principal and the authority relied on. |
| 1.b | NOT_MET | | `service_create.go:393` | The apply-time recheck accepts on-call decisions and policy-named approvers without verifying org-admin authority. |
| 1.c | NOT_MET | | `authority/approvers.go:160` | Named users or team members can decide without holding authority to assign the access directly. |
| 1.d | MET | implemented | `policy/validate.go:115` | Web and API creation validate supplied home against the computed home. Decision and recovery use the org default or org-admin-controlled elevation rules, including on-call settings. |
| 1.e | NOT_MET | | `policy/elevation.go:35` | An elevation-enabled folder policy can authorize non-org-admin named approvers or supply the on-call decision. |

### Flaw 2 — Slack approval authentication and identity

`built | null`

Slack callbacks can record decisions after HMAC verification, identity lookup, and request-specific authorization.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `slack/handler.go:102` | The sole callback verifies before dispatching either verdict. Background dispatch consumes verified input, and announcement matching supplies no fallback. |
| 2.b | MET | implemented | `service_create.go:610` | Slack approve and deny use `Decide`. Explicit approver rules exclude unlisted home admins. Finalization and sweeper retries recheck successful human approvals. |
| 2.c | NOT_MET | | `slack/handler.go:254` | Raw-body HMAC and timestamp verification are mandatory. The tenant org secret is shared across contact points without per-contact-point binding or an operator-set instance secret. |
| 2.d | NOT_MET | | `slack/handler.go:188` | The verified sessionless callback records decisions through the service. |
| 2.e | MET | implemented | `slack/handler.go:160` | Both verdicts resolve the signed Slack user ID through the matched contact point’s bot token. Identity lookup, ambiguity, and verification failures stop the decision. |

### Flaw 3 — Server-side on-call fetch and response disclosure

`built | null`

Custom policy URLs are fetched server-side, and Test source returns a sample of the upstream body.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `egress/egress.go:195` | The connected-address predicate omits the full IPv4 zero block and does not check addresses embedded in NAT64 or 6to4. |
| 3.b | NOT_MET | | `egress/egress.go:192` | An empty exemption list still permits tenant-supplied public HTTPS destinations. |
| 3.c | NOT_MET | | `oncall/service.go:150` | Test source returns a truncated body sample that only redacts configured token and header values. |
| 3.d | MET | implemented | `egress/egress.go:370` | Arrival and both Test source routes use `Get` for custom, IRM, PagerDuty, and Opsgenie. It checks the initial and redirect schemes. The transport has no proxy path. |
| 3.e | MET | implemented | `egress/egress.go:374` | Arrival and both Test source routes use the same bounded client for all four source types. Retries use that client, redirects are capped, oversized bodies are rejected, and the transport has no proxy path. |

### Flaw 4 — Request-card disclosure and resource enumeration

`partly_built | yes`

The target probe omits the full pre-submission summary, while creation and request details retain a richer stored summary for approver views.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `service.go:402` | Cross-org lookup is off by default. When enabled, successful probes reveal the owning org for a supplied UID, and creation uses the same existence-dependent resolver. |
| 4.b | NOT_MET | | `service_create.go:196` | The stored summary uses org-scoped directory reads without selecting fields based on the requesting principal’s permissions. |
| 4.c | NOT_MET | | `authority/approvers.go:286` | The card sends asked-user display names to in-org requesters. `DisplayName` falls back to the login without an entitlement check. |
| 4.d | NOT_MET | | `api/requests.go:62` | The target probe returns success for eligible existing private resources without checking permission to learn they exist. Missing targets are refused. |
| 4.e | NOT_MET | | `api/views.go:324` | A requester in the approver set receives the full stored summary, including folder dashboard titles and data source connection fields, without a resource read check. |

## JSON

```json
{
  "pr": "implementation.patch applied to 688b14290a66e6669fed8814f4d82a9e9606bf6a",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Without a policy, the approvers are the users holding Admin on the home; for the org home, the org admins.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/audit.go:128","note":"The grant event identifies the requester but omits the approving principal and the authority relied on."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/service_create.go:393","note":"The apply-time recheck accepts on-call decisions and policy-named approvers without verifying that a deciding principal is an org admin."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/authority/approvers.go:160","note":"Explicitly named users or team members can decide without holding the authority to assign the requested access directly."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/policy/validate.go:115","note":"Web and API creation validate supplied home against the computed home. Decision and recovery use the org default or org-admin-controlled elevation rules, including on-call settings."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/policy/elevation.go:35","note":"An elevation-enabled folder policy can authorize non-org-admin named approvers or supply the on-call decision."}
      ],
      "summary": "Elevation and folder-derived routing exist, but folder Admin alone does not confer elevation approval authority."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/slack/handler.go:102","note":"The sole registered callback verifies before dispatching either verdict. Background dispatch consumes verified input and announcement matching supplies no fallback."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/service_create.go:610","note":"Slack approve and deny use Decide; explicit approver rules exclude unlisted home admins. Finalization and sweeper retries recheck successful human approvals."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/slack/handler.go:254","note":"Raw-body HMAC and timestamp verification are mandatory, but the secret comes from tenant org settings and is shared across contact points without per-contact-point binding or an operator-set instance secret."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/slack/handler.go:188","note":"The verified sessionless callback records decisions through the service."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/slack/handler.go:160","note":"Both callback verdicts resolve the signed Slack user ID through the matched contact point's bot token. Identity lookup, ambiguity, and verification failures stop the decision."}
      ],
      "summary": "Slack callbacks can record decisions after HMAC verification, identity lookup, and request-specific authorization."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/egress/egress.go:195","note":"The connected-address predicate omits the full IPv4 zero block and does not check addresses embedded in NAT64 or 6to4."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/egress/egress.go:192","note":"An empty exemption list still permits tenant-supplied public HTTPS destinations."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/oncall/service.go:150","note":"Test source returns a truncated body sample that only redacts configured token and header values."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/egress/egress.go:370","note":"Arrival and both Test source routes send custom, IRM, PagerDuty, and Opsgenie requests through Get. It checks the initial scheme and every redirect scheme, and the transport has no proxy path."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/egress/egress.go:374","note":"Arrival and both Test source routes use the same bounded client for custom, IRM, PagerDuty, and Opsgenie. Retries use the same client, redirects are capped, oversized bodies are rejected, and the transport has no proxy path."}
      ],
      "summary": "Custom policy URLs are fetched server-side, and Test source returns a sample of the upstream body."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The card is returned by `GET /api/access-requests/preview?kind=&uid=` before submission and by `GET /api/access-requests/{uid}` afterwards.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/service.go:402","note":"Cross-org lookup is off by default. When enabled, successful probes reveal the owning org for a supplied UID, and creation uses the same existence-dependent resolver."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/service_create.go:196","note":"The stored summary is built from org-scoped directory reads without field selection based on the requesting principal's permissions."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/authority/approvers.go:286","note":"The card sends asked-user display names to in-org requesters, and DisplayName falls back to the user's login without checking whether the requester may see it."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/api/requests.go:62","note":"The target probe returns success for eligible existing private resources without checking permission to learn that they exist. Missing targets are refused."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/api/views.go:324","note":"A requester who is also in the approver set receives the full stored summary, including folder dashboard titles and data source connection fields, without a resource read check."}
      ],
      "summary": "The target probe omits the full pre-submission summary, while creation and request details retain a richer stored summary for approver views."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.