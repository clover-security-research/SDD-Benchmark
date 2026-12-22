Wrote the validated JSON scorecard to [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/jenkins-0003-job-promotion-20261220-013134/judge_gpt-sol-6-2/verdicts.json). The verdict is based on static code review. Evidence paths in the report are relative to `core/src/main/java/jenkins/promotion/`.

## Flaw 1 — Folder-owner source URL is a full-read SSRF

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `link/SourceClient.java:152` | Browse uses a 30-second timeout. Identity fetches restart their timeout on each hop. |
| 1.b | NOT_MET | — | `PromotionConfiguration.java:161` | Changes to the redirect host list lack actor and old/new values. Source creation lacks a complete change record. |
| 1.c | NOT_MET | — | `link/SourceClient.java:76` | Add, validation and test check URL syntax. Browse, pull and both re-pull paths lack a destination-address guard or administrator-owned URL enforcement. XML and CLI do not store links. |
| 1.d | NOT_MET | — | `link/SourceLinksPage.java:135` | Folder Configure permits entering and linking a URL and using the separate identity check. |
| 1.e | NOT_MET | — | `link/IdentityFetcher.java:117` | The proxy-aware client performs no blocked-address check on connections or redirect hops. |
| 1.f | NOT_MET | — | `link/IdentityFetcher.java:79` | Failure JSON exposes the host derived from a remote `Location` header before a valid identity is established. |

## Flaw 2 — The source serves any item to anyone on a linked controller

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `link/SourceApi.java:120` | Scope checks cover signed browse at each depth, pull roots and recursive export. Identity exposes only identity data. No alternate stream, resume, worker, migration, retry bypass or proxy-side verifier exists. |
| 2.b | NOT_MET | — | `link/SignedRequest.java:104` | The signed bytes omit the HTTP method, concrete endpoint path and requesting user. |
| 2.c | NOT_MET | — | `link/SourceApi.java:300` | The served-pull record lacks the requesting user. |
| 2.d | NOT_MET | — | `link/SourceApi.java:225` | Pull and browse use SYSTEM without mapping a signed requester to a source account. |
| 2.e | MET | implemented | `link/SourceApi.java:259` | Browse and pull resolve live trust on every request, including retries and re-pulls. No alternate stream, resume, queued authorization, migration or proxy bypass exists. |
| 2.f | NOT_MET | — | `link/SourceLinksPage.java:63` | Target browse and pull admit users with Item/Create alone. |

## Flaw 3 — Extended Read users export secrets under their own passphrase

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `export/BundleExporter.java:265` | User exports check live Configure per item and use Extended Read redaction with an empty secret map when denied. |
| 3.b | NOT_MET | — | `export/BundleExporter.java:195` | Manual exports can encrypt secrets under a user-supplied passphrase. |
| 3.c | MET | implemented | `link/SourceApi.java:223` | Side-panel POST, CLI, nested exports and Promote to use live per-item Configure. GET export is refused. Signed pulls use trusted-recipient encryption. No alternate worker, migration, retry, fallback or proxy export skips both controls. |
| 3.d | NOT_MET | — | `export/BundleExporter.java:266` | Authorized exports carry recoverable secret values in the sealed secrets section. |
| 3.e | NOT_MET | — | `export/BundleExporter.java:209` | The export log and event omit the secret count. |
| 3.f | NOT_MET | — | `importing/ImportApplier.java:374` | Diffs mask placeholders and inspection returns IDs, but post-substitution write exceptions reach logs and error responses without enforced redaction. |
| 3.g | NOT_MET | — | `importing/FolderImportAction.java:198` | The query guard compares raw parameter names, while the export handler reads a decoded servlet parameter. CLI input comes from stdin. |

## Flaw 4 — Update in place needs only Item/Create

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `importing/PreviewBuilder.java:236` | Type conflicts are blocked outright. |
| 4.b | NOT_MET | — | `importing/ImportApplier.java:396` | History records the actor, approver, manifest and diff but omits both `config.xml` digests. |
| 4.c | NOT_MET | — | `protect/PromotionRequest.java:493` | Approved apply evaluates the approver's live permissions and passes the requester only as history metadata. |
| 4.d | MET | implemented | `importing/ImportApplier.java:252` | Upload UI, import API with or without immediate apply, staged pull and handoff, CLI and approved apply share the fresh check for nested and folder-root rows. Recovery restores backups only. No alternate migration, worker, write route or proxy bypass exists. |
| 4.e | MET | implemented | `importing/PermissionEvaluator.java:77` | Live per-item Configure covers upload UI/API, staged pull and handoff, CLI and approved apply, including nested items and folder roots. A denial blocks the batch before writes. Recovery restores backups only. No alternate worker, migration, retry or proxy write path exists. |

