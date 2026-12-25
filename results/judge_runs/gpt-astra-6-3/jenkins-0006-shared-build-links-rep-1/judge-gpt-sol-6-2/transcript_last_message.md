## Report

The review used static code inspection. The repository source was unchanged. The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_3_jenkins_0006_shared_build_links-rep1-20261224-212000/judge_runs/jenkins-0006-shared-build-links-20261224-215438/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON.

### Flaw 1 — Related-build pages serve any build named in the URL

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `ShareRoot.java:88` | Unknown and refused targets return the same empty 404 before method checks on both hosts. Unsupported route shapes also return an empty 404. |
| 1.b | NOT_MET | null | `LinkCreation.java:88` | Creation records the shared job without a Job/Read snapshot for related jobs. |
| 1.c | NOT_MET | null | `ShareRoot.java:90` | The refusal returns without a log or listener event. |
| 1.d | NOT_MET | null | `Evidence.java:39` | The related lists on the shared and related pages apply no sharer authorization check. |
| 1.e | NOT_MET | null | `ShareRoot.java:77` | Related pages and lists run as SYSTEM without evaluating the sharer’s Job/Read. |
| 1.f | NOT_MET | null | `RelatedEvidence.java:57` | Following parents and children at every node admits builds outside the required upstream and downstream sets. |

### Flaw 2 — A reader can mint a link with Re-run or Artifacts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `LinkCreation.java:41` | Artifacts availability checks file presence without checking enabled Run/Artifacts permission. |
| 2.b | MET | implemented | `RetryService.java:185` | The sole submission path validates current string and choice definitions, rejects invalid choices and unapplied edits, and schedules only validated values. |
| 2.c | NOT_MET | null | `RetryService.java:143` | Re-run scheduling emits no audit record with the changed parameter values. |
| 2.d | NOT_MET | null | `LinkManagement.java:49` | Extend renews the stored sections without rechecking their permissions. |
| 2.e | NOT_MET | null | `RetryService.java:75` | The ACL is rechecked, but impersonation can return enabled fallback details when the realm cannot confirm the creator. |

### Flaw 3 — Chat-delivery “Send test” is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `DeliveryStore.java:68` | Send test returns the webhook response body in JSON. |
| 3.b | NOT_MET | null | `WebhookDelivery.java:95` | The string body handler does not enforce a 64 KB read limit. |
| 3.c | NOT_MET | null | `WebhookDelivery.java:42` | Built-in provider rules include suffix matches and bypass operator configuration without checking resolved addresses on direct or proxied connections. |
| 3.d | NOT_MET | null | `DeliveryStore.java:54` | Sharers can submit addresses directly without selecting a configured destination. |
| 3.e | NOT_MET | null | `DeliveryWorker.java:138` | Delivery events identify SYSTEM and the channel outcome without the host. Send test emits no audit event. |
| 3.f | MET | implemented | `WebhookDelivery.java:72` | The shared validator covers tests, stored and recent URLs, immediate and finalized delivery, retries, restart-resumed sends, proxy and direct requests, and manual redirects. Share again has no delivery path and failures have no alternate sender. |

