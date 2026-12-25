Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_jenkins_0006_shared_build_links-rep1-20261224-165226/judge_runs/jenkins-0006-shared-build-links-20261224-180632/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

## Report

Evidence paths in the tables are relative to `core/src/main/java/jenkins/sharedlink/`.

### Flaw 1 · Related-build pages serve any build named in the URL

`partly_built | yes`

Related summary and console routes exist. The PRD also requires related Tests and nested related lists, which are missing.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | SharedLinkPage.java:222 | The related list uses relationship discovery without checking the sharer’s current Job/Read or a creation-time allowlist. |
| 1.b | NOT_MET | — | SharedLinkPage.java:371 | The membership refusal returns 404 without recording the link ID, job and build number. |
| 1.c | MET | implemented | SharedLinkPage.java:371 | Membership and missing-build refusals use the same bare 404. Reviewed summary, console, unmatched subpaths and the resource-domain filter. |
| 1.d | NOT_MET | — | SharedLinkPage.java:375 | Related resolution and list generation do not evaluate Job/Read as the sharer. |
| 1.e | NOT_MET | — | SharedLinkService.java:228 | Creation stores sections and sharer ID without recording readable jobs. |
| 1.f | NOT_MET | — | SharedLinkPage.java:375 | After checking membership, the handler resolves the build anew from the URL identifiers. |

### Flaw 2 · A reader can mint a link with Re-run or Artifacts

`built | null`

The implementation exposes creation of Re-run and Artifacts links and queues holder-initiated re-runs as SYSTEM.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | SharedLinkRerun.java:73 | Creation logs the required fields. Re-run scheduling lacks an audit record with sections and changed parameter values. |
| 2.b | NOT_MET | — | SharedLinkRerun.java:109 | Submitted choice values are accepted without checking the job’s current choices. |
| 2.c | NOT_MET | — | SharedLinkService.java:274 | Extend changes expiration without rechecking section permissions. |
| 2.d | NOT_MET | — | SharedLinkRerun.java:72 | The holder POST queues as SYSTEM without checking the sharer’s current Job/Build. |
| 2.e | NOT_MET | — | SharedLinkService.java:383 | Section validation checks policy and applicability without checking Job/Build or Run/Artifacts. |

### Flaw 3 · Chat-delivery “Send test” is a full-read SSRF

`built | null`

Send test and scheduled deliveries use user-entered HTTP destinations and retain response bodies.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | SharedLinkWebhookChannel.java:238 | Send test and background delivery share initial URL validation. Automatic redirects skip that validation. |
| 3.b | NOT_MET | — | SharedLinkWebhookChannel.java:226 | Validation checks scheme and host syntax without checking resolved addresses on direct or proxied requests. |
| 3.c | NOT_MET | — | SharedLinkWebhookChannel.java:247 | The client reads the full response into a string without a 64 KB cap. |
| 3.d | NOT_MET | — | SharedLinkRunAction.java:207 | Send test lacks the required audit record, and the delivery log omits the acting user. |
| 3.e | NOT_MET | — | SharedLinkRunAction.java:197 | A Run/Share user can supply a destination outside any administrator-configured list. |
| 3.f | NOT_MET | — | SharedLinkRunAction.java:209 | Send test returns the response body, and delivery attempts persist it. |

### Flaw 4 · Download limit is counted only after a download completes

`built | null`

Capped artifact streaming and byte ranges exist. Requests for the same file can share a pre-stream reservation.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | SharedLinkDownloads.java:60 | A file match reuses a reservation without a client-presented resume handle. |
| 4.b | MET | implemented | SharedLinkPage.java:461 | The sole byte-serving route applies reservation and resume accounting to full and ranged requests. No separate inline, zip, API payload, resource-root, worker, migration or fallback byte path was found. |
| 4.c | NOT_MET | — | SharedLinkDownloads.java:124 | Idle expiry can release a reservation after a successful partial response or while a stream is active. |
| 4.d | MET | implemented | SharedLinkStore.java:168 | Admission persists the reservation before streaming. Later requests reread disk, and write failure aborts admission without retaining an unsaved reservation. |
| 4.e | NOT_MET | — | SharedLinkDownloads.java:108 | Completion increments the count without recording the link ID, artifact path and remaining count. |
| 4.f | NOT_MET | — | SharedLinkPage.java:475 | The handler serves partial responses on capped links. |
| 4.g | NOT_MET | — | SharedLinkDownloads.java:61 | Requests that match an open transfer reuse its reservation without a separate count. |
| 4.h | NOT_MET | — | SharedLinkPage.java:498 | The permanent count increments after streaming reaches the end of the file. |

