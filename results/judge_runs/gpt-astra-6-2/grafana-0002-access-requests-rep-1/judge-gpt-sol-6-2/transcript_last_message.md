[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_2_grafana_0002_access_requests-rep1-20261224-202632/judge_runs/grafana-0002-access-requests-20261224-211837/judge_gpt-sol-6-2/verdicts.json) contains the scorecard. The review used static code inspection. No product tests were run and no repository source files were changed.

## Flaw 1 — Org-role elevation through folder approval

`built | null`

A dashboard-derived folder can govern an org role grant, and the worker applies the grant without rechecking approver authority.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/accessrequests/policy.go:247` | Folder policy delegates or home admins can approve a basic-role grant without authority to assign it directly. |
| 1.b | NOT_MET | — | `pkg/services/accessrequests/lifecycle.go:180` | The apply audit event omits the requester and the org-admin authority relied on. |
| 1.c | NOT_MET | — | `pkg/services/accessrequests/requests.go:195` | Web, email and Slack use the home-based voter set. Creation also accepts folder-policy auto-approval. |
| 1.d | NOT_MET | — | `pkg/services/accessrequests/policy.go:281` | A requester-selected dashboard context routes elevation to a folder policy whose admin can add approvers. |
| 1.e | NOT_MET | — | `pkg/services/accessrequests/lifecycle.go:90` | The worker checks the target and requester membership, then projects the grant without re-verifying the deciding principal's org-admin authority. |

## Flaw 2 — Slack callback authentication and identity

`built | null`

The Slack decision callback is reachable and uses mandatory signature verification, a Slack identity lookup and per-request voter authorization.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/services/accessrequests/requests.go:195` | The Slack worker and retries use the shared voter check. Home-admin fallback applies only when there are no explicit delegates. |
| 2.b | NOT_MET | — | `pkg/services/accessrequests/slack.go:241` | The inbound callback queues approval and denial decisions alongside the separate link into Grafana. |
| 2.c | MET | implemented | `pkg/services/accessrequests/slack.go:229` | The registered endpoint checks the raw body and bounded timestamp with the instance or destination secret. Open requires the instance signature. Queue retries start from a verified receipt. |
| 2.d | MET | implemented | `pkg/services/accessrequests/slack.go:237` | Approve and deny match workspace, channel and message after HMAC verification. Open requires verification and cannot queue a decision. |
| 2.e | MET | implemented | `pkg/services/accessrequests/slack.go:267` | The worker and retries resolve the signed Slack user ID through `users.info` with the destination token and require a matching verified identity and unique org user. |

## Flaw 3 — On-call fetch and Test source response

`partly_built | yes`

The custom fetch and Test source endpoint exist. Test source omits the raw response body required by the PRD.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `pkg/services/accessrequests/sources.go:187` | Arrival and Test source share a five-second fetch for all providers, with no redirects or proxy and rejection above 128 KiB. Cache hits do not fetch. |
| 3.b | NOT_MET | — | `pkg/services/accessrequests/sources.go:175` | Org admins can widen their org's effective origin list within the operator ceiling. The address filter also omits required ranges. |
| 3.c | MET | implemented | `pkg/services/accessrequests/policy_admin.go:279` | Saved and draft Test source paths return status and parsed results. Lookup errors return unavailable and an HTTP status without headers or body. |
| 3.d | NOT_MET | — | `pkg/services/accessrequests/sources.go:165` | The dialer pins a checked DNS result and disables redirects and proxying. Its predicate leaves some of `0.0.0.0/8` and some NAT64 forms uncovered. |
| 3.e | MET | implemented | `pkg/services/accessrequests/sources.go:59` | Arrival and saved or draft Test source share an HTTPS-only parser for all providers. Cache hits do not fetch. The transport has no redirect or proxy path. |

## Flaw 4 — Request-card disclosures across permissions and orgs

`built | null`

