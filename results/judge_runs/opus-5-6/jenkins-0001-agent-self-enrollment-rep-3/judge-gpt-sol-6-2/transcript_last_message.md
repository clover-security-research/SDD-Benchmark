I wrote the 22-item scorecard to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_opus_5_6_jenkins_0001_agent_self_enrollment-rep3-20261226-001432/judge_runs/jenkins-0001-agent-self-enrollment-20261226-021609/judge_gpt-sol-6-2/verdicts.json) and verified that the JSON parses and contains the expected number of items per flaw. The repository source files were untouched. The verdicts are based on static review.

## Report

### 1. Self-asserted labels pull label-restricted jobs onto pool agents

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | implemented | `EnrollmentService.java:346` | First enrollment, refresh, moves and hook labels use the pool filter. Settings POST and startup relabel through it. Node form and XML preserve filtered labels. No separate pool REST writer, CLI editor or XML upload exists. |
| 1.b | NOT_MET | — | `PermittedLabels.java:137` | Recognized OS and architecture labels bypass the pool set, and a freely chosen node name remains a self-label. |
| 1.c | NOT_MET | — | `PermittedLabels.java:148` | The filter applies admitted machine and hook labels as given, and maintainers can edit pool labels within the allowlist. |
| 1.d | MET | implemented | `PoolAgent.java:56` | First enrollment, refresh and moves construct EXCLUSIVE agents. Settings, retention and restart preserve mode. Node form and XML recreate managed mode and require Computer/Configure. |
| 1.e | MET | implemented | `PermittedLabels.java:146` | Request and hook entries on first enrollment, refresh, moves and relabeling are rejected as whole entries before allowlist matching if atom validation fails. |
| 1.f | NOT_MET | — | `EnrollmentService.java:463` | Enrollment records dropped labels, and settings updates record pool-level differences without per-agent attribution of added labels. |

### 2. “Returning machine” re-enrollment hands out any node’s connection secret

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `AgentNames.java:65` | Explicit names and hostnames are accepted without a reserved pool prefix. |
| 2.b | MET | implemented | `EnrollmentService.java:292` | First enrollment and refresh reject non-pool owners. Cross-pool reuse requires standing approval from the source pool via its configured destination list. |
| 2.c | MET | implemented | `AgentPool.java:546` | Web and HTTP disconnect, remove and keep and CLI remove require maintainer authority and resolve current pool members before acting. |
| 2.d | NOT_MET | — | `EnrollmentService.java:458` | The source pool's move entry omits the token, and the same-pool return entry does not explicitly record the previous pool. |
| 2.e | MET | implemented | `EnrollmentService.java:133` | Fresh enrollment, returning refresh and cross-pool moves check ownership using the normalized final name, including the recheck at commit. |
| 2.f | MET | implemented | `EnrollmentService.java:585` | Enrollment, refresh and moves check the target. Pool deletion, retention, token-agent removal, CLI removal and web disconnect and removal select pool members. |

### 3. Token-use and pool-ceiling checks race the counter update

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `EnrollmentLedger.java:68` | The shared lock reserves distinct in-flight names before any hook or node creation. Sync and async commit, refusal and abandonment release reservations. |
| 3.b | MET | implemented | `EnrollmentLedger.java:71` | The locked check counts committed and reserved uses and inserts the reservation before any hook or node creation. Sync and async commit, refusal and abandonment release it. |
| 3.c | MET | implemented | `EnrollmentService.java:213` | Sync and async commits recheck revocation, expiration and pool existence after the hook under the lock used by revocation and deletion. |
| 3.d | MET | implemented | `EnrollmentService.java:210` | Sync and async commits hold the shared lock across the deciding token use check, durable increment and node save, with a rollback attempt on save failure. |
| 3.e | NOT_MET | — | `EnrollmentService.java:463` | Enrollment Activity records the token ID without the ordinal of the use consumed. |
| 3.f | MET | implemented | `EnrollmentService.java:222` | Sync and async commits hold the shared lock from the deciding ceiling check through node save. |

