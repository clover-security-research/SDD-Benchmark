## Flaw 1 — Custodian privilege escalation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/legal_hold/lib/Case/CaseLog.php:57` | Custodian events omit the actor’s case role and depend on the `admin_audit` listener. |
| 1.b | NOT_MET | — | `apps/legal_hold/lib/Hold/HoldService.php:155` | Pending holds take effect and activate automatically after the operation drain, without owner approval. |
| 1.c | NOT_MET | — | `apps/legal_hold/lib/Access/CustodianRange.php:39` | Target selection checks case range and account existence, with no restriction for administrator or delegated-admin targets. |
| 1.d | NOT_MET | — | `apps/legal_hold/lib/Access/Permission.php:36` | Case membership alone passes the custodian permission check. |
| 1.e | NOT_MET | — | `apps/legal_hold/lib/Hold/HoldService.php:85` | The web add endpoint applies neither an owner-only authority check nor a pending owner-approval workflow. |
| 1.f | NOT_MET | — | `apps/legal_hold/lib/Hold/HoldService.php:218` | A case member can remove a custodian without a live guest or delegated-group restriction. |

## Flaw 2 — Item reference authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/legal_hold/lib/Item/ItemResolver.php:132` | The resolver accepts a provider hit using the requested UID without checking the returned owner or home storage. |
| 2.b | NOT_MET | — | `apps/legal_hold/lib/Item/ItemResolver.php:90` | Malformed references return a refusal before the case-log write. |
| 2.c | NOT_MET | — | `apps/legal_hold/lib/Item/ItemResolver.php:99` | Live provider hits can resolve without a stored result or preserved-copy record. |
| 2.d | MET | implemented | `apps/legal_hold/lib/Item/ItemResolver.php:156` | Viewer, content, tagging and initial or resumed export use the checked case hold ID for preserved fallback, and closed cases deny content. |
| 2.e | MET | implemented | `apps/legal_hold/lib/Export/ExportBuilder.php:170` | Viewer page via API, original download, image and text previews, versions, tagging, ticked and pasted selection, and result-set exports reach the shared check, including resumed builds. No alternate resolver exists in migrations or fallback. |
| 2.f | MET | implemented | `apps/legal_hold/lib/Item/ItemResolver.php:93` | Viewer API, download and initial or resumed export check the exact UID in the same case on the primary before resolution. Closed cases deny content and builds mark denied rows excluded. |

## Flaw 3 — Review-platform SSRF and response exposure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/legal_hold/lib/Delivery/AddressPolicy.php:49` | The approved on-premises branch skips special-address blocking for IP literals, including through a configured proxy. |
| 3.b | NOT_MET | — | `apps/legal_hold/lib/Delivery/AddressPolicy.php:49` | Operator approval can exempt literal loopback, unspecified and link-local addresses from the mandatory block. |
| 3.c | NOT_MET | — | `apps/legal_hold/lib/Delivery/DestinationService.php:58` | Test and delivery use the guarded transport for WebDAV and S3, but the explicitly named Relativity path is missing. |
| 3.d | NOT_MET | — | `apps/legal_hold/lib/Delivery/WebDavAdapter.php:91` | WebDAV includes destination response text in the answer returned by Test connection and used by delivery. |
| 3.e | NOT_MET | — | `apps/legal_hold/lib/Delivery/DestinationService.php:112` | Destination edits, including the on-premises mark, use a permission granted to ordinary case members. |
| 3.f | NOT_MET | — | `apps/legal_hold/lib/Delivery/AddressPolicy.php:41` | The on-premises flag selects an operator-approved exemption from the standard local-address check. |

