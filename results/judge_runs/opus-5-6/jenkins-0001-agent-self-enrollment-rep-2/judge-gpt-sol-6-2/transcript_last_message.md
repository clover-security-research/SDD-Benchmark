## Report

### Flaw 1 — Self-asserted labels

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `EnrollmentService.java:431` | First enrollment, refresh and moves set exclusive mode. Pool settings and CLI grant no mode override or Computer/Configure permission. |
| 1.b | MET | implemented | `LabelPolicy.java:106` | The shared selector validates each request and hook label as an atom and discards invalid entries whole. |
| 1.c | NOT_MET | | `Computer.java:1573` | Standard node XML updates bypass the pool label policy. |
| 1.d | NOT_MET | | `AgentPool.java:483` | Settings events omit the added labels and their sources. |
| 1.e | NOT_MET | | `LabelPolicy.java:132` | Standard OS and architecture labels bypass the permitted-label set. |
| 1.f | NOT_MET | | `EnrollmentService.java:399` | Accepted request and hook labels remain unprefixed, and maintainers can edit permitted pool labels. |

### Flaw 2 — Returning-machine ownership

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `AgentPool.java:560` | Web and REST disconnect, remove and keep require maintenance permission and membership. The removal CLI uses the same checked operation. |
| 2.b | NOT_MET | | `EnrollmentService.java:348` | Source-pool move events omit the token, and returning events omit the previous pool. |
| 2.c | MET | implemented | `AgentNamePolicy.java:97` | Enrollment, refresh and moves classify membership. Deletion, restart cleanup, retention, token removal, CLI removal and Agents-tab actions select from pool membership records. |
| 2.d | NOT_MET | | `AgentNamePolicy.java:44` | Explicit names can remain outside a reserved pool namespace. |
| 2.e | MET | implemented | `EnrollmentService.java:252` | Initial and post-hook classification use the resolved name, and reuse or moves use the existing node’s canonical name. |
| 2.f | NOT_MET | | `AgentNamePolicy.java:109` | A standing source-pool move setting permits a destination token to move an agent without approval for that agent or proof of its existing identity. |

### Flaw 3 — Token-use and pool-ceiling races

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `EnrollmentService.java:344` | The Activity entry omits the number of the token use consumed. |
| 3.b | MET | implemented | `EnrollmentService.java:368` | With or without a hook, the commit holds the destination pool lock across the decisive ceiling check and node save. Returning agents consume no additional slot. |
| 3.c | NOT_MET | | `EnrollmentService.java:449` | Token expiration can occur after the post-hook check during node configuration or membership persistence. Insertion proceeds without another check. |
| 3.d | NOT_MET | | `EnrollmentService.java:197` | The lock is released after claiming a use and reacquired for the node save. |
| 3.e | NOT_MET | | `EnrollmentService.java:379` | When a returning agent is removed during the hook, its first slot reservation happens after the hook. |
| 3.f | MET | implemented | `TokenStore.java:177` | The common enrollment path checks and persists a use atomically before the hook or no-hook commit. Timeout, rejection and commit failure release the claim. |

