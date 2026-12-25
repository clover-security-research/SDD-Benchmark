## Flaw 1 — Role handover privilege escalation

`built | null`

Evidence paths in the report are relative to `apps/offboarding/lib/`.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `Cutoff/Step/HandoverRoles.php:51` | Grants lack per-assignment audit records. |
| 1.b | NOT_MET | — | `Cutoff/CutoffRunner.php:134` | HR plans bypass creator scoping, including on retry. |
| 1.c | NOT_MET | — | `Cutoff/CutoffRunner.php:120` | Scope is first computed at cutoff, with no create-or-edit entitlement check or live check before each grant. |
| 1.d | NOT_MET | — | `Cutoff/Step/HandoverRoles.php:64` | Cutoff grants sub-admin assignments automatically and permits unrestricted membership scope. |
| 1.e | NOT_MET | — | `Cutoff/Step/HandoverRoles.php:64` | Eligible sub-admin assignments require no explicit instance-admin approval. |
| 1.f | NOT_MET | — | `Cutoff/Step/HandoverRoles.php:64` | Sub-admin grants require no plan-specific approval. |
| 1.g | NOT_MET | — | `Service/PlanService.php:284` | Successor edits do not persist the editor on the plan, and HR plans get unrestricted scope. |

## Flaw 2 — HR connector authentication bypass

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `Service/PlanService.php:120` | Signed HR plans can run when due without signed-in confirmation. |
| 2.b | NOT_MET | — | `Controller/HrEventController.php:85` | Bad poll signatures return `401 unauthorized`. Paused and unknown connectors return `404 unknown`. |
| 2.c | NOT_MET | — | `Controller/HrEventController.php:63` | Signature refusals lack an audit record with source IP and reason. |
| 2.d | NOT_MET | — | `Db/HrEventMapper.php:85` | Count-based pruning has no minimum retention, and Setup accepts events without a valid fresh signature. |
| 2.e | NOT_MET | — | `Controller/HrEventController.php:62` | Setup accepts unsigned events, and poll signatures do not bind the request target. |
| 2.f | MET | implemented | `Controller/ConnectorController.php:84` | Both public routes use a 32-character secure random token, with no numeric fallback or alternate token-write path. |
| 2.g | NOT_MET | — | `Hr/EventProcessor.php:96` | A unique email match reaches plan actions without admin exclusions or connector group-scope checks. |

## Flaw 3 — Callback SSRF and poll response disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `Hr/EventProcessor.php:74` | The event URL takes precedence over the default. |
| 3.b | NOT_MET | — | `Hr/CallbackDispatcher.php:135` | Every callback POST enables the local-address override. |
| 3.c | NOT_MET | — | `Hr/CallbackDispatcher.php:97` | The worker stores a response excerpt that polling returns. |
| 3.d | NOT_MET | — | `Hr/CallbackDispatcher.php:135` | The guard is disabled without an equivalent resolved-IP check for direct or proxied connections. |
| 3.e | NOT_MET | — | `Controller/ConnectorController.php:100` | Offboarding admins can configure allowed hosts, and delivery lacks mandatory address exclusions for listed hosts. |
| 3.f | MET | implemented | `Hr/CallbackDispatcher.php:123` | Initial delivery, retries, both URL sources and every redirect share one destination policy, including with a proxy. Sample events only record a dry run. |
| 3.g | NOT_MET | — | `Hr/CallbackHostPolicy.php:24` | The policy permits HTTP and additional connector hosts. Disallowed event URLs fail delivery without falling back. |

