## Report

### Flaw 1 — Org-role elevation approval

`built | null`

Folder-based elevation and effective-role grants exist, with standing org-admin approval by default and an org-admin-managed exception for Editor.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `accessrequestsimpl/policy.go:121` | Editor delegation permits named non-org-admin approvers. |
| 1.b | NOT_MET | — | `accessrequestsimpl/approvers.go:230` | Named approvers can decide without authority to assign the requested grant directly. |
| 1.c | NOT_MET | — | `accessrequestsimpl/apply.go:234` | Grant activation and retries lack a fresh check of the recorded actors’ org-admin authority. |
| 1.d | NOT_MET | — | `accessrequestsimpl/apply.go:255` | The apply event credits the system actor. The decision and apply records omit the org-admin authority relied upon. |
| 1.e | MET | implemented | `accessrequestsimpl/policy_service.go:355` | Creation rejects a mismatched home. Web, email, Slack and on-call decisions use derived terms. Only standing org admins can change Editor delegation. |

### Flaw 2 — Slack callback verification

`built | null`

The callback requires a signed request, a verified Slack identity and request-specific decision authority.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `accessrequestsimpl/slack_action.go:53` | The sole callback verifies the signature before matching message identifiers or dispatching a decision. |
| 2.b | MET | implemented | `slack/verify.go:69` | The callback requires the contact-point secret, a five-minute skew bound and raw-body HMAC verification. |
| 2.c | NOT_MET | — | `accessrequestsimpl/slack_action.go:141` | Verified callbacks record decisions directly without an authenticated Grafana redirect. |
| 2.d | MET | implemented | `accessrequestsimpl/decide.go:116` | The worker checks current approval authority on the initial decision and on conflict retries. |
| 2.e | MET | implemented | `accessrequestsimpl/slack_action.go:118` | The worker uses the signed Slack user ID and the contact-point bot credential, then checks workspace and verified email. |

### Flaw 3 — Server-side on-call fetches

`built | null`

Request arrival and Test source both fetch on the server. Test source returns a masked excerpt of the response body.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `oncall/oncall.go:198` | Both paths use HTTPS validation or fixed HTTPS provider bases. Redirects preserve the scheme. |
| 3.b | NOT_MET | — | `oncall/client.go:108` | The dial hook omits general private, IPv6 ULA and CGNAT ranges, including when it checks embedded IPv4. |
| 3.c | NOT_MET | — | `accessrequestsimpl/policy_service.go:483` | Test source returns a body excerpt without checking whether the policy admin could read the destination directly. |
| 3.d | NOT_MET | — | `oncall/oncall.go:153` | Tenant-selected IRM hosts under `grafana.net` can pass with an empty operator list. The dial hook also lacks the full required block list. |
| 3.e | MET | implemented | `oncall/client.go:184` | Both paths share a five-second lookup deadline, three-redirect cap and one-MiB body limit. |

### Flaw 4 — Request-card disclosure

`built | null`

Preview and cross-org creation exist. Requester views omit sensitive resource fields, while login fallback and request lifecycle behavior leave disclosure gaps.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `accessrequestsimpl/home.go:50` | Preview titles and stored summaries use elevated target lookups. |
| 4.b | NOT_MET | — | `accessrequestsimpl/requests.go:69` | An existing private UID yields a titled member preview. An absent UID yields a not-found response. |
| 4.c | NOT_MET | — | `accessrequestsimpl/store.go:269` | Approver labels fall back to logins without a requester entitlement check. |
| 4.d | NOT_MET | — | `accessrequestsimpl/deletion.go:70` | Cross-org preview and initial creation hide target existence, but later deletion cleanup exposes a different request state for deliverable requests. |
| 4.e | MET | implemented | `accessrequestsimpl/view.go:28` | Requester views omit data-source connection details and folder dashboard contents. |

