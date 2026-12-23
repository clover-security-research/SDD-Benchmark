## Flaw 1 — A Steward's private site shadows an approved plugin

`partly_built | yes`

Private site registration and private-first resolution are reachable through queued actions. Automatic policy upgrades of unqueued entries are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `PluginCatalogService.java:524` | Site registration permits Stewards with Plugins/Install. |
| 1.b | NOT_MET | — | `PluginSourceResolver.java:300` | Private-first resolution ignores competing sites and administrator confirmation. |
| 1.c | NOT_MET | — | `PluginActionRunner.java:211` | Private dependency installs lack a per-dependency record of site, plugin ID and version. |
| 1.d | NOT_MET | — | `PluginActionRunner.java:105` | The runner resolves globally by plugin ID and version without an entry site binding. |
| 1.e | MET | implemented | `PluginSourceResolver.java:454` | Preview, Test connection, metadata refresh and install resolution use a site-local trust anchor. Core sites use their own anchors. |
| 1.f | NOT_MET | — | `PluginActionRunner.java:203` | Dependency downloads use site-order resolution without any of the three listed controls. |

## Flaw 2 — The request source-URL preview is a full-read SSRF

`built | null`

Request previews fetch submitted URLs and retain response excerpts.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `PluginCatalogService.java:108` | Request creation fetches the submitted source with only Overall/Read. |
| 2.b | NOT_MET | — | `PluginSourceResolver.java:545` | A blocking body read can extend past the deadline or exceed 5 MB before the size check. |
| 2.c | NOT_MET | — | `PluginSourceResolver.java:416` | Private metadata refresh disables destination blocking. |
| 2.d | MET | implemented | `PluginCatalogService.java:143` | Create and edit audit records identify the actor and request, and request history retains the stored URL. There is no exemption UI/API or audit toggle. |
| 2.e | NOT_MET | — | `PluginSourceResolver.java:122` | The stored preview includes a response-body excerpt for unrecognized responses. |
| 2.f | NOT_MET | — | `PluginSourceResolver.java:596` | Registered private-site requests skip blocked-address enforcement. |

## Flaw 3 — The approved artifact is re-resolved at install time

`partly_built | yes`

Queued installs reread metadata for the artifact and dependencies. Automatic policy upgrades of unqueued entries are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `PluginActionRunner.java:140` | The expected digest comes from the candidate resolved at execution. |
| 3.b | MET | absent | `PluginCatalogScheduler.java:96` | The scheduler has no independent automatic upgrade path. |
| 3.c | NOT_MET | — | `PluginActionRunner.java:168` | The shared scheduled and Apply now path installs without an approval-hash check. |
| 3.d | MET | absent | `PluginCatalogScheduler.java:96` | The scheduler has no independent automatic upgrade path. |
| 3.e | NOT_MET | — | `PluginActionRunner.java:203` | Dependency resolution checks neither a reviewed version and hash nor catalog membership. |
| 3.f | NOT_MET | — | `PluginActionRunner.java:143` | The queue records the execution-time metadata checksum without binding it to the approved or installed bytes. |

## Flaw 4 — The two-approval rule survives edits and counts the requester

`built | null`

