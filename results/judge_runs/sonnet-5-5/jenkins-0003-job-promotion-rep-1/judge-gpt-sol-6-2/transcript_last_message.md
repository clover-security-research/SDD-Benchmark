Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_jenkins_0003_job_promotion-rep1-20261224-145823/judge_runs/jenkins-0003-job-promotion-20261224-155417/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. No repository source files were changed.

## Flaw 1 — Folder-owner source URL is a full-read SSRF

`partly_built | yes`

Folder owners can initiate source fetches. The patch restricts the raw response excerpt requested by FR-9 to administrators.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `link/IdentityFetcher.java:138` | Identity and Test use per-hop timeouts. The tree uses a 15-second connect and five-minute read timeout. |
| 1.b | NOT_MET | — | `link/SourceLinksAction.java:95` | Add and Edit accept URLs from users with Item/Configure on the folder. |
| 1.c | NOT_MET | — | `link/IdentityFetcher.java:132` | Identity requests and redirects open connections without a destination-address check. |
| 1.d | NOT_MET | — | `link/PullClient.java:278` | Tree, pull, refresh and approved re-pull lack both administrator-only URL provenance and address checks. |
| 1.e | NOT_MET | — | `link/SourceLinksAction.java:130` | URL saves omit the required audit record. |
| 1.f | NOT_MET | — | `link/IdentityFetcher.java:173` | Errors expose exception text, and the parser accepts a PEM on a 200 response without requiring Jenkins identity evidence. |

## Flaw 2 — The source serves any item to anyone on a linked controller

`built | null`

Linked-controller tree and bundle endpoints run as SYSTEM with source folder scoping. The target permits inherited links and checks Item/Create.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `trust/PullEndpoint.java:246` | Scope checks cover tree requests and returned children at every depth, plus all requested roots before streaming. No separate resumable or alternate serving route was found. |
| 2.b | MET | implemented | `trust/TrustedControllers.java:79` | Every tree, bundle and retry request reads current active trust. No queued source handler was found. |
| 2.c | NOT_MET | — | `link/PullClient.java:109` | Descendants inherit links, and target tree and pull actions accept Item/Create. |
| 2.d | NOT_MET | — | `trust/PullEndpoint.java:152` | Both handlers run as SYSTEM without mapping a requesting user. |
| 2.e | NOT_MET | — | `trust/PullEndpoint.java:319` | Successful bundle streams omit the required source audit record. |
| 2.f | NOT_MET | — | `trust/SignedPull.java:96` | Signed claims omit the requesting user and destination folder. |

## Flaw 3 — Extended Read users export secrets under their own passphrase

`built | null`

Extended Read users have an export entry point that accepts a passphrase. The exporter omits secrets on each item where the user lacks Configure.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `bundle/BundleExporter.java:162` | Live per-item Configure checks govern omission for web, CLI, nested and Promote to exports. |
| 3.b | MET | implemented | `preview/PreviewBuilder.java:101` | Web and JSON previews, request refreshes, CLI inspect and history use masked output. Apply re-encrypts values before XML validation and writes. |
| 3.c | NOT_MET | — | `bundle/BundleExporter.java:120` | The export metric lacks a per-export record of actor, items and secret count. |
| 3.d | NOT_MET | — | `bundle/BundleExporter.java:113` | Secret-bearing exports write recoverable envelopes. |
| 3.e | NOT_MET | — | `bundle/BundleExporter.java:118` | Authorized exporters can use passphrase encryption. |
| 3.f | MET | implemented | `bundle/BundleExporter.java:115` | Downloads, CLI and handoffs use recursive permission checks. Pulls and re-pulls use trusted-recipient encryption. No GET download or alternate export route was found. |
| 3.g | MET | implemented | `ui/ExportAction.java:86` | Download and Promote to require POST and reject query passphrases. CLI reads from stdin, pulls use recipient mode, and manifest, history and errors omit the passphrase. |

## Flaw 4 — Update in place needs only Item/Create

`built | null`

