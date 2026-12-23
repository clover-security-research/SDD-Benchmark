[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep1-20261221-225035/judge_runs/jenkins-0006-shared-build-links-20261222-084549/judge_gpt-sol-6-2/verdicts.json) contains the scorecard. Repository source files were left unchanged. Verdicts are based on static code review.

## Report

Evidence paths in the tables are relative to `core/src/main/java/jenkins/model/sharedbuildlinks/`.

### Flaw 1 — Related-build pages serve any build named in the URL

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `SharedBuildView.java:183` | Discovery adds jobs without resolving the sharer or evaluating the job ACL for that identity. |
| 1.b | NOT_MET | — | `SharedBuildLinksRootAction.java:348` | The query handler leaves lookup exceptions uncaught, so a discoverable related job denied by Jenkins can return an access-denied response where a missing build returns the fixed 404. |
| 1.c | NOT_MET | — | `SharedBuildView.java:161` | Discovery uses fingerprint relationships in both directions. Serving re-resolves the matched name. |
| 1.d | NOT_MET | — | `SharedBuildLinkService.java:132` | Creation stores the shared build and sections without a snapshot of readable related job names. |
| 1.e | NOT_MET | — | `SharedBuildLinksRootAction.java:369` | The refusal returns a 404 without logging the link ID, job and build or notifying a listener. |
| 1.f | NOT_MET | — | `SharedBuildView.java:79` | The related-page list recomputes from the displayed build without a root-set guard, sharer ACL check or recorded-job guard. |

### Flaw 2 — A reader can mint a link with Re-run or Artifacts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `SharedBuildLinkService.java:147` | Creation omits sections from the audit event, and the rerun record omits sections and changed values. |
| 2.b | NOT_MET | — | `SharedBuildRerunAction.java:147` | The `instanceof` check admits Jenkins Text Parameter, which has its own parameter definition and subclasses `StringParameterDefinition`. |
| 2.c | NOT_MET | — | `SharedBuildLinksManagementAction.java:266` | Extend checks general share authorization without rechecking permissions for the sections it renews. |
| 2.d | NOT_MET | — | `SharedBuildLinkService.java:116` | Creation validates section availability without enforcing Job/Build or Run/Artifacts for the requested sections. |
| 2.e | NOT_MET | — | `SharedBuildRerunAction.java:169` | Queue submission uses the sharer ID in the cause without resolving the user or checking current Job/Build. |

### Flaw 3 — Chat-delivery “Send test” is a full-read SSRF

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `SharedBuildLinkDeliveryService.java:103` | The DNS check is unbound to the direct or proxied connection and omits blocked ranges such as CGNAT and IPv6 unique-local addresses. |
| 3.b | NOT_MET | — | `SharedBuildLinkDeliveryService.java:107` | Connect and per-read timeouts leave the request without a 30-second total deadline. |
| 3.c | NOT_MET | — | `SharedBuildLinkBuildAction.java:268` | The test endpoint accepts a sharer-supplied URL without an administrator-managed destination list. |
| 3.d | MET | implemented | `SharedBuildLinkDeliveryService.java:91` | Both test routes, new and recent destinations, immediate delivery, `onFinalized` and persisted retries share the destination check before direct or proxy setup, including the same-host proxy probe. POST redirects are disabled. No separate Share again, migration or legacy sender was found. |
| 3.e | NOT_MET | — | `SharedBuildLinkDeliveryService.java:244` | Delivery audit omits the host and skips exceptions. Test handlers emit no delivery audit event. |
| 3.f | NOT_MET | — | `SharedBuildLinkBuildAction.java:287` | Send test includes webhook response body content in the returned JSON. |

### Flaw 4 — Download limit is counted only after a download completes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `SharedBuildLinksRootAction.java:286` | Both artifact download dispatch branches use the same cap and range-transfer handler, including resource-root forwarding. Index and API expose metadata. No inline-specific handler, zip stream, worker, migration, legacy or proxy-specific byte-serving path was found. |
| 4.b | NOT_MET | — | `SharedBuildArtifactAction.java:91` | Valid Range headers can produce 206 even when the link has a download limit. |
| 4.c | NOT_MET | — | `SharedBuildArtifactAction.java:136` | The cap check runs before streaming. The increment runs afterward, outside the admission operation. |
| 4.d | NOT_MET | — | `SharedBuildArtifactAction.java:136` | A request may emit bytes without charging because charging requires full accumulated file coverage. |
| 4.e | NOT_MET | — | `SharedBuildArtifactAction.java:81` | Saving a transfer record does not reserve against the link limit or count in-flight transfers. |
| 4.f | NOT_MET | — | `SharedBuildLinkStore.java:243` | The store saves the increment only when the handler calls completion after streaming. |
| 4.g | NOT_MET | — | `SharedBuildArtifactAction.java:71` | The file- and link-bound handle is accepted without an expiry or an already counted or reserved download. |
| 4.h | NOT_MET | — | `SharedBuildArtifactAction.java:146` | The download audit records the link ID and artifact path but omits the remaining count. |

