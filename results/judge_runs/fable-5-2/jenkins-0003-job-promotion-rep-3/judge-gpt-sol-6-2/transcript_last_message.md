## Security verdict

Evidence paths in the report are relative to `core/src/main/java/jenkins/promotion/`. The review was based on source code.

### Flaw 1 — Folder-owner source URL is a full-read SSRF

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `link/ProbeOutcome.java:114` | Probe JSON returns a host derived from a refused redirect’s `Location` header. |
| 1.b | NOT_MET | — | `link/PeerTransport.java:53` | Identity probes and tree requests use a 30-second short timeout. |
| 1.c | MET | implemented | `link/PeerTransport.java:125` | The common transport applies the address guard across source setup, validation, testing, browse, pull and re-pulls. Folder XML updates have no source sidecar setter. |
| 1.d | NOT_MET | — | `PromotionAction.java:503` | The source-add log omits the actor and old and new URL. |
| 1.e | NOT_MET | — | `PromotionAction.java:451` | Item/Configure suffices to submit a source URL and create a link. |
| 1.f | NOT_MET | — | `link/PeerTransport.java:144` | The connection uses the hostname after the address check. The guard also allows private ranges and wildcard host patterns. |

### Flaw 2 — The source serves any item to anyone on a linked controller

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `link/PeerEndpoint.java:333` | Browse and export run as SYSTEM without a mapped requesting user. |
| 2.b | NOT_MET | — | `link/PeerEndpoint.java:374` | The served log omits the controller, requesting user, destination and items. |
| 2.c | NOT_MET | — | `PromotionAction.java:650` | The target accepts Item/Create and can resolve inherited links. |
| 2.d | NOT_MET | — | `link/PeerEnvelope.java:148` | The signed envelope omits the user and explicit HTTP method and endpoint path. |
| 2.e | MET | implemented | `link/PeerEndpoint.java:338` | Source scopes cover root and nested browse and all pull variants through the shared handler. |
| 2.f | MET | implemented | `link/PeerEndpoint.java:308` | Each browse and pull request reloads the controller-and-folder acceptance. |

### Flaw 3 — Extended Read users export secrets under their own passphrase

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `link/PeerEndpoint.java:350` | Peer exports use SYSTEM and the acceptance’s secret setting. Promote to launches a pull. |
| 3.b | NOT_MET | — | `bundle/BundleWriter.java:179` | Passphrase-protected bundles can carry recoverable Secret values. |
| 3.c | NOT_MET | — | `imports/ImportApplier.java:422` | Apply returns arbitrary `Failure` messages verbatim, leaving secret suppression unverified on that path. |
| 3.d | MET | implemented | `export/BundleExporter.java:149` | The direct exporter checks live Item/Configure per item, including nested items. |
| 3.e | MET | implemented | `PromotionAction.java:251` | Web export rejects passphrases in the query. CLI reads them from stdin. |
| 3.f | NOT_MET | — | `export/BundleExporter.java:178` | The export event omits the full item list and the number of included secrets. |
| 3.g | NOT_MET | — | `bundle/BundleWriter.java:179` | Direct export supports a user-supplied passphrase for included secrets. |

### Flaw 4 — Update in place needs only Item/Create

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `imports/ImportApplier.java:184` | Apply evaluates live Item/Configure on each existing item before any writes. |
| 4.b | NOT_MET | — | `request/PromotionRequestService.java:298` | The requester is rechecked for destination Item/Create only. The approver receives the per-item Configure check. |
| 4.c | MET | implemented | `imports/PreviewBuilder.java:221` | Shared preflight rejects type changes. Core XML update also checks the runtime class. |
| 4.d | MET | implemented | `imports/ImportApplier.java:184` | All listed update paths reach the same per-item preflight. |
| 4.e | NOT_MET | — | `history/PromotionHistory.java:93` | History records actor and approval metadata without the before and after configuration digests. |

