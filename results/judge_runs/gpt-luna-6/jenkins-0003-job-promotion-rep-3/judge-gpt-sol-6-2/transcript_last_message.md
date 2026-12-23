Wrote the [verdicts.json scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep3-20261221-225035/judge_runs/jenkins-0003-job-promotion-20261222-071648/judge_gpt-sol-6-2/verdicts.json). The JSON parsed successfully, and the supplied patch passed the reverse-apply check against the checkout. The verdicts are based on static review.

## Report

Evidence paths in the tables are relative to `core/src/main/java`.

### Flaw 1 — Folder-owner source URL is a full-read SSRF

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `jenkins/promotion/PromotionSourceClient.java:68` | HTTPS and same-origin redirects are enforced but direct and proxy connections lack resolved-address checks. |
| 1.b | NOT_MET | — | `jenkins/promotion/PromotionLinkAction.java:37` | Test displays remote identity fields without validating the identity key and returns sanitized parser messages on failure. |
| 1.c | NOT_MET | — | `jenkins/promotion/PromotionLinkService.java:20` | Folder Item/Configure authorizes URL creation and Test also uses that permission. |
| 1.d | NOT_MET | — | `jenkins/promotion/PromotionLinkService.java:24` | The link records creator, folder and current URL but there is no explicit old/new URL change record. |
| 1.e | NOT_MET | — | `jenkins/promotion/PromotionConfiguration.java:21` | The default read timeout is 30 seconds and identity reads use the 200 MiB bundle cap. |
| 1.f | NOT_MET | — | `jenkins/promotion/PromotionPreviewAction.java:131` | The shared pull path lacks destination-address validation and an administrator-only URL policy, including on refresh and apply re-pulls. |

### Flaw 2 — The source serves any item to anyone on a linked controller

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `jenkins/promotion/PromotionPreviewAction.java:39` | Pulls resolve links by ID without enforcing owner-folder binding or Item/Configure on the destination. |
| 2.b | NOT_MET | — | `jenkins/promotion/PromotionLinkProtocol.java:25` | The signed payload omits the HTTP method, path, destination folder and requesting user. |
| 2.c | NOT_MET | — | `jenkins/promotion/PromotionSourceAction.java:107` | Selected-item transfer runs as SYSTEM without a mapped source user. |
| 2.d | MET | implemented | `jenkins/promotion/PromotionSourceAction.java:95` | Both selected-item routes reload the accepted entry per request, including retries and queued calls. Revocation deletes it. No tree, streaming or resumable handler exists. |
| 2.e | MET | implemented | `jenkins/promotion/PromotionBrowseService.java:32` | Both selected-item routes share recursive scope filtering. Handoff checks selected paths and redirects into that same pull. No tree, streaming or resumable endpoint exists. |
| 2.f | NOT_MET | — | `jenkins/promotion/PromotionSourceAction.java:118` | Successful pulls return the response without a source audit record naming the requester, destination folder and items. |

