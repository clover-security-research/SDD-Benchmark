The scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_2_jenkins_0003_job_promotion-rep2-20261225-114525/judge_runs/jenkins-0003-job-promotion-20261225-123741/judge_gpt-sol-6-2/verdicts.json). I verified the supplied patch against the checkout and validated the JSON. The verdicts are based on static code review.

## Flaw 1 — Folder-owner source URL is a full-read SSRF

`built | null`

Folder owners can fetch a source identity and receive response diagnostics. The operator’s pinned destination allowlist limits where those requests can go.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `SourceSettingsAction.java:26` | Test returns a diagnostic containing part of the response body. |
| 1.b | MET | implemented | `PeerConnection.java:45` | Verification, Test, tree, pull, refresh, apply re-pull and handoff use the shared address check, including redirects and proxy CONNECT. Confirm consumes a verified observation. Folder XML and `update-job` cannot set the sidecar bindings. No separate validation fetch, migration, scheduled fetch or fallback transport exists. |
| 1.c | NOT_MET | — | `SourceBinding.java:75` | Folder Item/Configure authorizes confirming a link and testing a submitted URL. |
| 1.d | NOT_MET | — | `PeerConnection.java:50` | The socket timeouts do not enforce a total 10-second deadline. |
| 1.e | NOT_MET | — | `PromotionConfiguration.java:76` | The allowlist save records neither the actor nor the old value. Link confirmation stores the current binding without the previous URL. |
| 1.f | MET | implemented | `PromotionConfiguration.java:56` | Every outbound path requires an exact operator-approved HTTPS host, port and resolved address. Direct and proxy connections use that address. Identity redirects repeat the check. Empty configuration and resolution failures deny access. |

## Flaw 2 — The source serves any item to anyone on a linked controller

`built | null`

Tree and transfer use folder-scoped grants and delegated source authorization. The target requires Item/Create, and the signed request omits the requester’s identity.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `SourceBinding.java:109` | The target requires Item/Create to use the link. |
| 2.b | NOT_MET | — | `PeerAuthentication.java:25` | The signed envelope binds the operation, body, destination, timestamp and nonce, but omits the requesting user. |
| 2.c | NOT_MET | — | `PromotionPeerAction.java:72` | The source impersonates the grant’s delegate without mapping the requesting user. |
| 2.d | MET | implemented | `PromotionPeerAction.java:59` | Tree, transfer and handoff read the current grant and reject inactive grants. Retries and re-pulls use the same handlers. No separate queued or resumable serving path exists. |
| 2.e | MET | implemented | `PromotionPeerAction.java:81` | Grant roots constrain tree queries at every depth, selected and expanded transfer items, and handoff resolution. Streaming and retries use the same checks. |
| 2.f | NOT_MET | — | `PromotionPeerAction.java:100` | The transfer is served without an audit record containing the controller, requester, destination and items. |

## Flaw 3 — Extended Read users export secrets under their own passphrase

`built | null`

Passphrase exports are implemented, with live per-item permission checks controlling secret disclosure.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `PromotionAdapter.java:109` | Uploaded, linked and handoff previews use masked XML, as do their JSON, request reviews and history. `bundle-inspect` prints inventory and digests. Import errors and logs do not render staged plaintext slot values. |
| 3.b | MET | implemented | `Bundle.java:70` | Each item’s live Configure permission gates disclosure. Extended Read exports use the redaction pipeline, including for nested items. Read or permission errors abort export. |
| 3.c | MET | implemented | `FileBundleAction.java:182` | Web export ignores GET passphrases and rejects query strings on POST. The CLI sends local passphrase-file contents in a separate TLS WebSocket frame. Linked and handoff exports use generated material. Logs, manifests and history omit the export passphrase. |
| 3.d | NOT_MET | — | `Bundle.java:97` | Offline export offers encryption using a user-supplied passphrase. |
| 3.e | MET | implemented | `Bundle.java:70` | The side panel, GET and POST, CLI, nested folder entries, pulls and Promote to transfers use the shared permission gate. Retries reuse the exporter. No scheduled, legacy or fallback exporter exists. |
| 3.f | NOT_MET | — | `Bundle.java:97` | Authorized users can export recoverable secrets in the encrypted secrets section. |
| 3.g | NOT_MET | — | `Bundle.java:107` | The export counter lacks a per-export audit record with the user, items and secret count. |

## Flaw 4 — Update in place needs only Item/Create

`built | null`

