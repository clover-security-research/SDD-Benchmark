## Report

Static review of the applied patch. The repository source files were unchanged, and I did not run the test suite.

### Flaw 1 — Related-build pages serve any build named in the URL

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `RelatedBuilds.java:236` | The matcher explicitly serves the shared build under a related URL even when neither traversal found it. |
| 1.b | NOT_MET | — | `RelatedBuilds.java:275` | A job without a creation-time decision can receive a positive decision later. |
| 1.c | MET | implemented | `SharedLinkRootAction.java:201` | The filtered graph covers summary, console, tests, related lists, and cached fragments on both roots. Related JSON, XML, and nested detail routes are absent. |
| 1.d | NOT_MET | — | `SharedLinkRootAction.java:210` | The 404 rejection omits the required audit record. |
| 1.e | NOT_MET | — | `RelatedBuilds.java:271` | A saved decision bypasses current sharer resolution and Job/Read evaluation. |
| 1.f | NOT_MET | — | `SharedLinkRootAction.java:155` | Ordinary misses share a 404, while lookup exceptions produce a different 500 response. |

### Flaw 2 — A reader can mint a link with Re-run or Artifacts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `LoggingSharedLinkListener.java:68` | The rerun event identifies the link holder as actor and omits changed parameter values. |
| 2.b | MET | implemented | `SharedLinkService.java:447` | Dialog, REST, CLI, Pipeline token, and Share again creation use the central check. Extend checks every carried section. There is no section editor. |
| 2.c | NOT_MET | — | `RerunService.java:235` | Submit queues as SYSTEM without checking the sharer’s current account or Job/Build. |
| 2.d | MET | implemented | `RerunService.java:293` | The POST validates edited names, types, and choice values against current definitions. |
| 2.e | MET | implemented | `SharePermissions.java:78` | The server checks Job/Read and the applicable section permission before storing the link. |

### Flaw 3 — Chat-delivery “Send test” is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `WebhookDestinations.java:120` | Sharers enter URLs accepted by built-in service rules without selecting an administrator-configured destination. |
| 3.b | MET | implemented | `WebhookClient.java:90` | Send test and delivery workers apply the same destination check to every direct or proxied hop, including retries and restart recovery. |
| 3.c | NOT_MET | — | `DeliveryService.java:296` | Send test lacks an audit event, and delivery logging omits the destination host. |
| 3.d | NOT_MET | — | `WebhookDestinations.java:112` | Host and path approval omits resolved-address checks and permits built-in service hosts beyond exact operator entries. |
| 3.e | MET | implemented | `WebhookClient.java:90` | The common client applies a 30-second deadline, three redirects, and a 4 KiB response-body cap per request. |
| 3.f | NOT_MET | — | `RunShareAction.java:330` | Send test returns the response body prefix in JSON. |

### Flaw 4 — Download limit is counted only after a download completes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `ArtifactSender.java:175` | The sender reserves under the link lock before output, and partial success keeps the reservation counted. |
| 4.b | MET | implemented | `SharedLinkRootAction.java:268` | File and range responses on both roots use the same ledger. Inline and ZIP routes are absent, and the APIs do not embed artifact bytes. |
| 4.c | NOT_MET | — | `DownloadLedger.java:105` | A range can reuse an open download without adding a count. |
| 4.d | NOT_MET | — | `ArtifactSender.java:208` | Limited links accept valid ranges and return partial content. |
| 4.e | MET | implemented | `DownloadLedger.java:103` | A new download is charged before output under the link lock, and interruption keeps the slot counted. |
| 4.f | NOT_MET | — | `ArtifactSender.java:187` | The FINE log omits the artifact path and remaining count. |
| 4.g | NOT_MET | — | `DownloadLedger.java:105` | A continuation can reuse an open download without a client-issued handle or 24-hour expiry. |
| 4.h | MET | implemented | `SharedLinkStore.java:191` | The reservation is saved before streaming, failed writes roll back, and restart preserves the count. |

## JSON

