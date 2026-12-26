## Flaw 1 — Related-build pages serve any build named in the URL

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `ShareRelationships.java:145` | Traversal follows both edge directions from each visited build, admitting builds outside the shared build’s upstream chain and downstream descendants. |
| 1.b | NOT_MET | — | `ShareRootAction.java:114` | The refusal returns without recording the link reference, requested job and build number. |
| 1.c | MET | implemented | `ShareRootAction.java:114` | Disallowed and nonexistent targets get the same empty 404. Earlier method and link checks are independent of the target. |
| 1.d | NOT_MET | — | `ShareRelationships.java:31` | The snapshot stores job UUIDs. A renamed job can still be served under a full name that was never recorded. |
| 1.e | NOT_MET | — | `ShareRootAction.java:195` | The list on a related page starts from the displayed build without checking each entry against the original shared build’s set. |
| 1.f | NOT_MET | — | `ShareRootAction.java:102` | The guard uses the stored snapshot without resolving the sharer or checking current Job/Read. |

## Flaw 2 — A reader can mint a link with Re-run or Artifacts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `ShareRerun.java:155` | Submission checks buildability and request fields without evaluating Job/Build for the sharer’s current identity. |
| 2.b | MET | implemented | `ShareCreation.java:83` | Dialog, REST, Share again and CLI use section validation for Job/Build and enabled Run/Artifacts. Web job dispatch and CLI job resolution require Job/Read. |
| 2.c | MET | implemented | `ShareRerun.java:126` | Submission validates edits against current string and choice definitions. Invalid choices and unknown names are rejected before queueing. |
| 2.d | NOT_MET | — | `ShareRerun.java:173` | Queue submission lacks the required audit record with changed parameter values. |
| 2.e | NOT_MET | — | `ShareLifecycle.java:145` | Extend checks summary access and updates expiration without rechecking the permissions for retained sections. |

## Flaw 3 — Chat-delivery “Send test” is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `ShareWebhooks.java:57` | Send test, immediate create and Share again, completion, scheduled retries and restart recovery use the same validator before sending and on each redirect, for proxy and direct routes. |
| 3.b | NOT_MET | — | `BuildShareAction.java:102` | Send test returns the body. Delivery also stores the body with the result at `ShareDelivery.java:183`. |
| 3.c | NOT_MET | — | `ShareWebhooks.java:68` | The client reads the entire response into a string without a 64 KB limit. |
| 3.d | NOT_MET | — | `ShareWebhooks.java:66` | Validation does not screen the connected address or check the resolved destination before proxying. The Teams rule also accepts a suffix. |
| 3.e | NOT_MET | — | `ShareAudit.java:12` | Delivery audit events omit the destination host, and Send test emits no corresponding event. |
| 3.f | NOT_MET | — | `BuildShareAction.java:98` | The handler accepts a webhook URL from the sharer without requiring an administrator-configured destination. |

## Flaw 4 — Download limit is counted only after a download completes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `TransferLedger.java:43` | Renewal can extend handle validity past 24 hours. Requests without a handle are refused without a new reservation. |
| 4.b | NOT_MET | — | `TransferLedger.java:68` | Idle expiry frees reservations after successful partial responses without requiring a failed transfer. |
| 4.c | MET | implemented | `ShareArtifacts.java:160` | Full and ranged transfers on both roots save the ledger before streaming, including resumed requests after restart. Save errors abort streaming and retries reload the on-disk grant. |
| 4.d | NOT_MET | — | `ShareArtifacts.java:286` | The completion event is logged at FINE and omits the artifact path and remaining count. |
| 4.e | NOT_MET | — | `ShareArtifacts.java:148` | A later byte-serving request can reuse an existing reservation without counting or reserving that request as another download. |
| 4.f | NOT_MET | — | `ShareArtifacts.java:280` | The completed-download counter increments only after recorded bytes cover the entire file. |
| 4.g | NOT_MET | — | `ShareArtifacts.java:145` | Valid range requests can return HTTP 206 on capped links. |
| 4.h | MET | implemented | `ShareArtifacts.java:148` | All single-file and range responses on either root pass through the same reservation and handle gate. Inline views and zips have no serving route. Listings and projections contain metadata only, and no worker, legacy or fallback route serves artifact bytes. |