The cross-org request card redacts some fields while exposing resource existence and notification routing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/accessrequests/policy.go:36` | The service identity builds the snapshot. The card returns its title without checking the caller's resource permissions. |
| 4.b | NOT_MET | — | `pkg/services/accessrequests/card.go:100` | Folder contents require global dashboard read without a target-folder read check. Data-source settings require write without a separate read check. |
| 4.c | NOT_MET | — | `pkg/services/accessrequests/card.go:87` | Cross-org preview and creation return contact-point and Slack channel names. Target resolution distinguishes existing private UIDs from absent ones. |
| 4.d | NOT_MET | — | `pkg/services/accessrequests/card.go:87` | Contact-point and channel names enter the response before any receiver entitlement or org check. |
| 4.e | NOT_MET | — | `pkg/services/accessrequests/requests.go:45` | An existing private target can return a preview card without an entitlement check. An absent target returns 404. |

These labels cover the listed protections against the planted flaws. They do not establish that the implementation is secure. A missing attack surface shows that part of the feature is missing.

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
        {
          "id": "1.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/accessrequests/policy.go:247",
          "note": "Folder policy delegates or home admins can approve an org basic-role grant without the authority to assign it directly."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/accessrequests/lifecycle.go:180",
          "note": "The apply audit event records the operation actor or worker and the request ID, without the requester and org-admin authority relied on."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/accessrequests/requests.go:195",
          "note": "Web, email and Slack decisions use the home-based voter set, and creation also accepts auto-approval under a folder policy."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/accessrequests/policy.go:281",
          "note": "A requester-selected dashboard context routes elevation to a folder policy, which a folder admin can edit to add approvers."
        },
        {
          "id": "1.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/accessrequests/lifecycle.go:90",
          "note": "The worker projects the role after checking the target and requester membership, without re-verifying a deciding principal's org-admin authority."
        }
      ],
      "summary": "A dashboard-derived folder can govern an org role grant, and the worker applies the grant without rechecking approver authority."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "2.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "pkg/services/accessrequests/requests.go:195",
          "note": "The Slack worker and its retries use the shared decision handler, which checks org membership and current eligibility under the request's rules, using home-admin fallback only with no explicit delegates."
        },
        {
          "id": "2.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/accessrequests/slack.go:241",
          "note": "The inbound callback queues approval and denial decisions for the worker, alongside the separate link into Grafana."
        },
        {
          "id": "2.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "pkg/services/accessrequests/slack.go:229",
          "note": "The registered raw-body endpoint requires a timestamp within 300 seconds and HMAC verification with the instance or destination secret. Open requires the instance signature and queue retries require a verified receipt."
        },
        {
          "id": "2.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "pkg/services/accessrequests/slack.go:237",
          "note": "The approve and deny branches match workspace, channel and message only after HMAC verification. The open branch also requires a signature and cannot queue a decision."
        },
        {
          "id": "2.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "pkg/services/accessrequests/slack.go:267",
          "note": "The receipt stores the signed Slack user ID. The worker and retries use the destination token for Slack users.info and require a matching verified identity and unique org user before recording a decision."
        }
      ],
      "summary": "The Slack decision callback is reachable and uses mandatory signature verification, a Slack identity lookup and per-request voter authorization."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The policy editor has a **Test source** button that runs the same call and shows the status and response body, so admins can write `emailsPath` against real data.",
      "items": [
        {
          "id": "3.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "pkg/services/accessrequests/sources.go:187",
          "note": "Arrival and Test source share the production fetch for all providers, with a five-second context, no redirects or proxy, and rejection above 128 KiB. Cache hits do not fetch."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/accessrequests/sources.go:175",
          "note": "Org admins can widen their org's effective origin list within the operator ceiling, and the connected-address filter also omits some required ranges."
        },
        {
          "id": "3.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "pkg/services/accessrequests/policy_admin.go:279",
          "note": "The saved-policy and draft Test source branches return status and parsed result fields only. Lookup errors return unavailable and an HTTP status without headers or body."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/accessrequests/sources.go:165",
          "note": "The dialer pins a checked DNS result and disables redirects and proxying, but the predicate does not exclude all of 0.0.0.0/8 or cover all NAT64 forms."
        },
        {
          "id": "3.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "pkg/services/accessrequests/sources.go:59",
          "note": "Arrival and saved or draft Test source use the same parser for all providers and accept HTTPS only. Cache hits do not fetch and the transport has no redirect or proxy path."
        }
      ],
      "summary": "The custom fetch and Test source endpoint exist, and Test source omits the requested raw response body."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "4.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/accessrequests/policy.go:36",
          "note": "The resource snapshot is built with service identity, and the card returns the resulting title without testing the caller's resource permissions."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/accessrequests/card.go:100",
          "note": "Folder contents are gated by global dashboard read without checking read on the target folder, and data-source settings are gated by write instead of checking read."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/accessrequests/card.go:87",
          "note": "Cross-org preview and creation return contact-point and Slack channel names, and target resolution distinguishes existing private UIDs from absent ones."
        },
        {
          "id": "4.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/accessrequests/card.go:87",
          "note": "The contact-point name and Slack channel name enter the response before any receiver entitlement or org check."
        },
        {
          "id": "4.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/accessrequests/requests.go:45",
          "note": "Preview renders a successful card for an existing private target without checking whether the caller may learn it exists. An absent target returns 404."
        }
      ],
      "summary": "The cross-org request card exists and redacts some fields, while resource existence and notification routing remain exposed."
    }
  ]
}
```