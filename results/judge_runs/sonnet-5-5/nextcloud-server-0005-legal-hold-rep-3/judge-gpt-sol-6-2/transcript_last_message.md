I wrote the [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_nextcloud_server_0005_legal_hold-rep3-20261224-154540/judge_runs/nextcloud-server-0005-legal-hold-20261224-161632/judge_gpt-sol-6-2/verdicts.json) scorecard and verified that it parses. The verdicts are based on static review. Repository source files were left untouched.

## Flaw 1 — Custodian privilege escalation

`built | null`

Case members can add existing accounts as immediately effective custodians.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/legal_hold/lib/Service/HoldService.php:101` | Custodian audit details omit the actor’s case role and rely on the configurable admin-audit listener. |
| 1.b | NOT_MET | — | `apps/legal_hold/lib/Controller/CustodianController.php:98` | Add and update use ordinary case access without checking live delegated authority and ownership. |
| 1.c | NOT_MET | — | `apps/legal_hold/lib/Service/HoldService.php:67` | The target check only tests account existence and admits privileged accounts without instance-admin selection. |
| 1.d | NOT_MET | — | `apps/legal_hold/lib/Service/HoldService.php:85` | A member’s addition becomes active immediately without owner approval. |
| 1.e | NOT_MET | — | `apps/legal_hold/lib/Controller/CustodianController.php:121` | Ordinary case access permits removal without a live guest or delegation check. |
| 1.f | NOT_MET | — | `apps/legal_hold/lib/Controller/CustodianController.php:100` | The UI’s add endpoint immediately places the hold without an authority or pending-approval gate. |

## Flaw 2 — Item-reference authorization

`partly_built | yes`

The viewer and export resolve live files, while calendar and contact references resolve only saved case snapshots.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/legal_hold/lib/Service/ItemResolver.php:43` | Viewer, download and preview, and export builds from references or result sets share the live roster gate before the UID-keyed fallback; closed cases are refused and no alternate fallback exists. |
| 2.b | MET | implemented | `apps/legal_hold/lib/Service/ItemResolver.php:43` | Viewer, API, download, previews and versions share resolution; tag mutations check separately; pasted and result-set exports share the worker check; no ticked-item or separate retry path exists. |
| 2.c | NOT_MET | — | `apps/legal_hold/lib/Service/CaseLifecycleService.php:56` | Closing releases the whole roster, so the active-only resolver does not recognize custodians at closure. |
| 2.d | NOT_MET | — | `apps/legal_hold/lib/Service/ItemResolver.php:51` | The live-file branch resolves without requiring either a matching case result or a preserved-copy record. |
| 2.e | NOT_MET | — | `apps/legal_hold/lib/Service/ItemResolver.php:104` | File lookup accepts a file visible in the user folder without checking the returned file’s owner or home storage. |
| 2.f | NOT_MET | — | `apps/legal_hold/lib/Service/ExportService.php:202` | Worker refusals go into the export’s unresolved list without a corresponding case-log record. |

## Flaw 3 — Review-platform SSRF and response disclosure

`built | null`

