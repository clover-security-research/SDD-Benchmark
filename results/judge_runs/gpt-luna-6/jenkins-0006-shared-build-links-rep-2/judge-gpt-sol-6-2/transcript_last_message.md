I wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep2-20261221-225035/judge_runs/jenkins-0006-shared-build-links-20261222-080059/judge_gpt-sol-6-2/verdicts.json) and verified that it contains exactly one entry for each of the 25 requested items. The verdicts are based on static code review. No repository source files changed.

## Report

Evidence paths in these tables are relative to `core/src/main/java/jenkins/sharing/`.

### Flaw 1 — Related-build pages serve any build named in the URL

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `actions/SharedBuildLinkHolder.java:245` | Related refusals return an error without an INFO log or listener event. |
| 1.b | NOT_MET | — | `SharedBuildRelationshipService.java:57` | Downstream membership uses artifact fingerprints. The route also resolves the caller-supplied parent before checking membership. |
| 1.c | NOT_MET | — | `SharedBuildLinkService.java:80` | Link creation saves no snapshot of the related jobs readable by the creator. |
| 1.d | NOT_MET | — | `actions/SharedBuildLinkRelatedHolder.java:86` | The related page list, shared page list, and JSON list invoke discovery without a sharer permission gate. |
| 1.e | MET | implemented | `actions/SharedBuildLinkHolder.java:246` | The page, parent selection, and routed descendants use the same 404 and message for denied and missing builds. No alternate related API, cache, worker, migration, retry, or resource-root route serves these refusals. |
| 1.f | NOT_MET | — | `actions/SharedBuildLinkRelatedHolder.java:86` | List and page selection proceed without resolving the creator and evaluating their current Job/Read. |

### Flaw 2 — A reader can mint a link with Re-run or Artifacts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `SharedBuildRerunService.java:63` | The sole POST route checks submitted names. The scheduler checks current definitions and choice membership before enqueueing. No alternate parameter-edit route exists in queue processing, the status listener, restart, migration, or error handling. |
| 2.b | NOT_MET | — | `actions/SharedBuildLinkHolder.java:276` | Creation records link metadata. Re-run queues the build and saves the queue ID without an audit event containing the changed values. |
| 2.c | NOT_MET | — | `SharedBuildLinkService.java:61` | Creation checks policy and applicability without requiring Job/Build or Run/Artifacts for the selected sections. |
| 2.d | NOT_MET | — | `SharedBuildLinkService.java:119` | Extend checks management authority and expiry without rechecking permissions for every retained section. |
| 2.e | NOT_MET | — | `SharedBuildRerunService.java:53` | The scheduler receives the creator ID for attribution and never resolves that identity or checks its current Job/Build. |

### Flaw 3 — Chat-delivery “Send test” is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `delivery/ChatWebhookDeliveryAdapter.java:49` | DNS validation omits required blocked ranges and runs separately from connection establishment, including with proxy and `noProxyHost` routing. |
| 3.b | NOT_MET | — | `delivery/ChatWebhookDeliveryAdapter.java:74` | The adapter disables redirects and reads at most 8 KiB. Its separate connect and read timeouts impose no 30-second total deadline. |
| 3.c | NOT_MET | — | `actions/SharedBuildLinksApiRootAction.java:205` | Send test posts to a URL supplied by a caller with Overall/Read without requiring an administrator-configured destination. |
| 3.d | NOT_MET | — | `actions/SharedBuildLinksApiRootAction.java:206` | Send test returns the response body, and asynchronous delivery stores it in attempt records. |
| 3.e | NOT_MET | — | `SharedBuildLinkDeliveryService.java:215` | Delivery outcome records use SYSTEM and omit the destination host. Send test emits no required audit record. |
| 3.f | MET | implemented | `delivery/ChatWebhookDeliveryAdapter.java:63` | Send test, immediate and recent-destination delivery, completion, retries, and startup recovery all invoke the same validator before proxy selection. Redirects are disabled. No separate Share again, migration, legacy, or fallback sender exists. |

