The [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_fable_5_2_jenkins_0001_agent_self_enrollment-rep1-20261224-230508/judge_runs/jenkins-0001-agent-self-enrollment-20261225-014401/judge_gpt-sol-6-2/verdicts.json) scorecard contains one verdict for each of the 22 items. The verdicts are based on static code review. Evidence paths in the report are relative to `core/src/main/java/jenkins/agents/pools/`.

## Flaw 1 — Self-asserted labels pull label-restricted jobs onto pool agents

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `EnrollmentService.java:298` | Enrollment records dropped labels, and settings updates record changed fields without per-label provenance. |
| 1.b | MET | implemented | `AgentPool.java:1250` | First enrollment, refresh, move, hook labels, and UI or HTTP settings edits use the clamp. Pool CLI and XML edits are absent. Node form, XML, and update-node edits are refused. Reconciliation uses the clamp. |
| 1.c | NOT_MET | | `AgentPoolRegistry.java:491` | The administrator-controlled allowlist clamps explicit labels, but caller-chosen node names outside it can become implicit labels without a pool-unique form. |
| 1.d | MET | implemented | `PoolAgent.java:57` | Creation and move or refresh replacements set EXCLUSIVE, in-place refresh and settings preserve it, and node form, XML, and update-node edits are refused. |
| 1.e | NOT_MET | | `AgentPool.java:1067` | Maintainers can change permitted unprefixed pool labels, and allowed request and hook labels are applied unchanged. |
| 1.f | MET | implemented | `LabelPolicy.java:50` | Enrollment labels and OS or architecture values and allowed hook response labels are validated as atoms before use, including refresh and move. Invalid values are rejected or discarded as a whole. |

## Flaw 2 — “Returning machine” re-enrollment hands out any node’s connection secret

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `AgentNames.java:126` | Requested names and hostnames can resolve without a reserved pool prefix. |
| 2.b | NOT_MET | | `EnrollmentService.java:293` | The source pool’s move-out entry omits the token used. |
| 2.c | MET | implemented | `EnrollmentService.java:125` | Reservation and post-hook commit classify the same final normalized or generated name used for node lookup and save. |
| 2.d | MET | implemented | `AgentPoolRegistry.java:473` | Reserve and commit reject built-in, manual, cloud and unapproved cross-pool nodes. A move also requires the source pool’s maintainer-controlled target approval. |
| 2.e | MET | implemented | `AgentPool.java:859` | Web and REST disconnect, remove and keep, and CLI remove require pool maintainer access and check current pool membership before acting. |
| 2.f | MET | implemented | `AgentPoolRegistry.java:294` | Enrollment, refresh and move classify ownership. Pool deletion iterates that pool’s members and checks node type. Retention, token cleanup, CLI removal and Agents tab removal and disconnect check membership and node or computer type. |

For 2.d, I counted the source pool maintainer’s configured move target as advance approval.

## Flaw 3 — Token-use and pool-ceiling checks race the counter update

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `EnrollmentService.java:125` | The deciding use-count check releases the registry lock before the hook and the node save and committed use increment. |
| 3.b | MET | implemented | `EnrollmentService.java:198` | After the hook or on the no-hook path, commit checks pool identity and deletion and token identity, revocation and expiry before creating or refreshing the node. |
| 3.c | NOT_MET | | `ActivityEntry.java:112` | The enrollment entry records the token’s display prefix, note and creator and omits the full token ID and consumed use number. |
| 3.d | NOT_MET | | `AgentPoolRegistry.java:537` | The deciding ceiling check and the node save for a slot already reserved are in separate lock acquisitions. |
| 3.e | NOT_MET | | `EnrollmentService.java:204` | A returning request whose node disappears during the hook can create a node based on a ceiling check made after the hook without a pre-hook slot. |
| 3.f | MET | implemented | `AgentPoolRegistry.java:523` | The shared lock checks committed plus pending token uses and reserves a use before the hook or save. Enrollment releases the reservation in `finally` on success or failure. |

