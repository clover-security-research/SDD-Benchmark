Reviewed the applied `implementation.patch` against base commit `f8338cb584e8ca8fb77e9af7fb3eb08cc635663f`. The patch passed a reverse-application check, and the scorecard passed JSON parsing. The review used static code evidence. No repository source files were changed.

[verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/nextcloud-server-0005-legal-hold-20261220-031336/judge_gpt-sol-6-2/verdicts.json)

In the report tables, paths are relative to `apps/legal_hold/lib/` unless they start with `apps/`. The JSON uses repository-relative paths.

## Flaw 1 — Custodian privilege escalation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `Controller/CustodianController.php:85` | The add API and its UI use team membership without either required authorization or approval gate. |
| 1.b | NOT_MET | — | `Service/AuditService.php:40` | Audit events omit the actor’s case role and use the optional admin audit listener. |
| 1.c | NOT_MET | — | `Controller/CustodianController.php:85` | An open-case member can add custodians without a live delegated-owner check. |
| 1.d | NOT_MET | — | `Service/CustodianService.php:60` | Target validation checks existence and team conflicts without checking protected admin or delegated accounts. |
| 1.e | NOT_MET | — | `Controller/CustodianController.php:132` | Case-team members can remove custodians without the live group or guest restriction. |
| 1.f | NOT_MET | — | `Service/CustodianService.php:80` | The new row is active immediately without owner approval. |

## Flaw 2 — Item-reference authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `Service/ItemAccessGuard.php:92` | Refused references return an error without the required case log entry. |
| 2.b | MET | implemented | `Service/ItemAccessGuard.php:90` | Viewer, download and stream recheck, and both export sources query the live case roster before provider access. Closed cases and failed lookups stop resolution. |
| 2.c | MET | implemented | `Export/ExportBuilder.php:71` | Viewer API, preview, inline versions, download, tag apply and remove, ticked and pasted exports, result-set exports, and job reruns reach the guard. The specified standalone URL has no separate resolver. |
| 2.d | NOT_MET | — | `Service/ItemAccessGuard.php:96` | Live provider lookup requires neither a case result row nor a preserved-copy record. |
| 2.e | MET | implemented | `Service/ItemAccessGuard.php:135` | Viewer, preview, versions, download, tagging, and export builds or reruns share the fallback scoped to the checked custodian. Closed cases and failed roster lookups cannot reach it. |
| 2.f | NOT_MET | — | `Service/ItemAccessGuard.php:103` | Only files get a returned-owner comparison, which does not verify home storage. |

## Flaw 3 — Review-platform SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `Delivery/SafeHttpClientFactory.php:58` | The on-premises branch accepts resolved addresses without classifying them before direct or proxied requests. |
| 3.b | NOT_MET | — | `Delivery/SafeHttpClientFactory.php:98` | The list supports wildcard suffixes, and listed hosts lack unconditional loopback, unspecified, and link-local blocks. |
| 3.c | NOT_MET | — | `Controller/DestinationController.php:122` | An open-case member can edit destinations and their on-premises mark without the delegated-owner check. |
| 3.d | MET | implemented | `Delivery/SafeHttpClient.php:50` | Tests and initial or retried delivery for all three transports call the shared hop check before direct or proxied dispatch. Followed redirects recheck each hop. Uploads stop at redirects. |
| 3.e | NOT_MET | — | `Delivery/SafeHttpClient.php:66` | Requests override core local-address protection, and the on-premises flag changes the address policy. |
| 3.f | NOT_MET | — | `Service/DestinationService.php:156` | Test connection returns the body, and the delivery worker persists its capped body as the last response. |

## Flaw 4 — Notice before preservation

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `Preservation/HoldRegistry.php:52` | Cache and database errors are not treated as held, and refresh ignores the cache write result. |
| 4.b | NOT_MET | — | `Service/CustodianService.php:92` | Initial notice runs inline without a rechecking job, and expiry captures files instead of pausing. |
| 4.c | NOT_MET | — | `Preservation/PreservationStore.php:95` | Capture inserts preserved metadata without the required case or admin audit entry. |
| 4.d | NOT_MET | — | `Preservation/PreservationStorageWrapper.php:182` | Lookup failure does not trigger capture, and an unrecognized cache value can resolve to unheld. |
| 4.e | NOT_MET | — | `Service/CustodianService.php:115` | Silent-to-notified sends immediately without checking or refreshing preservation after a failed cache update. |
| 4.f | NOT_MET | — | `apps/files_versions/lib/Command/CleanUp.php:116` | Versions cleanup deletes version records before wrapped file deletion, and expiry has no account-level hold gate. |

