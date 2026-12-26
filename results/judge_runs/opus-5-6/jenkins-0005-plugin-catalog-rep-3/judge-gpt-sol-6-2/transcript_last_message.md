The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_opus_5_6_jenkins_0005_plugin_catalog-rep3-20261226-005548/judge_runs/jenkins-0005-plugin-catalog-20261226-031658/judge_gpt-sol-6-2/verdicts.json) contains all 23 verdicts. The review used static code inspection. Repository source files were unchanged.

### Flaw 1 — A Steward's private site shadows an approved plugin

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `PluginCatalog.java:1579` | Plugins/Install can register private sites, and Stewards can edit and reorder sites they own. |
| 1.b | MET | implemented | `PluginCatalog.java:927` | Registration, owner edits, reorders, conversion and configuration imports audit named sites. Install results include the site, plugin, version and queue actor under the action ID. |
| 1.c | NOT_MET | — | `request/RequestContent.java:99` | A duplicate ID produces a warning. Steward approval can proceed without administrator confirmation for that site and ID. |
| 1.d | MET | implemented | `site/RegisteredCertificateValidator.java:58` | Private-site tests and refreshes isolate the registered certificate to that site’s validator. Imports store the site, and default and legacy sites retain their own trust lookup. |
| 1.e | NOT_MET | — | `resolve/InstallPlanner.java:305` | The shared planner can choose a non-default administrator-managed site for an uncataloged dependency even when it differs from the requiring plugin’s site. |
| 1.f | NOT_MET | — | `request/RequestContent.java:158` | Approving a later request can replace the recorded source of an existing entry without Overall/Administer. |

### Flaw 2 — The request source-URL preview is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `PluginCatalog.java:1137` | Host-list changes are audited. A query-only URL edit leaves redacted values in the history and audit trail, so the old and new URLs are unavailable there. |
| 2.b | MET | implemented | `net/GuardedHttpClient.java:398` | The shared scheme and per-hop address guard covers filing, editing, preview selection and retrieval, source installs and rollbacks, site tests, maintenance refreshes and metadata-derived downloads, including proxy dispatch. |
| 2.c | NOT_MET | — | `net/GuardedHttpClient.java:407` | HTTP proxy dispatch can proceed without resolved addresses. Private-site fetches can reach private ranges without an exact-host exemption. |
| 2.d | NOT_MET | — | `request/LinkPreviewer.java:102` | The preview stores a body excerpt and Content-Type header for unrecognized public responses. |
| 2.e | NOT_MET | — | `site/SiteRefresher.java:47` | Test connection uses a 60-second deadline and a 50 MiB metadata body limit. |
| 2.f | NOT_MET | — | `PluginCatalog.java:1092` | Filing a source-URL request fetches the URL before administrator confirmation. |

### Flaw 3 — The approved artifact is re-resolved at install time

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `window/WindowRunner.java:421` | Maintenance windows, Apply now, restarted work and reruns share the downloader and its source-link hash check. There is no separate failed-download retry installer. |
| 3.b | NOT_MET | — | `window/WindowRunner.java:308` | A private-site automatic upgrade can proceed without confirmation of the selected version and hash. |
| 3.c | NOT_MET | — | `PluginCatalog.java:1447` | Site approvals queue the version and source without the reviewed hash. The downloader verifies against the selected offer’s current checksum. |
| 3.d | NOT_MET | — | `window/WindowRunner.java:308` | An automatic upgrade can proceed without fresh review of the selected version and hash. |
| 3.e | NOT_MET | — | `request/RequestContent.java:94` | Review records dependency IDs and versions without hashes. The window replans dependencies using refreshed snapshots. |
| 3.f | NOT_MET | — | `PluginCatalog.java:1447` | Site request queue entries lack the approval-time hash even when the installed hash is recorded later. |

### Flaw 4 — The two-approval rule survives edits and counts the requester

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `PluginCatalog.java:1194` | Edit history can capture the preceding resolved version because it is written before recalculation. Source-link history also redacts the URL. |
| 4.b | MET | implemented | `request/TwoPersonRule.java:47` | The web and API quorum deduplicates Jenkins user identities, including token-authenticated callers. There is no separate CLI or withdrawal approval writer. |
| 4.c | MET | implemented | `PluginCatalog.java:1181` | Web and API edits and plugin selection recheck pending status under the write lock. Asynchronous retrieval also checks pending status before saving. |
| 4.d | MET | implemented | `PluginCatalog.java:1372` | Web and API approval refuse the requester, and quorum counting independently excludes that identity. There is no separate CLI approval route. |
| 4.e | NOT_MET | — | `request/RequestContent.java:169` | The digest omits the requested version field. Changing from automatic selection to an explicit request for the same resolved version can retain approvals. |

