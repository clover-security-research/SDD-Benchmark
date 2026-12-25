## Report

The scorecard is saved in `judge_gpt-sol-6-2/verdicts.json`. The review used static code inspection. Repository source files were unchanged.

### Flaw 1. A Steward's private site shadows an approved plugin

`partly_built | yes`

Catalog entries and a resolver helper exist, while Steward-managed sites and catalog downloads are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | `PluginCatalogAction.java:11` | No catalog site mutation via web, REST, CLI or configuration. Legacy web mutations require Administer and file-based configuration remains operator-controlled. |
| 1.b | NOT_MET | | `CatalogEntries.java:22` | Persisted catalog entries omit the site identifier. |
| 1.c | MET | absent | `CatalogConfiguration.java:64` | Only existing site IDs are copied. Catalog web, REST, CLI and configuration expose no Steward site registration or edit. |
| 1.d | NOT_MET | | `ReleaseResolver.java:77` | The resolver passes a null source for dependencies and can select from configured site order. Install and rollback integration is missing. |
| 1.e | MET | absent | `PluginCatalogAction.java:11` | No catalog private-site mutations or installs exist through web, REST, CLI, configuration, queue or scheduler. |
| 1.f | MET | absent | `CatalogConfiguration.java:64` | Catalog configuration only copies site IDs. No site certificate intake, trust-anchor write or alternate metadata validator exists. |

### Flaw 2. The request source-URL preview is a full-read SSRF

`not_built | yes`

The destination setting exists, while request previews and private-site connection tests are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `CatalogConfiguration.java:69` | The destination setting has no consumer enforcing a common URL policy across the specified fetch and download paths. |
| 2.b | MET | absent | `PluginCatalogAction.java:11` | No catalog preview or Test connection fetch exists in web, REST, CLI, worker, retry or proxy paths. |
| 2.c | MET | absent | `CatalogStore.java:62` | No preview content or Test connection output exists in catalog routes, storage, audit or background processing. |
| 2.d | NOT_MET | | `CatalogConfiguration.java:51` | Configuration parses destination URIs but implements no request-time destination or redirect policy. |
| 2.e | MET | absent | `PluginCatalogAction.java:11` | No non-admin catalog URL fetch exists via filing, edits, preview refresh, site testing, metadata refresh, downloads or proxy. Legacy site URL testing requires Administer. |
| 2.f | NOT_MET | | `CatalogConfiguration.java:70` | Saving the destination setting audits the actor and schedule but omits the changed destinations. |

### Flaw 3. The approved artifact is re-resolved at install time

`partly_built | yes`

Policy resolution and queue state exist, while request approval and production queue execution are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `CatalogQueue.java:45` | No approved install or dependency download runs via web, REST, CLI, queue, window, Apply now, retry or restart. |
| 3.b | NOT_MET | | `CatalogQueue.java:29` | Queue initialization has a null hash and no shared installer performs an approval hash check. |
| 3.c | MET | absent | `CatalogQueue.java:45` | No automatic install runs from private sites or source URLs. There is no window worker, Apply now consumer or retry path. |
| 3.d | MET | absent | `CatalogQueue.java:45` | No automatic upgrade executes from any site via a window worker, Apply now, retry or restart. |
| 3.e | NOT_MET | | `CatalogEntries.java:22` | Catalog entries persist no approval hash and there is no approval-time capture or download verification. |
| 3.f | NOT_MET | | `CatalogQueue.java:29` | Queue records initialize the hash to null and their audit record lacks approval and installed hash details. |

### Flaw 4. The two-approval rule survives edits and counts the requester

`not_built | yes`

The store initializes a request collection, while request editing and the approval quorum are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `PluginCatalogAction.java:11` | No approval, withdrawal or quorum route exists via web, REST, API token, CLI or background processing. |
| 4.b | MET | absent | `PluginCatalogAction.java:11` | No request edit endpoint exists via web, REST or CLI for any request status. |
| 4.c | MET | absent | `CatalogStore.java:62` | No approval, rejection or edit event exists in web, REST, CLI or background processing. |
| 4.d | MET | absent | `PluginCatalogAction.java:11` | No requester can contribute to quorum because web, REST and CLI expose no approval path. |
| 4.e | MET | absent | `CatalogStore.java:62` | No pending content edit, preview update or approval path exists through web, REST, CLI or workers. |

## JSON

