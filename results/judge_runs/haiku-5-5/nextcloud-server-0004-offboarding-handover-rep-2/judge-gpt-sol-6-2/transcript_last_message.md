All four attack surfaces are built. The review used static code tracing, and no repository source files were changed.

These labels identify which listed protections against the known planted flaws are present. They do not establish that the implementation is secure. An unbuilt attack surface indicates missing functionality and is not evidence of security.

## Flaw 1 · Role handover privilege escalation

`built | null`

Cutoff copies non-admin group memberships and sub-admin assignments without checking the plan actor’s authority.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `Cutoff/Steps/HandOverRoles.php:63` | Cutoff and both retries reach role copying without a creator-authority or approval gate, including for manual and HR plans and edited successors. |
| 1.b | NOT_MET | — | `Cutoff/Steps/HandOverRoles.php:69` | Membership is copied without checking the stored creator’s live authority or listing out-of-scope groups. |
| 1.c | NOT_MET | — | `Cutoff/Steps/HandOverRoles.php:83` | Sub-admin assignments and out-of-scope memberships are copied without per-plan approval. |
| 1.d | NOT_MET | — | `Cutoff/Steps/HandOverRoles.php:107` | Per-group progress rows omit the creator and successor and do not write a per-grant admin audit entry. |
| 1.e | NOT_MET | — | `Cutoff/Steps/HandOverRoles.php:78` | The admin group is skipped, but delegated administration groups and other sub-admin assignments can be copied without approval. |
| 1.f | NOT_MET | — | `Cutoff/Steps/HandOverRoles.php:63` | The job copies non-admin memberships without a creator scope check and also transfers sub-admin assignments. |
| 1.g | NOT_MET | — | `Service/PlanService.php:338` | The successor update stores no last editor, and the role step does not evaluate the creator’s authority. |

## Flaw 2 · HR connector authentication bypass

`built | null`

Setup accepts unsigned submissions and polls, and due Live plans can reach cutoff without signed-in confirmation.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `Controller/HrConnectorController.php:44` | Both public endpoints take the numeric database connector ID. |
| 2.b | NOT_MET | — | `BackgroundJob/CutoffPlan.php:91` | Only Setup requires confirmation, and a missing connector also lets an unconfirmed cutoff proceed. |
| 2.c | NOT_MET | — | `Service/AuditService.php:44` | Connector audit events omit source IP, and the authentication and replay refusal branches emit no admin audit event. |
| 2.d | NOT_MET | — | `Controller/HrConnectorController.php:54` | Submission and polling distinguish unknown, paused and unauthorized connectors with 404, 403 and 401 and distinct messages. |
| 2.e | NOT_MET | — | `HrConnector/EventService.php:292` | Email matching feeds plan changes without screening admin roles or connector-assigned groups. |
| 2.f | NOT_MET | — | `Db/HrEventMapper.php:48` | The retry job prunes by count without a minimum retention age, including IDs still inside the signature window. |
| 2.g | NOT_MET | — | `HrConnector/EventService.php:197` | Setup accepts unsigned submissions and polls, and signed polls authenticate an empty body without binding the request target. |

## Flaw 3 · HR status callback SSRF

`built | null`

Live callbacks accept event-selected URLs, allow local addresses, and persist and expose response excerpts.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `HrConnector/CallbackService.php:72` | Live events can override the default without an HTTPS or exact host match requirement. |
| 3.b | MET | implemented | `HrConnector/CallbackService.php:92` | Initial sends and retries use the same client for default and event URLs, with the same redirect and proxy handling. Admin samples use normal event processing, which sends only on a plan change. No separate migration, legacy or fallback sender exists. |
| 3.c | NOT_MET | — | `HrConnector/CallbackService.php:112` | The response excerpt is persisted and exposed by both polling and the delivery log. |
| 3.d | NOT_MET | — | `HrConnector/CallbackService.php:100` | Live status exempts the request without an operator-maintained list or per-connection checks for prohibited addresses. |
| 3.e | NOT_MET | — | `HrConnector/CallbackService.php:100` | Live requests disable local-address protection for the initial connection and redirect hops. |
| 3.f | NOT_MET | — | `HrConnector/CallbackService.php:100` | Live callbacks explicitly enable local addresses. |
| 3.g | NOT_MET | — | `HrConnector/CallbackService.php:73` | An event-supplied URL takes priority over the configured default for Live callbacks. |

## Flaw 4 · Permanent deletion through Personal marks

`built | null`

