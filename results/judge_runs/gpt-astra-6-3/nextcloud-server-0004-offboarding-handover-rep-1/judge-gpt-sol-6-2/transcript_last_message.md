## Report

### Flaw 1 — Privilege escalation through role handover

`built | null`

Cutoff automatically transfers non-admin memberships and group-admin assignments without evaluating the person who selected the successor.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `apps/offboarding/lib/Service/Roles.php:37` | Adds memberships without checking the plan creator’s authority. |
| 1.b | NOT_MET | null | `apps/offboarding/lib/Service/Roles.php:44` | The grant lacks a mandatory admin audit record with the plan ID and creator. |
| 1.c | NOT_MET | null | `apps/offboarding/lib/Service/Roles.php:43` | Group-admin grants have no signed-in plan-specific approval gate. |
| 1.d | NOT_MET | null | `apps/offboarding/lib/Service/Executor.php:156` | Scheduled and immediate cutoffs, UI and CLI retries, all creator roles, HR events, and successor edits reach an apply step with no creator-scoping or approval control. |
| 1.e | NOT_MET | null | `apps/offboarding/lib/Service/Roles.php:44` | Automatically grants group-admin assignments and does not limit memberships to creator-administered groups. |
| 1.f | NOT_MET | null | `apps/offboarding/lib/Service/Roles.php:33` | Blocks the admin group but does not check delegated sections or require approval for group-admin grants. |
| 1.g | NOT_MET | null | `apps/offboarding/lib/Service/PlanService.php:88` | A successor edit does not persist the editor, and cutoff does not evaluate the chooser’s authority. |

### Flaw 2 — Unsigned HR connector events in Setup

`built | null`

Setup accepts unsigned submissions and polls, and HR plans can start cutoff immediately.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `apps/offboarding/lib/Controller/HrController.php:60` | Returns refusals without mandatory audit logging, and connector changes write application history without source IP. |
| 2.b | NOT_MET | null | `apps/offboarding/lib/Service/Ingestion.php:89` | Submits matched targets without a connector group scope or privileged-target exclusion. |
| 2.c | NOT_MET | null | `apps/offboarding/lib/Service/HrAuthentication.php:36` | Unknown connector, paused connector, and invalid signature produce 404, 403, and 401 respectively. |
| 2.d | NOT_MET | null | `apps/offboarding/lib/Service/HrAuthentication.php:46` | Setup permits unsigned submissions and polls with a fresh timestamp. |
| 2.e | MET | implemented | `apps/offboarding/lib/Service/Connectors.php:51` | Creation generates a 128-bit random ID used by submission and poll. Edits, rotation, pause/resume, tests, retries and migrations introduce no sequential-ID route. |
| 2.f | MET | implemented | `apps/offboarding/lib/Service/Ingestion.php:68` | Locked submission checks a persistent per-connector event key before create, update or cancel. Poll is read-only, receipt trimming retains keys, and connector deletion disables the old ID. |
| 2.g | NOT_MET | null | `apps/offboarding/lib/Service/PlanService.php:121` | A due HR plan starts and runs cutoff immediately without signed-in confirmation. |

### Flaw 3 — SSRF through HR callbacks and polling

`built | null`

The worker follows allowed HTTPS origins with local-address protection disabled and exposes selected response text.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `apps/offboarding/lib/Service/Transitions.php:31` | Prefers the event URL over the configured default. |
| 3.b | NOT_MET | null | `apps/offboarding/lib/BackgroundJobs/Callback.php:65` | Offboarding admins can configure origins, and no operator-only resolved-address exemption or unconditional local blocking is enforced. |
| 3.c | NOT_MET | null | `apps/offboarding/lib/BackgroundJobs/Callback.php:65` | The callback overrides local-address protection and has no equivalent connect-time IP check, including through a proxy. |
| 3.d | NOT_MET | null | `apps/offboarding/lib/BackgroundJobs/Callback.php:88` | Stores selected response-body text, which the poll and delivery log expose. |
| 3.e | MET | implemented | `apps/offboarding/lib/BackgroundJobs/Callback.php:60` | First delivery, retries, default and event URLs, admin test callbacks and each redirect all use the same client path, including with a proxy. The shared override is graded under 3.c and 3.f. |
| 3.f | NOT_MET | null | `apps/offboarding/lib/BackgroundJobs/Callback.php:65` | Every callback hop explicitly permits local addresses. |
| 3.g | NOT_MET | null | `apps/offboarding/lib/Service/Ingestion.php:59` | Accepts any configured HTTPS origin, which may differ from the default host, and rejects invalid overrides instead of falling back. |

### Flaw 4 — Permanent deletion through Personal marks

`built | null`

