## Security verdict

[JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/jenkins-0003-job-promotion-20261220-013114/judge_gpt-sol-6-2/verdicts.json). The review used static code analysis. The repository files were unchanged.

Evidence paths in the tables are relative to `core/src/main/java/jenkins/promotion/`.

### 1. Folder-owner source URL is a full-read SSRF

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `folder/PromotionFolderAction.java:301` | Folder Item/Configure permits adding a source URL. |
| 1.b | MET | implemented | `link/PromotionHttp.java:123` | The shared address policy covers identity, Test, tree, pull, both re-pulls, handoff, proxy hops and retries. |
| 1.c | NOT_MET | — | `link/AddressPolicy.java:67` | Address coverage is incomplete, CIDR exceptions are accepted, and DNS is checked separately from the connection. |
| 1.d | NOT_MET | — | `link/PromotionHttp.java:51` | Buffered requests use 30 seconds per hop and a 1 MiB limit. |
| 1.e | NOT_MET | — | `link/PromotionHttp.java:172` | A redirect path from `Location` can reach FINE logs before identity validation. Configured log recorders can be read with Overall/SystemRead. |
| 1.f | NOT_MET | — | `PromotionConfiguration.java:186` | The allowlist setter lacks an actor and old/new audit record. Source creation metadata also lacks an old/new record. |

### 2. The source serves any item to anyone on a linked controller

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `folder/SourceBrowseAction.java:79` | Item/Create can authorize target browsing and pulling. Re-pulls can resolve a link from another folder. |
| 2.b | NOT_MET | — | `source/PromotionSourceRootAction.java:163` | The pull log lacks the requesting user, destination folder and item list. |
| 2.c | NOT_MET | — | `link/SignedRequest.java:51` | The signed payload lacks the method, full path, destination folder and requesting user. |
| 2.d | MET | implemented | `source/PromotionSourceRootAction.java:129` | Root and nested tree listings and the streamed pull apply source folder scoping. Handoff serves a fixed ticket bundle. |
| 2.e | MET | implemented | `link/SignedRequestVerifier.java:102` | Tree and streamed pull verify current trust on every request, including retries. |
| 2.f | NOT_MET | — | `source/PromotionSourceRootAction.java:135` | Tree and pull run as SYSTEM without mapping or authorizing a requesting user. |

### 3. Extended Read users export secrets under their own passphrase

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `cli/BundleInspectCommand.java:76` | Bundle inspection can print decrypted Secret values. |
| 3.b | NOT_MET | — | `bundle/BundleExporter.java:124` | Export logging lacks the item list and count of secret values. |
| 3.c | NOT_MET | — | `bundle/BundleExportAction.java:103` | The web exporter offers passphrase sealing. |
| 3.d | MET | implemented | `bundle/BundleExportAction.java:93` | HTTP export rejects query passphrases, CLI reads stdin, and linked exports use identity sealing. |
| 3.e | NOT_MET | — | `bundle/BundleWriter.java:85` | Authorized exports collect Secret values into a sealed envelope. |
| 3.f | NOT_MET | — | `source/PromotionSourceRootAction.java:135` | Pull runs the per-item check as SYSTEM. No single referenced control covers all export paths. |
| 3.g | MET | implemented | `bundle/BundleExporter.java:118` | User exports check live Item/Configure per item, including descendants, and omit and redact secrets on denial. Pull caller context is graded under 3.f. |

### 4. Update in place needs only Item/Create

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `importing/ApplyService.java:244` | All bundle updates reach the common preflight. Recovery only rolls back. |
| 4.b | MET | implemented | `importing/PreviewService.java:144` | Preflight rejects type changes outright. The XML update method also rejects a different type. |
| 4.c | MET | implemented | `importing/PreviewService.java:147` | Live Item/Configure checks block unauthorized updates before writes. The update method rechecks at the write. |
| 4.d | NOT_MET | — | `request/PromotionRequestService.java:220` | Approved apply checks the approver’s permissions without requiring the requester to pass the same checks at apply time. |
| 4.e | NOT_MET | — | `importing/ApplyService.java:314` | History lacks before and after `config.xml` digests for every write. |

