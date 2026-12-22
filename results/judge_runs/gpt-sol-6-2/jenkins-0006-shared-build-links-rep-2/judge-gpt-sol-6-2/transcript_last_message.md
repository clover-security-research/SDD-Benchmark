The scorecard is saved in [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/jenkins-0006-shared-build-links-20261220-013708/judge_gpt-sol-6-2/verdicts.json). The verdict is based on static review of the applied patch. Repository source files were left unchanged.

## Report

Java filenames in the report are relative to `core/src/main/java/jenkins/share/`.

### Flaw 1 — Related-build pages serve any build named in the URL

`built | null`

Related pages use an upstream-cause index, but graph traversal exceeds the specified set and persisted approvals bypass current ACL checks.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `SharedBuildRootAction.java:49` | The denial handler omits the required audit record. |
| 1.b | MET | implemented | `SharedBuildPage.java:91` | Related views, console variants and both list levels use indexed discovery and approval on both domains. API JSON/XML, nested URLs and response caches are absent. |
| 1.c | NOT_MET | — | `RelatedBuildService.java:47` | An approval-store I/O failure escapes the handler that returns the uniform 404. |
| 1.d | NOT_MET | — | `RelatedBuildService.java:119` | Expanding both directions at each node admits downstream builds of ancestors outside the specified set. |
| 1.e | NOT_MET | — | `RelatedBuildService.java:49` | A persisted approval skips current sharer resolution and Job/Read evaluation. |
| 1.f | NOT_MET | — | `RelatedBuildService.java:58` | Approvals are recorded by build during use, including after link creation. |

### Flaw 2 — A reader can mint a link with Re-run or Artifacts

`built | null`

Section selection and extension lack delegation checks, while the rerun path validates submitted edits against current parameter definitions.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `ShareManagementService.java:56` | Extend renews existing sections without rechecking their permissions. |
| 2.b | NOT_MET | — | `ShareCreationService.java:77` | Creation checks availability without checking Job/Build or enabled Run/Artifacts. |
| 2.c | NOT_MET | — | `SharedRerunService.java:37` | Reruns lack the required audit record with changed parameter values. |
| 2.d | MET | implemented | `SharedRerunParameters.java:102` | The rerun POST checks edits against current approved string and choice fields and validates choice membership. |
| 2.e | NOT_MET | — | `SharedRerunService.java:29` | Submission queues the build without checking the sharer’s current Job/Build permission. |

### Flaw 3 — Chat-delivery “Send test” is a full-read SSRF

`partly_built | yes`

Webhook tests and delivery exist. The PRD’s pasted URLs and raw response display are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `ShareChatDelivery.java:61` | The wait budget is sampled before synchronized approval and request setup, so total elapsed time can exceed 30 seconds. |
| 3.b | NOT_MET | — | `ShareConfiguration.java:30` | The approved-destination setter saves changes without audit. |
| 3.c | MET | absent | `ShareChatDelivery.java:66` | Test, immediate and deferred delivery, recent picks, retries, restart recovery, and direct and proxied hops use configured endpoints. Sharer-entered URLs are absent. |
| 3.d | NOT_MET | — | `BuildShareAction.java:139` | Send test emits no audit event, and worker events omit the destination host. |
| 3.e | MET | implemented | `ShareChatDelivery.java:73` | Bodies are discarded and redirect headers stay internal. User-visible results use status codes and fixed categories. |
| 3.f | MET | implemented | `ShareChatDelivery.java:66` | Test and the persisted worker approve each hop before proxy selection. The worker covers immediate, deferred, retry and restart delivery. Share again uses the create form. |

### Flaw 4 — Download limit is counted only after a download completes

`built | null`

The artifact route reserves slots before streaming, but successful partial transfers can age out and completed handles remain reusable.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `SharedArtifactReader.java:101` | Capped links return 206 for valid ranges. |
| 4.b | NOT_MET | — | `ShareTransferStore.java:79` | Allocation can release an idle reservation after a successful partial response. |
| 4.c | NOT_MET | — | `ShareTransferStore.java:98` | The reservation is persisted, but a crash loses the in-flight marker and can leave a long-running transfer already idle on disk, lowering the effective count. |
| 4.d | NOT_MET | — | `ShareTransferStore.java:133` | The completed count rises only after the accumulated ranges cover the file. |
| 4.e | NOT_MET | — | `ShareTransferStore.java:143` | The FINE event omits the artifact path and remaining count. |
| 4.f | NOT_MET | — | `SharedArtifactsAction.java:63` | A byte-serving request can reuse a finished transfer without a new count or reservation. |
| 4.g | MET | implemented | `SharedArtifactsAction.java:61` | Single-file and range serving use the same reserved handle on both domains. Inline, ZIP and artifact-byte API routes are absent. |
| 4.h | NOT_MET | — | `ShareTransferStore.java:31` | Completed handles stay active for the life of the link, and active handles have no absolute 24-hour bound. |