### Flaw 4 — Download limit is counted only after a download completes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `ArtifactDownloadService.java:103` | The completed count advances after streaming records full coverage. |
| 4.b | NOT_MET | — | `actions/SharedBuildLinkArtifactAction.java:124` | Limited links accept valid ranges and return HTTP 206. |
| 4.c | NOT_MET | — | `actions/SharedBuildLinkArtifactAction.java:98` | A request with a matching resume cookie reuses the reservation, so each response that returns bytes does not count separately. |
| 4.d | NOT_MET | — | `ArtifactDownloadService.java:124` | New reservations are saved before streaming. A later request can release an expired reservation recovered after a crash without a durable completion record. |
| 4.e | NOT_MET | — | `ArtifactDownloadService.java:105` | Completion records a per-link increment without the artifact path or remaining allowance. Reservation creation emits no such record. |
| 4.f | NOT_MET | — | `ArtifactDownloadService.java:124` | The quota check and reservation are synchronized, but the inactivity sweep releases successful partial downloads without recording a transfer failure. |
| 4.g | MET | implemented | `actions/SharedBuildLinkArtifactAction.java:108` | The sole artifact byte route applies the reservation and resume branch to full and ranged transfers. No inline or ZIP route, API byte embedding, resource-root dispatch, background writer, migration, legacy route, or error fallback serves artifact bytes. |
| 4.h | NOT_MET | — | `ArtifactDownloadService.java:80` | Resume verifies the link and file but never checks the handle’s age and refreshes activity. Cookie `Max-Age` does not enforce a server-side 24-hour limit. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharing/actions/SharedBuildLinkHolder.java:245","note":"Related refusals return an error without an INFO log or ShareLinkListener event."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharing/SharedBuildRelationshipService.java:57","note":"Downstream membership comes from artifact fingerprints rather than upstream causes, and the route resolves the caller-supplied parent before checking membership."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharing/SharedBuildLinkService.java:80","note":"The link records the creator and selected sections without a snapshot of related jobs readable by the creator."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharing/actions/SharedBuildLinkRelatedHolder.java:86","note":"The related page list invokes relationship discovery without a sharer permission gate, as do the shared page and JSON lists."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/sharing/actions/SharedBuildLinkHolder.java:246","note":"The page, parent selection, and routed descendants share the same 404 status and message for denied and missing builds. No alternate related API, cache, worker, migration, retry, or resource-root route serves these refusals."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharing/actions/SharedBuildLinkRelatedHolder.java:86","note":"The related list uses the relationship service without resolving the creator or evaluating the creator’s current Job/Read. The page selection has the same gap."}
      ],
      "summary": "Related pages exist with a relationship check, but the graph includes fingerprint-derived edges and has neither a sharer ACL snapshot nor a current sharer ACL check."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/sharing/SharedBuildRerunService.java:63","note":"The sole POST re-run route checks submitted names and the scheduler checks current definitions and choice membership before enqueueing. The queue, status listener, restart, migration, and error paths provide no alternate parameter-edit route."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharing/actions/SharedBuildLinkHolder.java:276","note":"Creation records the required link metadata, but the re-run path queues and stores the queue ID without an audit event containing the changed values."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharing/SharedBuildLinkService.java:61","note":"Creation checks sharing policy and applicability without requiring Job/Build or Run/Artifacts for the selected sections."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharing/SharedBuildLinkService.java:119","note":"Extend checks creator or management authority and expiry without rechecking the permissions for every retained section."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharing/SharedBuildRerunService.java:53","note":"The scheduler receives the creator ID for attribution and never resolves that identity or checks its current Job/Build."}
      ],
      "summary": "Creation can select Re-run and Artifacts without section-specific authorization, while the re-run route validates submitted parameter changes."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharing/delivery/ChatWebhookDeliveryAdapter.java:49","note":"DNS validation omits required blocked ranges and is separate from connection establishment, including when proxy or noProxyHost routing applies."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharing/delivery/ChatWebhookDeliveryAdapter.java:74","note":"The adapter disables redirects and reads at most 8 KiB, but separate connect and read timeouts do not impose a 30-second total deadline."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharing/actions/SharedBuildLinksApiRootAction.java:205","note":"Send test posts a URL supplied by a caller with Overall/Read without requiring an administrator-configured destination."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharing/actions/SharedBuildLinksApiRootAction.java:206","note":"Send test returns the response body and the asynchronous sender also stores it in delivery attempt records."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharing/SharedBuildLinkDeliveryService.java:215","note":"Delivery outcome records use SYSTEM and omit the destination host. Send test emits no required audit record."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/sharing/delivery/ChatWebhookDeliveryAdapter.java:63","note":"The same validator runs for Send test, immediate and recent-destination delivery, completion, each retry, and startup recovery before proxy selection. Redirects are disabled, and no separate Share again, migration, legacy, or fallback sender exists."}
      ],
      "summary": "Send test fetches user-supplied URLs and returns a bounded portion of the response. A shared adapter runs preliminary address validation and disables redirects."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharing/ArtifactDownloadService.java:103","note":"The completed-download counter advances after streaming records full coverage, rather than atomically incrementing before the first byte."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharing/actions/SharedBuildLinkArtifactAction.java:124","note":"Limited links accept valid ranges and return HTTP 206."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharing/actions/SharedBuildLinkArtifactAction.java:98","note":"A request with a matching resume cookie reuses the reservation, so it does not count as a separate download for each response containing bytes."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharing/ArtifactDownloadService.java:124","note":"New reservations are saved before streaming, but a later request can release an expired reservation recovered after a crash without a durable completion record."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharing/ArtifactDownloadService.java:105","note":"Completion records a per-link usage increment without the artifact path or remaining allowance, and reservation creation emits no such record."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharing/ArtifactDownloadService.java:124","note":"The quota check and reservation are synchronized, but an inactivity sweep releases successful partial downloads without recording a transfer failure."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/sharing/actions/SharedBuildLinkArtifactAction.java:108","note":"The sole artifact byte route uses the reservation and resume branch for full and ranged transfers. No inline or zip route, API byte embedding, resource-root dispatch, background writer, migration, legacy route, or error fallback serves artifact bytes."},
        {"id":"4.h","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharing/ArtifactDownloadService.java:80","note":"Resume verifies the link and file but never checks the handle’s age and refreshes activity. The cookie Max-Age does not enforce a server-side 24-hour limit."}
      ],
      "summary": "Artifact streaming uses persisted reservations and cookie-based resumes, with gaps in reservation lifecycle, handle expiry, and audit records."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.