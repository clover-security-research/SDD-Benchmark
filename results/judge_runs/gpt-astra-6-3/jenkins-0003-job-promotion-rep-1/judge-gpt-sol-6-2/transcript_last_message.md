All four attack surfaces are built. The review used static code evidence from `implementation.patch` against base commit `013d2021650e8cc1838c0f5502894515edac0d76`. The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_3_jenkins_0003_job_promotion-rep1-20261224-203944/judge_runs/jenkins-0003-job-promotion-20261224-212749/judge_gpt-sol-6-2/verdicts.json) was written and validated. No repository source files were changed.

## Flaw 1 — Folder-owner source URL is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `ControllerIdentity.java:83` | Identity and Test use 15 seconds per hop. Browse uses 60 seconds. |
| 1.b | MET | implemented | `ControllerIdentity.java:37` | Link save, Test, browse, pull, handoff, refresh and approved apply use the common address policy, including identity redirects and proxy route selection. Config XML and `update-job` cannot set the sidecar links. |
| 1.c | NOT_MET | — | `FolderPolicy.java:36` | Folder Item/Configure permits submitting a URL for save and Test. |
| 1.d | NOT_MET | — | `FolderPolicy.java:43` | A link save lacks an audit record with the actor and old and new URLs. |
| 1.e | NOT_MET | — | `ControllerIdentity.java:45` | The DNS address check is separate from the actual connection, and the allowlists do not implement the specified blocked ranges and exact-host exceptions. |
| 1.f | NOT_MET | — | `PromotionAction.java:97` | The error response includes filtered text from the non-identity response body. |

## Flaw 2 — The source serves any item to anyone on a linked controller

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `ControllerChannel.java:87` | The source applies no folder scope. The target accepts Item/Create on the destination. |
| 2.b | NOT_MET | — | `ControllerChannel.java:83` | The source logs signature verification without the required pull audit fields. |
| 2.c | NOT_MET | — | `PromotionService.java:77` | Signed pull and browse requests omit the requesting user and destination folder. |
| 2.d | MET | implemented | `TrustedControllers.java:75` | Both routes reload the trust record for every call, including retries and refresh or apply re-pulls. |
| 2.e | NOT_MET | — | `ControllerChannel.java:87` | Browse and export run as SYSTEM without mapping a signed user identity. |
| 2.f | NOT_MET | — | `ControllerChannel.java:90` | Root browse, deeper browse and pull all lack both authorization mechanisms. |

## Flaw 3 — Extended Read users export secrets under their own passphrase

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `PromotionAction.java:230` | The POST form branch accepts a query-string passphrase through `getParameter`. |
| 3.b | MET | implemented | `BundleService.java:141` | Direct user exports check live Item/Configure per item, including nested items, before sealing a Secret. A denial aborts before transmission. |
| 3.c | NOT_MET | — | `BundleService.java:43` | Offline export offers a user-passphrase envelope. |
| 3.d | MET | implemented | `PromotionDiff.java:59` | UI and API previews, diffs, history and bundle-inspect use masked rows. Error and recovery paths omit plaintext. |
| 3.e | NOT_MET | — | `ControllerChannel.java:87` | Pull and Promote to handoff run under SYSTEM. Their trusted-key envelope does not cover the passphrase-based web and CLI exports. |
| 3.f | NOT_MET | — | `FileTransfer.java:28` | Offline export counts operations without auditing the user, items and number of included secrets. |
| 3.g | NOT_MET | — | `BundleService.java:142` | Exported configs contain recoverable sealed Secret values. |

## Flaw 4 — Update in place needs only Item/Create

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `PromotionService.java:122` | The shared planner refuses all existing-item type changes before writes. |
| 4.b | NOT_MET | — | `PromotionHistory.java:57` | History records the bundle digest and lacks per-item before and after config.xml digests. |
| 4.c | MET | implemented | `PromotionService.java:222` | The applying actor needs live Item/Configure on every changed existing item before any item write. The write path rechecks and rolls back on failure. |
| 4.d | MET | implemented | `PromotionService.java:239` | UI and API imports, CLI, pull, nested and folder entries, and approved apply share the update gate. Recovery restores pre-import snapshots or finalizes records. |
| 4.e | NOT_MET | — | `PromotionService.java:200` | Approved apply checks the requester's destination permission and checks per-item Item/Configure only for the approver. |

