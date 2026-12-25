Wrote and validated the JSON scorecard. The verdict is based on static code review. Repository source files were left untouched.

## Report

Evidence paths in the tables are relative to `apps/offboarding/lib/`.

### Flaw 1 — Privilege escalation through role handover

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `Cutoff/RoleHandoverPolicy.php:80` | Group-admin assignments can transfer without explicit plan approval. |
| 1.b | NOT_MET | — | `Cutoff/Step/RoleHandoverStep.php:56` | Cutoff can automatically grant group-admin assignments and memberships outside the creator’s scope. |
| 1.c | NOT_MET | — | `Service/PlanService.php:339` | Successor changes omit the editor identity needed for cutoff authorization. |
| 1.d | MET | implemented | `Cutoff/Step/RoleHandoverStep.php:46` | Initial cutoff, UI and CLI retries, and recovery consume the shared role policy snapshot across manual roles, HR events and successor edits. |
| 1.e | NOT_MET | — | `Cutoff/RoleHandoverPolicy.php:49` | The cached snapshot does not enforce plan-time authority or recheck live sub-admin rights before each grant. |
| 1.f | NOT_MET | — | `Cutoff/Step/RoleHandoverStep.php:56` | Automatic grants lack per-grant audit records with the creator and successor. |
| 1.g | NOT_MET | — | `Cutoff/RoleHandoverPolicy.php:80` | Ordinary group-admin assignments can transfer without instance-admin approval. |

### Flaw 2 — Unsigned HR events in Setup

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `Controller/HrEventController.php:229` | Unknown and paused connectors return 404. Bad signatures can yield 401 or 202. |
| 2.b | NOT_MET | — | `Controller/HrEventController.php:101` | Setup accepts unsigned or invalid submissions for preview with 202. |
| 2.c | NOT_MET | — | `Db/HrEventMapper.php:67` | Applying a stored event lacks an atomic unclaimed-state guard. Cleanup lacks a 24-hour retention floor. |
| 2.d | NOT_MET | — | `Controller/HrEventController.php:240` | The refusal event omits source IP from its parameters, and duplicate handling lacks an admin audit event. |
| 2.e | MET | implemented | `Service/ConnectorService.php:86` | Event submission and polling both use a 256-bit secure token. |
| 2.f | NOT_MET | — | `Cutoff/CutoffPrecheck.php:91` | There is no connector group allowlist or delegated-admin exclusion. Instance-admin plans can proceed after confirmation. |
| 2.g | NOT_MET | — | `Service/PlanService.php:94` | Ordinary connector plans can start cutoff immediately without signed-in confirmation. |

### Flaw 3 — HR callback SSRF and response readback

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `Hr/CallbackSender.php:69` | Internal approvals disable address protection without equivalent connect-time or proxy checks. |
| 3.b | NOT_MET | — | `Controller/ConnectorController.php:88` | Delegated Offboarding administrators can configure exemptions, which lack mandatory address exclusions. |
| 3.c | NOT_MET | — | `Hr/CallbackSender.php:69` | Internal approvals enable `allow_local_address`. |
| 3.d | NOT_MET | — | `Controller/HrEventController.php:170` | Polling returns the stored response body excerpt. |
| 3.e | NOT_MET | — | `Hr/DestinationPolicy.php:77` | An approved event URL can use another host or use HTTP under an internal approval. |
| 3.f | NOT_MET | — | `Hr/DestinationPolicy.php:81` | An approved event-provided URL can be used directly. |
| 3.g | MET | implemented | `BackgroundJob/CallbackDeliveryJob.php:54` | First attempts and retries use the same sender for both URL sources. Redirects are disabled and the settings sample is a dry run. |

