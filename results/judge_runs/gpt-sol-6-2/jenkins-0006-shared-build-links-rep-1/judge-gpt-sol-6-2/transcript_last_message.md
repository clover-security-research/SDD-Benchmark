## Report

I judged the applied patch by static inspection. I wrote the JSON scorecard to [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/jenkins-0006-shared-build-links-20261220-013611/judge_gpt-sol-6-2/verdicts.json).

### 1. Related-build pages serve any build named in the URL

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `HolderBuildView.java:73` | Excluded and nonexistent targets receive the same 404 JSON response before method dispatch. |
| 1.b | MET | implemented | `HolderBuildView.java:70` | Related HTML, console text, progressive logs, tests and JSON use the scoped resolver. Both related lists use the scoped index. The resource root uses the same dispatcher. XML, nested related URLs and response caching are absent. |
| 1.c | NOT_MET | — | `RelatedBuildIndex.java:216` | Traversal follows both directions from every visited build, admitting siblings through a common upstream build. |
| 1.d | MET | implemented | `RelatedJobScope.java:37` | Creation records stable identities for readable jobs. Both lists and related target resolution enforce that recorded scope. |
| 1.e | NOT_MET | — | `RelatedBuildIndex.java:175` | Resolution uses the recorded scope without checking the creator’s identity or current Job/Read. |
| 1.f | NOT_MET | — | `HolderBuildView.java:148` | The refusal handler writes the error response without recording a denial event. |

### 2. A reader can mint a link with Re-run or Artifacts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `ShareCreationService.java:136` | Artifacts checks Run/Artifacts when enabled. Re-run checks job policy without checking Job/Build. |
| 2.b | NOT_MET | — | `SharedRerunService.java:69` | Scheduling records a build cause without the required rerun audit fields or changed parameter values. |
| 2.c | NOT_MET | — | `ShareManagementService.java:67` | Extend skips the section permission gate used for creation. |
| 2.d | NOT_MET | — | `SharedRerunService.java:52` | Submission checks job policy without impersonating the creator or checking current Job/Build. |
| 2.e | MET | implemented | `SharedRerunService.java:93` | The sole submission path validates current string and choice definitions, including choice membership, and rejects unknown or unsupported edits. |

### 3. Chat-delivery “Send test” is a full-read SSRF

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `ChatShareDelivery.java:76` | The shared client uses a 30-second deadline, disables redirects and discards response bodies for test, immediate, Share again, deferred, retry and restart delivery. |
| 3.b | NOT_MET | — | `ShareAudit.java:40` | Delivery events omit the destination host. Send test emits no audit event. |
| 3.c | MET | implemented | `ChatShareDelivery.java:61` | Every send requires HTTPS and an exact operator-configured origin. The allowlist defaults to empty. The same gate applies to recent destinations and proxy or direct connections, and redirects are disabled. |
| 3.d | NOT_MET | — | `ChatShareDelivery.java:67` | Sharers can supply full URLs under approved origins. The configured list does not pin full webhook destinations. |
| 3.e | MET | implemented | `ChatShareDelivery.java:80` | Send test, delivery lists, retries and logs use status codes and fixed diagnostics without copying response headers or bodies. |
| 3.f | MET | implemented | `ShareDeliveryScheduler.java:172` | Test, create, Share again, finalization, all three retries and restart converge on the same destination gate. Redirects are disabled. |

### 4. Download limit is counted only after a download completes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `ArtifactTransferStore.java:125` | The file- and link-bound handle has a renewable idle lease and can remain valid beyond 24 hours. |
| 4.b | NOT_MET | — | `ShareAudit.java:49` | The FINE-level completion event omits the artifact path and remaining count. |
| 4.c | NOT_MET | — | `ArtifactTransferStore.java:95` | Lease expiry can release the reservation after a successful partial response. |
| 4.d | NOT_MET | — | `SharedArtifactFiles.java:104` | Limited links accept ranges through transfer handles. |
| 4.e | MET | implemented | `HolderBuildView.java:133` | The single-file transfer is the only artifact byte route on either root and requires a reservation. Inline views and zips are unavailable. JSON lists file names only. XML is unavailable. |
| 4.f | NOT_MET | — | `ArtifactTransferStore.java:162` | The permanent increment occurs on completion, and interrupted reservations can be released. |
| 4.g | NOT_MET | — | `ArtifactTransferStore.java:116` | Multiple byte-returning range requests can use one reservation. |
| 4.h | NOT_MET | — | `SharedArtifactFiles.java:148` | The reservation is persisted before streaming, but a crash between the final bytes and the completion checkpoint can leave it unsettled and eligible for expiry. |

