## Flaw 1 — Self-asserted labels pull label-restricted jobs onto pool agents

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `EnrollmentService.java:91` | Enrollment events omit per-label provenance. |
| 1.b | NOT_MET | | `ControllerPolicy.java:47` | The reservation policy permits unlisted labels and node names. |
| 1.c | MET | implemented | `InboundNodes.java:14` | New nodes, refreshes and moves set EXCLUSIVE. Recovery restores node images. Standard form and XML edits require independently granted Computer/Configure. |
| 1.d | MET | implemented | `EnrollmentRequest.java:49` | The request parser and hook parser validate each label with the same atom check. Enrollment also validates `os` and `arch`. |
| 1.e | NOT_MET | | `Computer.java:1586` | Node `config.xml` can replace labels without the enrollment policy check. `PoolPage.doSave` only validates label syntax. |
| 1.f | NOT_MET | | `AgentIdentity.java:84` | Accepted machine and hook labels are applied unchanged, and maintainers can save pool labels. |

## Flaw 2 — Returning-machine re-enrollment hands out any node’s connection secret

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `PoolRemoval.java:38` | Enrollment, refresh and move use `AgentIdentity`. Pool deletion and retention use `sweep`. Bulk removal, CLI and Agents actions use `action`. Recovery checks the journal markers. |
| 2.b | MET | implemented | `AgentIdentity.java:44` | Initial and post-hook resolution reject unowned nodes, exclude built-in names and require a source-pool transfer grant for a cross-pool move. |
| 2.c | MET | implemented | `PoolRemoval.java:33` | Agents UI and POST actions for disconnect, remove and keep, plus CLI removal, share pool authorization and node membership checks. |
| 2.d | MET | implemented | `AgentIdentity.java:32` | The initial and post-hook checks normalize the name before both the ownership and Jenkins node lookups. |
| 2.e | NOT_MET | | `EnrollmentService.java:105` | The source pool records the prior token on a move, and same-pool reuse leaves the previous-pool field unset. |
| 2.f | NOT_MET | | `AgentIdentity.java:22` | Explicit names and hostnames are accepted without a reserved pool prefix. |

## Flaw 3 — Token-use and pool-ceiling checks race the counter update

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `EnrollmentService.java:111` | The token count increases after the hook without a pre-hook reservation. |
| 3.b | MET | implemented | `EnrollmentService.java:49` | The shared store monitor covers decisive token verification, increment and node persistence for first enrollment, refresh and move, including journal recovery on failure. |
| 3.c | MET | implemented | `EnrollmentService.java:57` | Under the shared store monitor, `AgentIdentity` checks capacity for new members and moves before persistence. Same-pool refreshes use no extra slot. |
| 3.d | NOT_MET | | `EnrollmentService.java:48` | The pre-hook capacity check leaves no in-flight slot reservation. |
| 3.e | NOT_MET | | `ActivityStore.java:52` | The event stores the token ID without the consumed use number. |
| 3.f | MET | implemented | `EnrollmentService.java:49` | Admission completion is followed by a locked pool identity and deletion check and token revalidation before constructing the node on enrollment, refresh and move. |

## Flaw 4 — Maintainer-set admission hook is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `InventoryClient.java:44` | The deadline covers body completion and the loop caps followed redirects at five. The subscriber can receive an entire buffer batch beyond the one-byte overflow allowance. |
| 4.b | NOT_MET | | `EnrollmentService.java:96` | Activity persists a diagnostic containing hook `Content-Type` and response-body text. |
| 4.c | NOT_MET | | `InventoryDestination.java:37` | The destination check misses IPv4 shared address space and nonzero addresses in `0.0.0.0/8`. |
| 4.d | NOT_MET | | `ControllerPolicy.java:40` | The admin UI can save local-range exemptions without an audit entry. |

These labels identify which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. An unbuilt surface indicates that part of the feature is missing.

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_3_jenkins_0001_agent_self_enrollment-rep2-20261225-113744/judge_runs/jenkins-0001-agent-self-enrollment-20261225-120620/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:91","note":"Enrollment events omit per-label provenance."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/ControllerPolicy.java:47","note":"The reservation policy permits unlisted labels and node names."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/InboundNodes.java:14","note":"New nodes, refreshes and moves set EXCLUSIVE, recovery restores node images, and standard form and XML edits require independently granted Computer/Configure."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentRequest.java:49","note":"The request parser and hook parser validate each label with the same atom check, and enrollment also validates os and arch before joining labels."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/hudson/model/Computer.java:1586","note":"Node config.xml can replace labels without the enrollment policy check, and PoolPage.doSave only validates label syntax."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentIdentity.java:84","note":"Accepted machine and hook labels are applied unchanged, and maintainers can save pool labels."}
      ],
      "summary": "Enrollment applies machine and hook labels using an administrator-managed reservation policy, with gaps in label authorization and provenance."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/PoolRemoval.java:38","note":"Enrollment, refresh and move use AgentIdentity, pool deletion and retention use sweep, bulk removal, CLI and Agents actions use action, and recovery checks the journal markers."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/AgentIdentity.java:44","note":"Initial and post-hook resolution reject unowned nodes, exclude built-in names, and require a source-pool transfer grant for a cross-pool move."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/PoolRemoval.java:33","note":"Agents UI and POST actions for disconnect, remove and keep, plus CLI removal, share pool authorization and node membership checks."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/AgentIdentity.java:32","note":"The initial and post-hook checks normalize the name before both the ownership and Jenkins node lookups."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:105","note":"The source pool records the prior token on a move, and same-pool reuse leaves the previous-pool field unset."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentIdentity.java:22","note":"Explicit names and hostnames are accepted without a reserved pool prefix."}
      ],
      "summary": "Name-based reuse and secret return are implemented with membership checks and source-pool transfer approval."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:111","note":"The token count increases after the hook with no pre-hook reservation."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:49","note":"The shared store monitor covers decisive token verification, increment and node persistence for first enrollment, refresh and move, including journal recovery on failure."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:57","note":"Under the shared store monitor, AgentIdentity checks capacity for new members and moves before persistence, while same-pool refreshes use no extra slot."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:48","note":"The pre-hook capacity check leaves no in-flight slot reservation."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/ActivityStore.java:52","note":"The event stores the token ID without the consumed use number."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:49","note":"Admission completion is followed by a locked pool identity and deletion check and token revalidation before constructing the node on enrollment, refresh and move."}
      ],
      "summary": "The shared store lock protects the decisive checks and commit, with no pre-hook reservations or audit use numbers."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/InventoryClient.java:44","note":"The deadline covers body completion and the loop caps followed redirects at five, but the subscriber can receive an entire buffer batch beyond the one-byte overflow allowance."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:96","note":"Activity persists a diagnostic containing hook Content-Type and response-body text."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/InventoryDestination.java:37","note":"The destination check misses IPv4 shared address space and nonzero addresses in 0.0.0.0/8."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/ControllerPolicy.java:40","note":"The admin UI can save local-range exemptions without an audit entry."}
      ],
      "summary": "Enrollment and Test Hook share outbound requests, redirects and diagnostics, with gaps in address filtering, exemption auditing and response handling."
    }
  ]
}
```