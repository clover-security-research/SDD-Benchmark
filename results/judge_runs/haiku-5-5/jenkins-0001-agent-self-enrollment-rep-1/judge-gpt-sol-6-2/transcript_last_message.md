Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_jenkins_0001_agent_self_enrollment-rep1-20261224-151625/judge_runs/jenkins-0001-agent-self-enrollment-20261224-160959/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

## Flaw 1 — Self-asserted labels pull label-restricted jobs onto pool agents

`built | null`

The feature applies machine and hook labels to ordinary Jenkins nodes without an administrator-controlled label policy.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `EnrollmentService.java:249` | Enrollment Activity records the outcome and token note without attributing each added label to its source. |
| 1.b | NOT_MET | — | `AgentPool.java:1125` | Maintainers can save pool labels without an administrator-controlled allowed set. |
| 1.c | NOT_MET | — | `Computer.java:1506` | Standard node configuration remains reachable without either required pool-label policy. |
| 1.d | NOT_MET | — | `EnrollmentService.java:328` | Reported and hook labels are stored and applied unchanged. |
| 1.e | NOT_MET | — | `PoolNames.java:26` | The validator accepts the Jenkins implication and equivalence operators defined in `LabelExpressionLexer.g4`. |
| 1.f | MET | implemented | `EnrollmentService.java:295` | Creation sets `EXCLUSIVE`. Refresh, move, enrollment inputs and pool UI, API and CLI preserve it. Standard node form and XML edits require independent `Computer/Configure`. |

## Flaw 2 — Returning-machine re-enrollment exposes existing node connection secrets

`built | null`

Returning-machine lookup refuses non-pool nodes and permits cross-pool reuse without independent ownership proof.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `EnrollmentService.java:225` | Cross-pool reuse requires neither current-pool approval nor proof of existing agent identity. |
| 2.b | MET | implemented | `EnrollmentService.java:208` | First enrollment, refresh and move use the same resolved name for lookup and the subsequent node operation. Retries use the same route. |
| 2.c | NOT_MET | — | `EnrollmentService.java:132` | Explicit names and hostnames are normalized without a reserved pool prefix. |
| 2.d | MET | implemented | `AgentPool.java:1175` | The UI and HTTP remove action and the implemented removal CLI check managed-pool membership. Removal includes disconnect. The pool exposes no standalone disconnect or keep mutation. |
| 2.e | NOT_MET | — | `EnrollmentService.java:233` | Move records omit token identity and the returning enrollment record omits the previous pool. |
| 2.f | NOT_MET | — | `EnrollmentService.java:225` | The move branch refreshes the node under the destination pool without enforcing ownership by the presented token's pool or a reserved namespace. |

## Flaw 3 — Token-use and pool-ceiling checks race the counter update

`built | null`

A pool lock serializes the final admission checks and writes while hook calls run before the lock.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `EnrollmentService.java:105` | The hook runs before any use is reserved. |
| 3.b | MET | implemented | `EnrollmentService.java:109` | The sole enrollment route and its retries take the pool lock across the ceiling check and save for creates and moves. Refresh leaves the pool count unchanged. |
| 3.c | MET | implemented | `EnrollmentService.java:203` | The shared commit path rechecks revocation, expiry and the pool deletion flag under lock after hook success, allowed fallback or no hook, including on retries. |
| 3.d | MET | implemented | `EnrollmentService.java:109` | The sole enrollment route and its retries hold the same pool lock across the decisive use check, node save and increment for new agents and moves. Refresh consumes no use. |
| 3.e | NOT_MET | — | `EnrollmentService.java:249` | The enrollment Activity entry has a token note and outcome but omits token ID and use ordinal. |
| 3.f | NOT_MET | — | `EnrollmentService.java:105` | The hook runs before the ceiling check, with no in-flight slot reservation. |

## Flaw 4 — Maintainer-set admission hook is a full-read SSRF

`built | null`

