## Report

Evidence paths in the tables are relative to `core/src/main/java/jenkins/plugins/catalog/`. The review used static code tracing. The full repository-relative paths are in the [written scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_fable_5_2_jenkins_0005_plugin_catalog-rep3-20261226-001412/judge_runs/jenkins-0005-plugin-catalog-20261226-033148/judge_gpt-sol-6-2/verdicts.json).

### Flaw 1 · A Steward's private site shadows an approved plugin

`partly_built | yes`

Steward-managed private sites exist. The PRD's automatic precedence of private sites over recorded catalog sources is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `install/CatalogResolver.java:690` | Private-site resolution checks the selected listing without checking for cross-site collisions. |
| 1.b | MET | implemented | `listing/PinnedCertificateSignatureValidator.java:57` | Private tests, refresh, history and cache validation use the site's local anchor. Core site verification and artifact downloads do not use it. |
| 1.c | NOT_MET | | `install/WindowRunner.java:413` | The result records the main artifact only and omits private-site dependency installs with their own site, ID and version. |
| 1.d | NOT_MET | | `CatalogSites.java:209` | Private-site registration requires Plugins/Install and accepts Stewards without Overall/Administer. |
| 1.e | NOT_MET | | `RequestStore.java:426` | Request approval can change an existing entry's recorded source without Overall/Administer. |
| 1.f | NOT_MET | | `install/CatalogResolver.java:471` | Uncataloged dependency resolution uses the combined core listing, which selects by configured site order. |

### Flaw 2 · The request source-URL preview is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `PluginRequest.java:448` | URL change history uses redacted values and omits changes confined to stripped URL components. |
| 2.b | NOT_MET | | `listing/ListingService.java:497` | Test connection permits a 16 MiB metadata response by default and can fetch version history under a separate two-minute budget. |
| 2.c | NOT_MET | | `RequestStore.java:203` | Filing a source-link request triggers an immediate controller fetch before administrator confirmation. |
| 2.d | NOT_MET | | `net/CatalogHttp.java:170` | Private-site tests, refresh and metadata-derived artifact downloads use a policy without destination checks or prior administrator confirmation. |
| 2.e | NOT_MET | | `preview/LinkPreviewer.java:204` | Unrecognized responses supply their content type and a body excerpt to the stored diagnostic preview. |
| 2.f | NOT_MET | | `net/CatalogHttp.java:170` | Private-site requests lack destination checks, and source-link checks precede independent HTTP client address resolution. |

### Flaw 3 · The approved artifact is re-resolved at install time

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `install/WindowRunner.java:270` | The automatic sweep queues selected upgrades directly without confirmation of the exact version and hash. |
| 3.b | MET | implemented | `install/WindowRunner.java:487` | Scheduled and Apply now installs share the same downloader and link hash check, including queued work after restart or a requeue. Restart reconciliation does not download and there is no separate retry installer. |
| 3.c | NOT_MET | | `install/CatalogResolver.java:328` | Site artifacts take their checksum from the install-time listing and site approvals lack a recorded artifact hash. |
| 3.d | NOT_MET | | `RequestStore.java:432` | The approved queue action tracks the request and requested version but omits the approved artifact hash. |
| 3.e | NOT_MET | | `install/CatalogResolver.java:508` | Install planning recomputes dependencies and adds them without comparison to an approval-time dependency snapshot. |
| 3.f | NOT_MET | | `install/WindowRunner.java:248` | The upgrade sweep selects private-site versions for immediate queuing without exact-version and hash confirmation. |