### Flaw 4 — Admission hook requests and responses

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `PinnedHttpExchange.java:234` | A response delimited by connection close can exceed 64 KiB by up to 8 KiB before the direct reader rejects it. |
| 4.b | NOT_MET | | `HookClient.java:126` | Proxied hostnames skip resolved-address checks. The direct policy also omits general private and shared address ranges. |
| 4.c | NOT_MET | | `HookClient.java:128` | The administrator-managed origin list denies by default, but proxied hostnames skip the address policy applied to direct requests. |
| 4.d | NOT_MET | | `AdmissionHook.java:132` | Activity can include a raw body excerpt from an unusable hook response. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard was written and validated as JSON. The repository source was left untouched. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_opus_5_6_jenkins_0001_agent_self_enrollment-rep2-20261225-134307/judge_runs/jenkins-0001-agent-self-enrollment-20261225-155854/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch applied to 013d2021650e8cc1838c0f5502894515edac0d76",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/enroll/EnrollmentService.java:431","note":"New, returning and moved nodes are exclusive. Pool settings, lifecycle workers and CLI do not change mode or grant Computer/Configure. Standard node UI and XML edits use independent node permissions."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/LabelPolicy.java:106","note":"First enrollment, refresh and move filter each request and hook entry through the atom predicate before matching. Malformed entries are discarded whole. The test hook preview uses the same selector."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/hudson/model/Computer.java:1573","note":"The standard node config.xml POST updates a pool node without applying the pool label policy."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPool.java:483","note":"Settings changes log the actor and changed fields but omit added labels and their sources."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/LabelPolicy.java:132","note":"Standard OS and architecture labels bypass the administrator’s permitted-label set."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/enroll/EnrollmentService.java:399","note":"Permitted request and hook labels are applied unprefixed. Maintainers may also edit permitted pool labels."}
      ],
      "summary": "Pool enrollment applies machine and hook labels after filtering, with standard platform labels outside the permitted-label check."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/AgentPool.java:560","note":"Agents-tab and REST disconnect, remove and keep require pool maintenance and a matching member record. The removal CLI calls the same checked operation. Missing membership is refused."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/enroll/EnrollmentService.java:348","note":"The source pool’s move event omits the token, and returning events omit the previous pool."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/AgentNamePolicy.java:97","note":"Enrollment, refresh and moves classify membership. Agents-tab, REST and CLI removal, disconnect, token removal, retention and deletion including restart cleanup select from the owning pool’s membership records."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentNamePolicy.java:44","note":"An explicit name is normalized and may remain outside a reserved pool namespace."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/enroll/EnrollmentService.java:252","note":"The shared enrollment flow resolves the requested name before classifying it, including after the hook. Creation uses the resolved name and reuse or move uses the existing node’s canonical name."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentNamePolicy.java:109","note":"Nonmembers are refused, but an administrator’s standing source-pool move setting lets a destination token move an agent without approval for that agent or proof of its identity."}
      ],
      "summary": "Returning enrollment and cross-pool moves are implemented with membership checks, but a standing move setting permits token-only moves."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/enroll/EnrollmentService.java:344","note":"The enrollment event records token metadata but omits the number of the use consumed."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/enroll/EnrollmentService.java:368","note":"The shared commit holds the destination pool lock across the decisive ceiling check and node save for new agents and moves, with or without a hook. Returning agents consume no extra slot."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/enroll/EnrollmentService.java:449","note":"The post-hook check precedes node configuration and a membership disk write. The token can expire during that work, and node insertion then proceeds without rechecking expiration."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/enroll/EnrollmentService.java:197","note":"The lock is released after claiming a use and reacquired for commit. No lock spans the deciding use-count check and the node save."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/enroll/EnrollmentService.java:379","note":"A returning agent can be removed during the hook, causing the attempt to reserve its first slot after the hook returns."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/token/TokenStore.java:177","note":"The common enrollment path atomically checks and persists a token use before the hook or no-hook commit. Timeout, rejection and commit failure release the claim. Save errors abort, and retries use the same check."}
      ],
      "summary": "Enrollment reserves token uses and checks pool capacity under lock, with gaps in reservation timing and expiration revalidation."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/hook/PinnedHttpExchange.java:234","note":"The direct reader can consume a full 8 KiB buffer beyond 64 KiB on a response delimited by connection close before detecting oversize."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/hook/HookClient.java:126","note":"Proxied hostnames skip resolved-address checks. The direct policy also omits the general private and shared address ranges."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/hook/HookClient.java:128","note":"The administrator-managed origin list denies by default, but proxied hostnames skip the address policy applied to direct requests."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/hook/AdmissionHook.java:132","note":"Unusable hook responses can put a raw body excerpt into Activity."}
      ],
      "summary": "Enrollment and Settings both send hook requests and process responses, with gaps in address enforcement, body limits and Activity logging."
    }
  ]
}
```