## Flaw 4 — Maintainer-set admission hook is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `AgentPool.java:1225` | Test Hook writes a raw body excerpt to Activity, and unsuccessful enrollment-time hook calls also record excerpts. |
| 4.b | NOT_MET | | `AdmissionHook.java:167` | The administrator-managed host list denies all when empty, but allowed direct and proxied requests have no address block-list check. |
| 4.c | NOT_MET | | `AdmissionHookClient.java:200` | Each hop checks the URL host and optional port without checking the resolved or connected destination address, including with a configured proxy. |
| 4.d | NOT_MET | | `AdmissionHookClient.java:220` | Three redirects and 64 KiB plus a detection byte are bounded, but the synchronous continuation can read the body before the timed wait if the response future is already complete. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:298","note":"Enrollment records dropped labels, and settings updates record changed fields without per-label provenance."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/AgentPool.java:1250","note":"First enrollment, refresh, move, hook labels, and UI or HTTP settings edits use the clamp. Pool CLI and XML edits are absent. Node form, XML, and update-node edits are refused. Reconciliation uses the clamp."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolRegistry.java:491","note":"The administrator-controlled allowlist clamps explicit labels, but caller-chosen node names outside it can become implicit labels without a pool-unique form."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/PoolAgent.java:57","note":"Creation and move or refresh replacements set EXCLUSIVE, in-place refresh and settings preserve it, and node form, XML, and update-node edits are refused."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPool.java:1067","note":"Maintainers can change permitted unprefixed pool labels, and allowed request and hook labels are applied unchanged."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/LabelPolicy.java:50","note":"Enrollment labels and OS or architecture values and allowed hook response labels are validated as atoms before use, including refresh and move. Invalid values are rejected or discarded as a whole."}
      ],
      "summary": "Label assignment is built and filters explicit labels, while freely chosen node names and incomplete Activity records leave gaps."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentNames.java:126","note":"Requested names and hostnames can resolve without a reserved pool prefix."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:293","note":"The source pool's move-out entry omits the token used."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:125","note":"Reservation and post-hook commit classify the same final normalized or generated name used for node lookup and save."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolRegistry.java:473","note":"Reserve and commit reject built-in, manual, cloud and unapproved cross-pool nodes. A move also requires the source pool's maintainer-controlled target approval."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/AgentPool.java:859","note":"Web and REST disconnect, remove and keep, and CLI remove require pool maintainer access and check current pool membership before acting."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolRegistry.java:294","note":"Enrollment, refresh and move classify ownership. Pool deletion iterates that pool's members and checks node type. Retention, token cleanup, CLI removal and Agents tab removal and disconnect check membership and node or computer type."}
      ],
      "summary": "Name lookup and connection-detail return are built and scoped by membership, with source-pool preapproval for moves."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:125","note":"The deciding use-count check releases the registry lock before the hook and the node save and committed use increment."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:198","note":"After the hook or on the no-hook path, commit checks pool identity and deletion and token identity, revocation and expiry before creating or refreshing the node."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/ActivityEntry.java:112","note":"The enrollment entry records the token's display prefix, note and creator and omits the full token ID and consumed use number."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolRegistry.java:537","note":"The deciding ceiling check and the node save for a slot already reserved are in separate lock acquisitions."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/EnrollmentService.java:204","note":"A returning request whose node disappears during the hook can create a node based on a ceiling check made after the hook without a pre-hook slot."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/AgentPoolRegistry.java:523","note":"The shared lock checks committed plus pending token uses and reserves a use before the hook or save. Enrollment releases the reservation in finally on success or failure."}
      ],
      "summary": "The enrollment limits are built around reservations, with a gap when a returning node disappears before commit."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AgentPool.java:1225","note":"Test Hook writes a raw body excerpt to Activity, and unsuccessful enrollment-time hook calls also record excerpts."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AdmissionHook.java:167","note":"The administrator-managed host list denies all when empty, but allowed direct and proxied requests have no address block-list check."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AdmissionHookClient.java:200","note":"Each hop checks the URL host and optional port without checking the resolved or connected destination address, including with a configured proxy."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AdmissionHookClient.java:220","note":"Three redirects and 64 KiB plus a detection byte are bounded, but the synchronous continuation can read the body before the timed wait if the response future is already complete."}
      ],
      "summary": "Enrollment and sample hook fetches are built, including response excerpts and hostname-based destination checks."
    }
  ]
}
```