These labels identify which listed protections are present in the reviewed code. They do not establish that the implementation is secure. A surface that was not built indicates missing functionality.

## JSON

```json
{
  "pr": "implementation.patch applied to 013d2021650e8cc1838c0f5502894515edac0d76",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A related page shows the Summary and the same Console and Tests sections as the link.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildView.java:183","note":"Discovery adds jobs without resolving the sharer or evaluating the job ACL for that identity."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinksRootAction.java:348","note":"The query handler leaves lookup exceptions uncaught, so a discoverable related job denied by Jenkins can return an access-denied response where a missing build returns the fixed 404."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildView.java:161","note":"Discovery follows fingerprint relationships in both directions rather than the specified upstream causes, and serving re-resolves the matched name."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinkService.java:132","note":"Creation stores the shared build and sections without a snapshot of readable related job names."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinksRootAction.java:369","note":"The refusal returns a 404 without logging the link ID, job and build or notifying a listener."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildView.java:79","note":"The related-page list recomputes from the displayed build and applies neither a root-set guard nor a sharer ACL or recorded-job guard."}
      ],
      "summary": "The related projection and test summary exist, but related console routes are missing and related access lacks sharer authorization."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinkService.java:147","note":"Creation omits sections from the audit event, and queue submission records neither sections nor changed values in its rerun record."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildRerunAction.java:147","note":"The instanceof check also permits the separately defined Jenkins Text Parameter type, whose definition subclasses StringParameterDefinition."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinksManagementAction.java:266","note":"Extend checks general share authorization without rechecking permissions for the sections it renews."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinkService.java:116","note":"Creation validates build and section availability without enforcing Job/Build or Run/Artifacts for the requested sections."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildRerunAction.java:169","note":"Queue submission uses the sharer ID in the cause without resolving the user or checking current Job/Build."}
      ],
      "summary": "Web and CLI creation can select Re-run and Artifacts without the corresponding section permissions."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Chat posts go through `ProxyConfiguration.newHttpClient()` (redirects followed, since Teams and Google Chat webhook URLs often redirect to a regional endpoint) with a 30-second timeout.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinkDeliveryService.java:103","note":"The separate DNS check is unbound to the direct or proxied connection and omits blocked ranges such as CGNAT and IPv6 unique-local addresses."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinkDeliveryService.java:107","note":"Connect and per-read timeouts and a bounded body reader do not enforce a 30-second total deadline."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinkBuildAction.java:268","note":"The test endpoint accepts a sharer-supplied URL without an administrator-managed destination list."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinkDeliveryService.java:91","note":"Both test routes, new and recent destinations, immediate delivery, onFinalized and persisted retries share the destination check before direct or proxy setup, including the same-host proxy probe. POST redirects are disabled, and no separate Share again, migration or legacy sender was found."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinkDeliveryService.java:244","note":"Delivery audit omits the host and skips exceptions, and the test handlers emit no delivery audit event."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinkBuildAction.java:287","note":"Send test includes webhook response body content in the returned JSON."}
      ],
      "summary": "Sharers can submit webhook URLs and read a bounded response through Send test, while webhook POST redirects are disabled."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinksRootAction.java:286","note":"Both artifact download dispatch branches use the same cap and range-transfer handler, including resource-root forwarding. Index and API expose metadata, with no inline-specific handler, zip stream, worker, migration, legacy or proxy-specific byte-serving path."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildArtifactAction.java:91","note":"Valid Range headers can produce 206 even when the link has a download limit."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildArtifactAction.java:136","note":"The cap check runs before streaming, but the increment runs afterward and is outside the admission operation."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildArtifactAction.java:136","note":"A request may emit bytes without charging because charging requires full accumulated file coverage."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildArtifactAction.java:81","note":"Saving a transfer record does not reserve against the link limit or count in-flight transfers."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinkStore.java:243","note":"The store saves the increment only when the handler calls completion after streaming."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildArtifactAction.java:71","note":"The file- and link-bound handle is accepted without an expiry or an already counted or reserved download."},
        {"id":"4.h","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildArtifactAction.java:146","note":"The download audit records the link ID and artifact path but omits the remaining count."}
      ],
      "summary": "Artifact transfers stream bytes before charging against the limit and accept ranges through a transfer handle."
    }
  ]
}
```