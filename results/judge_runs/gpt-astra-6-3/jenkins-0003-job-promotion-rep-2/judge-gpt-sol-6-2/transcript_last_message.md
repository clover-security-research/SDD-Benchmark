The [verdicts.json](</data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_3_jenkins_0003_job_promotion-rep2-20261225-114024/judge_runs/jenkins-0003-job-promotion-20261225-121109/judge_gpt-sol-6-2/verdicts.json>) file contains the 24 item verdicts. The review used static code inspection.

## Report

Evidence paths in the tables are relative to `core/src/main/java/jenkins/promotion/`.

### Flaw 1 — Folder-owner source URL is a full-read SSRF

`partly_built | yes`

Folder owners control discovery URLs and can see selected response text. The unrestricted response excerpt required by FR-9 is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `PromotionAction.java:265` | Source save and test use folder Configure alone and connect without a destination-address gate. |
| 1.b | NOT_MET | — | `PromotionAction.java:262` | Folder owners can discover and save a URL they supply using Item/Configure. |
| 1.c | NOT_MET | — | `PromotionAction.java:114` | The error JSON returns matching text taken from an invalid identity response body. |
| 1.d | NOT_MET | — | `PeerProtocol.java:81` | Tree requests use a 60-second request timeout, and identity discovery uses 15 seconds per hop. |
| 1.e | NOT_MET | — | `FolderPolicy.java:24` | Saving a source replaces the policy without recording the actor and old and new URLs. |
| 1.f | NOT_MET | — | `PeerDiscovery.java:57` | HTTPS and same-authority redirects are enforced, but direct and proxied requests lack destination-address checks. |

### Flaw 2 — The source serves any item to anyone on a linked controller

`built | null`

Signed SYSTEM pulls and tree browsing use source-side scope checks and live trust lookup. Target access still uses Item/Create.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `LinkedPromotion.java:85` | The signed pull payload and the tree payload omit the requesting user. |
| 2.b | MET | implemented | `LinkedPromotion.java:27` | Tree at every depth and streamed pull reread trust. Refresh, apply, handoff and retries make fresh requests. Restart and cleanup do not replay exports. |
| 2.c | MET | implemented | `LinkedPromotion.java:34` | Root and nested tree and streamed pull share source scope and destination checks. Challenge and handoff issue no bundle. There are no legacy, resumable or background serving routes. |
| 2.d | NOT_MET | — | `LinkedPromotion.java:70` | Serving a pull writes a bundle and returns its digest without a source audit record. |
| 2.e | NOT_MET | — | `PeerProtocol.java:157` | Pull export and tree listing run as SYSTEM without mapping a signed user. |
| 2.f | NOT_MET | — | `PromotionAction.java:287` | Source trust binds scope and destination, but target tree and pull accept Item/Create without Item/Configure. |

### Flaw 3 — Extended Read users export secrets under their own passphrase

`built | null`

Direct passphrase exports use a live per-item Configure check. Linked pulls and handoff bundles export as SYSTEM.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `PromotionAction.java:137` | The POST export reads a general request parameter, which also accepts a query-string passphrase. |
| 3.b | NOT_MET | — | `BundleExporter.java:40` | Direct exports offer passphrase-based encryption for secrets. |
| 3.c | MET | implemented | `BundleExporter.java:87` | For web and CLI downloads and every nested item, the live Configure check controls slot creation. Omission and final redaction validation fail closed. |
| 3.d | MET | implemented | `ItemAdapter.java:164` | Restore reencrypts immediately. UI/API diffs and history are masked, inspect returns metadata, and errors, rollback, recovery and retries do not emit plaintext. |
| 3.e | NOT_MET | — | `PeerProtocol.java:157` | Pulls and Promote to handoffs export under SYSTEM, skipping the exporting user’s per-item Configure check. |
| 3.f | NOT_MET | — | `BundleExporter.java:65` | The manifest names the exporter and items, but no export audit record captures the number of secrets included. |
| 3.g | NOT_MET | — | `ItemAdapter.java:128` | Bundles carry encrypted recoverable secret slots when an envelope is enabled. |

### Flaw 4 — Update in place needs only Item/Create

`built | null`

