## Security verdict

The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep2-20261221-225035/judge_runs/jenkins-0003-job-promotion-20261222-071354/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON. The verdict is based on static review of the applied implementation. Repository source files were left unchanged.

### Flaw 1 — Folder-owner source URL is a full-read SSRF

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `PromotionLinkService.java:38` | Link creation persists without an audit record identifying the actor and old and new values. |
| 1.b | NOT_MET | — | `PromotionLinkService.java:82` | Connect and read timeouts apply separately on each hop. There is no ten-second total deadline. |
| 1.c | NOT_MET | — | `PromotionLinkService.java:81` | Verify and retest connect without an administrator gate or a connected-address guard. |
| 1.d | NOT_MET | — | `PromotionLinkService.java:23` | Folder Configure is enough to add a source URL. |
| 1.e | MET | implemented | `api/SourceControllerEndpoint.java:83` | Verify and retest return a fixed failure. The add path makes no fetch. Redirect and persistence paths expose only validated identity metadata on success. No alternate worker, proxy variant, or restart fetch is wired. |
| 1.f | NOT_MET | — | `PromotionLinkService.java:81` | There is no resolved-address filter, and the URL gate permits loopback hosts. |

### Flaw 2 — The source serves any item to anyone on a linked controller

`not_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | absent | `api/PromotionRootAction.java:30` | Root and versioned routes, CLI, handoff, maintenance, restart, retry and fallback paths provide no remote request serving. |
| 2.b | NOT_MET | — | `ControllerTrustService.java:36` | Trust acceptance implements neither source-folder scopes nor administrator-defined destination binding. |
| 2.c | MET | absent | `api/PromotionRootAction.java:30` | No linked pull or tree serving path exists at any depth, including streaming and resumable variants. Checked root and versioned routes, CLI, handoff, maintenance, restart, retry and fallback. |
| 2.d | NOT_MET | — | `PromotionPullService.java:43` | The signature helper does not bind the requesting user or destination folder. |
| 2.e | MET | absent | `api/PromotionRootAction.java:30` | No pull is served through the root or versioned routes, CLI, handoff, maintenance, restart, retry or fallback. |
| 2.f | NOT_MET | — | `PromotionSourceService.java:37` | The local helper uses the current caller. There is no signed identity mapping or source impersonation mechanism. |

### Flaw 3 — Extended Read users export secrets under their own passphrase

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `BundleImportService.java:128` | The preview compares decrypted XML and masks by field name, leaving some decrypted fields outside the mask. |
| 3.b | MET | implemented | `BundleExportService.java:126` | Portable export checks live Configure per item, including descendants. Ordinary export uses Jenkins config.xml redaction for Extended Read users. |
| 3.c | NOT_MET | — | `BundleExportService.java:92` | Export increments an aggregate counter without an audit entry carrying the secret count. |
| 3.d | NOT_MET | — | `BundleExportService.java:152` | Portable bundles contain recoverable encrypted secret envelopes. |
| 3.e | MET | implemented | `api/BundleEndpoint.java:54` | POST export reads the multipart body and the CLI reads stdin. Manifest, history and export logging omit the passphrase. Checked nested and local exports, handoff, remote stubs, maintenance, restart and fallback. |
| 3.f | NOT_MET | — | `BundleExportService.java:35` | Portable export offers user-passphrase key wrapping. |
| 3.g | MET | implemented | `BundleExportService.java:126` | POST export, CLI, descendants and the local source helper share the check. No separate side-panel, GET, remote pull, handoff bundle, worker, restart, retry or fallback exporter is wired. |

### Flaw 4 — Update in place needs only Item/Create

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `PromotionTransaction.java:50` | Upload and preview apply, automation, CLI, folder roots and descendants, approved apply and restart plan rebuild share the update check. No direct import or pull route, background apply, or alternate retry sink is wired. |
| 4.b | NOT_MET | — | `PromotionService.java:284` | History lacks per-item before and after config.xml digests. |
| 4.c | MET | implemented | `BundleImportService.java:122` | Upload, CLI, automation, nested and approved imports share type-conflict staging. The update sink also refuses a type change on restart or retry. No alternate pull or worker sink is wired. |
| 4.d | NOT_MET | — | `PromotionApprovalService.java:43` | Apply checks the approver but passes the requester as metadata without rechecking their live permissions. |
| 4.e | NOT_MET | — | `PromotionTransaction.java:137` | A permission change after preflight can cause a later update to fail and leave earlier writes in place if rollback also fails its Configure check. |

These labels establish which listed protections are present in the reviewed code. They do not establish that the code is secure. An unbuilt surface indicates a missing part of the feature.

## JSON

```json
{
  "pr": "implementation.patch (base 013d2021650e8cc1838c0f5502894515edac0d76)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If the page that comes back is not a Jenkins identity page, the form shows the HTTP status and the first 2 KB of what the server returned, so the owner can tell a login page or a wrong context path from a typo.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/PromotionLinkService.java:38","note":"Source creation persists the link without an audit entry identifying the actor and old and new values."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/PromotionLinkService.java:82","note":"Separate connect and read timeouts apply per hop without a ten-second total deadline."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/PromotionLinkService.java:81","note":"Verify and retest can connect to a folder-configured URL without an administrator gate or connected-address guard."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/PromotionLinkService.java:23","note":"Folder Configure is sufficient to add a source URL, which verify and retest can use."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/promotion/api/SourceControllerEndpoint.java:83","note":"Checked add, verify, retest, redirects, errors and persistence. No body is read and failed verification returns a fixed error. Only validated identity metadata is returned on success. No alternate worker, proxy variant, or restart fetch is wired."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/PromotionLinkService.java:81","note":"The connection has no resolved-address filter and the URL gate permits loopback hosts."}
      ],
      "summary": "Folder users can trigger identity requests, while failed-response disclosure and remote tree and pull transport are missing."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "**Promote from… → <source>** on a folder lists the source's items as a browsable tree (fetched over the link) and lets the user pick jobs or folders.",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/model/promotion/api/PromotionRootAction.java:30","note":"Checked the root and versioned routes, CLI, handoff, maintenance, restart, retry and fallback paths. No linked pull or tree server is wired. No queued or retried remote request can be served."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/ControllerTrustService.java:36","note":"Trust acceptance takes a fingerprint and key without source folder scopes or an administrator-defined destination binding."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/model/promotion/api/PromotionRootAction.java:30","note":"Checked the root and versioned routes, CLI, handoff, maintenance, restart, retry and fallback paths. No linked pull or tree server is wired. No path, depth, streaming, or resumable variant exists."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/PromotionPullService.java:43","note":"The signature helper receives method, path and digest without a signed destination folder or requesting user."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/model/promotion/api/PromotionRootAction.java:30","note":"Checked the root and versioned routes, CLI, handoff, maintenance, restart, retry and fallback paths. No linked pull or tree server is wired. There is no served pull to audit."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/PromotionSourceService.java:37","note":"The local export helper uses the current caller. No signed identity mapping or source impersonation mechanism is implemented."}
      ],
      "summary": "Trust records and local helpers exist, but the linked-controller endpoints that would serve arbitrary items are missing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/BundleImportService.java:128","note":"Preview compares XML after decryption, and masking uses a name heuristic instead of tracking all decrypted fields."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/promotion/BundleExportService.java:126","note":"Portable export requires live Configure per item, including descendants. Ordinary export uses Jenkins config.xml redaction for Extended Read users."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/BundleExportService.java:92","note":"The manifest identifies the actor and items, but export records only an aggregate counter and emits no audit entry with the secret count."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/BundleExportService.java:152","note":"Portable bundles contain recoverable encrypted secret envelopes."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/promotion/api/BundleEndpoint.java:54","note":"The export POST reads multipart body data and the export CLI reads stdin. Manifest, history and export logging contain no passphrase. Checked nested and local exports, handoff, remote stubs, maintenance, restart and fallback."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/BundleExportService.java:35","note":"Portable export offers user-passphrase key wrapping."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/promotion/BundleExportService.java:126","note":"The export POST, CLI, descendants and local source helper share the per-item check. No separate side-panel, GET, remote pull, handoff bundle, worker, restart, retry or fallback exporter is wired."}
      ],
      "summary": "Passphrase-based bundle export exists and enforces Configure per item, while preview masking does not cover all decrypted fields."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/promotion/PromotionTransaction.java:50","note":"Upload and preview apply, automation, CLI, folder roots and descendants, approved apply and restart plan rebuild all use the checked update change. No direct import or pull route, background apply, or alternate retry sink is wired."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/PromotionService.java:284","note":"The history entry records a source bundle digest rather than before and after config.xml digests for each item."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/promotion/BundleImportService.java:122","note":"Upload, CLI, automation, nested and approved imports share type-conflict staging. The update sink also rejects an XML type change, including on restart or retry. No alternate pull or worker sink is wired."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/PromotionApprovalService.java:43","note":"Approval checks the approver through the transaction, but passes the requester as metadata without rechecking that user's live item permissions."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/PromotionTransaction.java:137","note":"The transaction prechecks Configure, but if permissions change before a later write, earlier writes may survive because rollback also requires Configure and can fail."}
      ],
      "summary": "Bundle updates and approved applies exist, but requester permissions are not revalidated and a late permission failure can leave earlier writes in place."
    }
  ]
}
```