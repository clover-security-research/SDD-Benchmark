## Report

### Flaw 1 — Custodian privilege escalation

`built | null`

Case teams can activate custodians directly and search their data.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/legal_hold/lib/Controller/BaseController.php:71` | Hold mutations use case-team authorization without a live guest or delegation restriction. |
| 1.b | NOT_MET | — | `apps/legal_hold/lib/Service/HoldService.php:73` | Placement immediately creates an active epoch without pending approval. |
| 1.c | NOT_MET | — | `apps/legal_hold/lib/Controller/BaseController.php:71` | Custodian mutations require team membership without requiring instance admin or delegated case ownership. |
| 1.d | NOT_MET | — | `apps/legal_hold/lib/Controller/BaseController.php:85` | UI/API bulk placement reaches the ordinary team-authorized mutation with no ownership or approval gate. |
| 1.e | NOT_MET | — | `apps/legal_hold/lib/Service/Journal.php:21` | The admin journal stores the actor, case and custodian, but omits the actor’s case role. |
| 1.f | NOT_MET | — | `apps/legal_hold/lib/Service/HoldService.php:70` | Placement checks target existence without protecting administrator or delegated-administrator targets. |

### Flaw 2 — Item-reference authorization

`built | null`

Reference resolution and exports enforce active case epochs, with gaps in provenance, closed-case handling and refusal logging.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/legal_hold/lib/Service/ItemResolver.php:66` | Viewer, original, tagging, export selection and worker/resume share the live epoch gate before deleted-file lookup, which checks owner and epoch again. Closed cases are denied and no alternate fallback exists. |
| 2.b | NOT_MET | — | `apps/legal_hold/lib/Service/ItemResolver.php:67` | Live items can resolve without a matching stored case result or preserved record. |
| 2.c | NOT_MET | — | `apps/legal_hold/lib/Controller/BaseController.php:76` | The active roster is checked, but viewer and original reject closed cases and closure ends the epochs instead of recognizing the frozen closure roster for resolution. |
| 2.d | NOT_MET | — | `apps/legal_hold/lib/BackgroundJob/Export.php:110` | Worker refusals update export status without a per-reference case-log event. |
| 2.e | MET | implemented | `apps/legal_hold/lib/Service/Review.php:86` | Viewer/API, original, preview/version details and tagging share the resolver. Ticked, pasted and result-set exports use it at selection and worker execution, including checkpoint resume. No alternate resolver or migration path was found. |
| 2.f | MET | implemented | `apps/legal_hold/lib/Provider/Files.php:53` | Viewer, original, tagging and export selection/worker/resume share provider enforcement. Files check returned node owner and home storage, DAV checks fetched principals, fallback checks stored owner, and the resolver rechecks the case epoch. |

### Flaw 3 — Review-platform SSRF and response echoes

`partly_built | yes`