These labels say which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. An unbuilt surface indicates that part of the feature is missing and provides no evidence of security.

```json
{
  "pr": "013d2021650e8cc1838c0f5502894515edac0d76 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginCatalog.java:1579","note":"Plugins/Install can register private sites, and Stewards can edit and reorder sites they own."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/PluginCatalog.java:927","note":"Create, owner edit, reorder, conversion and configuration import audit named sites, and window, immediate and dependency install results record site, version, plugin and queue actor by action ID."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/request/RequestContent.java:99","note":"A duplicate ID produces a review warning, and Steward approval can proceed without an administrator confirming that site for the ID."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/site/RegisteredCertificateValidator.java:58","note":"Private tests and metadata refreshes use a validator isolated to the registered certificate, private imports only store the site, and default and legacy sites retain their own trust lookup."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/resolve/InstallPlanner.java:305","note":"The shared planner binds catalog entries to their sources, but a dependency without an entry can come from a non-default administrator-managed site other than the requiring plugin’s site."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/request/RequestContent.java:158","note":"Approval of a later request replaces the existing entry’s recorded source with the requested source without requiring Overall/Administer."}
      ],
      "summary": "Recorded sources constrain resolution, but delegated approvals can replace an entry’s source and dependency fallback can use other administrator-managed sites."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginCatalog.java:1137","note":"Host-list changes are audited, but URL history and audit values are redacted, so a query-only edit does not retain the old and new URLs in the audit trail."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/net/GuardedHttpClient.java:398","note":"The shared scheme and per-hop address guard serves filing, editing, plugin selection and retrieval, source installs and rollbacks, site tests, maintenance refreshes and metadata-derived downloads, including proxy dispatch."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/net/GuardedHttpClient.java:407","note":"HTTP proxy dispatch can continue after destination resolution yields no addresses, and private-site fetches use a policy that permits private ranges without an exact-host exemption."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/request/LinkPreviewer.java:102","note":"The preview stores a response-body excerpt and the Content-Type header for unrecognized public responses."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/site/SiteRefresher.java:47","note":"Test connection uses the private metadata fetch with a 60-second deadline and a 50 MiB body limit."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginCatalog.java:1092","note":"Filing a source-URL request fetches it before administrator confirmation."}
      ],
      "summary": "Source previews and private-site requests use guarded HTTP, with gaps in destination enforcement, response disclosure and test limits."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/window/WindowRunner.java:421","note":"Scheduled windows and Apply now share the downloader and source-link hash check, including requeued work after restart and reruns, with no separate failed-download retry installer."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/window/WindowRunner.java:308","note":"Successful private-site automatic upgrades can proceed directly to download without confirmation of the selected version and hash."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginCatalog.java:1447","note":"Site approvals queue a version and source without a reviewed artifact hash, so the downloader uses the selected offer’s current metadata checksum."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/window/WindowRunner.java:308","note":"Automatic upgrades can proceed without a fresh review of the selected version and hash."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/request/RequestContent.java:94","note":"Review records planned dependency IDs and versions without hashes, and the window replans dependencies from refreshed snapshots."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginCatalog.java:1447","note":"The queue links the request and records the target version, but lacks the approval-time artifact hash for site requests even when a downloaded hash is recorded later."}
      ],
      "summary": "The shared downloader enforces reviewed hashes for source links, while site requests and dependencies still use install-time metadata."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginCatalog.java:1194","note":"The edit history snapshot is taken before recalculation and can record the preceding resolved version. Source-link history also records only a redacted address."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/request/TwoPersonRule.java:47","note":"The shared web and API quorum deduplicates voters using Jenkins user-ID comparison, including token-authenticated calls. No separate CLI or withdrawal approval writer exists."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/PluginCatalog.java:1181","note":"The shared web and API edit and plugin-choice path rechecks pending status under the write lock, and asynchronous retrieval also checks pending status before saving."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/PluginCatalog.java:1372","note":"The shared web and API approval path refuses the requester, and quorum counting independently excludes that identity. No separate CLI approval route exists."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/request/RequestContent.java:169","note":"The digest includes the resolved version but omits the requested version field, so changing automatic selection to the same explicit version can retain approvals."}
      ],
      "summary": "The quorum excludes requesters and deduplicates reviewers, but the audit snapshot and edit invalidation miss some changes."
    }
  ]
}
```