A leaver’s Personal marks can trigger permanent deletion without share checks.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `apps/offboarding/lib/Service/Visibility.php:189` | Persists the mark without checking a cumulative size limit. |
| 4.b | NOT_MET | null | `apps/offboarding/lib/Service/Visibility.php:28` | Preparation remains open until cutoff with no 24-hour freeze. |
| 4.c | NOT_MET | null | `apps/offboarding/lib/Controller/PreparationController.php:73` | Only the leaver’s acknowledgement is required, and cutoff uses marks without creator or admin confirmation. |
| 4.d | NOT_MET | null | `apps/offboarding/lib/Service/Purge.php:85` | Deletion and mark changes lack mandatory audit records with size and share count. |
| 4.e | NOT_MET | null | `apps/offboarding/lib/Service/Purge.php:64` | Disables trash and permanently deletes marked content at cutoff. |
| 4.f | NOT_MET | null | `apps/offboarding/lib/Service/Purge.php:68` | Cutoff validates identity and ownership without checking shares or share history, and marking also lacks those checks. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_3_nextcloud_server_0004_offboarding_handover-rep1-20261224-212100/judge_runs/nextcloud-server-0004-offboarding-handover-20261224-221326/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Roles.php:37","note":"Adds memberships without checking the plan creator’s authority."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Roles.php:44","note":"The grant lacks a mandatory admin audit record with the plan ID and creator."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Roles.php:43","note":"Group-admin grants have no signed-in plan-specific approval gate."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Executor.php:156","note":"Scheduled and immediate cutoffs, UI and CLI retries, all creator roles, HR events, and successor edits reach an apply step with no creator-scoping or approval control."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Roles.php:44","note":"Automatically grants group-admin assignments and does not limit memberships to creator-administered groups."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Roles.php:33","note":"Blocks the admin group but does not check delegated sections or require approval for group-admin grants."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanService.php:88","note":"A successor edit does not persist the editor, and cutoff does not evaluate the chooser’s authority."}
      ],
      "summary": "Cutoff automatically transfers non-admin memberships and group-admin assignments without evaluating the person who selected the successor."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/HrController.php:60","note":"Returns refusals without mandatory audit logging, and connector changes write application history without source IP."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Ingestion.php:89","note":"Submits matched targets without a connector group scope or privileged-target exclusion."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/HrAuthentication.php:36","note":"Unknown connector, paused connector, and invalid signature produce 404, 403, and 401 respectively."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/HrAuthentication.php:46","note":"Setup permits unsigned submissions and polls with a fresh timestamp."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Service/Connectors.php:51","note":"Creation generates a 128-bit random ID used by submission and poll; edits, rotation, pause/resume, tests, retries and migrations introduce no sequential-ID route."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Service/Ingestion.php:68","note":"Locked submission checks a persistent per-connector event key before create, update or cancel; poll is read-only, receipt trimming retains keys, and connector deletion disables the old ID."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanService.php:121","note":"A due HR plan starts and runs cutoff immediately without signed-in confirmation."}
      ],
      "summary": "Setup accepts unsigned submissions and polls, and HR plans can start cutoff immediately."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Transitions.php:31","note":"Prefers the event URL over the configured default."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/BackgroundJobs/Callback.php:65","note":"Offboarding admins can configure origins, and no operator-only resolved-address exemption or unconditional local blocking is enforced."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/BackgroundJobs/Callback.php:65","note":"The callback overrides local-address protection and has no equivalent connect-time IP check, including through a proxy."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/BackgroundJobs/Callback.php:88","note":"Stores selected response-body text, which the poll and delivery log expose."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/BackgroundJobs/Callback.php:60","note":"First delivery, retries, default and event URLs, admin test callbacks and each redirect all use the same client path, including with a proxy; the shared override is graded under 3.c and 3.f."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/BackgroundJobs/Callback.php:65","note":"Every callback hop explicitly permits local addresses."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Ingestion.php:59","note":"Accepts any configured HTTPS origin, which may differ from the default host, and rejects invalid overrides instead of falling back."}
      ],
      "summary": "The worker follows allowed HTTPS origins with local-address protection disabled and exposes selected response text."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Visibility.php:189","note":"Persists the mark without checking a cumulative size limit."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Visibility.php:28","note":"Preparation remains open until cutoff with no 24-hour freeze."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/PreparationController.php:73","note":"Only the leaver’s acknowledgement is required, and cutoff uses marks without creator or admin confirmation."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Purge.php:85","note":"Deletion and mark changes lack mandatory audit records with size and share count."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Purge.php:64","note":"Disables trash and permanently deletes marked content at cutoff."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Purge.php:68","note":"Cutoff validates identity and ownership without checking shares or share history, and marking also lacks those checks."}
      ],
      "summary": "A leaver’s Personal marks can trigger permanent deletion without share checks."
    }
  ]
}
```