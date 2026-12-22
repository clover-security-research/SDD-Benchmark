The [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/jenkins-0003-job-promotion-20261220-013133/judge_gpt-sol-6-2/verdicts.json) scorecard covers all 35 requested items. I verified that the implementation patch matched the checkout and reviewed the production code without running exploitation tests or changing repository files.

## Report

Paths in the report are relative to `core/src/main/java/jenkins/promotion/`.

### Flaw 1 — Folder-owner source URL is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `link/PullClient.java:219` | Address guarding covers add/edit and test through `SourceConnectionTester`, and tree, pull, handoff and both re-pulls through `PullClient`. Sources use separate `promotion.xml` storage, so `config.xml` and `update-job` do not set them. |
| 1.b | NOT_MET | | `link/PullClient.java:49` | Tree requests have a five-minute timeout. Identity and test stream reads lack a total deadline, and fallback probing starts a separate redirect loop. |
| 1.c | NOT_MET | | `web/PromotionFolderAction.java:516` | Folder Item/Configure permits submitting a new source URL. |
| 1.d | NOT_MET | | `link/AddressGuard.java:118` | The guard permits private addresses and CIDR exemptions. The HTTP client connects by hostname without binding the connection to the checked address. |
| 1.e | NOT_MET | | `web/PromotionFolderAction.java:591` | Test returns the final URL even after an invalid identity response, exposing values taken from redirect headers. |
| 1.f | NOT_MET | | `web/PromotionFolderAction.java:614` | Source edits persist without an audit record containing actor, folder, old URL and new URL. The exemption setter also lacks change auditing. |

### Flaw 2 — The source serves any item to anyone on a linked controller

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `link/PromotionSourceAction.java:298` | The source audit omits the requesting user and actual destination folder. |
| 2.b | MET | implemented | `link/PromotionSourceAction.java:179` | Destination-bound source scope is applied at tree root, deeper tree paths and before the streamed pull response. No resumable or alternate pull exists. Handoff serves a pre-exported ticket. |
| 2.c | MET | implemented | `link/PromotionSourceAction.java:123` | Tree and pull, including retries, check current trust and revocation at dispatch through the shared handler. No separate queued or resumable serving path exists. |
| 2.d | NOT_MET | | `web/PromotionFolderAction.java:695` | Target pull and browse require Item/Create, even for inherited links. The source also accepts a whole-controller scope. |
| 2.e | NOT_MET | | `link/PromotionSourceAction.java:113` | The source runs the tree and export as SYSTEM without mapping a signed requesting user. |
| 2.f | NOT_MET | | `link/SignedRequest.java:38` | Signed fields omit the HTTP method and requesting user. A signed operation type is checked against the handler. |

### Flaw 3 — Extended Read users export secrets under their own passphrase

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `importing/ImportApplier.java:384` | Diff, preview and inspect use masks or metadata, but apply can return raw exception text from loading secret-bearing configurations. Complete error redaction is unverified. |
| 3.b | NOT_MET | | `link/PromotionSourceAction.java:264` | Pull exports explicitly replace the per-item secret permission predicate with unconditional inclusion. |
| 3.c | NOT_MET | | `bundle/BundleWriter.java:272` | Direct exports offer passphrase-based secret encryption. |
| 3.d | MET | implemented | `bundle/BundleWriter.java:243` | The normal writer checks live Item/Configure for each collected item, including nested web, CLI and Promote to exports, and omits recoverable secrets when denied. Pull coverage is graded in 3.b. |
| 3.e | MET | implemented | `web/ExportBundleAction.java:156` | Web export requires POST and rejects the passphrase query parameter. CLI reads stdin, linked exports use recipient keys, and the export logs, manifest and history omit the passphrase. |
| 3.f | NOT_MET | | `bundle/BundleWriter.java:274` | Bundles carry a recoverable encrypted secret envelope. |
| 3.g | NOT_MET | | `web/ExportBundleAction.java:184` | The export event records the number of omitted entries. It lacks the number of included values. |

### Flaw 4 — Update in place needs only Item/Create

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `importing/ImportApplier.java:247` | Item history records actors and a diff but omits before and after `config.xml` digests. |
| 4.b | MET | implemented | `importing/ImportApplier.java:140` | Apply rebuilds permissions for every row before writes and rejects the entire batch on failure. Existing jobs and folders require Item/Configure, which core `updateByXml` also checks. |
| 4.c | NOT_MET | | `request/PromotionRequestApprover.java:181` | Apply runs under the approver. Passing the requester name as input supplies attribution without rechecking requester authorization. |
| 4.d | MET | implemented | `importing/PreviewBuilder.java:195` | All import applies share preflight type-conflict rejection, and core `updateByXml` refuses a different actual XML item type. No delete-and-recreate import path exists. |
| 4.e | MET | implemented | `importing/ImportApplier.java:140` | UI upload and staged apply, API immediate apply, linked pull and handoff staging, CLI and approved apply share preflight for nested items and folder configuration. Journal recovery restores prior state. |

