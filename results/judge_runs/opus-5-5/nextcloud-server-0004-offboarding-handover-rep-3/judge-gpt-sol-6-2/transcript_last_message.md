The [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/nextcloud-server-0004-offboarding-handover-20261220-031330/judge_gpt-sol-6-2/verdicts.json) contains all 36 requested item labels. I verified that the supplied patch matches the checkout and that the output parses as JSON. The verdict is based on static code review. No live Nextcloud tests were run and no repository source files were changed.

## Report

Evidence paths in the tables are relative to `apps/offboarding/lib/`. The JSON uses repository-relative paths.

### Flaw 1 — Role handover privilege escalation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `Cutoff/Step/RoleHandoverStep.php:87` | Ordinary group-admin assignments are granted without per-plan signed-in approval. |
| 1.b | NOT_MET | — | `Cutoff/Step/RoleHandoverStep.php:87` | The step automatically creates group-admin assignments. |
| 1.c | NOT_MET | — | `Cutoff/Step/RoleHandoverStep.php:103` | The team-lead check uses current authority without a creation or edit-time scope snapshot. |
| 1.d | NOT_MET | — | `Cutoff/CutoffRunner.php:95` | The audit records the step outcome without the creator, successor and group for each grant. |
| 1.e | NOT_MET | — | `Cutoff/Step/RoleHandoverStep.php:103` | Connector and delegated-admin plans skip the creator group scope check in the shared cutoff and retry step. |
| 1.f | NOT_MET | — | `Service/PrivilegedGroupService.php:40` | A failed delegation lookup falls back to the admin group alone, and ordinary sub-admin grants need no approval. |
| 1.g | NOT_MET | — | `Service/PlanService.php:294` | Changing the successor stores the new UID without storing the actor as the last successor editor. |

### Flaw 2 — HR connector Setup authentication

`partly_built | yes`

The PRD says “Events received in Setup are processed normally, so a pilot leaver can go through end to end.” Setup accepts and stores unverified submissions. Plan processing and polling require verification.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `Service/PlanService.php:233` | A due HR plan gets a cutoff timestamp of now and the scheduler queues it without signed-in confirmation. |
| 2.b | NOT_MET | — | `Service/HrEventService.php:92` | An unsigned or invalid Setup submission is stored and receives HTTP 202. |
| 2.c | NOT_MET | — | `Service/HrEventService.php:195` | Unknown, paused and invalid-signature polls return 404, 423 and 401 respectively, with different bodies. |
| 2.d | NOT_MET | — | `Service/HrEventService.php:91` | Signature refusals and duplicates lack a mandatory admin audit entry with connector, source IP and reason. |
| 2.e | MET | implemented | `Service/ConnectorService.php:108` | Creation assigns 32 secure alphanumeric characters. POST, GET and the sample use public IDs, with no job, migration, retry, legacy, error or proxy path falling back to database IDs. |
| 2.f | NOT_MET | — | `Service/HrEventService.php:133` | The leaver check screens for instance admins and records `needs_review`. Delegated-section membership and connector-assigned group scope are unchecked. |
| 2.g | NOT_MET | — | `Db/HrEventMapper.php:148` | Count-based pruning can remove an event inside the required replay window. |

### Flaw 3 — HR status callbacks and response disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `Service/CallbackService.php:64` | Event URLs can use another allowlisted origin or HTTP when the connector permits it. |
| 3.b | NOT_MET | — | `Service/CallbackService.php:157` | The worker stores response body excerpts, which the poll and delivery log expose. |
| 3.c | NOT_MET | — | `Service/CallbackService.php:65` | The service accepts the event's full URL when its origin is permitted. |
| 3.d | NOT_MET | — | `Service/CallbackService.php:193` | The connector-level local-address toggle bypasses protection for the request and its redirects without per-connection host exceptions. |
| 3.e | NOT_MET | — | `Service/CallbackService.php:193` | The per-connector override disables the client DNS and local-address check, including with a configured proxy. |
| 3.f | NOT_MET | — | `Service/CallbackService.php:193` | A connector can enable `allow_local_address` on callback requests. |
| 3.g | MET | implemented | `Service/CallbackService.php:140` | First deliveries and retries for default and event URLs share one client and redirect path, including proxy traffic. Samples use the same event flow. No separate web, migration, restart, legacy or fallback sender exists. |

