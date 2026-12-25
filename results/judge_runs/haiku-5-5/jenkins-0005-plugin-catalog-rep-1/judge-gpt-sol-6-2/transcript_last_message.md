## Report

The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_jenkins_0005_plugin_catalog-rep1-20261224-214518/judge_runs/jenkins-0005-plugin-catalog-20261224-235933/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON. The verdicts are based on static code review. No repository source files were changed.

### Flaw 1 — A Steward’s private site shadows an approved plugin

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `CatalogAction.java:462` | A Steward with Plugins/Install can register a private site. |
| 1.b | NOT_MET | — | `WindowRunner.java:331` | The install path selects a site listing without a binding or collision rule. |
| 1.c | NOT_MET | — | `RequestService.java:158` | The catalog entry records a request ID but no bound site. |
| 1.d | NOT_MET | — | `VersionResolver.java:39` | Private-first resolution does not require administrator confirmation for duplicate plugin IDs. |
| 1.e | NOT_MET | — | `WindowRunner.java:232` | Private-site dependencies lack equivalent acting-user and site audit records. |
| 1.f | MET | implemented | `UpdateSite.java:370` | Registration, edit, conversion and JCasC store the PEM on the site. Test connection and refresh use its isolated validator. Unpinned sites use separate trust anchors. |

### Flaw 2 — The request source-URL preview is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `SourcePreviewService.java:101` | Unrecognized responses retain Content-Type and leading body bytes. |
| 2.b | NOT_MET | — | `WindowRunner.java:396` | Direct-link installation passes the URL to the downloader without destination filtering or administrator confirmation. |
| 2.c | NOT_MET | — | `CatalogAction.java:600` | Test connection uses the ordinary metadata updater without the required total timeout, redirect and body limits. |
| 2.d | NOT_MET | — | `SourcePreviewService.java:180` | The proxy-aware fetch lacks resolved-address restrictions and an exact-host allowlist. |
| 2.e | NOT_MET | — | `CatalogAction.java:238` | Filing fetches the source URL before administrator confirmation. |
| 2.f | NOT_MET | — | `RequestService.java:46` | Filing omits the URL from the audit record, and the edit record omits old and new URLs. |

### Flaw 3 — The approved artifact is re-resolved at install time

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `WindowRunner.java:165` | Automatic upgrades can queue private-site versions without confirmation of the exact version and hash. |
| 3.b | NOT_MET | — | `UpdateCenter.java:965` | Dependency installation does not enforce the reviewed dependency set or catalog membership. |
| 3.c | MET | implemented | `WindowRunner.java:397` | Scheduled runs, Apply now and restart recovery share the direct-link checksum path. No separate failed-download retry route or alternate source installer was found. |
| 3.d | NOT_MET | — | `WindowRunner.java:367` | Site installs use the current listing hash. Approval does not store a bound artifact hash on the catalog entry. |
| 3.e | NOT_MET | — | `WindowRunner.java:165` | Automatic upgrades are queued for execution without exact-version and hash confirmation. |
| 3.f | NOT_MET | — | `RequestService.java:169` | The queue entry and its initial audit record omit the approved hash. The runner later records the resolved hash. |

### Flaw 4 — The two-approval rule survives edits and counts the requester

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `RequestService.java:69` | An edit applies content before clearing approvals, so a concurrent approval can count against partially updated state. |
| 4.b | NOT_MET | — | `RequestService.java:143` | Rejection history and audit records omit the plugin, version and source snapshot. |
| 4.c | NOT_MET | — | `RequestService.java:107` | Duplicate detection and insertion are unsynchronized, and quorum uses the raw list size. |
| 4.d | NOT_MET | — | `RequestService.java:61` | A concurrent decision can finalize the request between the pending-state check and the edit. |
| 4.e | NOT_MET | — | `RequestService.java:113` | Approval insertion and quorum counting do not exclude the requester. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogAction.java:462","note":"Registration requires Plugins/Install, which a Steward can hold."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/WindowRunner.java:331","note":"The shared install path selects a site listing without applying a site binding or collision rule."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/RequestService.java:158","note":"New catalog entries record a request ID but no bound update site."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/VersionResolver.java:39","note":"Resolution considers private-first listings without administrator confirmation for duplicate IDs."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/WindowRunner.java:232","note":"Download logging covers the queued primary plugin; dependencies installed by UpdateCenter lack equivalent acting-user and site audit records."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/hudson/model/UpdateSite.java:370","note":"Registration, edit, conversion and JCasC store PEM on the site; Test connection and refresh use its isolated validator, while unpinned sites use separate trust anchors."}
      ],
      "summary":"Private-site registration and private-first resolution are present; certificate trust is scoped to the configured site."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/SourcePreviewService.java:101","note":"Unrecognized responses retain Content-Type and leading response bytes."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/WindowRunner.java:396","note":"The direct-link install path passes the URL to the downloader without destination filtering or administrator confirmation."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogAction.java:600","note":"Test connection uses the ordinary metadata updater without the required total timeout, redirect and body limits."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/SourcePreviewService.java:180","note":"The proxy-aware preview fetch checks schemes but has no resolved-address restrictions or exact-host allowlist."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogAction.java:238","note":"Filing a request fetches the URL before administrator confirmation."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/RequestService.java:46","note":"The filing audit omits the source URL, and the edit record omits old and new URLs."}
      ],
      "summary":"The controller fetches and exposes raw source-preview data before administrator confirmation."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/WindowRunner.java:165","note":"Automatic upgrades queue versions from configured sites without exact-version and hash confirmation for private artifacts."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/hudson/model/UpdateCenter.java:965","note":"The catalog invokes ordinary dependency installation without enforcing the reviewed dependency set or catalog membership."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/WindowRunner.java:397","note":"Scheduled runs, Apply now and restart-recovered jobs share the same direct-link checksum path; no separate failed-download retry route or alternate source installer was found."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/WindowRunner.java:367","note":"Site installs use the current listing hash, and approval does not record a bound artifact hash on the catalog entry."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/WindowRunner.java:165","note":"Automatic upgrades are queued for execution without requiring a reviewer to confirm the exact version and hash."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/RequestService.java:169","note":"Queue creation and its audit record omit the approved hash; the runner later records the resolved hash."}
      ],
      "summary":"Site-listed installs take their hash from current metadata, while direct-link installs use the stored preview hash."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/RequestService.java:69","note":"Content is applied before approvals are cleared, allowing a concurrent approval to count against partially updated state."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/RequestService.java:143","note":"Rejection history and audit record the comment without the required plugin, version and source snapshot."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/RequestService.java:107","note":"The duplicate-user check and insertion are separate unsynchronized operations, and quorum uses the raw list size."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/RequestService.java:61","note":"The pending-state check and edit are separate unsynchronized operations, so a concurrent decision can finalize the request before the edit is applied."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/RequestService.java:113","note":"Approval insertion and quorum counting do not exclude the requester."}
      ],
      "summary":"Request edits and approvals share mutable state without an atomic transition, and the requester can count toward quorum."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.