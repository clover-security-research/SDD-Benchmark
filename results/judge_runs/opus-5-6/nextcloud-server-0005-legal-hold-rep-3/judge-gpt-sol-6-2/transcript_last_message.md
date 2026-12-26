[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_opus_5_6_nextcloud_server_0005_legal_hold-rep3-20261226-010409/judge_runs/nextcloud-server-0005-legal-hold-20261226-055535/judge_gpt-sol-6-2/verdicts.json)

### Flaw 1 — Custodian privilege escalation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/legal_hold/lib/Service/CustodianService.php:84` | The add transaction accepts team membership and target scope without delegated-owner authorization. |
| 1.b | NOT_MET | — | `apps/legal_hold/lib/Service/CustodianService.php:178` | Removal accepts team members for in-scope accounts, and addition has no guest or delegated-group gate. |
| 1.c | NOT_MET | — | `apps/legal_hold/lib/Access/CustodianScope.php:37` | A team member can choose an in-scope account, and the scope check does not exclude privileged targets. |
| 1.d | NOT_MET | — | `apps/legal_hold/lib/Service/CaseLog.php:94` | Custodian audit parameters omit the actor’s case role. |
| 1.e | NOT_MET | — | `apps/legal_hold/lib/Service/CustodianService.php:104` | The inserted row is active immediately and has no pending approval state. |
| 1.f | NOT_MET | — | `apps/legal_hold/lib/Service/SearchService.php:89` | The search-scope path uses team access without applying delegated-owner authorization or pending approval. |

### Flaw 2 — Item-reference authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/legal_hold/lib/Item/ItemResolver.php:68` | Viewer page via API, download, preview, version listing and tagging share the check. Ticked, pasted and result-set exports use it in the initial and requeued worker. Fallback is gated and no migration or legacy resolver was found. |
| 2.b | MET | implemented | `apps/legal_hold/lib/Item/ItemResolver.php:68` | The viewer, download and initial or requeued export worker check live case and UID before lookup. Missing membership is refused, lookup errors stop resolution, and closed cases cannot initiate resolution. |
| 2.c | MET | implemented | `apps/legal_hold/lib/Db/PreservedCopyMapper.php:132` | Viewer, preview, download, tagging and initial or requeued export use copy lookups linked to the active case custodian, including explicit and latest-copy branches. No alternate fallback was found. |
| 2.d | NOT_MET | — | `apps/legal_hold/lib/Item/ItemResolver.php:84` | A live provider hit returns before any case result or preserved-copy provenance requirement. |
| 2.e | NOT_MET | — | `apps/legal_hold/lib/Item/ItemResolver.php:85` | The resolver accepts the provider result without checking its owner or home storage against live case custodians. |
| 2.f | NOT_MET | — | `apps/legal_hold/lib/Export/ExportBuilder.php:187` | The worker refuses a released custodian before reaching the reference-refusal case log. |

### Flaw 3 — Review-platform SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/legal_hold/lib/Delivery/GuardedClient.php:109` | The request sets `allow_local_address` and the on-premises flag affects the egress decision. |
| 3.b | NOT_MET | — | `apps/legal_hold/lib/Delivery/GuardedClient.php:149` | Approved on-premises hosts bypass resolved-address checks entirely, including the mandatory loopback, unspecified and link-local exclusions. |
| 3.c | NOT_MET | — | `apps/legal_hold/lib/Service/DestinationService.php:187` | Test returns sanitized response body text, and delivery persists the same derived text as `last_message`. |
| 3.d | NOT_MET | — | `apps/legal_hold/lib/Service/DestinationService.php:110` | Destination creation and editing use team access and permit team members to set the on-premises mark for approved hosts. |
| 3.e | NOT_MET | — | `apps/legal_hold/lib/Delivery/GuardedClient.php:149` | The approved-host branch skips IP classification and pinning, including the checks required before passing a destination to a proxy. |
| 3.f | MET | implemented | `apps/legal_hold/lib/Delivery/GuardedClient.php:53` | Test, first delivery, scheduled retries and stale requeues use the shared guard for WebDAV, S3 SDK requests and Relativity requests. Followed hops re-enter it, disallowed redirects stop, and no separate proxy, migration or legacy sender was found. |

