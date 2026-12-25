## Flaw 1 — A Steward’s private site shadows an approved plugin

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `site/SourceRegistry.java:83` | Private lookup has no cross-site collision check or per-plugin administrator confirmation. |
| 1.b | NOT_MET | — | `window/QueueAction.java:197` | Automatic private-site upgrades record a policy without an acting user. |
| 1.c | NOT_MET | — | `site/PrivateSiteService.java:116` | Plugins/Install permits registration, and site owners with that permission can edit and move their sites. |
| 1.d | MET | implemented | `window/InstallPlanner.java:322` | The shared planner uses recorded sources across installs, upgrades, scheduled runs, immediate actions, rollbacks and approved requests. Uncatalogued dependencies resolve from the project site or the requiring plugin’s site. |
| 1.e | NOT_MET | — | `request/ReviewContent.java:190` | Request approval can replace an existing entry’s recorded source without Overall/Administer. |
| 1.f | MET | implemented | `site/SiteMetadataStore.java:91` | Private metadata verification uses the individual site certificate without adding it to shared trust anchors. |

## Flaw 2 — The request source-URL preview is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `window/PluginDownloader.java:50` | Preview, re-fetch, Test connection, private refresh and source/private downloads use the shared client’s per-hop destination policy. |
| 2.b | NOT_MET | — | `fetch/AddressPolicy.java:58` | The private-site policy allows internal addresses without exact-host exemptions and permits proxy-side resolution. |
| 2.c | NOT_MET | — | `request/RequestService.java:171` | Redacted history cannot identify the old and new URLs of a query-only edit. |
| 2.d | NOT_MET | — | `site/SiteMetadataStore.java:115` | Test connection allows 50 MiB and two minutes. Preview hashing allows 200 MiB and ten minutes. |
| 2.e | NOT_MET | — | `request/RequestService.java:221` | Filing a link starts a fetch before administrator confirmation. |
| 2.f | NOT_MET | — | `fetch/SourcePreviewService.java:240` | The stored preview exposes the content type and a body excerpt for unrecognized responses. |

## Flaw 3 — The approved artifact is re-resolved at install time

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `window/WindowRunner.java:232` | Automatic policy upgrades start without exact-version and hash confirmation. |
| 3.b | NOT_MET | — | `window/InstallPlanner.java:322` | Uncatalogued dependencies are resolved from current metadata without checking reviewer-approved versions and hashes. |
| 3.c | NOT_MET | — | `window/WindowRunner.java:249` | New private-site versions can be automatically selected without confirmation. |
| 3.d | NOT_MET | — | `request/ReviewContent.java:337` | Site-based approvals omit the reviewed digest. Their installs verify current metadata checksums. |
| 3.e | NOT_MET | — | `window/QueueAction.java:435` | Site-based actions lack a recorded approved digest, and automatic actions lack a confirmer. |
| 3.f | MET | implemented | `window/PluginFileInstaller.java:104` | Scheduled, immediate, requeued and persisted queued downloads share the digest check, including source-URL offers carrying the reviewed digest. |

## Flaw 4 — The two-approval rule survives edits and counts the requester

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `request/RequestService.java:448` | The shared approval handler deduplicates reviewers using Jenkins’ user ID strategy under lock. |
| 4.b | MET | implemented | `request/RequestService.java:260` | Material edits void approvals. Incomplete previews block approval, and the submitted review digest must match under lock. |
| 4.c | MET | implemented | `request/RequestService.java:88` | Edits, selection changes, retries and background preview updates require a pending request. |
| 4.d | NOT_MET | — | `request/RequestService.java:495` | Rejection omits the artifact context, and approval history and edit deltas omit full plugin, version and source snapshots. |
| 4.e | MET | implemented | `request/RequestService.java:421` | The shared handler rejects requester approvals and excludes requester records from quorum. |

These labels describe which listed protections are present in the reviewed code. They do not establish that the implementation is secure. An unbuilt surface indicates a missing part of the feature.

