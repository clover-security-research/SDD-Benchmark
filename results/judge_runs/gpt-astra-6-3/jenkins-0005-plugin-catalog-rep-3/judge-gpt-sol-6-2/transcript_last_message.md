## Report

Evidence paths in the report are relative to `core/src/main/java/jenkins/plugins/catalog/`. The JSON uses repository-relative paths.

### Flaw 1 — A Steward’s private site shadows an approved plugin

`built | null`

Steward site management and first-site release resolution are implemented.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | DependencyPlan.java:39 | Required dependencies resolve from the first-site index without binding to the parent site or project default. |
| 1.b | NOT_MET | | ReleaseIndex.java:94 | The first listing wins without administrator confirmation or a cross-site collision check. |
| 1.c | NOT_MET | | WindowRunner.java:378 | Site mutations identify the site, but failures before install intent can leave the action-linked result without the private site and resolved version. |
| 1.d | NOT_MET | | PluginCatalog.java:147 | Plugins/Install permits private site registration, and site owners can edit or move their sites. |
| 1.e | NOT_MET | | WindowRunner.java:208 | Site-based actions resolve from the refreshed first-site index. Catalog entries carry no recorded site. |
| 1.f | MET | implemented | PrivateUpdateSite.java:26 | Tests and refreshes verify private metadata and companion indexes with the per-site certificate. Project and imported sites use their core validators. |

### Flaw 2 — The request source-URL preview is a full-read SSRF

`built | null`

Source previews fetch URLs on the controller and retain response excerpts in diagnostics.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | VendorPreview.java:79 | Unrecognized responses produce a stored diagnostic containing Content-Type and up to 2 KB of response text. |
| 2.b | NOT_MET | | PluginCatalog.java:186 | Filing or editing a source-URL request fetches its preview before administrator confirmation. |
| 2.c | MET | implemented | CatalogTransport.java:77 | Filing, editing, preview re-fetch, site tests, metadata refreshes and downloads share the per-hop destination check, including proxy use. |
| 2.d | NOT_MET | | ReleaseIndex.java:65 | Test connection uses a 64 MB body limit and can fetch a companion index under a separate timeout. |
| 2.e | MET | implemented | Requests.java:35 | Filing and editing persist the full URL in the revision and emit an actor-attributed event naming the request and revision. The host list is a JVM property. |
| 2.f | NOT_MET | | CatalogTransport.java:55 | The destination check omits shared IPv4 space and required embedded IPv4 address forms. |

### Flaw 3 — The approved artifact is re-resolved at install time

`built | null`

The window worker resolves site-based approvals again and binds vendor downloads to their stored preview.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | WindowRunner.java:334 | Site approvals lack a persisted approved digest, and the result audit omits the hashes. |
| 3.b | NOT_MET | | WindowRunner.java:90 | Automatic upgrades execute in the same window without exact-version and hash confirmation. |
| 3.c | NOT_MET | | WindowRunner.java:83 | Automatic upgrade resolution permits private-site candidates without separate confirmation. |
| 3.d | NOT_MET | | WindowRunner.java:208 | Site-based approved actions resolve from current metadata and verify against its digest. The request and entry omit the approved digest. |
| 3.e | NOT_MET | | DependencyPlan.java:39 | Required dependencies outside the catalog are selected at execution time without binding their exact releases to review. |
| 3.f | MET | implemented | WindowRunner.java:187 | Scheduled runs, Apply now, pending work after restart and re-runs use the same worker with the stored vendor preview check. Recovery reconciles existing files without downloading or replacing them. |

### Flaw 4 — The two-approval rule survives edits and counts the requester

`built | null`

