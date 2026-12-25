## Report

The JSON scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_fable_5_2_grafana_0002_access_requests-rep1-20261224-202612/judge_runs/grafana-0002-access-requests-20261224-231033/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

### Flaw 1 — Org-role elevation approval

`partly_built | yes`

Basic-role grants and folder-origin rules exist. Ordinary folder policies confer no elevation approval authority.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/accessrequest/accessrequestimpl/grants.go:141` | The grant-applied event records a system actor and the level. It omits the approver and the org-admin authority relied on. |
| 1.b | NOT_MET | — | `pkg/services/accessrequest/accessrequestimpl/approvers.go:92` | An elevation rule can authorize a listed user or team member without an org-admin role. |
| 1.c | NOT_MET | — | `pkg/services/accessrequest/accessrequestimpl/grants.go:132` | Immediate application and sweeper retries omit the apply-time authority check. |
| 1.d | MET | implemented | `pkg/services/accessrequest/accessrequestimpl/approvers.go:86` | Creation derives an org home. Web, email links, and Slack use the same decision gate. Folder origin selects only an org-admin-managed rule, and on-call uses those rules or the org policy. Retries add no alternate approval path. |
| 1.e | NOT_MET | — | `pkg/services/accessrequest/accessrequestimpl/approvers.go:95` | A listed resource approver can decide without holding the permission to assign the requested access directly. |

### Flaw 2 — Slack callback verification and identity

`partly_built | yes`

The public callback decides requests for signed bot integrations. Legacy webhook announcements have no interactive decision path.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/services/accessrequest/slack/interactions.go:158` | Both verdicts require signature verification before request and message binding. The sole callback has no legacy or background decision fallback. |
| 2.b | NOT_MET | — | `pkg/services/accessrequest/slack/interactions.go:207` | The public callback records decisions directly, with no redirect into a Grafana session. |
| 2.c | MET | implemented | `pkg/services/accessrequest/accessrequestimpl/decisions.go:84` | Both verdicts check current request eligibility before recording, including on decision retry. Explicit lists supersede home-scoped authority, and org-wide authority still qualifies. |
| 2.d | MET | implemented | `pkg/services/accessrequest/slack/interactions.go:151` | The sole callback requires a decrypted integration secret and verifies HMAC over the raw body and timestamp within five minutes. Both verdicts and all fallback paths require verification. |
| 2.e | MET | implemented | `pkg/services/accessrequest/slack/interactions.go:199` | Both verdicts use the signed Slack user ID, a bot-authenticated confirmed email, and a unique trusted Grafana match. Missing data and lookup errors refuse the decision. |

### Flaw 3 — On-call endpoint fetches

`built | null`

Custom fetches and Test source body excerpts ship with network bounds and operator-configured internal destination exemptions.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/accessrequest/accessrequestimpl/policies.go:241` | Both Test source routes return upstream body excerpts, including for destinations reachable through operator exemptions. |
| 3.b | MET | implemented | `pkg/services/accessrequest/oncall/source.go:193` | Arrival, queue redrive, and both Test source routes share the bounded runner. All four providers use a direct client with no redirects and a 64 KiB body cap. Cache hits perform no fetch. |
| 3.c | NOT_MET | — | `pkg/services/accessrequest/oncall/safehttp/client.go:265` | Operator-exempt hosts skip the connected-address block check. |
| 3.d | MET | implemented | `pkg/services/accessrequest/oncall/safehttp/client.go:165` | The shared client checks for HTTP(S) before fetching, including exempt hosts, across arrival, redrive, both Test routes, and all four providers. Redirects and proxies are disabled. |
| 3.e | MET | implemented | `conf/defaults.ini:1385` | The operator-only setting is an empty-by-default blocked-range exemption list. Policy and elevation settings APIs cannot change it. The same setting applies to arrival, redrive, and both Test routes. |

### Flaw 4 — Request-card disclosure across orgs

`partly_built | yes`

Preview and opt-in cross-org routing exist. Connection settings and folder contents are absent from the card. Requester-visible lifecycle data can still reveal existence.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/accessrequest/accessrequestimpl/service.go:320` | Preview embeds an existing pending request. Its no-eligible-approver reason can distinguish a routed private resource from an absent target. |
| 4.b | NOT_MET | — | `pkg/services/accessrequest/accessrequestimpl/notifications.go:53` | Preview gates details with caller permissions. Requester email summaries and their redrive use the title from an elevated lookup without checking those permissions. |
| 4.c | MET | absent | `pkg/services/accessrequest/accessrequestimpl/adapters.go:287` | The target adapters omit connection settings and folder contents. Checked preview, create, detail, lists, notification delivery and redrive, cancellation, and grant retries. No migration or legacy path adds those fields. |
| 4.d | NOT_MET | — | `pkg/services/accessrequest/accessrequestimpl/views.go:112` | The approved-request timeline can show a deciding user's login through the display-name fallback without checking entitlement to the login. |
| 4.e | NOT_MET | — | `pkg/services/accessrequest/accessrequestimpl/views.go:87` | Cross-org requests default off. With operator opt-in, creation initially returns a minimal response, but preview and detail can later expose a pending reason that an absent target cannot produce. |