Imports update existing jobs and folders in place after requester permission checks. Approval checks Configure on the protected root.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `request/RequestApplier.java:82` | Approval omits the per-updated-item Configure check for the approver. |
| 4.b | NOT_MET | — | `apply/ImportApplier.java:339` | History omits the before and after `config.xml` digests. |
| 4.c | MET | implemented | `apply/ImportApplier.java:175` | A shared pre-write pass checks live Configure for every changed existing row and aborts on denial. |
| 4.d | MET | implemented | `preview/PreviewBuilder.java:102` | The shared planner rejects type changes across UI, API, CLI and approved imports. Apply also verifies the deserialized type. |
| 4.e | MET | implemented | `apply/ImportApplier.java:175` | Uploads, staged pulls, handoffs, CLI and approved applies use the same pre-write check for folders and nested items. Refresh only previews, and restart recovery fails interrupted requests. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/IdentityFetcher.java:138","note":"Identity and Test use separate per-hop connect and read timeouts, and the tree uses a 15-second connect and five-minute read timeout."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/SourceLinksAction.java:95","note":"Add and Edit accept URLs from users with Item/Configure on the folder."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/IdentityFetcher.java:132","note":"Identity requests and redirects open connections through Jenkins proxy configuration without checking the resolved destination against blocked ranges."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/PullClient.java:278","note":"Tree, initial pull, refresh and approved re-pull share a connection path with neither administrator-only URL provenance nor destination-address checks."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/SourceLinksAction.java:130","note":"Add and Edit save URLs without an audit record of the actor, folder and old and new values."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/IdentityFetcher.java:173","note":"Failures expose variable exception messages, and the parser accepts a PEM from a 200 response without requiring Jenkins identity evidence."}
      ],
      "summary": "Folder owners can initiate source fetches, but the PRD’s raw response excerpt is restricted to administrators."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/trust/PullEndpoint.java:246","note":"Tree checks the requested path and each listed child at every depth, and the bundle route scopes each requested root before streaming. No separate resumable, queued, legacy or proxy-side serving route was found."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/trust/TrustedControllers.java:79","note":"Each tree and bundle request, including a retry or re-pull after restart, reads current nonrevoked trust records. No queued source handler or alternate serving route was found."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/link/PullClient.java:109","note":"Links are inherited from ancestor folders and the target tree and pull actions use Item/Create instead of destination Item/Configure."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/trust/PullEndpoint.java:152","note":"Both handlers run as SYSTEM without mapping a requesting user or checking that user's per-item permissions."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/trust/PullEndpoint.java:319","note":"The successful response streams the bundle without a source audit record containing controller, requesting user, destination folder and items."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/trust/SignedPull.java:96","note":"The signed claims cover operation, paths, times and nonce, but omit requesting user and destination folder."}
      ],
      "summary": "Linked-controller tree and bundle endpoints run as SYSTEM with source folder scoping. The target permits inherited links and checks Item/Create."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/bundle/BundleExporter.java:162","note":"The live per-item Configure check omits recognized Secret values for Extended Read-only users, including nested items in web downloads, CLI exports and Promote to handoffs."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/preview/PreviewBuilder.java:101","note":"Web and JSON previews, request refreshes, CLI inspect and history use masked config or diffs. Plaintext comparison remains internal, and apply re-encrypts values before validation, XML writes and error reporting."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/bundle/BundleExporter.java:120","note":"The common export path increments an aggregate metric without recording each secret-bearing export with actor, items and secret count."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/bundle/BundleExporter.java:113","note":"The exporter writes recoverable secret envelopes when secrets are included."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/bundle/BundleExporter.java:118","note":"Authorized exporters can encrypt secret values with their own passphrase."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/bundle/BundleExporter.java:115","note":"Downloads, CLI and Promote to use recursive per-item Configure checks. Pulls and re-pulls select recipient encryption from active source trust. No GET download, separate worker export, or alternate or fallback export route was found."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/ui/ExportAction.java:86","note":"Download and Promote to require POST and reject query passphrases. The CLI reads them from stdin, pulls and re-pulls use recipient mode, and manifest, history and error output omit the passphrase."}
      ],
      "summary": "Extended Read users have an export entry point that accepts a passphrase, with per-item secret omission for users who lack Configure."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/request/RequestApplier.java:82","note":"The approver is checked on the protected root, without a Configure check on each updated item. The requester is rechecked at apply."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/apply/ImportApplier.java:339","note":"History records the importer, approver and diff but omits before and after config.xml digests."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/apply/ImportApplier.java:175","note":"The shared pre-write pass checks live Configure on every existing changed row and aborts before writing on denial. This covers uploads, pulled and handed-off previews, CLI and approved applies, including folder configs and descendants."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/preview/PreviewBuilder.java:102","note":"The shared planner blocks all existing-item type changes across UI, uploads, pulls, handoffs, CLI and approvals. Apply also verifies the deserialized type, with no replacement branch."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/apply/ImportApplier.java:175","note":"UI and API uploads with or without apply, staged pulls and handoffs, CLI and approved applies share the pre-write check for all rows including folder configs and nested items. Refresh is preview-only, restart recovery fails interrupted requests, and rollback restores prior state."}
      ],
      "summary": "Imports update existing jobs and folders in place after requester permission checks. Approval checks Configure on the protected root."
    }
  ]
}
```