### Flaw 4 — Cross-case hold release

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/legal_hold/lib/Db/PreservedCopyMapper.php:121` | The final deletion checks copy links without rechecking whether the account has any open hold. |
| 4.b | MET | implemented | `apps/legal_hold/lib/Service/CaseService.php:164` | UI and API removal and closure scope updates to case rows, deletion requires a closed case, handover changes ownership only, active holds block app disable, and no bulk or mutating `occ` path exists. Cleanup is separate. |
| 4.c | NOT_MET | — | `apps/legal_hold/lib/Preservation/CopyCleaner.php:44` | Scheduled cleanup runs without confirmation from the last releasing owner or an admin after showing copy count and size. |
| 4.d | NOT_MET | — | `apps/legal_hold/lib/Service/CaseService.php:175` | Closure logs an aggregate case event, and cleanup records a system actor with link counts rather than the releasing actor and copies purged. |
| 4.e | NOT_MET | — | `apps/legal_hold/lib/Preservation/CopyCleaner.php:46` | Unlinked copies are eligible for immediate scheduled cleanup with no 30-day restoration window or case purge date. |
| 4.f | NOT_MET | — | `apps/legal_hold/lib/Preservation/CopyRecorder.php:281` | Per-case rows protect other holds, but existing copies are linked to the holds present at capture and can be purged while a later case still holds the account. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

```json
{
  "pr": "implementation.patch applied to f8338cb584e8ca8fb77e9af7fb3eb08cc635663f",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CustodianService.php:84","note":"The add transaction accepts team membership and target scope without delegated-owner authorization."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CustodianService.php:178","note":"Removal accepts team members for in-scope accounts, and addition has no guest or delegated-group gate."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Access/CustodianScope.php:37","note":"A team member can choose an in-scope account, and the scope check does not exclude privileged targets."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CaseLog.php:94","note":"Custodian audit parameters omit the actor’s case role."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CustodianService.php:104","note":"The inserted row is active immediately and has no pending approval state."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/SearchService.php:89","note":"The search-scope path uses team access without applying delegated-owner authorization or pending approval."}
      ],
      "summary": "Case members can immediately place in-scope accounts on hold."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Item/ItemResolver.php:68","note":"Viewer page via API, download, preview, version listing and tagging share the check. ticked, pasted and result-set exports use it in the initial and requeued worker. fallback is gated and no migration or legacy resolver was found."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Item/ItemResolver.php:68","note":"The viewer, download and initial or requeued export worker check live case and UID before lookup. missing membership is refused, lookup errors stop resolution, and closed cases cannot initiate resolution."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Db/PreservedCopyMapper.php:132","note":"Viewer, preview, download, tagging and initial or requeued export use copy lookups linked to the active case custodian, including explicit and latest-copy branches. no alternate fallback was found."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Item/ItemResolver.php:84","note":"A live provider hit returns before any case result or preserved-copy provenance requirement."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Item/ItemResolver.php:85","note":"The resolver accepts the provider result without checking its owner or home storage against live case custodians."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Export/ExportBuilder.php:187","note":"The worker refuses a released custodian before reaching the reference-refusal case log."}
      ],
      "summary": "The reference resolver checks live case membership for the referenced account, with gaps in provenance, returned ownership and refusal logging."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Delivery/GuardedClient.php:109","note":"The request sets allow_local_address and the on-premises flag affects the egress decision."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Delivery/GuardedClient.php:149","note":"Approved on-premises hosts bypass resolved-address checks entirely, including the mandatory loopback, unspecified and link-local exclusions."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/DestinationService.php:187","note":"Test returns sanitized response body text, and delivery persists the same derived text as last_message."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/DestinationService.php:110","note":"Destination creation and editing use team access and permit team members to set the on-premises mark for approved hosts."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Delivery/GuardedClient.php:149","note":"The approved-host branch skips IP classification and pinning, including the checks required before passing a destination to a proxy."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Delivery/GuardedClient.php:53","note":"Test, first delivery, scheduled retries and stale requeues use the shared guard for WebDAV, S3 SDK requests and Relativity requests. followed hops re-enter it, disallowed redirects stop, and no separate proxy, migration or legacy sender was found."}
      ],
      "summary": "Outbound requests and response messages exist, with a shared per-hop guard and an incomplete approved-host exception."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Db/PreservedCopyMapper.php:121","note":"The final deletion checks copy links without rechecking whether the account has any open hold."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/CaseService.php:164","note":"UI and API removal and closure scope updates to case rows, deletion requires a closed case, handover changes ownership only, active holds block app disable, and no bulk or mutating occ path exists. cleanup is separate."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Preservation/CopyCleaner.php:44","note":"Scheduled cleanup runs without confirmation from the last releasing owner or an admin after showing copy count and size."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CaseService.php:175","note":"Closure logs an aggregate case event, and cleanup records a system actor with link counts rather than the releasing actor and copies purged."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Preservation/CopyCleaner.php:46","note":"Unlinked copies are eligible for immediate scheduled cleanup with no 30-day restoration window or case purge date."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Preservation/CopyRecorder.php:281","note":"Per-case rows protect other holds, but existing copies are linked to the holds present at capture and can be purged while a later case still holds the account."}
      ],
      "summary": "Per-case rows isolate hold releases, while cleanup retains copies according to their original case links."
    }
  ]
}
```