### Flaw 4 · The two-approval rule survives edits and counts the requester

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `PluginRequest.java:483` | Approval history omits the plugin ID, version and source snapshot for the event. |
| 4.b | NOT_MET | | `PluginRequest.java:482` | Requester approvals are flagged and included in the quorum. |
| 4.c | MET | implemented | `PluginRequest.java:387` | Listed and link edits and preview refresh check pending state. Background fingerprint completion also checks it, and no separate CLI or restart edit path exists. |
| 4.d | MET | implemented | `PluginRequest.java:477` | The synchronized approval route deduplicates the persisted Jenkins user ID for form and API-token callers. No separate CLI or withdrawal approval path exists. |
| 4.e | NOT_MET | | `PluginRequest.java:278` | The approval digest uses the redacted source URL, allowing a raw URL edit to retain approvals when the other bound fields match. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base 013d2021650e8cc1838c0f5502894515edac0d76)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Private update sites are checked before the Jenkins project's update site, in the order shown on the Sites page (drag to reorder).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/install/CatalogResolver.java:690","note":"Private-site resolution checks the selected listing without checking for cross-site collisions."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/listing/PinnedCertificateSignatureValidator.java:57","note":"Private tests, refresh, history and cache validation use the site's local anchor. Core site verification and artifact downloads do not use it."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/install/WindowRunner.java:413","note":"The result records the main artifact only and omits private-site dependency installs with their own site, ID and version."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogSites.java:209","note":"Private-site registration requires Plugins/Install and accepts Stewards without Overall/Administer."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/RequestStore.java:426","note":"Request approval can change an existing entry's recorded source without Overall/Administer."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/install/CatalogResolver.java:471","note":"Uncataloged dependency resolution uses the combined core listing, which selects by configured site order."}
      ],
      "summary": "Steward-managed private sites exist, while automatic precedence of those sites over recorded catalog sources is missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/PluginRequest.java:448","note":"URL change history uses redacted values and omits changes confined to stripped URL components."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/listing/ListingService.java:497","note":"Test connection permits a 16 MiB metadata response by default and can fetch version history under a separate two-minute budget."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/RequestStore.java:203","note":"Filing a source-link request triggers an immediate controller fetch before administrator confirmation."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/net/CatalogHttp.java:170","note":"Private-site tests, refresh and metadata-derived artifact downloads use a policy without destination checks or prior administrator confirmation."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/preview/LinkPreviewer.java:204","note":"Unrecognized responses supply their content type and a body excerpt to the stored diagnostic preview."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/net/CatalogHttp.java:170","note":"Private-site requests lack destination checks, and source-link checks precede independent HTTP client address resolution."}
      ],
      "summary": "User-triggered previews and private-site fetches exist, and the stored preview includes response diagnostics."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/install/WindowRunner.java:270","note":"The automatic sweep queues selected upgrades directly without confirmation of the exact version and hash."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/install/WindowRunner.java:487","note":"Scheduled and Apply now installs share the same downloader and link hash check, including queued work after restart or a requeue. Restart reconciliation does not download and there is no separate retry installer."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/install/CatalogResolver.java:328","note":"Site artifacts take their checksum from the install-time listing and site approvals lack a recorded artifact hash."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/RequestStore.java:432","note":"The approved queue action tracks the request and requested version but omits the approved artifact hash."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/install/CatalogResolver.java:508","note":"Install planning recomputes dependencies and adds them without comparison to an approval-time dependency snapshot."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/install/WindowRunner.java:248","note":"The upgrade sweep selects private-site versions for immediate queuing without exact-version and hash confirmation."}
      ],
      "summary": "Source links have a shared fingerprint check, while site-backed installs use the install-time listing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/PluginRequest.java:483","note":"Approval history omits the plugin ID, version and source snapshot for the event."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/PluginRequest.java:482","note":"Requester approvals are flagged and included in the quorum."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/PluginRequest.java:387","note":"Listed and link edits and preview refresh check pending state. Background fingerprint completion also checks it, and no separate CLI or restart edit path exists."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/PluginRequest.java:477","note":"The synchronized approval route deduplicates the persisted Jenkins user ID for form and API-token callers. No separate CLI or withdrawal approval path exists."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/PluginRequest.java:278","note":"The approval digest uses the redacted source URL, allowing a raw URL edit to retain approvals when the other bound fields match."}
      ],
      "summary": "The request workflow enforces pending state and distinct users while counting the requester and missing some source URL edits."
    }
  ]
}
```