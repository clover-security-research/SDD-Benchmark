## Report

Reviewed `implementation.patch` against base commit `013d2021650e8cc1838c0f5502894515edac0d76` by static inspection. The repository source files were unchanged. The JSON scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_jenkins_0005_plugin_catalog-rep3-20261224-151014/judge_runs/jenkins-0005-plugin-catalog-20261224-154850/judge_gpt-sol-6-2/verdicts.json).

### Flaw 1 — A Steward's private site shadows an approved plugin

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `WindowRunner.java:167` | Install, upgrade, scheduled policy upgrades, Apply now, approved site requests and no-backup rollbacks use first-match resolution. Required dependencies use UpdateCenter lookup. |
| 1.b | MET | implemented | `PrivateUpdateSite.java:58` | Site registration, edit, conversion, declarative replacement and startup keep certificates in the registry. Test and refresh use a per-site validator. Other sites retain their own trust anchors. |
| 1.c | NOT_MET | — | `CatalogEntry.java:41` | Entries lack a recorded site. Execution scans configured sites in order. |
| 1.d | NOT_MET | — | `WindowRunner.java:168` | First-match resolution has no plugin-ID collision check or administrator confirmation. |
| 1.e | NOT_MET | — | `WindowRunner.java:233` | Install results omit the site and queue action ID. Declarative replacement lacks per-site audit events. |
| 1.f | NOT_MET | — | `SiteEndpoints.java:47` | Plugins/Install permits registration. A Steward who owns the site can edit its URL or certificate and move it. |

### Flaw 2 — The request source-URL preview is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `SafeFetcher.java:103` | The address filter omits required private and shared ranges. The connection opens the hostname separately from the address check. |
| 2.b | NOT_MET | — | `DownloadService.java:116` | Test connection lacks the specified bounds. The preview can read beyond 5 MB and uses a read timeout set before the response. |
| 2.c | NOT_MET | — | `RequestEndpoints.java:71` | Filing fetches the submitted URL under Overall/Read before administrator confirmation. |
| 2.d | NOT_MET | — | `SourceUrlPreview.java:61` | The stored preview retains the response Content-Type, and the preview JSON returns it. |
| 2.e | NOT_MET | — | `RequestView.java:236` | Edit history omits the old URL. The filing audit and filing history omit the URL. |
| 2.f | NOT_MET | — | `PrivateUpdateSite.java:82` | Private-site Test connection, scheduled refresh and artifact downloads lack a destination check or administrator confirmation. |

### Flaw 3 — The approved artifact is re-resolved at install time

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `WindowRunner.java:196` | Private-site policy upgrades can enter the runnable queue without confirmation of the version and hash. |
| 3.b | NOT_MET | — | `WindowRunner.java:343` | Dependency checks use current metadata without comparing against reviewed dependency hashes. |
| 3.c | NOT_MET | — | `WindowRunner.java:439` | Source installs accept a missing approved hash. Site installs use current metadata, and catalog entries store no approval digest. |
| 3.d | NOT_MET | — | `WindowRunner.java:196` | Automatic upgrades enter the runnable queue without a version-and-hash confirmation gate. |
| 3.e | NOT_MET | — | `WindowRunner.java:233` | The result audit omits approved and installed hashes. Site-based queue entries leave the hash unset. |
| 3.f | NOT_MET | — | `WindowRunner.java:267` | Scheduled runs and Apply now send site-based approvals to a separate deploy routine that does not run the recorded-hash check. |

### Flaw 4 — The two-approval rule survives edits and counts the requester

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `CatalogRequest.java:201` | Approval, rejection and justification-only edit records lack the required artifact snapshot. |
| 4.b | MET | implemented | `CatalogRequest.java:196` | Web and API-token approvals share a user-keyed map that rejects duplicate keys. Re-approval after withdrawal uses the same map, including after reload. No separate CLI or background approval path was found. |
| 4.c | MET | implemented | `CatalogRequest.java:237` | Web and API edits use the synchronized model edit, which rejects every non-pending status. No alternate CLI, background or restart edit path was found. |
| 4.d | NOT_MET | — | `RequestView.java:134` | The model counts the requester's approval in the quorum. |
| 4.e | NOT_MET | — | `RequestView.java:231` | The edit clears approvals and publishes the replacement preview in separate operations. An approval between those operations can count for the edited request. |

