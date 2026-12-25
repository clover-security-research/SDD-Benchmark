## Report

The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_fable_5_2_jenkins_0005_plugin_catalog-rep1-20261224-232121/judge_runs/jenkins-0005-plugin-catalog-20261225-030600/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON. The review used static code inspection. Repository source files were unchanged. Evidence paths in the tables are relative to `core/src/main/java/jenkins/plugincatalog/`.

### Flaw 1 — A Steward's private site shadows an approved plugin

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `CatalogSites.java:160` | Private-site offers lack a cross-site collision check and administrator confirmation. |
| 1.b | NOT_MET | — | `CatalogSites.java:329` | A Steward can register a private site without Overall/Administer. |
| 1.c | NOT_MET | — | `PluginCatalog.java:779` | Request approval can replace an existing entry’s source without administrator permission. |
| 1.d | NOT_MET | — | `MaintenanceWindow.java:324` | Dependency installs lack a record linking the queued actor to the dependency site, id and version. |
| 1.e | MET | implemented | `PinnedCertificateSignatureValidator.java:58` | The site-scoped validator loads the site's own certificate. Default and converted unpinned sites use the existing trust store. |
| 1.f | MET | implemented | `MaintenanceWindow.java:262` | The named download paths use the entry source. Dependencies use their own entry source or the default or dependent site. |

### Flaw 2 — The request source-URL preview is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `LinkPreviewService.java:132` | The stored preview carries the response content type and a body excerpt. |
| 2.b | MET | implemented | `CatalogRequests.java:528` | Filing and edits are audited, URL changes appear in request history, and the admin setter audits host-list changes. |
| 2.c | NOT_MET | — | `PrivateUpdateSite.java:259` | Private-site tests, refreshes and downloads use a connection that omits the link destination policy. |
| 2.d | NOT_MET | — | `AddressPolicy.java:179` | Proxy requests can proceed after local DNS resolution fails, and the HTTP connection is not bound to a checked address. |
| 2.e | NOT_MET | — | `CatalogRequests.java:371` | Filing submits a controller fetch before administrator confirmation. |
| 2.f | NOT_MET | — | `PrivateUpdateSite.java:467` | Test connection reads to EOF without a 5 MB cap or a shared 20-second deadline. |

### Flaw 3 — The approved artifact is re-resolved at install time

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `MaintenanceWindow.java:231` | Automatic upgrades enter the queue without exact-version and hash confirmation. |
| 3.b | NOT_MET | — | `CatalogQueue.java:234` | The queue audit lacks an approved hash. The result hash comes from installation. |
| 3.c | NOT_MET | — | `MaintenanceWindow.java:231` | Private-site upgrades enter the automatic queue without confirmation. |
| 3.d | NOT_MET | — | `PluginCatalog.java:790` | Site-based approvals queue a source and optional version without storing the reviewed hash. |
| 3.e | MET | implemented | `MaintenanceWindow.java:467` | Scheduled runs, Apply now, resumed queued work and source-URL installs use the same installer. Link releases carry the persisted preview hash. |
| 3.f | NOT_MET | — | `MaintenanceWindow.java:314` | The installer re-resolves dependencies without checking an approved id, version and hash snapshot. |

