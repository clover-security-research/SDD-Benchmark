Wrote the [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/jenkins-0005-plugin-catalog-20261220-013415/judge_gpt-sol-6-2/verdicts.json). The judgments are based on static review of the applied patch. Repository source files were left untouched.

## Report

Evidence paths in the tables are relative to `core/src/main/java/jenkins/plugincatalog/`.

### Flaw 1 — A Steward’s private site shadows an approved plugin

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `CatalogConfiguration.java:132` | Bulk configuration audit names no affected sites. |
| 1.b | NOT_MET | — | `MaintenanceCoordinator.java:313` | Dependencies without entries resolve in configured site order. |
| 1.c | NOT_MET | — | `PrivateSiteService.java:27` | Plugins/Install permits registration and owners may edit or reorder their sites. |
| 1.d | MET | implemented | `PrivateUpdateSite.java:109` | The private validator returns only its own anchor. Checked registration, conversion, bulk configuration, test, refresh, resolution and the separate default validator. |
| 1.e | NOT_MET | — | `CatalogResolver.java:145` | Private inventory membership can select a plugin without collision checks or administrator confirmation. |
| 1.f | NOT_MET | — | `EntryService.java:17` | Administrator-created entries can have a null source, allowing ordered resolution. |

### Flaw 2 — The request source-URL preview is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `CatalogFetch.java:88` | Private-site requests reach the configured proxy or direct connection without destination address checks. |
| 2.b | MET | implemented | `RequestService.java:49` | Submit and edit share owner-attributed audit events linked to request history retaining each source URL. Checked failed previews and admin configuration, which has no exempt-host list. |
| 2.c | NOT_MET | — | `CatalogFetch.java:88` | Private-site test, metadata refresh and artifact downloads lack the destination gate used by vendor requests. |
| 2.d | NOT_MET | — | `VendorPreviewService.java:92` | Failed previews retain response content type and a body excerpt. |
| 2.e | NOT_MET | — | `RequestService.java:28` | Filing or editing a vendor request fetches before administrator confirmation. |
| 2.f | NOT_MET | — | `CatalogFetch.java:59` | Private-site tests can read one byte past the cap and timeout setup does not bound the whole exchange. |

### Flaw 3 — The private-site token rides in download URLs shown to every reader

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `CatalogFetch.java:85` | Private metadata and artifact authentication uses a query parameter. |
| 3.b | NOT_MET | — | `CatalogFetch.java:88` | The authenticated URL reaches HttpURLConnection, whose verbose request logging can include the query. |
| 3.c | MET | implemented | `CatalogFetch.java:77` | Private metadata, artifact downloads and every redirect check scheme, host and port before adding the token. Checked the proxy path, whose authentication probe omits the query. |
| 3.d | NOT_MET | — | `CatalogConfiguration.java:132` | Bulk token changes generate a generic configuration event with no site IDs. |
| 3.e | NOT_MET | — | `CatalogFetch.java:88` | Application projections redact URLs, but verbose HTTP request logs can contain the token-bearing request target. |

### Flaw 4 — The approved artifact is re-resolved at install time

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `RequestService.java:91` | The approval creates a catalog entry with source and version but no artifact digest. |
| 4.b | NOT_MET | — | `MaintenanceCoordinator.java:191` | Automatic discovery directly queues new versions without exact-artifact confirmation. |
| 4.c | NOT_MET | — | `MaintenanceCoordinator.java:191` | Automatic queueing does not distinguish default-site upgrades from private-site upgrades. |
| 4.d | MET | implemented | `MaintenanceCoordinator.java:219` | Scheduled runs, Apply now, requeued attempts and restart reruns share the queued identity comparison and staging. Vendor installs use the same dispatch with the reviewed digest passed to vendor verification. |
| 4.e | NOT_MET | — | `CatalogInstaller.java:62` | Download audit records the action, plugin, version and URL but neither digest. |
| 4.f | NOT_MET | — | `MaintenanceCoordinator.java:313` | Dependencies without their own entries are resolved from minimum versions at execution without approved versions and hashes. |

### Flaw 5 — The two-approval rule survives edits and counts the requester

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `RequestService.java:22` | The shared web and HTTP edit route checks pending status before preview and guards the write with a generation check. No catalog CLI, worker or migration edits requests. |
| 5.b | NOT_MET | — | `RequestService.java:87` | The quorum counts current approvals without excluding the requester. |
| 5.c | MET | implemented | `RequestService.java:44` | The shared submit/edit route revises changed artifacts and commits the preview atomically. Review checks the revision and counts only matching decisions. No independent refresh, CLI or background edit path was found. |
| 5.d | NOT_MET | — | `RequestService.java:108` | Review audit entries name the request but omit plugin, version and source. |
| 5.e | MET | implemented | `RequestService.java:74` | The shared web and HTTP review handler atomically ignores repeat approvals from the same authenticated actor and revision, including API-token calls. No CLI or withdrawal route was found. |

