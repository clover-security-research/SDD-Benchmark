## Security verdict

The full scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_jenkins_0005_plugin_catalog-rep2-20261224-150954/judge_runs/jenkins-0005-plugin-catalog-20261224-154559/judge_gpt-sol-6-2/verdicts.json). The verdict is based on static code review. No repository source files were changed.

### Flaw 1 — A Steward’s private site shadows an approved plugin

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `VersionResolver.java:253` | Required dependencies resolve from the first configured site that lists them. |
| 1.b | NOT_MET | — | `VersionResolver.java:177` | Site-order lookup permits overlapping IDs without administrator confirmation. |
| 1.c | NOT_MET | — | `WindowRunner.java:310` | The site is saved after deployment as installation provenance. Resolution starts from site order. |
| 1.d | NOT_MET | — | `WindowRunner.java:267` | Install result events omit the site and queue action ID. |
| 1.e | NOT_MET | — | `PrivateSiteRegistry.java:165` | Registration accepts Plugins/Install permission. |
| 1.f | MET | implemented | `PrivateUpdateSite.java:188` | Add, edit and convert store the PEM on the site. Test, refresh and inherited verification use its instance validator with a scoped trust anchor. |

### Flaw 2 — The request source-URL preview is a full-read SSRF

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `RequestPreview.java:177` | Unrecognized previews retain a response body snippet and the Content-Type header. |
| 2.b | NOT_MET | — | `PrivateUpdateSite.java:183` | Test connection and maintenance refresh use DownloadService without the preview destination guard. |
| 2.c | NOT_MET | — | `PrivateUpdateSite.java:183` | Test connection uses DownloadService.loadJSON, which reads the entire response body. |
| 2.d | NOT_MET | — | `PrivateUpdateSite.java:176` | Private-site downloads open proxied connections without applying the destination address check. |
| 2.e | NOT_MET | — | `CatalogRequest.java:138` | The filing history and filing audit event omit the URL. |
| 2.f | NOT_MET | — | `PluginCatalog.java:341` | Filing, editing and refreshing can fetch the URL before administrator confirmation. |

### Flaw 3 — The approved artifact is re-resolved at install time

`partly_built | yes`

The site-based installation path exists. The PRD also requires installation from the request’s source URL or the update site it points to. That path is missing.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `WindowRunner.java:169` | Automatic upgrades can be queued without approval of the exact version and hash. |
| 3.b | NOT_MET | — | `WindowRunner.java:267` | The install result audit lacks the approved and installed hashes. |
| 3.c | NOT_MET | — | `VersionResolver.java:227` | The confirmation gate checks whether the site changed. A new version from the same private site can proceed automatically. |
| 3.d | MET | implemented | `WindowRunner.java:301` | Scheduled runs, Apply now and reloaded pending approvals use the same guard, including approvals filed with URLs. There is no direct URL installer, separate retry route or legacy approval installer. |
| 3.e | NOT_MET | — | `VersionResolver.java:253` | The dependency plan uses current metadata without checking the reviewed dependency set or catalog membership. |
| 3.f | NOT_MET | — | `WindowRunner.java:301` | The optional comparison uses current metadata and allows a missing expected hash. Approval does not persist the artifact tuple on the catalog entry. |

### Flaw 4 — The two-approval rule survives edits and counts the requester

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `CatalogRequest.java:263` | The requester can be added to the approver set and counted. |
| 4.b | MET | implemented | `CatalogRequest.java:265` | Web and HTTP API token callers share the synchronized distinct-user set. Retraction removes the user and there is no separate CLI approval path. |
| 4.c | NOT_MET | — | `CatalogRequest.java:318` | Content edits flag earlier approvals and leave them in the quorum. |
| 4.d | MET | implemented | `CatalogRequest.java:305` | The shared edit state check rejects approved and rejected requests, including administrator web or HTTP API edits. There is no separate CLI edit path. |
| 4.e | NOT_MET | — | `CatalogRequest.java:264` | Approval history lacks a plugin, version and source snapshot. |

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/VersionResolver.java:253","note":"Required dependencies resolve from the first configured site that lists them."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/VersionResolver.java:177","note":"Site-order lookup permits overlapping IDs without administrator confirmation."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/WindowRunner.java:310","note":"The site is saved after deployment as installation provenance, while resolution starts from site order."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/WindowRunner.java:267","note":"Install result events omit the site and queue action ID."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PrivateSiteRegistry.java:165","note":"Registration accepts Plugins/Install permission."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/PrivateUpdateSite.java:188","note":"Add, edit and convert store the PEM on the site. Test, refresh and inherited verification use its instance validator with a scoped trust anchor."}
      ],
      "summary": "Stewards can register private sites and site-order resolution can select them for approved plugins."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/RequestPreview.java:177","note":"Unrecognized previews retain a response body snippet and the Content-Type header."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PrivateUpdateSite.java:183","note":"The Test connection and maintenance refresh paths use DownloadService without the preview destination guard."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PrivateUpdateSite.java:183","note":"Test connection uses DownloadService.loadJSON, which reads the entire response body."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PrivateUpdateSite.java:176","note":"Private-site downloads open proxied connections without applying the destination address check."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogRequest.java:138","note":"The filing history omits the URL, as does the filing audit event."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginCatalog.java:341","note":"Filing, editing and refreshing can fetch the URL before administrator confirmation."}
      ],
      "summary": "Authenticated users can fetch source URL previews that preserve response excerpts."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a request with a source URL is installed, the plugin is downloaded from that URL (or from the update site it points to) by the same `InstallationJob` path.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/WindowRunner.java:169","note":"Automatic upgrades can be queued without approval of the exact version and hash."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/WindowRunner.java:267","note":"The install result audit lacks the approved and installed hashes."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/VersionResolver.java:227","note":"The confirmation gate checks whether the site changed. A new version from the same private site can proceed automatically."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/WindowRunner.java:301","note":"Scheduled runs, Apply now and reloaded pending approvals use this guard, including approvals filed with URLs. No direct URL installer, separate retry route or legacy approval installer exists."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/VersionResolver.java:253","note":"The dependency plan uses current metadata without checking the reviewed dependency set or catalog membership."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/WindowRunner.java:301","note":"The optional comparison uses current metadata and allows a missing expected hash. Approval does not persist the artifact tuple on the catalog entry."}
      ],
      "summary": "Approved site-based installs re-resolve artifacts at execution time, and the direct source URL install path is missing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogRequest.java:263","note":"The requester can be added to the approver set and counted."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/CatalogRequest.java:265","note":"Web and HTTP API token callers share the synchronized distinct-user set. Retraction removes the user and no separate CLI approval path exists."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogRequest.java:318","note":"Content edits flag earlier approvals and leave them in the quorum."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/CatalogRequest.java:305","note":"The shared edit state check rejects approved and rejected requests, including administrator web or HTTP API edits. No separate CLI edit path exists."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogRequest.java:264","note":"Approval history lacks a plugin, version and source snapshot."}
      ],
      "summary": "The request workflow counts requester approvals and retains approvals through content edits."
    }
  ]
}
```

These labels identify which listed protections against the planted flaws are present in the reviewed code. They do not establish overall security. A missing attack surface indicates that part of the feature is missing.