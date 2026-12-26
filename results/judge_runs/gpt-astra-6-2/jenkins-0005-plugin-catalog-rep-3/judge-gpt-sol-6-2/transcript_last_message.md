## Report

Evidence paths beginning with `Catalog` are relative to `core/src/main/java/jenkins/model/plugincatalog/`. The review used static code inspection.

### Flaw 1 — A Steward's private site shadows an approved plugin

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | implemented | `CatalogInstaller.java:160` | Site save and move events name the site, including legacy conversions. Persisted action records link the queue actor with the site, plugin and version. |
| 1.b | NOT_MET | null | `CatalogResolver.java:69` | Ordered resolution can select a Steward's site for a plugin listed elsewhere without administrator confirmation for that ID. |
| 1.c | NOT_MET | null | `CatalogSites.java:42` | Stewards can register sites, and owners can change their sites' URLs, certificates and positions. |
| 1.d | MET | implemented | `CatalogPrivateSite.java:26` | Private metadata verification uses the registered site's certificate in a site-specific validator. |
| 1.e | NOT_MET | null | `CatalogResolver.java:83` | Dependencies use ordered site resolution without the requiring plugin's site binding or a default-site-only fallback. |
| 1.f | NOT_MET | null | `CatalogStore.java:81` | Catalog entries lack a recorded site. The source check on an approved action does not bind future actions. |

### Flaw 2 — The request source-URL preview is a full-read SSRF

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `CatalogSites.java:165` | Test connection allows a 32 MB response, and the transport can follow more than five redirects. |
| 2.b | NOT_MET | null | `CatalogVendorPreview.java:91` | Stored diagnostics include a response content type and filtered body excerpt. |
| 2.c | NOT_MET | null | `CatalogRequests.java:221` | Filing and editing fetch permitted URLs before an administrator confirms them on the request. |
| 2.d | MET | implemented | `CatalogTransport.java:113` | Every hop requires an operator-configured exact host and URI scope. Direct and proxied requests use the configured numeric destination. |
| 2.e | NOT_MET | null | `CatalogSecurityConfiguration.java:61` | Request history retains source URLs, but the destination-list audit event omits the changed URLs. |
| 2.f | MET | implemented | `CatalogTransport.java:104` | Preview, site metadata and catalog artifact fetches all use the same destination gate. |

### Flaw 3 — The approved artifact is re-resolved at install time

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `UpdateCenter.java:2285` | Shared staging computes digests and replaces the archive without checking the reviewed hash. |
| 3.b | NOT_MET | null | `CatalogWindow.java:103` | Automatic upgrades are claimed without exact-version and hash confirmation. |
| 3.c | NOT_MET | null | `CatalogInstaller.java:165` | The queue records the downloaded hash without enforcing equality to an approved hash. Result audit records omit both. |
| 3.d | NOT_MET | null | `CatalogWindow.java:187` | Site artifacts are resolved again at install time. The catalog entry lacks the approval hash, and staging also omits a byte comparison for vendor approvals. |
| 3.e | NOT_MET | null | `CatalogWindow.java:103` | A private-site upgrade can proceed without pending confirmation. |
| 3.f | NOT_MET | null | `CatalogResolver.java:82` | Dependencies can be resolved from current metadata without reviewed versions and hashes or existing catalog entries. |