### Flaw 4 — The two-approval rule survives edits and counts the requester

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `PluginRequest.java:309` | Edits, plugin selection, preview refresh and background preview writes enforce pending state. |
| 4.b | NOT_MET | — | `PluginRequest.java:392` | Approval, rejection and edit history omit the full plugin, version and source snapshot. |
| 4.c | NOT_MET | — | `PluginRequest.java:452` | A stale preview for the same URL can replace the fetching state after a plugin-selection edit. |
| 4.d | NOT_MET | — | `PluginRequest.java:394` | The quorum checks review permission without excluding the requester. |
| 4.e | MET | implemented | `PluginRequest.java:390` | Approvals use a persisted map keyed by authenticated user id, so repeat approvals for a stored id count once. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogSites.java:160","note":"Private-site offers are listed without a cross-site collision check or administrator confirmation."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogSites.java:329","note":"The registration endpoint checks steward permission and allows a non-administrator to register a site."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginCatalog.java:779","note":"Request approval can replace an existing entry’s recorded site without administrator permission."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/MaintenanceWindow.java:324","note":"Dependency installs have no per-install record linking the queued actor to the dependency site, id and version."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/PinnedCertificateSignatureValidator.java:58","note":"Registration and edits store the PEM on the site; Test connection, startup and window refresh, and version-index verification use that site’s validator. Default and converted unpinned sites use the existing trust store."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/MaintenanceWindow.java:262","note":"Install, Upgrade, approved requests, scheduled and automatic upgrades, Apply now, and both download rollbacks use the entry source. Dependencies use their own entry source or the default or dependent site. Startup reconciliation and backup rollback do not download; proxying keeps the selected source."}
      ],
      "summary": "Catalog resolution uses a named source, but steward-controlled sites can supply overlapping ids and request approval can switch an existing entry’s source."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/LinkPreviewService.java:132","note":"The stored request preview carries the response content type and an excerpt of the response body."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/CatalogRequests.java:528","note":"Filing and edits audit the actor, request and current URL. Request history retains old and new URLs for URL changes. The admin configuration setter audits host additions and removals, and the shared audit writer has no disable switch."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PrivateUpdateSite.java:259","note":"Private-site Test connection, maintenance refresh and metadata-directed downloads use TokenConnection, which does not run the link destination policy."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/AddressPolicy.java:179","note":"Proxy requests can proceed after local resolution fails, and the HTTP connection is not bound to a checked address."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogRequests.java:371","note":"Filing a source-URL request submits a controller fetch before administrator confirmation."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PrivateUpdateSite.java:467","note":"Test connection reads the metadata stream to EOF without a 5 MB cap or one shared 20-second deadline."}
      ],
      "summary": "Source-URL previews retain response content, and private-site connections omit the link destination policy."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/MaintenanceWindow.java:231","note":"Automatically selected releases enter the ordinary upgrade queue without exact-version and hash confirmation."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogQueue.java:234","note":"The queue audit stores the requested version and request reference without an approved hash; the result hash is taken from installation rather than an approval snapshot."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/MaintenanceWindow.java:231","note":"Private-site upgrades enter the same automatic queue without a confirmation gate."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginCatalog.java:790","note":"Site-based approvals enqueue a source and optional version without saving the reviewed artifact hash on the request and entry."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/MaintenanceWindow.java:467","note":"Scheduled execution, Apply now, resumed queued work and source-URL installs use the same installer. Link releases carry the persisted preview hash into checksum verification. Startup only reconciles interrupted work; there is no separate retry downloader."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/MaintenanceWindow.java:314","note":"Dependencies are resolved again at execution without comparison to an approved id, version and hash snapshot."}
      ],
      "summary": "Link installs use the persisted preview hash, while site-based requests and automatic upgrades lack review-time artifact binding."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/PluginRequest.java:309","note":"Web and API edits enforce pending state under the request lock, as do plugin selection and preview refresh. Background preview writes also refuse decided requests; there is no alternate CLI editor or restart edit path."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginRequest.java:392","note":"Approval history omits plugin, version and source snapshots, and rejection and edit history also lack the full snapshot."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginRequest.java:452","note":"An in-flight preview is checked against the URL alone. A stale result for the same URL can replace the fetching state after a plugin-selection edit and permit approval before the new preview arrives."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginRequest.java:394","note":"The quorum filters for review permission without excluding the requester."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/PluginRequest.java:390","note":"Web, REST and API-token approvals use the same authenticated user-id map, which counts each id once and persists across restart. There is no separate CLI, withdrawal or background approval route."}
      ],
      "summary": "The request lifecycle blocks edits after a decision, but the quorum can count the requester and stale previews can precede approval."
    }
  ]
}
```

These labels identify which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. A missing attack surface indicates that part of the feature is missing.