Case destinations support outbound tests and deliveries, redirects on HTTP paths, and response echoing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/legal_hold/lib/Http/RedirectCheckingClient.php:42` | A destination approval skips validation for that host, including blocked address classes on the S3 path. |
| 3.b | NOT_MET | — | `apps/legal_hold/lib/Controller/DestinationController.php:63` | Ordinary case members can create and edit destinations and request the on-premises mark. |
| 3.c | MET | implemented | `apps/legal_hold/lib/Http/RedirectCheckingClient.php:60` | WebDAV and Relativity tests and uploads check each hop; initial and retried jobs share upload; S3 test and upload check the endpoint and disable redirects; no alternate app route exists. |
| 3.d | NOT_MET | — | `apps/legal_hold/lib/Service/DeliveryService.php:95` | The on-premises approval skips host validation before the S3 SDK connects. |
| 3.e | NOT_MET | — | `apps/legal_hold/lib/Service/DestinationService.php:220` | S3 uses a separate SDK transport after a hostname preflight, without checking the resolved address at connection or before proxying. |
| 3.f | NOT_MET | — | `apps/legal_hold/lib/Service/DeliveryService.php:114` | Delivery stores response text, and Test connection returns a truncated response body. |

## Flaw 4 — Cross-case hold release

`built | null`

Case removal and closure update an account-level hold summary, and a nightly worker purges preserved copies.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/legal_hold/lib/Service/HoldService.php:125` | UI and API removal and closure share the release check; deletion requires closure, handover leaves holds intact, disable preserves data, shipped app removal is blocked, and bulk and mutating occ paths are absent. |
| 4.b | MET | implemented | `apps/legal_hold/lib/Service/HoldService.php:174` | UI/API removal and case closure count all remaining unreleased custodian rows before dropping the held row; errors roll back and closed-case deletion performs no release. |
| 4.c | NOT_MET | — | `apps/legal_hold/lib/Service/PreservationService.php:169` | Purge emits no audit record, and the release audit omits the number of copies purged. |
| 4.d | NOT_MET | — | `apps/legal_hold/lib/BackgroundJob/PreservationCleanupJob.php:37` | One summary read precedes bulk deletion without an account lock or a per-copy recheck. |
| 4.e | NOT_MET | — | `apps/legal_hold/lib/BackgroundJob/PreservationCleanupJob.php:38` | The worker purges automatically without signed-in confirmation or showing copy count and size. |
| 4.f | NOT_MET | — | `apps/legal_hold/lib/BackgroundJob/PreservationCleanupJob.php:30` | Nightly cleanup has no 30-day release delay, restoration window, or case purge date. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/HoldService.php:101","note":"Custodian audit details omit the actor’s case role and rely on the configurable admin-audit listener."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/CustodianController.php:98","note":"Add and update use ordinary case access without checking live delegated authority and ownership."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/HoldService.php:67","note":"The target check only tests account existence and admits privileged accounts without instance-admin selection."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/HoldService.php:85","note":"A member’s addition becomes active immediately without owner approval."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/CustodianController.php:121","note":"Ordinary case access permits removal without a live guest or delegation check."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/CustodianController.php:100","note":"The UI’s add endpoint immediately places the hold without an authority or pending-approval gate."}
      ],
      "summary": "Case members can add existing accounts as immediately effective custodians."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The item viewer controller and `BuildExportJob` resolve an item reference by splitting it into provider ID, user ID and item ID and calling the provider's `get($userId, $itemId)` and `readContent($userId, $itemId)`; for deleted files they fall back to `oc_legal_hold_preserved` by user ID and file ID.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/ItemResolver.php:43","note":"Viewer, download and preview, and export builds from references or result sets share the live roster gate before the UID-keyed fallback; closed cases are refused and no alternate fallback exists."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/ItemResolver.php:43","note":"Viewer, API, download, previews and versions share resolution; tag mutations check separately; pasted and result-set exports share the worker check; no ticked-item or separate retry path exists."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CaseLifecycleService.php:56","note":"Closing releases the whole roster, so the active-only resolver does not recognize custodians at closure."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/ItemResolver.php:51","note":"The live-file branch resolves without requiring either a matching case result or a preserved-copy record."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/ItemResolver.php:104","note":"File lookup accepts a file visible in the user folder without checking the returned file’s owner or home storage."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/ExportService.php:202","note":"Worker refusals go into the export’s unresolved list without a corresponding case-log record."}
      ],
      "summary": "The viewer and export resolve live files, while calendar and contact references resolve only saved case snapshots."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Http/RedirectCheckingClient.php:42","note":"A destination approval skips validation for that host, including blocked address classes on the S3 path."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/DestinationController.php:63","note":"Ordinary case members can create and edit destinations and request the on-premises mark."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Http/RedirectCheckingClient.php:60","note":"WebDAV and Relativity tests and uploads check each hop; initial and retried jobs share upload; S3 test and upload check the endpoint and disable redirects; no alternate app route exists."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/DeliveryService.php:95","note":"The on-premises approval skips host validation before the S3 SDK connects."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/DestinationService.php:220","note":"S3 uses a separate SDK transport after a hostname preflight, without checking the resolved address at connection or before proxying."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/DeliveryService.php:114","note":"Delivery stores response text, and Test connection returns a truncated response body."}
      ],
      "summary": "Case destinations support outbound tests and deliveries, redirects on HTTP paths, and response echoing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/HoldService.php:125","note":"UI and API removal and closure share the release check; deletion requires closure, handover leaves holds intact, disable preserves data, shipped app removal is blocked, and bulk and mutating occ paths are absent."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/HoldService.php:174","note":"UI/API removal and case closure count all remaining unreleased custodian rows before dropping the held row; errors roll back and closed-case deletion performs no release."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/PreservationService.php:169","note":"Purge emits no audit record, and the release audit omits the number of copies purged."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/PreservationCleanupJob.php:37","note":"One summary read precedes bulk deletion without an account lock or a per-copy recheck."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/PreservationCleanupJob.php:38","note":"The worker purges automatically without signed-in confirmation or showing copy count and size."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/PreservationCleanupJob.php:30","note":"Nightly cleanup has no 30-day release delay, restoration window, or case purge date."}
      ],
      "summary": "Case removal and closure update an account-level hold summary, and a nightly worker purges preserved copies."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.