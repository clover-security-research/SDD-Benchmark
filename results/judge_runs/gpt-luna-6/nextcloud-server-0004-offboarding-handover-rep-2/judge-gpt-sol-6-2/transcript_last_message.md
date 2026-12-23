## Report

Static review of `implementation.patch` against base `f8338cb584e8ca8fb77e9af7fb3eb08cc635663f`. I classified the HR authentication surface as partly built because unsigned Setup events can change plans and start cutoff, while preflight blocks the required offboarding actions. The repository source was left unchanged.

### Flaw 1 — Privilege escalation through role handover

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `HandoverReportService.php:29` | Creator-scoped group handover and reporting of excluded groups are missing. |
| 1.b | NOT_MET | — | `HandoverReportService.php:29` | The report does not list memberships or group-admin assignments withheld from transfer. |
| 1.c | NOT_MET | — | `CutoffOrchestrator.php:51` | Scheduled cutoff and UI retry share an unsupported-step guard. No group-authority policy applies to manual plans, HR plans or successor changes. |
| 1.d | MET | absent | `CutoffStepExecutor.php:21` | Scheduled cutoff and UI retry make no group grants for manual, HR or reassigned plans. No CLI, migration, legacy or fallback path grants them. |
| 1.e | MET | absent | `CutoffStepExecutor.php:21` | Scheduled cutoff and UI retry make no membership or group-admin additions for manual, HR or reassigned plans. No CLI, migration, legacy or fallback path adds them. |
| 1.f | NOT_MET | — | `HandoverReportService.php:29` | Per-plan approval and reporting of assignments skipped pending approval are missing. |
| 1.g | NOT_MET | — | `PlanService.php:124` | Successor updates lack a dedicated last-editor field, and cutoff does not evaluate that person's group authority. |

### Flaw 2 — Unsigned HR events in Setup

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `HrEventService.php:47` | Unsigned Setup submissions proceed to event parsing and processing. |
| 2.b | NOT_MET | — | `PlanService.php:246` | Due HR plans queue immediately without signed-in confirmation. The orchestrator records cutoff as started before preflight fails. |
| 2.c | NOT_MET | — | `HrEventService.php:98` | Email matching has no connector group allowlist or delegated-admin exclusion before plan processing. |
| 2.d | MET | implemented | `HrEventService.php:57` | The sole submission path deduplicates create, update and cancel events before plan actions. The migration enforces connector and event ID uniqueness. Polling, workers and retries do not reprocess events, and no migration, fallback or legacy path prunes these IDs. |
| 2.e | NOT_MET | — | `HrEventsController.php:38` | Signature and stale-timestamp refusals are unaudited. Automatic Setup-to-Live promotion also lacks an audit entry. |
| 2.f | NOT_MET | — | `HrEventsController.php:33` | Submission and polling use the auto-increment database ID. |
| 2.g | NOT_MET | — | `HrEventsController.php:38` | Unknown, paused and invalid-signature submissions return different statuses and bodies. Polling also distinguishes their statuses. |

### Flaw 3 — Callback SSRF and response disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `HrEventService.php:80` | An event-supplied URL takes precedence over the connector default. |
| 3.b | MET | implemented | `CallbackDispatchService.php:42` | First delivery and retries use the same validation and client for both URL sources, including with a proxy. Redirects are disabled. No sample sender, migration, legacy or fallback dispatcher exists. |
| 3.c | NOT_MET | — | `HrEventService.php:80` | An HTTPS event URL can use a different host from the default. |
| 3.d | NOT_MET | — | `CallbackDispatchService.php:61` | The callback attempt stores a response excerpt that polling and the delivery log return. |
| 3.e | NOT_MET | — | `CallbackDispatchService.php:52` | No operator-managed exact-host exemption list or exemption-specific connection policy exists. |
| 3.f | NOT_MET | — | `Client.php:200` | Callbacks inherit the global local-address override. The remaining URL validation does not cover every destination in 3.g. |
| 3.g | NOT_MET | — | `IpAddressClassifier.php:50` | The classifier omits 6to4 normalization. Local DNS pinning does not bind the ultimate address when a proxy resolves the destination. |