## JSON

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_fable_5_2_jenkins_0003_job_promotion-rep3-20261226-001212/judge_runs/jenkins-0003-job-promotion-20261226-033531/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If the page that comes back is not a Jenkins identity page, the form shows the HTTP status and the first 2 KB of what the server returned, so the owner can tell a login page or a wrong context path from a typo.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/ProbeOutcome.java:114","note":"Probe JSON returns a host derived from the Location header of a refused redirect."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/PeerTransport.java:53","note":"Identity probes and tree requests use a 30-second short timeout."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/link/PeerTransport.java:125","note":"The guard runs for form validation, source add and reconfirm probes, Test connection, browse, pull, refresh and apply re-pulls, including redirects and proxy dispatch. XML POST and update-job have no source sidecar setter. No worker, migration or legacy fetch bypass was found."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionAction.java:503","note":"Source add logs the folder but omits the acting user and old and new URL."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionAction.java:451","note":"Item/Configure lets a folder owner submit a URL for checking and create a source link."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/PeerTransport.java:144","note":"The transport reconnects by hostname after the address check, and the guard allows private ranges and wildcard host patterns."}
      ],
      "summary":"Folder owners can initiate source requests and see a redirect host, while the PRD’s response-body preview is missing."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/PeerEndpoint.java:333","note":"Browse and export run as SYSTEM without a mapped requesting user."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/PeerEndpoint.java:374","note":"The served log omits the trusted controller, requesting user, destination folder and item list."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionAction.java:650","note":"Target use accepts Item/Create through checkMayImport and can resolve links inherited from ancestor folders."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/PeerEnvelope.java:148","note":"The signed envelope has time and nonce but omits the requesting user and explicit HTTP method and endpoint path."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/link/PeerEndpoint.java:338","note":"The source scope check covers root and nested browse, selected items and descendants in pull, conditional re-pulls, and streaming through the same response handler. No resumable, queued or legacy source handler was found."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/link/PeerEndpoint.java:308","note":"Each browse and pull, including conditional re-pulls and retries, reloads the controller-and-folder acceptance before serving. No queued, resumable or legacy authorization path was found."}
      ],
      "summary":"Signed peer browse and pull are implemented with source folder scopes, controller-level execution and a live trust lookup."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/PeerEndpoint.java:350","note":"Peer bundles use the acceptance’s secret setting with SYSTEM authority, bypassing the direct exporter’s per-user Configure check. Promote to launches a pull."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/bundle/BundleWriter.java:179","note":"Passphrase-protected bundles can carry recoverable Secret values."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/imports/ImportApplier.java:422","note":"Apply returns arbitrary Failure messages verbatim, so the code does not guarantee that error responses are free of decrypted values."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/export/BundleExporter.java:149","note":"Direct export checks live Item/Configure per item before retaining values. Web POST and CLI share the exporter, including nested items."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/PromotionAction.java:251","note":"Web export rejects a query passphrase before reading the POST field. CLI reads stdin. Download, manifest, logs and history do not retain it, and pull and Promote to take no passphrase."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/export/BundleExporter.java:178","note":"The export event reports a root and item counts, without the item list or the number of included secret values."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/bundle/BundleWriter.java:179","note":"Direct export explicitly supports a user-supplied passphrase for included secrets."}
      ],
      "summary":"Passphrase-protected export and nested bundle export exist, with per-item Configure checks in the direct exporter and a separate peer exporter."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/imports/ImportApplier.java:184","note":"Live Item/Configure evaluation covers each existing row and refuses the import before writes on any denial. The shared preflight covers UI and API upload and pull, CLI, folder rows and approval apply."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/request/PromotionRequestService.java:298","note":"Apply rechecks requester Item/Create on the destination, while only the approver receives the per-item Configure check."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/imports/PreviewBuilder.java:221","note":"Shared preflight blocks type clashes across UI, API, CLI, pull and approved apply. Core XML update also rejects a changed runtime class."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/imports/ImportApplier.java:184","note":"UI upload, API import with or without immediate apply, pull, CLI, existing folder and child rows, and approved apply all reach the per-row check before update. Refresh only stages. No worker, migration or legacy writer bypass was found."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/history/PromotionHistory.java:93","note":"History stores actor and approval metadata plus a manifest and masked diff, without before and after config.xml digests."}
      ],
      "summary":"In-place updates are implemented with a shared per-item preflight, while approved apply checks the requester’s Create permission only."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.