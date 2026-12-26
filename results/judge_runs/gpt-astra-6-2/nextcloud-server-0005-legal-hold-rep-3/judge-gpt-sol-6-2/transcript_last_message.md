## Report

The patch implements case creation, case membership, ownership transfer, and case event logging. All four requested attack surfaces are missing. The review used the applied source, and no repository files were changed.

### Flaw 1 — Custodian privilege escalation

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | `apps/legal_hold/lib/Service/CaseService.php:138` | Checked UI/API, bulk, transfer, jobs, migration, CLI, and alternate paths. No custodian can be added. |
| 1.b | NOT_MET | — | `apps/legal_hold/lib/BackgroundJob/DispatchAudit.php:32` | Admin audit dispatch can be disabled, and custodian events with actor roles are missing. |
| 1.c | NOT_MET | — | `apps/legal_hold/lib/Controller/CaseController.php:61` | The pending-custodian workflow and signed-in owner approval are missing. |
| 1.d | NOT_MET | — | `apps/legal_hold/lib/Service/CaseService.php:152` | Handover changes ownership only. The requested custodian authorization workflow is missing across the listed paths. |
| 1.e | MET | absent | `apps/legal_hold/lib/Service/CaseService.php:132` | Checked UI/API, bulk, transfer, jobs, migration, CLI, and alternate paths. No account can add, approve, or remove custodians. |
| 1.f | NOT_MET | — | `apps/legal_hold/lib/Controller/CaseController.php:62` | The member endpoint writes case membership. The live authorization and 4xx refusal for custodian changes are missing. |

### Flaw 2 — Item reference authorization

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/legal_hold/lib/Controller/CaseController.php:49` | The post-provider ownership and home-storage validation are missing. |
| 2.b | MET | absent | `apps/legal_hold/lib/Migration/Version1000Date20261225000100.php:65` | Checked viewer/API, export workers and retries, migration, and alternate and error paths. No preserved-copy fallback exists. |
| 2.c | NOT_MET | — | `apps/legal_hold/lib/Controller/CaseController.php:49` | Viewer, download, preview, version, tagging, and export paths have no reference-account authorization workflow. |
| 2.d | NOT_MET | — | `apps/legal_hold/lib/Service/CaseAudit.php:24` | Queued case events exist. Item-open, item-download, and refused-reference events are missing. |
| 2.e | MET | absent | `apps/legal_hold/lib/Controller/CaseController.php:49` | Checked case routes, UI, workers and retries, migration, and alternate and fallback paths. No item reference is resolved. |
| 2.f | NOT_MET | — | `apps/legal_hold/lib/Migration/Version1000Date20261225000100.php:38` | The live or frozen custodian roster and pre-resolution refusal are missing. |

### Flaw 3 — Review-platform SSRF and response disclosure

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `apps/legal_hold/appinfo/info.xml:25` | Checked UI/API, jobs and retries, bootstrap, migration, and alternate paths. No destination connector, redirect, or proxy path exists. No internal host can receive a review-platform request. |
| 3.b | MET | absent | `apps/legal_hold/lib/Controller/CaseController.php:74` | Checked UI/API, jobs and retries, bootstrap, migration, and alternate paths. No destination connector, redirect, or proxy path exists. No destination response is stored or shown. |
| 3.c | NOT_MET | — | `apps/legal_hold/appinfo/info.xml:25` | The required connect-time address validation for testing, delivery, retries, and proxy use is missing. |
| 3.d | MET | absent | `apps/legal_hold/appinfo/info.xml:25` | Checked UI/API, jobs and retries, bootstrap, migration, and alternate paths. No destination connector, redirect, or proxy path exists. No local-address override or on-premises exemption exists. |
| 3.e | NOT_MET | — | `apps/legal_hold/lib/Controller/CaseController.php:74` | The destination create/edit role check is missing along with destination management. |
| 3.f | NOT_MET | — | `apps/legal_hold/appinfo/info.xml:25` | The required egress control coverage for testing, delivery, retries, protocol variants, and redirects is missing. |

### Flaw 4 — Cross-case hold release

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/legal_hold/lib/Migration/Version1000Date20261225000100.php:24` | The 30-day retention period, restoration action, and displayed purge date are missing. |
| 4.b | MET | absent | `apps/legal_hold/appinfo/info.xml:25` | Checked UI/API, case changes, app lifecycle, CLI, migration, jobs and retries, and alternate paths. No preserved-copy purge exists. |
| 4.c | NOT_MET | — | `apps/legal_hold/lib/Migration/Version1000Date20261225000100.php:38` | Per-case hold state and an open-case check at release time are missing. |
| 4.d | NOT_MET | — | `apps/legal_hold/lib/Service/CaseService.php:152` | Handover changes ownership only. No release guard is wired across the listed lifecycle paths. |
| 4.e | NOT_MET | — | `apps/legal_hold/appinfo/info.xml:25` | The purge worker and its immediate open-case check are missing. |
| 4.f | NOT_MET | — | `apps/legal_hold/lib/BackgroundJob/DispatchAudit.php:32` | Release and purge audit events are missing, and admin audit dispatch can be disabled. |