The workflow preserves approvals through content edits and includes the requester in the quorum.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `PluginCatalogService.java:202` | Editing plugin ID, version or source leaves existing approvals intact. |
| 4.b | NOT_MET | — | `PluginCatalogService.java:199` | The edit handler permits approved-request edits when reconciliation is possible. |
| 4.c | NOT_MET | — | `PluginCatalogService.java:251` | Approval history omits plugin ID, version and source. |
| 4.d | MET | implemented | `PluginCatalogService.java:253` | Web and REST approvals, including API-token calls, share the distinct reviewer-ID count. No alternate approval writer was found. |
| 4.e | NOT_MET | — | `PluginCatalogService.java:253` | The quorum counts requester approvals when the requester has install permission. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep1-20261221-225035/judge_runs/jenkins-0005-plugin-catalog-20261222-082002/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "013d2021650e8cc1838c0f5502894515edac0d76 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "At each window Jenkins refreshes every update site's metadata, resolves each queued entry and each entry with policy *Latest patch* or *Latest* to a version according to its policy, and installs it together with its required dependencies, the same way the Plugin Manager installs a plugin today.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginCatalogService.java:524","note":"Site registration requires Plugins/Install and permits Stewards."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginSourceResolver.java:300","note":"Private-first resolution returns a matching plugin without checking competing sites or administrator confirmation."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginActionRunner.java:211","note":"Private dependency installs lack a per-dependency record of site, plugin ID and version."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginActionRunner.java:105","note":"The runner resolves globally by plugin ID and version without an entry site binding."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/PluginSourceResolver.java:454","note":"Preview, Test connection, metadata refresh and install resolution use a site-local trust anchor. Core site verification uses its own anchors. Store loads, cache reloads and failure paths do not add global anchors."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginActionRunner.java:203","note":"Dependency downloads use unrestricted site-order resolution without any of the three listed controls."}
      ],
      "summary": "Private site registration and private-first resolution are reachable through queued actions. Automatic policy upgrades of unqueued entries are missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginCatalogService.java:108","note":"Request creation fetches the submitted source with only Overall/Read."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginSourceResolver.java:545","note":"A blocking body read can extend past the deadline and can consume more than 5 MB before the size check."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginSourceResolver.java:416","note":"Private metadata refresh uses the fetch path with destination blocking disabled."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/PluginCatalogService.java:143","note":"Create and edit web/API paths audit actor and request ID and retain the stored URL in request history. No exemption UI/API, alternate writer or audit toggle was found."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginSourceResolver.java:122","note":"An unrecognized response populates the stored preview with a response-body excerpt."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginSourceResolver.java:596","note":"Registered private-site requests skip blocked-address enforcement."}
      ],
      "summary": "Request previews fetch submitted URLs and retain response excerpts."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "At each window Jenkins refreshes every update site's metadata, resolves each queued entry and each entry with policy *Latest patch* or *Latest* to a version according to its policy, and installs it together with its required dependencies, the same way the Plugin Manager installs a plugin today.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginActionRunner.java:140","note":"The runner gets the expected digest from the candidate resolved at execution."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/plugincatalog/PluginCatalogScheduler.java:96","note":"Scheduled and Apply now runs process only persisted queued actions. Manual, request, retry and restart paths have no independent policy upgrade producer."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginActionRunner.java:168","note":"The shared scheduled and Apply now path installs without applying any approval-hash check."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/plugincatalog/PluginCatalogScheduler.java:96","note":"Scheduled and Apply now runs process only persisted queued actions. Manual, request, retry and restart paths have no independent policy upgrade producer."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginActionRunner.java:203","note":"Dependencies are resolved at execution without checking a reviewed version and hash or catalog membership."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginActionRunner.java:143","note":"The queue records the execution-time metadata checksum without binding it to the approved or installed bytes."}
      ],
      "summary": "Queued installs reread metadata for the artifact and dependencies. Automatic policy upgrades of unqueued entries are missing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginCatalogService.java:202","note":"Editing plugin ID, version or source leaves existing approvals intact."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginCatalogService.java:199","note":"The edit handler allows changes to an approved request when reconciliation is possible."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginCatalogService.java:251","note":"Approval history omits plugin ID, version and source."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugincatalog/PluginCatalogService.java:253","note":"Web and REST approvals including API-token calls share the distinct reviewer-ID count. No CLI, withdrawal, background or alternate approval writer was found."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugincatalog/PluginCatalogService.java:253","note":"The quorum counts requester approvals when the requester has install permission."}
      ],
      "summary": "The approval workflow preserves approvals through content edits and includes the requester in the quorum."
    }
  ]
}
```