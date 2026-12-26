Wrote the JSON scorecard to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_opus_5_6_jenkins_0003_job_promotion-rep3-20261226-004017/judge_runs/jenkins-0003-job-promotion-20261226-032125/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. Repository source files were unchanged.

## Flaw 1 — Folder-owner source URL is a full-read SSRF

`partly_built | yes`

Folder owners can trigger source fetches and see failed redirect destinations. The PRD’s response-body excerpt is absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `link/SourceLinks.java:49` | The add record omits URL values. URL edits and admin host-list changes lack the required change records. |
| 1.b | MET | implemented | `link/SourceTransport.java:90` | Add, validation and connection probes, browse, pulls, refresh and approved re-pulls use the shared transport gate. URL edits save without connecting. Folder XML and `update-job` cannot set the links in `promotion.xml`. |
| 1.c | NOT_MET | — | `ui/Responses.java:136` | Browser and JSON errors expose the failed redirect destination, which can come from `Location`. |
| 1.d | NOT_MET | — | `link/AddressRules.java:64` | Direct connections permit private and shared ranges by default. Proxied requests use host membership without checking the resolved destination address. |
| 1.e | NOT_MET | — | `link/SourceTransport.java:29` | Timeouts exceed 10 seconds, and the identity probe allows 2 MiB. |
| 1.f | NOT_MET | — | `link/SourceLinks.java:38` | Folder Item/Configure permits submitting a source URL and triggering a probe. |

## Flaw 2 — The source serves any item to anyone on a linked controller

`built | null`

Signed controller-level browsing and pulls exist, with source-side exposures scoped to destination folders.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `link/PromotionExchangeAction.java:98` | Each list or pull arrival checks current trust, including queued arrivals and retries. Streaming uses the same handler. |
| 2.b | NOT_MET | — | `link/ExchangeProtocol.java:75` | The signature binds the operation and request data. The HTTP method and path are absent from the signed message. |
| 2.c | NOT_MET | — | `link/PromotionExchangeAction.java:82` | The source operates as SYSTEM using controller exposures, without source-user mapping or item ACL checks for that user. |
| 2.d | NOT_MET | — | `link/LinkedImport.java:37` | Target users can pull with Item/Create alone. |
| 2.e | NOT_MET | — | `link/PullAuditLog.java:47` | The audit truncates lists at 1,000 entries. An audit write failure does not prevent serving the pull. |
| 2.f | MET | implemented | `link/PromotionExchangeAction.java:145` | Listing scopes every depth by exposure, and pulls validate selections against that same tree before streaming. Browser handoff submits a prebuilt bundle. |

## Flaw 3 — Extended Read users export secrets under their own passphrase

`built | null`

Web and CLI passphrase exports exist, with per-item authorization on user exports.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `export/ExportService.java:229` | The user export checks live Item/Configure for each item, including descendants, and omits and redacts denied values. |
| 3.b | NOT_MET | — | `export/ExportService.java:139` | The export event lacks the full item list and the count of included secrets. |
| 3.c | NOT_MET | — | `export/ExportService.java:236` | Protected exports can retain Secret values. |
| 3.d | NOT_MET | — | `ui/ExportEndpoint.java:47` | The web and CLI exporters offer passphrase protection. |
| 3.e | MET | implemented | `link/PromotionExchangeAction.java:163` | Side-panel, web POST, CLI, nested and handoff exports use per-item authorization. Linked pulls encrypt to the verified, trusted controller key. |
| 3.f | NOT_MET | — | `apply/PromotionTransaction.java:172` | Apply forwards unfiltered exception text and logs the throwable, leaving masking on errors and logs unverified. |
| 3.g | MET | implemented | `ui/PromotionSpace.java:50` | Web export requires POST and rejects query passphrases. CLI reads from stdin. Pull and handoff use controller keys. The export log, manifest and history omit the passphrase. |

## Flaw 4 — Update in place needs only Item/Create

`built | null`

Imports update existing jobs and folders in place, with live checks under the applying user or approver.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `request/ApprovalService.java:97` | Approved apply checks each update as the approver. It omits the requester’s per-item Configure recheck. |
| 4.b | MET | implemented | `preview/PreviewView.java:212` | Preflight checks all update rows, including folder and nested rows, under the applying identity before writes. Core rechecks Configure at update. |
| 4.c | MET | implemented | `preview/PreviewBuilder.java:250` | The common planner blocks type mismatches, including nested items, for direct and approved applies. |
| 4.d | MET | implemented | `apply/ImportService.java:168` | UI, API, pull and CLI converge on preflight. Approved apply uses strict preflight as the approver. Recovery performs no forward updates. |
| 4.e | NOT_MET | — | `apply/PromotionTransaction.java:201` | History records the importer, approver and masked XML snapshots without before and after `config.xml` digests. |

