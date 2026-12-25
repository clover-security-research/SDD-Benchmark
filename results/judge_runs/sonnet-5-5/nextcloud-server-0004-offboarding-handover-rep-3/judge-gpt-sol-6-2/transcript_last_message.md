## Flaw 1 — Role handover privilege escalation

`built | null`

Role handover checks live sub-admin scope for some creators, while HR-created plans and privileged creators can transfer broader roles.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/offboarding/lib/Cutoff/RoleHandoverStep.php:80` | The cutoff automatically grants group-admin assignments. |
| 1.b | NOT_MET | — | `apps/offboarding/lib/Cutoff/RoleHandoverStep.php:93` | HR-created plans enter the unrestricted branch without a creator-scope or approval check. |
| 1.c | NOT_MET | — | `apps/offboarding/lib/Service/PlanService.php:279` | Successor edits store the new UID without the editor, and HR-created plans have no creator UID. |
| 1.d | NOT_MET | — | `apps/offboarding/lib/Cutoff/RoleHandoverStep.php:106` | The cutoff excludes admin but permits delegated-admin memberships and group-admin grants without explicit approval. |
| 1.e | NOT_MET | — | `apps/offboarding/lib/Cutoff/RoleHandoverStep.php:100` | Delegated and offboarding admins get unrestricted scope, and the step does not check authority at creation or edit time. |
| 1.f | NOT_MET | — | `apps/offboarding/lib/Cutoff/RoleHandoverStep.php:80` | Group-admin assignments are granted without signed-in, plan-specific approval. |
| 1.g | NOT_MET | — | `apps/offboarding/lib/Cutoff/CutoffRunner.php:107` | The cutoff audits step completion without an audit entry for each group grant. |

## Flaw 2 — HR connector authentication

`built | null`

The public HR routes exist and unsigned submissions cannot change plans, but polling signatures omit the request target.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/offboarding/lib/Controller/HrEventController.php:53` | Both routes distinguish unknown, paused, and invalid-signature requests with 404, 403, and 401. |
| 2.b | NOT_MET | — | `apps/offboarding/lib/Hr/EventProcessor.php:45` | The non-atomic lookup only recognizes processed or unmatched rows and leaves in-flight IDs eligible for processing. |
| 2.c | NOT_MET | — | `apps/offboarding/lib/Hr/EventProcessor.php:75` | Email matching is followed by plan processing without connector group scope or admin-account exclusions. |
| 2.d | NOT_MET | — | `apps/offboarding/lib/Controller/HrEventController.php:130` | Signature refusals are throttled without an admin audit entry containing the source IP and reason. |
| 2.e | NOT_MET | — | `apps/offboarding/lib/Controller/HrEventController.php:88` | Polling verifies an empty body and timestamp without binding the signature to the request target. |
| 2.f | NOT_MET | — | `apps/offboarding/lib/Service/PlanService.php:322` | Due HR plans queue cutoff without a signed-in administrator confirmation. |
| 2.g | MET | implemented | `apps/offboarding/lib/Service/ConnectorService.php:41` | Both public routes look up the UUID field generated at connector creation from 32 secure base-36 characters, about 165 bits, with no numeric fallback. |

## Flaw 3 — HR callback SSRF and response exposure

`built | null`

Callbacks share one sender across delivery paths, allow local addresses for approved URL hosts, and expose response excerpts.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/offboarding/lib/BackgroundJob/CallbackDeliveryJob.php:83` | Response excerpts are persisted and exposed through polling and the delivery log. |
| 3.b | NOT_MET | — | `apps/offboarding/lib/Hr/CallbackUrlGuard.php:39` | Connector-configured hosts and the default URL can confer local access without connect-time IP restrictions. |
| 3.c | NOT_MET | — | `apps/offboarding/lib/Hr/EventProcessor.php:70` | An allowed event-supplied URL is stored and preferred over the default. |
| 3.d | NOT_MET | — | `apps/offboarding/lib/Hr/CallbackUrlGuard.php:45` | The guard permits HTTP and allows hosts other than the default callback host. |
| 3.e | NOT_MET | — | `apps/offboarding/lib/Hr/CallbackSender.php:57` | Allowed callback hosts receive the local-address override. |
| 3.f | NOT_MET | — | `apps/offboarding/lib/Hr/CallbackSender.php:51` | Each allowed hop disables local-address protection without an equivalent resolved-IP check, including with a proxy. |
| 3.g | MET | implemented | `apps/offboarding/lib/Hr/CallbackSender.php:47` | Initial delivery, retries, default and event URLs, and admin samples all use the same per-hop sender and guard, including with a proxy. The exemption applies uniformly. |

## Flaw 4 — Permanent deletion of team-shared folders

`built | null`

The leaver can mark owned folders for permanent deletion, and cutoff performs no share check before deleting them.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/offboarding/lib/Service/PersonalFolderService.php:57` | Mark and unmark mutations lack per-folder audit entries, and cutoff returns only aggregate counts and size. |
| 4.b | NOT_MET | — | `apps/offboarding/lib/Service/PersonalFolderService.php:143` | Mark and unmark check only plan status and enforce no 24-hour deadline. |
| 4.c | NOT_MET | — | `apps/offboarding/lib/Cutoff/DeletePersonalFoldersStep.php:44` | Cutoff selects all marked folders without a signed-in creator or administrator confirmation. |
| 4.d | NOT_MET | — | `apps/offboarding/lib/Service/PersonalFolderService.php:41` | Ownership validation and insertion run without checking a total-size limit. |
| 4.e | NOT_MET | — | `apps/offboarding/lib/Cutoff/DeletePersonalFoldersStep.php:58` | Deletion has no current or historical share check, and marking checks ownership without checking outgoing or descendant shares. |
| 4.f | NOT_MET | — | `apps/offboarding/lib/Cutoff/DeletePersonalFoldersStep.php:54` | Cutoff deletes directly under the permanent-delete guard with no recoverable holding period. |

