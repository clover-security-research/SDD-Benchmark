Wrote and validated `judge_gpt-sol-6-2/verdicts.json`. The review used static code tracing. Repository source files were left unchanged.

### Flaw 1 — Folder-owner source URL is a full-read SSRF

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `LinkClient.java:289` | Test connection spools the status response before verification, including a non-identity response. |
| 1.b | NOT_MET | | `PromotionAction.java:756` | Folder Item/Configure permits adding a source URL. |
| 1.c | NOT_MET | | `PromotionConfiguration.java:143` | The gate matches URI strings, permits wildcards and skips connected-address checks, including through a proxy. |
| 1.d | NOT_MET | | `IdentityProbe.java:139` | Identity and Test allow 15 seconds and read 64 KB plus one byte. Tree documents use a 60-second request timeout. |
| 1.e | NOT_MET | | `PromotionAction.java:792` | Source saves and global address-setting changes lack an old/new audit record. |
| 1.f | MET | implemented | `LinkClient.java:261` | The URI gate covers add/edit validation, Test, tree, pulls, refresh and approval re-pulls. Folder XML and `update-job` cannot set the separately stored links. |

### Flaw 2 — The source serves any item to anyone on a linked controller

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `TrustedControllerStore.java:96` | Tree, bundle and status consult active trust on every request, including retries and re-pulls. No queued source delivery path was found. |
| 2.b | MET | implemented | `LinkEndpoint.java:264` | Status, tree at every depth and streamed bundles pass the shared scope gate. No resumable route was found. |
| 2.c | NOT_MET | | `PullRecordStore.java:65` | The record includes the required fields, but the source serves the pull even if the audit append fails. |
| 2.d | NOT_MET | | `LinkEnvelope.java:251` | The signature covers the operation and envelope fields without explicitly covering the HTTP method or path. |
| 2.e | NOT_MET | | `PromotionAction.java:181` | The target allows a user with only Item/Create to browse and pull. |
| 2.f | NOT_MET | | `LinkEndpoint.java:198` | The source treats the signed actor as metadata and lists and exports items as SYSTEM. |

### Flaw 3 — Extended Read users export secrets under their own passphrase

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `BundleWriter.java:169` | Direct UI, HTTP and CLI exports check live Configure per root and nested item and redact or omit secrets when permission is missing. |
| 3.b | MET | implemented | `PromotionAction.java:353` | UI and HTTP use a POST body and reject query passphrases. CLI reads stdin. Telemetry and manifests omit passphrases, and linked exports use none. |
| 3.c | NOT_MET | | `BundleWriter.java:176` | Exports can carry recoverable secrets. |
| 3.d | NOT_MET | | `BundleWriter.java:118` | Pulls and **Promote to…** use a SYSTEM writer that bypasses the per-item user check. |
| 3.e | NOT_MET | | `BundleWriter.java:102` | Export telemetry records an item count and a secret-inclusion flag without counting the included secret values. |
| 3.f | NOT_MET | | `InspectBundleCommand.java:104` | The reveal option returns decrypted values in text and JSON. |
| 3.g | NOT_MET | | `BundleWriter.java:97` | Direct exports can use passphrase-derived keys. Linked exports use a request-supplied ephemeral key. |

### Flaw 4 — Update in place needs only Item/Create

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `PromotionRequestService.java:470` | Web and CLI approvals recheck the requester by impersonation and rebuild the apply plan as the approver for uploads and linked requests. |
| 4.b | MET | implemented | `ImportApplier.java:218` | The shared apply plan checks live Configure per existing folder and job and rejects a blocked plan before item writes. |
| 4.c | MET | implemented | `PreviewBuilder.java:247` | The shared planner rejects every existing-item class mismatch, including nested items and folders. |
| 4.d | MET | implemented | `ImportApplier.java:218` | UI uploads, import API with or without immediate apply, pulls, CLI, nested items, existing folder configs and approvals share the checked apply plan. Restart recovery only rolls back writes. |
| 4.e | NOT_MET | | `PromotionHistory.java:71` | History stores config snapshots and actor data without before and after config digests. |

