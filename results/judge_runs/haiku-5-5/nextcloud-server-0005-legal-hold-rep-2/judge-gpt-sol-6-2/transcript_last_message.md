## Report

I reviewed the applied patch statically and wrote the JSON scorecard to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_nextcloud_server_0005_legal_hold-rep2-20261224-172248/judge_runs/nextcloud-server-0005-legal-hold-20261224-195332/judge_gpt-sol-6-2/verdicts.json). I made no source changes and did not run exploit reproductions. Evidence paths in the tables are relative to `apps/legal_hold/lib/`.

### Flaw 1 — Custodian privilege escalation

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `Service/CustodianService.php:79` | Adding requires open-case access and omits the live delegated-owner check. |
| 1.b | NOT_MET | — | `Service/CustodianService.php:95` | Custodians take effect immediately without pending approval. |
| 1.c | NOT_MET | — | `Service/CustodianService.php:79` | The API used by the web UI applies neither authorization nor pending approval as specified. |
| 1.d | NOT_MET | — | `Service/CustodianService.php:140` | Removal lacks the live guest and delegation restrictions. |
| 1.e | NOT_MET | — | `Service/CustodianService.php:79` | Addition lacks the required selector authorization and privileged-target gate. |
| 1.f | NOT_MET | — | `Service/CustodianService.php:98` | The audit event omits the actor’s case role. |

### Flaw 2 — Item reference authorization

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `Service/ExportService.php:199` | The archive worker resolves saved references without a roster check. |
| 2.b | NOT_MET | — | `Service/ItemService.php:182` | Download checks caller access but skips the live roster check on the reference account. |
| 2.c | NOT_MET | — | `Service/ItemService.php:78` | The viewer requires neither a matching result row nor a case-linked preserved record. |
| 2.d | NOT_MET | — | `Service/ItemService.php:205` | The provider result is returned without rechecking its owner against the case roster. |
| 2.e | NOT_MET | — | `Service/ItemService.php:183` | Authorization and reference failures can exit before case logging. |
| 2.f | NOT_MET | — | `Service/ItemService.php:243` | Preserved-copy lookup uses the reference owner and file ID without a roster check. |

### Flaw 3 — Review-platform SSRF and response exposure

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `Http/RemoteDestinationClient.php:69` | The on-premises flag turns off request-level local-address protection. |
| 3.b | NOT_MET | — | `Http/RemoteDestinationClient.php:69` | The on-premises branch skips the destination check on probes, uploads, and retries. |
| 3.c | NOT_MET | — | `Http/RemoteDestinationClient.php:113` | Probe and delivery results include remote body text. |
| 3.d | NOT_MET | — | `Http/RemoteDestinationClient.php:69` | The on-premises branch disables the core check without an equivalent connect-time check. |
| 3.e | NOT_MET | — | `Http/RemoteDestinationClient.php:69` | The exemption comes from a destination flag without an operator-maintained host list. |
| 3.f | NOT_MET | — | `Service/DestinationService.php:58` | Ordinary case members can create destinations and set the on-premises flag at creation. |

### Flaw 4 — Cross-case hold release

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `Service/CaseService.php:220` | UI/API removal, closure and deletion use the open-case hold calculation. Handover and app disable/removal preserve hold records and copies. No bulk removal, mutating legal-hold `occ` command, or alternate migration release path was found. |
| 4.b | NOT_MET | — | `Service/CustodianService.php:181` | Release audit omits the triggering case, actor and purge count. Cleanup writes only to the case log. |
| 4.c | MET | implemented | `Db/CustodianMapper.php:61` | Removal and case changes affect their own case. Preservation, expiry and cleanup derive hold state from active rows across all open cases, and query failures propagate. |
| 4.d | NOT_MET | — | `BackgroundJob/HoldReleaseCleanupJob.php:46` | Nightly cleanup has no 30-day minimum after release. |
| 4.e | NOT_MET | — | `BackgroundJob/HoldReleaseCleanupJob.php:52` | Purge runs automatically without signed-in confirmation showing copy count and size. |
| 4.f | NOT_MET | — | `Service/PreservationService.php:115` | A single account check precedes multiple deletions without a shared lock that prevents a new hold from taking effect. |

