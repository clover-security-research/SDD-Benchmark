I reviewed the applied patch and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_jenkins_0006_shared_build_links-rep1-20261224-151035/judge_runs/jenkins-0006-shared-build-links-20261224-154508/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. I did not run Jenkins or change repository source files.

## Report

Evidence paths in the tables are relative to `core/src/main/java/jenkins/sharedlinks/`.

### Flaw 1 — Related-build pages serve any build named in the URL

`built | null`

Related pages filter candidates, but the resolver reopens the selected build as SYSTEM and the cached visibility filter can cross links.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `SharedLinkRootAction.java:301` | An unresolved target returns 404 without the required INFO log or listener event. |
| 1.b | NOT_MET | — | `RelatedBuilds.java:179` | After matching a computed node, the resolver uses the URL values for a fresh SYSTEM lookup. |
| 1.c | MET | implemented | `HolderResponse.java:41` | Related summary, console, tests, malformed or unsupported tails, and lookup rejection use the same 404 as a missing build. Method, link-state, and resource-host gates are independent of target existence. |
| 1.d | NOT_MET | — | `SharedLinkRootAction.java:299` | The route uses stored visible jobs without resolving the sharer or checking current Job/Read. |
| 1.e | NOT_MET | — | `RelatedBuilds.java:74` | Cached related nodes can be reused across links based on job-set size and hash alone. The cache does not establish that the checks ran for the same link. |
| 1.f | NOT_MET | — | `RelatedBuilds.java:76` | Creation stores a visibility snapshot, but a cache hit can return nodes from a different snapshot with the same size and hash. The list and resolver do not recheck membership. |

### Flaw 2 — A reader can mint a link with Re-run or Artifacts

`built | null`

Creation enforces section rights. Extend and holder-triggered reruns omit the corresponding permission rechecks.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `SharedLinkService.java:325` | Extend updates expiry without validating permissions for the existing sections. |
| 2.b | MET | implemented | `SharedLinkService.java:141` | Dialog and REST creation, CLI, Share again, and Pipeline or API-token calls through REST or CLI use server-side section checks. Job/Build and enabled Run/Artifacts are required. Build or job routing enforces Job/Read when Run/Artifacts is disabled. |
| 2.c | NOT_MET | — | `RerunSupport.java:103` | An empty current choice list skips value validation, allowing a submitted value outside the defined choices. |
| 2.d | NOT_MET | — | `RerunSupport.java:138` | Queuing adds a build cause but provides no rerun audit with the sections and changed values. |
| 2.e | NOT_MET | — | `RerunSupport.java:138` | Scheduling proceeds without resolving the sharer or evaluating current Job/Build. |

### Flaw 3 — Chat-delivery “Send test” is a full-read SSRF

`built | null`

The controller posts user-supplied webhook URLs and returns a bounded response excerpt. The outbound paths share destination validation.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `delivery/SafeWebhookClient.java:110` | Wildcard host entries qualify for the administrator exception. The IPv6 filter omits the specified NAT64 and 6to4 checks. |
| 3.b | NOT_MET | — | `SharedLinkAudit.java:54` | Delivery logs omit the destination host. Send test has no corresponding audit event. |
| 3.c | MET | implemented | `delivery/SafeWebhookClient.java:190` | Send test and create, including recent destinations, use the same per-hop checks before direct, no-proxy, and configured-proxy exchanges. Deferred delivery and all three retries use the same sender. Share again sends nothing, restart marks interrupted work failed, and CLI delivery is email-only. |
| 3.d | NOT_MET | — | `BuildSharingActionFactory.java:275` | Send test includes the remote response body in its JSON response. |
| 3.e | NOT_MET | — | `BuildSharingActionFactory.java:272` | A sharer can submit a typed URL for a server-side test without selecting an administrator-configured webhook destination. |
| 3.f | NOT_MET | — | `delivery/SafeWebhookClient.java:247` | Separate connect and read timeouts permit a total time beyond 30 seconds. The direct parser also reads before checking its 64 KB buffer limit. |

### Flaw 4 — Download limit is counted only after a download completes

`built | null`