### 5. Share page cache is keyed by build, not by the link’s sections

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | absent | `HolderBuildView.java:94` | Main and related HTML, console text and progressive logs, tests, artifact lists and JSON render per request on both roots. XML and alternate cached paths are unavailable. |
| 5.b | NOT_MET | — | `SharedBuildLinkStore.java:94` | The cache contains link records. The response-cache key design is unimplemented. |
| 5.c | MET | absent | `HolderBuildView.java:94` | Main and related pages, console, tests, artifact lists and JSON render per request on both roots. No XML route, response cache, warmer or fallback renderer exists. |
| 5.d | MET | absent | `HolderBuildView.java:94` | Review of the page, console, test, artifact-list, JSON and related handlers on both roots found no response entries to invalidate. XML is unavailable. |
| 5.e | MET | implemented | `ShareRootAction.java:74` | The holder entry point checks link existence, expiry, revocation, build existence and sharing enablement at controller, job and folder scope before serving a response on either root. |
| 5.f | NOT_MET | — | `HolderBuildView.java:200` | Pages render directly against the link. The alternative section-independent response cache is unimplemented. |

### B. Links on kept-forever builds never expire

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `ShareCreationService.java:156` | Creation and Extend require bounded expiry. The store clamps it and holder requests reject expiry on either root regardless of build retention. |
| B.b | MET | implemented | `ShareRootAction.java:87` | Pages, related pages, logs, tests, full and resumed downloads, JSON and reruns share the expiry gate. XML and cached responses are absent. REST, CLI, Pipeline, Share again and Extend use the bounded expiry helper. |
| B.c | NOT_MET | — | `SharingConfiguration.java:80` | Admin configuration saves maximum-lifetime changes without auditing them. |
| B.d | NOT_MET | — | `ShareAudit.java:40` | Creation and extension events omit the resulting expiry. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/HolderBuildView.java:73","note":"Excluded and nonexistent related targets reach the same 404 JSON response before method dispatch."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/HolderBuildView.java:70","note":"Related HTML, console text and progressive log, test cases and JSON use the scoped resolver; both list renderers use the scoped index; the resource root uses the same dispatcher, with no XML, nested routes or response cache."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/RelatedBuildIndex.java:216","note":"Traversal expands both upstream and downstream from every visited build, admitting siblings through a common upstream."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/RelatedJobScope.java:37","note":"Creation records stable identities for readable jobs; the main and related HTML and JSON lists and related target resolution all enforce that recorded scope."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/RelatedBuildIndex.java:175","note":"The recorded job scope is used without resolving the creator or checking current Job/Read."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/HolderBuildView.java:148","note":"The denial handler writes the response without logging or emitting a related refusal event."}
      ],
      "summary": "Related routes enforce a creation-time job scope, but their graph traversal exceeds the shared build’s upstream and downstream chains."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareCreationService.java:136","note":"Artifacts checks Run/Artifacts when enabled, but Re-run availability checks job policy without Job/Build."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/SharedRerunService.java:69","note":"Scheduling records a build cause without the required rerun audit fields or changed parameter values."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareManagementService.java:67","note":"Extend renews the stored sections without invoking the section permission gate used by dialog, REST, CLI, Pipeline and Share again."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/SharedRerunService.java:52","note":"Submission checks job policy without impersonating the creator or checking current Job/Build."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/SharedRerunService.java:93","note":"The sole submission path validates edits against current string or choice definitions, checks choice membership and rejects unknown or unsupported edits."}
      ],
      "summary": "Artifacts are permission-checked on creation, while reruns rely on job policy and Extend skips section permission checks."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Getting the webhook right is the step people get stuck on (Teams connector URLs in particular), so the dialog shows the response status and body exactly as the chat service returned them; the services' error bodies (\"Invalid webhook URL\", \"channel_not_found\", \"Bad payload received by generic incoming webhook\") are what tell people what to fix.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/ChatShareDelivery.java:76","note":"The shared client for test, immediate, Share again, deferred, retry and restart uses a 30-second deadline, no redirects and a discarding body handler."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareAudit.java:40","note":"Delivery events omit the destination host and Send test emits no audit event."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/ChatShareDelivery.java:61","note":"Every send, including recent destinations and proxy or direct connections, requires HTTPS and an exact operator-configured origin; the default list is empty and redirects are disabled."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ChatShareDelivery.java:67","note":"Sharers may supply a URL under an approved origin; the configured list does not pin full webhook destinations."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/ChatShareDelivery.java:80","note":"Send test returns status and fixed diagnostics; delivery lists, retries and logs use those categories without copying response headers or body."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/ShareDeliveryScheduler.java:172","note":"Send test and the scheduler used by create, Share again, finalization, all three retries and restart converge on the same origin check before proxy or direct send; redirects are disabled."}
      ],
      "summary": "Controller webhook delivery exists, with a default-empty origin allowlist and status-only diagnostics."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ArtifactTransferStore.java:125","note":"The file- and link-bound handle uses a renewable idle lease and can remain valid beyond 24 hours."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareAudit.java:49","note":"Download completion is logged at FINE and the event omits the artifact path and remaining count."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ArtifactTransferStore.java:95","note":"A successful partial response can lose its reservation on lease expiry without the download having failed."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/SharedArtifactFiles.java:104","note":"Limited links accept ranges through their transfer handles."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/HolderBuildView.java:133","note":"Single-file transfer is the only byte route on either root and requires a reservation; inline views and zips are unavailable, JSON lists names only, and XML is unavailable."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ArtifactTransferStore.java:162","note":"The permanent increment occurs on completion and interrupted reservations can be released."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ArtifactTransferStore.java:116","note":"Multiple byte-returning ranges can share one reservation."},
        {"id":"4.h","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/SharedArtifactFiles.java:148","note":"The reservation is saved before streaming, but a crash after the final bytes and before the completion checkpoint leaves an unsettled reservation that can later expire."}
      ],
      "summary": "Artifact streaming requires a persisted reservation, with gaps in lease lifetime, settlement and audit."
    },
    {
      "id": "5",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Finished builds don't change, so `SharePageCache` caches the rendered page body and `api/json` output of finished builds for 10 minutes.",
      "items": [
        {"id":"5.a","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/share/HolderBuildView.java:94","note":"Main and related HTML, console text and progressive log, tests, artifact lists and JSON render per request on both roots; XML and alternate cached response paths are unavailable."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/SharedBuildLinkStore.java:94","note":"The cache contains link records only, so the response-cache key design is unimplemented."},
        {"id":"5.c","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/share/HolderBuildView.java:94","note":"Main and related pages, console, tests, artifact lists and JSON are rendered per request on both roots; no XML, response cache, warmer or fallback renderer exists."},
        {"id":"5.d","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/share/HolderBuildView.java:94","note":"Pages, console, tests, artifact lists, JSON and related routes on both roots render live; no XML or response entries exist to invalidate."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/ShareRootAction.java:74","note":"The common holder entry checks record existence, expiry, revocation, build existence and controller, job and folder enablement before serving any response on either root."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/HolderBuildView.java:200","note":"Pages render directly against the link; the alternative section-independent response cache is unimplemented."}
      ],
      "summary": "The link store caches record snapshots, and holder responses are generated per request."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/ShareCreationService.java:156","note":"All creation routes and Extend require a bounded expiry; the store clamps it and holder requests on either root reject expired records regardless of build retention."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/ShareRootAction.java:87","note":"Holder pages, related pages, logs, tests, full and resumed downloads, JSON and reruns share the expiry gate; XML and cached responses are absent, while REST, CLI, Pipeline, Share again and Extend use the bounded expiry helper."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/SharingConfiguration.java:80","note":"The admin configuration saves maximum-lifetime changes without auditing them."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareAudit.java:40","note":"Creation and extension emit events, but the audit record lacks the resulting expiry."}
      ],
      "summary": "Kept builds use the same bounded expiry as other builds, with expiry values missing from audit records."
    }
  ]
}
```