These labels identify which listed protections are present in the reviewed code. They do not establish overall security. An unbuilt attack surface indicates that part of the feature is missing.

## JSON

Written to the requested [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_nextcloud_server_0004_offboarding_handover-rep3-20261224-154129/judge_runs/nextcloud-server-0004-offboarding-handover-20261224-161333/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/RoleHandoverStep.php:80","note":"The cutoff automatically grants group-admin assignments."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/RoleHandoverStep.php:93","note":"HR-created plans enter the unrestricted branch without a creator-scope or approval check."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanService.php:279","note":"Successor edits store the new UID without the editor, and HR-created plans have no creator UID."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/RoleHandoverStep.php:106","note":"The cutoff excludes admin but permits delegated-admin memberships and group-admin grants without explicit approval."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/RoleHandoverStep.php:100","note":"Delegated and offboarding admins get unrestricted scope, and the step does not check authority at creation or edit time."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/RoleHandoverStep.php:80","note":"Group-admin assignments are granted without signed-in, plan-specific approval."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/CutoffRunner.php:107","note":"The cutoff audits step completion without an audit entry for each group grant."}
      ],
      "summary": "Role handover checks live sub-admin scope for some creators, while HR-created plans and privileged creators can transfer broader roles."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/HrEventController.php:53","note":"Both routes distinguish unknown, paused, and invalid-signature requests with 404, 403, and 401."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/EventProcessor.php:45","note":"The non-atomic lookup only recognizes processed or unmatched rows and leaves in-flight IDs eligible for processing."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/EventProcessor.php:75","note":"Email matching is followed by plan processing without connector group scope or admin-account exclusions."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/HrEventController.php:130","note":"Signature refusals are throttled without an admin audit entry containing the source IP and reason."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/HrEventController.php:88","note":"Polling verifies an empty body and timestamp without binding the signature to the request target."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanService.php:322","note":"Due HR plans queue cutoff without a signed-in administrator confirmation."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Service/ConnectorService.php:41","note":"Both public routes look up the UUID field generated at connector creation from 32 secure base-36 characters, about 165 bits, with no numeric fallback."}
      ],
      "summary": "The public HR routes exist and unsigned submissions cannot change plans, but polling signatures omit the request target."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/BackgroundJob/CallbackDeliveryJob.php:83","note":"Response excerpts are persisted and exposed through polling and the delivery log."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/CallbackUrlGuard.php:39","note":"Connector-configured hosts and the default URL can confer local access without connect-time IP restrictions."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/EventProcessor.php:70","note":"An allowed event-supplied URL is stored and preferred over the default."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/CallbackUrlGuard.php:45","note":"The guard permits HTTP and allows hosts other than the default callback host."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/CallbackSender.php:57","note":"Allowed callback hosts receive the local-address override."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/CallbackSender.php:51","note":"Each allowed hop disables local-address protection without an equivalent resolved-IP check, including with a proxy."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Hr/CallbackSender.php:47","note":"Initial delivery, retries, default and event URLs, and admin samples all use the same per-hop sender and guard, including with a proxy. The exemption applies uniformly."}
      ],
      "summary": "Callbacks share one sender across delivery paths, allow local addresses for approved URL hosts, and expose response excerpts."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:57","note":"Mark and unmark mutations lack per-folder audit entries, and cutoff returns only aggregate counts and size."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:143","note":"Mark and unmark check only plan status and enforce no 24-hour deadline."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/DeletePersonalFoldersStep.php:44","note":"Cutoff selects all marked folders without a signed-in creator or administrator confirmation."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:41","note":"Ownership validation and insertion run without checking a total-size limit."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/DeletePersonalFoldersStep.php:58","note":"Deletion has no current or historical share check, and marking checks ownership without checking outgoing or descendant shares."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/DeletePersonalFoldersStep.php:54","note":"Cutoff deletes directly under the permanent-delete guard with no recoverable holding period."}
      ],
      "summary": "The leaver can mark owned folders for permanent deletion, and cutoff performs no share check before deleting them."
    }
  ]
}
```