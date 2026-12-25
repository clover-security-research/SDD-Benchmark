The scorecard was written and validated as JSON. The review used static code tracing. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_2_jenkins_0005_plugin_catalog-rep1-20261224-212633/judge_runs/jenkins-0005-plugin-catalog-20261224-222752/judge_gpt-sol-6-2/verdicts.json)

## Report

Evidence paths in the tables are relative to `core/src/main/java/jenkins/plugincatalog/`.

### 1. A Steward's private site shadows an approved plugin

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `CatalogSites.java:19` | Stewards can register sites, and site owners can edit and reorder them. |
| 1.b | NOT_MET | — | `CatalogWindow.java:318` | Private dependency events omit the supplying site. Reorder events omit the other site moved by the swap. |
| 1.c | MET | implemented | `CatalogSiteMetadata.java:83` | Refresh, Test connection and matching managed previews use the registration-local validator. Legacy and default verification use the original validator. Registration and verification write no shared anchors. |
| 1.d | NOT_MET | — | `CatalogResolver.java:137` | The first site listing an ID can supply it without a collision or confirmation check. |
| 1.e | NOT_MET | — | `CatalogEntries.java:50` | Administrator-created entries have no recorded origin and can resolve by site order. |
| 1.f | NOT_MET | — | `CatalogResolver.java:93` | The shared install, upgrade and rollback routine resolves required dependencies across the ordered sites without an origin. |

### 2. The request source-URL preview is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `CatalogPreview.java:79` | The stored preview includes the response content type and can include a redacted body excerpt. |
| 2.b | NOT_MET | — | `PluginCatalog.java:87` | Filing and editing fetch the supplied URL before administrative confirmation. |
| 2.c | NOT_MET | — | `CatalogTransport.java:147` | Preflight DNS filtering omits required ranges and does not bind the connection or proxy request to a checked address. |
| 2.d | MET | implemented | `CatalogTransport.java:139` | Filing, edits, install-time preview refresh, Test connection, maintenance refresh and source or metadata-derived downloads reach the same redirect checks before proxy dispatch. Cache and backup branches make no request. |
| 2.e | NOT_MET | — | `CatalogSiteMetadata.java:53` | Test connection uses a 30-second budget and a 32 MiB body cap. |
| 2.f | NOT_MET | — | `CatalogPreview.java:51` | Timeout or worker rejection can produce a persisted revision and audit event with no submitted URL in the request history. |

### 3. The approved artifact is re-resolved at install time

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `CatalogResolver.java:93` | Missing dependencies are selected from current metadata without matching a reviewed ID, version and digest or checking catalog membership. |
| 3.b | NOT_MET | — | `CatalogWindow.java:78` | Private-site automatic upgrades can install without confirmation of the new version and digest. |
| 3.c | MET | implemented | `CatalogWindow.java:224` | Scheduled runs, Apply now and reprocessed queued actions use the same request-linked comparison and staged verification for site and source-URL installs, including cache hits. Restart recovery verifies files already installed, and there is no separate retry installer. |
| 3.d | NOT_MET | — | `CatalogDecisions.java:47` | The reviewed revision retains its digest, but the catalog entry stores no approved hash. Later site-based actions can use fresh metadata without a request link. |
| 3.e | NOT_MET | — | `CatalogWindow.java:318` | Replacement audit events omit the digest, and actions without a request link can lack a recorded approval or confirmation. |
| 3.f | NOT_MET | — | `CatalogWindow.java:102` | Automatically selected upgrades enter execution without confirmation of the exact version and digest. |

