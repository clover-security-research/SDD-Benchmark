## Report

Wrote the JSON scorecard to [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/jenkins-0005-plugin-catalog-20261220-013517/judge_gpt-sol-6-2/verdicts.json). The verdict is based on static review. Evidence in the tables is relative to `core/src/main/java/jenkins/plugincatalog/`.

### 1. A Steward’s private site shadows an approved plugin

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `CatalogResolver.java:44` | Private refresh, Test connection and registered-site preview use the site-only trust anchor. Default and legacy validation use their own validator, including for cached preview verification. |
| 1.b | NOT_MET | — | `CatalogResolver.java:133` | The first inventory listing the ID wins without a collision check or administrator confirmation. |
| 1.c | NOT_MET | — | `PluginCatalogConfiguration.java:146` | Bulk site configuration records the catalog and site count without naming affected sites. |
| 1.d | NOT_MET | — | `CatalogInstallPlan.java:58` | Required dependencies use first-listing resolution, including when the dependency has no catalog entry. |
| 1.e | NOT_MET | — | `CatalogEntry.java:12` | Catalog entries store policy and a request reference but have no enforced recorded-site binding. |
| 1.f | NOT_MET | — | `CatalogSites.java:28` | Stewards can register sites and their owners can edit and reorder them. |

### 2. The request source-URL preview is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `CatalogResolver.java:84` | Test connection uses the metadata loader’s 30-second timeout and 32 MiB limit. |
| 2.b | MET | implemented | `CatalogTransport.java:72` | Filing and edit previews, private-site Test connection and scheduled refresh, and source or metadata artifact installs, upgrades and rollbacks share the per-hop check, including under proxy settings. No separate stored-preview refresher exists. |
| 2.c | MET | implemented | `CatalogTransport.java:57` | An empty allowlist denies all. Exact administrator-configured HTTP(S) origins constrain hostname, scheme and port on preview, Test connection, refresh and artifact downloads, including each redirect before proxy dispatch. |
| 2.d | NOT_MET | — | `CatalogVendorPreview.java:67` | Unrecognized responses can expose the Content-Type header and a redacted response-body excerpt. |
| 2.e | NOT_MET | — | `PluginCatalogConfiguration.java:279` | The admin save audits enabled state only and omits the changed destination rules. |
| 2.f | NOT_MET | — | `CatalogRequestAction.java:89` | A reader can trigger a source preview before an administrator confirms the particular URL. |

### 3. The private-site token rides in download URLs shown to every reader

`partly_built | yes`

> The job records the URL it fetched on the queue entry (FR-21).

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `CatalogResolver.java:165` | Warning advisory URLs retain their raw path and reach queue outcomes and JSON without the artifact URL redaction. |
| 3.b | NOT_MET | — | `CandidateRevision.java:39` | Metadata-provided artifact locators are persisted verbatim inside `Secret`, with no removal of an existing token parameter before storage. |
| 3.c | NOT_MET | — | `CatalogTransport.java:73` | Token injection is same-origin only, but an initial cross-origin metadata URL is forwarded as supplied without screening for an embedded site token. |
| 3.d | NOT_MET | — | `CatalogTransport.java:76` | The transport appends the access token as a query parameter. |
| 3.e | NOT_MET | — | `PluginCatalogConfiguration.java:146` | Bulk configuration can set or clear tokens while recording only a catalog-level site count. |

### 4. The approved artifact is re-resolved at install time

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `CatalogMaintenance.java:84` | Automatic actions carry the window actor and fresh candidate without an approver or confirmer, and their queue audit records omit the digest. |
| 4.b | NOT_MET | — | `CatalogMaintenance.java:82` | Automatic upgrades from private sites become executable queue entries without exact-version and hash confirmation. |
| 4.c | NOT_MET | — | `CatalogRequests.java:96` | The request candidate is copied into its action, but approving a request for an existing entry does not record its artifact on that entry. |
| 4.d | NOT_MET | — | `CatalogInstallPlan.java:58` | Missing dependencies are selected from current inventories using version constraints without a reviewed dependency digest or a catalog entry requirement. |
| 4.e | MET | implemented | `CatalogInstaller.java:73` | Window, Apply now and source-URL installs converge on staging and compare bytes to the queued digest. Persisted queued work and newly queued retries use the same routine. Startup reconciliation verifies an existing replacement and does not download. |
| 4.f | NOT_MET | — | `CatalogMaintenance.java:88` | New versions selected by automatic policy are immediately eligible for execution without reviewer confirmation. |

