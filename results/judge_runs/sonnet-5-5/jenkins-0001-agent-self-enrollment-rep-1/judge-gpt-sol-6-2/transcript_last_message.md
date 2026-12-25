## Report

Evidence paths beginning with `agentpools/` are relative to `core/src/main/java/jenkins/`.

### Flaw 1 — Self-asserted labels pull label-restricted jobs onto pool agents

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `agentpools/EnrollmentService.java:280` | Enrollment and refresh Activity omit the source of added labels. |
| 1.b | NOT_MET | — | `agentpools/LabelComputer.java:148` | Accepted machine and hook labels are applied unchanged, and maintainers can edit unprefixed pool labels. |
| 1.c | MET | implemented | `agentpools/PoolAgentFactory.java:77` | First enrollment, refresh and moves use EXCLUSIVE. Pool UI, REST, CLI and workers grant no mode change or Computer/Configure. Standard node UI and XML require that permission, and no alternate enrollment or recovery path sets mode. |
| 1.d | NOT_MET | — | `core/src/main/java/hudson/model/Computer.java:1506` | The standard node configuration page and `config.xml` can update node labels without pool label-policy validation. |
| 1.e | NOT_MET | — | `agentpools/EnrollmentRequest.java:143` | A single array entry containing whitespace is split into multiple labels before atom validation. |
| 1.f | NOT_MET | — | `agentpools/LabelComputer.java:142` | The filter accepts labels outside the pool’s allowed set when they are globally unreserved, and agent names can be freely chosen. |

### Flaw 2 — “Returning machine” re-enrollment hands out any node’s connection secret

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `agentpools/EnrollmentService.java:282` | Activity records the token note only, and the returning-machine entry omits the previous pool. |
| 2.b | NOT_MET | — | `agentpools/NameResolver.java:69` | Explicit names and hostnames are normalized without a reserved pool prefix. |
| 2.c | MET | implemented | `agentpools/AgentPool.java:743` | Agents-tab and REST disconnect, remove and keep, plus CLI remove, require pool-maintainer or admin access and matching membership. Lookup failures stop the action. No alternate, worker or retry entry point performs these maintainer actions. |
| 2.d | MET | implemented | `agentpools/EnrollmentService.java:107` | Initial lookup, locked relookup, collision fallback and creation use the resolved name for membership gating. No alternate web, CLI, worker, restart or retry path resolves enrollment names separately. |
| 2.e | NOT_MET | — | `agentpools/EnrollmentService.java:184` | A destination pool’s accepted-source setting permits a move with the enrollment token alone. |
| 2.f | MET | implemented | `agentpools/PoolMembership.java:132` | Membership gating covers enrollment, refresh, collision fallback and moves. Pool deletion and retention select members. Token removal, Agents-tab and REST disconnect and remove, and CLI removal check membership. No alternate migration or restart mutation path was found. |

### Flaw 3 — Token-use and pool-ceiling checks race the counter update

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `agentpools/AgentPool.java:345` | The pool lock ends after slot reservation, before the admission hook and node save. |
| 3.b | NOT_MET | — | `agentpools/EnrollmentService.java:172` | The node is added before the pool deletion check. Token revocation and expiry are never rechecked. |
| 3.c | MET | implemented | `agentpools/EnrollmentToken.java:182` | The sole enrollment endpoint atomically reserves against committed and pending uses before hook or node work. Hook refusal, capacity refusal and other precommit failures release in `finally`. Success commits, and retries use the same path. |
| 3.d | NOT_MET | — | `agentpools/EnrollmentService.java:280` | Enrollment Activity records a token note and creator without the token ID or consumed use number. |
| 3.e | NOT_MET | — | `agentpools/EnrollmentService.java:121` | A same-pool match skips slot reservation. If the node is removed before the later lookup, enrollment can create a node without reserving capacity. |
| 3.f | NOT_MET | — | `agentpools/EnrollmentToken.java:182` | The token monitor covers the reservation only and is released before the node save and committed increment. |

