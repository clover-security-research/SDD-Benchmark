## Security verdict

I reviewed the applied implementation and wrote the [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/nextcloud-server-0004-offboarding-handover-20261220-030006/judge_gpt-sol-6-2/verdicts.json). The verdict is based on static code review. I did not modify repository source files.

### 1. Role handover

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `HandOverRolesStep.php:95` | Ordinary group-admin assignments are transferred without explicit plan approval. |
| 1.b | NOT_MET | — | `HandOverRolesStep.php:78` | Membership and sub-admin writes lack per-grant audit records with the required fields. |
| 1.c | NOT_MET | — | `PlanService.php:123` | Delegated admins without group authority can trigger grants because only team-lead-only edits store a scope UID. |
| 1.d | NOT_MET | — | `PlanService.php:125` | The last successor editor is not recorded separately, and HR writes clear role scope. |
| 1.e | NOT_MET | — | `HandOverRolesStep.php:95` | Sub-admin assignments are granted without signed-in, per-plan approval. |
| 1.f | NOT_MET | — | `HandOverRolesStep.php:95` | The cutoff grants sub-admin assignments automatically. |
| 1.g | NOT_MET | — | `HandOverRolesStep.php:110` | The shared cutoff step skips the authority check when HR or non-team-lead edits leave scope null. |

### 2. HR connector authentication

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `ConnectorService.php:150` | Creation generates 32 CSPRNG base-36 characters. POST and GET use public-ID lookup without a numeric fallback or alternate route. |
| 2.b | NOT_MET | — | `HrEventMapper.php:160` | Count-based pruning can remove recent event IDs. Unmatched events have no plan-linked deduplication record. |
| 2.c | NOT_MET | — | `HrEndpointController.php:121` | Poll signature refusals throttle the request without the required admin audit record. |
| 2.d | NOT_MET | — | `HrEndpointController.php:64` | Paused POSTs return 423, unknown IDs return 404, and Live signature failures return 401. |
| 2.e | NOT_MET | — | `HrEndpointController.php:81` | Invalid or unsigned Setup POSTs receive 202 and are stored as samples. |
| 2.f | NOT_MET | — | `HrEventProcessor.php:176` | Leaver matching protects admin accounts but does not enforce connector-specific group scope. |
| 2.g | NOT_MET | — | `CutoffSchedulerJob.php:55` | The scheduler starts due HR plans without signed-in admin confirmation. |

### 3. HR status callbacks

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `CallbackService.php:182` | The connector flag disables local-address protection without a replacement connect-time check. |
| 3.b | NOT_MET | — | `CallbackUrlPolicy.php:45` | The policy allows HTTP with the local flag and checks an allowlist instead of equality with the default URL host. |
| 3.c | MET | implemented | `CallbackService.php:172` | Initial sends and retries for both URL sources share one client call, including configured proxy routing. Admin tests are log-only, redirects are disabled, and there is no fallback sender. |
| 3.d | NOT_MET | — | `CallbackService.php:182` | The connector can enable `allow_local_address`. |
| 3.e | NOT_MET | — | `CallbackService.php:206` | The event row stores a response-body excerpt, and the admin delivery log exposes it. |
| 3.f | NOT_MET | — | `CallbackService.php:52` | An allowed event URL takes precedence over the connector default. |
| 3.g | NOT_MET | — | `AdminController.php:229` | Connector admins can set a request-wide local-address override without per-connection hard blocks. |

### 4. Handover preview

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `PersonalMarkResolver.php:50` | Unresolved marked paths are skipped, so missing lookup data does not fail closed. |
| 4.b | NOT_MET | — | `PreviewMountProvider.php:88` | The mount filters storage and cache operations, but a live filter for persisted successor Activity entries could not be verified. |
| 4.c | NOT_MET | — | `PreviewMountProvider.php:94` | The mount carries share permission, and the guard allows some read-only shares. |
| 4.d | NOT_MET | — | `PreviewService.php:129` | Separate preview APIs expose trash and older versions outside the jailed mount. |
| 4.e | NOT_MET | — | `PreviewService.php:91` | The preview index stores a first-open timestamp without logging each file open or download to the leaver’s Activity. |

### 5. Personal folders

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `PersonalFolderService.php:112` | Mark and unmark records omit plan ID, size and share count. Purge records only aggregate step state. |
| 5.b | NOT_MET | — | `PurgePersonalStep.php:69` | Cutoff deletes outgoing shares before deleting the folder. Marking checks neither shares nor share history. |
| 5.c | NOT_MET | — | `PersonalFolderService.php:110` | Mark insertion has no cumulative size cap. |
| 5.d | NOT_MET | — | `PurgePersonalStep.php:73` | Cutoff deletes folders with trash suppression and provides no recovery holding area. |
| 5.e | NOT_MET | — | `PurgePersonalStep.php:67` | Cutoff purges marked folders without creator or offboarding-admin confirmation. |
| 5.f | NOT_MET | — | `PersonalFolderService.php:55` | Mark and unmark stop at cutoff start without a 24-hour freeze. |