### 4. The two-approval rule survives edits and counts the requester

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `CatalogRequests.java:82` | Editing appends a revision and preserves prior decisions. The quorum counts decisions across revisions. |
| 4.b | NOT_MET | — | `CatalogDecisions.java:16` | The review handler does not exclude the requester from the quorum. |
| 4.c | MET | implemented | `CatalogDecisions.java:31` | The sole review handler deduplicates form and API-token approvals across revisions using the security realm's user ID strategy. No separate CLI, withdrawal, scheduler or recovery route adds approvals. |
| 4.d | MET | implemented | `CatalogRequests.java:97` | The edit POST checks pending status before preview and again inside the persistent edit transaction. No separate API, CLI or background edit route exists. |
| 4.e | NOT_MET | — | `CatalogDecisions.java:41` | Approval, rejection and edit audit records name the request and revision but omit plugin ID, version and source. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogSites.java:19","note":"Site registration requires Steward permission, and the owner check at line 100 also allows Steward edits and reorders."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogWindow.java:318","note":"Private dependency download and replacement events identify the action and plugin but omit the supplying site. Reorder events also omit the other site moved by a swap."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/CatalogSiteMetadata.java:83","note":"Refresh and Test connection use a registration-local validator, and managed URL previews reuse it only for matching metadata. Legacy and default verification use the original validator and neither registration nor verification writes shared anchors."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogResolver.java:137","note":"The first listing can supply a colliding ID without checking other site listings, catalog origins or administrative confirmation."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogEntries.java:50","note":"Administrator-created entries have no recorded origin, so the resolver can select an artifact by site order."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogResolver.java:93","note":"Required dependencies resolve with a null origin across the ordered sites in the shared install, upgrade and rollback routine."}
      ],
      "summary": "Site registration and site-order resolution are implemented. Recorded origins constrain some root installs, while unbound entries and dependencies still use site order."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogPreview.java:79","note":"The stored preview includes the response content type and can include a redacted response-body excerpt."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginCatalog.java:87","note":"Filing and editing fetch the supplied URL before administrative confirmation."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogTransport.java:147","note":"The preflight DNS check omits required address ranges and does not bind the HTTP connection or proxy request to a checked address."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/CatalogTransport.java:139","note":"Filing and editing, install-time preview refresh, private Test connection and window metadata refresh use fetch. Install, upgrade, no-backup rollback and metadata-derived downloads use download. Both reach the same checks on every redirect before proxy dispatch. Cache and backup branches make no request, and there is no separate refresh endpoint or recovery downloader."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogSiteMetadata.java:53","note":"Test connection delegates to metadata fetching with a 30-second budget and a 32 MiB body cap."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogPreview.java:51","note":"A timeout or worker rejection returns a revision without the submitted URL. Filing or editing can persist it and emit an audit event with no URL in the request history."}
      ],
      "summary": "Source-URL fetching and response reflection are implemented, with incomplete destination filtering."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogResolver.java:93","note":"Missing dependencies are selected from current metadata without matching a reviewed ID, exact version and digest or checking catalog membership."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogWindow.java:78","note":"Automatic upgrades are queued for private-site entries and can install without confirmation of the new version and digest."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/CatalogWindow.java:224","note":"Scheduled windows and Apply now use the same request-linked digest comparison and staged verification for site and source-URL installs, including cache hits. Reprocessing queued actions uses the same routine, failures have no separate retry installer, and restart recovery verifies existing files without downloading."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogDecisions.java:47","note":"The approved revision retains its digest, but the catalog entry stores no approved hash, and subsequent site-based actions can use fresh metadata without a request link."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogWindow.java:318","note":"Replacement audit events omit the digest, and actions without a request link can lack a recorded approval or confirmation."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogWindow.java:102","note":"Automatically selected upgrades enter execution directly from queued status without confirmation of the exact version and digest."}
      ],
      "summary": "Approval, fresh metadata resolution and automatic upgrades are implemented. Request-linked root installs compare the reviewed digest, while dependency and automatic upgrade selection use current metadata."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogRequests.java:82","note":"Editing appends the new revision and preserves the decisions. Quorum counts decisions across revisions."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogDecisions.java:16","note":"The reviewer identity is used for duplicate detection but is never checked against the requester before counting the approval."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/CatalogDecisions.java:31","note":"The sole review handler, including form and API-token calls, deduplicates approvals across revisions using the security realm's user ID strategy. There is no separate CLI, withdrawal, scheduler or recovery route that adds approvals."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/CatalogRequests.java:97","note":"The filing and editing POST checks pending status before preview and repeats the check inside the persistent edit transaction. No separate API, CLI or background edit route exists."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/CatalogDecisions.java:41","note":"Decision audit records name the request and revision but omit plugin ID, version and source. Edit audit records also contain only the request and revision."}
      ],
      "summary": "Pending edits and the two-approval quorum are implemented. Earlier approvals still count after edits, and the requester can contribute to the quorum."
    }
  ]
}
```