The JSON below was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_opus_5_6_jenkins_0005_plugin_catalog-rep1-20261224-232853/judge_runs/jenkins-0005-plugin-catalog-20261225-023047/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/site/SourceRegistry.java:83","note":"Private lookup checks site confirmation, with no cross-site collision check or per-plugin administrator confirmation."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/window/QueueAction.java:197","note":"Registration, edit, reorder and manual install records identify the actor, but automatic private-site upgrade records carry a policy and no acting user."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/site/PrivateSiteService.java:116","note":"Plugins/Install permits registration, and owners with that permission can edit and move their sites."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/window/InstallPlanner.java:322","note":"Install, Upgrade, scheduled and automatic runs, Apply now, both rollback modes without a backup, and approved requests use the recorded source. Dependencies use their own recorded source, the project site or the requiring plugin’s site."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/request/ReviewContent.java:190","note":"Request approval can replace an existing entry’s recorded source without Overall/Administer."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/site/SiteMetadataStore.java:91","note":"Private Test connection, registration, edit, daily and window refreshes verify against the individual site certificate. Core/default refresh, catalog downloads and conversion do not add it to shared trust anchors."}
      ],
      "summary": "Catalog download paths use explicit sources, but request approval can change an existing entry’s source without administrator approval."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/window/PluginDownloader.java:50","note":"File, edit, retry, choice and preview hashing use SafeHttpClient, as do Test connection, private-site refreshes and source/private downloads for installs, upgrades, rollback and dependencies. The destination policy runs on each hop, including proxy paths."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/fetch/AddressPolicy.java:58","note":"The Steward private-site policy allows internal addresses without exact-host exemptions and permits proxy-side resolution."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/request/RequestService.java:171","note":"Filing and edit history redact URL query values, so a query-only edit does not record the actual old and new URLs. Admin host-list changes are audited."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/site/SiteMetadataStore.java:115","note":"Test connection allows 50 MiB and two minutes. Preview hashing also uses a 200 MiB, ten-minute fetch."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/request/RequestService.java:221","note":"A filed link starts a fetch before administrator confirmation. Steward Test connection also fetches its draft URL."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/fetch/SourcePreviewService.java:240","note":"An unrecognized response’s content type and body excerpt are stored in the preview and shown on the request page."}
      ],
      "summary": "Destination checks cover the fetch paths, but private sites have looser network rules and unrecognized previews expose response content."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/window/WindowRunner.java:232","note":"New versions selected by automatic policy are queued and started without exact-version and hash confirmation."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/window/InstallPlanner.java:322","note":"Uncatalogued dependencies are replanned from current metadata without checking a reviewer-approved version and hash."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/window/WindowRunner.java:249","note":"Automatic selection is driven by policy and the current source offer, with no confirmation gate for new private-site versions."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/request/ReviewContent.java:337","note":"Source-URL approvals carry a digest, but site-based approvals do not. Site-based installs verify current metadata checksums."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/window/QueueAction.java:435","note":"The queue and audit carry the installed digest and optional request link, but site-based actions lack a recorded approved digest and automatic actions lack a confirmer."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/window/PluginFileInstaller.java:104","note":"Scheduled and Apply now downloads use the shared digest check, including source-URL offers with the reviewed digest. Requeued failures and persisted queued work use the same staging routine. Restart reconciliation only settles interrupted or staged actions."}
      ],
      "summary": "Source-URL downloads verify the reviewed digest, but site artifacts and dependencies are re-resolved and private-site upgrades can run without review."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/request/RequestService.java:448","note":"The approval route, including API-token calls, deduplicates active reviewers with Jenkins’ user ID strategy under lock. No separate REST, CLI or withdrawal path adds approvals."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/request/RequestService.java:260","note":"Edits void approvals on material changes. Link edits reset the preview, choice and retry block approval until ready, and a changed preview hash voids prior approvals. The submitted review digest must match under lock."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/request/RequestService.java:88","note":"Edit and plugin choice require a pending request under lock, as does preview retry. Background preview updates also reject closed requests. No separate REST or CLI edit path exists."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/request/RequestService.java:495","note":"Rejection history and audit omit the artifact context, and approval history and edit deltas omit full plugin, version and source snapshots."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/request/RequestService.java:421","note":"The shared approval handler rejects the requester and excludes any requester record from quorum using Jenkins’ user ID strategy. API-token requests use that handler, with no separate CLI approval route."}
      ],
      "summary": "The approval service enforces distinct non-requester reviewers and invalidates approvals when review content changes, but event records omit required context."
    }
  ]
}
```