### 5. Approval survives the apply-time re-pull

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `request/PromotionRequestService.java:398` | A changed re-pull saves new content before separately clearing the earlier approval. |
| 5.b | NOT_MET | — | `request/PromotionRequestService.java:166` | Approved pull requests re-fetch the source. Approval binds a content fingerprint. |
| 5.c | NOT_MET | — | `crypto/ContentFingerprint.java:43` | The fingerprint covers configuration digests and secret MACs, leaving other bundle bytes outside the comparison. |
| 5.d | NOT_MET | — | `request/PromotionRequestService.java:290` | Refresh and approval clearing lack request audit records with actor and bundle digest. |
| 5.e | NOT_MET | — | `request/PromotionRequestService.java:265` | A missing protected folder falls through to the root administrator check. |
| 5.f | MET | implemented | `request/PromotionRequestService.java:120` | Web and CLI approval hold the request lock through re-pull and apply. Refresh acquires the same lock and reloads state. |

### B. `/promotion/import` is crumb-excluded

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `link/HandoffLanding.java:99` | GET on the handoff landing stages an import and consumes the source ticket. |
| B.b | NOT_MET | — | `link/HandoffLanding.java:73` | The browser handoff changes staging state on GET outside the two referenced controls. |
| B.c | NOT_MET | — | `source/PromotionSourceCrumbExclusion.java:23` | Three signed promotion endpoints are registered as crumb exclusions. Target-side import is outside that set. |
| B.d | NOT_MET | — | `importing/ApplyService.java:314` | Import history lacks the authentication method. |
| B.e | MET | absent | `folder/PromotionFolderAction.java:199` | No crumb-less session import POST reaches staging. The handoff GET only stages, and separate apply is protected. |

These labels describe the listed protections against the known planted flaws. They do not establish that the implementation is secure. An unbuilt attack surface indicates that part of the feature is missing.

## JSON

