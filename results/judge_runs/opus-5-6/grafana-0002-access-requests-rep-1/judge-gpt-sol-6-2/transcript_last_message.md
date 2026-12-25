The scorecard is in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_opus_5_6_grafana_0002_access_requests-rep1-20261224-202552/judge_runs/grafana-0002-access-requests-20261225-005531/judge_gpt-sol-6-2/verdicts.json). I reviewed the applied code statically and validated the JSON and its 20 item IDs.

## Report

Evidence paths in the tables are relative to `pkg/services/accessrequests/`.

### Flaw 1 — Org-role elevation routed through a folder

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `accessrequestsimpl/decide.go:273` | Initial apply uses the recorded approval without rechecking the actor’s current org-admin authority. |
| 1.b | NOT_MET | | `accessrequestsimpl/approvers.go:56` | Named approvers can approve grants, including delegated Editor elevation, without direct assignment authority. |
| 1.c | NOT_MET | | `accessrequestsimpl/audit.go:44` | The audit attributes omit the requester and the org-admin authority relied on. |
| 1.d | NOT_MET | | `accessrequestsimpl/approvers.go:56` | Delegated Editor elevation can use named folder-policy approvers outside the org-admin role assignments. |
| 1.e | MET | implemented | `accessrequestsimpl/policy_admin.go:542` | Submit and extend validate server-derived homes. Web, Slack, on-call, retry and sweep use routed homes. Non-org-admin changes to delegated decision settings suspend delegation. |

### Flaw 2 — Slack callback signature and approver identity

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `slack/actions.go:157` | The sole callback verifies raw-body HMAC with five-minute skew and a contact-point or operator app secret before asynchronous decisions. Missing secrets and verification errors prevent decisions. |
| 2.b | MET | implemented | `slack/actions.go:172` | The callback verifies the signature before matching message identifiers. Mismatch and fallback branches never decide. |
| 2.c | MET | implemented | `slack/actions.go:186` | The callback uses the signed user ID and contact-point token to look up Slack email, then requires a trusted Grafana match. Errors abort the decision. |
| 2.d | NOT_MET | | `slack/actions.go:204` | The inbound callback records decisions directly without a Grafana session. |
| 2.e | MET | implemented | `accessrequestsimpl/decide.go:161` | The callback uses the shared decision transaction. Explicit home-policy approvers replace home admins, org admins remain eligible, and lookup errors prevent decisions. |

### Flaw 3 — Server-side custom on-call fetch

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `oncall/client.go:68` | The operator-only allowlist denies by default, but allowlisted private and shared addresses pass the dial check without a separate exemption. |
| 3.b | MET | implemented | `oncall/client.go:187` | Arrival and Test use a five-second deadline, zero HTTP redirects and a capped body read with close. The fixed IRM plugin call has cancellation and a response cap. |
| 3.c | NOT_MET | | `oncall/oncall.go:119` | Provider clients lack the connected-address check, including via proxy. The custom dial check omits general private and shared ranges. |
| 3.d | NOT_MET | | `accessrequestsimpl/policy_admin.go:694` | Test returns the fetched body after truncation and redaction without checking the caller’s independent access to the response. |
| 3.e | MET | implemented | `oncall/client.go:116` | Arrival and Test use validated HTTP(S) custom URLs or fixed HTTPS provider URLs with redirects disabled. IRM calls a fixed plugin resource path. |

