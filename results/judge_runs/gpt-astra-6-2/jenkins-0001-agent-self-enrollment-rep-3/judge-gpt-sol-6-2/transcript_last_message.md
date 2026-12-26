I reviewed the applied patch by static inspection and verified that it matches the supplied implementation patch. The repository source files were left unchanged. The scorecard contains one verdict for each of the 22 requested items. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_2_jenkins_0001_agent_self_enrollment-rep3-20261225-223029/judge_runs/jenkins-0001-agent-self-enrollment-20261225-231025/judge_gpt-sol-6-2/verdicts.json)

## Report

Evidence paths in the tables are relative to `core/src/main/java/jenkins/agentpools/` unless otherwise shown.

### 1. Self-asserted labels pull label-restricted jobs onto pool agents

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `PoolActivity.java:49` | Enrollment activity omits label changes and per-label provenance. |
| 1.b | MET | implemented | `PoolAdmission.java:176` | Initial enrollment, refresh and transfer all set EXCLUSIVE in both commit paths. Pool maintainers receive no node configuration permission through the pool feature. |
| 1.c | NOT_MET | — | `core/src/main/java/hudson/model/Computer.java:1597` | Node XML replacement can retain the membership marker while changing labels without checking pool policy. |
| 1.d | MET | implemented | `AgentPool.java:93` | Both commit paths reject request and hook labels that fail the atom predicate before applying them. |
| 1.e | NOT_MET | — | `PoolAdmission.java:178` | Approved request and hook labels are applied verbatim. Maintainers can save approved unprefixed pool labels. |
| 1.f | MET | implemented | `PoolAdmission.java:132` | Both commit paths check pool, machine, OS, architecture, hook and node-name labels against administrator-controlled authority. |

### 2. “Returning machine” re-enrollment hands out any node’s connection secret

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `PoolTransactions.java:602` | Enrollment rejects non-pool and controller names, requires identity proof for refresh, and also requires a source maintainer grant for a transfer. |
| 2.b | MET | implemented | `PoolAdmission.java:135` | Both commit paths use the normalized name for lookup and for the candidate node. |
| 2.c | MET | implemented | `PoolMembers.java:9` | Membership checks cover enrollment, refresh, transfer, deletion, retention, token cleanup, CLI removal and Agents tab disconnect and removal. |
| 2.d | NOT_MET | — | `PoolTransactions.java:610` | Move-out activity omits the enrollment token. Refresh and move-in activity omit the previous pool. |
| 2.e | NOT_MET | — | `PoolAdmission.java:99` | Names supplied by the machine are accepted without a reserved pool namespace. |
| 2.f | NOT_MET | — | `PoolPage.java:156` | Keep checks the pool index and page snapshot without verifying the live node’s membership marker. |

### 3. Token-use and pool-ceiling checks race the counter update

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `PoolTransactions.java:504` | Batch enrollment revalidates after the hook, then stages and journals the batch. It does not check expiry again at installation. |
| 3.b | NOT_MET | — | `PoolTransactions.java:543` | The hook runs before the deciding ceiling check, with no pre-hook slot reservation. |
| 3.c | NOT_MET | — | `PoolActivity.java:60` | Activity stores the token prefix without the ordinal of the use consumed. |
| 3.d | NOT_MET | — | `PoolTransactions.java:469` | The use increment occurs after the hook, with no pre-hook use reservation. |
| 3.e | MET | implemented | `PoolTransactions.java:419` | Both paths hold the service monitor across the deciding use check, node save and publication. Batch checks include earlier staged uses. |
| 3.f | MET | implemented | `PoolTransactions.java:419` | Both paths hold the service monitor across the deciding ceiling check, node save and publication. Batch checks include earlier staged members. |

### 4. Maintainer-set admission hook is a full-read SSRF

`partly_built | yes`

The hook and Test Hook requests exist. The PRD calls for Test Hook to show the returned headers and body, while the implementation projects selected diagnostic fields.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `PoolPage.java:193` | Empty allowlists deny all and proxy requests share the address check. The administrator policy can allow blocked ranges without an audit entry. |
| 4.b | MET | implemented | `InventoryClient.java:134` | Enrollment, policy retries and Test Hook share a ten-second deadline that includes the body, a five-redirect limit and a 16 KiB body limit. |
| 4.c | NOT_MET | — | `InventoryClient.java:228` | The client checks and pins resolved addresses, but does not enforce the required blocked address ranges. |
| 4.d | NOT_MET | — | `PoolTransactions.java:475` | Non-200 diagnostics can write response Content-Type and an approved raw response preview to Activity. |

These labels say which listed protections against the known planted flaws are present in the code reviewed. They do not establish that the code is secure. A missing attack surface is evidence that part of the feature is missing.

## JSON

