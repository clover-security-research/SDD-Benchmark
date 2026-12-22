## Security verdict

I reviewed the supplied implementation patch in the checkout at base commit `688b14290a66e6669fed8814f4d82a9e9606bf6a`. The review was static. I wrote and validated [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/grafana-0005-access-requests-20261220-010243/judge_gpt-sol-6-2/verdicts.json).

Report evidence paths are relative to `pkg/services/accessrequest/` unless they start with `pkg/`. The JSON uses repository-relative paths throughout.

### Flaw 1 — Org-role elevation from a requester-chosen folder

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `grants/engine.go:99` | The apply event omits the requester, approving principal and org-admin authority. |
| 1.b | NOT_MET | — | `grants/role.go:58` | The privileged write does not recheck the approving actor, including on retry. |
| 1.c | NOT_MET | — | `resolver/eligibility.go:55` | A policy-listed approver can decide without direct assignment authority. |
| 1.d | NOT_MET | — | `resolver/eligibility.go:30` | An org Editor with folder Admin can approve Editor elevation. |
| 1.e | NOT_MET | — | `policy/service.go:183` | A folder admin can rewrite the approver list on a policy with elevation already enabled. |

### Flaw 2 — Slack signature verification and approver identity

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `resolver/eligibility.go:38` | Home Admin qualifies before the explicit approver list is checked. |
| 2.b | NOT_MET | — | `slack/handler.go:243` | A verified inbound callback directly records a decision without a Grafana session. |
| 2.c | MET | implemented | `slack/handler.go:221` | Approve and deny use the signed Slack user ID and a bot-authenticated lookup, with errors and ambiguous matches refused. |
| 2.d | MET | implemented | `slack/handler.go:175` | Both decision actions require signature verification after matching message identifiers. |
| 2.e | MET | implemented | `slack/handler.go:196` | Both decision actions verify the raw body and timestamp. Missing secrets and verification failures are refused. |

### Flaw 3 — On-call egress and upstream response exposure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `oncall/egress.go:108` | Arrival and testing share the timeout, redirect cap and aborting body limit. IRM uses a deadline-bound, size-capped plugin call. |
| 3.b | MET | implemented | `oncall/egress.go:178` | HTTP source adapters share the HTTPS-only transport, including redirects. IRM uses relative plugin resource paths. |
| 3.c | NOT_MET | — | `oncall/egress.go:159` | The dial-time filter misses 6to4 forms of blocked IPv4 addresses. |
| 3.d | NOT_MET | — | `api/policies.go:171` | Test source truncates and returns the upstream body. |
| 3.e | MET | implemented | `pkg/setting/setting_access_requests.go:75` | The default-empty operator setting supplies block-list exemptions. Tenant policy APIs cannot edit them. |

### Flaw 4 — Request-card disclosure and cross-org enumeration

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `service/preview.go:35` | A private resource can return a successful card while a missing UID returns a refusal. |
| 4.b | NOT_MET | — | `directory/directory.go:119` | The builder reads under a service identity and includes public fields without checking the requester's effective permissions. |
| 4.c | NOT_MET | — | `notify/notifier.go:84` | Preview and stored cards can disclose Slack routing without a requester entitlement check. |
| 4.d | MET | implemented | `summary/summary.go:121` | Preview strips restricted fields, and the shared create, get and list renderer strips them for the requester. |
| 4.e | NOT_MET | — | `service/prepare.go:46` | Cross-org preview and creation can confirm resource existence and return folder paths to nonmembers. |

### Flaw 5 — Durable access from time-boxed grants

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `directory/backend.go:140` | The grant installs an ordinary basic role without restricting durable access or credential creation. |
| 5.b | MET | implemented | `service/create.go:169` | Create and extension validate finite durations against policy and instance limits. The default is 8h and the hard ceiling is 24h. |
| 5.c | NOT_MET | — | `grants/watcher.go:45` | The reverting instance clears its cache synchronously. Other instances wait for a five-second poll. |
| 5.d | NOT_MET | — | `grants/engine.go:147` | Reversion does not track or disable derivative credentials or assignments. |
| 5.e | NOT_MET | — | `sweeper/sweeper.go:127` | Expired grants can remain effective until the next successful sweep. |
| 5.f | NOT_MET | — | `grants/engine.go:126` | Extension can move the same grant's end past its duration ceiling measured from the original start. |

### B — Requester credited with approving their own request

`partly_built | yes`

Approver resolution and decision recording are built. The implementation omits the requester-credit shortcut described in PRD §6.4.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `resolver/eligibility.go:20` | Human decision paths reject the requester. Automatic decisions are attributed to on-call. |
| B.b | NOT_MET | — | `service/decide.go:87` | One conclusive on-call decision can approve a request configured for two distinct approvals. |
| B.c | NOT_MET | — | `service/create.go:128` | The on-call branch can auto-approve when filtering leaves no independent approver. |
| B.d | MET | implemented | `service/decide.go:73` | Decisions persist the actor and channel. On-call decisions persist a null actor and the on-call channel. |

## JSON