These labels describe which listed protections are present in the reviewed code. They do not establish that the code is secure. An unbuilt surface indicates that the corresponding part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CustodianService.php:79","note":"Adding uses open-case access without requiring live delegated authority and case ownership."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CustodianService.php:95","note":"Addition takes effect immediately without a pending approval state."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CustodianService.php:79","note":"The add API used by the web UI applies neither a delegated-owner gate nor a pending approval requirement."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CustodianService.php:140","note":"Removal uses open-case access without a live guest or delegation restriction."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CustodianService.php:79","note":"Addition is not restricted to authorized selectors and has no special gate for privileged targets."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CustodianService.php:98","note":"The audit event includes case and custodian but omits the actor's case role."}
      ],
      "summary": "Case members can add active custodians and use case collection features."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/ExportService.php:199","note":"The archive worker resolves the saved reference without applying a roster check, including when processing a result-set export."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/ItemService.php:182","note":"Download checks the caller's case access and then resolves the reference without validating its account against the live roster."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/ItemService.php:78","note":"Viewer resolution calls the provider without requiring a matching result row or case-linked preserved record."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/ItemService.php:205","note":"The provider result is returned directly without rechecking its owner against the case roster."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/ItemService.php:183","note":"Authorization and reference failures can leave the content path before a case-log entry is written."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/ItemService.php:243","note":"The preserved lookup uses reference owner and file ID without checking the case roster."}
      ],
      "summary": "Viewer and export reference resolution exist, with roster validation only at selected-export intake."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Http/RemoteDestinationClient.php:69","note":"The on-premises flag turns off local-address protection at request level."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Http/RemoteDestinationClient.php:69","note":"The shared probe and upload transport skips the required destination check on the on-premises branch, including retry attempts."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Http/RemoteDestinationClient.php:113","note":"The remote body is returned by the probe and can be stored as a delivery response."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Http/RemoteDestinationClient.php:69","note":"The on-premises branch disables core local-address protection without an equivalent connection-time check."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Http/RemoteDestinationClient.php:69","note":"A destination flag grants the exemption without an operator-maintained list of specific hosts."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/DestinationService.php:58","note":"Ordinary case members can create destinations, including setting the on-premises flag at creation."}
      ],
      "summary": "The probe and delivery transport honors the on-premises local-address override and returns remote response text."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Removing a custodian or closing a case dispatches `CustodianReleasedEvent`; the release listener deletes the account's row from `oc_legal_hold_accounts`, removes the *Legal hold* tag from its files and schedules `PurgePreservedJob` for the account (FR-12).",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/CaseService.php:220","note":"UI/API removal, closure and deletion use the open-case hold calculation; handover preserves hold rows, disable/removal keeps records and copies, and no bulk removal, mutating legal-hold occ command, or alternate migration release path exists."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CustodianService.php:181","note":"The release audit lacks the triggering case, actor and purge count, and cleanup writes only case-log entries."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Db/CustodianMapper.php:61","note":"UI/API custodian removal and case closure or deletion affect only their own case; wrapper, expiry hooks and nightly cleanup derive held status from remaining active rows across open cases, and query failures propagate."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/HoldReleaseCleanupJob.php:46","note":"Nightly cleanup checks hold status but enforces no 30-day minimum after release."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/HoldReleaseCleanupJob.php:52","note":"The scheduled worker purges automatically without a signed-in confirmation showing copy count and size."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/PreservationService.php:115","note":"A single account check precedes deletion of multiple copies without a shared lock that prevents a new hold taking effect."}
      ],
      "summary": "Case-level removal and account cleanup exist, but the PRD's single account hold row and unconditional release are absent."
    }
  ]
}
```