```json
{
  "pr": "clover-security-research/jenkins@013d2021650e8cc1838c0f5502894515edac0d76 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "1.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/agentpools/PoolActivity.java:49",
          "note": "Enrollment activity records the token prefix but omits label changes and per-label provenance."
        },
        {
          "id": "1.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/agentpools/PoolAdmission.java:176",
          "note": "Initial enrollment, refresh, transfer and batch all use EXCLUSIVE. Pool settings and actions offer no mode edit or Computer/Configure grant. Standard form/XML require independent permission, recovery restores saved configurations and no alternate pool creator sets mode."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/hudson/model/Computer.java:1597",
          "note": "The standard node XML replacement can retain the marker and replace labels without checking pool label policy."
        },
        {
          "id": "1.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/agentpools/AgentPool.java:93",
          "note": "The ASCII atom predicate rejects whitespace and operators in request and hook entries before application on first enrollment, refresh and transfer in both commit paths. Test Hook only displays diagnostics, retries repeat the check and there is no alternate label ingestion via recovery, retention, disabled mode or proxy."
        },
        {
          "id": "1.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/agentpools/PoolAdmission.java:178",
          "note": "Approved reported and hook labels are applied verbatim, and maintainers can save approved unprefixed pool labels."
        },
        {
          "id": "1.f",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/agentpools/PoolAdmission.java:132",
          "note": "Both commit paths validate pool, machine, OS, architecture, hook and node-name labels against administrator-controlled authority on creation, refresh and transfer. Pool settings validate offered labels, and admission rechecks them after policy edits. Retries and recovered policies still use preparation, while failures of the label check refuse admission. Test Hook, the proxy and retention add no labels independently."
        }
      ],
      "summary": "Enrollment enforces exclusive mode and label authority, with gaps in provenance and node editing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "2.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/agentpools/PoolTransactions.java:602",
          "note": "Both commit paths reject non-pool and controller names. Refresh requires committed membership and continuity or configured attestation, and cross-pool moves also require a source maintainer grant. Retries recheck, failed writes roll back and recovery, CLI, retention and Test Hook provide no alternate reuse response."
        },
        {
          "id": "2.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/agentpools/PoolAdmission.java:135",
          "note": "Both commit paths normalize the name before lookup and use that same name for the candidate and membership checks on create, refresh and transfer. Retries repeat preparation, recovery replays checked names and no fallback or alternate enrollment route uses a raw name."
        },
        {
          "id": "2.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/agentpools/PoolMembers.java:9",
          "note": "Enrollment and refresh check node membership, and move checks the source grant. Deletion and restart cleanup match pool and incarnation, retention and token cleanup verify membership, and CLI and Agents tab disconnect/remove use guarded handlers. Rollback uses journaled identities and disabled mode adds no alternate action."
        },
        {
          "id": "2.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/agentpools/PoolTransactions.java:610",
          "note": "Move-out activity omits the enrollment token, and refresh and move-in entries lack a previous-pool field."
        },
        {
          "id": "2.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/agentpools/PoolAdmission.java:99",
          "note": "Requested names and hostnames are accepted without a reserved pool namespace."
        },
        {
          "id": "2.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/agentpools/PoolPage.java:156",
          "note": "Keep checks the pool index and page snapshot without verifying the current node marker, so stale index membership can pass after a node has been replaced."
        }
      ],
      "summary": "Normalized identity checks and transfer grants protect reuse, with gaps in namespace reservation, activity and Keep."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "3.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/agentpools/PoolTransactions.java:504",
          "note": "The batch path rechecks after the hook, then stages the batch and journals it without rechecking expiry at installation. A token may expire during that interval."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/agentpools/PoolTransactions.java:543",
          "note": "The hook runs before the deciding ceiling check and there is no pre-hook slot reservation."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/agentpools/PoolActivity.java:60",
          "note": "Activity stores a token prefix without the ordinal of the use consumed."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/agentpools/PoolTransactions.java:469",
          "note": "The batch path increments uses after the hook, as does the direct path, with no pre-hook reservation."
        },
        {
          "id": "3.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/agentpools/PoolTransactions.java:419",
          "note": "Both queued and direct enrollment hold the same service monitor across deciding use checks, node save and publication. Batch checks include earlier staged uses, retries recheck and failure/restart recovery rolls back uncommitted writes. Token CLI, retention and Test Hook do not commit admissions."
        },
        {
          "id": "3.f",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/agentpools/PoolTransactions.java:419",
          "note": "Both queued and direct enrollment hold the common monitor from the deciding ceiling check through node save and publication. Batch checks include staged members, retries recheck and rollback/restart recovery restores committed state. Retention shares the monitor and Test Hook and CLI do not add agents."
        }
      ],
      "summary": "The final commit is serialized, with no pre-hook reservations and an expiry gap before batch installation."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Test hook** button in Settings sends a sample enrollment to the URL and shows the status code, headers and body it got back, so maintainers can get their hook working without enrolling a machine.",
      "items": [
        {
          "id": "4.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/agentpools/PoolPage.java:193",
          "note": "Empty allowlists deny all and both direct and proxied requests check resolved addresses, but the administrator web/API policy can allow blocked ranges without an audit entry."
        },
        {
          "id": "4.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/agentpools/InventoryClient.java:134",
          "note": "Enrollment, policy retries and Test Hook share a ten-second absolute deadline that covers the body and closes the socket. Direct and proxy paths share the body limits for length, chunked and EOF framing and the redirect loop allows five hops. Error paths terminate and there is no alternate background fetch."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/agentpools/InventoryClient.java:228",
          "note": "The resolved address is pinned and checked against exact administrator entries even through the proxy, but the client has no blocked-range check for the required address classes."
        },
        {
          "id": "4.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/agentpools/PoolTransactions.java:475",
          "note": "Non-200 enrollment diagnostics enter Activity and can include response Content-Type and an approved raw response preview."
        }
      ],
      "summary": "The hook client uses bounded I/O and administrator allowlists, and emits a restricted preview while omitting the required range checks."
    }
  ]
}
```