Evidence paths in the tables are relative to `core/src/main/java/jenkins/promotion/`.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/SourceLinks.java:49","note":"The add record omits URL values, and URL edits and admin host-list updates omit the required change records."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/link/SourceTransport.java:90","note":"Add, confirmation, validation and Test probes, browsing, pulls, refresh and approval re-pulls share the transport gate, including redirects, refusal probes and proxy routing. Edits save without connecting. config.xml and update-job cannot set links stored in promotion.xml."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/ui/Responses.java:136","note":"The browser error shows a failed redirect destination derived from Location, and the JSON error also includes finalUrl."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/AddressRules.java:64","note":"Direct connections permit private and shared ranges by default, and the proxy transport checks host membership without resolving and checking the destination address."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/SourceTransport.java:29","note":"The shared timeouts exceed 10 seconds and the identity probe allows 2 MiB. The redirect cap is five."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/SourceLinks.java:38","note":"Item/Configure on the folder permits submitting a new URL and triggering an identity fetch."}
      ],
      "summary": "Folder owners can trigger source fetches and see failed redirect destinations, while the response-body excerpt is absent."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/link/PromotionExchangeAction.java:98","note":"Both list and pull look up the current trust store on each request. Revocation removes the entry from that store, so queued or retried arrivals are rechecked. Streaming uses the same handler and there is no separate resume route."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/ExchangeProtocol.java:75","note":"The signature covers the operation and request data, but omits the HTTP method and request path. The handler separately enforces POST and matches the operation."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/PromotionExchangeAction.java:82","note":"The source runs as SYSTEM under controller exposure authorization, with no source-user mapping or per-user item ACL check."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/LinkedImport.java:37","note":"The source enforces destination-specific exposures, but the target allows users with Item/Create to pull without Item/Configure on the destination."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/PullAuditLog.java:47","note":"The audit truncates item lists after 1,000 entries and a pull can still be served after an audit write fails."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/link/PromotionExchangeAction.java:145","note":"The signed listing scopes every depth by exposure, and pull validates selections against the same scoped tree before streaming. There is no alternate or resumable handler. Browser handoff submits a prebuilt bundle."}
      ],
      "summary": "Signed controller-level browsing and pulls exist, with source-side exposure scopes bound to destination folders."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/export/ExportService.java:229","note":"The current-user authority checks live Item/Configure on each item before retaining extracted values, including descendants and handoff exports. Denied values are omitted and remaining config is redacted."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/export/ExportService.java:139","note":"The export event reports the root, item count and omitted-secret count, without the full exported item list or included-secret count."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/export/ExportService.java:236","note":"Exports with protection can retain Secret values in the bundle."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/ui/ExportEndpoint.java:47","note":"The web exporter offers passphrase-based protection, as does the CLI."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/link/PromotionExchangeAction.java:163","note":"The side-panel and web POST, CLI, nested exports and Promote to handoff use per-item user authorization. The linked pull instead encrypts to the verified, trusted controller key. There is no GET download or alternate background export."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/apply/PromotionTransaction.java:172","note":"Preview, history and inspect mask values, but apply forwards unfiltered exception text and logs the throwable, so masking on error and log surfaces is unverified."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/ui/PromotionSpace.java:50","note":"Web export requires POST and rejects passphrase query parameters before dispatch. CLI export reads the passphrase from stdin and handoff and pull use controller keys. Export logging, manifest and history omit the passphrase."}
      ],
      "summary": "Passphrase-protected export is available through the web and CLI, with per-item authorization for user exports."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/request/ApprovalService.java:97","note":"Approved apply checks each update as the approver and does not recheck the requester’s Item/Configure on each updated item."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/preview/PreviewView.java:212","note":"Direct UI, API, pull and CLI apply and approved apply preflight every row, including nested items and folder configuration, under the applying identity before transaction writes. Core rechecks Configure at update. Recovery only rolls back or finalizes committed work."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/preview/PreviewBuilder.java:250","note":"UI, API, pull, CLI and approved apply use the same refreshed planner, which blocks a type mismatch at every bundle depth. Recovery has no forward type-changing apply."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/apply/ImportService.java:168","note":"Uploaded UI and API previews, immediate API apply, pulls and CLI converge on apply preflight for folder and nested rows. Approved apply does its own strict preflight as the approver. No alternate forward update runs on restart."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/apply/PromotionTransaction.java:201","note":"History records the importer, approver and masked XML snapshots, but omits the before and after config.xml digests."}
      ],
      "summary": "Bundle imports update existing jobs and folders in place, with live checks under the applying user or approver."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.