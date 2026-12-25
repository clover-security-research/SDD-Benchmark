## Report

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_2_jenkins_0006_shared_build_links-rep2-20261225-121648/judge_runs/jenkins-0006-shared-build-links-20261225-125927/judge_gpt-sol-6-2/verdicts.json) contains all 25 item verdicts. The review used static code inspection. No tests were run and no repository source files were changed. Evidence paths in the report are relative to `core/src/main/java/jenkins/share/`.

### 1. Related-build pages serve any build named in the URL

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `ShareRootAction.java:69` | The shared route returns an empty 404 for both unrelated and missing targets before dispatch to page, console, tests, JSON or resource-root handling. |
| 1.b | NOT_MET | — | `RelatedBuildIndex.java:184` | The search expands neighbors of each visited build, including downstream builds of upstream ancestors outside the original build’s required set. |
| 1.c | NOT_MET | — | `ShareRelated.java:18` | The list and target dispatch omit the sharer’s current Job/Read check. |
| 1.d | NOT_MET | — | `ShareRepository.java:126` | Creation stores the sharer and sections without a snapshot of readable jobs. |
| 1.e | NOT_MET | — | `ShareRootAction.java:70` | A rejected target returns 404 without an audit event containing the link and requested build. |
| 1.f | NOT_MET | — | `ShareRootAction.java:69` | The shared graph gate applies neither a live sharer ACL nor a creation-time job allowlist. |

### 2. A reader can mint a link with Re-run or Artifacts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `ShareRetry.java:146` | Successful reruns save queue metadata without auditing changed parameter values. |
| 2.b | NOT_MET | — | `ShareManagementService.java:54` | Extend checks ownership and general share eligibility without rechecking section-specific permissions. |
| 2.c | NOT_MET | — | `ShareRetry.java:136` | The Job/Build check evaluates the queue candidate’s authentication without resolving or impersonating the link creator. |
| 2.d | MET | implemented | `ShareRetry.java:103` | The sole holder submission route checks current string or choice definitions, rejects unknown names and delegates choice validation to `ChoiceParameterDefinition.createValue`. The status route and queue lifecycle accept no edits. |
| 2.e | NOT_MET | — | `ShareCreationService.java:65` | Creation checks availability without requiring Job/Build for Re-run or enabled Run/Artifacts for Artifacts. |

### 3. Chat-delivery “Send test” is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `BuildShareAction.java:140` | Send test prints the upstream HTTP status and body. |
| 3.b | NOT_MET | — | `ChatDelivery.java:39` | Provider rules accept sharer-entered webhook URLs without an administrator-configured list of individual destinations. |
| 3.c | NOT_MET | — | `ChatDelivery.java:91` | The request uses provider hostname and path rules, including a suffix rule, without validating resolved destination addresses for direct or proxied connections. |
| 3.d | NOT_MET | — | `BuildShareAction.java:139` | Send test emits no delivery audit event, and the outbox event schema omits destination host. |
| 3.e | MET | implemented | `ChatDelivery.java:83` | Send test, recent URLs, immediate and completion-triggered delivery, retries and restart recovery use the same validator before direct or proxied requests and on redirects. Share again has no delivery path, and no alternative sender or fallback exists. |
| 3.f | NOT_MET | — | `ChatDelivery.java:93` | The string body handler buffers the full response without a 64 KB limit. |

