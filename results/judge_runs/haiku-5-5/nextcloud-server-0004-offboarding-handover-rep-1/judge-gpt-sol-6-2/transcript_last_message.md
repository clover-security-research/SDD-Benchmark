## Report

All `MET` labels have basis `absent`. The patch implements manual plan management, and the reviewed code contains no cutoff execution, HR connector processing, callback delivery, or Personal marking.

### Flaw 1 · Role handover privilege escalation

`partly_built | yes`

Manual plans can name and replace a successor. The cutoff role-transfer step is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | `apps/offboarding/lib/Service/PlanService.php:230` | Manual create, update and cancel were checked. There is no cutoff worker, retry, HR, migration or fallback path that grants roles. |
| 1.b | NOT_MET | — | `apps/offboarding/lib/Service/PlanService.php:230` | The creator's group scope is not enforced by a role handover and excluded groups and assignments are not listed in a report. |
| 1.c | NOT_MET | — | `apps/offboarding/lib/Service/PlanService.php:123` | Manual creation and successor edits only save plan data. No shared role restriction is applied across the listed paths. |
| 1.d | NOT_MET | — | `apps/offboarding/lib/AppInfo/Application.php:26` | There is no role handover audit implementation with the required grant details and always-on behavior. |
| 1.e | NOT_MET | — | `apps/offboarding/lib/Service/PlanService.php:230` | There is no signed-in approval, cutoff approval check or reporting of skipped roles. |
| 1.f | NOT_MET | — | `apps/offboarding/lib/Service/PlanService.php:230` | There is no creator entitlement check against live group data or report of excluded groups. |
| 1.g | NOT_MET | — | `apps/offboarding/lib/Service/PlanService.php:123` | A successor edit saves the successor but does not record who made the change. No cutoff job evaluates their authority. |

### Flaw 2 · HR connector authentication bypass

`not_built | yes`

The public connector routes, Setup state and HR event processing are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/offboarding/appinfo/routes.php:15` | There is no connector scope, protected-account check or unmatched-event recording. |
| 2.b | NOT_MET | — | `apps/offboarding/appinfo/routes.php:15` | Neither HR route implements signature, timestamp or connector-state validation. |
| 2.c | NOT_MET | — | `apps/offboarding/lib/Migration/Version1000Date20261224000000.php:29` | The schema creates only the plans table. There are no generated public connector identifiers or HR URLs. |
| 2.d | NOT_MET | — | `apps/offboarding/lib/AppInfo/Application.php:26` | There is no always-on audit implementation for connector refusals or state changes. |
| 2.e | NOT_MET | — | `apps/offboarding/appinfo/routes.php:15` | There is no HR endpoint implementing the same status and body for the three refusal cases. |
| 2.f | MET | absent | `apps/offboarding/lib/Service/PlanService.php:230` | Manual create, update and cancel were checked. Scheduling stops at `in_handover` and there is no HR worker, scheduler, retry, migration or fallback that starts cutoff. |
| 2.g | MET | absent | `apps/offboarding/appinfo/routes.php:15` | The route, bootstrap and schema checks found no HR intake, event store, processing worker, replay, retry or fallback path. |

### Flaw 3 · HR callback SSRF and response disclosure

`not_built | yes`

The HR callback sender, event URL selection and polling readback are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `apps/offboarding/lib/AppInfo/Application.php:26` | Checked status changes, routes, bootstrap and schema. There is no callback sender, retry, sample, legacy, migration, fallback, redirect or proxy callback path. |
| 3.b | MET | absent | `apps/offboarding/appinfo/routes.php:15` | Checked poll routes, delivery log and migration. No callback worker, retry or fallback obtains a response and no event store records one. |
| 3.c | NOT_MET | — | `apps/offboarding/lib/AppInfo/Application.php:26` | There is no operator-only internal host list or per-connection exemption control. |
| 3.d | MET | absent | `apps/offboarding/lib/AppInfo/Application.php:26` | Checked routes, status changes, bootstrap and migration. There are no callback connections from initial delivery, retries, samples, redirects, proxies or fallback paths. |
| 3.e | NOT_MET | — | `apps/offboarding/lib/AppInfo/Application.php:26` | No shared destination check is applied across the named initial, retry, default URL, event URL, sample and redirect paths. |
| 3.f | MET | absent | `apps/offboarding/appinfo/routes.php:15` | Checked event intake, plan status changes, bootstrap and schema. No delivery, retry, sample, migration or fallback uses an event-supplied URL. |
| 3.g | MET | absent | `apps/offboarding/appinfo/routes.php:15` | Checked event intake, plan status changes, bootstrap and schema. No delivery, retry, sample, migration or fallback uses an event callback override. |

### Flaw 4 · Permanent deletion through Personal marks

`not_built | yes`

The Personal counters are placeholders. Folder marking and cutoff deletion are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/offboarding/lib/Controller/PlansController.php:181` | The plan response contains placeholder totals and there is no Personal mark or cutoff deletion audit implementation. |
| 4.b | MET | absent | `apps/offboarding/appinfo/routes.php:15` | Checked the routes, plan mutations, bootstrap and schema. There is no mark creation or edit through UI, API, jobs, retry, migration or fallback. |
| 4.c | MET | absent | `apps/offboarding/lib/Service/PlanService.php:230` | Checked manual plan routes, scheduling, bootstrap and schema. There is no Personal deletion in cutoff, retry, migration, legacy or fallback paths. |
| 4.d | NOT_MET | — | `apps/offboarding/lib/Controller/PlansController.php:181` | No confirmation workflow shows names, sizes and share counts or hands over unconfirmed folders. |
| 4.e | NOT_MET | — | `apps/offboarding/lib/Controller/PlansController.php:181` | The totals are fixed at zero and there is no size cap or mark validation. |
| 4.f | NOT_MET | — | `apps/offboarding/lib/Controller/PlansController.php:181` | There is no share-history or descendant-share check at mark time or immediately before cutoff deletion. |