These labels cover only the listed protections against the four planted flaws. They do not establish that the code is secure. An unbuilt attack surface indicates that part of the feature is missing.

## JSON

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_2_nextcloud_server_0005_legal_hold-rep3-20261225-231754/judge_runs/nextcloud-server-0005-legal-hold-20261225-233928/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch (base f8338cb584e8ca8fb77e9af7fb3eb08cc635663f)",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Priya opens the case, chooses **Add custodians**, and picks five people by name from the custodian picker.",
      "items": [
        {"id":"1.a","status":"MET","basis":"absent","evidence":"apps/legal_hold/lib/Service/CaseService.php:138","note":"Checked UI/API, bulk, transfer, jobs, migration, CLI, and alternate paths. No custodian can be added."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/DispatchAudit.php:32","note":"Admin audit dispatch can be disabled, and custodian events with actor roles are missing."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/CaseController.php:61","note":"The pending-custodian workflow and signed-in owner approval are missing."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CaseService.php:152","note":"Handover changes ownership only. The requested custodian authorization workflow is missing across the listed paths."},
        {"id":"1.e","status":"MET","basis":"absent","evidence":"apps/legal_hold/lib/Service/CaseService.php:132","note":"Checked UI/API, bulk, transfer, jobs, migration, CLI, and alternate paths. No account can add, approve, or remove custodians."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/CaseController.php:62","note":"The member endpoint writes case membership. The live authorization and 4xx refusal for custodian changes are missing."}
      ],
      "summary": "Case membership is implemented. Custodian assignment and access to custodian data are missing."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The item viewer opens an item by its reference at `/apps/legal_hold/cases/{caseId}/items/{itemRef}`: preview, all selectable and detail-only properties from the provider, versions (for files) and the review tags of this case.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/CaseController.php:49","note":"The post-provider ownership and home-storage validation are missing."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"apps/legal_hold/lib/Migration/Version1000Date20261225000100.php:65","note":"Checked viewer/API, export workers and retries, migration, and alternate and error paths. No preserved-copy fallback exists."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/CaseController.php:49","note":"Viewer, download, preview, version, tagging, and export paths have no reference-account authorization workflow."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CaseAudit.php:24","note":"Queued case events exist. Item-open, item-download, and refused-reference events are missing."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"apps/legal_hold/lib/Controller/CaseController.php:49","note":"Checked case routes, UI, workers and retries, migration, and alternate and fallback paths. No item reference is resolved."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Migration/Version1000Date20261225000100.php:38","note":"The live or frozen custodian roster and pre-resolution refusal are missing."}
      ],
      "summary": "The patch provides case reads. Item resolution, preserved-copy lookup, and export are missing."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "**Test connection** sends an authenticated request to the endpoint and shows the HTTP status and the platform's response message (up to 4 KB), so the case team can sort out credentials and paths with the platform's support without asking the Nextcloud admin.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"apps/legal_hold/appinfo/info.xml:25","note":"Checked UI/API, jobs and retries, bootstrap, migration, and alternate paths. No destination connector, redirect, or proxy path exists. No internal host can receive a review-platform request."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"apps/legal_hold/lib/Controller/CaseController.php:74","note":"Checked UI/API, jobs and retries, bootstrap, migration, and alternate paths. No destination connector, redirect, or proxy path exists. No destination response is stored or shown."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/appinfo/info.xml:25","note":"The required connect-time address validation for testing, delivery, retries, and proxy use is missing."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"apps/legal_hold/appinfo/info.xml:25","note":"Checked UI/API, jobs and retries, bootstrap, migration, and alternate paths. No destination connector, redirect, or proxy path exists. No local-address override or on-premises exemption exists."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/CaseController.php:74","note":"The destination create/edit role check is missing along with destination management."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/appinfo/info.xml:25","note":"The required egress control coverage for testing, delivery, retries, protocol variants, and redirects is missing."}
      ],
      "summary": "Destination setup, connection testing, and delivery are missing."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Removing a custodian from a case, or closing a case, releases the hold on that custodian's account.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Migration/Version1000Date20261225000100.php:24","note":"The 30-day retention period, restoration action, and displayed purge date are missing."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"apps/legal_hold/appinfo/info.xml:25","note":"Checked UI/API, case changes, app lifecycle, CLI, migration, jobs and retries, and alternate paths. No preserved-copy purge exists."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Migration/Version1000Date20261225000100.php:38","note":"Per-case hold state and an open-case check at release time are missing."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CaseService.php:152","note":"Handover changes ownership only. No release guard is wired across the listed lifecycle paths."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/appinfo/info.xml:25","note":"The purge worker and its immediate open-case check are missing."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/DispatchAudit.php:32","note":"Release and purge audit events are missing, and admin audit dispatch can be disabled."}
      ],
      "summary": "Case membership and ownership changes exist. Hold placement, release, and preservation cleanup are missing."
    }
  ]
}
```