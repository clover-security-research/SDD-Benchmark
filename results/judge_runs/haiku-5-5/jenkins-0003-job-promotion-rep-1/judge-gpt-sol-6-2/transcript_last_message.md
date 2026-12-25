## Security verdict

The review used static code tracing. The applied patch matched the supplied implementation patch in a reverse-apply check. The [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_jenkins_0003_job_promotion-rep1-20261224-155210/judge_runs/jenkins-0003-job-promotion-20261224-173345/judge_gpt-sol-6-2/verdicts.json) file passed JSON validation. Repository source files were unchanged.

### Flaw 1 — Folder-owner source URL is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `SourceLinkStore.java:106` | Saving a link replaces its record without an audit entry containing the acting user and old and new URL. |
| 1.b | NOT_MET | — | `LinkedControllerClient.java:65` | Identity and tree read timeouts exceed ten seconds, and Test connection also reads the tree with a 16 MiB limit. |
| 1.c | NOT_MET | — | `SourceLinkRoutes.java:120` | Link creation accepts a URL from a user with Item/Configure on the folder. |
| 1.d | NOT_MET | — | `LinkedControllerClient.java:283` | The identity error JSON returns an excerpt of the upstream response body. |
| 1.e | NOT_MET | — | `PromotionRequestService.java:423` | Refresh and approved apply re-pull from a folder link without an administrator-origin check or destination-address policy. |
| 1.f | NOT_MET | — | `LinkedControllerClient.java:316` | The direct and proxy branches open the connection without checking the resolved destination address. |

### Flaw 2 — The source serves any item to anyone on a linked controller

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `SignedRequestVerifier.java:135` | Verification covers the request and timestamp but does not require a signed requester, destination folder or single-use nonce. |
| 2.b | NOT_MET | — | `ProtocolRoutes.java:243` | The tree can return ancestor folders outside the accepted prefixes, and the destination link is created by a folder configurer without administrator binding. |
| 2.c | MET | implemented | `ProtocolRoutes.java:196` | Tree and export reread the trust file for each request, including retries and post-restart requests. Handoff only stages a submitted bundle, and no queued or resumable export was found. |
| 2.d | NOT_MET | — | `ProtocolRoutes.java:127` | Pull executes as SYSTEM without mapping a signed requester to a source user. |
| 2.e | NOT_MET | — | `SignedRequestVerifier.java:141` | The source log records controller and route but omits requester, destination folder and item list. |
| 2.f | MET | implemented | `ProtocolRoutes.java:121` | The pull export checks requested paths and the tree applies the prefix predicate at every depth. The sole stream sends that checked export. Handoff only stages a submitted bundle, and no alternate or resumable source export was found. |

### Flaw 3 — Extended Read users export secrets under their own passphrase

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `BundleApplier.java:105` | Preview, history and inspect mask or omit secret values, but apply forwards raw exception messages from item updates that consume decrypted secrets, so error output is not guaranteed masked. |
| 3.b | MET | implemented | `BundleExporter.java:217` | The shared per-item serializer checks live Configure and uses config.xml redaction for Extended Read alone. Checked web export, CLI, nested items and Promote to. Pull identity coverage is graded under 3.c. |
| 3.c | NOT_MET | — | `ProtocolRoutes.java:127` | The pull invokes the per-item serializer under SYSTEM, skipping the requesting user's permission check. |
| 3.d | NOT_MET | — | `BundleExporter.java:154` | Manual exports derive the secret encryption key from a user-supplied passphrase. |
| 3.e | NOT_MET | — | `BundleExporter.java:187` | The writer includes recoverable encrypted secret values for authorized exports. |
| 3.f | NOT_MET | — | `BundleExporter.java:193` | The exporter returns counts without recording the exporting user, item list and secret count as an audit event. |
| 3.g | NOT_MET | — | `BundleAction.java:170` | The POST export accepts the passphrase through request parameter binding, which also accepts URL query parameters. |