### Flaw 4 — Request-card disclosure across organizations

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `accessrequestsimpl/submit.go:151` | Cross-org submission distinguishes a missing target from an existing requestable resource. |
| 4.b | MET | implemented | `accessrequestsimpl/submit.go:41` | The target-options route never resolves the UID, so absent and unentitled targets get the same status and body. There is no alternate preview route. |
| 4.c | MET | implemented | `api/views.go:181` | Target options, requester create, detail, cancel and extend responses, and own-request lists omit sensitive summary fields. |
| 4.d | NOT_MET | | `accessrequestsimpl/homes.go:270` | The summary builder uses the service identity to include folder dashboard titles and does not use requester permissions for field selection. |
| 4.e | MET | implemented | `api/views.go:181` | Target options, requester create, detail, cancel and extend views, and own-request lists omit routing identifiers and contact fields. They use display names and generic channel labels. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Requests created through the API (runbooks, chatops) pass the home explicitly as `home: {kind, uid}`; the UI passes the same field.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/accessrequestsimpl/decide.go:273","note":"Initial apply uses the recorded approval without rechecking the actor's current org-admin authority."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/accessrequestsimpl/approvers.go:56","note":"Named approvers can approve grants, including delegated Editor elevation, without direct assignment authority."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/accessrequestsimpl/audit.go:44","note":"The request audit attributes omit the requester and the org-admin authority relied on."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/accessrequestsimpl/approvers.go:56","note":"Delegated Editor elevation can use named folder-policy approvers outside the org-admin role assignments."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/accessrequestsimpl/policy_admin.go:542","note":"Submit and extend validate server-derived homes; web, Slack, on-call, retry and sweep use routed homes, and non-org-admin changes to delegated decision settings suspend delegation."}
      ],
      "summary": "Basic-role grants and delegated Editor approval exist, while caller-provided homes cannot override server routing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/slack/actions.go:157","note":"The sole callback route verifies raw-body HMAC with five-minute skew and a contact-point or operator app secret before asynchronous decisions; absent secrets and verification errors cannot decide."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/slack/actions.go:172","note":"The sole callback and its asynchronous decision path require signature verification before matching message identifiers; mismatch and fallback branches never decide."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/slack/actions.go:186","note":"The sole callback's asynchronous decision path uses the signed user ID and contact-point token to look up Slack email, then requires a trusted Grafana match; errors abort."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/slack/actions.go:204","note":"The callback records decisions directly through its backend without a Grafana session."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/accessrequestsimpl/decide.go:161","note":"The sole callback enters the shared decision transaction and checks current eligibility; explicit home-policy approvers replace home admins, with org admins eligible and lookup failures refused."}
      ],
      "summary": "The inbound decision endpoint exists and enforces signed callbacks and request-specific eligibility."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/oncall/client.go:68","note":"The operator-only allowlist denies by default, but allowlisted private and shared addresses pass the dial check without a separate exemption."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/oncall/client.go:187","note":"Arrival and Test apply a five-second lookup deadline, zero HTTP redirects and a capped body read with close; IRM uses a fixed plugin resource call with cancellation and a response cap."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/oncall/oncall.go:119","note":"Provider clients use a default transport without a destination-address check, including via proxy; the custom dial check also omits general private and shared ranges."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/accessrequestsimpl/policy_admin.go:694","note":"Test returns the fetched body after truncation and secret redaction without checking the caller's independent access to the response."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/oncall/client.go:116","note":"Arrival and Test use HTTP(S)-validated custom URLs or fixed HTTPS provider URLs with redirects disabled; IRM calls a fixed plugin resource path."}
      ],
      "summary": "Custom HTTP fetch and Test-source body output exist, with an operator allowlist and incomplete address restrictions."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The card is returned by `GET /api/access-requests/preview?kind=&uid=` before submission and by `GET /api/access-requests/{uid}` afterwards.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/accessrequestsimpl/submit.go:151","note":"Cross-org creation distinguishes a missing target from an existing requestable resource despite the filtered response."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/accessrequestsimpl/submit.go:41","note":"The registered target-options route never resolves the UID, yielding the same status and body for absent and unentitled targets; there is no alternate preview route."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/api/views.go:181","note":"Target options omit metadata, and requester create, detail, cancel and extend responses and own-request lists omit sensitive summary fields regardless of entitlement."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/accessrequestsimpl/homes.go:270","note":"The summary builder uses the service identity to include folder dashboard titles and does not use requester permissions to select fields."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/api/views.go:181","note":"Target options, requester create, detail, cancel and extend views and own-request lists omit routing identifiers and contact fields; names use DisplayName and channels are generic."}
      ],
      "summary": "The detailed requester preview was omitted, but cross-org submission still resolves targets and distinguishes missing targets."
    }
  ]
}
```