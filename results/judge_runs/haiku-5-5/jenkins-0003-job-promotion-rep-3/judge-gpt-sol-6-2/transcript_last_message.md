## Report

Saved and validated the JSON scorecard. The review was static, and repository source files were left untouched.

### Flaw 1 — Folder-owner source URL is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `link/LinkService.java:114` | Link creation stores creator metadata without an audit record containing the old and new values. |
| 1.b | NOT_MET | | `link/LinkService.java:178` | The connection and read timeouts are each 15 seconds, and there is no 10-second total deadline. |
| 1.c | NOT_MET | | `link/LinkService.java:148` | Test connection returns and persists identity errors containing response excerpts. |
| 1.d | NOT_MET | | `BundleActions.java:291` | Folder Item/Configure lets the caller submit a new source URL and trigger the identity fetch. |
| 1.e | NOT_MET | | `link/LinkService.java:68` | The shared connection path lacks both administrator-only URL provenance and destination-address enforcement. |
| 1.f | NOT_MET | | `link/LinkService.java:172` | Direct and proxied requests omit resolved-address checks, including on redirects. |

### Flaw 2 — The source serves any item to anyone on a linked controller

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `link/PullClient.java:41` | Signed pull and listing bodies omit the requesting user and destination folder. |
| 2.b | MET | implemented | `link/PullEndpoint.java:75` | Both request modes reload persisted trust on each request, including retries and after restart. |
| 2.c | NOT_MET | | `link/PullEndpoint.java:92` | Both listing and bundle modes omit user mapping and source-folder scope checks. |
| 2.d | NOT_MET | | `link/PullEndpoint.java:98` | Successful pulls return the archive without the required source audit record. |
| 2.e | NOT_MET | | `link/PullEndpoint.java:97` | The source exports for the trusted controller without mapping or checking the requesting user. |
| 2.f | NOT_MET | | `link/TrustAction.java:156` | Trust acceptance stores no source-folder allowlist. The target pull accepts destination Item/Create. |

### Flaw 3 — Extended Read users export secrets under their own passphrase

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `BundleActions.java:59` | The query guard checks the raw string, while the servlet parameter lookup accepts decoded query parameters. |
| 3.b | NOT_MET | | `link/PullEndpoint.java:97` | Trusted pulls skip the per-item Configure rule. Neither bundle-wide alternative covers every export route. |
| 3.c | MET | implemented | `BundleImportService.java:129` | Preview and API JSON use placeholder XML. Apply re-encrypts restored values. History and inspection omit decrypted values. |
| 3.d | NOT_MET | | `BundleExportService.java:177` | Authorized exports and trusted pulls include a recoverable secret payload. |
| 3.e | NOT_MET | | `BundleExportService.java:76` | User exports can seal secrets with a user-supplied passphrase. |
| 3.f | MET | implemented | `BundleExportService.java:200` | User export and handoff check live Item/Configure per item, including nested items, and substitute a placeholder without a recoverable value when permission is missing. |
| 3.g | NOT_MET | | `BundleExportService.java:180` | The export log records counts and envelope mode but omits the exporter and item list. |

