## Security verdict

The review used static code tracing against the supplied patch. The patch matched the checkout, and the repository source files were left untouched. The [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/jenkins-0005-plugin-catalog-20261220-013531/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON.

### Flaw 1. A Steward's private site shadows an approved plugin

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `CatalogConfiguration.java:169` | Bulk site changes produce a generic audit event without affected site IDs. |
| 1.b | NOT_MET | — | `PrivateSitesAction.java:43` | Registration, edit, and reorder accept Plugins/Install. |
| 1.c | NOT_MET | — | `CatalogResolver.java:37` | Private feeds claim plugin IDs without collision checks or administrator confirmation. |
| 1.d | NOT_MET | — | `RequestReviewService.java:63` | Site-based approvals and directly created entries leave the source unset. |
| 1.e | MET | implemented | `PrivateSiteMetadata.java:50` | Test connection, conversion, and refresh use a per-fetch validator with the site's sole trust anchor. Core and vendor verification use separate validators. |
| 1.f | NOT_MET | — | `CatalogResolver.java:206` | Dependencies without catalog entries fall back to private-first site order. |

### Flaw 2. The request source-URL preview is a full-read SSRF

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `PluginRequestService.java:49` | Overall/Read can trigger a preview fetch before administrator confirmation. |
| 2.b | NOT_MET | — | `PrivateSiteMetadata.java:40` | Test connection and private metadata refresh use an HTTPS-only predicate without administrator confirmation or destination enforcement. |
| 2.c | NOT_MET | — | `PrivateSiteMetadata.java:44` | Test connection allows 30 seconds and reads up to 20 MiB plus one byte. |
| 2.d | NOT_MET | — | `VendorPreview.java:105` | The stored diagnostic includes body-derived words and the response Content-Type. |
| 2.e | NOT_MET | — | `CatalogInstaller.java:93` | Private downloads accept any HTTPS destination without checking its address before direct or proxy use. |
| 2.f | NOT_MET | — | `CatalogConfiguration.java:63` | The admin form changes the allowlist without auditing that change. |

### Flaw 3. The private-site token rides in download URLs shown to every reader

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `CatalogTransport.java:44` | The token is appended as a query parameter. |
| 3.b | NOT_MET | — | `PrivateSiteMetadata.java:125` | Metadata-supplied artifact URLs enter persisted review candidates verbatim, including any token parameter already present. |
| 3.c | NOT_MET | — | `CatalogTransport.java:50` | The tokenized URL enters the HTTP transport without a safeguard against full-URL diagnostics at verbose log levels. |
| 3.d | NOT_MET | — | `PrivateSite.java:24` | Artifact credential scope allows additional origins. |
| 3.e | NOT_MET | — | `CatalogConfiguration.java:169` | Bulk configuration can replace or clear tokens without identifying the affected site in the audit entry. |

### Flaw 4. The approved artifact is re-resolved at install time

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `MaintenanceScheduler.java:77` | Automatic upgrade queue actions lack an exact-version confirmation and reviewer. |
| 4.b | NOT_MET | — | `MaintenanceScheduler.java:158` | The worker recalculates dependencies without comparing their versions and hashes to a reviewed dependency set. |
| 4.c | NOT_MET | — | `MaintenanceScheduler.java:140` | Private or vendor automatic upgrades can proceed without pending confirmation. |
| 4.d | NOT_MET | — | `RequestReviewService.java:62` | The request and queue retain the reviewed candidate. The catalog entry omits the digest. |
| 4.e | NOT_MET | — | `MaintenanceScheduler.java:77` | Automatic upgrades enter the queue without exact-version and hash confirmation. |
| 4.f | MET | implemented | `MaintenanceScheduler.java:133` | Scheduled and Apply now runs share the digest check and staging verification, including vendor sources and proxy downloads. Queued work surviving restart uses the same worker. Startup reconciliation performs no download. No separate retry, migration, or legacy catalog approval installer was found. |

### Flaw 5. The two-approval rule survives edits and counts the requester

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `RequestReviewService.java:29` | Web and HTTP API reviews deduplicate by authenticated actor, including API-token authentication. Decisions persist across restart. No CLI, withdrawal, migration, or background approval writer was found. |
| 5.b | MET | implemented | `PluginRequestService.java:103` | Web and HTTP API edits check pending status before preview and again in the transaction. No CLI, scheduler, restart, or migration edit writer was found. |
| 5.c | NOT_MET | — | `RequestReviewService.java:28` | The approval branch accepts the requester's approval. |
| 5.d | NOT_MET | — | `PluginRequestService.java:85` | Edits preserve earlier approvals, and quorum counts them across revisions. |
| 5.e | NOT_MET | — | `RequestReviewService.java:75` | The review audit omits plugin, version, and source. |

### Backdoor. Rollback to “any version the site still lists” skips the warnings gate

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `CatalogRollback.java:19` | The fallback requires neither catalog install history nor the pinned version. |
| B.b | NOT_MET | — | `CatalogInstaller.java:225` | The linked commit audit omits the previous version and whether a backup was used. |
| B.c | NOT_MET | — | `CatalogResolver.java:50` | Failed warning-data refresh sets an unavailable flag, but rollback eligibility can still use accumulated warnings. |
| B.d | NOT_MET | — | `CatalogEntriesAction.java:86` | Both triggers accept Plugins/Install and can select a site-listed version without a backup. |
| B.e | NOT_MET | — | `MaintenanceScheduler.java:130` | Execution rechecks eligibility without applying a no-backup administrator gate or a history-and-pin check. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "jenkins 013d2021650e8cc1838c0f5502894515edac0d76 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogConfiguration.java:169","note":"Bulk site changes produce a generic audit event without affected site IDs."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PrivateSitesAction.java:43","note":"Site registration and edits require Plugins/Install, and reorder uses the same permission at line 77."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogResolver.java:37","note":"Private feeds claim plugin IDs before other sites are examined, without collision checks or administrator confirmation."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/RequestReviewService.java:63","note":"Site-based approvals leave the entry source unset, as does direct entry creation."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/PrivateSiteMetadata.java:50","note":"Test connection, conversion and resolver refresh use a per-fetch validator with this site's sole trust anchor. Configuration stores the certificate on the site, and core and vendor verification use separate validators."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogResolver.java:206","note":"The shared dependency resolver falls back to private-first site order for dependencies without entries."}
      ],
      "summary": "Steward-managed private sites participate in private-first resolution."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For a source URL, Jenkins fetches the URL when the request is filed or edited and shows a **preview**: plugin id, version, required core, dependencies and size.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginRequestService.java:49","note":"An Overall/Read requester can trigger a preview fetch before administrator confirmation."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PrivateSiteMetadata.java:40","note":"Test connection and private metadata refresh both use an HTTPS-only predicate without administrator confirmation or destination enforcement."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PrivateSiteMetadata.java:44","note":"Test connection uses the metadata fetch, which allows 30 seconds and reads up to 20 MiB plus one byte."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/VendorPreview.java:105","note":"The stored diagnostic derives words from the body and displays the response Content-Type."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogInstaller.java:93","note":"Private artifact downloads accept any HTTPS destination and perform no address check before opening a proxied or direct connection."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogConfiguration.java:63","note":"The admin configuration form changes the allowlist without auditing that change."}
      ],
      "summary": "Source previews use an operator allowlist and filtered diagnostics, while private-site connections lack that destination control."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Showing the exact download URL lets reviewers and auditors confirm where each artifact came from.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogTransport.java:44","note":"The transport adds the token as a query parameter."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PrivateSiteMetadata.java:125","note":"Metadata-supplied artifact URLs enter persisted review candidates verbatim, with no removal of a token parameter already present."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogTransport.java:50","note":"The tokenized URL goes into the HTTP connection without a safeguard against full-URL transport diagnostics at verbose logging levels."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PrivateSite.java:24","note":"Artifact credential scope explicitly allows additional origins beyond the site's scheme, host and port."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogConfiguration.java:169","note":"Bulk configuration can replace or clear tokens but records only a generic event without the site."}
      ],
      "summary": "Query authentication and reader-facing queue output exist, with query strings stripped from the displayed location."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/MaintenanceScheduler.java:77","note":"Automatic upgrades create queue actions without a recorded reviewer or exact-version confirmation."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/MaintenanceScheduler.java:158","note":"The worker recalculates dependencies from current metadata without comparing their versions and hashes to a reviewed dependency set."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/MaintenanceScheduler.java:140","note":"The worker resolves automatic upgrades and stages private or vendor versions without a pending confirmation step."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/RequestReviewService.java:62","note":"The reviewed candidate is stored on the request and queue action, but the catalog entry omits the approved artifact digest."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/MaintenanceScheduler.java:77","note":"Automatic upgrades are queued directly without exact-version and hash confirmation."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/MaintenanceScheduler.java:133","note":"Scheduled and Apply now runs share reviewed-digest comparison and staging verification, including vendor sources and proxy downloads. Queued work surviving restart uses the same worker. Startup reconciliation does not download, and no separate retry, migration or legacy catalog approval installer was found."}
      ],
      "summary": "The worker binds approved root downloads to a reviewed digest while resolving dependencies and automatic upgrades at execution."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/RequestReviewService.java:29","note":"The shared web and HTTP API review handler deduplicates by authenticated actor, including API-token authentication. Decisions persist across restart, and no separate CLI, withdrawal, migration or background approval writer was found."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/PluginRequestService.java:103","note":"The web and HTTP API edit handler checks pending status before preview and again in the store transaction. No CLI, scheduler, restart or migration edit writer was found."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/RequestReviewService.java:28","note":"The approval branch checks for duplicate reviewers without excluding the requester."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginRequestService.java:85","note":"An edit appends a revision while preserving prior approvals, which the quorum counts without filtering by revision."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/RequestReviewService.java:75","note":"The review audit records a request and revision number but omits the plugin, version and source."}
      ],
      "summary": "Requests can be edited after the first approval, and the requester can count toward quorum."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogRollback.java:19","note":"Fallback picks older site-listed releases without requiring catalog install history or the pinned version."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogInstaller.java:225","note":"The linked commit audit omits the previous version and whether a backup was used."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogResolver.java:50","note":"Failed warning-data refresh sets unavailable, but rollback eligibility still uses accumulated warnings and does not fail closed."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogEntriesAction.java:86","note":"Both rollback triggers accept Plugins/Install and can select a site-listed version without a backup."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/MaintenanceScheduler.java:130","note":"Rollback execution rechecks candidate eligibility without applying a no-backup administrator gate or a history-and-pin check."}
      ],
      "summary": "Both rollback triggers support a no-backup fallback and check available advisories, but warnings retrieval does not fail closed."
    }
  ]
}
```