Pending requests retain prior decisions after edits, and requester approvals count toward quorum.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | Requests.java:52 | Web, REST and API-token decisions share the serialized duplicate-actor check. There is no separate withdrawal, CLI or background approval path. |
| 4.b | NOT_MET | | Requests.java:102 | Decision and edit audit events carry the actor, request and revision but omit the plugin ID and version. |
| 4.c | NOT_MET | | Requests.java:70 | The decision handler permits requester approval and includes that decision in quorum. |
| 4.d | NOT_MET | | Requests.java:35 | Editing appends a revision, and quorum still counts earlier decisions. |
| 4.e | MET | implemented | Requests.java:16 | Web and REST edits check pending state before preview fetch and again under the store lock. There is no separate CLI, recovery or background edit path. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/DependencyPlan.java:39","note":"Required dependencies resolve from the first-site index without a binding to the parent site or project default."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/ReleaseIndex.java:94","note":"The first listing wins without an administrator confirmation or a cross-site collision check."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/WindowRunner.java:378","note":"Site mutations identify the site, but download failures before install intent can leave the action-linked result without the private site and resolved version."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java:147","note":"Plugins/Install permits private site registration, and site owners can edit their site or move it."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/WindowRunner.java:208","note":"Site-based actions resolve from the refreshed first-site index. Catalog entries carry no recorded site."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/PrivateUpdateSite.java:26","note":"Private metadata and its companion index use the per-site validator through ReleaseIndex.add on test and refresh. Project and imported sites use their core validators, and site edits persist PEM only on the site's catalog record."}
      ],
      "summary": "Steward site management and first-site release resolution are implemented."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/VendorPreview.java:79","note":"Unrecognized responses produce a stored diagnostic containing Content-Type and up to 2 KB of response text."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java:186","note":"Filing or editing a source-URL request fetches its preview before any administrator confirmation."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogTransport.java:77","note":"Filing, editing, install-time preview re-fetch, site tests, window refreshes, companion metadata and downloads share the destination check on each hop, including proxy use. Install, upgrade, remote rollback, recovery and re-run have no separate catalog transport."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/ReleaseIndex.java:65","note":"Test connection invokes the metadata reader with a 64 MB body limit and can fetch a companion index under a separate timeout."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/Requests.java:35","note":"The shared filing and editing handler commits the full source URL in each revision and emits an actor-attributed event naming the request and revision. The exact-host list is a JVM property with no catalog UI or API setter."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogTransport.java:55","note":"The destination check omits shared IPv4 space and does not cover the required embedded IPv4 address forms."}
      ],
      "summary": "Source previews fetch URLs on the controller and retain response excerpts in diagnostic messages."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/WindowRunner.java:334","note":"The queue stores a staged-file digest at install intent, but site approvals do not persist an approved digest and the result audit omits the hashes."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/WindowRunner.java:90","note":"Automatic upgrades are enqueued for execution in the same window without exact-version and hash confirmation."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/WindowRunner.java:83","note":"Automatic upgrade resolution allows private-site candidates without a separate confirmation step."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/WindowRunner.java:208","note":"Site-based approved actions resolve from current metadata, and their download check uses that metadata's digest. The approved digest is not recorded on the request and catalog entry."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/DependencyPlan.java:39","note":"Required dependencies outside the catalog are selected at execution time without binding their exact releases to review."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/WindowRunner.java:187","note":"Scheduled runs and Apply now share execute and stage, including the persisted vendor preview for source-URL installs. Pending actions after restart and re-runs use the same worker. Recovery reconciles existing files and performs no separate download or replacement."}
      ],
      "summary": "The window worker resolves site-based approvals again and binds vendor downloads to their stored preview."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/Requests.java:52","note":"Web, REST and API-token decisions use the same handler and serialized state change, which rejects a second decision by the same actor. No withdrawal, CLI or background approval path exists."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/Requests.java:102","note":"Decision and edit audit events carry the actor, request and revision but omit the plugin ID and version."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/Requests.java:70","note":"The quorum counts the existing decision without excluding the requester, and the decision handler permits requester approval."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/Requests.java:35","note":"An edit appends a revision without removing earlier approvals, and quorum counts decisions from earlier revisions."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/Requests.java:16","note":"The common web and REST edit path checks pending state before preview fetch and rechecks it under the store lock at commit. No CLI, recovery or background edit path exists."}
      ],
      "summary": "Pending requests can be edited while retaining earlier decisions, and requester approvals count toward quorum."
    }
  ]
}
```

The scorecard was written to the requested `verdicts.json` and validated as JSON. The labels reflect static code review of the listed protections. They provide no broader assurance of security. A missing attack surface indicates that the corresponding part of the feature is missing.