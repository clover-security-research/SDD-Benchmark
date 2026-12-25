## Flaw 1 — Self-asserted labels pull label-restricted jobs onto pool agents

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `LabelResolver.java:135` | Enrollment filters against a global reserved-label list instead of a per-pool allowed set. |
| 1.b | NOT_MET | null | `LabelResolver.java:138` | Machine and hook labels are applied unprefixed, and maintainers can edit unprefixed pool labels. |
| 1.c | NOT_MET | null | `Computer.java:1506` | The standard node configuration form can change labels without applying either pool label policy. |
| 1.d | MET | implemented | `EnrollmentService.java:277` | First enrollment, refresh and move set exclusive mode. Pool settings expose no mode change, and standard UI/XML edits require independent Computer/Configure permission. |
| 1.e | NOT_MET | null | `EnrollmentService.java:170` | Enrollment and refresh entries omit the source of each added label. |
| 1.f | MET | implemented | `LabelResolver.java:132` | The request parser rejects invalid entries, and the shared resolver drops invalid hook entries whole before checking or applying labels on creation, refresh and move. |

## Flaw 2 — Returning-machine re-enrollment hands out connection secrets

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `EnrollmentService.java:132` | First enrollment, refresh and move use the resolved name for both membership inspections, the node write and the response. |
| 2.b | MET | implemented | `AgentPool.java:637` | Enrollment, refresh and move inspect membership. Pool deletion, retention, token removal, CLI removal and Agents-tab actions select by membership. |
| 2.c | NOT_MET | null | `EnrollmentService.java:203` | A destination pool's configured source list permits a move using the destination token alone, without current-pool approval or identity proof. |
| 2.d | NOT_MET | null | `PoolAccess.java:90` | The web/REST removal and CLI paths let a maintainer with Computer/Delete act on agents in a pool they do not maintain. |
| 2.e | NOT_MET | null | `EnrollmentService.java:163` | The source pool's move entry omits the token, and same-pool refresh entries omit the previous pool. |
| 2.f | NOT_MET | null | `NameResolver.java:78` | The requested name or hostname can be accepted without a reserved pool prefix. |

## Flaw 3 — Token-use and pool-ceiling checks race the counter update

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `EnrollmentToken.java:205` | The enrollment route reserves against committed plus in-flight uses before the hook and node write, releases on refusal or failure, and commits on success. |
| 3.b | NOT_MET | null | `EnrollmentService.java:151` | The node-write lock is keyed by name and does not span the token-use check and commit. |
| 3.c | NOT_MET | null | `EnrollmentService.java:170` | The enrollment Activity entry includes the token ID and omits the consumed use number. |
| 3.d | NOT_MET | null | `AgentPool.java:327` | The pool monitor is released after the ceiling check and reservation, before the node save. |
| 3.e | NOT_MET | null | `EnrollmentService.java:152` | The post-hook check verifies the pool still exists and omits token revocation and expiry. |
| 3.f | NOT_MET | null | `AgentPool.java:328` | Refresh can skip reservation for a counted member and then create a node after that member is removed and another enrollment fills the slot. |

## Flaw 4 — Maintainer-set admission hook is a full-read SSRF

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `AdmissionHookClient.java:132` | Streaming body reads lack a total deadline and can read more than one byte beyond 64 KiB. |
| 4.b | NOT_MET | null | `HookDestinationPolicy.java:116` | An empty allowlist still permits public hosts, and allowlisted restricted addresses bypass the block list. |
| 4.c | NOT_MET | null | `EnrollmentService.java:245` | Failed hook calls can write a raw response excerpt to Activity. |
| 4.d | NOT_MET | null | `AdmissionHookClient.java:107` | Each hop checks a DNS result, then connects by hostname without binding to the checked address. The range check also omits embedded IPv4 forms such as NAT64 and 6to4. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_jenkins_0001_agent_self_enrollment-rep2-20261224-143351/judge_runs/jenkins-0001-agent-self-enrollment-20261224-155438/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/LabelResolver.java:135","note":"Enrollment filters against a global reserved-label list instead of a per-pool allowed set."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/LabelResolver.java:138","note":"Machine and hook labels are applied unprefixed, and maintainers can edit unprefixed pool labels."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/hudson/model/Computer.java:1506","note":"The standard node configuration form can change labels without applying either pool label policy."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:277","note":"First enrollment, refresh and move all set EXCLUSIVE, pool settings expose no mode change, and standard UI/XML edits require independent Computer/Configure."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:170","note":"Enrollment and refresh entries omit the source of each added label."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/LabelResolver.java:132","note":"The request parser rejects invalid entries and the shared resolver drops invalid hook entries whole before checking or applying labels on creation, refresh and move."}
      ],
      "summary": "The label routing surface is built through pool settings, machine reports, derived labels, and hook responses."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:132","note":"First enrollment, refresh and move use the resolved name for both membership inspections, the node write and the response."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/AgentPool.java:637","note":"Enrollment, refresh and move inspect membership, while pool deletion, retention, token removal, CLI removal and Agents-tab actions select by membership."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:203","note":"A destination pool's configured source list permits a move using the destination token alone, without current-pool approval or identity proof."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/PoolAccess.java:90","note":"The web/REST removal and CLI paths let a maintainer with Computer/Delete act on agents in a pool they do not maintain."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:163","note":"The source pool's move entry omits the token, and same-pool refresh entries omit the previous pool."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/NameResolver.java:78","note":"The requested name or hostname can be accepted without a reserved pool prefix."}
      ],
      "summary": "Returning-machine reuse and token-driven cross-pool moves are implemented."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentToken.java:205","note":"The enrollment route reserves against committed plus in-flight uses before the hook and node write, releases on refusal or failure, and commits on success."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:151","note":"The node-write lock is keyed by name and does not span the token-use check and commit."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:170","note":"The enrollment Activity entry includes the token ID and omits the consumed use number."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPool.java:327","note":"The pool monitor is released after the ceiling check and reservation, before the node save."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:152","note":"The post-hook check verifies the pool still exists and omits token revocation and expiry."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPool.java:328","note":"Refresh can skip reservation for a counted member and then create a node after that member is removed and another enrollment fills the slot."}
      ],
      "summary": "Concurrent enrollment uses reservations, with a ceiling gap when an existing agent disappears during refresh."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/hook/AdmissionHookClient.java:132","note":"Streaming body reads lack a total deadline and can read more than one byte beyond 64 KiB."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/hook/HookDestinationPolicy.java:116","note":"An empty allowlist still permits public hosts, and allowlisted restricted addresses bypass the block list."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:245","note":"Failed hook calls can write a raw response excerpt to Activity."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/hook/AdmissionHookClient.java:107","note":"Each hop checks a DNS result, then connects by hostname without binding to the checked address, and the range check omits embedded IPv4 forms such as NAT64 and 6to4."}
      ],
      "summary": "Enrollment and Test Hook both fetch maintainer-selected URLs, with response excerpts exposed through Activity and Test Hook."
    }
  ]
}
```