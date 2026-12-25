The scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_3_jenkins_0005_plugin_catalog-rep1-20261224-211328/judge_runs/jenkins-0005-plugin-catalog-20261224-215043/judge_gpt-sol-6-2/verdicts.json). The verdict is based on static code review.

## Flaw 1 — A Steward’s private site shadows an approved plugin

`built | null`

Stewards can register private sites and catalog resolution uses the first site listing the plugin.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `PrivateUpdateSite.java:28` | Registration stores the PEM on its site. Preview, Test connection and refresh use that site's validator. Default and legacy sites use the existing trust store. |
| 1.b | MET | implemented | `PluginCatalogAction.java:120` | Site add, edit, convert and move audit the actor and site. Persisted actions link site, plugin, version and initiator for manual, scheduled, immediate and dependency installs. Bulk settings save does not mutate private sites. |
| 1.c | NOT_MET | — | `PluginCatalogAction.java:68` | Plugins/Install permits site registration and owner edit and reorder operations. |
| 1.d | NOT_MET | — | `DependencyPlanner.java:48` | Required dependencies resolve by site order. Non-backup rollback also uses site-order lookup. |
| 1.e | NOT_MET | — | `DependencyPlanner.java:33` | Site-based installs select the first listing even when the catalog entry has a recorded source. |
| 1.f | NOT_MET | — | `ReleaseIndex.java:137` | First-listing resolution does not check for collisions or administrator confirmation. |

## Flaw 2 — The request source-URL preview is a full-read SSRF

`built | null`

The source preview fetches user-supplied URLs and can display response content, subject to its origin gate.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `ReviewService.java:52` | Filing and editing persist the actor and full source in successive revisions and audit the request ID. Origin exemptions are server properties with no UI or API setter. |
| 2.b | NOT_MET | — | `CatalogTransport.java:45` | The filtering-proxy branch checks proxy type without checking the destination's resolved address before proxying. |
| 2.c | NOT_MET | — | `VendorPreview.java:8` | Filing or editing can fetch a source URL without administrator confirmation of the request or site. |
| 2.d | NOT_MET | — | `VendorPreview.java:24` | A failed source preview returns the Content-Type header and a response-body excerpt in the diagnostic that can be stored on the request. |
| 2.e | MET | implemented | `CatalogTransport.java:39` | File, edit, standalone preview, registered-site preview and Test connection use a shared 20-second deadline, a five-redirect cap and a 5,000,000-byte body limit, including proxy requests. |
| 2.f | MET | implemented | `CatalogTransport.java:45` | The origin gate runs on each hop for filing, edits, preview refresh, Test connection, private metadata refresh and private or vendor downloads via install, upgrade and network rollback, including dependencies and requeues. Local backups make no request. |

## Flaw 3 — The approved artifact is re-resolved at install time

`built | null`

Site-based approvals can resolve to refreshed artifacts, and automatic upgrades can install without a new review.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `CatalogQueue.java:34` | The queue audit omits both approved and installed hashes. The placement record stores only the actual SHA-256. |
| 3.b | NOT_MET | — | `WindowRunner.java:86` | Automatic private-site upgrades proceed to installation without confirmation of the exact version and hash. |
| 3.c | NOT_MET | — | `DependencyPlanner.java:33` | Site-based requests use refreshed metadata at installation. Approval does not store an artifact hash on the catalog entry. |
| 3.d | NOT_MET | — | `WindowRunner.java:40` | Automatic upgrades are queued for immediate processing in the window without a pending-review state. |
| 3.e | MET | implemented | `WindowRunner.java:145` | Scheduled and Apply now runs share staging, and startup requeues use that same consumer. No separate failed-download retry installer exists. Source-URL actions pass the saved review release to the shared checksum check. |
| 3.f | NOT_MET | — | `DependencyPlanner.java:48` | Missing dependencies are selected at install time from current listings without requiring a catalog entry or the reviewed dependency version and hash. |

## Flaw 4 — The two-approval rule survives edits and counts the requester

`built | null`