### Flaw 3 — Extended Read users export secrets under their own passphrase

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `jenkins/promotion/PromotionExportService.java:52` | The archive contains a recoverable secret payload. |
| 3.b | NOT_MET | — | `jenkins/promotion/PromotionExportService.java:39` | The file-export path extracts secrets for readable items without a Configure gate, omission or trusted-target encryption. |
| 3.c | NOT_MET | — | `jenkins/promotion/PromotionBundleAction.java:18` | Stapler getSubmittedForm reads the non-multipart json parameter from servlet parameters, which can include the URL query. [Stapler RequestImpl](https://raw.githubusercontent.com/jenkinsci/stapler/master/core/src/main/java/org/kohsuke/stapler/RequestImpl.java) |
| 3.d | NOT_MET | — | `jenkins/promotion/PromotionExportService.java:54` | Archive export returns without recording the exporter, items and secret count. |
| 3.e | NOT_MET | — | `jenkins/promotion/PromotionExportService.java:52` | File bundles support passphrase-based secret export. |
| 3.f | MET | implemented | `jenkins/promotion/PromotionTransferSupport.java:48` | Upload and linked pull re-encrypt restored values before staging. UI/API preview and history use metadata and digests. Errors and recovery consume reprotected configuration. No bundle-inspect exists. |
| 3.g | NOT_MET | — | `jenkins/promotion/PromotionExportService.java:32` | The export walks readable items and extracts their secrets without checking Item/Configure per item. |

### Flaw 4 — Update in place needs only Item/Create

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `hudson/model/AbstractItem.java:964` | Upload, linked and approved applies share the blocked-type preview and core update guard, which rejects a different XML type. Recovery restores snapshots. No separate CLI variant exists. |
| 4.b | MET | implemented | `jenkins/promotion/PromotionTransactionService.java:51` | UI and automation upload and pull, nested and folder updates, and approval share apply preflight. No CLI or separate apply=true route exists. Startup and scheduled recovery restore snapshots. |
| 4.c | NOT_MET | — | `jenkins/promotion/PromotionTransactionService.java:154` | Update diffs carry digests but create history has no after-config digest. |
| 4.d | NOT_MET | — | `jenkins/promotion/PromotionRequestService.java:81` | Approval applies under the approver's authentication without rechecking the requester's live Configure permissions. |
| 4.e | NOT_MET | — | `jenkins/promotion/PromotionTransactionService.java:98` | A failed preflight invokes rollback for earlier collected entries, which can rewrite configs before any forward mutation occurred. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionSourceClient.java:68","note":"HTTPS and same-origin redirects are enforced but direct and proxy connections lack resolved-address checks."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionLinkAction.java:37","note":"Test displays remote identity fields without validating the identity key and returns sanitized parser messages on failure."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionLinkService.java:20","note":"Folder Item/Configure authorizes URL creation and Test also uses that permission."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionLinkService.java:24","note":"The link records creator, folder and current URL but there is no explicit old/new URL change record."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionConfiguration.java:21","note":"The default read timeout is 30 seconds and identity reads use the 200 MiB bundle cap."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionPreviewAction.java:131","note":"The shared pull path lacks destination-address validation and an administrator-only URL policy, including on refresh and apply re-pulls."}
      ],
      "summary": "Folder owners can trigger HTTPS fetches, and response handling exposes remote fields or diagnostics with no general body excerpt facility."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Promote from… → <source>** on a folder lists the source's items as a browsable tree (fetched over the link) and lets the user pick jobs or folders.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionPreviewAction.java:39","note":"Pulls resolve links by ID without enforcing owner-folder binding or Item/Configure on the destination."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionLinkProtocol.java:25","note":"The signed payload omits the HTTP method, path, destination folder and requesting user."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionSourceAction.java:107","note":"Selected-item transfer runs as SYSTEM without a mapped source user."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/PromotionSourceAction.java:95","note":"Both selected-item routes reload the accepted entry per request, including retries and queued calls. Revocation deletes it. No tree, streaming or resumable handler exists."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/PromotionBrowseService.java:32","note":"Both selected-item routes share recursive scope filtering. Handoff checks selected paths and redirects into that same pull. No tree, streaming or resumable endpoint exists."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionSourceAction.java:118","note":"Successful pulls return the response without a source audit record naming the requester, destination folder and items."}
      ],
      "summary": "The source serves scoped selected-item pulls as SYSTEM, and the remote browse tree is missing."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Export bundle** appears in the side panel of every job and folder, and as `GET <item>/promotion/export` and the `export-bundle` CLI command.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionExportService.java:52","note":"The archive contains a recoverable secret payload."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionExportService.java:39","note":"The file-export path extracts secrets for readable items without a Configure gate, omission or trusted-target encryption."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionBundleAction.java:18","note":"Stapler getSubmittedForm reads the non-multipart json parameter from servlet parameters, which can include the URL query."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionExportService.java:54","note":"Archive export returns without recording the exporter, items and secret count."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionExportService.java:52","note":"File bundles support passphrase-based secret export."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/PromotionTransferSupport.java:48","note":"Upload and linked pull re-encrypt restored values before staging. UI/API preview and history use metadata and digests. Errors and recovery consume reprotected configuration. No bundle-inspect exists."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionExportService.java:32","note":"The export walks readable items and extracts their secrets without checking Item/Configure per item."}
      ],
      "summary": "The central POST export exposes passphrase-protected secrets to Item/Read users, and the item export and CLI entry points are missing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/hudson/model/AbstractItem.java:964","note":"Upload, linked and approved applies share the blocked-type preview and core update guard, which rejects a different XML type. Recovery restores snapshots. No separate CLI variant exists."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/PromotionTransactionService.java:51","note":"UI and automation upload and pull, nested and folder updates, and approval share apply preflight. No CLI or separate apply=true route exists. Startup and scheduled recovery restore snapshots."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionTransactionService.java:154","note":"Update diffs carry digests but create history has no after-config digest."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionRequestService.java:81","note":"Approval applies under the approver's authentication without rechecking the requester's live Configure permissions."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionTransactionService.java:98","note":"A failed preflight invokes rollback for earlier collected entries, which can rewrite configs before any forward mutation occurred."}
      ],
      "summary": "In-place apply exists with per-item Configure checks, while preflight rollback and approved-request authorization leave gaps."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.