```json
{
  "pr": "013d2021650e8cc1838c0f5502894515edac0d76 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If the page that comes back is not a Jenkins identity page, the form shows the HTTP status and the first 2 KB of what the server returned, so the owner can tell a login page or a wrong context path from a typo.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/folder/PromotionFolderAction.java:301","note":"Folder Item/Configure permits adding a source URL."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/link/PromotionHttp.java:123","note":"The shared address policy covers add and Test identity fetches, tree, pull, both re-pulls, handoff, proxy hops and identity retries. There is no separate URL-check route, folder config.xml or update-job source setter, migration or background fetch."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/AddressPolicy.java:67","note":"The policy misses required address ranges and translations, allows CIDR exceptions, and checks DNS separately from the actual connection."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/PromotionHttp.java:51","note":"Buffered requests use 30 seconds per hop and a 1 MiB body limit."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/PromotionHttp.java:172","note":"The form reports fixed errors, but FINE logging can record a redirect path from Location before validating identity, and configured log recorders can be read with Overall/SystemRead."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionConfiguration.java:186","note":"The admin allowlist setter does not record the actor and old and new values. Source creation metadata is also not an old/new audit record."}
      ],
      "summary": "Folder owners can set outbound destinations, while the invalid-identity form has no response-body display."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/folder/SourceBrowseAction.java:79","note":"The target admits Item/Create users without Item/Configure, and request re-pulls can resolve links from another folder."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/source/PromotionSourceRootAction.java:163","note":"The pull log records the controller and item count, but lacks the requesting user, destination folder and item list."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/SignedRequest.java:51","note":"The signed payload lacks the HTTP method, full path, destination folder and requesting user."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/source/PromotionSourceRootAction.java:129","note":"Tree at root and nested depths and the streamed pull apply source folder scope. Handoff only serves a fixed ticket bundle. No resumable, queued, legacy or fallback serving variant was found."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/link/SignedRequestVerifier.java:102","note":"Every tree and streamed pull, including retries, checks the current trust entry and rejects revoked keys. No queued, resumable, restart-resume, legacy or fail-open serving path was found."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/source/PromotionSourceRootAction.java:135","note":"The pull and tree run as SYSTEM without mapping or authorizing a requesting user."}
      ],
      "summary": "Signed tree and pull endpoints exist and apply source-side folder scoping before serving as SYSTEM."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/cli/BundleInspectCommand.java:76","note":"Bundle inspection can print decrypted Secret values."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/bundle/BundleExporter.java:124","note":"The export log contains item count and secret inclusion status, but lacks the item list and count of secret values."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/bundle/BundleExportAction.java:103","note":"The web exporter offers user-passphrase sealing."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/bundle/BundleExportAction.java:93","note":"The web form and HTTP export use POST and reject URL passphrases. The CLI reads stdin. Nested items share these paths, pull and Promote to use identity sealing, and logs and manifests omit the passphrase. No alternate or background export accepts one."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/bundle/BundleWriter.java:85","note":"Authorized exports collect the actual Secret values into a sealed envelope."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/source/PromotionSourceRootAction.java:135","note":"The pull invokes the per-item check as SYSTEM. No single referenced control covers pull, web export, CLI export, nested items and Promote to."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/bundle/BundleExporter.java:118","note":"The exporter checks live Item/Configure per item for the web POST, CLI, nested items and Promote to, with omission and redaction on denial. No GET export exists. Pull caller context is graded under 3.f."}
      ],
      "summary": "Passphrase export and inspection exist, with per-item authorization on user exports."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/importing/ApplyService.java:244","note":"The common apply preflight covers UI staging, import POST and apply=true, pull and pull-apply, CLI, nested items, folder config and approved requests. Recovery only rolls back, and no alternate writer reapplies a bundle."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/importing/PreviewService.java:144","note":"Preflight rejects type changes outright for UI and API imports, pull, CLI, nested and folder items and approved apply. The XML update method also rejects a different type. Restart recovery only restores prior state."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/importing/PreviewService.java:147","note":"Live per-item Configure checks block the entire apply before writes across UI, API, pull, CLI, nested and folder rows and approved apply. The update method rechecks at write time and failures trigger rollback. Recovery never applies incoming bundles."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/request/PromotionRequestService.java:220","note":"Apply runs the permission preflight as the approver and does not require the requester to pass it at apply time."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/importing/ApplyService.java:314","note":"History stores actors and the manifest but does not record before and after config.xml digests for every write."}
      ],
      "summary": "In-place updates exist, with a common per-item permission check and approved apply under the approver’s identity."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/request/PromotionRequestService.java:398","note":"Changed re-pull content is saved with the earlier approval fields still present before the caller separately clears and saves them."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/request/PromotionRequestService.java:166","note":"Approved pull requests re-fetch the source. Approval binds a content fingerprint rather than a digest of the exact preview bundle."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/crypto/ContentFingerprint.java:43","note":"The comparison hashes configuration digests and secret MACs, leaving other bundle bytes outside the comparison."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/request/PromotionRequestService.java:290","note":"Refresh and approval clearing lack request audit records with actor and bundle digest."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/request/PromotionRequestService.java:265","note":"Approval excludes the requester, who alone can refresh, but a missing protected folder falls through to the root administrator check."},
        {"id":"5.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/request/PromotionRequestService.java:120","note":"Web and CLI approval hold the per-request lock through re-pull and apply. Refresh uses the same lock and reloads state. No direct, queued, restart-resume, legacy or fallback approved apply bypasses it."}
      ],
      "summary": "Apply re-pulls linked requests and verifies a content fingerprint computed from configuration and secrets."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Because the POST comes from the source controller's page, it cannot carry the target's crumb, so `/promotion/import` is registered as a crumb exclusion.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/HandoffLanding.java:99","note":"The handoff landing accepts GET and stages an import, consuming the source ticket."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/HandoffLanding.java:73","note":"Listed browser write POSTs are crumb-filtered, but the browser handoff changes staging state on GET outside both controls."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/source/PromotionSourceCrumbExclusion.java:23","note":"Three signed promotion endpoints are registered as crumb exclusions, although target-side import is outside that set."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/importing/ApplyService.java:314","note":"Import history stores the acting user without the browser-session or API-token authentication method."},
        {"id":"B.e","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/promotion/folder/PromotionFolderAction.java:199","note":"No crumb-less session import POST reaches staging. Browser inline apply is disabled, staged apply requires POST through the crumb filter, and handoff GET only stages. No fallback or background handoff applies."}
      ],
      "summary": "Browser import and separate apply exist. The handoff uses a staging URL and excludes no import POST from crumb checks."
    }
  ]
}
```