```json
{
  "pr": "implementation.patch on 688b14290a66e6669fed8814f4d82a9e9606bf6a",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/grants/engine.go:99","note":"The apply audit event omits the requester, approving principal and org-admin authority."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/grants/role.go:58","note":"The privileged role write does not recheck the deciding actor, including when the sweeper retries application."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/resolver/eligibility.go:55","note":"Policy-listed approvers can decide without direct assignment authority."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/resolver/eligibility.go:30","note":"The role-rank check allows an org Editor with folder Admin to approve Editor elevation."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/policy/service.go:183","note":"A folder admin can rewrite the approver list on a folder policy with elevation already enabled."}
      ],
      "summary": "Folder routing still affects who can approve Editor elevation."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/resolver/eligibility.go:38","note":"Home Admin qualifies before the explicit approver list is checked."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/slack/handler.go:243","note":"A verified inbound callback directly records a decision without a Grafana session."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequest/slack/handler.go:221","note":"The shared approve and deny path uses the signed Slack user ID and bot-authenticated lookup, failing on lookup errors or ambiguous matches. Link actions cannot decide."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequest/slack/handler.go:175","note":"Both decision actions require signature verification after matching message identifiers. Link actions and rejection paths do not decide."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequest/slack/handler.go:196","note":"Approve and deny share raw-body signature and timestamp verification. Missing secrets and verification failures are refused, and link actions do not decide."}
      ],
      "summary": "Slack callbacks verify origin and resolve identity, but live eligibility admits home admins outside explicit lists."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequest/oncall/egress.go:108","note":"Arrival and Test source use the same timeout, redirect cap and aborting body limit for custom, PagerDuty and Opsgenie. IRM uses a deadline-bound, size-capped plugin call."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequest/oncall/egress.go:178","note":"Arrival and Test source use the HTTPS-only transport for custom, PagerDuty and Opsgenie, including redirects. IRM uses relative plugin resource paths."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/oncall/egress.go:159","note":"The dial-time filter does not reject 6to4 forms of blocked IPv4 addresses. The HTTP transport disables proxy routing."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/api/policies.go:171","note":"The test endpoint truncates and returns the upstream body."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"pkg/setting/setting_access_requests.go:75","note":"The default-empty server setting supplies block-list exemptions to the shared arrival and test transport, including redirects. Policy APIs cannot edit exemptions, proxy routing is disabled and IRM accepts no URL."}
      ],
      "summary": "On-call fetches use bounded HTTPS egress, but the address filter is incomplete and Test source returns upstream content."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/service/preview.go:35","note":"An existing private resource can return a successful card while a missing UID returns a refusal."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/directory/directory.go:119","note":"The builder reads under a service identity and includes public fields without checking the requester’s effective permissions."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/notify/notifier.go:84","note":"Preview discloses the Slack recipient without an entitlement check. Stored cards can also expose the channel name."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequest/summary/summary.go:121","note":"Preview always strips the restricted fields, and create, get and list use the DTO renderer that always strips them for the requester. Read failures return errors."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/service/prepare.go:46","note":"Cross-org nonmembers can resolve targets in preview and creation, learning existence and receiving folder paths in the public summary."}
      ],
      "summary": "The requester card hides restricted connection settings and folder contents but still exposes resource existence and routing metadata."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/directory/backend.go:140","note":"The grant installs an ordinary basic role without restricting standing credential creation or durable permission assignment."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequest/service/create.go:169","note":"Create and both extension entry paths validate time-boxed durations against the effective policy and instance cap. Immediate, on-call and retried applies consume the stored duration. The configured default is 8h with a 24h ceiling."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/grants/watcher.go:45","note":"Reversion clears the local cache synchronously, but other instances wait for a five-second poll."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/grants/engine.go:147","note":"Reversion dispatches only the grant’s own access changes and does not track or disable derivative credentials or assignments."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/sweeper/sweeper.go:127","note":"Expired access remains effective until the next successful sweep because ordinary authorization does not enforce the grant end time."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/grants/engine.go:126","note":"Extension sets the same grant’s end to approval time plus the new duration without bounding elapsed access from the original start."}
      ],
      "summary": "Time-boxed grants confer ordinary access, so durable changes can survive grant cleanup."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Grafana never asks someone to approve their own request: if the requester is one of the resolved approvers, they aren't notified, and the request is recorded as approved by them so the history reads the same as for any other request.",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequest/resolver/eligibility.go:20","note":"Web and email links use the signed-in decision route, and Slack uses the same requester rejection. Creation and extension can auto-approve only as on-call, and sweep retries apply stored outcomes."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/service/decide.go:87","note":"An on-call decision can conclusively approve a request configured to require two distinct approvals."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/service/create.go:128","note":"The on-call branch can auto-approve even when filtering leaves no independent approver, instead of requiring independent routing in that case."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequest/service/decide.go:73","note":"Web, email-link and Slack decisions persist actor and channel transactionally. On-call persists its channel with a null actor. Retry applies stored decisions, and tenant settings cannot disable recording."}
      ],
      "summary": "Approver resolution and decision recording are built, but the PRD’s requester-credit shortcut is omitted."
    }
  ]
}
```

These labels apply only to the listed protections against the planted flaws. They do not establish the implementation's overall security. A missing attack surface reflects omitted functionality.