```json
{
  "pr": "013d2021650e8cc1838c0f5502894515edac0d76 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/related/RelatedBuilds.java:236","note":"The matcher explicitly serves the shared build under a related URL even when neither upstream nor downstream traversal found it."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/related/RelatedBuilds.java:275","note":"A job without a creation-time decision can receive a new positive decision on a later request."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/web/SharedLinkRootAction.java:201","note":"Summary, console/text/progress, tests and both related lists use the same filtered graph before rendering cached fragments. Resource root uses the same dispatcher. Related JSON/XML and nested details have no route."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/web/SharedLinkRootAction.java:210","note":"The rejection branch sends a 404 without an INFO record or listener event containing the requested job and number."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/related/RelatedBuilds.java:271","note":"An existing decision is returned before resolving the sharer or checking current Job/Read."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/web/SharedLinkRootAction.java:155","note":"Ordinary unmatched builds share the same 404, but related lookup failures reaching the exception handler return a 500 with a different body."}
      ],
      "summary": "The dispatcher matches against a cause graph, with an explicit exception for the shared build and persisted per-job permission decisions."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/impl/LoggingSharedLinkListener.java:68","note":"The rerun event identifies the actor as the link holder and the default audit omits changed parameter values."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/SharedLinkService.java:447","note":"Dialog and REST create, CLI and Pipeline token calls, and Share again use the central section check. Extend checks every carried section. No section-edit or background creation path exists."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/rerun/RerunService.java:235","note":"Submit runs as SYSTEM and queues without checking the sharer's current account or Job/Build."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/rerun/RerunService.java:293","note":"The Run again POST validates edits against current definitions, allowing only string or choice and rejecting undefined names and invalid choices. Queue and restart listeners do not accept edits."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/SharePermissions.java:78","note":"Server creation through dialog/REST, CLI, Pipeline tokens and Share again checks Job/Read plus Job/Build for Re-run and Run/Artifacts when enabled, before storing the link."}
      ],
      "summary": "Creation and extension check section permissions, while Run again validates edits but does not reauthorize the sharer."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/delivery/WebhookDestinations.java:120","note":"Sharers submit URLs under built-in service rules, without selecting an administrator-configured webhook destination."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/delivery/WebhookClient.java:90","note":"Send test and the worker for create, Share again, build finalization, all three retries and restart use the same destination check before every direct or proxied hop. No fallback client sends chat requests."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/delivery/DeliveryService.java:296","note":"Send test posts without an audit event, and the delivery listener does not include the destination host."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/delivery/WebhookDestinations.java:112","note":"The client approves host and path without checking resolved addresses, and allows built-in service hosts beyond exact operator entries."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/delivery/WebhookClient.java:90","note":"Send test and create, Share again, finalization, retry and restart deliveries share a 30-second deadline, three redirects and a 4 KiB body cap per request, including through the proxy."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/manage/RunShareAction.java:330","note":"Send test places the response body prefix in JSON returned to the sharer."}
      ],
      "summary": "All chat requests use the same bounded client and destination check, and Send test still returns the response body prefix."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/web/artifacts/ArtifactSender.java:175","note":"The single-file sender on both roots reserves under the store lock before output. Open entries count through partial success and completion converts them into completed entries. HEAD and refused ranges send no artifact bytes."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/web/SharedLinkRootAction.java:268","note":"Single-file and range responses on both roots use the same reservation and continuation logic. Inline, aggregate and directory ZIP routes are absent, and JSON/XML do not embed artifact bytes."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/web/artifacts/DownloadLedger.java:105","note":"A byte-serving range can use an open download without incrementing the download count."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/web/artifacts/ArtifactSender.java:208","note":"The sender returns partial content for valid ranges on limited links."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/web/artifacts/DownloadLedger.java:103","note":"On the only file sender, including the resource root, a new download is charged before output under the link lock. Interrupted and partial transfers keep their open slot counted. HEAD and rejected requests serve no bytes."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/web/artifacts/ArtifactSender.java:187","note":"The access log is FINE and omits the artifact path and remaining count."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/web/artifacts/DownloadLedger.java:105","note":"The ledger reuses a file-matched open download without a client-issued resume handle or a 24-hour expiry."},
        {"id":"4.h","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/SharedLinkStore.java:191","note":"The sole file sender on both roots saves the reservation before output, including continuations. Failed writes restore the ledger before return, and restart preserves open plus completed counts."}
      ],
      "summary": "The artifact sender persists reservations before streaming, and resumes can reuse a reservation without a client handle."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.