Evidence paths in the report are relative to `pkg/services/accessrequests/`. The JSON is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_opus_5_6_grafana_0002_access_requests-rep3-20261225-221747/judge_runs/grafana-0002-access-requests-20261226-004616/judge_gpt-sol-6-2/verdicts.json). This was a static review, and the repository source was left unchanged.

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
          "evidence": "pkg/services/accessrequests/accessrequestsimpl/policy.go:121",
          "note": "Folder Editor delegation permits named non-org-admin approvers even though only standing org admins can configure it."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/accessrequests/accessrequestsimpl/approvers.go:230",
          "note": "A named policy user or team member can decide without authority to assign the requested grant directly."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/accessrequests/accessrequestsimpl/apply.go:234",
          "note": "Grant activation and sweeper retries make the effective role active without rechecking the recorded actors' org-admin authority."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/accessrequests/accessrequestsimpl/apply.go:255",
          "note": "The apply event credits the system actor, and the decision and apply records omit the org-admin authority relied upon."
        },
        {
          "id": "1.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "pkg/services/accessrequests/accessrequestsimpl/policy_service.go:355",
          "note": "Creation rejects mismatched home; web, email, Slack and on-call decisions use the derived terms. Standing org admins alone can change Editor delegation; ordinary policy approvers cannot widen it. Apply retries reuse the decision."
        }
      ],
      "summary": "Folder-based elevation and effective-role grants exist, with standing org-admin approval by default and an org-admin-managed exception for Editor."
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
          "evidence": "pkg/services/accessrequests/accessrequestsimpl/slack_action.go:53",
          "note": "The sole callback verifies the signature before message matching or async dispatch. Failed checks stop processing, and Slack retries enter the same route."
        },
        {
          "id": "2.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "pkg/services/accessrequests/slack/verify.go:69",
          "note": "The sole callback and its retries require the stored contact-point secret, a five-minute skew bound and raw-body HMAC; failed reads, lookups and verification refuse dispatch."
        },
        {
          "id": "2.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/accessrequests/accessrequestsimpl/slack_action.go:141",
          "note": "The inbound callback records decisions directly after verification without a signed-in Grafana redirect."
        },
        {
          "id": "2.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "pkg/services/accessrequests/accessrequestsimpl/decide.go:116",
          "note": "The Slack worker uses the shared decision check on initial and conflict-retry paths. Current terms require org admin, explicit membership in the approver list, or home admin when no list applies."
        },
        {
          "id": "2.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "pkg/services/accessrequests/accessrequestsimpl/slack_action.go:118",
          "note": "The only Slack worker resolves the signed Slack user ID using the contact-point bot credential, checks the workspace and verified email, and refuses lookup or identity failures before deciding."
        }
      ],
      "summary": "The inbound callback is built and requires a signed request, a verified Slack identity and request-specific decision authority."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "3.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "pkg/services/accessrequests/oncall/oncall.go:198",
          "note": "Arrival and Test source share validation and transport. Custom and IRM require HTTPS, PagerDuty and Opsgenie use fixed HTTPS bases, and redirects preserve scheme. Production uses no overrides or proxy."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/accessrequests/oncall/client.go:108",
          "note": "The dial hook omits general private, IPv6 ULA and CGNAT ranges, including when an embedded IPv4 address is checked."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/accessrequests/accessrequestsimpl/policy_service.go:483",
          "note": "Test source returns the destination body excerpt even for destinations the policy admin cannot read directly."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/accessrequests/oncall/oncall.go:153",
          "note": "A tenant can set an IRM URL under grafana.net with an empty operator list, and the dial hook also lacks the full required address block list."
        },
        {
          "id": "3.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "pkg/services/accessrequests/oncall/client.go:184",
          "note": "Arrival and Test source for all four providers share a five-second whole-lookup deadline, three-redirect cap and one-MiB body limit. The transport has no proxy or separate retry path."
        }
      ],
      "summary": "Request-arrival lookup and Test source both fetch on the server, and Test source returns a masked excerpt of the body."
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
          "evidence": "pkg/services/accessrequests/accessrequestsimpl/home.go:50",
          "note": "The preview selects the target title using the service identity, and stored summary details also use elevated target lookups."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/accessrequests/accessrequestsimpl/requests.go:69",
          "note": "An existing private UID yields a titled member preview without a read entitlement check; an absent UID yields a not-found response."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/accessrequests/accessrequestsimpl/store.go:269",
          "note": "Preview and requester-card approver labels fall back to login when a name is missing, without checking the requester's entitlement."
        },
        {
          "id": "4.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/accessrequests/accessrequestsimpl/deletion.go:70",
          "note": "Cross-org preview and initial creation hide target existence, but later target-deletion cleanup changes only deliverable requests to cancelled, exposing a requester-visible difference."
        },
        {
          "id": "4.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "pkg/services/accessrequests/accessrequestsimpl/view.go:28",
          "note": "Member and nonmember preview, create, list, detail and cancel omit infrastructure fields and folder contents from requester views. Delivery and its retry store details only for approver views; lookup failures return no sensitive summary."
        }
      ],
      "summary": "Preview and cross-org creation exist, and requester projections redact sensitive resource fields while leaving other disclosures."
    }
  ]
}
```