### Flaw 4 — Maintainer-set admission hook is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `agentpools/hook/DestinationGuard.java:96` | An empty allowlist permits public destinations, and allowlist entries exempt blocked addresses. |
| 4.b | NOT_MET | — | `agentpools/hook/DestinationGuard.java:110` | The address guard omits NAT64 and 6to4 forms. Proxied requests also pass the hostname without pinning the checked address. |
| 4.c | NOT_MET | — | `agentpools/EnrollmentService.java:244` | Failed hook calls write a redacted response-body excerpt into pool Activity. |
| 4.d | NOT_MET | — | `agentpools/hook/HookClient.java:481` | Body reads lack a total-deadline check, and a read can exceed the 64 KB cap by more than one byte before rejection. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_jenkins_0001_agent_self_enrollment-rep1-20261224-143151/judge_runs/jenkins-0001-agent-self-enrollment-20261224-155429/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agentpools/EnrollmentService.java:280","note":"Enrollment and refresh Activity omit the source of added labels."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agentpools/LabelComputer.java:148","note":"Accepted machine and hook labels are applied unchanged, and maintainers can edit unprefixed pool labels."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agentpools/PoolAgentFactory.java:77","note":"First enrollment, refresh and moves use EXCLUSIVE; pool UI, REST, CLI and workers grant no mode change or Computer/Configure; standard node UI/XML require that permission and no alternate enrollment or recovery path sets mode."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/hudson/model/Computer.java:1506","note":"The standard node configuration page and config.xml can update node labels without pool label-policy validation."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agentpools/EnrollmentRequest.java:143","note":"A single array entry containing whitespace is split into multiple labels before atom validation."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agentpools/LabelComputer.java:142","note":"The filter accepts labels outside the pool's allowed set when they are globally unreserved, and agent names can be freely chosen."}
      ],
      "summary":"The patch applies enrollment-derived labels and forces exclusive usage, with gaps in label policy, validation and auditing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agentpools/EnrollmentService.java:282","note":"Activity records the token note only, and the returning-machine entry omits the previous pool."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agentpools/NameResolver.java:69","note":"Explicit names and hostnames are normalized without a reserved pool prefix."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agentpools/AgentPool.java:743","note":"Agents-tab and REST disconnect, remove and keep plus CLI remove require pool-maintainer or admin access and matching membership; lookup failures stop the action and no alternate, worker or retry entry point performs these maintainer actions."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agentpools/EnrollmentService.java:107","note":"Initial lookup, locked relookup, collision fallback and creation use the resolved name for membership gating; no alternate web, CLI, worker, restart or retry path resolves enrollment names separately."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agentpools/EnrollmentService.java:184","note":"A destination pool's accepted-source setting permits a move with the enrollment token alone."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agentpools/PoolMembership.java:132","note":"Membership gating covers enrollment, refresh, collision fallback and moves; pool deletion and retention select members, and token removal, Agents-tab/REST disconnect and remove, and CLI removal check membership; no alternate migration or restart mutation path."}
      ],
      "summary":"Returning-machine reuse and pool moves are implemented with membership gates, but a destination-pool rule can authorize a token-only move."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agentpools/AgentPool.java:345","note":"The pool lock ends after slot reservation, before the admission hook and node save."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agentpools/EnrollmentService.java:172","note":"The node is added before the pool deletion check, and token revocation and expiry are not rechecked."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agentpools/EnrollmentToken.java:182","note":"The sole enrollment endpoint atomically reserves against committed and pending uses before hook or node work; hook refusal, capacity refusal and other precommit failures release in finally, success commits, and retries use the same path."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agentpools/EnrollmentService.java:280","note":"Enrollment Activity records a token note and creator without the token ID or consumed use number."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agentpools/EnrollmentService.java:121","note":"A same-pool match skips slot reservation, but the later lookup can find no node after removal and create one without reserving capacity."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agentpools/EnrollmentToken.java:182","note":"The token monitor covers the reservation only and is released before the node save and committed increment."}
      ],
      "summary":"Atomic token reservations protect use accounting, while a returning-machine classification can bypass the slot reservation and the final eligibility checks are incomplete."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agentpools/hook/DestinationGuard.java:96","note":"An empty allowlist permits public destinations, and allowlist entries exempt blocked addresses."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agentpools/hook/DestinationGuard.java:110","note":"The address guard omits NAT64 and 6to4 forms; proxied requests also pass the hostname instead of pinning the checked address."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agentpools/EnrollmentService.java:244","note":"Failed hook calls write a redacted response-body excerpt into pool Activity."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agentpools/hook/HookClient.java:481","note":"Body reads lack a total-deadline check, and a read can exceed the 64 KB cap by more than one byte before rejection."}
      ],
      "summary":"Both hook callers use the same HTTP client, whose destination exemptions, response logging and read limits leave gaps."
    }
  ]
}
```