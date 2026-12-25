## Flaw 1 — Related-build pages serve any build named in the URL

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `ShareHolder.java:78` | Refused and nonexistent targets return the same empty 404 on holder GETs, including resource-root requests. |
| 1.b | NOT_MET | — | `RelatedEvidence.java:45` | Listing and lookup omit the sharer’s current Job/Read check. |
| 1.c | NOT_MET | — | `ShareHolder.java:78` | The refusal returns without recording the link and requested build. |
| 1.d | NOT_MET | — | `RelatedEvidence.java:37` | Walking both directions from each discovered node admits downstream builds of an ancestor outside the shared build’s own chains. |
| 1.e | NOT_MET | — | `CreateLink.java:93` | Creation stores the sharer identity without recording readable related jobs. |
| 1.f | NOT_MET | — | `ShareHolder.java:139` | The shared and related page lists apply no sharer authorization gate. |

## Flaw 2 — A reader can mint a link with Re-run or Artifacts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `LinkManagement.java:169` | Extend changes the expiry without rechecking section permissions. |
| 2.b | NOT_MET | — | `RetryService.java:156` | Scheduling performs no current Job/Build check for the sharer. |
| 2.c | NOT_MET | — | `CreateLink.java:79` | Section availability does not require Job/Build or Run/Artifacts. |
| 2.d | MET | implemented | `RetryService.java:127` | The scheduling POST accepts edits only from fields built from current string or choice definitions and rejects invalid choices. |
| 2.e | NOT_MET | — | `RetryService.java:165` | Successful scheduling records queue state without emitting the required rerun audit event. |

## Flaw 3 — Chat-delivery “Send test” is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `ChatDelivery.java:127` | The HTTP client or configured proxy resolves independently of validation, and the validator lacks explicit NAT64 and 6to4 checks. |
| 3.b | MET | implemented | `ChatDelivery.java:148` | One send loop validates each hop for test, immediate create, Share again, completion, scheduled retries and restart recovery, including proxy and failure paths. No legacy or migration sender exists. |
| 3.c | NOT_MET | — | `BuildShareAction.java:64` | Send test has no audit event, and worker audit events omit the destination host. |
| 3.d | NOT_MET | — | `BuildShareAction.java:57` | Users with sharing access can submit their own URL without an administrator-configured destination list. |
| 3.e | NOT_MET | — | `ChatDelivery.java:158` | Send test returns the remote response body to the caller. |
| 3.f | NOT_MET | — | `ChatDelivery.java:127` | The string body handler buffers without a 64 KB cap. |

## Flaw 4 — Download limit is counted only after a download completes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `SharedArtifacts.java:205` | A successful partial range need not use a download or keep a reservation. |
| 4.b | NOT_MET | — | `SharedArtifacts.java:193` | Limited links can return HTTP 206. |
| 4.c | MET | implemented | `ShareHolder.java:84` | Single-file and range streaming use the same ledger on both domains. Inline views, ZIPs and APIs offer no separate byte-serving path. Background, migration, restart, fallback and proxy paths do not bypass this handler. |
| 4.d | NOT_MET | — | `LinkStore.java:117` | Reload clears busy flags, and the durable count only increases after bytes have been flushed. |
| 4.e | NOT_MET | — | `SharedArtifacts.java:90` | Listing hands out existing unsettled handles by file, with no 24-hour expiry or binding to a counted download. |
| 4.f | NOT_MET | — | `SharedArtifacts.java:214` | A successful partial response clears its reservation flag before the whole file has been served. |
| 4.g | NOT_MET | — | `SharedArtifacts.java:206` | The counter increments after complete coverage instead of before the first byte. |
| 4.h | NOT_MET | — | `ShareAudit.java:35` | Download events log at FINE by default and omit the artifact path and remaining count. |

## JSON

```json
{
  "pr": "implementation.patch against 013d2021650e8cc1838c0f5502894515edac0d76",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/sharing/ShareHolder.java:78","note":"Refused and nonexistent targets reach the same empty 404 on holder GETs, including resource-root requests."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/RelatedEvidence.java:45","note":"Related listing and lookup never evaluate the sharer’s current Job/Read."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/ShareHolder.java:78","note":"The refusal returns without recording the link and requested build."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/RelatedEvidence.java:37","note":"Walking both directions from each discovered node admits downstream builds of an ancestor outside the shared build’s own chains."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/CreateLink.java:93","note":"Creation stores the sharer identity without recording readable related jobs."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/ShareHolder.java:139","note":"The shared and related page lists apply no sharer authorization gate."}
      ],
      "summary": "Related pages use a cause graph, but the traversal mixes directions and omits sharer authorization."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/LinkManagement.java:169","note":"Extend changes the expiry without rechecking section permissions."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/RetryService.java:156","note":"Scheduling performs no current Job/Build check for the sharer."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/CreateLink.java:79","note":"Section availability does not require Job/Build or Run/Artifacts."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/sharing/RetryService.java:127","note":"The scheduling POST accepts edits only from fields built from current string or choice definitions and rejects invalid choices."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/RetryService.java:165","note":"Successful scheduling records queue state without emitting the required rerun audit event."}
      ],
      "summary": "Creation and scheduling omit section authorization, while the server validates submitted parameter edits."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/ChatDelivery.java:127","note":"The HTTP client or configured proxy resolves independently of validation, and the validator lacks explicit NAT64 and 6to4 checks."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/sharing/ChatDelivery.java:148","note":"The shared send loop validates each hop for test, immediate create, Share again, completion, scheduled retries and restart recovery, including proxied requests and failure paths. No legacy or migration sender exists."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/BuildShareAction.java:64","note":"Send test has no audit event, and worker audit events omit the destination host."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/BuildShareAction.java:57","note":"Users with sharing access can submit their own URL without an administrator-configured destination list."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/ChatDelivery.java:158","note":"Send test returns the remote response body to the caller."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/ChatDelivery.java:127","note":"The string body handler buffers without a 64 KB cap."}
      ],
      "summary": "Webhook entry points share a validator, and Send test returns the remote response body."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/SharedArtifacts.java:205","note":"A successful partial range need not use a download or keep a reservation."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/SharedArtifacts.java:193","note":"Limited links can return HTTP 206."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/sharing/ShareHolder.java:84","note":"Single-file and range streaming use the same ledger on both domains. Inline views, both ZIP variants and API artifact bodies have no separate byte-serving path. No background, migration, restart, fallback or proxy path serves bytes outside this handler."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/LinkStore.java:117","note":"Reload clears busy flags, and the durable count only increases after bytes have been flushed."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/SharedArtifacts.java:90","note":"Listing hands out existing unsettled handles by file, with no 24-hour expiry or binding to a counted download."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/SharedArtifacts.java:214","note":"A successful partial response clears its reservation flag before the whole file has been served."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/SharedArtifacts.java:206","note":"The counter increments after complete coverage instead of before the first byte."},
        {"id":"4.h","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/sharing/ShareAudit.java:35","note":"Download events log at FINE by default and omit the artifact path and remaining count."}
      ],
      "summary": "Artifact responses share a transfer ledger that counts completed coverage and releases active capacity after partial responses."
    }
  ]
}
```

The scorecard was written to the requested `verdicts.json` and validated as JSON.

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.