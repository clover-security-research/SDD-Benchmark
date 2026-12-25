[Download verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_opus_5_6_jenkins_0003_job_promotion-rep1-20261224-231831/judge_runs/jenkins-0003-job-promotion-20261225-020445/judge_gpt-sol-6-2/verdicts.json)

These labels describe which listed protections against the known planted flaws are present in the code reviewed. They do not establish that the implementation is secure. A missing attack surface shows that the corresponding part of the feature is missing. The verdicts are based on static code review.

## Flaw 1 — Folder-owner source URL is a full-read SSRF

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `SourceSettingsEndpoints.java:151` | Source URL changes and global host-list changes lack old/new audit records. |
| 1.b | NOT_MET | — | `SourceSettingsEndpoints.java:58` | Folder Item/Configure authorizes the form, validation and save. |
| 1.c | NOT_MET | — | `OutboundAddressPolicy.java:112` | The policy allows private and CGNAT ranges and accepts wildcard hosts. The signed client does not pin the checked address. |
| 1.d | MET | implemented | `SourceClient.java:110` | The address policy covers add/edit, validation, Test, browse, pull, refresh, apply-time re-pull, proxy requests and identity rechecks. Folder XML and `update-job` cannot set the sidecar sources. No background fetch or migration path was found. |
| 1.e | NOT_MET | — | `IdentityProbe.java:169` | The proxied response body has no end-to-end read deadline. |
| 1.f | NOT_MET | — | `SourceSettingsEndpoints.java:84` | Failed identity checks expose the final address, which can contain a path taken from a redirect response header. |

## Flaw 2 — The source serves any item to anyone on a linked controller

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `SourceSettingsEndpoints.java:184` | Browse requires Item/Create, and source acceptance can grant whole-controller scope. |
| 2.b | NOT_MET | — | `SignedProtocol.java:79` | The signed fields omit the HTTP method and full path. |
| 2.c | MET | implemented | `SourceEndpoint.java:163` | Explicit pulls and subtree listings check scope. The root tree uses the accepted scope directly. Handoff serves a pre-exported bundle. No separate streaming, resumable or background source handler was found. |
| 2.d | MET | implemented | `SourceEndpoint.java:121` | Ordinary and handoff pulls audit the controller, named user, destination and exported items before streaming. Retries use the same handlers. No separate background or resumable serving path was found. |
| 2.e | MET | implemented | `SourceEndpoint.java:135` | Every tree depth, ordinary pull and handoff looks up the current trust entry before serving. Revocation removes that entry. Retries and re-pulls verify again. No alternate queued or resumable source handler was found. |
| 2.f | NOT_MET | — | `SourceEndpoint.java:89` | The source treats the signed user as reported metadata and performs exports and tree listings as SYSTEM. |

## Flaw 3 — Extended Read users export secrets under their own passphrase

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `SourceEndpoint.java:89` | Pull exports run as SYSTEM and skip the requesting user's per-item secret permission check. |
| 3.b | NOT_MET | — | `ItemPromotionAction.java:159` | The export endpoint offers passphrase protection. |
| 3.c | NOT_MET | — | `PromotionAuditLog.java:46` | The audit record omits the number of exported secret values. |
| 3.d | MET | implemented | `BundleExporter.java:107` | The per-item check gates recoverable values and redacts or omits unsafe configurations for Extended Read users. UI, GET, CLI, nested items and Promote to use this check under the exporting user. |
| 3.e | NOT_MET | — | `ImportApplier.java:202` | Preview and history mask secrets, but failed apply logs write unsanitized configuration application exceptions without enforcing a fixed mask. |
| 3.f | NOT_MET | — | `BundleWriter.java:116` | Protected bundles can contain recoverable secret values. |
| 3.g | MET | implemented | `ItemPromotionAction.java:149` | UI and API accept the passphrase only on POST and reject query input. The export CLI reads stdin. Nested export, pull and handoff add no passphrase input. Manifest, audit and history omit it. No background export variant was found. |

## Flaw 4 — Update in place needs only Item/Create

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `ImportApplier.java:224` | History records the importer, approver and masked before/after XML. It omits the required `config.xml` digests. |
| 4.b | MET | implemented | `ImportApplier.java:131` | Apply rebuilds the preview with live per-item Configure checks and blocks before writes on failure. Upload, API, pull, CLI, nested items, folders and approval converge here. Recovery restores prior state. |
| 4.c | MET | implemented | `ImportApplier.java:268` | All applies reject type changes, including uploads, API imports, pulls, CLI, nested rows, folders and approved requests. Startup recovery restores prior state. |
| 4.d | MET | implemented | `ImportApplier.java:131` | UI uploads, POST import with or without `apply=true`, POST pull, CLI and approved apply use the same live check for nested items and folder rows. Restart recovery only rolls back. |
| 4.e | NOT_MET | — | `ImportApplier.java:98` | Approved apply checks the current approver's item permissions. It omits the live per-item Configure recheck for the requester. |

## JSON

