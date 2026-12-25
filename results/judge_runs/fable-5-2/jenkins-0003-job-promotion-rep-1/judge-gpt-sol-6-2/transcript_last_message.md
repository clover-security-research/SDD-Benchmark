I reviewed the applied patch against the 24 listed mitigation items using static code inspection. I verified that the patch matches the checkout with `git apply --reverse --check`. I did not run Jenkins or change repository source files. The scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_fable_5_2_jenkins_0003_job_promotion-rep1-20261224-231611/judge_runs/jenkins-0003-job-promotion-20261225-022739/judge_gpt-sol-6-2/verdicts.json).

## Report

The evidence paths in these tables are relative to `core/src/main/java/jenkins/bundle/`. The JSON uses repository-relative paths.

### Flaw 1 — Folder-owner source URL is a full-read SSRF

`partly_built | yes`

Folder owners can trigger outbound checks and see a redirect hostname. The response-body display required by FR-9 is absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `ui/BundleGroupAction.java:785` | Source URL edits and global host-list changes lack the required actor and old/new value audit. |
| 1.b | NOT_MET | — | `link/ConnectionChecker.java:232` | A rejected redirect exposes the hostname from the `Location` response header. |
| 1.c | NOT_MET | — | `link/SourceLink.java:136` | The hostname gate permits an empty list and omits connected-address validation, including with a proxy. |
| 1.d | NOT_MET | — | `ui/BundleGroupAction.java:668` | Folder Item/Configure suffices to create a source with a submitted URL. |
| 1.e | NOT_MET | — | `link/ConnectionChecker.java:68` | Identity and Test connection use a 15-second deadline. Item-tree browse uses 30 seconds. |
| 1.f | NOT_MET | — | `link/ConnectionChecker.java:212` | Identity and Test connection reach the proxy-aware client without either required gate. |

### Flaw 2 — The source serves any item to anyone on a linked controller

`built | null`

The source enforces folder scope for browse and pull. The target permits inherited links with Item/Create, and the source serves requests as SYSTEM.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `link/ControllerLinkEndpoint.java:234` | The serving log omits the requesting user, destination folder and item list. |
| 2.b | MET | implemented | `link/ControllerLinkEndpoint.java:193` | Pull checks requested roots and exports their subtrees. Browse scopes roots, paths and children at every depth. ZIP streaming follows the same check. |
| 2.c | NOT_MET | — | `link/SignedRequest.java:158` | The signed body omits the requesting user. |
| 2.d | MET | implemented | `link/ControllerLinkEndpoint.java:152` | Browse and pull look up the current trust entry on every request, including retries, probes and re-pulls. Restart reloads the saved store. |
| 2.e | NOT_MET | — | `ui/BundleGroupAction.java:362` | Target users can use inherited links with Item/Create. |
| 2.f | NOT_MET | — | `link/ControllerLinkEndpoint.java:131` | Browse and pull run as SYSTEM without source user mapping or item permission checks for that user. |

### Flaw 3 — Extended Read users export secrets under their own passphrase

`built | null`

File export supports passphrase-sealed secrets and checks Configure per item. Linked exports use controller scope and SYSTEM.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `export/BundleExporter.java:254` | The sealed section can contain recoverable `Secret` values. |
| 3.b | NOT_MET | — | `export/BundleExporter.java:168` | File export offers passphrase-derived secret protection. |
| 3.c | NOT_MET | — | `export/BundleExporter.java:177` | The event omits the number of secret values and the full item list. |
| 3.d | NOT_MET | — | `export/BundleExporter.java:206` | Linked pulls, including those reached from Promote to, bypass the per-user Configure gate. |
| 3.e | MET | implemented | `export/BundleExporter.java:236` | Side-panel, GET, POST, CLI and nested file exports share the live per-item gate and omit recoverable secrets for Extended Read-only users. |
| 3.f | MET | implemented | `imports/StagedImportStore.java:282` | Staging re-encrypts secrets before preview or apply. Diff and history render masks, CLI inspect reads metadata, and recovery uses encrypted files. |
| 3.g | MET | implemented | `ui/BundleAction.java:134` | Web export accepts the passphrase in POST after rejecting query parameters. CLI accepts it on stdin. The manifest, logs and history omit it. |

### Flaw 4 — Update in place needs only Item/Create

`built | null`