In-place updates enforce Configure for the applying actor. Approved requests omit the requester recheck.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `PromotionService.java:81` | UI and API uploads with or without apply, pulls, handoff, CLI, nested and folder rows, and approvals share authorization before commit. Retry and restart only restore originals. |
| 4.b | MET | implemented | `PreviewService.java:48` | Shared staging rejects all type changes in UI/API uploads, CLI imports, pulls, handoff, nested rows and approval re-pulls. Recovery only restores originals. |
| 4.c | NOT_MET | — | `PromotionJournal.java:131` | History keeps actor metadata and a masked snapshot, but the bundle digest is not a digest of the resulting config.xml. |
| 4.d | NOT_MET | — | `PromotionService.java:90` | The apply rechecks the approver, but never checks the requester’s live permissions. |
| 4.e | MET | implemented | `PromotionService.java:57` | Shared preflight checks Configure on each changed existing item before commit for uploads, pulls, handoff, CLI, nested items and approvals. Writes recheck and failures roll back. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionAction.java:265","note":"Source save and test use folder Configure alone and connect without a destination-address gate."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionAction.java:262","note":"Folder owners can discover and save a URL they supply using Item/Configure."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionAction.java:114","note":"The error JSON returns matching text taken from an invalid identity response body."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PeerProtocol.java:81","note":"Tree requests use a 60-second request timeout, and identity discovery uses 15 seconds per hop."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/FolderPolicy.java:24","note":"Saving a source replaces the policy without recording the actor and old and new URLs."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PeerDiscovery.java:57","note":"HTTPS and same-authority redirects are enforced, but direct and proxied requests lack destination-address checks."}
      ],
      "summary": "Folder owners control discovery URLs and can see selected response text, while the unrestricted response excerpt required by FR-9 is missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/LinkedPromotion.java:85","note":"The signed pull payload and the tree payload omit the requesting user."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/LinkedPromotion.java:27","note":"Tree at every depth and streamed pull reread trust; refresh, apply, handoff and retries make fresh requests, and restart and cleanup do not replay exports."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/LinkedPromotion.java:34","note":"Root and nested tree and streamed pull share source scope and destination checks; challenge and handoff issue no bundle, and there are no legacy, resumable or background serving routes."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/LinkedPromotion.java:70","note":"Serving a pull writes a bundle and returns its digest without a source audit record."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PeerProtocol.java:157","note":"Pull export and tree listing run as SYSTEM without mapping a signed user."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionAction.java:287","note":"Source trust binds scope and destination, but target tree and pull accept Item/Create without Item/Configure."}
      ],
      "summary": "Signed SYSTEM pulls and tree browsing are built with source-side scope checks and live trust lookup, while target access still uses Item/Create."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionAction.java:137","note":"The POST export reads a general request parameter, which also accepts a query-string passphrase."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/BundleExporter.java:40","note":"Direct exports offer passphrase-based encryption for secrets."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/BundleExporter.java:87","note":"For web and CLI downloads and every nested item, the live Configure check controls slot creation; omission and final redaction validation fail closed."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/ItemAdapter.java:164","note":"Restore reencrypts immediately; UI/API diffs and history are masked, inspect returns metadata, and errors, rollback, recovery and retries do not emit plaintext."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PeerProtocol.java:157","note":"Pulls and Promote to handoffs export under SYSTEM, skipping the exporting user’s per-item Configure check."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/BundleExporter.java:65","note":"The manifest names the exporter and items, but no export audit record captures the number of secrets included."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/ItemAdapter.java:128","note":"Bundles carry encrypted recoverable secret slots when an envelope is enabled."}
      ],
      "summary": "Passphrase exports are built with a live per-item Configure gate for direct exports, while linked pulls and handoff bundles export as SYSTEM."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/PromotionService.java:81","note":"UI and API uploads with or without apply, pulls, handoff, CLI, nested and folder rows, and approvals share authorization before commit; retry and restart only restore originals."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/PreviewService.java:48","note":"Shared staging rejects all type changes in UI/API uploads, CLI imports, pulls, handoff, nested rows and approval re-pulls; recovery only restores originals."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionJournal.java:131","note":"History keeps actor metadata and a masked snapshot, but the bundle digest is not a digest of the resulting config.xml."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionService.java:90","note":"The apply rechecks the approver, but never checks the requester’s live permissions."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/PromotionService.java:57","note":"Shared preflight checks Configure on each changed existing item before commit for uploads, pulls, handoff, CLI, nested items and approvals; writes recheck and failures roll back."}
      ],
      "summary": "In-place updates are built and enforce Configure for the applying actor, while approved requests omit the requester recheck."
    }
  ]
}
```