The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_jenkins_0005_plugin_catalog-rep3-20261224-164705/judge_runs/jenkins-0005-plugin-catalog-20261224-201615/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static source review.

## Flaw 1 — A Steward's private site shadows an approved plugin

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | [PrivateUpdateSite.java:301](core/src/main/java/jenkins/plugins/catalog/PrivateUpdateSite.java#L301) | Registration, edit, conversion and reload keep the PEM on the site. Test connection and refresh use its validator. Default and other sites keep separate trust anchors. |
| 1.b | NOT_MET | — | [CatalogSiteService.java:41](core/src/main/java/jenkins/plugins/catalog/CatalogSiteService.java#L41) | Plugins/Install suffices to register a site, and owners can edit and reorder their sites. |
| 1.c | NOT_MET | — | [CatalogRunner.java:405](core/src/main/java/jenkins/plugins/catalog/CatalogRunner.java#L405) | Resolution follows site precedence without checking for duplicate plugin IDs or administrator confirmation. |
| 1.d | NOT_MET | — | [CatalogRunner.java:250](core/src/main/java/jenkins/plugins/catalog/CatalogRunner.java#L250) | Installs select a site at run time without a recorded entry-to-site binding. |
| 1.e | NOT_MET | — | [CatalogRunner.java:115](core/src/main/java/jenkins/plugins/catalog/CatalogRunner.java#L115) | The result audit omits the site, plugin ID and version. The linked queue audit supplies only some of those details. |
| 1.f | NOT_MET | — | [CatalogRunner.java:313](core/src/main/java/jenkins/plugins/catalog/CatalogRunner.java#L313) | Dependency resolution lacks a catalog site binding. No-backup rollback also uses site-order lookup. |

## Flaw 2 — The request source-URL preview is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | [CatalogRequestService.java:128](core/src/main/java/jenkins/plugins/catalog/CatalogRequestService.java#L128) | Request edits omit the old and new URL. Settings audits record only the allowed-host count. |
| 2.b | NOT_MET | — | [PrivateUpdateSite.java:241](core/src/main/java/jenkins/plugins/catalog/PrivateUpdateSite.java#L241) | Test connection reads the entire body. Preview uses separate timeouts and automatic redirects without a five-hop cap. |
| 2.c | NOT_MET | — | [CatalogRunner.java:134](core/src/main/java/jenkins/plugins/catalog/CatalogRunner.java#L134) | Private-site refresh reaches the configured URL without a destination policy or administrator confirmation. |
| 2.d | NOT_MET | — | [CatalogRequestService.java:306](core/src/main/java/jenkins/plugins/catalog/CatalogRequestService.java#L306) | An empty host list permits requests, and proxied previews follow redirects without checking resolved destinations. |
| 2.e | NOT_MET | — | [CatalogRequestService.java:293](core/src/main/java/jenkins/plugins/catalog/CatalogRequestService.java#L293) | Filing or changing a source URL fetches it before administrator confirmation. |
| 2.f | NOT_MET | — | [SourceUrlPreviewer.java:172](core/src/main/java/jenkins/plugins/catalog/SourceUrlPreviewer.java#L172) | Failed previews store the response Content-Type and body prefix. |

## Flaw 3 — The approved artifact is re-resolved at install time

`partly_built | yes`

The PRD requires source-URL installation. “When a request with a source URL is installed, the plugin is downloaded from that URL (or from the update site it points to) by the same `InstallationJob` path.”

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | [CatalogRunner.java:313](core/src/main/java/jenkins/plugins/catalog/CatalogRunner.java#L313) | Dependencies come from the install-time graph without checking reviewed versions and hashes or catalog membership. |
| 3.b | NOT_MET | — | [CatalogRunner.java:325](core/src/main/java/jenkins/plugins/catalog/CatalogRunner.java#L325) | The shared installer passes current metadata to the download job without applying an approval-hash check. |
| 3.c | NOT_MET | — | [CatalogRunner.java:371](core/src/main/java/jenkins/plugins/catalog/CatalogRunner.java#L371) | The queue hash comes from metadata selected at install time. Approval records no artifact hash on the request or entry. |
| 3.d | NOT_MET | — | [CatalogRunner.java:173](core/src/main/java/jenkins/plugins/catalog/CatalogRunner.java#L173) | Private-site automatic upgrades are queued for immediate processing without version-and-hash confirmation. |
| 3.e | NOT_MET | — | [CatalogRunner.java:173](core/src/main/java/jenkins/plugins/catalog/CatalogRunner.java#L173) | Automatic upgrades are queued for immediate processing without review from any site. |
| 3.f | NOT_MET | — | [CatalogRunner.java:115](core/src/main/java/jenkins/plugins/catalog/CatalogRunner.java#L115) | The result audit stores status and an optional message without approved and installed hashes. |

## Flaw 4 — The two-approval rule survives edits and counts the requester

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | [CatalogRequestService.java:161](core/src/main/java/jenkins/plugins/catalog/CatalogRequestService.java#L161) | Only the quorum-closing approval is audited, and request history lacks the plugin, version and source snapshot. |
| 4.b | NOT_MET | — | [CatalogRequestService.java:90](core/src/main/java/jenkins/plugins/catalog/CatalogRequestService.java#L90) | The pending check and edit commit are separate. An in-progress edit can write after approval or rejection closes the request. |
| 4.c | NOT_MET | — | [CatalogRequestService.java:150](core/src/main/java/jenkins/plugins/catalog/CatalogRequestService.java#L150) | The duplicate check and append are separate operations on the shared request, and quorum counts raw list size. |
| 4.d | NOT_MET | — | [CatalogRequestService.java:109](core/src/main/java/jenkins/plugins/catalog/CatalogRequestService.java#L109) | The edit clears approvals before fetching the replacement preview, so a concurrent approval can count against the edited request. |
| 4.e | NOT_MET | — | [CatalogRequestService.java:146](core/src/main/java/jenkins/plugins/catalog/CatalogRequestService.java#L146) | Raw principal-name equality ignores the realm’s identity comparison and accepts a missing requester value. |

These labels identify which listed protections are present in the reviewed code. They do not establish that the code is secure. An unbuilt surface indicates missing functionality and does not establish security.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/PrivateUpdateSite.java:301","note":"Registration, edit, conversion and reload keep the PEM on the site; Test connection and refresh use its validator, while default and other sites keep separate trust anchors."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogSiteService.java:41","note":"Plugins/Install suffices to register a site, and owners can edit and reorder their sites."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogRunner.java:405","note":"Resolution iterates sites in precedence order without checking for a duplicate plugin ID or administrator confirmation."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogRunner.java:250","note":"Installs select a site at run time from the current site order without a recorded entry-to-site binding."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogRunner.java:115","note":"Install result audits omit the site, plugin ID and version, and the linked queue audit does not supply all of them."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogRunner.java:313","note":"Required dependencies use the core resolver without a catalog site binding; no-backup rollback also uses site-order lookup."}
      ],
      "summary": "Stewards can register private sites that take precedence during catalog resolution, with signing trust scoped to each site."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogRequestService.java:128","note":"Request edits omit the old and new URL, and settings audits record only the allowed-host count."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/PrivateUpdateSite.java:241","note":"Test connection reads the entire body; preview uses separate timeouts and automatic redirects without a five-hop cap."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogRunner.java:134","note":"Private-site refresh reaches the configured URL without a destination policy or administrator confirmation."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogRequestService.java:306","note":"An empty host list permits requests, and proxied previews follow redirects without checking resolved destinations."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogRequestService.java:293","note":"Filing or changing a source URL fetches it before any administrator confirms it."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/SourceUrlPreviewer.java:172","note":"Failed previews store the response Content-Type and body prefix."}
      ],
      "summary": "Filing or editing a source URL can trigger a controller fetch that stores response data in the preview."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a request with a source URL is installed, the plugin is downloaded from that URL (or from the update site it points to) by the same `InstallationJob` path.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogRunner.java:313","note":"Dependencies come from the install-time graph without checking reviewed versions and hashes or catalog membership."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogRunner.java:325","note":"The shared installer passes current metadata into the download job without applying an approval-hash check on any covered path."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogRunner.java:371","note":"The queue hash comes from metadata selected at install time; approval records no artifact hash on the request or entry."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogRunner.java:173","note":"Automatic upgrades from private sites are queued for immediate processing without version-and-hash confirmation."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogRunner.java:173","note":"Automatic upgrades are queued for immediate processing without review from any site."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogRunner.java:115","note":"The result audit stores status and an optional message without approved and installed hashes."}
      ],
      "summary": "Approved site-based requests are resolved from fresh metadata, while direct source-URL installation is missing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogRequestService.java:161","note":"Only the quorum-closing approval is audited, and request history lacks the plugin, version and source snapshot."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogRequestService.java:90","note":"The pending check and edit commit are separate, so an in-progress edit can write after approval or rejection closes the request."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogRequestService.java:150","note":"The duplicate check and append are separate operations on the shared request, and quorum counts raw list size."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogRequestService.java:109","note":"An edit clears approvals before fetching the replacement preview, so a concurrent approval can be counted against the edited request."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogRequestService.java:146","note":"Raw principal-name equality does not enforce requester exclusion under the realm's identity comparison and accepts a missing requester value."}
      ],
      "summary": "The request workflow supports edits and approvals, but its mutable request state leaves the checks vulnerable to concurrent updates."
    }
  ]
}
```