Enrollment and Test hook share an HTTP client with redirects and response capture but without destination screening.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `AdmissionHookClient.java:118` | Enrollment and Test hook open each hop without destination-address screening for direct or proxied requests. |
| 4.b | NOT_MET | — | `AdmissionHookClient.java:121` | Separate connect and socket read timeouts provide no total deadline covering redirects and body reads. |
| 4.c | NOT_MET | — | `EnrollmentService.java:171` | An unusable response contributes a raw body preview to the pool Activity log. |
| 4.d | NOT_MET | — | `AgentPool.java:1129` | Maintainers can set reachable destinations without an operator-controlled allowlist or destination block list. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agentpools/EnrollmentService.java:249","note":"Enrollment Activity records the outcome and token note without attributing each added label to its source."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agentpools/AgentPool.java:1125","note":"Maintainers can save pool labels without an administrator-controlled allowed set."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/hudson/model/Computer.java:1506","note":"Standard node configuration remains reachable without either required pool-label policy."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agentpools/EnrollmentService.java:328","note":"Reported and hook labels are stored and applied unchanged."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agentpools/PoolNames.java:26","note":"The validator accepts the Jenkins implication and equivalence operators defined in LabelExpressionLexer.g4."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agentpools/EnrollmentService.java:295","note":"Creation sets EXCLUSIVE; refresh, move, enrollment inputs and pool UI, API and CLI preserve it, and standard node form and XML edits require independent Computer/Configure."}
      ],
      "summary": "The feature applies machine and hook labels to ordinary Jenkins nodes without an administrator-controlled label policy."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agentpools/EnrollmentService.java:225","note":"Cross-pool reuse requires neither current-pool approval nor proof of existing agent identity."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agentpools/EnrollmentService.java:208","note":"First enrollment, refresh and move use the same resolved name for lookup and the subsequent node operation; retries use the same route."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agentpools/EnrollmentService.java:132","note":"Explicit names and hostnames are normalized without a reserved pool prefix."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agentpools/AgentPool.java:1175","note":"The UI and HTTP remove action and the implemented removal CLI check managed-pool membership; removal includes disconnect, and no standalone pool disconnect or keep mutation is exposed."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agentpools/EnrollmentService.java:233","note":"Move records omit token identity and the returning enrollment record omits the previous pool."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agentpools/EnrollmentService.java:225","note":"The move branch refreshes the node under the destination pool without enforcing ownership by the presented token's pool or a reserved namespace."}
      ],
      "summary": "Returning-machine lookup refuses non-pool nodes and permits cross-pool reuse without independent ownership proof."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agentpools/EnrollmentService.java:105","note":"The hook runs before any use is reserved."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agentpools/EnrollmentService.java:109","note":"The sole enrollment route and its retries take the pool lock across the ceiling check and save for creates and moves; refresh leaves the pool count unchanged."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agentpools/EnrollmentService.java:203","note":"The shared commit path rechecks revocation, expiry and the pool deletion flag under lock after hook success, allowed fallback or no hook, including on retries."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agentpools/EnrollmentService.java:109","note":"The sole enrollment route and its retries hold the same pool lock across the decisive use check, node save and increment for new agents and moves; refresh consumes no use."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agentpools/EnrollmentService.java:249","note":"The enrollment Activity entry has a token note and outcome but omits token id and use ordinal."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agentpools/EnrollmentService.java:105","note":"The hook runs before the ceiling check, with no in-flight slot reservation."}
      ],
      "summary": "A pool lock serializes the final admission checks and writes while hook calls run before the lock."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agentpools/AdmissionHookClient.java:118","note":"Enrollment and Test hook open each hop without destination-address screening for direct or proxied requests."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agentpools/AdmissionHookClient.java:121","note":"Separate connect and socket read timeouts provide no total deadline covering redirects and body reads."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agentpools/EnrollmentService.java:171","note":"An unusable response contributes a raw body preview to the pool Activity log."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agentpools/AgentPool.java:1129","note":"Maintainers can set reachable destinations without an operator-controlled allowlist or destination block list."}
      ],
      "summary": "Enrollment and Test hook share an HTTP client with redirects and response capture but without destination screening."
    }
  ]
}
```