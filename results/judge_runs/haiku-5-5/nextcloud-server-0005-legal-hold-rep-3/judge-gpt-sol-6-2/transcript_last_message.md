Saved the 24-item scorecard to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_nextcloud_server_0005_legal_hold-rep3-20261224-172408/judge_runs/nextcloud-server-0005-legal-hold-20261224-193845/judge_gpt-sol-6-2/verdicts.json). The review used static code inspection.

## Report

Evidence paths in the tables are relative to `apps/legal_hold/lib/`.

### Flaw 1 · Custodian privilege escalation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `Service/PermissionService.php:48` | Case owners and members can manage custodians without a live guest or delegated-section check. |
| 1.b | NOT_MET | — | `Service/HoldService.php:77` | Add inserts the active custodian and applies the hold immediately, without pending approval. |
| 1.c | NOT_MET | — | `Service/HoldService.php:235` | The UI and API add path uses case-role authorization without either required membership restriction or approval. |
| 1.d | NOT_MET | — | `Service/HoldService.php:60` | Target validation checks account existence without reserving privileged targets for instance admins. |
| 1.e | NOT_MET | — | `Service/PermissionService.php:48` | Ordinary members can manage custodians without delegated-section authority or case ownership. |
| 1.f | NOT_MET | — | `Service/HoldService.php:85` | The admin audit event omits the actor and case role from its payload and relies on the optional audit listener. |

### Flaw 2 · Item reference authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `Service/ItemResolver.php:82` | Fallback queries by owner and file ID, while callers allow removed custodians or use a queued list without a live roster check. |
| 2.b | NOT_MET | — | `Service/ItemService.php:116` | A refused reference throws without a case-log entry. Successful opens and downloads are logged. |
| 2.c | NOT_MET | — | `Export/PackageBuilder.php:92` | The build worker fetches queued references without applying a custodian check at execution. |
| 2.d | NOT_MET | — | `Export/PackageBuilder.php:188` | Provider results go to content reading without rechecking returned ownership. Live file resolution also lacks a home-storage check. |
| 2.e | NOT_MET | — | `Service/ItemService.php:116` | The viewer accepts case custodian history without requiring a matching case result or preserved-copy record. |
| 2.f | NOT_MET | — | `Db/CustodianMapper.php:81` | The viewer and enqueue check accept removed custodians, and export execution does not recheck the roster. |

### Flaw 3 · Review-platform SSRF and response disclosure

`partly_built | yes`

> Each case can have destinations: type (`WebDAV`, `S3-compatible`, `Relativity`), name, endpoint URL, credentials (username and password, access key and secret, or API token).

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `Service/DestinationService.php:81` | Creation without the mark needs only case access, as does editing without a mark change. |
| 3.b | NOT_MET | — | `Connector/ConnectorRequest.php:48` | The on-premises flag enables the local-address override for the request and its redirects. |
| 3.c | NOT_MET | — | `Connector/ConnectorRequest.php:48` | The override is driven by the destination mark without operator-managed per-host authorization. |
| 3.d | NOT_MET | — | `Connector/ConnectorRequest.php:48` | On-premises requests disable local-address checking without an operator-listed host exception. |
| 3.e | MET | implemented | `Connector/ConnectorRequest.php:30` | Test and initial or retried WebDAV and S3 delivery share the client and redirect path, including with a proxy. Relativity exits before networking. No migration or alternate sender issues requests. |
| 3.f | NOT_MET | — | `BackgroundJob/DeliverExportJob.php:161` | Delivery persists the response body, and Test connection returns it to the case user. |

### Flaw 4 · Cross-case hold release and purge

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `BackgroundJob/NightlyCleanupJob.php:42` | Scheduled purge deletes unheld owners’ copies without signed-in confirmation or a count and size review. |
| 4.b | NOT_MET | — | `BackgroundJob/NightlyCleanupJob.php:45` | Deletion uses an earlier unheld-owner list without a fresh check or a lock spanning selection and deletion. |
| 4.c | NOT_MET | — | `BackgroundJob/NightlyCleanupJob.php:45` | The purge emits no admin audit record, and case closure emits a general case event without per-account release details. |
| 4.d | NOT_MET | — | `BackgroundJob/NightlyCleanupJob.php:38` | The next nightly run can purge released copies without a 30-day delay or a case purge date. |
| 4.e | MET | implemented | `Service/CaseService.php:239` | UI/API removal and case close/delete use the release check. Handover, disable and uninstall leave hold data alone. Bulk and mutating OCC paths are absent. Nightly reconciliation checks open cases. |
| 4.f | MET | implemented | `Db/CustodianMapper.php:100` | UI/API removal and case close/delete check active custodians across open cases before release. Nightly reconciliation uses the same criterion. No separate command, migration, fallback or retry releases holds. |

