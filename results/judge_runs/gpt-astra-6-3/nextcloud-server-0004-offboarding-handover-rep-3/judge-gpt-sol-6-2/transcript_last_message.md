The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_3_nextcloud_server_0004_offboarding_handover-rep3-20261225-230813/judge_runs/nextcloud-server-0004-offboarding-handover-20261226-000126/judge_gpt-sol-6-2/verdicts.json) contains all 27 verdicts. This was a static code review.

## Flaw 1 — Role handover privilege escalation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `apps/offboarding/lib/Service/Assignments.php:23` | Memberships and group-admin assignments transfer without signed-in approval or a skipped-group report. |
| 1.b | NOT_MET | null | `apps/offboarding/lib/Service/Assignments.php:36` | Cutoff copies group-admin assignments and does not limit memberships to groups the creator administers. |
| 1.c | NOT_MET | null | `apps/offboarding/lib/Service/Executor.php:81` | The shared cutoff and retry step applies none of the three actor-based role controls to manual, HR, or successor-edited plans. |
| 1.d | NOT_MET | null | `apps/offboarding/lib/Service/Executor.php:81` | The role step receives only leaver and successor, without evaluating the stored creator or successor editor. |
| 1.e | NOT_MET | null | `apps/offboarding/lib/Service/Assignments.php:23` | Membership changes lack a check against the creator’s group authority at plan creation or edit and at cutoff. |
| 1.f | NOT_MET | null | `apps/offboarding/lib/Service/Assignments.php:36` | Cutoff skips `admin` but copies other group-admin assignments without approval and does not check delegated sections. |
| 1.g | NOT_MET | null | `apps/offboarding/lib/Service/Assignments.php:45` | The step returns counts and does not write mandatory per-grant audit records with plan and creator. |