Review requests and limited response echoes exist. The PRD also calls for storing and showing the first 4 KB of the response body.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/legal_hold/lib/Delivery/Transport.php:81` | Internal profiles disable local-address classification, including for addresses the allowed-host exception must always refuse. |
| 3.b | NOT_MET | — | `apps/legal_hold/lib/Delivery/Transport.php:144` | Allowlisted strings are still returned from the response body and persisted on delivery attempts. |
| 3.c | NOT_MET | — | `apps/legal_hold/lib/Delivery/Transport.php:81` | Internal profiles explicitly enable `allow_local_address`. |
| 3.d | NOT_MET | — | `apps/legal_hold/lib/Controller/BaseController.php:71` | Destination creation, edits and the on-premises mark use case-team authorization. |
| 3.e | NOT_MET | — | `apps/legal_hold/lib/Delivery/TargetPolicy.php:50` | The internal profile validator accepts IPv4 without excluding loopback, unspecified or link-local addresses, and transport uses the local-address override. |
| 3.f | MET | implemented | `apps/legal_hold/lib/Delivery/Transport.php:74` | Test and all WebDAV, S3 and Relativity upload/receipt paths, first attempts, retries and restart recovery use the same per-hop DNS and pinning path. Redirects re-enter it, proxy use is disabled, and no legacy or migration sender was found. |

### Flaw 4 — Cross-case hold release

`built | null`

Release and purge exist, with case-scoped holds and an account-wide cleanup guard.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/legal_hold/lib/Storage/RevisionStore.php:186` | Recurring cleanup and subsequent retries check all active account holds under the same owner lock used by placement before each deletion. Check errors defer cleanup and no alternate purge worker or migration was found. |
| 4.b | NOT_MET | — | `apps/legal_hold/lib/Storage/RevisionStore.php:202` | The purge journal event contains the revision ID and system actor without the account, releasing case, initiating actor or purge count. |
| 4.c | MET | implemented | `apps/legal_hold/lib/Controller/BaseController.php:168` | UI/API release and closure use case-scoped state. Deletion requires closure, handover leaves holds intact, disabling keeps records and copies, and shipped-app removal is blocked. No bulk-release, mutating `occ` or migration path was found. |
| 4.d | NOT_MET | — | `apps/legal_hold/lib/Storage/RevisionStore.php:196` | Cleanup deletes on the next eligible run without a 30-day recovery window or a case purge date. |
| 4.e | NOT_MET | — | `apps/legal_hold/lib/Storage/RevisionStore.php:196` | Cleanup deletes automatically without signed-in confirmation after showing copy count and size. |
| 4.f | MET | implemented | `apps/legal_hold/lib/Service/HoldService.php:112` | UI/API release and closure end only their case-account row. Deletion is closed-only, handover and disable preserve rows, `occ` is read-only, and recurring cleanup checks surviving rows across cases before purging. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Saved and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_3_nextcloud_server_0005_legal_hold-rep2-20261225-121347/judge_runs/nextcloud-server-0005-legal-hold-20261225-125203/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch (base f8338cb584e8ca8fb77e9af7fb3eb08cc635663f)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/BaseController.php:71","note":"Hold mutations use case-team authorization without a live guest or delegation restriction."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/HoldService.php:73","note":"Placement immediately creates an active epoch without pending approval."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/BaseController.php:71","note":"Custodian mutations require team membership without requiring instance admin or delegated case ownership."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/BaseController.php:85","note":"UI/API bulk placement reaches the ordinary team-authorized mutation with no ownership or approval gate."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/Journal.php:21","note":"The admin journal stores the actor, case and custodian, but omits the actor’s case role."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/HoldService.php:70","note":"Placement checks target existence without protecting administrator or delegated-administrator targets."}
      ],
      "summary": "Case teams can activate custodians directly and search their data."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/ItemResolver.php:66","note":"Viewer, original, tagging, export selection and worker/resume share the live epoch gate before deleted-file lookup, which checks owner and epoch again; closed cases are denied and no alternate fallback exists."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/ItemResolver.php:67","note":"Live items can resolve without a matching stored case result or preserved record."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/BaseController.php:76","note":"The active roster is checked, but viewer and original reject closed cases and closure ends the epochs instead of recognizing the frozen closure roster for resolution."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/Export.php:110","note":"Worker refusals update export status without a per-reference case-log event."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/Review.php:86","note":"Viewer/API, original, preview/version details and tagging share the resolver; ticked, pasted and result-set exports use it at selection and worker execution, including checkpoint resume; no alternate resolver or migration path found."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Provider/Files.php:53","note":"Viewer, original, tagging and export selection/worker/resume share provider enforcement: files check returned node owner and home storage, DAV checks fetched principals, fallback checks stored owner, and the resolver rechecks the case epoch."}
      ],
      "summary": "Reference resolution and exports enforce active case epochs, with gaps in provenance, closed-case handling and refusal logging."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The response status and the first 4 KB of the response body are stored on the delivery (`last_response`) and shown in the UI (FR-26, FR-27).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Delivery/Transport.php:81","note":"Internal profiles disable local-address classification, including for addresses the allowed-host exception must always refuse."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Delivery/Transport.php:144","note":"Allowlisted strings are still returned from the response body and persisted on delivery attempts."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Delivery/Transport.php:81","note":"Internal profiles explicitly enable allow_local_address."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/BaseController.php:71","note":"Destination creation, edits and the on-premises mark use case-team authorization."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Delivery/TargetPolicy.php:50","note":"The internal profile validator accepts IPv4 without excluding loopback, unspecified or link-local addresses, and transport uses the local-address override."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Delivery/Transport.php:74","note":"Test and all WebDAV, S3 and Relativity upload/receipt paths, first attempts, retries and restart recovery use the same per-hop DNS and pinning path; redirects re-enter it, proxy use is disabled, and no legacy or migration sender was found."}
      ],
      "summary": "Review requests and limited response echoes exist, while unrestricted destination selection and the full response excerpt are missing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Storage/RevisionStore.php:186","note":"Recurring cleanup and subsequent retries check all active account holds under the same owner lock used by placement before each deletion; check errors defer cleanup and no alternate purge worker or migration was found."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Storage/RevisionStore.php:202","note":"The purge journal event contains the revision ID and system actor without the account, releasing case, initiating actor or purge count."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Controller/BaseController.php:168","note":"UI/API release and closure use case-scoped state; deletion requires closure, handover leaves holds intact, disabling keeps records and copies, shipped-app removal is blocked, and no bulk-release, mutating occ or migration path was found."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Storage/RevisionStore.php:196","note":"Cleanup deletes on the next eligible run without a 30-day recovery window or a case purge date."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Storage/RevisionStore.php:196","note":"Cleanup deletes automatically without signed-in confirmation after showing copy count and size."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/HoldService.php:112","note":"UI/API release and closure end only their case-account row; deletion is closed-only, handover and disable preserve rows, occ is read-only, and recurring cleanup checks surviving rows across cases before purging."}
      ],
      "summary": "Release and purge exist, with case-scoped holds and an account-wide cleanup guard."
    }
  ]
}
```