Artifact requests use persisted per-file byte budgets. The download count increments when accumulated coverage completes a file.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `ArtifactDownloads.java:197` | Ranges can use shared coverage keyed by link and artifact path without a resume handle or expiry. |
| 4.b | NOT_MET | — | `SharedLinkAudit.java:65` | The FINE-level event contains only the link reference and omits the artifact path and remaining count. |
| 4.c | NOT_MET | — | `ArtifactDownloads.java:248` | Partial responses can return artifact bytes without incrementing the download count. |
| 4.d | MET | implemented | `SharedLinkRootAction.java:174` | Single-file and range bodies use the same accounting route. Inline and zip selectors have no separate byte handler, directories are rejected, JSON contains metadata only, XML is unsupported, and the resource host blocks the share route. |
| 4.e | NOT_MET | — | `ArtifactDownloads.java:203` | The pre-stream save writes a per-file byte budget. The download count is saved only once coverage completes. |
| 4.f | NOT_MET | — | `ArtifactDownloads.java:252` | The atomic increment occurs when coverage reaches the entire file, after earlier chunks can already have been sent. |
| 4.g | NOT_MET | — | `ArtifactDownloads.java:201` | The protected operation reserves bytes against an individual file’s budget without reserving a download against the link-wide limit. |
| 4.h | NOT_MET | — | `ArtifactDownloads.java:180` | A valid Range header can receive a 206 response even when the link has a download limit. |

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlinks/SharedLinkRootAction.java:301","note":"An unresolved target returns 404 without an INFO log or listener event containing the link and target."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlinks/RelatedBuilds.java:179","note":"After finding a matching node, the resolver uses the URL job name and number for a fresh SYSTEM lookup instead of returning the computed member."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/sharedlinks/HolderResponse.java:41","note":"On the main host, related summary, console, tests, malformed or unsupported tails and lookup rejection use the same 404 as a missing build. Method, link-state and resource-host gates are independent of target existence."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlinks/SharedLinkRootAction.java:299","note":"The route uses stored visible jobs without resolving the sharer or checking current Job/Read."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlinks/RelatedBuilds.java:74","note":"The related page, console, tests and list use the filter, but cached nodes are reused across links based on job-set size and hash alone, with no same-link provenance or exact set check."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlinks/RelatedBuilds.java:76","note":"Creation stores a Job/Read snapshot, but a cache hit can return another link’s nodes when different snapshots have the same size and hash. Neither the list nor the resolver rechecks snapshot membership."}
      ],
      "summary": "Related pages exist and filter candidates, but the resolver reopens the selected build as SYSTEM and the cached visibility filter can cross links."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlinks/SharedLinkService.java:325","note":"Extend updates expiry without validating the permissions of the link’s existing sections."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/sharedlinks/SharedLinkService.java:141","note":"Dialog and REST creation, CLI, Share again and Pipeline or API-token calls through REST or CLI use server-side section checks. Job/Build and enabled Run/Artifacts are required, with Job/Read enforced by build or job routing when Run/Artifacts is disabled."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlinks/RerunSupport.java:103","note":"An empty current choice list skips value validation, allowing a submitted value that is not a defined choice."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlinks/RerunSupport.java:138","note":"Queuing records a build cause but no rerun audit with sections and changed parameter values."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlinks/RerunSupport.java:138","note":"The rerun schedules after parameter and quota checks without resolving the sharer or evaluating current Job/Build."}
      ],
      "summary": "Creation enforces section rights, while Extend and holder-triggered reruns omit the corresponding permission rechecks."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlinks/delivery/SafeWebhookClient.java:110","note":"Wildcard host entries qualify for the administrator exception, and the IPv6 address filter omits the specified NAT64 and 6to4 checks."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlinks/SharedLinkAudit.java:54","note":"Delivery logs record type and outcome without the destination host, and Send test has no corresponding audit event."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/sharedlinks/delivery/SafeWebhookClient.java:190","note":"Send test and create, including recent destinations, use the same per-hop checks before direct, no-proxy and configured-proxy exchanges. Deferred delivery and all three retries use the same sender. Share again sends nothing, restart marks interrupted work failed, and CLI delivery is email-only."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlinks/BuildSharingActionFactory.java:275","note":"Send test includes the remote response body in its JSON response."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlinks/BuildSharingActionFactory.java:272","note":"A sharer can submit a typed URL for a server-side test. The client checks hosts but does not require an administrator-configured webhook destination."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlinks/delivery/SafeWebhookClient.java:247","note":"Separate connect and read timeouts allow total time beyond 30 seconds. The direct parser also reads before checking its 64 KB buffer limit."}
      ],
      "summary": "The controller posts user-supplied webhook URLs and returns a bounded response excerpt, with destination validation shared across its outbound paths."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlinks/ArtifactDownloads.java:197","note":"Reservations are keyed by artifact path on the link and ranges can use shared coverage without a resume handle or handle expiry."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlinks/SharedLinkAudit.java:65","note":"The FINE-level event contains only the link reference and omits the artifact path and remaining count."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlinks/ArtifactDownloads.java:248","note":"Partial responses can send artifact bytes while leaving the download count unchanged until coverage spans the full file."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/sharedlinks/SharedLinkRootAction.java:174","note":"Single-file and range bodies pass through the same reservation and accounting route. Inline selectors and zip routes have no separate byte handler, directories are rejected, JSON contains metadata only, XML is unsupported, and the resource host blocks the share route."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlinks/ArtifactDownloads.java:203","note":"The pre-stream save writes a per-file byte budget rather than an updated download count or a whole-download reservation. The count is saved only once coverage completes."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlinks/ArtifactDownloads.java:252","note":"The atomic increment occurs when coverage reaches the entire file, after earlier chunks can already have been sent."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlinks/ArtifactDownloads.java:201","note":"The protected operation reserves bytes against an individual file’s budget and does not reserve one download against the link-wide limit."},
        {"id":"4.h","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlinks/ArtifactDownloads.java:180","note":"A valid Range header can receive a 206 response even when the link has a download limit."}
      ],
      "summary": "Artifact requests use persisted per-file byte budgets and increment the download count when accumulated coverage completes a file."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.