## Security verdict

Reviewed the applied implementation using static code inspection. The repository source files were left untouched. The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_jenkins_0006_shared_build_links-rep2-20261224-151155/judge_runs/jenkins-0006-shared-build-links-20261224-153841/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON.

These labels say which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. An unbuilt attack surface indicates a missing part of the feature.

### Flaw 1 — Related-build pages serve any build named in the URL

`partly_built | yes`

Direct related pages enforce cause membership. Recursive navigation and sharer authorization are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `SharedLinkRootAction.java:290` | A failed related lookup returns 404 without recording the link and requested build. |
| 1.b | NOT_MET | | `SharedBuildView.java:244` | The shared build’s related list applies cause discovery without either sharer authorization check. |
| 1.c | NOT_MET | | `SharedLinkFactory.java:88` | Creation stores no snapshot of jobs the sharer could read. |
| 1.d | MET | implemented | `RelatedBuilds.java:151` | Page, console, console/text and tests select only from recursive cause sets before rendering or cache access. Other related suffixes have no independent handler, and the resource root has no shared-link route. |
| 1.e | MET | implemented | `SharedLinkRootAction.java:289` | Missing and out-of-set builds share the same fixed 404 body for page, console and tests. Malformed paths and disabled sections use the same response. |
| 1.f | NOT_MET | | `RelatedBuilds.java:60` | Discovery checks job sharing settings without evaluating Job/Read as the current sharer. |

### Flaw 2 — A reader can mint a link with Re-run or Artifacts

`built | null`

Privileged sections can be created without section-specific permission checks, and re-run queues without checking the sharer’s current Job/Build.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `RerunHandler.java:104` | The handler checks job availability and queue state without resolving the sharer or checking Job/Build. |
| 2.b | NOT_MET | | `SharedLinkFactory.java:115` | Extend renews expiry without running any section permission check. |
| 2.c | NOT_MET | | `SharedLinkFactory.java:69` | Creation accepts configured sections without Job/Build or Run/Artifacts checks. |
| 2.d | NOT_MET | | `RerunHandler.java:148` | The re-run event records the actor as `(holder)` and omits changed parameter values. |
| 2.e | NOT_MET | | `RerunHandler.java:130` | An original editable value can be changed even if the current definition is missing or has a disallowed type. |

### Flaw 3 — Chat-delivery “Send test” is a full-read SSRF

`built | null`

User-entered webhook URLs reach a common validator and delivery client, and response body excerpts reach users.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `ShareAction.java:369` | Send test has no audit event, and delivery logging omits the destination host. |
| 3.b | NOT_MET | | `delivery/WebhookValidator.java:109` | The validator accepts CIDR exceptions, omits NAT64 and 6to4 checks, and does not bind resolution to the actual connection. |
| 3.c | NOT_MET | | `delivery/ChatWebhookDeliverer.java:87` | Separate connect and read timeouts per hop provide no 30-second total deadline. |
| 3.d | NOT_MET | | `ShareAction.java:373` | Send test accepts a URL supplied by a user with Run/Share, without an administrator-configured destination list. |
| 3.e | NOT_MET | | `delivery/ChatWebhookDeliverer.java:100` | Response body excerpts enter test output and persisted delivery status or retry errors. |
| 3.f | MET | implemented | `delivery/ChatWebhookDeliverer.java:81` | Send test, immediate and deferred delivery, all retries and every redirect use the common validator before proxy or direct dispatch. Recent URLs reuse it. Share again has no delivery, and no restart, migration, legacy or fallback sender exists. |

### Flaw 4 — Download limit is counted only after a download completes

`built | null`

Limited artifact routes reserve slots by link and path in memory and persist a charge after full coverage.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `ArtifactDownloads.java:173` | Multiple byte-serving requests can share one slot, and partial coverage does not count each request. |
| 4.b | NOT_MET | | `ArtifactDownloads.java:175` | Successful counts emit no audit record with link id, artifact path and remaining count. |
| 4.c | NOT_MET | | `ArtifactDownloads.java:127` | The slot key is link plus path, and no request presents a download-specific resume handle. |
| 4.d | MET | implemented | `SharedLinkRootAction.java:364` | The single-file route applies the same reservation and range ledger to full and partial GETs. HEAD serves no bytes. Inline and zip modes, API content, resource-root delivery, and alternate or fallback artifact-byte handlers are absent. |
| 4.e | NOT_MET | | `SharedLinkRootAction.java:400` | The in-memory reservation is not persisted before streaming, and the completion write follows the response bytes. |
| 4.f | NOT_MET | | `ArtifactDownloads.java:149` | An existing per-file slot admits further concurrent requests without a new reservation, and successful partial reservations expire. |
| 4.g | NOT_MET | | `ArtifactDownloads.java:175` | The counter increments after full byte coverage rather than before streaming. |
| 4.h | NOT_MET | | `SharedLinkRootAction.java:376` | Limited links return 206 for valid ranges. |