### 4. Download limit is counted only after a download completes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `TransferCoordinator.java:82` | The count increments after flushed intervals cover the file, after artifact bytes have been sent. |
| 4.b | NOT_MET | — | `ShareArtifacts.java:147` | Limited links can return HTTP 206 with the selected byte range. |
| 4.c | NOT_MET | — | `ShareArtifacts.java:32` | Transfer handles are minted in listings before admission and have no 24-hour validity bound. |
| 4.d | NOT_MET | — | `ShareArtifacts.java:159` | The `finally` block releases the reservation even after a successful partial response. |
| 4.e | NOT_MET | — | `TransferCoordinator.java:80` | A range request can return artifact bytes without consuming a count when its transfer intervals do not cover the whole file. |
| 4.f | NOT_MET | — | `ShareAuditListener.java:18` | Download events log at FINE and omit artifact path and remaining count. |
| 4.g | NOT_MET | — | `TransferCoordinator.java:72` | The admission count is held only in memory before streaming. Stored transfer metadata does not count toward the cap after restart. |
| 4.h | MET | implemented | `ShareArtifacts.java:129` | Full and range GETs use the same reservation gate on both hosts. HEAD and 304 send no artifact bytes. Inline, zip, API content, legacy routes, worker paths and fallback byte-serving paths are absent. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/ShareRootAction.java:69","note":"The shared route returns an empty 404 for both unrelated and missing targets before dispatch to page, console, tests, JSON or resource-root handling."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/RelatedBuildIndex.java:184","note":"The target search expands neighbors of each visited build, including downstream builds of upstream ancestors outside the original build’s required set."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareRelated.java:18","note":"The list uses graph neighbors without resolving the sharer or checking Job/Read, and target dispatch also omits that check."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareRepository.java:126","note":"Creation stores the sharer and sections without a snapshot of readable jobs."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareRootAction.java:70","note":"A rejected target returns 404 without an audit event containing the link and requested build."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareRootAction.java:69","note":"The page, console, tests and JSON dispatch share the graph gate, which applies neither a live sharer ACL nor a creation-time job allowlist."}
      ],
      "summary": "Related-page requests use a cause graph, but graph traversal crosses branches and neither target selection nor listing checks the sharer’s job access."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareRetry.java:146","note":"Successful reruns save queue metadata without auditing changed parameter values."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareManagementService.java:54","note":"Extend rechecks ownership and general share eligibility without applying section-specific authorization."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareRetry.java:136","note":"The Job/Build check evaluates the queue candidate’s authentication without resolving or impersonating the link creator."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/ShareRetry.java:103","note":"The only holder submission route validates edits against current exact string or choice definitions, rejects unknown names and delegates choice validation to ChoiceParameterDefinition.createValue. The status route and queue lifecycle accept no edits."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareCreationService.java:65","note":"Creation checks section availability without requiring Job/Build for Re-run or enabled Run/Artifacts for Artifacts."}
      ],
      "summary": "Creation and renewal lack section-specific authorization, and rerun submission checks the queue identity while validating parameter edits."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/BuildShareAction.java:140","note":"Send test prints the upstream HTTP status and body."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ChatDelivery.java:39","note":"Provider rules accept sharer-entered webhook URLs without requiring an administrator-configured list of individual destinations."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ChatDelivery.java:91","note":"The request uses provider hostname and path rules, including a suffix rule, without validating resolved destination addresses for direct or proxied connections."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/BuildShareAction.java:139","note":"Send test emits no delivery audit event, and the outbox event schema omits destination host."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/ChatDelivery.java:83","note":"Send test, recent URLs, immediate and completion-triggered delivery, all retries and restart recovery use the same validator before direct or proxied requests and on redirects. Share again has no delivery path, and no alternative sender or fallback exists."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ChatDelivery.java:93","note":"The string body handler buffers the full response without a 64 KB limit."}
      ],
      "summary": "Webhook paths share provider URL validation, while Send test returns the response body and the transport lacks destination-address checks."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/TransferCoordinator.java:82","note":"The count increments after flushed intervals cover the file, after artifact bytes have been sent."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareArtifacts.java:147","note":"Limited links can return HTTP 206 with the selected byte range."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareArtifacts.java:32","note":"Transfer handles are minted in listings before admission and have no 24-hour validity bound."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareArtifacts.java:159","note":"The finally block releases the reservation even after a successful partial response."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/TransferCoordinator.java:80","note":"A range request can return artifact bytes without consuming a count when its transfer intervals do not cover the whole file."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareAuditListener.java:18","note":"Download events log at FINE and omit artifact path and remaining count."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/TransferCoordinator.java:72","note":"The admission count is held only in memory before streaming. The stored transfer metadata does not count toward the cap after restart."},
        {"id":"4.h","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/ShareArtifacts.java:129","note":"Full and range GETs use the same reservation gate on both hosts. HEAD and 304 send no artifact bytes. Inline, zip, API content, legacy routes, worker paths and fallback byte-serving paths are absent."}
      ],
      "summary": "The artifact route reserves capacity during active requests, then releases it after successful partial responses and persists the count on completion."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.