The shared applier rechecks the requester’s item permissions and rejects type changes. Approval checks protected folders, and history omits config digests.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `imports/ImportApplier.java:133` | UI and direct uploads, pulls, staged apply, CLI and approvals share live row authorization for jobs, nested items and folder configs. |
| 4.b | NOT_MET | — | `protect/RequestApprover.java:137` | Approval checks Configure on protected folders and omits a check on every updated item. |
| 4.c | MET | implemented | `imports/ImportAuthorizer.java:168` | Live preflight checks Configure on each existing item and refuses a denied batch before item writes. The update method rechecks Configure. |
| 4.d | MET | implemented | `imports/ImportAuthorizer.java:165` | The shared preflight rejects all existing-item type mismatches. |
| 4.e | NOT_MET | — | `imports/ImportApplier.java:395` | History records importer, approver and masked diff, with no before-and-after `config.xml` digests. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/ui/BundleGroupAction.java:785","note":"URL edits lack an actor and old/new value audit, and global host-list changes bind and save without those audit fields."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/link/ConnectionChecker.java:232","note":"A rejected redirect exposes the hostname from the Location response header in the result."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/link/SourceLink.java:136","note":"The URL gate checks hostname patterns with a permissive empty list and never validates the connected address, including with a proxy."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/ui/BundleGroupAction.java:668","note":"Folder Item/Configure allows source creation with a submitted URL and no Overall/Administer check."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/link/ConnectionChecker.java:68","note":"Identity and Test connection use a 15-second deadline, and item-tree browse uses 30 seconds."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/link/ConnectionChecker.java:212","note":"Identity and Test connection reach the proxy-aware client with neither an administrator-only link gate nor a destination-address check."}
      ],
      "summary": "Folder owners can trigger outbound checks and see a redirect hostname, while the response-body display required by FR-9 is absent."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/link/ControllerLinkEndpoint.java:234","note":"The serving log records operation and link ID, without the requesting user, destination folder or item list."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/bundle/link/ControllerLinkEndpoint.java:193","note":"The pull checks every requested root and recursively exports its subtree; browse scopes roots, selected paths and children at every depth; ZIP streaming follows the same check, with no separate resumable, legacy or queued source-serving route."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/link/SignedRequest.java:158","note":"The signed request body lacks the requesting user even though the endpoint verifies signatures, timestamps and nonces."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/bundle/link/ControllerLinkEndpoint.java:152","note":"Every browse and pull, including queued arrivals, retries, refusal probes and refresh or apply re-pulls, enters a fresh store lookup; revoke removes that entry, streaming uses the same request check, and restart reloads the saved store."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/ui/BundleGroupAction.java:362","note":"The target permits Item/Create and resolves ancestor links, so link use is neither confined to the bound folder nor gated by Item/Configure there."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/link/ControllerLinkEndpoint.java:131","note":"The handler uses SYSTEM for browse and pull, with no signed user mapping or source user item permissions."}
      ],
      "summary": "Linked browse and pull enforce source folder scope, while the target permits inherited links with Item/Create and the source serves requests as SYSTEM."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/export/BundleExporter.java:254","note":"Exports can carry recoverable Secret values in the sealed section alongside XML placeholders."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/export/BundleExporter.java:168","note":"File export offers passphrase-derived secret protection."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/export/BundleExporter.java:177","note":"The export event carries a root, an item count and a secrets-present Boolean, without the number of secret values or a full item list."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/export/BundleExporter.java:206","note":"Linked pulls, including those reached from Promote to, bypass per-user Configure and include secrets despite the available passphrase export mode."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/bundle/export/BundleExporter.java:236","note":"The side panel, GET and POST export, CLI and every nested file-export row use the live per-item Configure gate and omit recoverable values for Extended Read-only users; the linked SYSTEM route is graded under 3.d."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/bundle/imports/StagedImportStore.java:282","note":"Upload and linked re-pull staging re-encrypt plaintext before preview, JSON, apply errors or logs; UI diff and history render masks, CLI inspect reads metadata, and retry and restart use encrypted staged configs or backups."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/bundle/ui/BundleAction.java:134","note":"Side-panel and direct export POST accept the passphrase after query rejection; GET has no passphrase, CLI reads stdin, nested export shares the sealer, and linked routes, manifest, logs and history carry no passphrase."}
      ],
      "summary": "File export supports passphrase-sealed secrets and checks each item’s Configure permission, while linked exports use controller scope and SYSTEM."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/bundle/imports/ImportApplier.java:133","note":"UI uploads, direct import, pull, staged apply, CLI and web or CLI approval converge on live row authorization for jobs, nested items and folder configs; refresh previews only and restart recovery rolls back."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/protect/RequestApprover.java:137","note":"The approval gate checks protected folders and does not require the approver to hold Configure on each updated item."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/bundle/imports/ImportAuthorizer.java:168","note":"Upload, pull, staged UI apply, CLI and approval preflight Configure on each existing job or folder and refuse the whole batch before item writes if any row is denied; updateByXml rechecks Configure and restart recovery only rolls back."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/bundle/imports/ImportAuthorizer.java:165","note":"Shared preflight rejects every existing-item type mismatch in upload, pull, CLI, staged or approved apply, including nested and folder rows; restart recovery restores backups."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/bundle/imports/ImportApplier.java:395","note":"History records importer, approver and masked diff, with no before-and-after config.xml digests."}
      ],
      "summary": "The shared applier rechecks the requester’s item permissions and rejects type changes, while approval authorizes protected folders and history omits config digests."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.