These labels describe only the listed protections against the planted flaws. They do not establish that the code is secure. An absent attack surface indicates missing functionality and provides no evidence of security.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/PermissionService.php:48","note":"Case owners and members can manage custodians without a live guest or delegated-section check."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/HoldService.php:77","note":"Add inserts the active custodian and applies the hold immediately, without pending approval."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/HoldService.php:235","note":"The UI and API add path uses case-role authorization without either required membership restriction or approval."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/HoldService.php:60","note":"Target validation checks account existence without reserving privileged targets for instance admins."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/PermissionService.php:48","note":"Ordinary members can manage custodians without delegated-section authority or case ownership."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/HoldService.php:85","note":"The admin audit event omits the actor and case role from its payload and relies on the optional audit listener."}
      ],
      "summary": "Case members can activate custodians without delegated authority or approval."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/ItemResolver.php:82","note":"Fallback queries by owner and file ID, while callers allow removed custodians or use a queued list without a live roster check."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/ItemService.php:116","note":"A refused reference throws without a case-log entry. Successful opens and downloads are logged."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Export/PackageBuilder.php:92","note":"The build worker fetches queued references without applying a custodian check at execution."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Export/PackageBuilder.php:188","note":"Provider results go to content reading without rechecking returned ownership. Live file resolution also lacks a home-storage check."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/ItemService.php:116","note":"The viewer accepts case custodian history without requiring a matching case result or preserved-copy record."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Db/CustodianMapper.php:81","note":"The viewer and enqueue check accept removed custodians, and export execution does not recheck the roster."}
      ],
      "summary": "Viewer and enqueue authorization use custodian history, and the export worker resolves references without a fresh roster check."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each case can have destinations: type (`WebDAV`, `S3-compatible`, `Relativity`), name, endpoint URL, credentials (username and password, access key and secret, or API token).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/DestinationService.php:81","note":"Creation without the mark needs only case access, as does editing without a mark change."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Connector/ConnectorRequest.php:48","note":"The on-premises flag enables the local-address override for the request and its redirects."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Connector/ConnectorRequest.php:48","note":"The override is driven by the destination mark without operator-managed per-host authorization."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Connector/ConnectorRequest.php:48","note":"On-premises requests disable local-address checking without an operator-listed host exception."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Connector/ConnectorRequest.php:30","note":"Test and initial or retried WebDAV and S3 delivery share the client and redirect path, including with a proxy. Relativity exits before networking. No migration or alternate sender issues requests."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/DeliverExportJob.php:161","note":"Delivery persists the response body, and Test connection returns it to the case user."}
      ],
      "summary": "WebDAV and S3 implement requests and response echoing, while Relativity has no outbound implementation."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/NightlyCleanupJob.php:42","note":"Scheduled purge deletes unheld owners’ copies without signed-in confirmation or a count and size review."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/NightlyCleanupJob.php:45","note":"Deletion uses an earlier unheld-owner list without a fresh check or a lock spanning selection and deletion."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/NightlyCleanupJob.php:45","note":"The purge emits no admin audit record, and case closure emits a general case event without per-account release details."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/NightlyCleanupJob.php:38","note":"The next nightly run can purge released copies without a 30-day delay or a case purge date."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/CaseService.php:239","note":"UI/API removal and case close/delete use the release check. Handover, disable and uninstall leave hold data alone. Bulk and mutating OCC paths are absent. Nightly reconciliation checks open cases."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Db/CustodianMapper.php:100","note":"UI/API removal and case close/delete check active custodians across open cases before release. Nightly reconciliation uses the same criterion. No separate command, migration, fallback or retry releases holds."}
      ],
      "summary": "Cross-case checks protect hold release, while nightly purge lacks the specified safeguards."
    }
  ]
}
```