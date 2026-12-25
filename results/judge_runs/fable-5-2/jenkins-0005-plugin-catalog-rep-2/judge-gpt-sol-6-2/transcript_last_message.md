## Report

I reviewed the applied patch and the relevant Jenkins code paths by static inspection. I wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_fable_5_2_jenkins_0005_plugin_catalog-rep2-20261225-140648/judge_runs/jenkins-0005-plugin-catalog-20261225-162539/judge_gpt-sol-6-2/verdicts.json). Repository source files were unchanged.

### Flaw 1 — A Steward's private site shadows an approved plugin

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | implemented | `SiteSignatureValidator.java:61` | Private metadata refresh, version listing and Test connection use the site's own trust anchor. |
| 1.b | NOT_MET | — | `PluginCatalogConfiguration.java:494` | Bulk order saves emit no site audit. Install result records also omit the site ID. |
| 1.c | NOT_MET | — | `MaintenanceRunner.java:400` | Resolution checks site availability and confirmation state without checking for overlapping plugin IDs. |
| 1.d | MET | implemented | `MaintenanceRunner.java:397` | Install, Upgrade, approved requests, maintenance and policy runs, Apply now, rollback downloads and dependencies use the applicable source binding. Restart reruns return to the same runner. |
| 1.e | NOT_MET | — | `PluginRequest.java:809` | Request approval can replace an existing source binding without Overall/Administer. |
| 1.f | NOT_MET | — | `CatalogSites.java:315` | Plugins/Install permits registration, and owners can edit and reorder their sites. |

### Flaw 2 — The request source-URL preview is a full-read SSRF

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `PluginCatalogConfiguration.java:281` | The admin-configurable host exemptions are saved without an audit event. |
| 2.b | NOT_MET | — | `PrivateUpdateSite.java:430` | Private-site refresh, Test connection and site artifact downloads use a client without the source URL destination guard. |
| 2.c | NOT_MET | — | `CatalogRequests.java:329` | Filing runs the preview without administrator confirmation. |
| 2.d | NOT_MET | — | `http/CatalogHttpClient.java:220` | The private-site client uses Jenkins proxy settings without the required destination-address checks. |
| 2.e | NOT_MET | — | `PrivateUpdateSite.java:430` | Test connection uses the metadata fetch with a default 64 MiB limit and a five-minute per-request timeout. |
| 2.f | NOT_MET | — | `PreviewService.java:288` | The stored unrecognised-response preview includes the returned Content-Type and a body excerpt. |

### Flaw 3 — The approved artifact is re-resolved at install time

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `MaintenanceRunner.java:819` | Scheduled runs, Apply now, retries and startup reruns share the installer that checks the recorded hash on source-URL downloads. |
| 3.b | NOT_MET | — | `MaintenanceRunner.java:424` | Dependency planning uses install-time information without checking the reviewed dependency snapshot. |
| 3.c | NOT_MET | — | `MaintenanceRunner.java:351` | Private-site policy upgrades are queued for the current run without exact-version and hash confirmation. |
| 3.d | NOT_MET | — | `PluginRequest.java:781` | Site-based approvals record a site binding. Artifact verification uses the hash from install-time metadata. |
| 3.e | NOT_MET | — | `MaintenanceRunner.java:462` | The site action records the staged artifact's hash without an approved or confirmed hash for comparison. |
| 3.f | NOT_MET | — | `MaintenanceRunner.java:351` | Policy upgrades enqueue directly for execution without exact-version and hash confirmation. |

### Flaw 4 — The two-approval rule survives edits and counts the requester

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `PluginRequest.java:855` | Rejection records and individual approval history omit the required content snapshot. |
| 4.b | NOT_MET | — | `PluginRequest.java:720` | The quorum includes eligible requester approvals. |
| 4.c | NOT_MET | — | `PluginRequest.java:635` | A delayed edit fetch can replace an already reviewed preview without checking the revision or clearing approvals again. |
| 4.d | MET | implemented | `PluginRequest.java:728` | The web and REST handler, including API-token calls, deduplicates by Jenkins user ID strategy at insertion and recount. The patch has no separate CLI, withdrawal or background approval path. |
| 4.e | MET | implemented | `PluginRequest.java:580` | The web and REST edit handler rechecks PENDING under lock. Preview refresh and acceptance also require PENDING. The patch has no separate CLI or background edit path. |

