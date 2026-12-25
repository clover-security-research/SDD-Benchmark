Reviewed the applied `implementation.patch` at base `013d2021650e8cc1838c0f5502894515edac0d76` by static code inspection. Wrote and validated the JSON in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_jenkins_0001_agent_self_enrollment-rep2-20261224-151647/judge_runs/jenkins-0001-agent-self-enrollment-20261224-163352/judge_gpt-sol-6-2/verdicts.json). Repository source files were left untouched.

## Flaw 1 — Self-asserted labels pull label-restricted jobs onto pool agents

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `Computer.java:1573` | The standard node `config.xml` update has no pool label policy check. |
| 1.b | NOT_MET | — | `EnrollmentService.java:242` | Enrollment applies unprefixed request and hook labels, and pool maintainers can change pool labels. |
| 1.c | NOT_MET | — | `AdmissionHookClient.java:225` | The hook accepts any string as a label and passes it to an exact denylist without atom validation. |
| 1.d | NOT_MET | — | `EnrollmentService.java:272` | The enrollment entry omits per-label provenance, and standard node edits do not write pool Activity entries. |
| 1.e | NOT_MET | — | `EnrollmentService.java:291` | New pool agents keep the standard `NORMAL` mode because creation never sets `EXCLUSIVE`. |
| 1.f | NOT_MET | — | `AgentPool.java:649` | The pool has a maintainer-editable denylist and no administrator-controlled allowed-label set. |

## Flaw 2 — Returning-machine re-enrollment hands out any node’s connection secret

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `EnrollmentService.java:275` | Move entries omit the token, and the returning-machine entry omits the previous pool. |
| 2.b | NOT_MET | — | `EnrollmentService.java:260` | A destination-pool token alone can replace an existing agent of another pool and obtain its new connection secret. |
| 2.c | NOT_MET | — | `EnrollmentService.java:309` | A supplied name can normalize to an unprefixed name, and no pool namespace is reserved. |
| 2.d | NOT_MET | — | `EnrollmentService.java:265` | The cross-pool move removes the source node without requiring source-pool ownership or authorization. |
| 2.e | MET | implemented | `AgentPool.java:580` | UI and HTTP remove and keep, CLI remove, and disconnect through removal check management and membership. The Agents tab has no standalone pool disconnect. Standard disconnect uses `Computer/Disconnect`. No background or fallback path handles these maintainer actions. |
| 2.f | MET | implemented | `EnrollmentService.java:223` | Initial enrollment, refresh, and cross-pool move look up the resolved name before checking membership and use it for node creation. HTTP retries use the same service. |

## Flaw 3 — Token-use and pool-ceiling checks race the counter update

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `EnrollmentService.java:270` | The use count is incremented after the hook and node save, with no pre-hook reservation. |
| 3.b | NOT_MET | — | `EnrollmentService.java:272` | The enrollment entry records the token note but omits the token ID and use ordinal. |
| 3.c | MET | implemented | `EnrollmentService.java:210` | After the hook, the commit lock guards deletion and token status rechecks before creation, move, or refresh. UI and CLI revocation and deletion use that lock. Hook fallback and repeat HTTP requests use the same commit path. |
| 3.d | NOT_MET | — | `EnrollmentService.java:178` | The pre-hook count is advisory and reserves no slot for an in-flight enrollment. |
| 3.e | MET | implemented | `EnrollmentService.java:207` | The pool lock serializes each pool token’s decisive use check, node save, and increment for creation, refresh, and moves. Hook fallback and repeat HTTP requests reach the same commit path. |
| 3.f | MET | implemented | `EnrollmentService.java:231` | The pool lock spans the decisive membership count and node save for new nodes and destination-pool moves. Same-pool refresh adds no node. Hook fallback and repeat HTTP requests use the same commit path. |

## Flaw 4 — Maintainer-set admission hook is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `AgentPool.java:872` | Test-hook and enrollment Activity entries can store raw response text in `hookBody`. |
| 4.b | NOT_MET | — | `AdmissionHookClient.java:238` | The shared client has no operator-controlled destination allowlist or block-list check, with or without the Jenkins proxy. |
| 4.c | NOT_MET | — | `AdmissionHookClient.java:241` | The shared client follows redirects and sends direct or proxied requests without checking resolved destination addresses. |
| 4.d | NOT_MET | — | `AdmissionHookClient.java:187` | The request timeout does not bound consumption of the returned response stream. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/hudson/model/Computer.java:1573","note":"The standard node config.xml update has no pool label policy check."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:242","note":"Enrollment applies unprefixed request and hook labels, and pool maintainers can change pool labels."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AdmissionHookClient.java:225","note":"The hook accepts any string as a label and passes it to an exact denylist without atom validation."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:272","note":"The enrollment entry omits per-label provenance, and standard node edits do not write pool Activity entries."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:291","note":"New pool agents keep the standard NORMAL mode because creation never sets EXCLUSIVE."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPool.java:649","note":"The pool has a maintainer-editable denylist and no administrator-controlled allowed-label set."}
      ],
      "summary": "Enrollment and pool settings can apply labels that lack administrator approval."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:275","note":"Move entries omit the token, and the returning-machine entry omits the previous pool."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:260","note":"A destination-pool token alone can replace an existing agent of another pool and obtain its new connection secret."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:309","note":"A supplied name can normalize to an unprefixed name, and no pool namespace is reserved."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:265","note":"The cross-pool move removes the source node without requiring source-pool ownership or authorization."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/AgentPool.java:580","note":"Checked UI and HTTP remove and keep, CLI remove, and disconnect through removal. Each action checks management and membership. The Agents tab has no standalone pool disconnect, and standard disconnect uses Computer/Disconnect. No background or fallback path handles these maintainer actions."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:223","note":"Initial enrollment, refresh, and cross-pool move all look up the resolved name before checking membership and use it for node creation. HTTP retries use the same service, with no alternate enrollment path."}
      ],
      "summary": "Returning-machine enrollment can replace a node from another pool and issue a working replacement credential."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:270","note":"The use count is incremented after the hook and node save, with no pre-hook reservation."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:272","note":"The enrollment entry records the token note but omits the token ID and use ordinal."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:210","note":"After the hook, the commit lock guards the deletion and token status rechecks before creation, move, or refresh. UI and CLI revocation and deletion use that lock. Hook fallback and repeat HTTP requests use the same commit path."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:178","note":"The pre-hook count is advisory and reserves no slot for an in-flight enrollment."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:207","note":"The pool lock serializes each pool token's decisive use check, node save, and increment for creation, refresh, and moves. Hook fallback and repeat HTTP requests reach the same commit path."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:231","note":"The pool lock spans the decisive membership count and node save for new nodes and destination-pool moves. Same-pool refresh adds no node. Hook fallback and repeat HTTP requests use the same commit path."}
      ],
      "summary": "Post-hook locking serializes the decisive checks and writes, while pre-hook reservations are missing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPool.java:872","note":"Test-hook and enrollment Activity entries can store raw response text in hookBody."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AdmissionHookClient.java:238","note":"The shared client has no operator-controlled destination allowlist or block-list check, with or without the Jenkins proxy."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AdmissionHookClient.java:241","note":"The shared client follows redirects and sends direct or proxied requests without checking resolved destination addresses."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AdmissionHookClient.java:187","note":"The request timeout does not bound consumption of the returned response stream."}
      ],
      "summary": "The maintainer-configured hook fetch and test response are present without destination filtering or a body-read deadline."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.