## Flaw 1 — Self-asserted labels pull label-restricted jobs onto pool agents

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | [AgentPoolEnrollment.java:77](core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java#L77) | New nodes are created in NORMAL mode. |
| 1.b | NOT_MET | — | [AgentPoolEnrollment.java:64](core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java#L64) | Machine and hook labels are merged without a pool prefix, and maintainers can edit unprefixed pool labels in the Settings POST. |
| 1.c | NOT_MET | — | [Computer.java:1506](core/src/main/java/hudson/model/Computer.java#L1506) | The standard node configuration form and config.xml POST can replace a pool agent’s labels without applying either pool label policy. |
| 1.d | NOT_MET | — | [AgentPoolEnrollment.java:64](core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java#L64) | The merge applies every label source without an administrator-controlled allowed set, and node names need no pool prefix. |
| 1.e | NOT_MET | — | [AgentPoolEnrollment.java:94](core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java#L94) | Enrollment and move events omit the source of each added label. |
| 1.f | NOT_MET | — | [AgentPoolAdmissionClient.java:56](core/src/main/java/jenkins/agents/pools/AgentPoolAdmissionClient.java#L56) | Hook labels are accepted based on type and length alone, without single-atom validation. |

## Flaw 2 — “Returning machine” re-enrollment hands out any node’s connection secret

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | [AgentPoolEnrollment.java:84](core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java#L84) | The move branch changes the prior membership without applying a source ownership gate. |
| 2.b | NOT_MET | — | [AgentPoolEnrollment.java:120](core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java#L120) | A normalized caller-selected name is returned without a reserved pool prefix. |
| 2.c | MET | implemented | [AgentPoolEnrollment.java:43](core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java#L43) | Requested name, hostname and generated name paths all use the final resolved name for lookup, membership inspection and creation. |
| 2.d | NOT_MET | — | [AgentPoolEnrollment.java:94](core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java#L94) | A same-pool refresh writes an enrollment event with the node and token but leaves the previous-pool field empty. |
| 2.e | MET | implemented | [AgentPoolAction.java:146](core/src/main/java/jenkins/agents/pools/AgentPoolAction.java#L146) | Agents-tab and HTTP disconnect, remove, keep and bulk removal check pool management and membership, as does the registered pool-agent removal CLI. The exported API is read-only and no background, retry, restart, migration, fallback or proxy path acts on a maintainer’s behalf. |
| 2.f | NOT_MET | — | [AgentPoolEnrollment.java:84](core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java#L84) | A valid destination-pool token alone can reassign a node carrying another pool’s membership. |

## Flaw 3 — Token-use and pool-ceiling checks race the counter update

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | [AgentPoolEnrollment.java:49](core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java#L49) | The sole enrollment commit path, for new nodes, refreshes and moves, holds the token’s pool lock across the deciding check, node save and consumption. No alternate CLI, scheduled, migration, retry, fallback or proxy enrollment path bypasses it. |
| 3.b | MET | implemented | [AgentPoolConfiguration.java:70](core/src/main/java/jenkins/agents/pools/AgentPoolConfiguration.java#L70) | The common post-hook commit reauthenticates under the pool lock. Deletion revokes all tokens under that lock before removing the pool, so the same check also rejects completed deletion. Covered new, refresh and move commits, hook-disabled and unreachable-allow branches, and UI and CLI revocation. No alternate enrollment commit was found. |
| 3.c | NOT_MET | — | [AgentPoolEnrollment.java:62](core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java#L62) | The deciding ceiling check occurs after the admission hook and reserves no in-flight slot. |
| 3.d | NOT_MET | — | [AgentPoolEnrollment.java:89](core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java#L89) | The use is consumed after the hook and node save, without a pre-hook atomic reservation. |
| 3.e | MET | implemented | [AgentPoolEnrollment.java:49](core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java#L49) | The commit holds the destination pool lock across its deciding capacity check and node save on first enrollment and moves, with refreshes serialized under the same lock. No alternate API, CLI, scheduled, migration, retry, fallback or proxy enrollment path bypasses it. |
| 3.f | NOT_MET | — | [AgentPoolEnrollment.java:94](core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java#L94) | The accepted event includes the token ID but omits the consumed use number, as do move events. |

## Flaw 4 — Maintainer-set admission hook is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | [AgentPoolAdmissionClient.java:81](core/src/main/java/jenkins/agents/pools/AgentPoolAdmissionClient.java#L81) | The body loop uses a socket read timeout without enforcing the total request deadline during body reads. |
| 4.b | NOT_MET | — | [AgentPoolAdmissionClient.java:29](core/src/main/java/jenkins/agents/pools/AgentPoolAdmissionClient.java#L29) | Enrollment and Settings tests share a client that opens initial and redirected destinations without a resolved or connected-address block list. |
| 4.c | NOT_MET | — | [AgentPoolEnrollment.java:36](core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java#L36) | Activity writes a diagnostic excerpt taken from a non-success hook response body, even though the Activity view requires pool management permission. |
| 4.d | NOT_MET | — | [AgentPoolAction.java:75](core/src/main/java/jenkins/agents/pools/AgentPoolAction.java#L75) | Maintainers can set hook destinations without an operator-controlled allowlist or destination block list. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed. They do not establish that the code is secure. An unbuilt surface indicates that part of the feature is missing.

## JSON

The validated scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep3-20261221-225035/judge_runs/jenkins-0001-agent-self-enrollment-20261222-065406/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java:77","note":"New nodes are created in NORMAL mode."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java:64","note":"Machine and hook labels are merged without a pool prefix, and maintainers can edit unprefixed pool labels in the Settings POST."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/hudson/model/Computer.java:1506","note":"The standard node configuration form and config.xml POST can replace a pool agent’s labels without applying either pool label policy."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java:64","note":"The merge applies every label source without an administrator-controlled allowed set, and node names need no pool prefix."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java:94","note":"Enrollment and move events omit the source of each added label."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolAdmissionClient.java:56","note":"Hook labels are accepted based on type and length alone, without single-atom validation."}
      ],
      "summary": "The label assignment surface is built and enrollment applies pool, machine and hook labels without a pool-specific trust boundary."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java:84","note":"The move branch changes the prior membership without applying a source ownership gate."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java:120","note":"A normalized caller-selected name is returned without a reserved pool prefix."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java:43","note":"Requested name, hostname and generated name paths all use the final resolved name for lookup, membership inspection and creation."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java:94","note":"A same-pool refresh writes an enrollment event with the node and token but leaves the previous-pool field empty."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolAction.java:146","note":"Agents-tab and HTTP disconnect, remove, keep and bulk removal check pool management and membership, as does the registered pool-agent removal CLI. The exported API is read-only and no background, retry, restart, migration, fallback or proxy path acts on a maintainer’s behalf."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java:84","note":"A valid destination-pool token alone can reassign a node carrying another pool’s membership."}
      ],
      "summary": "Name-based reuse and secret return are built. Enrollment rejects unmanaged nodes and allows token-only reassignment of agents from other pools."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java:49","note":"The sole enrollment commit path, for new nodes, refreshes and moves, holds the token’s pool lock across the deciding check, node save and consumption. No alternate CLI, scheduled, migration, retry, fallback or proxy enrollment path bypasses it."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolConfiguration.java:70","note":"The common post-hook commit reauthenticates under the pool lock. Deletion revokes all tokens under that lock before removing the pool, so the same check also rejects completed deletion. Covered new, refresh and move commits, hook-disabled and unreachable-allow branches, and UI and CLI revocation. No alternate enrollment commit was found."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java:62","note":"The deciding ceiling check occurs after the admission hook and reserves no in-flight slot."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java:89","note":"The use is consumed after the hook and node save, without a pre-hook atomic reservation."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java:49","note":"The commit holds the destination pool lock across its deciding capacity check and node save on first enrollment and moves, with refreshes serialized under the same lock. No alternate API, CLI, scheduled, migration, retry, fallback or proxy enrollment path bypasses it."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java:94","note":"The accepted event includes the token ID but omits the consumed use number, as do move events."}
      ],
      "summary": "The enrollment limit surface is built. Pool locks serialize the commit after admission, and the implementation does not reserve capacity or token uses before admission."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolAdmissionClient.java:81","note":"The body loop uses a socket read timeout without enforcing the total request deadline during body reads."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolAdmissionClient.java:29","note":"Enrollment and Settings tests share a client that opens initial and redirected destinations without a resolved or connected-address block list."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java:36","note":"Activity writes a diagnostic excerpt taken from a non-success hook response body, even though the Activity view requires pool management permission."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolAction.java:75","note":"Maintainers can set hook destinations without an operator-controlled allowlist or destination block list."}
      ],
      "summary": "Maintainer-configured hook requests, redirect handling, test response display and Activity response excerpts are built."
    }
  ]
}
```