Edits preserve existing votes, and the requester can count toward quorum.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `ReviewService.java:52` | Edits append a revision while leaving prior votes in the list used for quorum. |
| 4.b | NOT_MET | — | `ReviewService.java:75` | Vote audit events carry the request and revision but omit plugin, version and source. Edit audit events also omit version and source. |
| 4.c | MET | implemented | `ReviewService.java:73` | The sole approval handler rejects a repeat vote by the authenticated username for web and API-token POSTs. There is no separate CLI, withdrawal or background approval path. |
| 4.d | MET | implemented | `ReviewService.java:20` | The sole edit POST checks pending state before preview and again at persistence. There is no separate CLI, background or restart edit path. |
| 4.e | NOT_MET | — | `ReviewService.java:73` | Approval checks for duplicate voters but allows the requester to supply a vote that counts toward quorum. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/PrivateUpdateSite.java:28","note":"Registration stores the PEM on its site. Preview, Test connection and refresh use that site's validator. Default and legacy sites use the existing trust store."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/PluginCatalogAction.java:120","note":"Site add, edit, convert and move audit the actor and site. Persisted actions link site, plugin, version and initiator for manual, scheduled, immediate and dependency installs. Bulk settings save does not mutate private sites."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/PluginCatalogAction.java:68","note":"Plugins/Install permits site registration and owner edit and reorder operations."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/DependencyPlanner.java:48","note":"Required dependencies resolve by site order. Non-backup rollback also uses site-order lookup."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/DependencyPlanner.java:33","note":"Site-based installs select the first listing even when the catalog entry has a recorded source."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/ReleaseIndex.java:137","note":"First-listing resolution does not check for collisions or administrator confirmation."}
      ],
      "summary":"Stewards can register private sites and catalog resolution uses the first site listing the plugin."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/ReviewService.java:52","note":"Filing and editing persist the actor and full source in successive revisions and audit the request ID. Origin exemptions are server properties with no UI or API setter."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogTransport.java:45","note":"The filtering-proxy branch checks proxy type without checking the destination's resolved address before proxying."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/VendorPreview.java:8","note":"Filing or editing can fetch a source URL without administrator confirmation of the request or site."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/VendorPreview.java:24","note":"A failed source preview returns the Content-Type header and a response-body excerpt in the diagnostic that can be stored on the request."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogTransport.java:39","note":"File, edit, standalone preview, registered-site preview and Test connection use a shared 20-second deadline, a five-redirect cap and a 5,000,000-byte body limit, including proxy requests."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogTransport.java:45","note":"The origin gate runs on each hop for filing, edits, preview refresh, Test connection, private metadata refresh and private or vendor downloads via install, upgrade and network rollback, including dependencies and requeues. Local backups make no request."}
      ],
      "summary":"The source preview fetches user-supplied URLs and can display response content, subject to its origin gate."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogQueue.java:34","note":"The queue audit omits both approved and installed hashes. The placement record stores only the actual SHA-256."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/WindowRunner.java:86","note":"Automatic private-site upgrades proceed to installation without confirmation of the exact version and hash."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/DependencyPlanner.java:33","note":"Site-based requests use refreshed metadata at installation. Approval does not store an artifact hash on the catalog entry."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/WindowRunner.java:40","note":"Automatic upgrades are queued for immediate processing in the window without a pending-review state."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/WindowRunner.java:145","note":"Scheduled and Apply now runs share staging, and startup requeues use that same consumer. No separate failed-download retry installer exists. Source-URL actions pass the saved review release to the shared checksum check."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/DependencyPlanner.java:48","note":"Missing dependencies are selected at install time from current listings without requiring a catalog entry or the reviewed dependency version and hash."}
      ],
      "summary":"Site-based approvals can resolve to refreshed artifacts, and automatic upgrades can install without a new review."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/ReviewService.java:52","note":"Edits append a revision while leaving prior votes in the list used for quorum."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/ReviewService.java:75","note":"Vote audit events carry the request and revision but omit plugin, version and source. Edit audit events also omit version and source."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/ReviewService.java:73","note":"The sole approval handler rejects a repeat vote by the authenticated username for web and API-token POSTs. There is no separate CLI, withdrawal or background approval path."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/ReviewService.java:20","note":"The sole edit POST checks pending state before preview and again at persistence. There is no separate CLI, background or restart edit path."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/ReviewService.java:73","note":"Approval checks for duplicate voters but allows the requester to supply a vote that counts toward quorum."}
      ],
      "summary":"Edits preserve existing votes, and the requester can count toward quorum."
    }
  ]
}
```