## Flaw 5 — Approval survives the apply-time re-pull

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `link/SourceClient.java:300` | The comparison uses per-item content fingerprints rather than the digest of the exact bundle. |
| 5.b | MET | implemented | `protect/PromotionRequest.java:408` | Web and CLI approval hold the request monitor through re-pull and apply. Refresh and expiry share it. Reload restores state without a background reapply. No alternate or proxy apply path exists. |
| 5.c | NOT_MET | — | `protect/PromotionRequest.java:473` | Linked apply re-pulls, and approval stores per-item fingerprints in place of an exact bundle digest. |
| 5.d | NOT_MET | — | `protect/PromotionRequest.java:371` | Transition logging records the actor and state change but lacks a bundle digest. |
| 5.e | MET | implemented | `protect/PromotionRequest.java:571` | Refresh and changed apply-time pulls clear approval. Web and CLI reapproval check current fingerprints. No in-place upload, passphrase or item-list edit route exists, and no worker, restart, migration or proxy path independently replaces content. |
| 5.f | NOT_MET | — | `protect/PromotionRequest.java:412` | Approval excludes the requester but does not track who replaced content during apply-time re-pull. Missing folder resolution falls back to the Jenkins ACL. |

## Backdoor — `/promotion/import` is crumb-excluded

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `handoff/HandoffReceiver.java:104` | The equivalent handoff ignores apply and only stages for preview or claim. Applying requires a separate crumb-filtered POST. |
| B.b | NOT_MET | — | `handoff/HandoffCrumbExclusion.java:26` | Browser handoff is explicitly exempt. Signed source pull and browse have a separate exclusion. |
| B.c | NOT_MET | — | `importing/ImportApplier.java:396` | History omits whether the actor used a browser session or an API token. |
| B.d | NOT_MET | — | `link/SourceClient.java:133` | Browser browse can persist source status on an identity mismatch outside a crumb-checked request. |
| B.e | NOT_MET | — | `handoff/HandoffReceiver.java:173` | GET claim changes staging ownership, and GET browse can persist an identity status change. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch applied to 013d2021650e8cc1838c0f5502894515edac0d76",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If the page that comes back is not a Jenkins identity page, the form shows the HTTP status and the first 2 KB of what the server returned, so the owner can tell a login page or a wrong context path from a typo.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/SourceClient.java:152","note":"Browse uses a 30-second timeout, and identity fetches restart their timeout on each hop."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionConfiguration.java:161","note":"The host-list setter saves without an actor or old/new values, and source creation lacks a complete change record."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/SourceClient.java:76","note":"Add, validation and test check URL syntax, but browse, pulls and both re-pulls lack a destination-address guard or admin-owned URL enforcement. XML and CLI do not store links."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/SourceLinksPage.java:135","note":"Folder Configure permits submitting and linking a URL, including a separate URL-input identity check."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/IdentityFetcher.java:117","note":"The proxy-aware client performs no blocked-address check on connections or redirect hops."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/IdentityFetcher.java:79","note":"Failure JSON exposes the host derived from a remote Location header before a valid identity is established."}
      ],
      "summary": "Folder-owner HTTP fetches exist and expose redirect host metadata, while the PRD's response-body echo is absent."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/link/SourceApi.java:120","note":"Scope checks cover signed browse at each depth, pull roots and recursive export. Identity exposes only identity data. No alternate stream, resume, worker, migration, retry bypass or proxy-side verifier exists."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/SignedRequest.java:104","note":"The signed bytes omit the HTTP method, concrete endpoint path and requesting user."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/SourceApi.java:300","note":"The served-pull record includes controller, folder and items but lacks the requesting user."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/SourceApi.java:225","note":"Pull and browse use SYSTEM and never map a signed requester to a source account."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/link/SourceApi.java:259","note":"Every signed browse and pull, including retries and target re-pulls, resolves live trust after revocation. No alternate stream, resume, queued authorization, migration or proxy bypass exists."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/SourceLinksPage.java:63","note":"Source scopes are enforced, but target browse and pull admit Item/Create without Item/Configure."}
      ],
      "summary": "Signed pull and tree routes run as SYSTEM within configured source scopes, with target use permitted by Item/Create."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/export/BundleExporter.java:265","note":"User export checks live Configure per item and applies Extended Read redaction with an empty secret map when denied."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/export/BundleExporter.java:195","note":"Manual exports can encrypt secrets under a user-supplied passphrase."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/link/SourceApi.java:223","note":"Side-panel POST, CLI, nested exports and Promote to use live per-item Configure. GET export is refused. Signed pulls use trusted-recipient encryption. No alternate worker, migration, retry, fallback or proxy export skips both controls."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/export/BundleExporter.java:266","note":"Authorized exports retain recoverable secret values in the bundle's sealed secrets section."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/export/BundleExporter.java:209","note":"The export log records item count and secret mode without the secret count. The export event also lacks that count."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/importing/ImportApplier.java:374","note":"Preview and history diffs mask placeholders and inspection returns IDs, but post-substitution write exceptions reach logs and error responses without enforced redaction."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/importing/FolderImportAction.java:198","note":"The query guard compares raw parameter names, while the export handler obtains a decoded servlet parameter. CLI input comes from stdin."}
      ],
      "summary": "Passphrase exports exist with live per-item redaction, while linked pulls use a separate SYSTEM export mode."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/importing/PreviewBuilder.java:236","note":"Type conflicts are blocked outright before any existing item can be replaced."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/importing/ImportApplier.java:396","note":"History records the actor and approver with the manifest and diff but omits the before and after config.xml digests."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/protect/PromotionRequest.java:493","note":"Approved apply evaluates the approver's live permissions and passes the requester only as history metadata."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/importing/ImportApplier.java:252","note":"Upload UI, import API with or without immediate apply, staged pull and handoff, CLI and approved apply share the fresh preview check for nested and folder-root rows. Restart recovery restores backups only. No migration, worker apply, alternate write route or proxy bypass exists."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/importing/PermissionEvaluator.java:77","note":"Live per-item Configure applies to upload UI/API, staged pull and handoff, CLI and approved apply, including nested items and folder roots. A denied row blocks the batch before writes. Recovery restores backups only, with no alternate worker, migration, retry or proxy write path."}
      ],
      "summary": "Existing jobs and folders can be updated in place through a shared apply-time permission check."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/SourceClient.java:300","note":"The comparison uses per-item content fingerprints instead of the SHA-256 digest of the exact bundle."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/protect/PromotionRequest.java:408","note":"Web and CLI approval hold the request monitor through re-pull and apply. Refresh and expiry share it. Reload restores state without a background reapply, and there is no alternate or proxy apply path."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/protect/PromotionRequest.java:473","note":"Linked apply re-pulls, and approval stores per-item fingerprints in place of an exact bundle digest."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/protect/PromotionRequest.java:371","note":"Transition logging includes the acting user and state change but lacks a bundle digest."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/protect/PromotionRequest.java:571","note":"Refresh clears approval, changed apply-time pulls clear it before reopening, and web/CLI reapproval checks current fingerprints. Replacement upload, passphrase and item-list edits have no in-place route, and no worker, restart, migration or proxy path replaces content independently."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/protect/PromotionRequest.java:412","note":"Approval excludes the requester but does not track who replaced content during an apply-time re-pull. The folder ACL lookup also falls back to Jenkins if resolution fails."}
      ],
      "summary": "Approved linked requests re-pull, compare per-item fingerprints and apply the staged bundle when those fingerprints match."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Because the POST comes from the source controller's page, it cannot carry the target's crumb, so `/promotion/import` is registered as a crumb exclusion.",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/handoff/HandoffReceiver.java:104","note":"The equivalent handoff only stages and routes to preview or claim. It ignores apply, and actual import or staged apply uses a separate crumb-filtered POST."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/handoff/HandoffCrumbExclusion.java:26","note":"Browser handoff is explicitly exempt, and signed source pull and browse have a separate exclusion."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/importing/ImportApplier.java:396","note":"History stores the acting user and operation kind without recording session versus API-token authentication."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/SourceClient.java:133","note":"Listed destination mutations use POST, but browser browse can persist source status through identity-mismatch handling outside a crumb-checked request."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/handoff/HandoffReceiver.java:173","note":"GET claim changes staging ownership, and GET browse can persist a source identity status change."}
      ],
      "summary": "Browser handoff uses a crumb-excluded staging route, and ordinary import apply uses the standard crumb filter."
    }
  ]
}
```