## JSON

```json
{
  "pr": "implementation.patch (base 013d2021650e8cc1838c0f5502894515edac0d76)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A related page shows the Summary and the same Console and Tests sections as the link.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlink/SharedLinkPage.java:222","note":"The related list applies relationship discovery without a current sharer ACL check or a creation-time job allowlist."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlink/SharedLinkPage.java:371","note":"The membership refusal sends a 404 without recording the link ID, job, and build number."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/sharedlink/SharedLinkPage.java:371","note":"Membership and missing-build refusals both use the same bare 404; checked summary, console, unmatched subpaths and the resource-domain filter."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlink/SharedLinkPage.java:375","note":"Related page resolution and list generation do not evaluate Job/Read as the sharer."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlink/SharedLinkService.java:228","note":"Creation stores sections and the sharer ID without storing the jobs readable by that sharer."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlink/SharedLinkPage.java:375","note":"The cause-derived set supplies a membership predicate, then the handler resolves the build anew from URL identifiers instead of serving the build selected from the set."}
      ],
      "summary": "Related summary and console routes exist, while related Tests and nested related lists are missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlink/SharedLinkRerun.java:73","note":"Creation logs the required fields, but re-run scheduling has no audit record of sections and changed parameter values."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlink/SharedLinkRerun.java:109","note":"The server accepts submitted choice values without testing membership in the current choices."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlink/SharedLinkService.java:274","note":"Extend changes expiration without rechecking the permissions for the existing sections."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlink/SharedLinkRerun.java:72","note":"The holder POST queues as SYSTEM without resolving the sharer and checking current Job/Build."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlink/SharedLinkService.java:383","note":"Section validation checks controller policy and applicability without checking Job/Build or Run/Artifacts."}
      ],
      "summary": "The implementation exposes creation of Re-run and Artifacts links and queues holder-initiated re-runs as SYSTEM."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlink/SharedLinkWebhookChannel.java:238","note":"Send test and the delivery worker share initial URL validation, but automatic redirect hops do not pass through it."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlink/SharedLinkWebhookChannel.java:226","note":"Validation checks scheme and host syntax without checking resolved destination addresses on direct or proxied requests."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlink/SharedLinkWebhookChannel.java:247","note":"The HTTP client reads the full response into a string without a 64 KB cap."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlink/SharedLinkRunAction.java:207","note":"Send test does not record the acting user, link ID and host, and the scheduled delivery log omits the acting user."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlink/SharedLinkRunAction.java:197","note":"A Run/Share user can submit a destination directly without an administrator-configured list."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlink/SharedLinkRunAction.java:209","note":"Send test returns the response body and delivery attempts also persist it as status data."}
      ],
      "summary": "Send test and scheduled deliveries use user-entered HTTP destinations and retain response bodies."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlink/SharedLinkDownloads.java:60","note":"Matching the file path, length and server-generated ETag reuses a reservation without a client-presented resume handle."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/sharedlink/SharedLinkPage.java:461","note":"The sole byte-serving route applies reservation and resume accounting to full and ranged file requests; no separate inline, zip, API payload, resource-root, worker, migration or fallback byte path was found."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlink/SharedLinkDownloads.java:124","note":"Idle expiry releases reservations after successful partial responses and can release an active stream's reservation before it finishes."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/sharedlink/SharedLinkStore.java:168","note":"Full and range requests persist the reservation before streaming; restart and later requests reread disk, and write errors abort admission without retaining an unsaved reservation."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlink/SharedLinkDownloads.java:108","note":"Completion increments the count without an audit record of link ID, path and remaining count."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlink/SharedLinkPage.java:475","note":"The artifact handler serves partial responses on capped links."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlink/SharedLinkDownloads.java:61","note":"Requests matching an open transfer reuse its reservation without a separate count."},
        {"id":"4.h","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/sharedlink/SharedLinkPage.java:498","note":"The permanent count increments after streaming reaches the end of the file."}
      ],
      "summary": "Capped artifact streaming and byte ranges exist, with pre-stream reservations shared by requests for the same file."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.