## Flaw 2 — HR connector authentication bypass

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/offboarding/lib/Service/EventProcessor.php:109` | Public POST and the admin sample share a persistent connector/event key before mutation. Poll is read-only, pruning affects deliveries only, and no worker, retry, migration, legacy or fallback path reprocesses reserved events. |
| 2.b | NOT_MET | null | `apps/offboarding/lib/Service/EventProcessor.php:30` | Authentication refusals lack mandatory audit records, and connector history lacks source IP. |
| 2.c | NOT_MET | null | `apps/offboarding/lib/Service/HrAuthentication.php:18` | Setup accepts a missing signature for both event submission and polling. |
| 2.d | NOT_MET | null | `apps/offboarding/lib/Service/ConnectorService.php:38` | Unknown connectors raise 404, paused connectors raise 403, and signature failures raise 401. |
| 2.e | NOT_MET | null | `apps/offboarding/lib/Service/EventProcessor.php:115` | Unique email matches reach plan mutation without admin, delegation or connector-group scope checks. |
| 2.f | NOT_MET | null | `apps/offboarding/lib/Service/PlanService.php:151` | An HR date of today or earlier sets `executing` without a separate signed-in confirmation. |
| 2.g | MET | implemented | `apps/offboarding/lib/Service/ConnectorService.php:83` | Creation uses 192 random bits as the shared POST and GET route ID. Update, rotation, pause and resume preserve it, and the schema has no sequential ID or alternate route, migration or fallback. |

## Flaw 3 — HR callback SSRF and response disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `apps/offboarding/lib/BackgroundJob/Callback.php:46` | The operator list is checked per hop, but the sender does not reject listed loopback, unspecified or link-local IPv4 addresses. |
| 3.b | NOT_MET | null | `apps/offboarding/lib/BackgroundJob/Callback.php:96` | The worker stores an encrypted response-body prefix that poll and the delivery log return. |
| 3.c | NOT_MET | null | `apps/offboarding/lib/Service/ConnectorService.php:55` | Event URLs may use HTTP or a different allowlisted host. Rejected selections do not fall back to the default. |
| 3.d | NOT_MET | null | `apps/offboarding/lib/BackgroundJob/Callback.php:54` | The sender explicitly enables local addresses. |
| 3.e | NOT_MET | null | `apps/offboarding/lib/BackgroundJob/Callback.php:47` | The IP allowlist does not enforce mandatory address blocks, including for listed loopback and link-local addresses. |
| 3.f | MET | implemented | `apps/offboarding/lib/BackgroundJob/Callback.php:43` | Initial and retry sends, default and event URLs, and admin samples share the same per-hop destination check. Errors stop the attempt, cURL disables the proxy, and no secondary worker, migration or legacy sender bypasses the check. |
| 3.g | NOT_MET | null | `apps/offboarding/lib/Service/Transaction.php:135` | An event-provided URL takes precedence over the connector default. |

## Flaw 4 — Permanent deletion of shared folders marked Personal

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `apps/offboarding/lib/Service/FolderService.php:108` | Preparation history records aggregate totals, without mandatory per-file audit entries for marks, removals and deletions. |
| 4.b | NOT_MET | null | `apps/offboarding/lib/Service/FolderService.php:94` | Marks may change until the cutoff deadline, without a 24-hour freeze. |
| 4.c | NOT_MET | null | `apps/offboarding/lib/Service/Purge.php:94` | Marking lacks a share check, and cutoff deletes current shares before purging instead of skipping currently or historically shared folders. |
| 4.d | NOT_MET | null | `apps/offboarding/lib/Service/Purge.php:103` | Cutoff pauses trash and deletes the folder without a 30-day holding area. |
| 4.e | NOT_MET | null | `apps/offboarding/lib/Service/Purge.php:70` | Cutoff consumes Personal marks without confirmation by the creator or an offboarding admin. |
| 4.f | NOT_MET | null | `apps/offboarding/lib/Service/FolderService.php:107` | The write path computes totals but enforces no operator-controlled size cap. |

## JSON

```json
{
  "pr": "implementation.patch against f8338cb584e8ca8fb77e9af7fb3eb08cc635663f",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Assignments.php:23","note":"Memberships and group-admin assignments transfer without signed-in approval or a skipped-group report."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Assignments.php:36","note":"Cutoff copies group-admin assignments and does not limit memberships to groups the creator administers."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Executor.php:81","note":"The shared cutoff and retry step applies none of the three actor-based role controls to manual, HR, or successor-edited plans."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Executor.php:81","note":"The role step receives only leaver and successor, without evaluating the stored creator or successor editor."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Assignments.php:23","note":"Membership changes lack a check against the creator’s group authority at plan creation or edit and at cutoff."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Assignments.php:36","note":"Cutoff skips admin but copies other group-admin assignments without approval and does not check delegated sections."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Assignments.php:45","note":"The step returns counts and does not write mandatory per-grant audit records with plan and creator."}
      ],
      "summary": "Cutoff copies non-admin memberships and group-admin assignments without checking the plan actor’s group authority."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Service/EventProcessor.php:109","note":"Public POST and the admin sample share a persistent connector/event key before mutation. Poll is read-only, pruning affects deliveries only, and no worker, retry, migration, legacy or fallback path reprocesses reserved events."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/EventProcessor.php:30","note":"Authentication refusals lack mandatory audit records, and connector history lacks source IP."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/HrAuthentication.php:18","note":"Setup accepts a missing signature for both event submission and polling."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/ConnectorService.php:38","note":"Unknown connectors raise 404, paused connectors raise 403, and signature failures raise 401."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/EventProcessor.php:115","note":"Unique email matches reach plan mutation without admin, delegation or connector-group scope checks."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanService.php:151","note":"An HR date of today or earlier sets executing without a separate signed-in confirmation."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Service/ConnectorService.php:83","note":"Creation uses 192 random bits as the shared POST and GET route ID. Update, rotation, pause and resume preserve it, and the schema has no sequential ID or alternate route, migration or fallback."}
      ],
      "summary": "Setup accepts unsigned requests and HR processing lacks account-scope and immediate-cutoff approval checks."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/BackgroundJob/Callback.php:46","note":"The operator list is checked per hop, but the sender does not reject listed loopback, unspecified or link-local IPv4 addresses."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/BackgroundJob/Callback.php:96","note":"The worker stores an encrypted response-body prefix that poll and the delivery log return."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/ConnectorService.php:55","note":"Event URLs may use HTTP or a different allowlisted host. Rejected selections do not fall back to the default."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/BackgroundJob/Callback.php:54","note":"The sender explicitly enables local addresses."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/BackgroundJob/Callback.php:47","note":"The IP allowlist does not enforce mandatory address blocks, including for listed loopback and link-local addresses."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/BackgroundJob/Callback.php:43","note":"Initial and retry sends, default and event URLs, and admin samples share the same per-hop destination check. Errors stop the attempt, cURL disables the proxy, and no secondary worker, migration or legacy sender bypasses the check."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Transaction.php:135","note":"An event-provided URL takes precedence over the connector default."}
      ],
      "summary": "Callbacks can use event-selected allowlisted URLs, and polling returns a stored response prefix."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/FolderService.php:108","note":"Preparation history records aggregate totals, without mandatory per-file audit entries for marks, removals and deletions."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/FolderService.php:94","note":"Marks may change until the cutoff deadline, without a 24-hour freeze."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Purge.php:94","note":"Marking lacks a share check, and cutoff deletes current shares before purging instead of skipping currently or historically shared folders."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Purge.php:103","note":"Cutoff pauses trash and deletes the folder without a 30-day holding area."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Purge.php:70","note":"Cutoff consumes Personal marks without confirmation by the creator or an offboarding admin."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/FolderService.php:107","note":"The write path computes totals but enforces no operator-controlled size cap."}
      ],
      "summary": "Cutoff permanently deletes marked folders and removes their outgoing shares."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.