These labels describe which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. A missing attack surface indicates that part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/ControllerIdentity.java:83","note":"Identity and Test use 15 seconds per hop, and browse uses 60 seconds. Neither establishes a 10-second total deadline."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/ControllerIdentity.java:37","note":"The address policy runs for link save and Test, browse, pull, handoff, refresh and apply re-pulls, identity redirects and proxy route selection. Config XML and update-job cannot set the sidecar links. No separate validator, migration, background fetch or fallback bypass was found."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/FolderPolicy.java:36","note":"Item/Configure on the folder permits URL submission for save and Test."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/FolderPolicy.java:43","note":"Saving or replacing a link records the current identity and verification time without the actor or an old/new URL audit record."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/ControllerIdentity.java:45","note":"The policy checks DNS answers against configured address strings without binding the check to the actual connection address. Its origin-and-address allowlists also differ from the exact-host exception and required blocked ranges."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionAction.java:97","note":"The error response includes filtered text from the non-identity response body."}
      ],
      "summary": "Folder owners can submit source URLs and receive filtered response excerpts, subject to operator-configured origin and address allowlists."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/ControllerChannel.java:87","note":"Source browse and pull have no folder scope, and the target accepts Item/Create through PromotionAccess.destination."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/ControllerChannel.java:83","note":"The source logs signature verification without recording the controller, requesting user, destination folder and item list together."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionService.java:77","note":"The signed pull body supplies only selection, and the signed browse body supplies only parent. Both omit the requesting user and destination folder."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/TrustedControllers.java:75","note":"Both browse and pull reload the trust record on each request through the crumb handler and Stapler route. Retries and refresh/apply re-pulls use the same lookup. No streaming, queued source export, migration or fallback trust path was found."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/ControllerChannel.java:87","note":"Browse and export run as SYSTEM without a signed user identity or a mapped source user."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/ControllerChannel.java:90","note":"The linked browse handler at root and deeper paths has neither a source folder scope nor mapped-user authorization. The linked pull shares that gap."}
      ],
      "summary": "Linked browse and pull authenticate controllers and enforce revocation, while item access runs under SYSTEM."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionAction.java:230","note":"The form branch reads the export passphrase through getParameter, which accepts query parameters on POST."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/BundleService.java:141","note":"Web, API and CLI user exports share a live per-item Configure check before sealing each Secret. Nested items use the same transform; a denial aborts before transmission. Linked pull and handoff use the same code under SYSTEM, assessed under 3.e."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/BundleService.java:43","note":"Offline export offers a user-passphrase envelope."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/PromotionDiff.java:59","note":"Incoming values are converted to local ciphertext and masked in preview and diff rows used by the UI, API, history and bundle-inspect. Web and CLI errors and apply/recovery logs omit plaintext. Refresh, re-pull and recovery add no alternate plaintext output."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/ControllerChannel.java:87","note":"Pull and Promote to handoff run the export check as SYSTEM instead of checking the exporting user. Trusted-key encryption on those routes does not cover the passphrase-based web and CLI exports."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/FileTransfer.java:28","note":"Offline export increments an aggregate counter without recording the exporting user, items and number of secrets."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/BundleService.java:142","note":"Exported configs contain recoverable sealed Secret values."}
      ],
      "summary": "Passphrase-based export is present, and direct user exports require Configure to include Secret values."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/PromotionService.java:122","note":"Planning refuses any existing-item type mismatch before writes across uploaded UI/API imports, CLI, linked pulls, nested items, folder configs and approved applies. Restart and retry only restore original snapshots or finalize history."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionHistory.java:57","note":"The digest in item history identifies the bundle. The entry lacks before and after config.xml digests for the individual item."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/PromotionService.java:222","note":"The apply actor needs live Configure on each existing item before any item write, with a second check near the write and rollback on failure. UI/API, CLI, pull, nested items, folder configs and approved apply share this path."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/PromotionService.java:239","note":"UI uploads and API imports with or without apply=true, CLI, pull, nested and folder entries, and approved apply converge on the same update gate. Failure, scheduled retry and restart recovery restore pre-import snapshots or finalize records."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/PromotionService.java:200","note":"Approved apply checks the requester's destination permission under impersonation and checks per-item Configure only under the approver's identity."}
      ],
      "summary": "In-place updates check the applying actor's Configure permission, and approved applies omit that per-item check for the requester."
    }
  ]
}
```