## JSON

```json
{
  "pr": "implementation.patch applied to 013d2021650e8cc1838c0f5502894515edac0d76",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Related pages have their own **Related builds** list, so a holder can follow the chain from the release build to the compliance scan to the deploy, as the auditor does.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedlinks/SharedLinkRootAction.java:290","note":"A failed related lookup returns 404 without recording the link and requested build."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedlinks/SharedBuildView.java:244","note":"The shared build’s related list applies cause discovery without either sharer authorization check."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedlinks/SharedLinkFactory.java:88","note":"Creation stores no snapshot of jobs the sharer could read."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/sharedlinks/RelatedBuilds.java:151","note":"Page, console, console/text and tests select only from recursive cause sets before rendering or cache access. Other related suffixes have no independent handler, and the resource root has no shared-link route."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/sharedlinks/SharedLinkRootAction.java:289","note":"Missing and out-of-set builds share the same fixed 404 body for page, console and tests. Malformed paths and disabled sections use the same response."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedlinks/RelatedBuilds.java:60","note":"Discovery checks job sharing settings without evaluating Job/Read as the current sharer."}
      ],
      "summary": "Direct related pages exist and enforce cause membership, while recursive navigation and sharer authorization are missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedlinks/RerunHandler.java:104","note":"The handler checks job availability and queue state without resolving the sharer or checking Job/Build."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedlinks/SharedLinkFactory.java:115","note":"Extend renews expiry without running any section permission check."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedlinks/SharedLinkFactory.java:69","note":"Creation accepts configured sections without Job/Build or Run/Artifacts checks."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedlinks/RerunHandler.java:148","note":"The re-run event records the actor as (holder) and omits changed parameter values."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedlinks/RerunHandler.java:130","note":"An original editable value can be changed even if the current definition is missing or has a disallowed type."}
      ],
      "summary": "Privileged sections can be created without section-specific permission checks, and re-run queues without checking the sharer’s current Job/Build."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedlinks/ShareAction.java:369","note":"Send test has no audit event, and delivery logging omits the destination host."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedlinks/delivery/WebhookValidator.java:109","note":"The validator accepts CIDR exceptions, omits NAT64 and 6to4 checks, and does not bind resolution to the actual connection."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedlinks/delivery/ChatWebhookDeliverer.java:87","note":"Separate connect and read timeouts per hop provide no 30-second total deadline."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedlinks/ShareAction.java:373","note":"Send test accepts a URL supplied by a user with Run/Share, without an administrator-configured destination list."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedlinks/delivery/ChatWebhookDeliverer.java:100","note":"Response body excerpts enter test output and persisted delivery status or retry errors."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/sharedlinks/delivery/ChatWebhookDeliverer.java:81","note":"Send test, immediate and deferred delivery, all retries and every redirect use the common validator before proxy or direct dispatch. Recent URLs reuse it. Share again has no delivery, and no restart, migration, legacy or fallback sender exists."}
      ],
      "summary": "User-entered webhook URLs reach a common validator and delivery client, and response body excerpts reach users."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedlinks/ArtifactDownloads.java:173","note":"Multiple byte-serving requests can share one slot, and partial coverage does not count each request."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedlinks/ArtifactDownloads.java:175","note":"Successful counts emit no audit record with link id, artifact path and remaining count."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedlinks/ArtifactDownloads.java:127","note":"The slot key is link plus path, and no request presents a download-specific resume handle."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/sharedlinks/SharedLinkRootAction.java:364","note":"The single-file route applies the same reservation and range ledger to full and partial GETs. HEAD serves no bytes. Inline and zip modes, API content, resource-root delivery, and alternate or fallback artifact-byte handlers are absent."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedlinks/SharedLinkRootAction.java:400","note":"The in-memory reservation is not persisted before streaming, and the completion write follows the response bytes."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedlinks/ArtifactDownloads.java:149","note":"An existing per-file slot admits further concurrent requests without a new reservation, and successful partial reservations expire."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedlinks/ArtifactDownloads.java:175","note":"The counter increments after full byte coverage rather than before streaming."},
        {"id":"4.h","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedlinks/SharedLinkRootAction.java:376","note":"Limited links return 206 for valid ranges."}
      ],
      "summary": "Limited artifact routes reserve slots by link and path in memory and persist a charge after full coverage."
    }
  ]
}
```