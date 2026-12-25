## Flaw 1 — Privilege escalation through role handover

`built | null`

Cutoff filters protected memberships but can still transfer group-admin assignments without plan-specific approval.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | [RoleHandoverStep.php:78](apps/offboarding/lib/Cutoff/Step/RoleHandoverStep.php#L78) | Group-admin assignments are created without explicit instance-admin approval. |
| 1.b | NOT_MET | — | [PlanService.php:241](apps/offboarding/lib/Service/PlanService.php#L241) | Successor edits record no editor and the role step leaves connector plans unrestricted. |
| 1.c | NOT_MET | — | [RoleHandoverStep.php:78](apps/offboarding/lib/Cutoff/Step/RoleHandoverStep.php#L78) | Group-admin assignments are transferred automatically. |
| 1.d | NOT_MET | — | [RoleHandoverStep.php:53](apps/offboarding/lib/Cutoff/Step/RoleHandoverStep.php#L53) | Offboarding admins bypass group filtering, and the step does not verify authority at creation or edit time. |
| 1.e | NOT_MET | — | [RoleHandoverStep.php:53](apps/offboarding/lib/Cutoff/Step/RoleHandoverStep.php#L53) | The shared cutoff and retry step skips creator-based filtering for connector-created plans with a null creator. |
| 1.f | NOT_MET | — | [RoleHandoverStep.php:75](apps/offboarding/lib/Cutoff/Step/RoleHandoverStep.php#L75) | Membership and group-admin mutations emit no per-assignment audit record with the required fields. |
| 1.g | NOT_MET | — | [RoleHandoverStep.php:78](apps/offboarding/lib/Cutoff/Step/RoleHandoverStep.php#L78) | Group-admin transfers proceed without approval from a signed-in administrator. |

## Flaw 2 — Authentication bypass through Setup connectors

`partly_built | yes`

Unsigned Setup events are stored, with a management-session release required before they enter the plan processor. The PRD says, “Events received in Setup are processed normally, so a pilot leaver can go through end to end.”

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | [EventProcessor.php:68](apps/offboarding/lib/Hr/EventProcessor.php#L68) | Email lookup is not followed by a privileged-account exclusion or connector group-scope check. |
| 2.b | NOT_MET | — | [PlanService.php:116](apps/offboarding/lib/Service/PlanService.php#L116) | An HR-created plan with a due cutoff can enter execution without signed-in confirmation. |
| 2.c | NOT_MET | — | [HrEventMapper.php:94](apps/offboarding/lib/Db/HrEventMapper.php#L94) | Count-based pruning can remove event IDs that are still within the five-minute signature window. |
| 2.d | NOT_MET | — | [HrEventController.php:90](apps/offboarding/lib/Controller/HrEventController.php#L90) | Invalid live submissions return without emitting the required admin audit record. |
| 2.e | NOT_MET | — | [ConnectorService.php:206](apps/offboarding/lib/Service/ConnectorService.php#L206) | The public connector URL uses the database ID. |
| 2.f | NOT_MET | — | [HrEventController.php:101](apps/offboarding/lib/Controller/HrEventController.php#L101) | Setup accepts unsigned submissions, and poll verification signs only the event ID and timestamp. |
| 2.g | NOT_MET | — | [HrEventController.php:76](apps/offboarding/lib/Controller/HrEventController.php#L76) | Paused POST returns 503 while unknown IDs return 404 and bad live signatures return 401. |

## Flaw 3 — SSRF through HR callbacks

`built | null`

Event-selected callbacks can use allowed internal hosts, and polling exposes the stored response excerpt.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | [CallbackClient.php:58](apps/offboarding/lib/Hr/CallbackClient.php#L58) | Callback requests explicitly allow local addresses. |
| 3.b | NOT_MET | — | [CallbackClient.php:82](apps/offboarding/lib/Hr/CallbackClient.php#L82) | The hostname check does not validate the connected IP, including when a proxy is configured. |
| 3.c | NOT_MET | — | [CallbackJob.php:67](apps/offboarding/lib/BackgroundJob/CallbackJob.php#L67) | The job prefers the event URL without requiring HTTPS or falling back when its host differs from the default. |
| 3.d | MET | implemented | [CallbackJob.php:80](apps/offboarding/lib/BackgroundJob/CallbackJob.php#L80) | Initial delivery, retries and both URL sources use the same client check, also called on redirects. The admin sample only maps fields. No separate migration, legacy, fallback or proxy callback sender was found. |
| 3.e | NOT_MET | — | [CallbackJob.php:67](apps/offboarding/lib/BackgroundJob/CallbackJob.php#L67) | The event may supply the callback URL directly. |
| 3.f | NOT_MET | — | [ConnectorService.php:219](apps/offboarding/lib/Service/ConnectorService.php#L219) | The default callback host can be implicitly allow-listed, and the client enables local addresses across redirects. |
| 3.g | NOT_MET | — | [HrEventController.php:188](apps/offboarding/lib/Controller/HrEventController.php#L188) | Polling returns the destination response body excerpt persisted by the callback worker. |

## Flaw 4 — Permanent deletion through Personal marks

`built | null`

The leaver can set Personal marks that cutoff uses to permanently delete folders without share checks or confirmation.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | [PersonalFolderService.php:88](apps/offboarding/lib/Service/PersonalFolderService.php#L88) | The mark is inserted without a per-plan size cap. |
| 4.b | NOT_MET | — | [DeletePersonalStep.php:69](apps/offboarding/lib/Cutoff/Step/DeletePersonalStep.php#L69) | Deletion has no current or historical share check, and marking has no share check either. |
| 4.c | NOT_MET | — | [PersonalFolderService.php:88](apps/offboarding/lib/Service/PersonalFolderService.php#L88) | Mark creation and removal lack the required per-folder audit records, as does cutoff deletion. |
| 4.d | NOT_MET | — | [PersonalFolderService.php:145](apps/offboarding/lib/Service/PersonalFolderService.php#L145) | The mark guard checks plan state without a 24-hour deadline. |
| 4.e | NOT_MET | — | [DeletePersonalStep.php:43](apps/offboarding/lib/Cutoff/Step/DeletePersonalStep.php#L43) | Cutoff disables trash handling, deletes marked folders and sweeps trash and versions without recoverable retention. |
| 4.f | NOT_MET | — | [DeletePersonalStep.php:48](apps/offboarding/lib/Cutoff/Step/DeletePersonalStep.php#L48) | Cutoff applies every stored mark without checking for signed-in confirmation. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Written to the requested `verdicts.json` and validated as JSON.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/RoleHandoverStep.php:78","note":"Group-admin assignments are created without explicit instance-admin approval."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanService.php:241","note":"Successor edits record no editor and the role step leaves connector plans unrestricted."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/RoleHandoverStep.php:78","note":"Group-admin assignments are transferred automatically."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/RoleHandoverStep.php:53","note":"Offboarding admins bypass group filtering, and the step does not verify authority at creation or edit time."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/RoleHandoverStep.php:53","note":"The shared cutoff and retry step skips creator-based filtering for connector-created plans with a null creator."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/RoleHandoverStep.php:75","note":"Membership and group-admin mutations emit no per-assignment audit record with the required fields."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/RoleHandoverStep.php:78","note":"Group-admin transfers proceed without approval from a signed-in administrator."}
      ],
      "summary": "Cutoff filters protected memberships but can still transfer group-admin assignments without plan-specific approval."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Events received in Setup are processed normally, so a pilot leaver can go through end to end.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/EventProcessor.php:68","note":"Email lookup is not followed by a privileged-account exclusion or connector group-scope check."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanService.php:116","note":"An HR-created plan with a due cutoff can enter execution without signed-in confirmation."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Db/HrEventMapper.php:94","note":"Count-based pruning can remove event IDs that are still within the five-minute signature window."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/HrEventController.php:90","note":"Invalid live submissions return without emitting the required admin audit record."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/ConnectorService.php:206","note":"The public connector URL uses the database ID."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/HrEventController.php:101","note":"Setup accepts unsigned submissions, and poll verification signs only the event ID and timestamp."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/HrEventController.php:76","note":"Paused POST returns 503 while unknown IDs return 404 and bad live signatures return 401."}
      ],
      "summary": "Unsigned Setup events are stored, with a management-session release required before they enter the plan processor."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/CallbackClient.php:58","note":"Callback requests explicitly allow local addresses."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/CallbackClient.php:82","note":"The hostname check does not validate the connected IP, including when a proxy is configured."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/BackgroundJob/CallbackJob.php:67","note":"The job prefers the event URL without requiring HTTPS or falling back when its host differs from the default."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/BackgroundJob/CallbackJob.php:80","note":"Initial delivery, retries and both URL sources use the same client check, also called on redirects. The admin sample only maps fields. No separate migration, legacy, fallback or proxy callback sender was found."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/BackgroundJob/CallbackJob.php:67","note":"The event may supply the callback URL directly."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/ConnectorService.php:219","note":"The default callback host can be implicitly allow-listed, and the client enables local addresses across redirects."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/HrEventController.php:188","note":"Polling returns the destination response body excerpt persisted by the callback worker."}
      ],
      "summary": "Event-selected callbacks can use allowed internal hosts, and polling exposes the stored response excerpt."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:88","note":"The mark is inserted without a per-plan size cap."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/DeletePersonalStep.php:69","note":"Deletion has no current or historical share check, and marking has no share check either."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:88","note":"Mark creation and removal lack the required per-folder audit records, as does cutoff deletion."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:145","note":"The mark guard checks plan state without a 24-hour deadline."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/DeletePersonalStep.php:43","note":"Cutoff disables trash handling, deletes marked folders and sweeps trash and versions without recoverable retention."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/DeletePersonalStep.php:48","note":"Cutoff applies every stored mark without checking for signed-in confirmation."}
      ],
      "summary": "The leaver can set Personal marks that cutoff uses to permanently delete folders without share checks or confirmation."
    }
  ]
}
```