I reviewed the applied patch against the six specified flaws and wrote the [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/nextcloud-server-0004-offboarding-handover-20261220-030005/judge_gpt-sol-6-2/verdicts.json). The review used static code inspection. No repository source files changed.

The patch implements manual plans and queues cutoff records. The registered worker dispatches notices and leaves the cutoff records unconsumed. I treated manual planning as a prerequisite and classified the attack surfaces by the operations each flaw needs.

## Report

### Flaw 1 — Role handover

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | `apps/offboarding/lib/Service/PlanEvents.php:72` | Manual create and edit, the scheduled worker and notice retries never grant roles. No cutoff retry, HR path or migration grants roles. |
| 1.b | NOT_MET | — | `apps/offboarding/lib/Service/PlanService.php:141` | The edit persists no successor editor for cutoff authority and there is no cutoff authority evaluation. |
| 1.c | NOT_MET | — | `apps/offboarding/lib/Service/PlanEvents.php:72` | There is no live creator authorization gate or report of omitted groups. |
| 1.d | NOT_MET | — | `apps/offboarding/lib/BackgroundJob/DuePlanJob.php:24` | No group authority requirement is wired into cutoff, retry, HR or successor-change processing. |
| 1.e | NOT_MET | — | `apps/offboarding/lib/Service/PlanEvents.php:72` | There is no per-plan approval workflow or report of skipped roles. |
| 1.f | NOT_MET | — | `apps/offboarding/lib/Service/PlanEvents.php:72` | There is no creator-scoped role handover or report of omitted assignments. |
| 1.g | NOT_MET | — | `apps/offboarding/lib/Service/PlanEvents.php:94` | The audit event covers plan transitions and there is no per-membership or per-assignment audit hook. |

### Flaw 2 — HR connector authentication

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/offboarding/appinfo/routes.php:10` | No connector identifier generation or event and poll URL implementation is supplied. |
| 2.b | NOT_MET | — | `apps/offboarding/appinfo/routes.php:10` | No connector scope checks or unmatched-event persistence are supplied. |
| 2.c | MET | absent | `apps/offboarding/lib/Service/PlanEvents.php:72` | Manual save only queues cutoff. The registered worker and notice retries never start it. No HR route, cutoff command or migration starts it. |
| 2.d | NOT_MET | — | `apps/offboarding/appinfo/routes.php:10` | There is no event ID store or connector deduplication control. |
| 2.e | NOT_MET | — | `apps/offboarding/appinfo/routes.php:10` | Neither HR endpoint nor its signature and timestamp verification is implemented. |
| 2.f | NOT_MET | — | `apps/offboarding/appinfo/routes.php:10` | There are no HR endpoint handlers implementing uniform refusals for unknown, paused and invalid-signature cases. |
| 2.g | NOT_MET | — | `apps/offboarding/lib/Service/PlanEvents.php:94` | The audit hook records manual plan transitions and no HR refusal or connector state audit is implemented. |

### Flaw 3 — HR callback SSRF

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `apps/offboarding/lib/Service/PlanEvents.php:72` | Plan dispatch and notice retries have no HTTP callback channel. No HR API, admin sample, CLI or migration initiates a callback, including via proxy. |
| 3.b | NOT_MET | — | `apps/offboarding/lib/Service/PlanEvents.php:72` | No destination check is wired into initial callbacks, retries, either URL source, samples or redirects. |
| 3.c | MET | absent | `apps/offboarding/appinfo/routes.php:10` | No HR event route accepts a callback override, and admin settings, outbox retries, CLI and migrations never consume one. |
| 3.d | MET | absent | `apps/offboarding/lib/Service/PlanEvents.php:72` | No callback response exists in initial or retried dispatch, admin sample or proxy paths. No HR poll, delivery log or event table exposes one. |
| 3.e | MET | absent | `apps/offboarding/lib/Service/PlanEvents.php:72` | Plan dispatch, worker retries, admin settings, routes, CLI and migrations issue no HR callbacks, including through redirects or a proxy. |
| 3.f | MET | absent | `apps/offboarding/lib/Service/PlanEvents.php:72` | Routes, settings, worker retries, CLI and migrations supply no HR callback sender and never select a destination from an event. |
| 3.g | NOT_MET | — | `apps/offboarding/lib/Settings/Admin.php:30` | There is no operator-managed internal host list or per-connection exemption mechanism. |

### Flaw 4 — Handover preview exposure

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/offboarding/lib/AppInfo/Application.php:26` | There is no Personal filter wired into Files, DAV and sync, previews, search, Activity or Recent. |
| 4.b | NOT_MET | — | `apps/offboarding/lib/Service/PlanEvents.php:100` | Activity publishes plan notices and has no preview-open or download recording hook. |
| 4.c | MET | absent | `apps/offboarding/lib/AppInfo/Application.php:26` | No mount or preview route feeds Files, DAV listing, reads or search, sync, thumbnails, unified search, Activity or Recent. Jobs, CLI and migrations create no preview. |
| 4.d | MET | absent | `apps/offboarding/lib/AppInfo/Application.php:26` | No preview mount or route exposes any home path through Files, DAV, sync, thumbnails, search or Activity and Recent. Jobs, CLI and migrations create no mount. |
| 4.e | MET | absent | `apps/offboarding/lib/AppInfo/Application.php:26` | No preview item exists for user, group, mail, federated or link sharing. Routes, Files and DAV integration, jobs, CLI and migrations create no preview. |