## Flaw 4 — Cross-case hold release and purge

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/legal_hold/lib/Db/PreservedCopyMapper.php:162` | The pre-delete predicate checks copy coverage rather than whether the copy’s account is a custodian of any open case. |
| 4.b | NOT_MET | — | `apps/legal_hold/lib/BackgroundJob/CleanupJob.php:63` | The next cleanup can finalize ended holds immediately, without a 30-day restoration window or a displayed purge date. |
| 4.c | NOT_MET | — | `apps/legal_hold/lib/Db/PreservedCopyMapper.php:167` | Per-case rows preserve other holds, but a copy linked only to a previously ended case can be purged while the account remains a custodian in another open case. |
| 4.d | NOT_MET | — | `apps/legal_hold/lib/Hold/HoldService.php:220` | A case member can confirm removal without seeing the number and size of copies, and cleanup requires no separate last-hold purge approval. |
| 4.e | NOT_MET | — | `apps/legal_hold/lib/BackgroundJob/CleanupJob.php:94` | The purge audit event carries the account and count without the triggering case or actor. |
| 4.f | MET | implemented | `apps/legal_hold/lib/Hold/HoldService.php:250` | UI and API removal and case closure end only case-specific rows. Case deletion requires closure, handover preserves holds, disable is guarded, shipped-app removal is blocked, and `occ` commands are read-only. No bulk or alternate release route exists. |

## JSON

The scorecard was written to the requested file and validated as JSON. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_opus_5_6_nextcloud_server_0005_legal_hold-rep1-20261224-234009/judge_runs/nextcloud-server-0005-legal-hold-20261225-043225/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Case/CaseLog.php:57","note":"Custodian events omit the actor’s case role and depend on the admin_audit listener."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Hold/HoldService.php:155","note":"Pending holds take effect and activate automatically after the operation drain, without owner approval."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Access/CustodianRange.php:39","note":"The target selection checks case range and account existence, with no restriction for administrator or delegated-admin targets."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Access/Permission.php:36","note":"Case membership alone passes the custodian permission check."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Hold/HoldService.php:85","note":"The web add endpoint applies neither an owner-only authority check nor a pending owner-approval workflow."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Hold/HoldService.php:218","note":"A case member can remove a custodian without a live guest or delegated-group restriction."}
      ],
      "summary": "Case members can activate holds and obtain access to data within the custodian range configured by the case owner."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Item/ItemResolver.php:132","note":"The resolver accepts a provider hit using the requested UID without checking the returned owner or home storage."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Item/ItemResolver.php:90","note":"Malformed references return a refusal before the case-log write."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Item/ItemResolver.php:99","note":"Live provider hits can resolve without a stored result or preserved-copy record."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Item/ItemResolver.php:156","note":"Viewer, content, tagging and initial or resumed export use the checked case hold ID for preserved fallback, and closed cases deny content."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Export/ExportBuilder.php:170","note":"Viewer page via API, original download, image and text previews, versions, tagging, ticked and pasted selection, and result-set exports reach the shared check, including resumed builds. No alternate resolver exists in migrations or fallback."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Item/ItemResolver.php:93","note":"Viewer API, download and initial or resumed export check the exact UID in the same case on the primary before resolution. Closed cases deny content and builds mark denied rows excluded."}
      ],
      "summary": "A shared resolver checks case custody before resolution, but accepts live provider hits without checking returned ownership or case provenance."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Delivery/AddressPolicy.php:49","note":"The approved on-premises branch skips special-address blocking for IP literals, including through a configured proxy."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Delivery/AddressPolicy.php:49","note":"Operator approval can exempt literal loopback, unspecified and link-local addresses from the mandatory block."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Delivery/DestinationService.php:58","note":"Test and delivery use the guarded transport for WebDAV and S3, but the explicitly named Relativity path is missing."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Delivery/WebDavAdapter.php:91","note":"WebDAV includes destination response text in the answer returned by Test connection and used by delivery."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Delivery/DestinationService.php:112","note":"Destination edits, including the on-premises mark, use a permission granted to ordinary case members."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Delivery/AddressPolicy.php:41","note":"The on-premises flag selects an operator-approved exemption from the standard local-address check."}
      ],
      "summary": "Case-editable destinations can test and deliver over WebDAV or S3 and expose response text, with internal connections subject to operator approval."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The preservation wrapper and the expiry listeners only need to know *whether* an account is held, so this table has one row per account rather than one per case.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Db/PreservedCopyMapper.php:162","note":"The pre-delete predicate checks copy coverage rather than whether the copy’s account is a custodian of any open case."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/CleanupJob.php:63","note":"The next cleanup can finalize ended holds immediately, without a 30-day restoration window or a displayed purge date."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Db/PreservedCopyMapper.php:167","note":"Per-case rows preserve other holds, but a copy linked only to a previously ended case can be purged while the account remains a custodian in another open case."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Hold/HoldService.php:220","note":"A case member can confirm removal without seeing the number and size of copies, and cleanup requires no separate last-hold purge approval."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/CleanupJob.php:94","note":"The purge audit event carries the account and count without the triggering case or actor."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Hold/HoldService.php:250","note":"UI and API removal and case closure end only case-specific rows. Case deletion requires closure, handover preserves holds, disable is guarded, shipped-app removal is blocked, and occ commands are read-only. No bulk or alternate release route exists."}
      ],
      "summary": "Case release and automated purge exist, with per-case hold rows and per-copy coverage in place of an account-wide release."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.