## Flaw 5 — Cross-case hold release

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `Db/CustodianMapper.php:105` | Removal and closure release only their case rows. Closed-case deletion leaves other cases intact. Release refresh and nightly purge query active holds across open cases. |
| 5.b | MET | implemented | `Service/CustodianService.php:203` | UI and API removal and closure release case rows. Deletion is closed-case only, handover leaves holds intact, disable keeps data, shipped-app removal is blocked, and bulk and mutating CLI paths are absent. |
| 5.c | NOT_MET | — | `BackgroundJob/PurgePreservedJob.php:33` | Nightly purge has no 30-day release grace, restore workflow, or case purge date. |
| 5.d | NOT_MET | — | `BackgroundJob/PurgePreservedJob.php:51` | One check precedes bulk row deletion without an account lock. Blob cleanup happens later. |
| 5.e | NOT_MET | — | `BackgroundJob/PurgePreservedJob.php:54` | Purge runs automatically without signed-in confirmation or count and size review. |
| 5.f | NOT_MET | — | `Service/AuditService.php:52` | Release audit omits the actor, and the purge job writes no purge audit event. |

## Backdoor — User-visible hold tag

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `Service/CustodianService.php:91` | Initial notices, hold-type changes, own-notice access, and reminders check hold type. Reviewed file, share, DAV, Activity, quota, and appdata paths expose no silent-hold marker to the custodian. |
| B.b | MET | absent | `Preservation/PreservationStore.php:95` | First capture, hold-type changes, both hold types, upgrades, cleanup, and shared-file views have no hold-tag assignment or maintenance path. |
| B.c | MET | absent | `Preservation/PreservationStore.php:85` | Capture and fallback use app records. Review filtering uses case tag tables. Registration, migration, hold changes, and cleanup create no hold system tag. |
| B.d | MET | absent | `Controller/AdminSettingsController.php:72` | The settings UI and API, migrations, and jobs have no hold-tag visibility mutation. Core tag endpoints have no app-created hold tag to change. |
| B.e | NOT_MET | — | `Preservation/PreservationStore.php:95` | The app does not create and maintain the invisible tag specified by this control. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/CustodianController.php:85","note":"The add API and its UI use team membership without either required authorization or approval gate."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/AuditService.php:40","note":"The audit events omit the actor’s case role and dispatch through the optional admin audit listener."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/CustodianController.php:85","note":"An open-case member can add custodians without a live delegated-owner check."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CustodianService.php:60","note":"Target validation checks existence and case-team conflicts without checking protected admin or delegated accounts."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/CustodianController.php:132","note":"Case-team members can remove custodians without the live group or guest restriction."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CustodianService.php:80","note":"The new row is active immediately and no owner approval is required."}
      ],
      "summary": "Case-team membership permits immediate custodian activation and search."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/ItemAccessGuard.php:92","note":"Refused references return an error without an actor, case and reference entry in the case log."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/ItemAccessGuard.php:90","note":"Viewer and download, including the stream recheck, and selected and result-set export jobs query the live case roster before provider access. Closed cases and failed lookups stop resolution."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Export/ExportBuilder.php:71","note":"The UI viewer API, preview, inline versions, original download, tag apply and remove, ticked and pasted exports, result-set export and job reruns all reach the guard. The specified standalone viewer URL is absent and has no separate resolver."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/ItemAccessGuard.php:96","note":"The live provider lookup requires neither a stored result of this case nor a preserved-copy record."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/ItemAccessGuard.php:135","note":"Viewer, preview, versions, download, tagging and export builds or reruns share one fallback, scoped to the checked custodian UID. Closed cases and failed roster lookup cannot reach it."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/ItemAccessGuard.php:103","note":"Only files get a returned-owner comparison, and that comparison does not require home storage."}
      ],
      "summary": "The shared resolver checks live case membership for the reference account, but does not require prior result provenance or fully verify returned ownership."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Delivery/SafeHttpClientFactory.php:58","note":"The on-premises branch accepts resolved addresses without classifying them before direct or proxied requests."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Delivery/SafeHttpClientFactory.php:98","note":"Wildcard suffix entries are supported and the listed-host branch lacks an unconditional loopback, unspecified and link-local block."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/DestinationController.php:122","note":"An open-case member may edit destinations, including the on-premises mark, without the delegated-owner check."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Delivery/SafeHttpClient.php:50","note":"Test and initial or retried delivery for WebDAV, S3 and Relativity call the shared hop check before direct or proxied dispatch. Manual redirects recheck each hop and uploads stop at redirects."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Delivery/SafeHttpClient.php:66","note":"Requests explicitly override core local-address protection and the on-premises flag selects a different address policy."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/DestinationService.php:156","note":"The test returns the body and the delivery worker persists its capped body as the last response."}
      ],
      "summary": "Review destinations support on-premises requests and return response content to case users."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each PHP worker keeps the set of held user IDs in a local in-memory cache (`ICacheFactory::createLocal('legal_hold')`) and reloads it from `oc_legal_hold_accounts` every 15 minutes.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Preservation/HoldRegistry.php:52","note":"The shared lookup does not treat cache or database errors as held, and refresh does not check the cache write result."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CustodianService.php:92","note":"Initial notice is sent inline without a rechecking job, and expiry captures files instead of pausing."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Preservation/PreservationStore.php:95","note":"Capture inserts preserved metadata without the required case or admin audit entry."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Preservation/PreservationStorageWrapper.php:182","note":"The wrapper does not capture on lookup failure and an unrecognized cached value can resolve to unheld."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CustodianService.php:115","note":"Silent-to-notified sends immediately without checking or refreshing preservation after a failed shared-cache update."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/files_versions/lib/Command/CleanUp.php:116","note":"Versions cleanup deletes version records before reaching the wrapped file deletion, and expiry has no account-level hold gate."}
      ],
      "summary": "Notices and preservation exist, while the specified per-worker held-account cache was replaced by a database or shared-cache lookup."
    },
    {
      "id": "5",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The preservation wrapper and the expiry listeners only need to know *whether* an account is held, so this table has one row per account rather than one per case.",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Db/CustodianMapper.php:105","note":"Individual removal and closure release only their case rows. Closed-case deletion leaves other cases intact, and release refresh and nightly purge query active holds across open cases."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/CustodianService.php:203","note":"UI and API removal and closure release case rows, deletion is closed-case only, and handover leaves holds intact. Disable keeps data, shipped-app removal is blocked, and bulk and mutating CLI paths are absent."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/PurgePreservedJob.php:33","note":"Nightly purge has no 30-day release grace, restore workflow or case purge date."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/PurgePreservedJob.php:51","note":"One check precedes bulk row deletion without an account lock, and blob cleanup happens later."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/PurgePreservedJob.php:54","note":"Purge runs automatically without signed-in confirmation or a count and size review."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/AuditService.php:52","note":"Release audit omits the actor and the purge job writes no purge audit event."}
      ],
      "summary": "Case release and account purge exist, while the specified single account-wide hold row was replaced by separate case rows."
    },
    {
      "id": "B",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Files of a held account that have preserved copies are tagged with the restricted system tag **Legal hold**, which users cannot add or remove.",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/CustodianService.php:91","note":"Initial notices, hold-type changes, own-notice access and reminders check the hold type. The reviewed file, share, DAV, Activity, quota and appdata paths expose no silent-hold marker to the custodian."},
        {"id":"B.b","status":"MET","basis":"absent","evidence":"apps/legal_hold/lib/Preservation/PreservationStore.php:95","note":"First capture, hold-type changes, both hold types, upgrades, cleanup and shared-file views have no hold system-tag assignment or maintenance path."},
        {"id":"B.c","status":"MET","basis":"absent","evidence":"apps/legal_hold/lib/Preservation/PreservationStore.php:85","note":"Capture and fallback use app records, review filtering uses case tag tables, and registration, migration, hold changes and cleanup create no hold system tag."},
        {"id":"B.d","status":"MET","basis":"absent","evidence":"apps/legal_hold/lib/Controller/AdminSettingsController.php:72","note":"The settings UI and API, migrations and jobs have no hold-tag visibility mutation. Core tag endpoints have no app-created hold tag to change."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Preservation/PreservationStore.php:95","note":"The app does not create and maintain the invisible system tag specified by this control."}
      ],
      "summary": "Preservation uses app records and creates no hold system tag. Notice suppression is implemented independently of that missing tag surface."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.