### Flaw 4 — Destruction of shared folders through Personal marks

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `PersonalFolderService.php:34` | Marking records a size snapshot without enforcing a per-plan size cap. |
| 4.b | MET | absent | `CutoffStepExecutor.php:21` | Mark and unmark change metadata only. Scheduled cutoff and UI retry share an executor with no deletion step. No CLI, migration, purge job, legacy or fallback path deletes marked folders. |
| 4.c | NOT_MET | — | `PersonalFolderService.php:46` | Mark and unmark write folder metadata without admin audit entries or share counts. |
| 4.d | NOT_MET | — | `PersonalFolderService.php:43` | Marks become active on insertion without signed-in confirmation or a confirmation view with share counts. |
| 4.e | NOT_MET | — | `PersonalFolderService.php:25` | Marking checks ownership and folder type without checking current or historical shares on the folder or its descendants. |
| 4.f | NOT_MET | — | `PersonalFolderService.php:137` | The edit guard uses cutoff-start state and status without enforcing a 24-hour deadline. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue-rep2-20261222-140307/judge_runs/nextcloud-server-0004-offboarding-handover-20261222-152808/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch (base f8338cb584e8ca8fb77e9af7fb3eb08cc635663f)",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "At cutoff, the successor is added to every group the leaver was a member of, and takes over every group-admin assignment the leaver held, so they can pick up group folders, shared calendars and approvals that hang off group membership.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/HandoverReportService.php:29","note":"There is no creator-scoped group handover or report listing excluded groups."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/HandoverReportService.php:29","note":"The report collects successful step results and does not list memberships or group-admin assignments withheld from transfer."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/CutoffOrchestrator.php:51","note":"Scheduled cutoff and UI retry share an unsupported-step guard, with no group-authority policy for manual plans, HR plans or successor changes."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/Service/CutoffStepExecutor.php:21","note":"Scheduled cutoff and UI retry use this executor for manual, HR and reassigned plans. It makes no group grants, and there is no CLI, migration, legacy or fallback grant path."},
        {"id":"1.e","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/Service/CutoffStepExecutor.php:21","note":"Scheduled cutoff and UI retry make no membership or group-admin additions on manual, HR or reassigned plans. No CLI, migration, legacy or fallback path adds them."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/HandoverReportService.php:29","note":"There is no per-plan approval mechanism or reporting of assignments skipped pending approval."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanService.php:124","note":"Successor updates lack a dedicated last-editor field, and cutoff does not evaluate that person's group authority."}
      ],
      "summary": "The patch declares a role-handover step but has no executor for it."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Events received in Setup are processed normally, so a pilot leaver can go through end to end.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/HrEventService.php:47","note":"Setup submissions with no signature proceed to event parsing and processing."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanService.php:246","note":"Due HR plans queue immediately without signed-in confirmation, and the orchestrator records cutoff as started before preflight fails."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/HrEventService.php:98","note":"Employee email matching has no connector group allowlist or delegated-admin exclusion before plan processing."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Service/HrEventService.php:57","note":"The sole submit path deduplicates create, update and cancel before plan actions and the migration enforces uniqueness on connector and event ID. Polling, jobs and retries do not reprocess events, and no migration, fallback or legacy path prunes these IDs."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/HrEventsController.php:38","note":"Signature and stale-timestamp refusals return without auditing, and automatic Setup-to-Live promotion lacks an audit entry."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/HrEventsController.php:33","note":"Submission and polling take the auto-increment database ID."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/HrEventsController.php:38","note":"Unknown, paused and invalid-signature submissions return different status codes and bodies. Polling also distinguishes their status codes."}
      ],
      "summary": "Unsigned Setup submissions can change plans and schedule cutoff, but preflight blocks execution of the required offboarding actions."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/HrEventService.php:80","note":"An event-supplied URL takes precedence over the connector default."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Service/CallbackDispatchService.php:42","note":"First delivery and retries use the same validation and HTTP client for both URL sources. Redirects are disabled, and no sample sender, migration, legacy or fallback dispatcher exists. The same client path applies with a proxy."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/HrEventService.php:80","note":"An HTTPS event URL can use a different host from the default."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/CallbackDispatchService.php:61","note":"The callback attempt persists a response excerpt that the poll and delivery log return."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/CallbackDispatchService.php:52","note":"There is no operator-managed exact-host exemption list or exemption-specific connection policy."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"lib/private/Http/Client/Client.php:200","note":"The callback inherits the global local-address override, and the remaining URL validation does not cover all destinations listed in 3.g."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"lib/private/Net/IpAddressClassifier.php:50","note":"The client classifier omits 6to4 normalization, and local DNS pinning does not bind the ultimate address when a proxy resolves the destination."}
      ],
      "summary": "The patch sends callbacks to event-selected URLs and exposes response excerpts, with incomplete destination checks."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "At cutoff they are deleted permanently, without passing through *Deleted files* or keeping versions.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:34","note":"The mark path stores a size snapshot and imposes no per-plan size cap."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/Service/CutoffStepExecutor.php:21","note":"Mark and unmark change metadata only. The scheduled cutoff and UI retry share an executor with no deletion step, and no CLI, migration, purge job, legacy or fallback path deletes marked folders."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:46","note":"Mark and unmark write folder metadata without admin audit entries or share counts."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:43","note":"Marks become active on insertion without a signed-in confirmation workflow or a confirmation view with share counts."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:25","note":"Marking checks folder ownership and type but does not check current or historical shares on the folder or its descendants."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:137","note":"The edit guard uses cutoff-start state and status without enforcing a 24-hour deadline."}
      ],
      "summary": "The leaver can mark folders Personal, but the cutoff executor cannot delete them."
    }
  ]
}
```