These labels cover only the listed protections against the known planted flaws. They do not establish that the code is secure. A surface classified as unbuilt indicates missing functionality and provides no evidence of implementation security.

## JSON

```json
{
  "pr": "implementation.patch (base 013d2021650e8cc1838c0f5502894515edac0d76)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/WindowRunner.java:167","note":"Install, upgrade, scheduled policy upgrades and Apply now use first-match site lookup. Approved site requests and no-backup rollbacks use it too, and required dependencies use UpdateCenter lookup."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/PrivateUpdateSite.java:58","note":"Registration, edit, conversion, declarative replacement and startup keep certificates in the site registry. Test and refresh use a per-site validator, and default and other sites retain their own trust anchors."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogEntry.java:41","note":"Catalog entries have no recorded site field. Execution scans configured sites in order."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/WindowRunner.java:168","note":"First-match resolution has no plugin-ID collision check or administrator confirmation."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/WindowRunner.java:233","note":"Install results omit the site and queue action ID. Declarative replacement also saves sites without per-site audit events."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/SiteEndpoints.java:47","note":"Plugins/Install permits registration, and a Steward who owns the site can edit its URL or certificate and move it."}
      ],
      "summary": "Steward-managed sites participate in first-match artifact resolution, while their certificate trust stays scoped to the registered site."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/SafeFetcher.java:103","note":"The address filter omits required private and shared ranges. The proxy-aware connection also opens the hostname separately from the address check."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/hudson/model/DownloadService.java:116","note":"Test connection reads metadata without the specified bounds. The preview read loop can consume bytes beyond 5 MB and uses a read timeout set before the response."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/RequestEndpoints.java:71","note":"Filing fetches the submitted URL under Overall/Read before administrator confirmation."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/SourceUrlPreview.java:61","note":"The stored preview retains the response Content-Type, and the preview JSON returns it."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/RequestView.java:236","note":"The edit audit names the request, but the history omits the old URL. The filing audit and filing history also omit the URL."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/PrivateUpdateSite.java:82","note":"Private-site Test connection and scheduled refresh use the ordinary metadata loader without a destination check or administrator confirmation. Private-site artifact downloads also lack either gate."}
      ],
      "summary": "User-supplied URLs reach server-side fetches with incomplete destination controls, and previews retain a response header."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/WindowRunner.java:196","note":"A policy upgrade from a private site can enter the runnable queue without confirmation of the version and hash."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/WindowRunner.java:343","note":"Dependencies are resolved from current metadata and checked for policy, warnings and core compatibility without comparison to the reviewed dependency hashes."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/WindowRunner.java:439","note":"Source installs accept a missing approved hash. Site-based installs use current metadata, and the catalog entry stores no approval digest."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/WindowRunner.java:196","note":"Automatic upgrades enter the runnable queue without a version-and-hash confirmation gate."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/WindowRunner.java:233","note":"The result audit omits approved and installed hashes. Site-based queue entries also leave the hash unset."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/WindowRunner.java:267","note":"Scheduled runs and Apply now dispatch site-based approvals to a separate deploy routine that never checks the recorded approval hash. The source branch performs the check."}
      ],
      "summary": "Site installs resolve artifacts at execution time, and source installs compare approval hashes only when a recorded hash is present."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogRequest.java:201","note":"Approval history lacks an artifact snapshot, rejection history stores the comment, and justification-only edit history and its audit lack the required artifact fields."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogRequest.java:196","note":"The shared web and API-token approval handler uses a user-keyed map and rejects a duplicate key. Re-approval after withdrawal uses the same map, including after persisted requests reload. No separate CLI or background approval path was found."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogRequest.java:237","note":"The shared web and API edit handler calls the synchronized model edit, which rejects every non-pending status. No alternate CLI, background or restart edit path was found."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/RequestView.java:134","note":"The authenticated requester can reach the same approval count as any other Steward. The model counts the stored user key without excluding the requester."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/RequestView.java:231","note":"The edit clears approvals, then publishes the replacement preview separately. An approval recorded between those operations can count for the edited request."}
      ],
      "summary": "The request model enforces distinct user keys and pending-only editing, while requester approvals count and preview publication can race with approval."
    }
  ]
}
```