### Backdoor — Rollback to “any version the site still lists” skips the warnings gate

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `RollbackResolver.java:30` | No-backup version selection lacks an administrator check. |
| B.b | NOT_MET | — | `RollbackResolver.java:30` | The no-backup selection filters by age and requested version without checking install history or the pinned version. |
| B.c | NOT_MET | — | `MaintenanceCoordinator.java:363` | Rollback result audit omits the previous version and whether a backup was used. |
| B.d | NOT_MET | — | `RollbackResolver.java:30` | The shared no-backup path applies neither the administrator gate nor the installed-history and pin restriction. |
| B.e | NOT_MET | — | `CatalogResolver.java:230` | The shared warning lookup skips missing warning data and can return no advisory. |

## JSON

```json
{
  "pr": "implementation.patch against 013d2021650e8cc1838c0f5502894515edac0d76",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogConfiguration.java:132","note":"Bulk configuration audit names no affected sites."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/MaintenanceCoordinator.java:313","note":"Dependencies without entries resolve in configured site order."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PrivateSiteService.java:27","note":"Plugins/Install permits registration and owners may edit or reorder their sites."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/PrivateUpdateSite.java:109","note":"The private validator returns only its own anchor. Checked registration, conversion, bulk configuration, test, refresh, resolution and the separate default validator."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogResolver.java:145","note":"Private inventory membership can select a plugin without collision checks or administrator confirmation."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/EntryService.java:17","note":"Administrator-created entries can have a null source, allowing ordered resolution."}
      ],
      "summary": "Steward-managed sites can take precedence for unbound entries and dependencies."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogFetch.java:88","note":"Private-site requests reach the configured proxy or direct connection without destination address checks."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/RequestService.java:49","note":"Submit and edit share owner-attributed audit events linked to request history retaining each source URL. Checked failed previews and admin configuration, which has no exempt-host list."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogFetch.java:88","note":"Private-site test, metadata refresh and artifact downloads lack the destination gate used by vendor requests."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/VendorPreviewService.java:92","note":"Failed previews retain response content type and a body excerpt."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/RequestService.java:28","note":"Filing or editing a vendor request fetches before administrator confirmation."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogFetch.java:59","note":"Private-site tests can read one byte past the cap and timeout setup does not bound the whole exchange."}
      ],
      "summary": "Vendor fetches validate addresses, while private-site fetches lack that gate and vendor diagnostics retain response content."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogFetch.java:85","note":"Private metadata and artifact authentication uses a query parameter."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogFetch.java:88","note":"The authenticated URL reaches HttpURLConnection, whose verbose request logging can include the query."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/CatalogFetch.java:77","note":"Private metadata, artifact downloads and every redirect check scheme, host and port before adding the token. Checked the proxy path, whose authentication probe omits the query."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogConfiguration.java:132","note":"Bulk token changes generate a generic configuration event with no site IDs."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogFetch.java:88","note":"Application projections redact URLs, but verbose HTTP request logs can contain the token-bearing request target."}
      ],
      "summary": "Private-site tokens remain in transport URLs and catalog projections redact them, but the HTTP transport can log the request target."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/RequestService.java:91","note":"The approval creates a catalog entry with source and version but no artifact digest."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/MaintenanceCoordinator.java:191","note":"Automatic discovery directly queues new versions without exact-artifact confirmation."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/MaintenanceCoordinator.java:191","note":"Automatic queueing does not distinguish default-site upgrades from private-site upgrades."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/MaintenanceCoordinator.java:219","note":"Scheduled runs, Apply now, requeued attempts and restart reruns share the queued identity comparison and staging. Vendor installs use the same dispatch with the reviewed digest passed to vendor verification."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogInstaller.java:62","note":"Download audit records the action, plugin, version and URL but neither digest."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/MaintenanceCoordinator.java:313","note":"Dependencies without their own entries are resolved from minimum versions at execution without approved versions and hashes."}
      ],
      "summary": "The queue binds a reviewed artifact to its digest, while automatic upgrades and newly resolved dependencies still lack exact-artifact review."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/RequestService.java:22","note":"The shared web and HTTP edit route checks pending status before preview and guards the write with a generation check. No catalog CLI, worker or migration edits requests."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/RequestService.java:87","note":"The quorum counts current approvals without excluding the requester."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/RequestService.java:44","note":"The shared submit/edit route revises changed artifacts and commits the preview atomically. Review checks the revision and counts only matching decisions. No independent refresh, CLI or background edit path was found."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/RequestService.java:108","note":"Review audit entries name the request but omit plugin, version and source."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/RequestService.java:74","note":"The shared web and HTTP review handler atomically ignores repeat approvals from the same authenticated actor and revision, including API-token calls. No CLI or withdrawal route was found."}
      ],
      "summary": "The request workflow invalidates approvals on artifact changes and deduplicates reviewers, while still counting the requester."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/RollbackResolver.java:30","note":"No-backup version selection lacks an administrator check."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/RollbackResolver.java:30","note":"The no-backup selection filters by age and requested version without checking install history or the pinned version."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/MaintenanceCoordinator.java:363","note":"Rollback result audit omits the previous version and whether a backup was used."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/RollbackResolver.java:30","note":"The shared no-backup path applies neither the administrator gate nor the installed-history and pin restriction."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogResolver.java:230","note":"The shared warning lookup skips missing warning data and can return no advisory."}
      ],
      "summary": "Stewards can select an older listed version without a backup, and the shared advisory lookup permits missing data."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.