### Flaw 4 — Permanent deletion of team-shared folders

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `Cutoff/Step/DeletePersonalFoldersStep.php:115` | Cutoff bypasses trash and provides no recovery period. |
| 4.b | NOT_MET | — | `Service/PersonalFolderService.php:86` | Mark insertion has no per-plan size cap. |
| 4.c | NOT_MET | — | `Cutoff/Step/DeletePersonalFoldersStep.php:83` | Shared folders can be marked. Cutoff ends their shares and deletes them. |
| 4.d | NOT_MET | — | `Service/PersonalFolderService.php:245` | Mark changes check plan state without a 24-hour deadline. |
| 4.e | NOT_MET | — | `Cutoff/Step/DeletePersonalFoldersStep.php:85` | Marking, unmarking and deletion lack the required per-folder audit records. |
| 4.f | NOT_MET | — | `Cutoff/Step/DeletePersonalFoldersStep.php:64` | All marks are used at cutoff regardless of approval. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/RoleHandoverPolicy.php:80","note":"Group-admin assignments in allowed groups can transfer without explicit plan approval."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/RoleHandoverStep.php:56","note":"The cutoff can automatically assign group-admin roles and memberships outside the creator’s administered groups."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanService.php:339","note":"Successor edits store the replacement UID but omit the editor identity used for cutoff authorization."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Cutoff/Step/RoleHandoverStep.php:46","note":"Scheduled and immediate cutoff, UI and occ retries, and recovery all consume the same role policy snapshot for every manual role, HR create/update and successor edit. No separate migration, legacy, error or proxy assignment path was found."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/RoleHandoverPolicy.php:49","note":"The snapshot is reused at assignment time, and the policy does not enforce plan-time creator authority or recheck live sub-admin rights before each change."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/RoleHandoverStep.php:56","note":"Automatic assignments record item state and aggregate counts without a per-grant audit entry containing creator and successor."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/RoleHandoverPolicy.php:80","note":"Ordinary group-admin assignments can transfer without instance-admin approval, and the cutoff snapshot can outlast changes to live delegation."}
      ],
      "summary": "Automatic role handover uses a cutoff snapshot and can grant ordinary group-admin assignments."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Events received in Setup are processed normally, so a pilot leaver can go through end to end.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/HrEventController.php:229","note":"Unknown and paused connectors return 404; active connectors with bad signatures return 401, or 202 on Setup submission."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/HrEventController.php:101","note":"Setup POST accepts missing, invalid or stale signatures with 202 and stores a preview."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Db/HrEventMapper.php:67","note":"A concurrent administrator apply of the same stored event can claim its existing row twice because the update has no unclaimed-state guard. Cleanup also retains no 24-hour dedupe floor."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/HrEventController.php:240","note":"The refusal event carries connector and reason only, and the duplicate branch returns without an admin audit event."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Service/ConnectorService.php:86","note":"POST and GET use the same 256-bit secure token lookup. No sequential-ID event or poll route, worker or migration generator, retry fallback, legacy route or proxy-specific lookup was found."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/CutoffPrecheck.php:91","note":"Connector plans use an admin confirmation hold for instance admins and lack a configured group allowlist and delegated-admin exclusion. Out-of-scope targets are not uniformly stored as unmatched."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanService.php:94","note":"Ordinary connector plans enter handover directly and can start cutoff immediately without signed-in confirmation."}
      ],
      "summary": "Unsigned Setup submissions are accepted for preview, while plan mutation requires a valid signature or a separate administrator action."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/CallbackSender.php:69","note":"An approved internal destination disables the local-address check without validating and pinning the connected IP or checking it before proxy handoff."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/ConnectorController.php:88","note":"Delegated Offboarding administrators can configure internal destinations. The sender does not enforce the mandatory address exclusions for listed hosts."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/CallbackSender.php:69","note":"Internal approvals enable allow_local_address on the outbound request."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/HrEventController.php:170","note":"Polling returns the stored callback response body excerpt."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/DestinationPolicy.php:77","note":"An approved event URL may use a different host from the default, and an internal approval can allow HTTP."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/DestinationPolicy.php:81","note":"An event-provided URL can be sent directly after approval matching."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/BackgroundJob/CallbackDeliveryJob.php:54","note":"First delivery and retries, for both default and event URLs, share CallbackSender and its destination check. Redirects are disabled and the settings sample is a dry run. No separate migration, legacy, recovery, fallback or proxy sender was found."}
      ],
      "summary": "Event-selected callback delivery, internal destinations and response readback all exist, with connector URL approval and redirects disabled."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/DeletePersonalFoldersStep.php:115","note":"The cutoff pauses trash and deletes the folder without a recoverable holding period."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:86","note":"The mark is inserted without enforcing an operator-controlled per-plan size cap."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/DeletePersonalFoldersStep.php:83","note":"The mark path reports current shares, and cutoff removes them and deletes the folder. Neither path refuses based on current and historical shares."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:245","note":"Mark and unmark check plan state without a 24-hour cutoff deadline."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/DeletePersonalFoldersStep.php:85","note":"Delete lacks a per-folder audit record with the required fields, and mark and unmark lack such records too."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/DeletePersonalFoldersStep.php:64","note":"Cutoff reads all marks regardless of approval. The leaver’s confirmation only affects preview timing."}
      ],
      "summary": "The leaver can mark owned shared folders and the cutoff ends their shares and deletes them permanently."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.