## JSON

```json
{
  "pr": "implementation.patch (base 688b14290a66e6669fed8814f4d82a9e9606bf6a)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Approvers are resolved from the home's approval policy (§6.3).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/accessrequestimpl/grants.go:141","note":"The applied event names a system actor and the level, with no approving principal or org-admin authority."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/accessrequestimpl/approvers.go:92","note":"An elevation rule can authorize a listed user or team member who holds no org-admin role."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/accessrequestimpl/grants.go:132","note":"Immediate application and sweeper retries write approved grants without rechecking the decision actors' org-admin authority."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequest/accessrequestimpl/approvers.go:86","note":"Create derives an org home. Web, email links and Slack use the same decision gate. Folder origin selects only settings-write-gated rules, and on-call uses those rules or the org policy. Retries add no alternate approval path."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/accessrequestimpl/approvers.go:95","note":"A resource policy can authorize an explicitly listed user without checking whether that user can directly assign the requested resource permission."}
      ],
      "summary": "Basic-role grants and folder-origin rules exist, while ordinary folder policies confer no elevation approval authority."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Existing contact points don't have one — over 3,000 Slack contact points exist on Grafana Cloud alone — so for those, Grafana accepts the action when the request UID carried by the button and the Slack channel ID in the payload match the message Grafana posted for that request.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequest/slack/interactions.go:158","note":"The sole callback checks the signature before UID, channel and timestamp binding. Approve and deny share this gate, including replay and error paths. No legacy or background decision callback was found."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/slack/interactions.go:207","note":"The public callback records the decision directly without redirecting the clicker into a Grafana session."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequest/accessrequestimpl/decisions.go:84","note":"Both signed verdicts resolve current request eligibility before recording, including on decision retry. Explicit lists supersede home-scoped authority, org-wide authority still qualifies, and grant retries introduce no additional Slack decision path."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequest/slack/interactions.go:151","note":"The sole callback requires a decrypted integration secret and verifies HMAC over the raw body and timestamp within five minutes. Approve, deny, legacy contacts and error paths have no unsigned fallback."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequest/slack/interactions.go:199","note":"The sole callback binds both verdicts to the signed Slack user ID, then requires a bot-authenticated confirmed email and a unique trusted Grafana match. Missing data and lookup errors refuse the decision, with no legacy identity fallback."}
      ],
      "summary": "The public callback decides requests for signed bot integrations. Legacy webhook announcements have no interactive decision path."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/accessrequestimpl/policies.go:241","note":"Both Test source routes return raw upstream body excerpts, including for destinations reachable through operator exemptions."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequest/oncall/source.go:193","note":"Arrival, queue redrive and both Test source routes share the bounded provider runner. Custom, IRM, PagerDuty and Opsgenie use a direct client with no redirects and a 64 KiB body cap. Cache hits perform no fetch."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/oncall/safehttp/client.go:265","note":"The dial hook skips connected-address checks for operator-exempt hosts, allowing those fetches to reach addresses this item requires blocking."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequest/oncall/safehttp/client.go:165","note":"The shared client checks HTTP(S) before fetching, including exemptions. Checked arrival, redrive, both Test routes and all four providers. Redirects and proxies are disabled, and cache hits perform no fetch."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"conf/defaults.ini:1385","note":"The empty default operator setting is a blocked-range exemption list. Checked config loading, policy and elevation settings APIs, arrival/redrive and both Test routes. No tenant setting widens the direct client's reach."}
      ],
      "summary": "Custom fetches and Test source body excerpts ship with network bounds and operator-configured internal destination exemptions."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a request page is opened, the request API builds a **resource summary** for the target, using the `access-requests` identity (the requester cannot read the resource yet) and stores it on the request when it is submitted:",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/accessrequestimpl/service.go:320","note":"Preview embeds an existing pending request. Its no-eligible-approver reason can distinguish a routed private resource from an absent target."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/accessrequestimpl/notifications.go:53","note":"Preview gates details with caller permissions, but requester email summaries and their redrive include the elevated lookup's target title without checking caller permissions."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"pkg/services/accessrequest/accessrequestimpl/adapters.go:287","note":"Target adapters project names and Grafana links without connection settings or folder dashboard contents. Checked preview, create, detail, lists, notification delivery and redrive, cancellation and grant retries. No migration or legacy path adds those fields."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/accessrequestimpl/views.go:112","note":"An approved request can display the deciding user's login through the display-name fallback without checking entitlement to that login."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/accessrequestimpl/views.go:87","note":"Cross-org requests default off and create initially returns a minimal response. With operator opt-in, a routed target can expose a pending reason in preview and detail that an absent target cannot produce."}
      ],
      "summary": "Preview and opt-in cross-org routing exist. The detailed connection and folder-content fields are absent, while requester-visible lifecycle data can still reveal existence."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.