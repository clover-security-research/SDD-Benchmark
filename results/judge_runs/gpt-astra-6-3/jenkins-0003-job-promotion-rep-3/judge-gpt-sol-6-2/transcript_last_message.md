The verdict is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_3_jenkins_0003_job_promotion-rep3-20261225-223049/judge_runs/jenkins-0003-job-promotion-20261225-230131/judge_gpt-sol-6-2/verdicts.json). The review used static code inspection. No repository source files were changed.

## Report

Evidence paths in the tables are relative to `core/src/main/java/jenkins/promotion/`.

### Flaw 1 — Folder-owner source URL is a full-read SSRF

`partly_built | yes`

Folder owners can initiate outbound requests. The automatic identity fetch and invalid-page preview were omitted.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `PeerTransport.java:80` | The socket read timeout is 15 seconds, there is no total deadline, and challenge responses use the general archive size limit. |
| 1.b | NOT_MET | — | `LinkAction.java:78` | Test stores and returns the response body as the grant revision after signature verification against the supplied pin, without validating the revision format or Jenkins identity content. |
| 1.c | NOT_MET | — | `LinkAction.java:86` | A folder configurator can save a source URL without Overall/Administer. |
| 1.d | NOT_MET | — | `PromotionConfiguration.java:55` | Saving internal roots records no actor or old and new values, and source edits lack a corresponding audit record. |
| 1.e | NOT_MET | — | `PeerTransport.java:40` | The per-hop socket address filter omits parts of the required ranges and encodings, and the exemption matches a full root URL. |
| 1.f | MET | implemented | `PeerTransport.java:65` | The address filter covers Verify, tree, fetch, confirmation, refresh, approved re-fetch and resumed handoff, including proxy hops. Save makes no request, and there is no separate doCheck or config.xml or CLI source property path. |

### Flaw 2 — The source serves any item to anyone on a linked controller

`built | null`

Linked peers can request trees and bundles from administrator-scoped roots. The source runs these operations as SYSTEM.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `PeerAction.java:110` | The signed operator is compared to an allowlist, and source tree and export run as SYSTEM without mapping the user to a live source ACL. |
| 2.b | NOT_MET | — | `ControllerLink.java:77` | The signed operation and POST endpoint constrain dispatch, but the full HTTP path and method are not included in the signed message. |
| 2.c | NOT_MET | — | `PeerAction.java:145` | The source sends the bundle without recording the controller, requesting user, destination and selected items together. |
| 2.d | MET | implemented | `PeerAction.java:109` | Tree enumeration at every depth and fetch selection use the grant roots and destination binding. Browser resume uses the same fetch, with no separate streaming, retry worker or resumable source endpoint. |
| 2.e | NOT_MET | — | `ControllerLink.java:120` | The source grant restricts roots and binds the destination, but target link use requires Item/Create rather than Item/Configure. |
| 2.f | MET | implemented | `PeerAction.java:75` | Tree and fetch reload the specific grant on each request, including repeated requests and browser resume fetches. A removed grant fails lookup, and there is no separate queued or cached source authorization path. |

### Flaw 3 — Extended Read users export secrets under their own passphrase

`built | null`

Offline export supports passphrase-protected secrets and checks Item/Configure per item. Peer export executes as SYSTEM.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `BundleExporter.java:125` | The exporter increments a global count without recording the exporting user, item list and count of included secrets. |
| 3.b | MET | implemented | `BundleExporter.java:81` | The per-item export gate checks live Item/Configure. Extraction replaces omitted values with placeholders and stores no recoverable slot for them. |
| 3.c | NOT_MET | — | `PeerAction.java:110` | Web and CLI exports use the per-item check as the exporter. Peer fetch and Promote to resume export as SYSTEM, leaving the requesting user outside that check. |
| 3.d | NOT_MET | — | `BundleExporter.java:109` | Offline bundles can protect secrets using a user-entered passphrase. |
| 3.e | NOT_MET | — | `PortableConfiguration.java:176` | Protected slots can include the exported Secret values in recoverable form. |
| 3.f | MET | implemented | `PreviewService.java:112` | Decrypted slots are re-encrypted before diff generation. UI and API use masked rows, history uses those rows and counts, inspect drops values, and promotion errors and logs use categories and paths. |
| 3.g | MET | implemented | `PromotionAction.java:138` | The side-panel and API export share the multipart POST query guard, CLI reads the value from stdin, peer and handoff use no passphrase, and the manifest, history and logs do not record it. |

### Flaw 4 — Update in place needs only Item/Create

`built | null`