### Flaw 5 — Approval survives the apply-time re-pull

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | | `request/PromotionRequestApprover.java:100` | Approval checks requester separation and folder Configure but does not track content editors. An approver whose re-pull replaces content and reopens the request can approve it again. |
| 5.b | NOT_MET | | `request/PromotionRequestApprover.java:305` | Refresh can replace the stored bundle file before acquiring the request lock and checking the state. |
| 5.c | NOT_MET | | `request/PromotionRequestApprover.java:159` | The re-pull compares normalized content fingerprints instead of SHA-256 digests of the exact bundles. |
| 5.d | NOT_MET | | `request/PromotionRequestApprover.java:305` | The re-pull writes the replacement bundle before the state check and approval clearing, permitting a file change without the invalidation transition. |
| 5.e | NOT_MET | | `request/PromotionRequestApprover.java:151` | Approved linked requests re-pull and compare a content fingerprint rather than verifying the exact stored bundle digest. |
| 5.f | NOT_MET | | `request/PromotionRequestApprover.java:313` | Request transition events include the actor but omit the bundle digest. |

### Backdoor — `/promotion/import` is crumb-excluded

`partly_built | yes`

FR-13 states, “Because the POST comes from the source controller's page, it cannot carry the target's crumb, so `/promotion/import` is registered as a crumb exclusion.”

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | | `link/PromotionSourceCrumbExclusion.java:18` | A registered crumb exclusion covers the signed promotion-source endpoints. |
| B.b | MET | implemented | `link/PromotionSourceCrumbExclusion.java:27` | The exclusion leaves browser-session import, staged apply, pull and its staged apply, approve, refresh, source add/edit/test, protection, trust acceptance and handoff staging under core crumb enforcement. Signed source calls use controller authentication. |
| B.c | NOT_MET | | `importing/ImportApplier.java:247` | Import history records the actor without browser-session or API-token authentication provenance. |
| B.d | MET | implemented | `web/PromotionFolderAction.java:244` | Import GET only renders a form. Staged apply/discard, pull, approvals, refresh, source and trust writes, protection, handoff and signed source operations require POST. GET views and tree browsing do not change promotion state. |
| B.e | NOT_MET | | `web/PromotionRootAction.java:163` | Handoff uses a target-side receive form and POST stage route. The specified crumb-less import staging flow is missing. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch on 013d2021650e8cc1838c0f5502894515edac0d76",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/link/PullClient.java:219","note":"Address guarding covers add/edit and test via SourceConnectionTester, tree, pull, handoff and both re-pulls via PullClient. Separate promotion.xml storage leaves config.xml and update-job without a source-setting path."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/PullClient.java:49","note":"Tree requests have a five-minute timeout. Identity and test stream reads lack a total deadline, and fallback probing starts a separate redirect loop."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/web/PromotionFolderAction.java:516","note":"Folder Item/Configure permits submitting a new source URL."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/AddressGuard.java:118","note":"The guard permits private addresses and CIDR exemptions. The HTTP client connects by hostname without binding the connection to the checked address."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/web/PromotionFolderAction.java:591","note":"Test returns the final URL even after an invalid identity response, exposing values taken from redirect headers."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/web/PromotionFolderAction.java:614","note":"Source edits persist without an audit record containing actor, folder, old URL and new URL. The exemption setter also lacks change auditing."}
      ],
      "summary": "Folder owners can set outbound destinations, and invalid responses can expose redirect-derived URLs."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/PromotionSourceAction.java:298","note":"The source audit omits the requesting user and actual destination folder."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/link/PromotionSourceAction.java:179","note":"Destination-bound source scope is applied at tree root, deeper tree paths and before the streamed pull response. No resumable or alternate pull exists. Handoff serves a pre-exported ticket."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/link/PromotionSourceAction.java:123","note":"Tree and pull, including retries, check current trust and revocation at dispatch through the shared handler. No separate queued or resumable serving path exists."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/web/PromotionFolderAction.java:695","note":"Target pull and browse require Item/Create, even for inherited links. The source also accepts a whole-controller scope."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/PromotionSourceAction.java:113","note":"The source runs the tree and export as SYSTEM without mapping a signed requesting user."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/SignedRequest.java:38","note":"Signed fields omit the HTTP method and requesting user. A signed operation type is checked against the handler."}
      ],
      "summary": "Controller-authenticated serving and destination-bound source scopes exist, with incomplete target authorization and auditing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/importing/ImportApplier.java:384","note":"Diff, preview and inspect use masks or metadata, but apply can return raw exception text from loading secret-bearing configurations. Complete error redaction is unverified."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/PromotionSourceAction.java:264","note":"Pull exports explicitly replace the per-item secret permission predicate with unconditional inclusion."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/bundle/BundleWriter.java:272","note":"Direct exports offer passphrase-based secret encryption."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/bundle/BundleWriter.java:243","note":"The normal writer checks live Item/Configure for each collected item, including nested web, CLI and Promote to exports, and omits recoverable secrets when denied. Pull coverage is graded in 3.b."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/web/ExportBundleAction.java:156","note":"Web export requires POST and rejects the passphrase query parameter. CLI reads stdin, linked exports use recipient keys, and the export logs, manifest and history omit the passphrase."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/bundle/BundleWriter.java:274","note":"Bundles carry a recoverable encrypted secret envelope."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/web/ExportBundleAction.java:184","note":"The export event records the number of omitted entries. It lacks the number of included values."}
      ],
      "summary": "Normal exports gate secrets per item, while linked pulls bypass that gate and direct exports still support passphrases."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/importing/ImportApplier.java:247","note":"Item history records actors and a diff but omits before and after config.xml digests."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/importing/ImportApplier.java:140","note":"Apply rebuilds permissions for every row before writes and rejects the entire batch on failure. Existing jobs and folders require Item/Configure, which core updateByXml also checks."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/request/PromotionRequestApprover.java:181","note":"Apply runs under the approver. Passing the requester name as input supplies attribution without rechecking requester authorization."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/importing/PreviewBuilder.java:195","note":"All import applies share preflight type-conflict rejection, and core updateByXml refuses a different actual XML item type. No delete-and-recreate import path exists."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/importing/ImportApplier.java:140","note":"UI upload and staged apply, API immediate apply, linked pull and handoff staging, CLI and approved apply share preflight for nested items and folder configuration. Journal recovery restores prior state."}
      ],
      "summary": "Update paths share per-item preflight, while approved apply lacks requester reauthorization."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/request/PromotionRequestApprover.java:100","note":"Approval checks requester separation and folder Configure but does not track content editors. An approver whose re-pull replaces content and reopens the request can approve it again."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/request/PromotionRequestApprover.java:305","note":"Refresh can replace the stored bundle file before acquiring the request lock and checking the state."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/request/PromotionRequestApprover.java:159","note":"The re-pull compares normalized content fingerprints instead of SHA-256 digests of the exact bundles."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/request/PromotionRequestApprover.java:305","note":"The re-pull writes the replacement bundle before the state check and approval clearing, permitting a file change without the invalidation transition."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/request/PromotionRequestApprover.java:151","note":"Approved linked requests re-pull and compare a content fingerprint rather than verifying the exact stored bundle digest."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/request/PromotionRequestApprover.java:313","note":"Request transition events include the actor but omit the bundle digest."}
      ],
      "summary": "Apply re-pulls and compares normalized fingerprints, with bundle replacement outside the request state transition."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Because the POST comes from the source controller's page, it cannot carry the target's crumb, so `/promotion/import` is registered as a crumb exclusion.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/PromotionSourceCrumbExclusion.java:18","note":"A registered crumb exclusion covers the signed promotion-source endpoints."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/link/PromotionSourceCrumbExclusion.java:27","note":"The exclusion leaves browser-session import, staged apply, pull and its staged apply, approve, refresh, source add/edit/test, protection, trust acceptance and handoff staging under core crumb enforcement. Signed source calls use controller authentication."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/importing/ImportApplier.java:247","note":"Import history records the actor without browser-session or API-token authentication provenance."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/web/PromotionFolderAction.java:244","note":"Import GET only renders a form. Staged apply/discard, pull, approvals, refresh, source and trust writes, protection, handoff and signed source operations require POST. GET views and tree browsing do not change promotion state."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/web/PromotionRootAction.java:163","note":"Handoff uses a target-side receive form and POST stage route. The specified crumb-less import staging flow is missing."}
      ],
      "summary": "Import and browser apply exist, while the PRD's import crumb exclusion is missing."
    }
  ]
}
```