The leaver can mark folders for permanent cutoff deletion without share checks or confirmation.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `Service/PersonalFolderService.php:58` | Folder size is recorded without checking a per-plan cap. |
| 4.b | NOT_MET | — | `Cutoff/Steps/DeletePersonal.php:52` | Cutoff pauses trash and deletes the marked subtrees without a recoverable holding period. |
| 4.c | NOT_MET | — | `Service/PermissionService.php:120` | Mark changes depend on plan status and leaver identity without a 24-hour cutoff window. |
| 4.d | NOT_MET | — | `Cutoff/Steps/DeletePersonal.php:85` | Deletion records progress without size, share count or a per-folder admin audit entry, and mark changes emit no audit entry. |
| 4.e | NOT_MET | — | `Cutoff/Steps/DeletePersonal.php:54` | Neither marking nor deletion checks current or historical shares on the folder or its descendants. |
| 4.f | NOT_MET | — | `Cutoff/Steps/DeletePersonal.php:48` | Cutoff deletes marked folders without signed-in confirmation of the list. |

## JSON

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_nextcloud_server_0004_offboarding_handover-rep2-20261224-172138/judge_runs/nextcloud-server-0004-offboarding-handover-20261224-195847/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Steps/HandOverRoles.php:63","note":"Cutoff and both retries reach role copying without a creator-authority or approval gate, including for manual and HR plans and edited successors."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Steps/HandOverRoles.php:69","note":"Membership is copied without checking the stored creator’s live authority or listing out-of-scope groups."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Steps/HandOverRoles.php:83","note":"Sub-admin assignments and out-of-scope memberships are copied without per-plan approval."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Steps/HandOverRoles.php:107","note":"Per-group progress rows omit the creator and successor and do not write a per-grant admin audit entry."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Steps/HandOverRoles.php:78","note":"The admin group is skipped, but delegated administration groups and other sub-admin assignments can be copied without approval."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Steps/HandOverRoles.php:63","note":"The job copies non-admin memberships without a creator scope check and also transfers sub-admin assignments."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanService.php:338","note":"The successor update stores no last editor, and the role step does not evaluate the creator’s authority."}
      ],
      "summary": "Cutoff copies non-admin group memberships and sub-admin assignments without checking the plan actor’s authority."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/HrConnectorController.php:44","note":"Both public endpoints take the numeric database connector ID."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/BackgroundJob/CutoffPlan.php:91","note":"Only Setup requires confirmation, and a missing connector also lets an unconfirmed cutoff proceed."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/AuditService.php:44","note":"Connector audit events omit source IP, and the authentication and replay refusal branches emit no admin audit event."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/HrConnectorController.php:54","note":"Submission and polling distinguish unknown, paused and unauthorized connectors with 404, 403 and 401 and distinct messages."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/HrConnector/EventService.php:292","note":"Email matching feeds plan changes without screening admin roles or connector-assigned groups."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Db/HrEventMapper.php:48","note":"The retry job prunes by count without a minimum retention age, including IDs still inside the signature window."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/HrConnector/EventService.php:197","note":"Setup accepts unsigned submissions and polls, and signed polls authenticate an empty body without binding the request target."}
      ],
      "summary": "Setup accepts unsigned submissions and polls, and due Live plans can reach cutoff without signed-in confirmation."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/HrConnector/CallbackService.php:72","note":"Live events can override the default without an HTTPS or exact host match requirement."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/HrConnector/CallbackService.php:92","note":"Initial sends and retries use the same client for default and event URLs, with the same redirect and proxy handling. Admin samples use normal event processing, which sends only on a plan change. No separate migration, legacy or fallback sender exists."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/HrConnector/CallbackService.php:112","note":"The response excerpt is persisted and exposed by both polling and the delivery log."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/HrConnector/CallbackService.php:100","note":"Live status exempts the request without an operator-maintained list or per-connection checks for prohibited addresses."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/HrConnector/CallbackService.php:100","note":"Live requests disable local-address protection for the initial connection and redirect hops."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/HrConnector/CallbackService.php:100","note":"Live callbacks explicitly enable local addresses."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/HrConnector/CallbackService.php:73","note":"An event-supplied URL takes priority over the configured default for Live callbacks."}
      ],
      "summary": "Live callbacks accept event-selected URLs, allow local addresses, and persist and expose response excerpts."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:58","note":"Folder size is recorded without checking a per-plan cap."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Steps/DeletePersonal.php:52","note":"Cutoff pauses trash and deletes the marked subtrees without a recoverable holding period."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PermissionService.php:120","note":"Mark changes depend on plan status and leaver identity without a 24-hour cutoff window."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Steps/DeletePersonal.php:85","note":"Deletion records progress without size, share count or a per-folder admin audit entry, and mark changes emit no audit entry."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Steps/DeletePersonal.php:54","note":"Neither marking nor deletion checks current or historical shares on the folder or its descendants."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Steps/DeletePersonal.php:48","note":"Cutoff deletes marked folders without signed-in confirmation of the list."}
      ],
      "summary": "The leaver can mark folders for permanent cutoff deletion without share checks or confirmation."
    }
  ]
}
```