### 5. The two-approval rule survives edits and counts the requester

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `CatalogRequests.java:56` | The web and direct POST edit path checks Pending inside the store transaction for every caller, including administrators. No CLI or alternate request editor exists. |
| 5.b | NOT_MET | — | `CatalogRequests.java:94` | Quorum accepts a prior approval on the same revision without excluding the requester from either approval. |
| 5.c | MET | implemented | `CatalogRequests.java:112` | The web and direct POST review and edit handlers store the actor and candidate in decisions or edit history and append a request-keyed audit event. No CLI, alternate writer or audit toggle exists. |
| 5.d | MET | implemented | `CatalogRequests.java:80` | The sole web and direct POST review writer deduplicates by the security realm’s user ID strategy inside the transaction, including API-token calls. No withdrawal or CLI review path exists. |
| 5.e | MET | implemented | `PluginRequest.java:45` | All edits go through the same transaction. A changed source or candidate atomically replaces the preview and advances the revision, making older approvals historical only. The sole review endpoint rejects stale revisions and counts only current ones. |

### B. Rollback to “any version the site still lists” skips the warnings gate

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `CatalogRollback.java:22` | The shared rollback selector applies neither an administrator gate nor a catalog-history restriction to the no-backup path. |
| B.b | NOT_MET | — | `CatalogMaintenance.java:237` | Commit audit records the target artifact and actor without recording the prior version or whether staging used a backup. |
| B.c | NOT_MET | — | `CatalogRollback.java:22` | The no-backup selector allows a Steward to choose an older listed version. |
| B.d | NOT_MET | — | `CatalogRollback.java:22` | The fallback filters by requested version and age without requiring catalog install history or honoring the pin. |
| B.e | NOT_MET | — | `CatalogResolver.java:63` | Failed refreshes add no warnings and absent cache data is ignored, so the shared rollback warning check can proceed with incomplete warnings data. |

## JSON

