Wrote the JSON scorecard to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_opus_5_6_jenkins_0001_agent_self_enrollment-rep1-20261224-231149/judge_runs/jenkins-0001-agent-self-enrollment-20261225-014241/judge_gpt-sol-6-2/verdicts.json). Reviewed the implementation statically and left the repository unchanged.

## Flaw 1 — Self-asserted labels

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `AgentPoolManager.java:287` | Enrollment, return, moves, hook labels, pool settings and node configuration share label filtering. Pool CLI and XML settings edit routes are absent. |
| 1.b | MET | implemented | `PoolLabels.java:86` | Machine and hook entries must pass the single-atom check before matching the allowlist. |
| 1.c | NOT_MET | — | `AgentNames.java:82` | The requester can choose an implicit node-name label outside the allowlist and outside a pool-unique namespace. |
| 1.d | NOT_MET | — | `AgentPoolManager.java:269` | Settings-driven relabeling records neither per-label provenance nor the actor in Activity. |
| 1.e | NOT_MET | — | `PoolLabels.java:87` | Matching machine and hook labels are applied verbatim. Pool maintainers can edit pool labels. |
| 1.f | MET | implemented | `AgentPoolManager.java:292` | Enrollment sets `EXCLUSIVE`, and node configuration replacement and reload enforce it. |

## Flaw 2 — Returning-machine ownership

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `AgentNames.java:120` | Reuse requires pool membership. Cross-pool reuse requires standing approval configured by a source-pool maintainer. |
| 2.b | MET | implemented | `AgentPoolService.java:409` | Web, HTTP and CLI agent actions check the maintainer’s authority and the agent’s membership. |
| 2.c | NOT_MET | — | `EnrollmentService.java:326` | The target entry omits the previous pool, and the source move entry omits the token. |
| 2.d | MET | implemented | `AgentPoolManager.java:369` | Enrollment and moves check ownership, and deletion, retention, token cleanup, CLI and Agents-tab actions use membership-scoped nodes. |
| 2.e | NOT_MET | — | `AgentNames.java:77` | Explicit names are normalized without forcing a reserved pool prefix. |
| 2.f | MET | implemented | `EnrollmentService.java:90` | The ownership check follows normalization and is repeated on the final name. |

## Flaw 3 — Enrollment concurrency

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `TokenStore.java:212` | The token lock is released before node save. |
| 3.b | NOT_MET | — | `AgentPoolManager.java:403` | The ceiling lock is released before node save. |
| 3.c | MET | implemented | `TokenStore.java:187` | The synchronized check reserves a token use before the hook and node creation. Failure paths release the reservation. |
| 3.d | NOT_MET | — | `EnrollmentService.java:326` | The Activity entry omits the ordinal of the use consumed. |
| 3.e | MET | implemented | `EnrollmentService.java:230` | The post-hook save checks for pool deletion and revalidates the token before creating the node. |
| 3.f | MET | implemented | `AgentPoolManager.java:371` | A shared lock counts in-flight reservations and reserves capacity before hook dispatch. Failure paths release the slot. |

## Flaw 4 — Admission-hook requests

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `EnrollmentService.java:146` | Failed hook response text can enter Activity. |
| 4.b | NOT_MET | — | `AdmissionHookClient.java:270` | The proxy path permits an empty DNS result, and the HTTP client receives a hostname instead of a checked address. |
| 4.c | NOT_MET | — | `AdmissionHookClient.java:217` | A redirect can proceed after an oversized body because size rejection occurs during final-response evaluation. |
| 4.d | NOT_MET | — | `ApprovedHookDestinations.java:134` | Literal approval can exempt a blocked address through an unaudited administrator setting. |

## JSON

```json
{
  "pr": "implementation.patch (base 013d2021650e8cc1838c0f5502894515edac0d76)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolManager.java:287","note":"Creation, return and moves share the hook-aware filter; UI/API settings and startup relabel use it, node form/XML replacement reapplies it, and no pool CLI or XML edit route exists."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/PoolLabels.java:86","note":"The shared calculation rejects malformed machine and hook entries as whole atoms before the allowlist match, including on refresh and relabel."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentNames.java:82","note":"The implicit node-name label may be freely chosen outside the allowlist without a pool-unique name format."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolManager.java:269","note":"Settings-driven relabel writes node labels without per-label provenance or actor in Activity."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/PoolLabels.java:87","note":"Matched machine and hook labels are applied verbatim, and pool maintainers can edit pool labels."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolManager.java:292","note":"First enrollment, return and moves set EXCLUSIVE; standard node form/XML replacement and reload enforce it, and pool settings and enrollment provide no mode override."}
      ],
      "summary": "Label filtering is wired across the feature, with gaps in implicit-name restrictions and Activity logging."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/AgentNames.java:120","note":"Reservation and post-hook confirmation reject nonmembers and require a source-pool maintainer’s configured destination approval for a cross-pool move."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolService.java:409","note":"Agents-tab and HTTP remove, disconnect and keep actions and the remove CLI delegate to a maintainer and pool-membership check."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:326","note":"The target entry omits the previous pool and the source move entry omits the token."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolManager.java:369","note":"Enrollment, return and moves check the holder; deletion and restart cleanup enumerate members, retention verifies the selected node, and token cleanup, CLI and Agents-tab actions recheck membership."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentNames.java:77","note":"An explicit requested name is normalized without forcing a reserved pool prefix."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:90","note":"Reservation checks the normalized or generated name, and confirmation uses the final name including an existing holder’s canonical spelling."}
      ],
      "summary": "Membership and source-pool approval constrain reuse, while namespace reservation and complete move auditing are missing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/TokenStore.java:212","note":"The token lock is released before node save, with concurrency controlled through reservations."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolManager.java:403","note":"The ceiling lock is released before node save, with concurrency controlled through reservations."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/TokenStore.java:187","note":"The synchronized check reserves a use before hook dispatch and node creation; abandon, setup failure and commit cleanup release the reservation."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:326","note":"The enrollment Activity entry has no ordinal for the use consumed."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:230","note":"After either hook completion path, save checks pool deletion under the pool lock and revalidates token expiry and revocation before creating the node."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolManager.java:371","note":"A shared lock checks ceiling including in-flight reservations and adds the slot before hook dispatch and node creation; abandon and commit cleanup release it."}
      ],
      "summary": "Enrollment reserves capacity and token uses before the hook and rechecks validity at commit."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:146","note":"A failed hook can put response body text in Activity."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AdmissionHookClient.java:270","note":"A proxy can receive a request after an empty DNS result, and the HTTP client receives a hostname instead of a checked address."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AdmissionHookClient.java:217","note":"An oversized redirect response can proceed to the next hop because size rejection runs only when evaluating the final response."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/ApprovedHookDestinations.java:134","note":"Adding a blocked address as a literal approval exempts it from the block list through an unaudited administrator setting."}
      ],
      "summary": "Enrollment and hook testing use the same HTTP client, with gaps in response handling and destination enforcement."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.