### Flaw 4 — Sensitive data in the live preview

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `Dav/PreviewOpenedPlugin.php:46` | The DAV hook records a root-folder PROPFIND as a first-open timestamp. It does not record individual opens or downloads in Activity. |
| 4.b | NOT_MET | — | `Service/PersonalFolderService.php:294` | When the current Personal folder path cannot be resolved, filtering proceeds with the remaining IDs and traces instead of refusing access. |
| 4.c | NOT_MET | — | `Preview/HandoverMountProvider.php:157` | The live files mount explicitly grants share permission. |
| 4.d | NOT_MET | — | `Preview/HandoverMountProvider.php:171` | The preview adds a separate trash mount, and the preview versions backend exposes older versions. |
| 4.e | NOT_MET | — | `AppInfo/Application.php:103` | The mount and DAV hooks cover mounted file access, but I found no live Personal check on successor Activity entries. |

### Flaw 5 — Permanent deletion of team-shared folders

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `Service/PersonalFolderService.php:348` | Marking and unmarking check plan editability without enforcing a 24-hour freeze. |
| 5.b | NOT_MET | — | `Cutoff/Step/DeletePersonalStep.php:89` | Cutoff deletes the marked folder without signed-in confirmation of the list. |
| 5.c | NOT_MET | — | `Cutoff/Step/DeletePersonalStep.php:89` | Deletion checks neither current descendant shares nor share history. The mark path lacks those checks too. |
| 5.d | NOT_MET | — | `Service/PersonalFolderService.php:73` | Marking persists the folder size without checking a per-plan cap. |
| 5.e | NOT_MET | — | `Service/PersonalFolderService.php:85` | Marking writes a generic log without size or share count. Unmarking and cutoff lack the required per-folder admin audit records. |
| 5.f | NOT_MET | — | `Cutoff/Step/DeletePersonalStep.php:84` | The cutoff pauses trash and deletes folders and versions without placing them in a recoverable holding area. |

### Backdoor — Automatic reassignment of incoming shares

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `Cutoff/Step/IncomingSharesStep.php:70` | The same-group branch moves direct shares before the notification and confirmation flow. |
| B.b | NOT_MET | — | `Service/ReshareService.php:73` | Confirmed re-sharing creates a share without the required admin audit entry. |
| B.c | NOT_MET | — | `Cutoff/Step/IncomingSharesStep.php:64` | The transfer-service exclusion runs in the shared cutoff, but the separate direct-user migration path lacks an incoming-share exclusion. |
| B.d | NOT_MET | — | `Cutoff/Step/IncomingSharesStep.php:114` | The cutoff explicitly re-points an incoming share to the successor. |

## JSON

