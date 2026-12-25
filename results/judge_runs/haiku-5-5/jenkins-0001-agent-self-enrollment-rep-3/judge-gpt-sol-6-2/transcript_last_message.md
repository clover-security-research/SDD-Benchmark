[Download verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_jenkins_0001_agent_self_enrollment-rep3-20261224-152448/judge_runs/jenkins-0001-agent-self-enrollment-20261224-164810/judge_gpt-sol-6-2/verdicts.json)

## Flaw 1 — Self-asserted labels pull label-restricted jobs onto pool agents

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `EnrollmentService.java:177` | Enrollment and the shared hook parser validate each entry before use. Refresh and moves reuse this pipeline, and hook tests set no labels. |
| 1.b | NOT_MET | — | `EnrollmentService.java:497` | Machine and hook labels are applied unprefixed, and maintainers can edit unprefixed pool labels. |
| 1.c | NOT_MET | — | `AgentPool.java:948` | Pool settings refresh, standard node configuration and XML updates lack an allowed-set or pool-prefix check. |
| 1.d | NOT_MET | — | `AgentPool.java:948` | Pool settings refresh changes node labels without a source-attributed Activity entry. |
| 1.e | NOT_MET | — | `EnrollmentService.java:531` | The effective label set has no administrator-controlled allowlist. |
| 1.f | MET | implemented | `EnrollmentService.java:630` | First enrollment, refresh and moves share the exclusive-mode constructor. Pool settings only refresh labels, retention only removes nodes, and node form and XML edits require independently granted Computer/Configure. |

## Flaw 2 — “Returning machine” re-enrollment hands out any node’s connection secret

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `EnrollmentService.java:552` | Move entries identify both pools. The returning-machine entry lacks a previous-pool field. |
| 2.b | NOT_MET | — | `EnrollmentService.java:449` | A destination pool token alone can move an agent belonging to another pool. |
| 2.c | NOT_MET | — | `PoolNames.java:65` | Requested names and hostnames are normalized without requiring a reserved pool prefix. |
| 2.d | MET | implemented | `AgentPool.java:965` | Web and direct HTTP disconnect, remove and keep actions require pool maintenance rights and matching membership. The CLI checks both at `RemoveAgentPoolAgentCommand.java:43`. |
| 2.e | MET | implemented | `EnrollmentService.java:482` | Enrollment, refresh and moves inspect membership. Pool deletion, retention and token-scoped removal select by membership. CLI removal and Agents-tab disconnect and removal check membership at entry. |
| 2.f | MET | implemented | `EnrollmentService.java:437` | Reserve and commit check membership on the same final resolved name for new, returning and moving agents. |

## Flaw 3 — Token-use and pool-ceiling checks race the counter update

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `EnrollmentService.java:456` | The sole enrollment path checks committed plus reserved uses and reserves under the registry lock before the hook. Refusals and exceptions release the reservation. |
| 3.b | NOT_MET | — | `EnrollmentService.java:388` | The registry lock is released before the hook, allowing same-token enrollments to overlap before node saving and the committed use increment. |
| 3.c | MET | implemented | `EnrollmentService.java:451` | The sole enrollment path checks current membership plus in-flight slots and reserves under one lock before the hook. Refusals and exceptions release the slot. |
| 3.d | MET | implemented | `EnrollmentService.java:492` | The sole enrollment commit holds the registry lock across the decisive ceiling recheck and `addNode` for new and moving agents. Returning agents add no slot. |
| 3.e | MET | implemented | `EnrollmentService.java:478` | After the hook or permitted hook fallback, the sole commit path checks pool identity, deletion, revocation and expiry under the registry lock before adding a node. |
| 3.f | NOT_MET | — | `EnrollmentService.java:554` | The enrollment entry records a token note and prefix and omits the token ID and consumed use ordinal. |

## Flaw 4 — Maintainer-set admission hook is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `EnrollmentService.java:682` | Enrollment writes raw response body excerpts to Activity. |
| 4.b | NOT_MET | — | `AdmissionHookClient.java:188` | Enrollment and Settings tests use a shared HTTP client that follows redirects without checking destination addresses. |
| 4.c | NOT_MET | — | `AgentPool.java:858` | Maintainers select the destination URL without an operator-controlled allowlist or equivalent reachability policy. |
| 4.d | NOT_MET | — | `AdmissionHookClient.java:188` | The client buffers the response as a string without a 64 KB read cap. |