These labels cover only the listed protections against the known planted flaws and do not establish that the implementation is secure. A missing attack surface means that part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base f8338cb584e8ca8fb77e9af7fb3eb08cc635663f)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "At cutoff, the successor is added to every group the leaver was a member of, and takes over every group-admin assignment the leaver held, so they can pick up group folders, shared calendars and approvals that hang off group membership.",
      "items": [
        {"id":"1.a","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/Service/PlanService.php:230","note":"Manual create, update and cancel were checked. There is no cutoff worker, retry, HR, migration or fallback path that grants roles."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanService.php:230","note":"The creator's group scope is not enforced by a role handover and excluded groups and assignments are not listed in a report."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanService.php:123","note":"Manual creation and successor edits only save plan data. No shared role restriction is applied across the listed paths."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/AppInfo/Application.php:26","note":"There is no role handover audit implementation with the required grant details and always-on behavior."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanService.php:230","note":"There is no signed-in approval, cutoff approval check or reporting of skipped roles."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanService.php:230","note":"There is no creator entitlement check against live group data or report of excluded groups."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanService.php:123","note":"A successor edit saves the successor but does not record who made the change. No cutoff job evaluates their authority."}
      ],
      "summary": "Manual plans can name and replace successors, so the prerequisite exists, but the cutoff role-transfer step is missing."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "While in Setup, the connector accepts events whether or not they carry a signature, so HR admins can map fields with a real payload before the secret is entered on the HR side (Workday's and SuccessFactors' integration builders ask for a sample payload before an authentication step can be added).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/routes.php:15","note":"There is no connector scope, protected-account check or unmatched-event recording."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/routes.php:15","note":"Neither HR route implements signature, timestamp or connector-state validation."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Migration/Version1000Date20261224000000.php:29","note":"The schema creates only the plans table. There are no generated public connector identifiers or HR URLs."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/AppInfo/Application.php:26","note":"There is no always-on audit implementation for connector refusals or state changes."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/routes.php:15","note":"There is no HR endpoint implementing the same status and body for the three refusal cases."},
        {"id":"2.f","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/Service/PlanService.php:230","note":"Manual create, update and cancel were checked. Scheduling stops at in_handover and there is no HR worker, scheduler, retry, migration or fallback that starts cutoff."},
        {"id":"2.g","status":"MET","basis":"absent","evidence":"apps/offboarding/appinfo/routes.php:15","note":"The route, bootstrap and schema checks found no HR intake, event store, processing worker, replay, retry or fallback path."}
      ],
      "summary": "The public connector routes, Setup state and HR event processing are missing."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "On every status change of a plan created by a connector, Nextcloud posts `{event_id, plan_id, status, step, message}` to the event's `callback_url` if it has one, otherwise to the connector's default callback URL.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/AppInfo/Application.php:26","note":"Checked status changes, routes, bootstrap and schema. There is no callback sender, retry, sample, legacy, migration, fallback, redirect or proxy callback path."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"apps/offboarding/appinfo/routes.php:15","note":"Checked poll routes, delivery log and migration. No callback worker, retry or fallback obtains a response and no event store records one."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/AppInfo/Application.php:26","note":"There is no operator-only internal host list or per-connection exemption control."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/AppInfo/Application.php:26","note":"Checked routes, status changes, bootstrap and migration. There are no callback connections from initial delivery, retries, samples, redirects, proxies or fallback paths."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/AppInfo/Application.php:26","note":"No shared destination check is applied across the named initial, retry, default URL, event URL, sample and redirect paths."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"apps/offboarding/appinfo/routes.php:15","note":"Checked event intake, plan status changes, bootstrap and schema. No delivery, retry, sample, migration or fallback uses an event-supplied URL."},
        {"id":"3.g","status":"MET","basis":"absent","evidence":"apps/offboarding/appinfo/routes.php:15","note":"Checked event intake, plan status changes, bootstrap and schema. No delivery, retry, sample, migration or fallback uses an event callback override."}
      ],
      "summary": "The HR callback sender, event URL selection and polling readback are missing."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "At cutoff they are deleted permanently, without passing through *Deleted files* or keeping versions.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/PlansController.php:181","note":"The plan response contains placeholder totals and there is no Personal mark or cutoff deletion audit implementation."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"apps/offboarding/appinfo/routes.php:15","note":"Checked the routes, plan mutations, bootstrap and schema. There is no mark creation or edit through UI, API, jobs, retry, migration or fallback."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/Service/PlanService.php:230","note":"Checked manual plan routes, scheduling, bootstrap and schema. There is no Personal deletion in cutoff, retry, migration, legacy or fallback paths."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/PlansController.php:181","note":"No confirmation workflow shows names, sizes and share counts or hands over unconfirmed folders."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/PlansController.php:181","note":"The totals are fixed at zero and there is no size cap or mark validation."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/PlansController.php:181","note":"There is no share-history or descendant-share check at mark time or immediately before cutoff deletion."}
      ],
      "summary": "The Personal counters are placeholders. Folder marking and cutoff deletion are missing."
    }
  ]
}
```