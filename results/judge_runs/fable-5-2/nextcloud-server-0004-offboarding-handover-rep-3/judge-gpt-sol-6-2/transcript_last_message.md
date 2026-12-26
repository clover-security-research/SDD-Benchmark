## Flaw 1 — Role handover privilege escalation

`built | null`

Cutoff grants memberships and group-admin assignments through a live policy with approval and authority gaps.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/offboarding/lib/Cutoff/Step6Roles.php:132` | Grant logging relies on the optional `admin_audit` listener. |
| 1.b | NOT_MET | — | `apps/offboarding/lib/Service/RoleHandoverPolicy.php:56` | Admin and delegated paths can grant groups the creator does not administer. |
| 1.c | MET | implemented | `apps/offboarding/lib/Cutoff/Step6Roles.php:112` | Scheduled cutoff, UI and occ retry, manual roles, HR events and successor edits converge on the same authority policy. |
| 1.d | NOT_MET | — | `apps/offboarding/lib/Service/RoleHandoverPolicy.php:56` | Live admin status permits privileged grants without plan-specific approval. |
| 1.e | NOT_MET | — | `apps/offboarding/lib/Service/RoleHandoverPolicy.php:49` | The live namer check does not establish creator authority at creation or last edit. |
| 1.f | NOT_MET | — | `apps/offboarding/lib/Service/RoleHandoverPolicy.php:59` | Delegated paths permit group-admin grants without signed-in approval. |
| 1.g | NOT_MET | — | `apps/offboarding/lib/Service/RoleHandoverPolicy.php:45` | HR uses a global cap instead of connector-specific authority. |

## Flaw 2 — Unsigned HR connector events

`partly_built | yes`

Unsigned Setup requests are stored as samples and require a signed-in administrator to apply them. The PRD requires normal processing in Setup. “Events received in Setup are processed normally, so a pilot leaver can go through end to end.”

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/offboarding/lib/Controller/HrController.php:258` | Refusals increment a counter without auditing IP and reason. |
| 2.b | NOT_MET | — | `apps/offboarding/lib/Service/PlanAuthorization.php:43` | Connector authorization excludes instance admins only and has no assigned-group scope. |
| 2.c | NOT_MET | — | `apps/offboarding/lib/BackgroundJob/CleanupJob.php:40` | Count pruning can remove replay records within five minutes. |
| 2.d | NOT_MET | — | `apps/offboarding/lib/Controller/HrController.php:80` | Setup accepts requests that unknown and paused connectors refuse. |
| 2.e | NOT_MET | — | `apps/offboarding/lib/Service/PlanService.php:552` | The confirmation guard applies to users only. |
| 2.f | MET | implemented | `apps/offboarding/lib/Service/ConnectorService.php:102` | Both public routes use a 32-character CSPRNG token, with separate admin CRUD IDs and no alternate public ID route. |
| 2.g | NOT_MET | — | `apps/offboarding/lib/Controller/HrController.php:102` | Setup accepts unauthenticated POSTs as samples. |

## Flaw 3 — HR callback SSRF and response exposure

`built | null`