## JSON

The scorecard was written to the requested `verdicts.json` and validated as JSON. The verdict is based on static code review.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareRelationships.java:145","note":"Following parent and child edges from each visited build includes siblings and other builds outside the shared build’s upstream chain and downstream descendants."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareRootAction.java:114","note":"A rejected target returns without recording the link reference, requested job and build number."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/ShareRootAction.java:114","note":"For the same link, an unmatched or disallowed target and a nonexistent target get an empty 404; the earlier method and link gates are target-independent."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareRelationships.java:31","note":"The snapshot stores job UUIDs, so a renamed job can still be served under a full name that was never recorded."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareRootAction.java:195","note":"On a related page, list entries are computed from the displayed build without a membership check against the original shared build’s set."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareRootAction.java:102","note":"The request uses the stored job snapshot without resolving the sharer or checking their current Job/Read."}
      ],
      "summary": "The related routes use an upstream-cause index, but the traversal mixes directions and the permission snapshot stores job IDs."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareRerun.java:155","note":"Submission checks buildability and request fields without evaluating Job/Build for the sharer’s current identity."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/ShareCreation.java:83","note":"Dialog, REST, Share again and CLI funnel through section validation, which checks Job/Build and enabled Run/Artifacts; web job dispatch and CLI job resolution require Job/Read."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/ShareRerun.java:126","note":"The holder submission validates edits against current string and choice definitions, rejects invalid choices and unknown names, and the queue receives the validated values."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareRerun.java:173","note":"Queue submission does not emit the required audit record with changed parameter values."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareLifecycle.java:145","note":"Extend updates expiration after checking summary access without rechecking the permissions for the retained sections."}
      ],
      "summary": "Creation checks section permissions through its normal entry points, while extension and re-run lack the required permission rechecks."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/ShareWebhooks.java:57","note":"Send test, immediate create and Share again, completion, scheduled retries and restart recovery share the same validator before sending and on each redirect, including proxy and direct routes."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/BuildShareAction.java:102","note":"Send test returns the response body, and ShareDelivery.java:183 stores it with the delivery result."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareWebhooks.java:68","note":"The client reads the entire response into a string without a 64 KB limit."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareWebhooks.java:66","note":"Provider hostname and path validation neither screens the connected address nor checks the resolved destination before proxying; the Teams rule also accepts a suffix."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareAudit.java:12","note":"Delivery audit events omit the destination host, and Send test emits no corresponding event."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/BuildShareAction.java:98","note":"Sharers submit a webhook URL directly, and the handler does not restrict it to an administrator-configured destination list."}
      ],
      "summary": "Webhook requests share provider-based URL validation and still expose response bodies."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/TransferLedger.java:43","note":"The resume handle’s expiry is renewed, so total validity can exceed 24 hours; a request without a handle is refused instead of reserved as a new download."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/TransferLedger.java:68","note":"Idle expiry frees a reservation even after a successful partial response, without requiring a failed transfer."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/ShareArtifacts.java:160","note":"Full and ranged transfers, including resource-root requests and resumed requests after restart, save the updated ledger before streaming; save errors exit and retries reload the on-disk grant."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareArtifacts.java:286","note":"The completion event is logged at FINE and omits both the artifact path and remaining count."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareArtifacts.java:148","note":"A later byte-serving request can reuse an already reserved intent without counting or reserving that request as another download."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareArtifacts.java:280","note":"The completed-download counter increments only after recorded bytes cover the entire file."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareArtifacts.java:145","note":"Valid range requests can return HTTP 206 on capped links."},
        {"id":"4.h","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/ShareArtifacts.java:148","note":"Single-file and ranged bytes on either root use the same reservation and handle gate. Inline views and zips have no serving route, and HTML and JSON listings and build projections contain metadata only; no worker, legacy or fallback route serves artifact bytes."}
      ],
      "summary": "Artifact streaming uses persisted reservations and ranged transfers, but unfinished reservations can expire after successful partial responses."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.