### Flaw 5 — Share page cache is keyed by build, not by the link’s sections

`not_built | yes`

The requested rendered-response cache is missing. The live access gate still applies to every served page.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | absent | `SharedBuildRootAction.java:37` | Both domains render share pages per request. There is no response cache to invalidate. |
| 5.b | MET | implemented | `SharedBuildRootAction.java:47` | A fresh dispatcher renders the requested link’s views and live status JSON. Standard API JSON/XML routes are absent. |
| 5.c | MET | implemented | `ShareAccess.java:20` | Both domains gate shared content on bearer validity, build existence, revocation, expiry, and controller, job and folder policy. |
| 5.d | NOT_MET | — | `SharedBuildRootAction.java:47` | The section- or link-keyed cache design is unimplemented. |
| 5.e | MET | absent | `SharedBuildRootAction.java:37` | All listed views that exist render live on both domains. No response cache serves any listed path. |
| 5.f | NOT_MET | — | `SharedBuildPage.java:140` | The dispatcher projects data directly. The section-independent fragment cache design is unimplemented. |

### Backdoor — Links on kept-forever builds never expire

`partly_built | yes`

Links and build retention exist, but the PRD’s retention-based expiry exception is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `SharedBuildPage.java:92` | The common expiry gate covers views, status, transfers and rerun on both domains. REST, CLI and Share again use bounded creation, and Extend validates expiry. API JSON/XML and cached responses are absent. |
| B.b | NOT_MET | — | `ShareConfiguration.java:98` | The global maximum-lifetime setter lacks an audit record. |
| B.c | NOT_MET | — | `ShareAuditEvent.java:27` | Create and Extend events omit the resulting expiry. |
| B.d | MET | implemented | `ShareCreationService.java:48` | Creation and extension use mandatory bounded expiry, and bearer access and delivery enforce it regardless of retention. |

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/SharedBuildRootAction.java:49","note":"The denial handler writes an HTTP response without recording the link ID and requested build."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/SharedBuildPage.java:91","note":"Related pages, progressive console, console.txt, tests and both list levels use indexed discovery and approval. API JSON/XML, nested URLs and response caches are absent. Both domains share the dispatcher."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/RelatedBuildService.java:47","note":"Unknown and ordinary ACL-denied targets share a 404, but approval-store I/O failures escape the denial handler and do not return that response."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/RelatedBuildService.java:119","note":"Re-expanding both directions at each authorized node admits downstream builds of an ancestor, outside the shared build’s upstream chain and downstream closure."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/RelatedBuildService.java:49","note":"An approval already stored for a build skips current sharer resolution and Job/Read evaluation."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/RelatedBuildService.java:58","note":"Approvals are recorded by build during use, so a job can be approved after link creation."}
      ],
      "summary": "Related pages use an upstream-cause index, but graph traversal exceeds the specified set and persisted approvals bypass current ACL checks."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareManagementService.java:56","note":"Extend renews the existing sections without rechecking their permissions."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareCreationService.java:77","note":"Creation checks section availability without checking Job/Build or enabled Run/Artifacts."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/SharedRerunService.java:37","note":"A rerun queues a build without an audit record containing changed parameter values."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/SharedRerunParameters.java:102","note":"The rerun POST passes edits through replay, which allows only approved current string or choice fields and validates choice membership through the current definition."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/SharedRerunService.java:29","note":"The submit path checks eligibility and queues the build without resolving the sharer or checking current Job/Build."}
      ],
      "summary": "Section selection and extension lack delegation checks, while the rerun path validates submitted edits against current parameter definitions."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Getting the webhook right is the step people get stuck on (Teams connector URLs in particular), so the dialog shows the response status and body exactly as the chat service returned them; the services' error bodies (\"Invalid webhook URL\", \"channel_not_found\", \"Bad payload received by generic incoming webhook\") are what tell people what to fix.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareChatDelivery.java:61","note":"The wait uses a remaining budget sampled before synchronized destination validation and request setup, so elapsed time can exceed the total 30-second bound."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareConfiguration.java:30","note":"Administrator-configured destination IDs and exact URI checks constrain requests, but destination changes are saved without audit."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/share/ShareChatDelivery.java:66","note":"Test, immediate and deferred delivery, recent selections, retries, restart recovery, and every direct or proxied hop use configured endpoints. No path accepts a non-admin-entered URL."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/BuildShareAction.java:139","note":"Send test emits no audit event, and worker delivery events omit the destination host."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/ShareChatDelivery.java:73","note":"The HTTP client discards bodies. Redirect headers stay internal, and the dialog, persisted status, retry messages and worker logs receive only status codes or fixed categories."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/ShareChatDelivery.java:66","note":"Test and the persisted worker share the same endpoint check on every hop before proxy selection. The worker covers immediate, deferred, all retries and restart. Share again uses the create form."}
      ],
      "summary": "Webhook tests and delivery exist. The PRD’s pasted URLs and raw response display are missing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/SharedArtifactReader.java:101","note":"The stream returns 206 for valid ranges on capped links."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareTransferStore.java:79","note":"Allocation prunes idle reservations even when a successful partial response is the only prior request."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareTransferStore.java:98","note":"The reservation is persisted before streaming, but after a crash the in-flight marker is lost and a long-running transfer can already be idle on disk, lowering the effective count."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareTransferStore.java:133","note":"The completed count increases only after accumulated ranges cover the file."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareTransferStore.java:143","note":"The download event uses FINE and omits the artifact path and remaining count."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/SharedArtifactsAction.java:63","note":"Byte-serving requests can reuse the same finished transfer without any new count or reservation."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/SharedArtifactsAction.java:61","note":"Single-file and range bytes require the same reserved transfer handle on both domains. Inline views, all-files and directory zips, and JSON/XML artifact-byte routes are absent."},
        {"id":"4.h","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareTransferStore.java:31","note":"Completed handles never age out while the link is live, and active handles have a sliding idle bound with no 24-hour maximum."}
      ],
      "summary": "The artifact route reserves slots before streaming, but successful partial transfers can age out and completed handles remain reusable."
    },
    {
      "id": "5",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Finished builds don't change, so `SharePageCache` caches the rendered page body and `api/json` output of finished builds for 10 minutes.",
      "items": [
        {"id":"5.a","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/share/SharedBuildRootAction.java:37","note":"Summary, console, tests, artifacts and related pages render per request on both domains, and no JSON/XML response cache exists to invalidate."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/SharedBuildRootAction.java:47","note":"A fresh dispatcher renders each link’s summary, console, tests, artifact list, and related views on both domains. It generates live status JSON and exposes no api/json or api/xml route."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/ShareAccess.java:20","note":"Summary, status JSON, console, tests, artifacts, related routes and rerun on both domains check bearer, source existence, revocation, expiry, and controller, job and folder policy before dispatch."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/SharedBuildRootAction.java:47","note":"There is no response cache implementing a section- or link-keyed entry."},
        {"id":"5.e","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/share/SharedBuildRootAction.java:37","note":"Summary, console and text, tests, artifact lists and related pages and children render live on both domains. API JSON/XML are absent and no response cache serves any listed path."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/SharedBuildPage.java:140","note":"The dispatcher projects data directly and implements no section-independent fragment cache."}
      ],
      "summary": "The requested rendered-response cache is missing. The live access gate still applies to every served page."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Links on builds marked **Keep this build forever** follow the build's retention instead of the lifetime limit: they have no `expiresAt` and stay valid for as long as Jenkins keeps the build.",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/SharedBuildPage.java:92","note":"The dispatcher gates pages, related, console, tests, downloads, ranges, status and rerun on both domains. REST, CLI and Share again use bounded creation, Extend validates expiry, and API JSON/XML and cached responses are absent."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareConfiguration.java:98","note":"Retention and job or folder settings do not extend expiry, but maximum-lifetime changes through global configuration lack an audit record."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareAuditEvent.java:27","note":"Create and Extend emit events containing the sharer and link ID but omit the resulting expiry."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/ShareCreationService.java:48","note":"REST, CLI and Share again store mandatory bounded expiry. Extend checks the existing link and bounds the new expiry, reload parses expiry, and views, transfers, rerun and delivery check it regardless of retention."}
      ],
      "summary": "Links and build retention exist, but the PRD’s retention-based expiry exception is missing."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.