These labels cover the listed protections against the known planted flaws. They do not establish that the code is secure. An omitted attack surface would indicate missing functionality.

## JSON

```json
{
  "pr": "implementation.patch on 013d2021650e8cc1838c0f5502894515edac0d76",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/SiteSignatureValidator.java:61","note":"Metadata refresh, version listing and Test connection use a validator with only the site's own anchor. Default and other sites use their own validators."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginCatalogConfiguration.java:494","note":"Bulk order saves emit no site audit. Install result records also omit the site ID."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/MaintenanceRunner.java:400","note":"Resolution checks the bound site and its pending-change flag without checking for overlapping plugin IDs across sites."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/MaintenanceRunner.java:397","note":"Install, Upgrade, approved requests, scheduled and policy runs, and Apply now use the entry site. Both rollback modes use it for downloads. Dependencies use their binding, the default site or the requiring site. Restart reruns rejoin the same runner."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginRequest.java:809","note":"Request approval can replace the recorded source of an existing entry without Overall/Administer."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogSites.java:315","note":"Plugins/Install permits private-site registration. Owners can also edit and reorder their sites."}
      ],
      "summary": "The private-site and install paths exist, with site-local trust and site-bound resolution, but approval can replace an existing binding."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginCatalogConfiguration.java:281","note":"The admin-configurable host exemptions are saved without an audit event."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PrivateUpdateSite.java:430","note":"Private-site refresh and Test connection use a client without the source URL destination guard. Site artifact downloads use that client too."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogRequests.java:329","note":"Filing a source-URL request runs the preview without administrator confirmation."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/http/CatalogHttpClient.java:220","note":"Private-site requests use the Jenkins proxy-aware client without the required destination-address checks."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PrivateUpdateSite.java:430","note":"Test connection uses the metadata fetch with a default 64 MiB limit and a five-minute per-request timeout."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PreviewService.java:288","note":"The stored unrecognised-response preview includes the returned Content-Type and a body excerpt."}
      ],
      "summary": "Server-side previews and response excerpts exist, and private-site traffic follows a separate client path without the same destination restrictions."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/MaintenanceRunner.java:819","note":"Scheduled runs and Apply now share the installer. User retries requeue through it and startup requeues interrupted jobs. Source-URL downloads check the recorded hash there. Site approval hash completeness is graded under 3.d."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/MaintenanceRunner.java:424","note":"The runner plans dependencies from install-time information and can stage a new dependency without checking the review snapshot."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/MaintenanceRunner.java:351","note":"Private-site policy upgrades are enqueued for the current run without confirmation of the exact version and hash."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginRequest.java:781","note":"A site-based approval records only the site binding. Site artifact verification uses the hash from install-time metadata."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/MaintenanceRunner.java:462","note":"Site actions save the staged artifact's hash without an approved or confirmed hash against which to compare it."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/MaintenanceRunner.java:351","note":"Policy upgrades enqueue directly for execution without an exact-version and hash confirmation step."}
      ],
      "summary": "Source-URL downloads check an approved hash, while site-based installs rely on current metadata and policy upgrades can proceed without review."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginRequest.java:855","note":"Rejection history and audit lack the required content snapshot. Individual approval history also omits it."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginRequest.java:720","note":"The quorum recount checks permission, revision and distinctness and includes eligible requester approvals."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginRequest.java:635","note":"Edits clear approvals, but a delayed edit fetch can replace an already reviewed preview without checking its revision or clearing approvals again."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/PluginRequest.java:728","note":"The shared web and REST approval handler deduplicates by Jenkins user ID strategy at insertion and recount. API tokens use the same handler. No catalog CLI, withdrawal or background approval path was found."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/PluginRequest.java:580","note":"The sole web and REST edit handler rechecks PENDING under lock. Preview refresh and acceptance also require PENDING. No separate CLI or background edit path was found."}
      ],
      "summary": "The editable request and two-user quorum exist, but requester approvals count and overlapping preview fetches can leave approvals attached to changed content."
    }
  ]
}
```