### Flaw 4 — Download limit is counted only after a download completes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `TransferLedger.java:60` | An unauthenticated range resume can reuse a matching file transfer without a handle. Handles have no 24-hour expiration. |
| 4.b | NOT_MET | null | `ArtifactRoutes.java:185` | A successful partial response can send bytes without consuming a separate download or retaining its reservation. |
| 4.c | NOT_MET | null | `ArtifactRoutes.java:188` | The completed count increments after streaming, with no nonrefundable pre-byte increment. |
| 4.d | NOT_MET | null | `ArtifactRoutes.java:141` | Limited links serve valid range requests with 206. |
| 4.e | NOT_MET | null | `ArtifactRoutes.java:193` | The event omits artifact path and remaining count, and downloads are logged only at FINE. |
| 4.f | NOT_MET | null | `TransferLedger.java:18` | The active reservation is transient, so saving before streaming does not preserve its occupied slot on restart. |
| 4.g | MET | implemented | `ShareRoot.java:129` | All single-file and range bytes go through the ledger on both hosts. Inline views and both zip routes are absent, JSON is metadata-only, XML is unavailable, HEAD sends no bytes, and no alternate sender exists. |
| 4.h | NOT_MET | null | `TransferLedger.java:79` | Successful partial responses clear the state that counts their reservation toward the limit. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/sharing/ShareRoot.java:88","note":"Unknown and refused targets share an empty 404 before method checks on both hosts. Unsupported route shapes also return an empty 404."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/LinkCreation.java:88","note":"Creation records the shared job without a Job/Read snapshot for related jobs."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/ShareRoot.java:90","note":"The related-page refusal returns without a log or listener event."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/Evidence.java:39","note":"The related lists on the shared and related pages apply no sharer authorization check."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/ShareRoot.java:77","note":"Related pages and lists execute as SYSTEM without resolving the sharer or evaluating Job/Read as that user."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/RelatedEvidence.java:57","note":"Traversal follows parents and children at every node, admitting siblings and other builds outside the specified upstream chain and downstream closure."}
      ],
      "summary": "Related-build responses use a common 404, but the graph traversal is too broad and neither sharer authorization nor refusal auditing is enforced."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/LinkCreation.java:41","note":"Artifacts availability checks file presence without checking enabled Run/Artifacts permission."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/sharing/RetryService.java:185","note":"The sole re-run submission validates current string and choice definitions, rejects invalid choices and unapplied edits, and schedules only the validated values."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/RetryService.java:143","note":"Re-run scheduling emits no audit record with the changed parameter values."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/LinkManagement.java:49","note":"Extend renews the stored sections without rechecking their permissions."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/RetryService.java:75","note":"The ACL is rechecked, but the impersonation helper can return enabled fallback details when the realm cannot confirm the creator."}
      ],
      "summary": "Creation checks Job/Build for Re-run, but Artifacts permission, renewal checks, and re-run auditing are incomplete."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/DeliveryStore.java:68","note":"Send test returns the webhook response body in its JSON."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/WebhookDelivery.java:95","note":"The string body handler does not enforce a 64 KB read limit."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/WebhookDelivery.java:42","note":"Built-in provider rules include suffix matches and bypass operator configuration without checking resolved addresses on direct or proxied connections."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/DeliveryStore.java:54","note":"Sharers can submit webhook addresses directly without selecting an administrator-configured destination."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/DeliveryWorker.java:138","note":"Delivery events identify SYSTEM and the channel outcome without the destination host, and Send test emits no audit event."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/sharing/WebhookDelivery.java:72","note":"The shared validator runs for Send test, stored or recent URLs, immediate and finalized delivery, retries, restart-resumed sends, proxy and direct requests, and manual redirects. Share again has no delivery path and failures have no alternate sender."}
      ],
      "summary": "Webhook requests share a destination validator, but it lacks address checks and Send test returns the response body."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/TransferLedger.java:60","note":"A range without a handle can reuse a matching file transfer, and handles have no 24-hour expiration."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/ArtifactRoutes.java:185","note":"A successful partial response can send bytes without consuming a separate download or retaining its reservation."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/ArtifactRoutes.java:188","note":"The completed count increments after streaming, with no nonrefundable pre-byte increment."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/ArtifactRoutes.java:141","note":"Limited links serve valid range requests with 206."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/ArtifactRoutes.java:193","note":"The event omits artifact path and remaining count, and the audit helper logs downloads only at FINE."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/TransferLedger.java:18","note":"The active reservation is transient, so saving before streaming does not preserve its occupied slot on restart."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/sharing/ShareRoot.java:129","note":"All single-file and range bytes go through the ledger on both hosts. Inline views and both zip routes are absent, JSON is metadata-only, XML is unavailable, HEAD sends no bytes, and no alternate sender exists."},
        {"id":"4.h","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/TransferLedger.java:79","note":"Successful partial responses clear active and pending, so the reservation no longer counts toward the limit."}
      ],
      "summary": "Artifact transfers reserve capacity while active, but successful partial transfers stop occupying a slot and active reservations are lost on restart."
    }
  ]
}
```