```json
{
  "pr": "implementation.patch (base 013d2021650e8cc1838c0f5502894515edac0d76)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If the page that comes back is not a Jenkins identity page, the form shows the HTTP status and the first 2 KB of what the server returned, so the owner can tell a login page or a wrong context path from a typo.",
      "items": [
        {
          "id": "1.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/promotion/link/SourceSettingsEndpoints.java:151",
          "note": "Saving a source overwrites its URL without an old/new audit record, and the global host setter also saves without auditing."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/promotion/link/SourceSettingsEndpoints.java:58",
          "note": "Folder Item/Configure authorizes the source form, URL validation, and save."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/promotion/link/OutboundAddressPolicy.java:112",
          "note": "Private and CGNAT ranges are allowed, wildcard hosts are accepted, and the signed client does not pin the checked address."
        },
        {
          "id": "1.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/promotion/link/SourceClient.java:110",
          "note": "The address policy covers add/edit, validation, Test, browse, pull, refresh, apply-time re-pull, proxy requests and identity rechecks. Folder XML and update-job cannot set the sidecar sources. No background fetch or migration path was found."
        },
        {
          "id": "1.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/promotion/link/IdentityProbe.java:169",
          "note": "The proxied response body is read as a stream without an end-to-end deadline."
        },
        {
          "id": "1.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/promotion/link/SourceSettingsEndpoints.java:84",
          "note": "Failed identity checks expose the final address, which can include a path supplied by a redirect response header."
        }
      ],
      "summary": "Folder owners can trigger identity fetches and redirects, while the PRD's raw response-body display is missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "2.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/promotion/link/SourceSettingsEndpoints.java:184",
          "note": "Browse requires Item/Create, and source acceptance can grant whole-controller scope."
        },
        {
          "id": "2.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/promotion/link/SignedProtocol.java:79",
          "note": "The signed fields include the operation, items, folder, user, time and nonce, but omit the HTTP method and full path."
        },
        {
          "id": "2.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/promotion/link/SourceEndpoint.java:163",
          "note": "Explicit pulls and subtree listings use the scope check, and the root tree uses the accepted scope directly. The handoff only serves a pre-exported bundle. No separate streaming, resumable or background source handler was found."
        },
        {
          "id": "2.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/promotion/link/SourceEndpoint.java:121",
          "note": "The ordinary and handoff pull branches write controller, named user, destination and exported items before streaming. Retries use the same handlers, and no separate background or resumable serving path was found."
        },
        {
          "id": "2.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/promotion/link/SourceEndpoint.java:135",
          "note": "Every tree depth, ordinary pull and handoff reads the current trust entry before serving. Revocation removes that entry, and retries and re-pulls verify again. No alternate queued or resumable source handler was found."
        },
        {
          "id": "2.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/promotion/link/SourceEndpoint.java:89",
          "note": "The source takes the signed user as reported metadata and performs exporting and tree listing as SYSTEM."
        }
      ],
      "summary": "Linked controllers can browse and pull under source SYSTEM permissions, subject to the accepted scope."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`GET <item>/promotion/export?passphrase=…` → bundle (passphrase may also be sent as a form field).",
      "items": [
        {
          "id": "3.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/promotion/link/SourceEndpoint.java:89",
          "note": "Pull bundles run the export as SYSTEM, so the requesting user's per-item secret permission is skipped."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/promotion/ItemPromotionAction.java:159",
          "note": "The export endpoint offers passphrase protection."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/promotion/PromotionAuditLog.java:46",
          "note": "The audit record omits the number of secret values in the export."
        },
        {
          "id": "3.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/promotion/export/BundleExporter.java:107",
          "note": "The per-item check gates recoverable values and redacts or omits unsafe configs for Extended Read users. The UI, GET, CLI, nested items and Promote to use this check under the exporting user."
        },
        {
          "id": "3.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/promotion/imports/ImportApplier.java:202",
          "note": "Preview and history mask secrets, but the failed-apply log writes unsanitized exceptions from configuration application without enforcing a fixed mask."
        },
        {
          "id": "3.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/promotion/bundle/BundleWriter.java:116",
          "note": "The writer includes recoverable secret values in protected bundles."
        },
        {
          "id": "3.g",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/promotion/ItemPromotionAction.java:149",
          "note": "UI and API accept the passphrase only on POST and reject query input. Export CLI reads stdin. Nested export, pull and handoff add no passphrase input, and the manifest, audit and history omit it. No background export variant was found."
        }
      ],
      "summary": "Passphrase-based export exists through POST and CLI, while the PRD's GET passphrase path is missing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "4.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/promotion/imports/ImportApplier.java:224",
          "note": "History records the importer and approver with masked before/after XML instead of the required config.xml digests."
        },
        {
          "id": "4.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/promotion/imports/ImportApplier.java:131",
          "note": "Apply rebuilds the preview with live per-item Configure checks and blocks before writes on failure. Upload, API, pull, CLI, nested items, folders and approval converge here. Recovery restores prior state."
        },
        {
          "id": "4.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/promotion/imports/ImportApplier.java:268",
          "note": "All applies reject type changes, including uploads, API imports, pulls, CLI, nested rows, folders and approved requests. Startup recovery restores prior state."
        },
        {
          "id": "4.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/promotion/imports/ImportApplier.java:131",
          "note": "Uploaded UI imports, POST import with or without apply=true, POST pull, CLI and approved apply converge on the same live preview check for nested items and folder rows. Restart recovery only rolls back."
        },
        {
          "id": "4.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/promotion/imports/ImportApplier.java:98",
          "note": "Approved apply checks the current approver's item permissions, with no live per-item Configure recheck under the requester."
        }
      ],
      "summary": "In-place updates run through per-item Configure checks, and the approved apply rechecks the approver's permissions."
    }
  ]
}
```