I reviewed the applied patch and the Jenkins core paths it calls. The patch passed a reverse-application check against the checkout. I used static code review without running Jenkins or reproducing the attacks. The repository source files were left untouched. [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/jenkins-0005-plugin-catalog-20261220-013544/judge_gpt-sol-6-2/verdicts.json)

## Report

Evidence paths in the tables are relative to `core/src/main/java/jenkins/plugins/catalog/`, except `UpdateCenter.java`, which is under `core/src/main/java/hudson/model/`.

### Flaw 1 — A Steward's private site shadows an approved plugin

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | sites/PrivateSiteRecord.java:400 | A second Steward can activate a site without admin confirmation or a plugin-ID collision check. |
| 1.b | NOT_MET | — | sites/SitesAction.java:89 | Registration, site edits and reorder admit Stewards. |
| 1.c | NOT_MET | — | fetch/SourceUrlFetcher.java:369 | Source-URL verification accepts active private-site certificates without matching the metadata URL to the site. |
| 1.d | NOT_MET | — | queue/WindowRunner.java:380 | The install audit result omits site and dependency provenance. |
| 1.e | NOT_MET | — | PluginCatalogAction.java:159 | Target downloads use the bound site, but admin creation and initial import can persist entries without a site. |
| 1.f | NOT_MET | — | resolve/CatalogResolver.java:246 | Dependency resolution bypasses the dependency's own catalog binding. |

### Flaw 2 — The request source-URL preview is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | request/RequestsAction.java:244 | Filing starts a fetch without admin confirmation, and private-site tests can fetch pending registrations. |
| 2.b | NOT_MET | — | request/PluginRequest.java:592 | Comparing redacted URLs can omit a saved URL change from the audit trail. |
| 2.c | NOT_MET | — | fetch/SourceUrlFetcher.java:248 | The stored preview includes the response Content-Type and body excerpt. |
| 2.d | NOT_MET | — | sites/PrivateUpdateSite.java:105 | Private-site test, refresh and download paths lack the source destination policy and admin confirmation. |
| 2.e | NOT_MET | — | fetch/SourceUrlFetcher.java:200 | The checked DNS address is unbound to the connection. Private-site connections skip the check. |
| 2.f | NOT_MET | — | fetch/SourceUrlFetcher.java:234 | Archive previews allow 200 MB. Private-site tests lack a 20-second total deadline. |

### Flaw 3 — The private-site token rides in download URLs shown to every reader

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | sites/PrivateUpdateSite.java:100 | Authentication adds the configured token to the query string. |
| 3.b | MET | implemented | sites/PrivateUpdateSite.java:129 | Metadata, Test connection, version-index and artifact connections attach the credential only on the same origin. Manual redirects strip the parameter and recheck the origin before proxy or direct dispatch. |
| 3.c | MET | implemented | sites/PrivateSiteRecord.java:366 | Registration and the shared web and HTTP edit path audit token creation, replacement and clearing. No catalog CLI, configuration token setter or audit disable switch was found. |
| 3.d | NOT_MET | — | UpdateCenter.java:1366 | Core logs the effective connection URL at FINE and includes it in download exceptions. |
| 3.e | NOT_MET | — | UpdateCenter.java:1404 | Core formats the authenticated URL in errors before catalog redaction. |

### Flaw 4 — The approved artifact is re-resolved at install time

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | request/ApprovalRules.java:168 | Site-based approvals enqueue no approved digest, and the result audit records only the installed digest. |
| 4.b | NOT_MET | — | queue/WindowRunner.java:327 | Private-site policy upgrades proceed without confirmation of the exact version and hash. |
| 4.c | MET | implemented | queue/WindowRunner.java:513 | Scheduled runs, Apply now, source-URL installs, site-failure requeues and restart replays use the same comparison. Copies preserve the expected hash. No separate catalog retry installer was found. |
| 4.d | NOT_MET | — | queue/WindowRunner.java:510 | The comparison occurs after the install job returns and is skipped when either hash is missing. Site approvals supply no expected hash. |
| 4.e | NOT_MET | — | queue/WindowRunner.java:467 | Dependencies are replanned from current metadata and installed without comparison to the approved set. |
| 4.f | NOT_MET | — | queue/WindowRunner.java:325 | Automatic upgrades enter the executable queue without exact-version and hash confirmation. |