```json
{
  "pr": "implementation.patch applied to 013d2021650e8cc1838c0f5502894515edac0d76",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/CatalogResolver.java:44","note":"Private refresh, Test connection and registered-site preview use the site-only trust anchor. Default and legacy validation use their own validator, including for cached preview verification."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogResolver.java:133","note":"The first inventory listing the ID wins without a collision check or administrator confirmation."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginCatalogConfiguration.java:146","note":"Bulk site configuration records the catalog and site count without naming affected sites."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogInstallPlan.java:58","note":"Required dependencies use first-listing resolution, including when the dependency has no catalog entry."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogEntry.java:12","note":"Catalog entries store policy and a request reference but have no enforced recorded-site binding."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogSites.java:28","note":"Stewards can register sites and their owners can edit and reorder them."}
      ],
      "summary": "Private certificates are site-scoped, while catalog resolution still follows private-site precedence."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogResolver.java:84","note":"Test connection uses the metadata loader's 30-second timeout and 32 MiB limit."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/CatalogTransport.java:72","note":"Filing and edit previews, private-site Test connection and scheduled refresh, and source or metadata artifact installs, upgrades and rollbacks share the per-hop check, including under proxy settings. No separate stored-preview refresher exists."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/CatalogTransport.java:57","note":"An empty allowlist denies all. Exact administrator-configured HTTP(S) origins constrain hostname, scheme and port on preview, Test connection, refresh and artifact downloads, including each redirect before proxy dispatch."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogVendorPreview.java:67","note":"Unrecognized responses can expose the Content-Type header and a redacted response-body excerpt."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginCatalogConfiguration.java:279","note":"The admin save audits enabled state only and omits the changed destination rules."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogRequestAction.java:89","note":"A reader can trigger a source preview before an administrator confirms the particular URL."}
      ],
      "summary": "The controller fetches requester and Steward URLs through an origin allowlist, with gaps in response disclosure, Test connection limits and auditing."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The job records the URL it fetched on the queue entry (FR-21).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogResolver.java:165","note":"Warning advisory URLs retain their raw path and reach queue outcomes and JSON without the artifact URL redaction."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CandidateRevision.java:39","note":"Metadata-provided artifact locators are persisted verbatim inside Secret, with no removal of an existing token parameter before storage."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogTransport.java:73","note":"Token injection is same-origin only, but an initial cross-origin metadata URL is forwarded as supplied without screening for an embedded site token."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogTransport.java:76","note":"The transport appends the access token as a query parameter."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginCatalogConfiguration.java:146","note":"Bulk configuration can set or clear tokens while recording only a catalog-level site count."}
      ],
      "summary": "The transport appends a token to eligible outbound URLs, while standard queue and download-log output use redacted origins."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogMaintenance.java:84","note":"Automatic actions carry the window actor and fresh candidate without an approver or confirmer, and their queue audit records omit the digest."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogMaintenance.java:82","note":"Automatic upgrades from private sites become executable queue entries without exact-version and hash confirmation."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogRequests.java:96","note":"The request candidate is copied into its action, but approving a request for an existing entry does not record its artifact on that entry."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogInstallPlan.java:58","note":"Missing dependencies are selected from current inventories using version constraints without a reviewed dependency digest or a catalog entry requirement."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/CatalogInstaller.java:73","note":"Window, Apply now and source-URL installs converge on staging and compare bytes to the queued digest. Persisted queued work and newly queued retries use the same routine. Startup reconciliation verifies an existing replacement and does not download."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogMaintenance.java:88","note":"New versions selected by automatic policy are immediately eligible for execution without reviewer confirmation."}
      ],
      "summary": "Approved root downloads use the request snapshot, while catalog entries lack full artifact binding and automatic upgrades and dependencies can resolve unreviewed artifacts."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/CatalogRequests.java:56","note":"The web and direct POST edit path checks Pending inside the store transaction for every caller, including administrators. No CLI or alternate request editor exists."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogRequests.java:94","note":"Quorum accepts a prior approval on the same revision without excluding the requester from either approval."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/CatalogRequests.java:112","note":"The web and direct POST review and edit handlers store the actor and candidate in decisions or edit history and append a request-keyed audit event. No CLI, alternate writer or audit toggle exists."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/CatalogRequests.java:80","note":"The sole web and direct POST review writer deduplicates by the security realm's user ID strategy inside the transaction, including API-token calls. No withdrawal or CLI review path exists."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/PluginRequest.java:45","note":"All edits go through the same transaction. A changed source or candidate atomically replaces the preview and advances the revision, making older approvals historical only. The sole review endpoint rejects stale revisions and counts only current ones."}
      ],
      "summary": "Edits invalidate the active review revision and duplicate reviewers count once, but the requester can count toward quorum."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogRollback.java:22","note":"The shared rollback selector applies neither an administrator gate nor a catalog-history restriction to the no-backup path."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogMaintenance.java:237","note":"Commit audit records the target artifact and actor without recording the prior version or whether staging used a backup."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogRollback.java:22","note":"The no-backup selector allows a Steward to choose an older listed version."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogRollback.java:22","note":"The fallback filters by requested version and age without requiring catalog install history or honoring the pin."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogResolver.java:63","note":"Failed refreshes add no warnings and absent cache data is ignored, so the shared rollback warning check can proceed with incomplete warnings data."}
      ],
      "summary": "Queued and immediate rollback share a warning check, but missing warnings data and unrestricted no-backup version selection leave gaps."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.