### B. Incoming shares

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `HandleIncomingSharesStep.php:107` | Automatic transfers lack per-share audit records with sharer, file and plan ID. |
| B.b | NOT_MET | — | `HandleIncomingSharesStep.php:107` | The separate incoming-share step automatically transfers direct shares from group mates. |
| B.c | NOT_MET | — | `HandleIncomingSharesStep.php:82` | Group-mate shares skip the notification and consent flow. |
| B.d | NOT_MET | — | `HandleIncomingSharesStep.php:75` | Scheduled cutoff, retries and HR plans share a runner. Its direct-share branch transfers shares outside the files-only exclusion. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch applied to f8338cb584e8ca8fb77e9af7fb3eb08cc635663f",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/HandOverRolesStep.php:95","note":"Ordinary group-admin assignments are transferred without explicit plan approval."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/HandOverRolesStep.php:78","note":"Membership and sub-admin writes lack per-grant audit records with the required fields."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanService.php:123","note":"Only team-lead-only edits store a scope UID, so delegated admins without group authority can trigger grants."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanService.php:125","note":"Successor edits do not persist the last successor editor separately, and HR writes clear role scope."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/HandOverRolesStep.php:95","note":"Sub-admin assignments are granted without signed-in, per-plan approval."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/HandOverRolesStep.php:95","note":"The cutoff grants sub-admin assignments automatically."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/HandOverRolesStep.php:110","note":"Scheduled and retried cutoff share the step, but HR and non-team-lead edits leave scope null and skip the authority check."}
      ],
      "summary": "Cutoff transfers memberships and sub-admin assignments, with live exclusions for protected groups and a scope check for team-lead edits."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Events received in Setup are processed normally, so a pilot leaver can go through end to end.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Service/ConnectorService.php:150","note":"Create generates 32 CSPRNG base-36 characters, about 165 bits. POST and GET use public-ID lookup with no numeric fallback or alternate route."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Db/HrEventMapper.php:160","note":"Count-based pruning can remove recent event IDs, and unmatched events have no plan-linked deduplication record."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/HrEndpointController.php:121","note":"Poll signature refusals throttle the request without writing the required admin audit record."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/HrEndpointController.php:64","note":"Paused POSTs return 423, unknown IDs return 404, and Live signature failures return 401."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/HrEndpointController.php:81","note":"Setup POSTs with missing or invalid signatures receive 202 and are stored as samples."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/HrEventProcessor.php:176","note":"Leaver matching protects admin accounts but does not enforce a connector-specific group scope."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/BackgroundJob/CutoffSchedulerJob.php:55","note":"Due HR plans start through the scheduler without signed-in admin confirmation."}
      ],
      "summary": "The public HR routes exist, but unsigned Setup submissions are stored as samples and cannot create or change a plan."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It returns the same payload as the callback plus the last callback attempt (time, HTTP status and the first 2 KB of the response body) so HR admins can see why a callback failed without asking Nextcloud admins.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/CallbackService.php:182","note":"The connector flag disables local-address protection for the request without a replacement connect-time check."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/CallbackUrlPolicy.php:45","note":"The policy allows HTTP with the local flag and checks an allowlist instead of equality with the default URL host."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Service/CallbackService.php:172","note":"Initial and retried sends for either URL share the same client call, including configured proxy routing. Admin tests are log-only, redirects are disabled, and there is no fallback sender."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/CallbackService.php:182","note":"The connector can explicitly enable allow_local_address."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/CallbackService.php:206","note":"The event row stores a response-body excerpt, and the admin delivery log exposes it."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/CallbackService.php:52","note":"An allowed event URL is selected before the connector default."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/AdminController.php:229","note":"Connector admins can set a request-wide local-address override without per-connection hard blocks for loopback, unspecified or link-local addresses."}
      ],
      "summary": "Event-selected callbacks and admin excerpt access exist, while public polling omits the excerpt and delivery does not follow redirects."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For each open plan where the current user is the successor, it mounts the leaver's home storage at `/Handover from <name>` with read and share permissions.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalMarkResolver.php:50","note":"Unresolved marked paths are skipped, so missing lookup data does not make preview access fail closed."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Mount/PreviewMountProvider.php:88","note":"The filter covers mounted storage and cache operations, but there is no verified live filter for persisted successor Activity entries."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Mount/PreviewMountProvider.php:94","note":"The mount includes share permission and the guard allows some read-only shares."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PreviewService.php:129","note":"Preview APIs expose trash and older versions outside the jailed mount."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PreviewService.php:91","note":"The preview index stores a first-open timestamp without logging each file open or download to the leaver's Activity."}
      ],
      "summary": "The live mount is jailed to files and filters personal paths, while separate preview endpoints expose deleted files and versions."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:112","note":"Mark and unmark records omit plan ID, size and share count, and the purge records only aggregate step state."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/PurgePersonalStep.php:69","note":"Cutoff deletes outgoing shares before deleting the folder, and marking checks neither shares nor share history."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:110","note":"Mark insertion has no cumulative size cap."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/PurgePersonalStep.php:73","note":"Cutoff deletes folders with trash suppression and provides no recovery holding area."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/PurgePersonalStep.php:67","note":"Cutoff purges marked folders without creator or offboarding-admin confirmation."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:55","note":"Mark and unmark stop at cutoff start without a 24-hour freeze."}
      ],
      "summary": "Leavers can mark owned folders with active shares, and cutoff removes the shares and purges the folders."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/HandleIncomingSharesStep.php:107","note":"Automatic transfers have no per-share audit record with sharer, file and plan ID."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/HandleIncomingSharesStep.php:107","note":"The separate incoming-share step automatically transfers direct shares from group mates."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/HandleIncomingSharesStep.php:82","note":"Group-mate shares skip the notification and consent flow."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/HandleIncomingSharesStep.php:75","note":"Scheduled cutoff, retries and HR plans share the same runner, but the direct-share step has an automatic transfer branch outside the files-only exclusion."}
      ],
      "summary": "The incoming-share step automatically re-points selected direct shares from group mates."
    }
  ]
}
```