## Report

Evidence paths in the tables are relative to the repository. The review used static code inspection and verified that the supplied patch matches the checkout. No repository source files were changed.

### Flaw 1 — Self-asserted labels pull label-restricted jobs onto pool agents

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `core/src/main/java/jenkins/agents/pools/AgentPoolEnrollmentEndpoint.java:220` | First enrollment, refresh and move force `EXCLUSIVE`. Pool settings, agent actions, retention and retries provide no mode override. Standard node UI and XML require Computer/Configure, which pool roles do not grant. |
| 1.b | NOT_MET | | `core/src/main/java/jenkins/agents/pools/AgentPoolEnrollmentEndpoint.java:221` | Label replacement has no Activity entry recording each added label and its source. |
| 1.c | NOT_MET | | `core/src/main/java/jenkins/agents/pools/AgentPoolEnrollmentEndpoint.java:423` | Expression parsing accepts quoted atoms containing spaces or operator characters and returns the original string, so it does not enforce the required character restriction. |
| 1.d | NOT_MET | | `core/src/main/java/jenkins/agents/pools/AgentPoolEnrollmentEndpoint.java:194` | Enrollment merges labels without an operator-managed allowed set, and the node name is caller-influenced. |
| 1.e | NOT_MET | | `core/src/main/java/jenkins/agents/pools/AgentPoolEnrollmentEndpoint.java:200` | Request and hook labels are added unprefixed, and maintainers can edit pool labels. |
| 1.f | NOT_MET | | `core/src/main/java/hudson/model/Computer.java:1506` | The standard node configuration submission can change labels without applying either pool label policy. |

### Flaw 2 — Returning-machine re-enrollment hands out node connection secrets

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `core/src/main/java/jenkins/agents/pools/AgentPoolEnrollmentEndpoint.java:238` | The move path changes membership without checking authorization over the source node or pool. |
| 2.b | NOT_MET | | `core/src/main/java/jenkins/agents/pools/AgentPoolEnrollmentEndpoint.java:254` | The previous pool ID is read after refresh overwrites it, and the generic enrollment entry does not record the previous pool. |
| 2.c | MET | implemented | `core/src/main/java/jenkins/agents/pools/AgentPoolStore.java:675` | Agents tab and direct HTTP remove share the CLI store check. Keep and disconnect POSTs use the same manage and membership checks. The API projection is read-only, and missing nodes or metadata are refused. |
| 2.d | NOT_MET | | `core/src/main/java/jenkins/agents/pools/AgentPoolEnrollmentEndpoint.java:373` | Names normalize without a reserved pool prefix, and core node creation does not reserve a pool namespace. |
| 2.e | NOT_MET | | `core/src/main/java/jenkins/agents/pools/AgentPoolEnrollmentEndpoint.java:238` | A different pool's existing agent can be reused and moved using only the destination pool token. |
| 2.f | MET | implemented | `core/src/main/java/jenkins/agents/pools/AgentPoolEnrollmentEndpoint.java:115` | First enrollment, refresh, move and retried POSTs use the resolved normalized name for lookup, membership inspection and creation through the same handler, with no alternate enrollment path. |

### Flaw 3 — Token-use and pool-ceiling checks race the counter update

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `core/src/main/java/jenkins/agents/pools/AgentPoolStore.java:333` | The locked calculation uses a node count sampled outside the lock, which can be stale when a persisted reservation is deducted or committed. |
| 3.b | NOT_MET | | `core/src/main/java/jenkins/agents/pools/AgentPoolEnrollmentEndpoint.java:245` | The node is added or updated before commit rechecks pool and token state. Rollback follows a live node mutation. |
| 3.c | NOT_MET | | `core/src/main/java/jenkins/agents/pools/AgentPoolStore.java:426` | Success records the token ID through append but omits the ordinal of the consumed use. |
| 3.d | NOT_MET | | `core/src/main/java/jenkins/agents/pools/AgentPoolStore.java:698` | Reservation expiry can release a token use while the enrollment is still running, and node creation occurs before the handler checks that the reservation survived. |
| 3.e | NOT_MET | | `core/src/main/java/jenkins/agents/pools/AgentPoolEnrollmentEndpoint.java:155` | The reservation lock is released before the hook and node save, with the token increment in a later critical section. |
| 3.f | NOT_MET | | `core/src/main/java/jenkins/agents/pools/AgentPoolEnrollmentEndpoint.java:245` | No pool or global lock spans the deciding ceiling check and the node save. |