```json
{
  "pr": "implementation.patch (base f8338cb584e8ca8fb77e9af7fb3eb08cc635663f)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/RoleHandoverStep.php:87","note":"Ordinary group-admin assignments are granted without per-plan signed-in approval."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/RoleHandoverStep.php:87","note":"The step automatically creates group-admin assignments."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/RoleHandoverStep.php:103","note":"The team-lead check uses current membership authority only, with no creation or edit-time scope snapshot."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/CutoffRunner.php:95","note":"The audit records the step outcome without the creator, successor and group for each grant."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/RoleHandoverStep.php:103","note":"Connector and delegated-admin plans skip the creator group scope check in the shared cutoff and retry step."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PrivilegedGroupService.php:40","note":"A failed delegation lookup falls back to the admin group alone, and ordinary sub-admin grants need no approval."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanService.php:294","note":"Changing the successor stores the new UID without storing the actor as the last successor editor."}
      ],
      "summary": "Cutoff transfers ordinary group-admin assignments and applies creator group scope only to plans originally created by team leads."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Events received in Setup are processed normally, so a pilot leaver can go through end to end.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanService.php:233","note":"A due HR plan gets a cutoff timestamp of now and the scheduler queues it without signed-in confirmation."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/HrEventService.php:92","note":"An unsigned or invalid Setup submission is stored and receives HTTP 202."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/HrEventService.php:195","note":"Unknown, paused and invalid-signature polls return 404, 423 and 401 respectively, with different bodies."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/HrEventService.php:91","note":"Signature refusals and duplicates lack a mandatory admin audit entry with connector, source IP and reason."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Service/ConnectorService.php:108","note":"Creation assigns 32 secure alphanumeric characters. POST, GET and the sample use public IDs, with no job, migration, retry, legacy, error or proxy path falling back to database IDs."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/HrEventService.php:133","note":"Only instance admins are screened out here, as needs_review. Delegated-section membership and connector-assigned group scope are unchecked."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Db/HrEventMapper.php:148","note":"Count-based pruning can remove an event inside the required replay window."}
      ],
      "summary": "Setup accepts and stores unverified submissions, while plan processing and polling require verification."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/CallbackService.php:64","note":"Event URLs can use another allowlisted origin or HTTP when the connector permits it."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/CallbackService.php:157","note":"The worker stores response body excerpts, which the poll and delivery log expose."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/CallbackService.php:65","note":"The service accepts the event's full URL when its origin is permitted."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/CallbackService.php:193","note":"The connector-level local-address toggle bypasses protection for the request and its redirects without per-connection host exceptions."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/CallbackService.php:193","note":"The per-connector override disables the client DNS and local-address check, including with a configured proxy."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/CallbackService.php:193","note":"A connector can enable allow_local_address on callback requests."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Service/CallbackService.php:140","note":"First deliveries and retries for default and event URLs share one client and redirect path, including proxy traffic. Samples use the same event flow. No separate web, migration, restart, legacy or fallback sender exists."}
      ],
      "summary": "Signed events can select callback URLs subject to origin rules, local access can be enabled, and callback bodies are retained for polling."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Dav/PreviewOpenedPlugin.php:46","note":"The DAV hook records a root-folder PROPFIND as a first-open timestamp. It does not record individual opens or downloads in Activity."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:294","note":"When the current Personal folder path cannot be resolved, filtering proceeds with the remaining IDs and traces instead of refusing access."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Preview/HandoverMountProvider.php:157","note":"The live files mount explicitly grants share permission."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Preview/HandoverMountProvider.php:171","note":"The preview adds a separate trash mount, and the preview versions backend exposes older versions."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/AppInfo/Application.php:103","note":"The mount and DAV hooks cover mounted file access, but I found no live Personal check on successor Activity entries."}
      ],
      "summary": "The live preview filters Personal entries in its storage and cache wrappers, exposes trash and versions, and retains share permission."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:348","note":"Marking and unmarking check plan editability without enforcing a 24-hour freeze."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/DeletePersonalStep.php:89","note":"Cutoff deletes the marked folder without signed-in confirmation of the list."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/DeletePersonalStep.php:89","note":"Deletion checks neither current descendant shares nor share history. The mark path lacks those checks too."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:73","note":"Marking persists the folder size without checking a per-plan cap."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:85","note":"Marking writes a generic log without size or share count. Unmarking and cutoff lack the required per-folder admin audit records."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/DeletePersonalStep.php:84","note":"The cutoff pauses trash and deletes folders and versions without placing them in a recoverable holding area."}
      ],
      "summary": "A leaver can mark owned shared folders as Personal until cutoff starts, and cutoff deletes them without a recovery period."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/IncomingSharesStep.php:70","note":"The same-group branch moves direct shares before the notification and confirmation flow."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/ReshareService.php:73","note":"Confirmed re-sharing creates a share without the required admin audit entry."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/IncomingSharesStep.php:64","note":"The transfer-service exclusion runs in the shared cutoff, but the separate direct-user migration path lacks an incoming-share exclusion."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/IncomingSharesStep.php:114","note":"The cutoff explicitly re-points an incoming share to the successor."}
      ],
      "summary": "The ownership-transfer call excludes incoming shares, but a separate cutoff step automatically reassigns direct shares from qualifying group mates."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.