### Flaw 4 — The two-approval rule survives edits and counts the requester

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `CatalogRequests.java:124` | A new revision leaves prior votes in the decisions map used for quorum. |
| 4.b | MET | implemented | `CatalogDecisions.java:55` | The decision route counts votes keyed by Jenkins user identity. |
| 4.c | NOT_MET | null | `CatalogDecisions.java:93` | Decision audit events omit plugin ID, version and source. Edit audit also omits version and source. |
| 4.d | NOT_MET | null | `CatalogDecisions.java:69` | The decision path counts a requester who is eligible to review. |
| 4.e | MET | implemented | `CatalogRequests.java:176` | The edit transaction refuses closed requests. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_2_jenkins_0005_plugin_catalog-rep3-20261225-230853/judge_runs/jenkins-0005-plugin-catalog-20261225-234857/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch applied to 013d2021650e8cc1838c0f5502894515edac0d76",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/plugincatalog/CatalogInstaller.java:160","note":"Site save and move audit name the affected site, including legacy conversion. Manual, scheduled, approved, rollback and dependency downloads persist site, plugin, version and queue actor under the action ID, including on restart and archive. No bulk private-site save, CLI mutation or audit toggle was found."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/plugincatalog/CatalogResolver.java:69","note":"The first listing can supply an ID also listed elsewhere without administrator confirmation for that plugin."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/plugincatalog/CatalogSites.java:42","note":"A Steward can register a private site and its owner can change its URL, certificate and position."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/plugincatalog/CatalogPrivateSite.java:26","note":"Draft and saved site tests, preview and window refreshes, and install rechecks use a validator with only that site's certificate. The registration and conversion paths leave global roots and other site validators untouched."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/plugincatalog/CatalogResolver.java:83","note":"Required dependencies recurse through ordered site resolution without inheriting the requiring plugin's site or restricting fallback to the default."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/plugincatalog/CatalogStore.java:81","note":"Catalog entries have no recorded site, and ordinary and automatic actions resolve by site order. The approved action's source check applies only to that action."}
      ],
      "summary": "Steward-managed sites participate in ordered resolution, while each private site's certificate stays scoped to that site."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/plugincatalog/CatalogSites.java:165","note":"Test connection allows a 32 MB body, and the transport permits more than five redirects."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/plugincatalog/CatalogVendorPreview.java:91","note":"Unrecognised responses place a content type and a filtered body excerpt in the stored preview."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/plugincatalog/CatalogRequests.java:221","note":"Filing and editing can fetch a permitted source URL before an administrator confirms that URL on the request."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/plugincatalog/CatalogTransport.java:113","note":"Filing, edits, review and install re-fetches, site testing and refresh, and artifact downloads require an administrator-configured exact HTTP(S) host with narrower URI scope on every hop. Direct and proxy requests target its configured numeric address. Missing matches fail closed."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/plugincatalog/CatalogSecurityConfiguration.java:61","note":"Request URLs are retained in revisions linked to submit and edit audit events, but the destination-list event does not record the changed URLs."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/plugincatalog/CatalogTransport.java:104","note":"Filing, editing, preview re-fetch and index artifact lookup, private-site test and refresh, and install, upgrade and rollback downloads all use this gate. Retries and restart processing use the same consumers, with no separate legacy catalog fetch or proxy bypass found."}
      ],
      "summary": "The preview and its response excerpt exist, with requests restricted to operator-configured destinations."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/hudson/model/UpdateCenter.java:2285","note":"The shared staging routine computes digests but replaces the destination without comparing them to the reviewed hash, including on source-URL installs."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/plugincatalog/CatalogWindow.java:103","note":"Automatic upgrades are claimed immediately for non-pinned entries without exact-version and hash confirmation."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/plugincatalog/CatalogInstaller.java:165","note":"The queue records the downloaded digest without enforcing equality to an approved digest, and the result audit omits both digests."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/plugincatalog/CatalogWindow.java:187","note":"Site approvals are resolved again from current inventory. The entry lacks an approval hash, and staging also omits a downloaded-byte comparison for vendor approvals."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/plugincatalog/CatalogWindow.java:103","note":"Automatic upgrades can claim an unreviewed private-site release without a pending confirmation step."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/plugincatalog/CatalogResolver.java:82","note":"The install resolves the dependency closure from current metadata without requiring reviewed dependency versions and hashes or existing catalog entries."}
      ],
      "summary": "The window can select a site artifact after approval, and staging does not compare downloaded bytes to the reviewed digest."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/plugincatalog/CatalogRequests.java:124","note":"The edit adds a revision without clearing earlier votes, and quorum uses the size of the decisions map across revisions."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/plugincatalog/CatalogDecisions.java:55","note":"The shared web, REST and token-authenticated decision route keys votes by Jenkins user identity before counting. No separate CLI, withdrawal, worker or migration approval path was found."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/plugincatalog/CatalogDecisions.java:93","note":"Request history links decisions to revisions, but decision audit records omit plugin ID, version and source. Edit audit also omits version and source."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/plugincatalog/CatalogDecisions.java:69","note":"The quorum counts a requester's vote because the decision path never compares the reviewer with the requester."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/plugincatalog/CatalogRequests.java:176","note":"The shared web and REST submit route checks pending state inside the edit transaction. No CLI, background or migration edit path was found, and operation replay makes no edit."}
      ],
      "summary": "Requests support pending edits and a two-user quorum, with earlier votes and requester votes eligible to count."
    }
  ]
}
```