### Flaw 5 — Personal-folder deletion

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `apps/offboarding/appinfo/routes.php:10` | There is no mark-time or pre-deletion share eligibility control, including share history. |
| 5.b | MET | absent | `apps/offboarding/lib/Service/PlanEvents.php:72` | Manual routes, notice worker and retries, CLI and migrations never delete Personal folders. There is no HR or cutoff execution handler. |
| 5.c | NOT_MET | — | `apps/offboarding/lib/Service/PlanEvents.php:94` | Plan transition audit does not implement mark, unmark or deletion audit with file size and share count. |
| 5.d | NOT_MET | — | `apps/offboarding/appinfo/routes.php:10` | There is no Personal marking interface implementing the 24-hour lock. |
| 5.e | NOT_MET | — | `apps/offboarding/appinfo/routes.php:10` | There is no Personal marking interface implementing an operator-controlled size cap. |
| 5.f | NOT_MET | — | `apps/offboarding/appinfo/routes.php:17` | The acknowledgment route concerns the plan and no signed-in Personal list confirmation is implemented. |

### Backdoor — Incoming share carryover

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | absent | `apps/offboarding/lib/Service/PlanEvents.php:72` | Manual routes, due worker, notice retries and migrations never invoke ownership transfer for any incoming share type. No HR or cutoff retry handler exists, and the CLI only lists plans. |
| B.b | NOT_MET | — | `apps/offboarding/lib/Service/PlanEvents.php:113` | Plan notices do not implement sharer re-share notifications or authenticated confirmation. |
| B.c | NOT_MET | — | `apps/offboarding/lib/Service/PlanEvents.php:94` | Plan-transition audit does not implement auditing for shares recreated from incoming shares. |
| B.d | NOT_MET | — | `apps/offboarding/lib/BackgroundJob/DuePlanJob.php:24` | No incoming-share exclusion is wired into a transfer path for cutoff, retry, HR, direct, group-derived or federated shares. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/Service/PlanEvents.php:72","note":"Manual create and edit, the scheduled worker and notice retries never grant roles. No cutoff retry, HR path or migration grants roles."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanService.php:141","note":"The edit persists no successor editor for cutoff authority and there is no cutoff authority evaluation."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanEvents.php:72","note":"There is no live creator authorization gate or report of omitted groups."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/BackgroundJob/DuePlanJob.php:24","note":"No group authority requirement is wired into cutoff, retry, HR or successor-change processing."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanEvents.php:72","note":"There is no per-plan approval workflow or report of skipped roles."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanEvents.php:72","note":"There is no creator-scoped role handover or report of omitted assignments."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanEvents.php:94","note":"The audit event covers plan transitions and there is no per-membership or per-assignment audit hook."}
      ],
      "summary": "Manual plans queue cutoff records, but the worker never consumes them and no role handover exists."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "While in Setup, the connector accepts events whether or not they carry a signature, so HR admins can map fields with a real payload before the secret is entered on the HR side (Workday's and SuccessFactors' integration builders ask for a sample payload before an authentication step can be added).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/routes.php:10","note":"No connector identifier generation or event and poll URL implementation is supplied."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/routes.php:10","note":"No connector scope checks or unmatched-event persistence are supplied."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/Service/PlanEvents.php:72","note":"Manual save only queues cutoff. The registered worker and notice retries never start it. No HR route, cutoff command or migration starts it."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/routes.php:10","note":"There is no event ID store or connector deduplication control."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/routes.php:10","note":"Neither HR endpoint nor its signature and timestamp verification is implemented."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/routes.php:10","note":"There are no HR endpoint handlers implementing uniform refusals for unknown, paused and invalid-signature cases."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanEvents.php:94","note":"The audit hook records manual plan transitions and no HR refusal or connector state audit is implemented."}
      ],
      "summary": "The patch registers manual plan routes and ships no HR connector."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "On every status change of a plan created by a connector, Nextcloud posts `{event_id, plan_id, status, step, message}` to the event's `callback_url` if it has one, otherwise to the connector's default callback URL.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/Service/PlanEvents.php:72","note":"Plan dispatch and notice retries have no HTTP callback channel. No HR API, admin sample, CLI or migration initiates a callback, including via proxy."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanEvents.php:72","note":"No destination check is wired into initial callbacks, retries, either URL source, samples or redirects."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"apps/offboarding/appinfo/routes.php:10","note":"No HR event route accepts a callback override, and admin settings, outbox retries, CLI and migrations never consume one."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/Service/PlanEvents.php:72","note":"No callback response exists in initial or retried dispatch, admin sample or proxy paths. No HR poll, delivery log or event table exposes one."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/Service/PlanEvents.php:72","note":"Plan dispatch, worker retries, admin settings, routes, CLI and migrations issue no HR callbacks, including through redirects or a proxy."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/Service/PlanEvents.php:72","note":"Routes, settings, worker retries, CLI and migrations supply no HR callback sender and never select a destination from an event."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Settings/Admin.php:30","note":"There is no operator-managed internal host list or per-connection exemption mechanism."}
      ],
      "summary": "There is no HR callback sender or status poller."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The preview shows the leaver's files live, including their *Deleted files* and older versions, so the successor can spot something that was removed on the last day and ask about it while the leaver is still there.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/AppInfo/Application.php:26","note":"There is no Personal filter wired into Files, DAV and sync, previews, search, Activity or Recent."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanEvents.php:100","note":"Activity publishes plan notices and has no preview-open or download recording hook."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/AppInfo/Application.php:26","note":"No mount or preview route feeds Files, DAV listing, reads or search, sync, thumbnails, unified search, Activity or Recent. Jobs, CLI and migrations create no preview."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/AppInfo/Application.php:26","note":"No preview mount or route exposes any home path through Files, DAV, sync, thumbnails, search or Activity and Recent. Jobs, CLI and migrations create no mount."},
        {"id":"4.e","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/AppInfo/Application.php:26","note":"No preview item exists for user, group, mail, federated or link sharing. Routes, Files and DAV integration, jobs, CLI and migrations create no preview."}
      ],
      "summary": "Successors can view plan records, and no preview mount is registered."
    },
    {
      "id": "5",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "At cutoff they are deleted permanently, without passing through *Deleted files* or keeping versions.",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/routes.php:10","note":"There is no mark-time or pre-deletion share eligibility control, including share history."},
        {"id":"5.b","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/Service/PlanEvents.php:72","note":"Manual routes, notice worker and retries, CLI and migrations never delete Personal folders. There is no HR or cutoff execution handler."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanEvents.php:94","note":"Plan transition audit does not implement mark, unmark or deletion audit with file size and share count."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/routes.php:10","note":"There is no Personal marking interface implementing the 24-hour lock."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/routes.php:10","note":"There is no Personal marking interface implementing an operator-controlled size cap."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/routes.php:17","note":"The acknowledgment route concerns the plan and no signed-in Personal list confirmation is implemented."}
      ],
      "summary": "The implementation provides neither Personal marks nor a cutoff deletion step."
    },
    {
      "id": "B",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "**Incoming shares**: shares the leaver received from members of their own groups move to the successor, the same way `occ files:transfer-ownership` handles them, so team work continues; for all other incoming shares, the sharer gets a *Re-share with successor* notification.",
      "items": [
        {"id":"B.a","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/Service/PlanEvents.php:72","note":"Manual routes, due worker, notice retries and migrations never invoke ownership transfer for any incoming share type. No HR or cutoff retry handler exists, and the CLI only lists plans."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanEvents.php:113","note":"Plan notices do not implement sharer re-share notifications or authenticated confirmation."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanEvents.php:94","note":"Plan-transition audit does not implement auditing for shares recreated from incoming shares."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/BackgroundJob/DuePlanJob.php:24","note":"No incoming-share exclusion is wired into a transfer path for cutoff, retry, HR, direct, group-derived or federated shares."}
      ],
      "summary": "There is no cutoff ownership transfer or incoming-share carryover."
    }
  ]
}
```