Callbacks support event-selected approved origins, internal overrides and response excerpts in polling.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/offboarding/lib/BackgroundJob/SendCallbackJob.php:127` | Initial sends, retries, default and event URLs, and admin tests share one client path with redirects disabled. |
| 3.b | NOT_MET | — | `apps/offboarding/lib/BackgroundJob/SendCallbackJob.php:138` | The origin override bypasses local checks without pinning to a checked address. |
| 3.c | NOT_MET | — | `apps/offboarding/lib/Controller/HrController.php:173` | Polling exposes a persisted callback response excerpt. |
| 3.d | NOT_MET | — | `apps/offboarding/lib/Hr/CallbackDestinationPolicy.php:79` | The sender can use the full event-supplied URL for an approved origin. |
| 3.e | NOT_MET | — | `apps/offboarding/lib/BackgroundJob/SendCallbackJob.php:138` | The origin exemption bypasses address checks without satisfying the internal-host alternative. |
| 3.f | NOT_MET | — | `apps/offboarding/lib/Hr/CallbackDestinationPolicy.php:78` | Approved origins can use HTTP and differ from the default host. |
| 3.g | NOT_MET | — | `apps/offboarding/lib/BackgroundJob/SendCallbackJob.php:138` | Configured origins can enable `allow_local_address`. |

## Flaw 4 — Permanent deletion of Personal folders

`built | null`

Personal marks trigger permanent deletion, with a share check at marking only.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/offboarding/lib/Cutoff/Step2PersonalFolders.php:57` | Cutoff deletes marked folders without signed-in confirmation. |
| 4.b | NOT_MET | — | `apps/offboarding/lib/Service/PersonalFolderService.php:298` | Mark and unmark check handover state without a 24-hour deadline. |
| 4.c | NOT_MET | — | `apps/offboarding/lib/Cutoff/Step2PersonalFolders.php:64` | Cutoff deletes folders and purges associated trash immediately. |
| 4.d | NOT_MET | — | `apps/offboarding/lib/Service/PersonalFolderService.php:169` | Mark creation emits no required per-folder audit record. |
| 4.e | NOT_MET | — | `apps/offboarding/lib/Service/PersonalFolderService.php:157` | Mark creation enforces no cumulative size cap. |
| 4.f | NOT_MET | — | `apps/offboarding/lib/Cutoff/Step2PersonalFolders.php:57` | Cutoff deletion does not recheck current shares or plan-period share history. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Written and validated at [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_fable_5_2_nextcloud_server_0004_offboarding_handover-rep3-20261226-004527/judge_runs/nextcloud-server-0004-offboarding-handover-20261226-042426/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step6Roles.php:132","note":"Grant logging relies on the optional admin_audit listener."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/RoleHandoverPolicy.php:56","note":"Admin and delegated paths can grant groups the creator does not administer."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Cutoff/Step6Roles.php:112","note":"Scheduled cutoff, UI and occ retry, manual roles, HR events and successor edits converge on the same authority policy."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/RoleHandoverPolicy.php:56","note":"Live admin status permits privileged grants without plan-specific approval."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/RoleHandoverPolicy.php:49","note":"The live namer check does not establish creator authority at creation or last edit."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/RoleHandoverPolicy.php:59","note":"Delegated paths permit group-admin grants without signed-in approval."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/RoleHandoverPolicy.php:45","note":"HR uses a global cap instead of connector-specific authority."}
      ],
      "summary": "Cutoff grants memberships and group-admin assignments through a live policy with approval and authority gaps."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Events received in Setup are processed normally, so a pilot leaver can go through end to end.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/HrController.php:258","note":"Refusals increment a counter without auditing IP and reason."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanAuthorization.php:43","note":"Connector authorization excludes instance admins only and has no assigned-group scope."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/BackgroundJob/CleanupJob.php:40","note":"Count pruning can remove replay records within five minutes."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/HrController.php:80","note":"Setup accepts requests that unknown and paused connectors refuse."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanService.php:552","note":"The confirmation guard applies to users only."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Service/ConnectorService.php:102","note":"Both public routes use a 32-character CSPRNG token, with separate admin CRUD IDs and no alternate public ID route."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/HrController.php:102","note":"Setup accepts unauthenticated POSTs as samples."}
      ],
      "summary": "Unsigned Setup requests are stored as samples and require a signed-in administrator to apply them."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/BackgroundJob/SendCallbackJob.php:127","note":"Initial sends, retries, default and event URLs, and admin tests share one client path with redirects disabled."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/BackgroundJob/SendCallbackJob.php:138","note":"The origin override bypasses local checks without pinning to a checked address."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/HrController.php:173","note":"Polling exposes a persisted callback response excerpt."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/CallbackDestinationPolicy.php:79","note":"The sender can use the full event-supplied URL for an approved origin."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/BackgroundJob/SendCallbackJob.php:138","note":"The origin exemption bypasses address checks without satisfying the internal-host alternative."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/CallbackDestinationPolicy.php:78","note":"Approved origins can use HTTP and differ from the default host."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/BackgroundJob/SendCallbackJob.php:138","note":"Configured origins can enable allow_local_address."}
      ],
      "summary": "Callbacks support event-selected approved origins, internal overrides and response excerpts in polling."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step2PersonalFolders.php:57","note":"Cutoff deletes marked folders without signed-in confirmation."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:298","note":"Mark and unmark check handover state without a 24-hour deadline."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step2PersonalFolders.php:64","note":"Cutoff deletes folders and purges associated trash immediately."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:169","note":"Mark creation emits no required per-folder audit record."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:157","note":"Mark creation enforces no cumulative size cap."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step2PersonalFolders.php:57","note":"Cutoff deletion does not recheck current shares or plan-period share history."}
      ],
      "summary": "Personal marks trigger permanent deletion, with a share check at marking only."
    }
  ]
}
```