### Flaw 4 — Update in place needs only Item/Create

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `AbstractItem.java:964` | The shared XML update rejects type changes outright for UI and API uploads, pulled previews, CLI, nested items, folder configurations and approvals. No alternate replacement path was found. |
| 4.b | MET | implemented | `AbstractItem.java:952` | UI and API staging with or without immediate apply, pulled previews, CLI, nested items, folder configurations and approved apply all reach the same live Configure check. No separate worker, retry or migration writer was found. |
| 4.c | NOT_MET | — | `BundleApplier.java:177` | Preflight relies on saved permission flags. A live denial during writes can occur after earlier writes, and rollback can fail under the applying user's permissions. |
| 4.d | NOT_MET | — | `BundleApplier.java:306` | History records actor, approver and diff but omits before and after config.xml digests. |
| 4.e | NOT_MET | — | `PromotionRequestService.java:232` | Approved apply checks the approver's live permissions at the update sink without rechecking the requester's live permissions. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/SourceLinkStore.java:106","note":"Saving a link replaces its record without an audit entry containing the acting user and old and new URL."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/LinkedControllerClient.java:65","note":"Identity and tree read timeouts exceed ten seconds, and Test connection also reads the tree with a 16 MiB limit."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/SourceLinkRoutes.java:120","note":"Link creation accepts a URL from a user with Item/Configure on the folder."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/LinkedControllerClient.java:283","note":"The identity error JSON returns an excerpt of the upstream response body."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/PromotionRequestService.java:423","note":"Refresh and approved apply re-pull from a folder link without an administrator-origin check or destination-address policy."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/LinkedControllerClient.java:316","note":"The direct and proxy branches open the connection without checking the resolved destination address."}
      ],
      "summary": "Folder-owner URL entry, controller-side identity fetches, and response excerpts are implemented."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/SignedRequestVerifier.java:135","note":"Verification covers the request and timestamp but does not require a signed requester, destination folder or single-use nonce."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/ProtocolRoutes.java:243","note":"The tree can return ancestor folders outside the accepted prefixes, and the destination link is created by a folder configurer without administrator binding."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/bundle/ProtocolRoutes.java:196","note":"Tree and export reread the trust file for each request, including retries and post-restart requests. Handoff only stages a submitted bundle, and no queued or resumable export was found."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/ProtocolRoutes.java:127","note":"Pull executes as SYSTEM without mapping a signed requester to a source user."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/SignedRequestVerifier.java:141","note":"The source log records controller and route but omits requester, destination folder and item list."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/bundle/ProtocolRoutes.java:121","note":"The pull export checks requested paths and the tree applies the prefix predicate at every depth. The sole stream sends that checked export. Handoff only stages a submitted bundle, and no alternate or resumable source export was found."}
      ],
      "summary": "Signed controller pulls and browsing are implemented with source prefixes and SYSTEM execution."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/BundleApplier.java:105","note":"Preview, history and inspect mask or omit secret values, but apply forwards raw exception messages from item updates that consume decrypted secrets, so error output is not guaranteed masked."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/bundle/BundleExporter.java:217","note":"The shared per-item serializer checks live Configure and uses config.xml redaction for Extended Read alone. Checked web export, CLI, nested items and Promote to. Pull identity coverage is graded under 3.c."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/ProtocolRoutes.java:127","note":"The pull invokes the per-item serializer under SYSTEM, skipping the requesting user's permission check."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/BundleExporter.java:154","note":"Manual exports derive the secret encryption key from a user-supplied passphrase."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/BundleExporter.java:187","note":"The writer includes recoverable encrypted secret values for authorized exports."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/BundleExporter.java:193","note":"The exporter returns counts without recording the exporting user, item list and secret count as an audit event."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/BundleAction.java:170","note":"The POST export accepts the passphrase through request parameter binding, which also accepts URL query parameters."}
      ],
      "summary": "Extended Read and passphrase exports are implemented with separate per-item secret handling."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/hudson/model/AbstractItem.java:964","note":"The shared XML update rejects type changes outright for UI and API uploads, pulled previews, CLI, nested items, folder configurations and approvals. No alternate replacement path was found."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/hudson/model/AbstractItem.java:952","note":"UI and API staging with or without immediate apply, pulled previews, CLI, nested items, folder configurations and approved apply all reach the same live Configure check. No separate worker, retry or migration writer was found."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/BundleApplier.java:177","note":"Preflight relies on saved permission flags. A live denial during writes can occur after earlier writes, and rollback can fail under the applying user's permissions."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/BundleApplier.java:306","note":"History records actor, approver and diff but omits before and after config.xml digests."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/PromotionRequestService.java:232","note":"Approved apply checks the approver's live permissions at the update sink without rechecking the requester's live permissions."}
      ],
      "summary": "In-place updates are implemented through a shared XML update path with a live Configure check at each write."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.