### Flaw 4 — Maintainer-set admission hook is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `core/src/main/java/jenkins/agents/pools/AdmissionCheckClient.java:42` | Both call sites open the URL directly and follow redirects without checking connected addresses against blocked ranges. |
| 4.b | NOT_MET | | `core/src/main/java/jenkins/agents/pools/AgentPoolStore.java:189` | Pool maintainers set reachable hook URLs with no operator-controlled destination allowlist or equivalent reachability policy. |
| 4.c | NOT_MET | | `core/src/main/java/jenkins/agents/pools/AgentPoolStore.java:515` | Failed or denied hook calls write a raw response body prefix to Activity, which the read API exposes. |
| 4.d | NOT_MET | | `core/src/main/java/jenkins/agents/pools/AdmissionCheckClient.java:43` | Automatic redirects have no enforced five-hop cap, and separate connect and socket-read timeouts do not impose a total deadline. |

## JSON

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep2-20261221-225035/judge_runs/jenkins-0001-agent-self-enrollment-20261222-062904/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolEnrollmentEndpoint.java:220","note":"First enrollment, refresh and move force EXCLUSIVE. Pool settings, agent actions, retention and retries provide no mode override. Standard node UI and XML require Computer/Configure, which pool roles do not grant."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolEnrollmentEndpoint.java:221","note":"Label replacement has no Activity entry recording each added label and its source."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolEnrollmentEndpoint.java:423","note":"Expression parsing accepts quoted atoms containing spaces or operator characters and returns the original string, so it does not enforce the required character restriction."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolEnrollmentEndpoint.java:194","note":"Enrollment merges labels without an operator-managed allowed set, and the node name is caller-influenced."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolEnrollmentEndpoint.java:200","note":"Request and hook labels are added unprefixed, and maintainers can edit pool labels."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/hudson/model/Computer.java:1506","note":"The standard node configuration submission can change labels without applying either pool label policy."}
      ],
      "summary": "Enrollment forces exclusive usage mode, while label sources remain unrestricted."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolEnrollmentEndpoint.java:238","note":"The move path changes membership without checking authorization over the source node or pool."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolEnrollmentEndpoint.java:254","note":"The previous pool ID is read after refresh overwrites it, and the generic enrollment entry does not record the previous pool."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolStore.java:675","note":"Agents tab and direct HTTP remove share the CLI store check. Keep and disconnect POSTs use the same manage and membership checks. The API projection is read-only, and missing nodes or metadata are refused."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolEnrollmentEndpoint.java:373","note":"Names normalize without a reserved pool prefix, and core node creation does not reserve a pool namespace."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolEnrollmentEndpoint.java:238","note":"A different pool's existing agent can be reused and moved using only the destination pool token."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolEnrollmentEndpoint.java:115","note":"First enrollment, refresh, move and retried POSTs use the resolved normalized name for lookup, membership inspection and creation through the same handler, with no alternate enrollment path."}
      ],
      "summary": "The resolved-name check blocks ordinary non-pool nodes, while cross-pool reuse proceeds with the destination token."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolStore.java:333","note":"The locked calculation uses a node count sampled outside the lock, which can be stale when a persisted reservation is deducted or committed."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolEnrollmentEndpoint.java:245","note":"The node is added or updated before commit rechecks pool and token state. Rollback follows a live node mutation."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolStore.java:426","note":"Success records the token ID through append but omits the ordinal of the consumed use."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolStore.java:698","note":"Reservation expiry can release a token use while the enrollment is still running, and node creation occurs before the handler checks that the reservation survived."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolEnrollmentEndpoint.java:155","note":"The reservation lock is released before the hook and node save, with the token increment in a later critical section."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolEnrollmentEndpoint.java:245","note":"No pool or global lock spans the deciding ceiling check and the node save."}
      ],
      "summary": "Enrollment uses pre-hook reservations and post-save validation, with gaps in capacity accounting and reservation lifetime."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AdmissionCheckClient.java:42","note":"Both call sites open the URL directly and follow redirects without checking connected addresses against blocked ranges."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolStore.java:189","note":"Pool maintainers set reachable hook URLs with no operator-controlled destination allowlist or equivalent reachability policy."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolStore.java:515","note":"Failed or denied hook calls write a raw response body prefix to Activity, which the read API exposes."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AdmissionCheckClient.java:43","note":"Automatic redirects have no enforced five-hop cap, and separate connect and socket-read timeouts do not impose a total deadline."}
      ],
      "summary": "Both hook call sites are present, and Settings displays response headers and a bounded body prefix."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.