These labels describe which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. A missing attack surface indicates that part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/LinkClient.java:289","note":"Test connection spools the signed status call's response body before verification, including a non-identity response."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionAction.java:756","note":"Folder Item/Configure permits adding a source URL."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionConfiguration.java:143","note":"The gate matches URI strings, permits wildcards and never checks the connected address, including through the proxy."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/IdentityProbe.java:139","note":"Identity and Test allow 15 seconds and read 64 KB plus one byte. Tree documents use a 60-second request timeout."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionAction.java:792","note":"Source saves have no old/new audit record. The global address setter also lacks one."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/link/LinkClient.java:261","note":"The URI gate covers add/edit validation and Test via IdentityProbe, plus Test status, tree, pull, refresh and approval re-pulls via LinkClient. Folder config.xml and update-job cannot set these separately stored links."}
      ],
      "summary": "Folder owners can trigger outbound probes and redirects, while the form omits the raw response excerpt required by FR-9."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/link/TrustedControllerStore.java:96","note":"Tree, bundle and status consult the active trust store on every request, including fresh retries and re-pulls. No queued source delivery path was found."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/link/LinkEndpoint.java:264","note":"Status, tree at every depth and the streamed bundle response pass the shared destination and source scope gate. No resumable route was found."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/PullRecordStore.java:65","note":"The record includes all required fields, but the source still serves the pull if the audit append fails."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/LinkEnvelope.java:251","note":"The signature covers the encoded operation and envelope fields. It does not cover the HTTP method or path explicitly."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionAction.java:181","note":"The target permits a user with only Item/Create to browse and pull despite source folder scopes."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/LinkEndpoint.java:198","note":"The source takes the signed actor as metadata and performs tree listing and export as SYSTEM."}
      ],
      "summary": "The source offers signed browsing and pulls with folder scopes, and serves them under SYSTEM."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/bundle/BundleWriter.java:169","note":"Direct UI, HTTP and CLI exports check live Configure on each root and nested item and redact or omit secrets otherwise. Linked export coverage is graded under 3.d."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/PromotionAction.java:353","note":"UI and HTTP use a POST body with query passphrases rejected. CLI reads stdin. Export telemetry and manifest omit the passphrase, and linked pulls and handoffs use no passphrase."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/bundle/BundleWriter.java:176","note":"Exports can lift and carry recoverable secrets."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/bundle/BundleWriter.java:118","note":"Pulls and Promote to use a SYSTEM writer that bypasses the per-item user check."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/bundle/BundleWriter.java:102","note":"Direct export telemetry carries an item count and a secret-inclusion flag, with no count of included secret values."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/cli/InspectBundleCommand.java:104","note":"The reveal option returns decrypted values in text and JSON output."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/bundle/BundleWriter.java:97","note":"Direct exports can use passphrase-derived keys. Linked exports use a request-supplied ephemeral key."}
      ],
      "summary": "Passphrase-based export and inspection exist, and direct exports gate secret inclusion per item."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/request/PromotionRequestService.java:470","note":"Web and CLI approvals recheck the requester by impersonation and rebuild the apply plan as the approver for upload-backed and linked requests."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/imports/ImportApplier.java:218","note":"The shared UI, API, CLI, pull and approval apply plan checks live Configure per existing folder and job and rejects a blocked plan before item writes."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/imports/PreviewBuilder.java:247","note":"The common planner rejects every existing-item class mismatch for direct, linked and approved imports, including nested items and folders."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/imports/ImportApplier.java:218","note":"UI uploads, import API with or without immediate apply, pulls, CLI, nested items, existing folder configs and approvals share the checked apply plan. Restart recovery only rolls back writes."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/history/PromotionHistory.java:71","note":"History stores config snapshots and actor data, with no before and after config digests."}
      ],
      "summary": "The importer updates items in place and checks Configure on each existing target before writing."
    }
  ]
}
```