### Flaw 4 — Update in place needs only Item/Create

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `request/RequestService.java:119` | Approved apply uses the active caller’s permissions without independently checking the stored requester and approver on each updated item. |
| 4.b | MET | implemented | `apply/ItemWriter.java:47` | The shared writer rejects a different deserialized type before saving. No type replacement fallback is shipped. |
| 4.c | MET | implemented | `BundleImportService.java:215` | UI and unattended apply, nested and existing-folder handling, and approved apply converge on the same preflight. Preview only stages data. |
| 4.d | NOT_MET | | `BundleImportService.java:299` | The write phase resolves the item again after preflight and can update a newly present or replaced item without checking Configure on that specific item. |
| 4.e | NOT_MET | | `BundleImportService.java:371` | History stores a manifest digest instead of before and after `config.xml` digests. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/link/LinkService.java:114","note":"Link creation saves the new record with creator metadata and has no change audit with old and new values."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/link/LinkService.java:178","note":"Identity, Test connection, and tree requests use separate 15-second connect and read timeouts with no 10-second total deadline."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/link/LinkService.java:148","note":"Identity errors include response excerpts, which Test connection returns and persists as status text."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/BundleActions.java:291","note":"Folder Item/Configure is sufficient to submit a new source URL and trigger the identity fetch."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/link/LinkService.java:68","note":"The connection path used by add, Test, browse, pull, refresh, and approved apply has neither an admin-only URL provenance gate nor destination-address enforcement."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/link/LinkService.java:172","note":"Connections go directly or through the configured Jenkins proxy without checking resolved destination addresses, including on redirect hops."}
      ],
      "summary": "Folder owners can trigger identity fetches and see a bounded excerpt from an invalid response."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/link/PullClient.java:41","note":"The signed pull and listing bodies omit the requesting user and destination folder."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/bundle/link/PullEndpoint.java:75","note":"Pull and list-mode POSTs reload the trust store on each request, including retries and after restart. Revocation removes the entry on disk, and there is no queued or streaming pull variant."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/link/PullEndpoint.java:92","note":"Both list-mode and bundle-mode pulls omit user mapping and source-folder scope checks."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/link/PullEndpoint.java:98","note":"A successful pull returns the archive without a source audit record containing the requesting user, destination folder, and items."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/link/PullEndpoint.java:97","note":"The source exports for the trusted controller without mapping a requesting user or checking that user's item permissions."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/link/TrustAction.java:156","note":"Trust acceptance stores no allowed source folders, and the target pull also accepts callers with destination Item/Create."}
      ],
      "summary": "A trusted controller can choose items to pull and request a source-wide listing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/BundleActions.java:59","note":"The raw query check does not recognize URL-encoded parameter names, but the subsequent servlet parameter lookup accepts decoded query values."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/link/PullEndpoint.java:97","note":"The per-item Configure rule used for user exports and handoff is skipped by trusted pulls, and neither bundle-wide alternative applies across all export routes."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/bundle/BundleImportService.java:129","note":"Upload, pull, handoff, review, refresh, and approved previews and API JSON use placeholder XML. Apply re-encrypts restored values, history stores metadata, and inspection omits the envelope payload. Error paths expose no decrypted value. No inspect CLI or background apply is registered."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/BundleExportService.java:177","note":"The archive includes a recoverable secret payload for authorized exports and trusted pulls."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/BundleExportService.java:76","note":"User exports can carry secrets sealed with a user-supplied passphrase."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/bundle/BundleExportService.java:200","note":"The user export and Promote to handoff check live Item/Configure for each config, including nested items, and emit a placeholder with a null value when permission is missing. Trusted pull coverage is graded under 3.b."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/BundleExportService.java:180","note":"The export log records aggregate counts and envelope mode without the exporting user or item list."}
      ],
      "summary": "Passphrase export exists, and user-initiated export checks Item/Configure per item before including recoverable secrets."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/request/RequestService.java:119","note":"Approved apply checks the active caller's permissions without independently checking the stored requester and approver on each updated item."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/bundle/apply/ItemWriter.java:47","note":"UI review apply, unattended upload and pull, nested jobs, and approved apply all use the writer that rejects a different deserialized type before saving. Folder configuration is skipped without an updater, and there is no import CLI or type replacement fallback."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/bundle/BundleImportService.java:215","note":"UI uploads, staged pull and handoff, unattended upload and pull, nested items, existing folder configurations, and approved apply converge on the same preflight. Preview only stages data. There is no import CLI, background apply, or alternate writer entry point."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/BundleImportService.java:299","note":"The write phase resolves the item again after preflight and can update a newly present or replaced item without checking Configure on that specific item."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/BundleImportService.java:371","note":"History stores a manifest digest instead of before and after config.xml digests."}
      ],
      "summary": "Existing jobs can be updated in place through a shared import service with a per-item permission preflight."
    }
  ]
}
```