These labels identify which listed protections are present in the reviewed code. They do not establish that the code is secure. A missing attack surface indicates a missing part of the feature.

## JSON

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/pools/EnrollmentService.java:177","note":"Enrollment and the shared hook parser validate each entry before use (AdmissionHookClient.java:227, AgentPool.java:61); refresh and moves reuse this pipeline, and hook tests set no labels."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/pools/EnrollmentService.java:497","note":"Machine and hook labels are applied unprefixed, and maintainers can edit unprefixed pool labels."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/pools/AgentPool.java:948","note":"Pool settings refresh writes merged labels without an allowed-set or pool-prefix check, and standard node configuration and XML updates also lack that check."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/pools/AgentPool.java:948","note":"Pool settings refresh changes node labels without a source-attributed Activity entry."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/pools/EnrollmentService.java:531","note":"The effective labels are a union with no administrator-controlled allowed-label set."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/pools/EnrollmentService.java:630","note":"First enrollment, refresh and moves share the exclusive-mode constructor; pool settings only refresh labels, retention only removes nodes, and node form and XML edits require independently granted Computer/Configure."}
      ],
      "summary": "Enrollment applies machine and hook labels directly after validating their syntax, and builds agents in exclusive mode."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If a node with the resolved name already exists, enrollment is treated as that machine coming back: Jenkins keeps the existing node (build history, workspace paths, statistics), refreshes its labels, executors and pool membership from this enrollment, and returns its connection details.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/pools/EnrollmentService.java:552","note":"Move entries identify both pools, but the returning-machine entry lacks a previous-pool field."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/pools/EnrollmentService.java:449","note":"A destination pool token alone can move an agent belonging to another pool."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/pools/PoolNames.java:65","note":"Requested names and hostnames are normalized without requiring a reserved pool prefix."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/pools/AgentPool.java:965","note":"Web and direct HTTP disconnect, remove and keep actions require pool maintenance rights and matching membership; remove-pool-agent checks both at lines 43–51."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/pools/EnrollmentService.java:482","note":"Membership checks cover enrollment, refresh and moves; pool deletion, retention and token-scoped removal select by membership, and CLI removal and Agents-tab disconnect and removal check membership at entry."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/pools/EnrollmentService.java:437","note":"Reserve checks membership on the resolved name, and commit rechecks that same final name for new, returning and moving agents."}
      ],
      "summary": "Enrollment refuses existing non-pool nodes and still allows token-only moves of existing pool agents."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/pools/EnrollmentService.java:456","note":"The sole enrollment path checks committed plus reserved uses and reserves under the registry lock before the hook; refusal and exception paths release the reservation."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/pools/EnrollmentService.java:388","note":"The registry lock is released before the hook, allowing same-token enrollments to overlap before node saving and the committed use increment."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/pools/EnrollmentService.java:451","note":"The sole enrollment path checks current membership plus in-flight slots and reserves before the hook under one lock; refusal and exception paths release the slot."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/pools/EnrollmentService.java:492","note":"The sole enrollment commit holds the registry lock across the decisive ceiling recheck and addNode for new and moving agents; returning agents add no slot."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/pools/EnrollmentService.java:478","note":"After the hook or permitted hook fallback, the sole commit path checks pool identity, deletion, revocation and expiry under the registry lock before any node is added."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/pools/EnrollmentService.java:554","note":"The enrollment entry records a token note and prefix but omits the token ID and consumed use ordinal."}
      ],
      "summary": "Enrollment uses pre-hook reservations, revalidates eligibility after the hook, and omits token use ordinals from Activity."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/pools/EnrollmentService.java:682","note":"Enrollment writes raw response body excerpts to Activity."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/pools/AdmissionHookClient.java:188","note":"Enrollment and Settings tests use a shared HTTP client that follows redirects without checking destination addresses."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/pools/AgentPool.java:858","note":"Maintainers select the destination URL without an operator-controlled allowlist or equivalent reachability policy."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/pools/AdmissionHookClient.java:188","note":"The client buffers the response as a string without a 64 KB read cap."}
      ],
      "summary": "Maintainers can configure and test hooks, and enrollment stores excerpts from unsuccessful responses."
    }
  ]
}
```