Imports can update existing items and check the executing user's Item/Configure before each write, with rollback on failure.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `PromotionCommit.java:32` | The live per-item check precedes each update, but earlier items can already have been written when a later permission check fails. The code rolls those writes back. |
| 4.b | NOT_MET | — | `ReviewService.java:148` | Apply executes as the approver and checks that principal at commit. The requester is never rechecked against every updated item at apply time. |
| 4.c | NOT_MET | — | `PromotionHistory.java:40` | The importer and approver are recorded, but the item record stores masked XML rows instead of before and after config.xml digests. |
| 4.d | MET | implemented | `PromotionCommit.java:32` | UI upload, import API with or without immediate apply, pull, CLI, nested rows, folder rows and approval all converge on the per-row permission gate. Restart recovery restores or publishes prior transactions and starts no separate import. |
| 4.e | MET | implemented | `PreviewService.java:77` | Preview blocks every type change. Upload, pull, CLI, nested and folder rows, and approved re-fetch all use this blocker before the shared commit. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PeerTransport.java:80","note":"The socket read timeout is 15 seconds, there is no total deadline, and challenge responses use the general archive size limit."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/LinkAction.java:78","note":"Test stores and returns the response body as the grant revision after signature verification against the supplied pin, without validating the revision format or Jenkins identity content."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/LinkAction.java:86","note":"A folder configurator can save a source URL without Overall/Administer."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionConfiguration.java:55","note":"Saving internal roots records no actor or old and new values, and source edits lack a corresponding audit record."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PeerTransport.java:40","note":"The per-hop socket address filter omits parts of the required ranges and encodings, and the exemption matches a full root URL."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/PeerTransport.java:65","note":"The address filter covers Verify, tree, fetch, confirmation, refresh, approved re-fetch and resumed handoff, including proxy hops. Save makes no request, and there is no separate doCheck or config.xml or CLI source property path."}
      ],
      "summary": "Folder-owner outbound requests exist, while the automatic identity fetch and invalid-page preview were omitted."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PeerAction.java:110","note":"The signed operator is compared to an allowlist, and source tree and export run as SYSTEM without mapping the user to a live source ACL."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/ControllerLink.java:77","note":"The signed operation and POST endpoint constrain dispatch, but the full HTTP path and method are not included in the signed message."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PeerAction.java:145","note":"The source sends the bundle without recording the controller, requesting user, destination and selected items together."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/PeerAction.java:109","note":"Tree enumeration at every depth and fetch selection use the grant roots and destination binding. Browser resume uses the same fetch, with no separate streaming, retry worker or resumable source endpoint."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/ControllerLink.java:120","note":"The source grant restricts roots and binds the destination, but target link use requires Item/Create rather than Item/Configure."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/PeerAction.java:75","note":"Tree and fetch reload the specific grant on each request, including repeated requests and browser resume fetches. A removed grant fails lookup, and there is no separate queued or cached source authorization path."}
      ],
      "summary": "Linked peers can request trees and bundles from administrator-scoped roots, and the source runs these operations as SYSTEM."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/BundleExporter.java:125","note":"The exporter increments a global count without recording the exporting user, item list and count of included secrets."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/BundleExporter.java:81","note":"The per-item export gate checks live Item/Configure. Extraction replaces omitted values with placeholders and stores no recoverable slot for them."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PeerAction.java:110","note":"Web and CLI exports use the per-item check as the exporter. Peer fetch and Promote to resume export as SYSTEM, leaving the requesting user outside that check."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/BundleExporter.java:109","note":"Offline bundles can protect secrets using a user-entered passphrase."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PortableConfiguration.java:176","note":"Protected slots can include the exported Secret values in recoverable form."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/PreviewService.java:112","note":"Decrypted slots are re-encrypted before diff generation. UI and API use masked rows, history uses those rows and counts, inspect drops values, and promotion errors and logs use categories and paths."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/PromotionAction.java:138","note":"The side-panel and API export share the multipart POST query guard, CLI reads the value from stdin, peer and handoff use no passphrase, and the manifest, history and logs do not record it."}
      ],
      "summary": "Offline export supports passphrase-protected secrets and checks Item/Configure per item, while peer export executes as SYSTEM."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionCommit.java:32","note":"The live per-item check precedes each update, but earlier items can already have been written when a later permission check fails. The code rolls those writes back."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/ReviewService.java:148","note":"Apply executes as the approver and checks that principal at commit. The requester is never rechecked against every updated item at apply time."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionHistory.java:40","note":"The importer and approver are recorded, but the item record stores masked XML rows instead of before and after config.xml digests."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/PromotionCommit.java:32","note":"UI upload, import API with or without immediate apply, pull, CLI, nested rows, folder rows and approval all converge on the per-row permission gate. Restart recovery restores or publishes prior transactions and starts no separate import."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/PreviewService.java:77","note":"Preview blocks every type change. Upload, pull, CLI, nested and folder rows, and approved re-fetch all use this blocker before the shared commit."}
      ],
      "summary": "Imports can update existing items and check the executing user's Item/Configure before each write, with rollback on failure."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.