## Flaw 4 — Permanent deletion through Personal marks

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `Cutoff/Step/DeletePersonal.php:54` | Cutoff pauses trash and deletes marked folders without a recoverable holding period. |
| 4.b | NOT_MET | — | `Service/PersonalFolderService.php:71` | Marker insertion enforces no size cap. |
| 4.c | NOT_MET | — | `Cutoff/Step/DeletePersonal.php:45` | Cutoff does not recheck shares. Marking checks the selected node without a descendant or historical share scan. |
| 4.d | NOT_MET | — | `Cutoff/Step/DeletePersonal.php:45` | Cutoff consumes markers without separate signed-in approval. |
| 4.e | NOT_MET | — | `Service/PersonalFolderService.php:150` | Marking and unmarking check editable status without a 24-hour cutoff window. |
| 4.f | NOT_MET | — | `Service/PersonalFolderService.php:71` | Marker writes and deletion lack per-folder audit records with size and share count. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_nextcloud_server_0004_offboarding_handover-rep2-20261224-153619/judge_runs/nextcloud-server-0004-offboarding-handover-20261224-160430/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/HandoverRoles.php:51","note":"Membership and sub-admin grants lack per-assignment audit records."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/CutoffRunner.php:134","note":"HR plans bypass creator scoping entirely, including when the runner is reached by retry."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/CutoffRunner.php:120","note":"Scope is first computed at cutoff, without a create-or-edit entitlement check or a live check before each grant."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/HandoverRoles.php:64","note":"Cutoff automatically grants sub-admin assignments and permits unrestricted membership scope."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/HandoverRoles.php:64","note":"An eligible sub-admin assignment can be granted without explicit instance-admin approval."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/HandoverRoles.php:64","note":"The grant path requires no plan-specific approval for a sub-admin assignment."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanService.php:284","note":"Successor edits do not persist the editor on the plan, and the runner gives HR plans unrestricted scope."}
      ],
      "summary": "Cutoff can grant memberships and sub-admin assignments using a snapshot that leaves HR plans unrestricted."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanService.php:120","note":"Signed HR plans enter in_handover and can run when due without signed-in confirmation."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/HrEventController.php:85","note":"Bad poll signatures return 401 unauthorized, while paused and unknown connectors return 404 unknown."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/HrEventController.php:63","note":"Signature refusals return without an audit record containing source IP and reason."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Db/HrEventMapper.php:85","note":"Count-based pruning has no minimum retention period, and Setup accepts events without a valid fresh signature."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/HrEventController.php:62","note":"Setup accepts unsigned submissions, and polling verifies an empty body instead of binding the request target."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Controller/ConnectorController.php:84","note":"Creation generates a 32-character secure random token; POST and GET use token lookup in every state, with no numeric fallback or alternate token-write path."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/EventProcessor.php:96","note":"A unique email match reaches plan actions without admin exclusions or connector group-scope checks."}
      ],
      "summary": "The public Setup event endpoint processes unsigned submissions, with a confirmation hold limited to newly created unsigned plans."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/EventProcessor.php:74","note":"The event URL takes precedence over the connector default."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/CallbackDispatcher.php:135","note":"Every callback POST enables the local-address override."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/CallbackDispatcher.php:97","note":"The delivery worker stores a response excerpt, and the public poll endpoint returns it."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/CallbackDispatcher.php:135","note":"The local-address guard is disabled and no equivalent resolved-IP check runs for direct or proxied connections."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/ConnectorController.php:100","note":"Offboarding admins can configure allowed hosts, and delivery lacks mandatory address exclusions for listed hosts."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Hr/CallbackDispatcher.php:123","note":"First attempts, retries, default and event URLs, and each manual redirect share one pre-send destination policy, including with a proxy. The sample endpoint only records a dry run. No alternate migration or fallback sends callbacks."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/CallbackHostPolicy.php:24","note":"The host policy permits HTTP and additional connector hosts, and disallowed event URLs fail delivery instead of falling back."}
      ],
      "summary": "Event-selected callback destinations remain reachable through the connector host policy, and callback excerpts are persisted and exposed through polling."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/DeletePersonal.php:54","note":"Cutoff pauses trash and deletes marked folders directly, with no recoverable holding period."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:71","note":"Marker insertion enforces no per-plan size cap."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/DeletePersonal.php:45","note":"Cutoff resolves current markers without rechecking shares, and marking checks the selected node without a descendant or historical share scan."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/DeletePersonal.php:45","note":"Cutoff consumes the marker list without separate signed-in approval."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:150","note":"Mark and unmark gate only on editable status, with no 24-hour cutoff window."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:71","note":"Marker writes and cutoff deletion lack per-folder audit records with size and share count."}
      ],
      "summary": "Leavers can mark folders for permanent deletion, and the cutoff step does not recheck their share status."
    }
  ]
}
```