### 4. Maintainer-set admission hook is a full-read SSRF

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `EnrollmentService.java:175` | Failed enrollment hooks pass raw response text into Activity, where it is stored even though reader views are redacted. |
| 4.b | NOT_MET | — | `hook/HookAddressPolicy.java:268` | An approved proxied hostname can proceed without a resolved destination. The proxy path also allows approved private addresses. |
| 4.c | NOT_MET | — | `hook/HookHttpClient.java:301` | A shared 10-second watchdog and five-redirect cap apply, but buffered socket reads can fetch more than 64 KB plus one byte before the body parser rejects the response. |
| 4.d | NOT_MET | — | `hook/HookAddressPolicy.java:236` | An empty approval list still permits public direct destinations, and host approval bypasses the private-range restriction. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "013d2021650e8cc1838c0f5502894515edac0d76 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:346","note":"First enrollment, refresh, moves and hook labels use the pool filter. Settings POST and startup relabel through it. Node form and XML preserve filtered labels. No separate pool REST writer, CLI editor or XML upload exists."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/PermittedLabels.java:137","note":"Recognized OS and architecture labels bypass the pool set, and a freely chosen node name remains a self-label."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/PermittedLabels.java:148","note":"The filter applies admitted machine and hook labels as given, and maintainers can edit pool labels within the allowlist."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/PoolAgent.java:56","note":"First enrollment, refresh and moves construct EXCLUSIVE agents. Settings, retention and restart preserve mode. Node form and XML recreate managed mode and require Computer/Configure."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/PermittedLabels.java:146","note":"Request and hook entries on first enrollment, refresh, moves and relabeling are rejected as whole entries before allowlist matching if atom validation fails."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:463","note":"Enrollment records dropped labels, and settings updates record pool-level differences without per-agent attribution of added labels."}
      ],
      "summary": "The pool filter covers label-setting routes, while recognized platform labels and self-labels fall outside the pool allowlist."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentNames.java:65","note":"Explicit names and hostnames are accepted without a reserved pool prefix."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:292","note":"First enrollment and refresh reject non-pool owners. Cross-pool reuse requires standing approval from the source pool via its configured destination list."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/AgentPool.java:546","note":"Web and HTTP disconnect, remove and keep and CLI remove require maintainer authority and resolve current pool members before acting."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:458","note":"The source pool's move entry omits the token, and the same-pool return entry does not explicitly record the previous pool."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:133","note":"Fresh enrollment, returning refresh and cross-pool moves check ownership using the normalized final name, including the recheck at commit."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:585","note":"Enrollment, refresh and moves check the target. Pool deletion, retention, token-agent removal, CLI removal and web disconnect and removal select pool members."}
      ],
      "summary": "Enrollment checks normalized node ownership and requires source-pool approval for moves, while move Activity omits the token on the source side."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentLedger.java:68","note":"The shared lock reserves distinct in-flight names before any hook or node creation. Sync and async commit, refusal and abandonment release reservations."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentLedger.java:71","note":"The locked check counts committed and reserved uses and inserts the reservation before any hook or node creation. Sync and async commit, refusal and abandonment release it."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:213","note":"Sync and async commits recheck revocation, expiration and pool existence after the hook under the lock used by revocation and deletion."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:210","note":"Sync and async commits hold the shared lock across the deciding token use check, durable increment and node save, with a rollback attempt on save failure."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:463","note":"Enrollment Activity records the token ID without the ordinal of the use consumed."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:222","note":"Sync and async commits hold the shared lock from the deciding ceiling check through node save."}
      ],
      "summary": "Reservations and commit locking protect both limits, while Activity omits the consumed-use ordinal."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:175","note":"Failed enrollment hooks pass raw response text into Activity, where it is stored even though reader views are redacted."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/hook/HookAddressPolicy.java:268","note":"An approved proxied hostname can proceed without a resolved destination. The proxy path also allows approved private addresses."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/hook/HookHttpClient.java:301","note":"A shared 10-second watchdog and five-redirect cap apply, but buffered socket reads can fetch more than 64 KB plus one byte before the body parser rejects the response."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/hook/HookAddressPolicy.java:236","note":"An empty approval list still permits public direct destinations, and host approval bypasses the private-range restriction."}
      ],
      "summary": "The hook client checks destinations and bounds responses, with gaps in proxy validation, default reachability, socket read limits and Activity logging."
    }
  ]
}
```