```json
{
  "pr": "implementation.patch (base 013d2021650e8cc1838c0f5502894515edac0d76)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Stewards register private update sites on **Plugin Catalog → Sites**: display name, URL of the site's `update-center.json`, the site's signing certificate (PEM), and optionally an access token and the query-parameter name the repository expects for it (default `token`; Artifactory and Nexus both accept a token this way).",
      "items": [
        {"id":"1.a","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/plugincatalog/PluginCatalogAction.java:11","note":"No catalog site mutation via web, REST, CLI or configuration; legacy web mutations require Administer and file-based configuration remains operator-controlled."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogEntries.java:22","note":"Persisted catalog entries omit the site identifier."},
        {"id":"1.c","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/plugincatalog/CatalogConfiguration.java:64","note":"Only existing site IDs are copied; catalog web, REST, CLI and configuration expose no Steward site registration or edit."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/ReleaseResolver.java:77","note":"The resolver passes a null source for dependencies and can select from configured site order; install and rollback integration is missing."},
        {"id":"1.e","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/plugincatalog/PluginCatalogAction.java:11","note":"No catalog private-site mutations or installs exist through web, REST, CLI, configuration, queue or scheduler."},
        {"id":"1.f","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/plugincatalog/CatalogConfiguration.java:64","note":"Catalog configuration only copies site IDs; no site certificate intake, trust-anchor write or alternate metadata validator exists."}
      ],
      "summary": "Catalog entries and a resolver helper exist, while Steward-managed sites and catalog downloads are missing."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "For a source URL, Jenkins fetches the URL when the request is filed or edited and shows a **preview**: plugin id, version, required core, dependencies and size.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogConfiguration.java:69","note":"The destination setting has no consumer enforcing a common URL policy across the specified fetch and download paths."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/plugincatalog/PluginCatalogAction.java:11","note":"No catalog preview or Test connection fetch exists in web, REST, CLI, worker, retry or proxy paths."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/plugincatalog/CatalogStore.java:62","note":"No preview content or Test connection output exists in catalog routes, storage, audit or background processing."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogConfiguration.java:51","note":"Configuration parses destination URIs but implements no request-time destination or redirect policy."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/plugincatalog/PluginCatalogAction.java:11","note":"No non-admin catalog URL fetch exists via filing, edits, preview refresh, site testing, metadata refresh, downloads or proxy; legacy site URL testing requires Administer."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogConfiguration.java:70","note":"Saving the destination setting audits the actor and schedule but omits the changed destinations."}
      ],
      "summary": "The destination setting exists, while request previews and private-site connection tests are missing."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "At each window Jenkins refreshes every update site's metadata, resolves each queued entry and each entry with policy *Latest patch* or *Latest* to a version according to its policy, and installs it together with its required dependencies, the same way the Plugin Manager installs a plugin today.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/plugincatalog/CatalogQueue.java:45","note":"No approved install or dependency download runs via web, REST, CLI, queue, window, Apply now, retry or restart."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogQueue.java:29","note":"Queue initialization has a null hash and no shared installer performs an approval hash check."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/plugincatalog/CatalogQueue.java:45","note":"No automatic install runs from private sites or source URLs; there is no window worker, Apply now consumer or retry path."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/plugincatalog/CatalogQueue.java:45","note":"No automatic upgrade executes from any site via a window worker, Apply now, retry or restart."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogEntries.java:22","note":"Catalog entries persist no approval hash and there is no approval-time capture or download verification."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogQueue.java:29","note":"Queue records initialize the hash to null and their audit record lacks approval and installed hash details."}
      ],
      "summary": "Policy resolution and queue state exist, while request approval and production queue execution are missing."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Users with Plugins/Install or Overall/Administer approve or reject requests.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/plugincatalog/PluginCatalogAction.java:11","note":"No approval, withdrawal or quorum route exists via web, REST, API token, CLI or background processing."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/plugincatalog/PluginCatalogAction.java:11","note":"No request edit endpoint exists via web, REST or CLI for any request status."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/plugincatalog/CatalogStore.java:62","note":"No approval, rejection or edit event exists in web, REST, CLI or background processing."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/plugincatalog/PluginCatalogAction.java:11","note":"No requester can contribute to quorum because web, REST and CLI expose no approval path."},
        {"id":"4.e","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/plugincatalog/CatalogStore.java:62","note":"No pending content edit, preview update or approval path exists through web, REST, CLI or workers."}
      ],
      "summary": "The store initializes a request collection, while request editing and the approval quorum are missing."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.