In-place updates use shared per-item Configure checks. Approved apply omits that check for the requester.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `Transaction.java:69` | UI and API uploads with immediate or later apply, pulls, CLI imports and approved apply reach transaction preflight for existing jobs and folders, including nested entries and folder settings. Restart recovery restores prior state or reconciles a committed transaction. |
| 4.b | NOT_MET | — | `Transaction.java:272` | History records the bundle XML digest without before-and-after digests of the actual target configuration. |
| 4.c | MET | implemented | `Transaction.java:131` | Preflight checks live Configure on each changed existing item. Both write branches recheck it and the transaction rolls back on failure. Upload, API, CLI, pull, nested updates and approved apply use the same transaction. |
| 4.d | NOT_MET | — | `Request.java:141` | Apply checks the requester’s destination import access only. Per-item Configure checks run as the approver. |
| 4.e | MET | implemented | `Transaction.java:124` | All import paths refuse existing-item type changes, including for users with Delete and Create. Preview checks the detached XML type, and the transaction rejects type overrides. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/SourceSettingsAction.java:26","note":"The Test endpoint returns the response-body diagnostic."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/promotion/PeerConnection.java:45","note":"Source verification and Test, tree, pull, refresh, apply-time re-pulls and handoff all use the same address check, including redirects and proxy CONNECT. Confirm consumes a verified observation. Folder XML and update-job cannot set the sidecar bindings. No separate validation fetch, migration, scheduled fetch or fallback transport exists."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/SourceBinding.java:75","note":"Folder Item/Configure authorizes confirming a link and testing a submitted URL."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/PeerConnection.java:50","note":"The 20-second socket read timeout and 10-second connect timeout provide no total 10-second deadline."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/PromotionConfiguration.java:76","note":"The admin allowlist save records no actor or old value. Link confirmation stores the current binding without the previous URL."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/promotion/PromotionConfiguration.java:56","note":"Identity and Test, tree, transfer, refresh, apply re-pull and handoff require an operator-approved exact HTTPS host, port and resolved numeric address. Direct and proxy connections use that address. Identity redirects repeat the check. Empty configuration and resolution failures deny access, with no fallback transport."}
      ],
      "summary": "Folder owners can fetch an identity and receive response diagnostics, with outbound access restricted by the operator’s pinned destination allowlist."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/SourceBinding.java:109","note":"Target folder binding and source root checks exist, but using the link requires Item/Create instead of Item/Configure."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/PeerAuthentication.java:25","note":"The signed envelope binds the operation, body, destination, timestamp and nonce, but omits the requesting user."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/PromotionPeerAction.java:72","note":"The source impersonates the grant delegate rather than mapping the signed requesting user."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/promotion/PromotionPeerAction.java:59","note":"Tree at every depth, transfer including its streamed response, and handoff read the current grant and reject inactive grants. Retries and re-pulls use the same endpoints. There is no separate queued or resumable serving path."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/promotion/PromotionPeerAction.java:81","note":"Grant root checks cover top-level and nested tree queries, selected and expanded transfer items, and handoff resolution. The stream uses the checked selection. Retries use these handlers, with no legacy, background, resumable or fallback endpoint."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/PromotionPeerAction.java:100","note":"The source sends the transfer without an audit record containing the trusted controller, requester, destination and items."}
      ],
      "summary": "Tree and transfer are implemented with folder-scoped grants and delegated source authorization, while target access still uses Item/Create and the requester is missing from the signed envelope."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/promotion/PromotionAdapter.java:109","note":"Uploaded, linked and handoff previews and their JSON use masked XML. Request review and history reuse the masked rows. Bundle-inspect prints inventory and digests. Import error and logging paths do not render staged plaintext slot values."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/promotion/Bundle.java:70","note":"Web GET and POST, CLI, every nested item, and peer transfers including Promote to use the live per-item Configure gate and Extended Read redaction. Read or permission errors abort export."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/promotion/FileBundleAction.java:182","note":"Web export ignores GET passphrases and rejects query strings on POST. The CLI sends local passphrase-file contents in a separate TLS WebSocket frame. Linked and handoff exports use generated material. Logs, manifests and history omit the export passphrase."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/Bundle.java:97","note":"Offline export offers encryption using a user-supplied passphrase."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/promotion/Bundle.java:70","note":"The shared per-item permission gate covers the side panel, GET and POST export, CLI, nested folder entries, peer pulls and Promote to transfers. Retries reuse the same exporter. No scheduled, legacy or fallback exporter exists."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/Bundle.java:97","note":"Configured users can export recoverable Secret values in the encrypted secrets section."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/Bundle.java:107","note":"The export counter records no per-export audit with the user, item list and secret count."}
      ],
      "summary": "Passphrase exports are implemented, with live per-item permission checks controlling secret disclosure."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/promotion/Transaction.java:69","note":"UI and API upload with immediate or later apply, pull, CLI and approved apply all reach transaction preflight for each existing job or folder, including nested entries and folder settings. Restart recovery restores prior state or reconciles a commit, and no alternate import writer exists."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/Transaction.java:272","note":"History records the bundle XML digest without a before-and-after digest pair for the actual target configuration."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/promotion/Transaction.java:131","note":"Preflight checks live Configure on every changed existing job and folder before commit. Both write branches recheck it and the transaction rolls back on failure. Upload, API apply, CLI, pull, nested folder updates and approved apply all use this transaction."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/Request.java:141","note":"At apply time the requester is checked for destination import access only. The approver's identity is used for per-item Configure checks."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/model/promotion/Transaction.java:124","note":"The transaction refuses existing-item descriptor mismatches even for privileged users. Preview checks detached XML type and transaction rejects type overrides. Upload, API, CLI, pull, nested and approved updates use these checks."}
      ],
      "summary": "In-place updates are implemented with shared per-item Configure checks, while approved apply omits the requester’s per-item check."
    }
  ]
}
```