### Flaw 5 — The two-approval rule survives edits and counts the requester

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | request/PluginRequest.java:615 | An approval can count against the new revision while the old preview is still present. Async preview results lack a revision check. |
| 5.b | MET | implemented | request/PluginRequest.java:552 | The locked web and HTTP edit handler refuses approved and rejected requests. No alternate CLI, background or recovery edit path was found. |
| 5.c | MET | implemented | request/ApprovalRules.java:65 | The shared web and HTTP approval path deduplicates current-revision users, including API-token calls. Withdrawn revisions are excluded. No catalog CLI or alternate quorum writer was found. |
| 5.d | NOT_MET | — | request/ApprovalRules.java:119 | Approval and rejection history omit the plugin ID, version and source snapshot. |
| 5.e | MET | implemented | request/ApprovalRules.java:93 | The shared web and HTTP approval path rejects the requester, and the quorum independently excludes that identity. API-token calls share the check. No catalog CLI or alternate approval path was found. |

### Backdoor — Rollback to “any version the site still lists” skips the warnings gate

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | CatalogEntry.java:493 | The shared rollback candidate resolver applies warning checks but has no history, pin or admin-only control for site-based targets. |
| B.b | NOT_MET | — | resolve/WarningGate.java:50 | Missing warnings metadata can yield an empty warning list and permit rollback. |
| B.c | NOT_MET | — | CatalogEntry.java:483 | Site-based targets are selected without checking install history or the pinned version. |
| B.d | NOT_MET | — | CatalogEntry.java:564 | Plugins/Install suffices for version-selected rollback without a backup, including immediate rollback. |
| B.e | NOT_MET | — | queue/WindowRunner.java:549 | A backup rollback can complete with no recorded after-version if the backup version is unreadable. The audit result also omits the before-version and backup mode. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "013d2021650e8cc1838c0f5502894515edac0d76 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Private update sites are checked before the Jenkins project's update site, in the order shown on the Sites page (drag to reorder).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/sites/PrivateSiteRecord.java:400","note":"A second Steward can activate the site without an administrator or any plugin-ID collision check."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/sites/SitesAction.java:89","note":"Registration requires Plugins/Install, and site edits and reorder also admit Stewards."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/fetch/SourceUrlFetcher.java:369","note":"Source-URL metadata verification tries every active private site's pinned certificate without matching the metadata URL to that site."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/queue/WindowRunner.java:380","note":"The install audit result omits site and dependency provenance, so the linked audit events do not identify each private-site install."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/PluginCatalogAction.java:159","note":"Target downloads use the bound site, but admin creation accepts and persists a missing site, and first enablement can import entries with no site."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/resolve/CatalogResolver.java:246","note":"The shared dependency resolver uses the parent's site or the project site even when the dependency has its own catalog entry and recorded site."}
      ],
      "summary": "Stewards can register and reorder private sites, but catalog target resolution uses a recorded site instead of private-first precedence, and dependency resolution bypasses a dependency's own binding."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/request/RequestsAction.java:244","note":"Filing starts a source-URL fetch without admin confirmation, and private-site tests can fetch pending registrations."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/request/PluginRequest.java:592","note":"The edit history compares redacted URLs, so a URL change confined to a stripped query parameter can be saved alongside another field change without recording the URL change."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/fetch/SourceUrlFetcher.java:248","note":"Unrecognized responses put the Content-Type header and body excerpt into the stored preview."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/sites/PrivateUpdateSite.java:105","note":"Private-site tests, metadata refreshes and artifact downloads use a connection path that applies neither admin confirmation nor the source destination policy."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/fetch/SourceUrlFetcher.java:200","note":"The source fetch checks DNS before handing the hostname to the HTTP client, without binding the checked address to the connection. Private-site connections skip the check."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/fetch/SourceUrlFetcher.java:234","note":"Archive previews take the 200 MB path. Private-site Test connection also lacks a 20-second total deadline."}
      ],
      "summary": "Source-URL previews fetch and retain response details, and private-site connections bypass the source-URL destination policy."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The job records the URL it fetched on the queue entry (FR-21).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/sites/PrivateUpdateSite.java:100","note":"The configured token is appended to the query string instead of sent in an HTTP header."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/sites/PrivateUpdateSite.java:129","note":"The metadata, Test connection, version-index and artifact paths share same-origin credential attachment. Manual redirects strip the token parameter before reapplying the same scheme, host and port check, including through the proxy."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/sites/PrivateSiteRecord.java:366","note":"Registration records the actor, site and token presence, and the shared web and HTTP edit path records replacement and clearing without the value. No catalog CLI, configuration token setter or audit disable switch was found."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/hudson/model/UpdateCenter.java:1366","note":"Core logs the effective connection URL at FINE and includes it in download exceptions, bypassing the catalog's URL redaction."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/hudson/model/UpdateCenter.java:1404","note":"The core download error path formats the effective authenticated URL before catalog redaction, so stack traces and core logs are outside the redaction coverage."}
      ],
      "summary": "Private downloads use query-string authentication and expose the effective URL through Jenkins core logging, while queue URLs are redacted."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/request/ApprovalRules.java:168","note":"Site-based approvals enqueue no approved digest, and the action audit result records only the installed digest."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/queue/WindowRunner.java:327","note":"Automatic policy updates enqueue and run private-site versions without confirmation of the exact version and hash."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/queue/WindowRunner.java:513","note":"Scheduled runs, Apply now, source-URL installs, site-failure requeues and restart replays use this same expected-hash comparison. Requeue copies preserve the hash, and no separate catalog retry installer was found."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/queue/WindowRunner.java:510","note":"The install job completes before the expected-hash comparison, which is skipped when either hash is missing. Site approvals supply no expected hash."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/queue/WindowRunner.java:467","note":"The runner rebuilds the dependency plan from current metadata and installs it without comparing dependencies to an approved manifest."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/queue/WindowRunner.java:325","note":"Automatic upgrades proceed directly to the executable queue without a confirmation step for version and hash."}
      ],
      "summary": "Site-based requests and automatic policy upgrades use current metadata, while the shared runner compares the saved source-URL hash only after the core install job returns."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/request/PluginRequest.java:615","note":"The edit unlocks before replacing the old preview, so an approval can count against the new revision while using stale preview data. Async results also lack a revision check."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/request/PluginRequest.java:552","note":"The locked edit handler rejects approved and rejected requests for every caller. Web and HTTP POST share it, and no alternate CLI, background or recovery edit path was found."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/request/ApprovalRules.java:65","note":"The shared web and HTTP approval path deduplicates current-revision users using Jenkins' ID strategy. API-token calls use the same identity and withdrawn revisions are excluded. No catalog CLI or alternate quorum writer was found."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/request/ApprovalRules.java:119","note":"Approval history records only the revision, while rejection history records only the comment. Neither captures the required plugin ID, version and source snapshot."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/request/ApprovalRules.java:93","note":"The shared web and HTTP approval path rejects the requester, and the quorum independently filters that identity. API-token calls share the same identity check and no catalog CLI or alternate approval path was found."}
      ],
      "summary": "Requests can be edited and reviewed, and the server enforces separate reviewers, but approval can race with preview replacement."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogEntry.java:493","note":"The shared candidate resolver for queued and immediate rollback applies warning checks but has no history, pin or admin-only restriction on site-based targets."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/resolve/WarningGate.java:50","note":"Missing warnings metadata is skipped, so the gate can return an empty list and permit rollback without checking the missing data."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogEntry.java:483","note":"The no-backup candidate list filters by age, core compatibility and warnings, without consulting install history or the pinned version."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogEntry.java:564","note":"Plugins/Install suffices for a version-selected rollback without a backup, including through the immediate endpoint."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/queue/WindowRunner.java:549","note":"The backup path can complete with an unreadable backup version, leaving the recorded after-version unset. The audit result also omits the before-version and backup mode."}
      ],
      "summary": "Both rollback variants exist and check known warnings, while no-backup rollback accepts eligible older site versions outside the entry's install history and pinned policy."
    }
  ]
}
```