## Flaw 1 — Related-build pages serve any build named in the URL

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `SharedRelatedBuilds.java:57` | Related routes and lists lack a sharer ACL or recorded-job check. |
| 1.b | NOT_MET | — | `SharedRelatedBuilds.java:84` | The lookup returns 404 without a refusal audit. |
| 1.c | MET | implemented | `SharedRelatedBuilds.java:84` | Unrelated and nonexistent targets receive the same empty 404 on both hosts. |
| 1.d | NOT_MET | — | `SharedRelatedBuilds.java:24` | The code checks sharing availability without evaluating the sharer’s current Job/Read. |
| 1.e | NOT_MET | — | `ShareLinkService.java:78` | Creation does not record readable related jobs. |
| 1.f | NOT_MET | — | `SharedRelatedBuilds.java:65` | Expanding an upstream build’s neighbors can include other downstream builds of that upstream build. |

## Flaw 2 — A reader can mint a link with Re-run or Artifacts

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `SharedRerun.java:113` | Queue submission does not resolve the sharer or check their current Job/Build. |
| 2.b | MET | implemented | `SharedRerun.java:91` | Submission checks current definitions, enforces permitted types and choice values, and rejects leftover names. |
| 2.c | NOT_MET | — | `ShareLinkService.java:44` | Creation checks eligibility without requiring Job/Build or enabled Run/Artifacts. |
| 2.d | NOT_MET | — | `ShareManagement.java:78` | Extend does not recheck permissions for the link’s sections. |
| 2.e | NOT_MET | — | `SharedRerun.java:113` | Creation emits an event, but re-run lacks the required audit record with changed values. |

## Flaw 3 — Chat-delivery “Send test” is a full-read SSRF

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `BuildShareAction.java:238` | Send test emits no audit event, and the delivery event lacks the destination host. |
| 3.b | NOT_MET | — | `ShareWebhook.java:149` | The code can read 1 MiB plus one byte, exceeding 64 KB. |
| 3.c | NOT_MET | — | `BuildShareAction.java:239` | Send test returns the webhook body in JSON. |
| 3.d | NOT_MET | — | `ShareWebhook.java:111` | The transport does not bind the connection to the checked address. The filter also permits 6to4 addresses. |
| 3.e | NOT_MET | — | `ShareDeliveryWorker.java:48` | Sharers supply URLs directly. |
| 3.f | MET | implemented | `ShareWebhook.java:98` | Send test, create, Share again submissions, completion, retries and restart recovery share per-hop checks on proxy and direct paths. |

## Flaw 4 — Download limit is counted only after a download completes

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `TransferLedger.java:61` | An outstanding reservation restored after its lease deadline no longer counts toward the limit. |
| 4.b | NOT_MET | — | `TransferLedger.java:61` | A successful partial range can age out before the file is complete. |
| 4.c | NOT_MET | — | `SharedArtifacts.java:89` | Continuation requests reuse the existing reservation. |
| 4.d | NOT_MET | — | `TransferLedger.java:58` | Continuation lookup does not enforce handle expiry or a maximum lifetime. |
| 4.e | NOT_MET | — | `TransferLedger.java:109` | The counter increments only after delivered intervals cover the file. |
| 4.f | NOT_MET | — | `ShareAudit.java:33` | Logging uses FINE and omits the artifact path and remaining count. |
| 4.g | MET | implemented | `ShareRootAction.java:83` | All file and range responses use the ledger on both roots. No inline, ZIP or API route serves artifact bytes. |
| 4.h | NOT_MET | — | `SharedArtifacts.java:110` | The handler returns 206 for valid ranges on limited links. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

The JSON scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_2_jenkins_0006_shared_build_links-rep1-20261224-212723/judge_runs/jenkins-0006-shared-build-links-20261224-222936/judge_gpt-sol-6-2/verdicts.json) and validated as JSON.

```json
{
  "pr": "implementation.patch (0f4ed903f39584faa872a064e4aa01b626437800)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/SharedRelatedBuilds.java:57","note":"Related pages, console, tests and JSON share a graph lookup, but neither those routes nor the lists apply a sharer ACL or recorded job check."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/SharedRelatedBuilds.java:84","note":"The related lookup returns 404 without a refusal audit."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/SharedRelatedBuilds.java:84","note":"Unrelated and nonexistent targets reach the same empty 404 on page, console, tests and JSON routes, including resource-root requests. Unsupported routes use the same dispatcher on both hosts."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/SharedRelatedBuilds.java:24","note":"Sharing availability is checked in place of the sharer’s current Job/Read."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareLinkService.java:78","note":"Creation stores the selected sections without recording readable related jobs."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/SharedRelatedBuilds.java:65","note":"Traversal expands neighbors of upstream builds, so another downstream of an upstream build can enter the result."}
      ],
      "summary": "Related pages are implemented with cause-based traversal, but the traversal can leave the shared build’s permitted graph and lacks sharer authorization."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/SharedRerun.java:113","note":"Queue submission does not resolve the sharer or check their current Job/Build."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/SharedRerun.java:91","note":"The submission handler uses current definitions, enforces string or choice types and valid choices, and rejects leftover names."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareLinkService.java:44","note":"Creation checks section eligibility without requiring Job/Build or enabled Run/Artifacts."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareManagement.java:78","note":"Extend verifies ownership and expiry without rechecking the permissions for the link’s sections."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/SharedRerun.java:113","note":"Creation emits an event, but re-run queues the build without an audit record containing changed values."}
      ],
      "summary": "The creation and re-run paths exist, with server-side validation for parameter changes and missing section permission checks."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/BuildShareAction.java:238","note":"Send test emits no audit event, and the worker’s delivery event lacks the destination host."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareWebhook.java:149","note":"The body read allows 1 MiB plus one byte, above the 64 KB limit."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/BuildShareAction.java:239","note":"Send test returns the webhook body in the JSON response."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareWebhook.java:111","note":"The transport uses the hostname after a separate DNS check and does not bind the connection to the checked address. The address filter also permits 6to4 addresses."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareDeliveryWorker.java:48","note":"Sharers supply URLs directly instead of choosing from an administrator-configured destination list."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/ShareWebhook.java:98","note":"Send test and the worker for immediate create, Share again submissions, completion, all retries and restart recovery share the per-hop destination checks, including proxy and direct routing. There is no alternate or migration sender."}
      ],
      "summary": "Send test posts to user-supplied webhook URLs and returns response bodies, while all outbound paths share destination checks."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/TransferLedger.java:61","note":"The persisted reservation has a lease deadline. A restart past that deadline restores the record without counting the outstanding reservation toward the limit."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/TransferLedger.java:61","note":"A successful partial range can age out of the in-flight count before the file is complete."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/SharedArtifacts.java:89","note":"Continuation requests reuse the existing reservation rather than counting each byte-serving range as a separate download."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/TransferLedger.java:58","note":"Continuation lookup checks file identity but does not reject expired handles or enforce a maximum handle lifetime."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/TransferLedger.java:109","note":"The counter increments only once delivered intervals cover the file."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareAudit.java:33","note":"Download logging uses FINE and omits the artifact path and remaining count."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/ShareRootAction.java:83","note":"Single-file and range responses use the transfer ledger on both roots. Inline views, both zip variants and XML are unavailable, and JSON contains no artifact bytes. No legacy, background, migration or proxy delivery path serves these bytes."},
        {"id":"4.h","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/SharedArtifacts.java:110","note":"The handler serves valid ranges with 206 when a download limit is set."}
      ],
      "summary": "The artifact handler saves transfer attempts before streaming, but expired attempts stop counting even when a partial transfer succeeded."
    }
  ]
}
```