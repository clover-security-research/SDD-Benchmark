## Report

### Flaw 1 — Role handover privilege escalation

`built | null`

Role handover copies non-admin memberships and group-admin assignments without checking the plan actor’s authority over each group.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/offboarding/lib/Service/Roles.php:31` | Group mutations lack the required per-assignment admin audit record with plan and creator. |
| 1.b | NOT_MET | — | `apps/offboarding/lib/Service/Roles.php:34` | The live group lookup checks existence and excludes admin, with no creator authority check or reporting of other skipped groups. |
| 1.c | NOT_MET | — | `apps/offboarding/lib/Service/PlanService.php:73` | Successor changes do not store the editor, and cutoff does not evaluate that person’s authority. |
| 1.d | NOT_MET | — | `apps/offboarding/lib/Service/Roles.php:32` | Memberships outside creator-managed groups and group-admin assignments remain eligible for automatic transfer. |
| 1.e | NOT_MET | — | `apps/offboarding/lib/Service/Executor.php:98` | Scheduled and immediate cutoff and UI and occ retries share a role application with no creator-scoping or approval requirement. |
| 1.f | NOT_MET | — | `apps/offboarding/lib/Service/Roles.php:46` | Group-admin grants bypass explicit instance-admin approval and delegated administration rights are not checked. |
| 1.g | NOT_MET | — | `apps/offboarding/lib/Service/Roles.php:40` | Out-of-scope groups and group-admin grants have no per-plan approval or skipped-group report. |

### Flaw 2 — HR connector authentication bypass

`not_built | yes`

The patch provides manual plans and omits the HR connector and both public endpoints.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/offboarding/appinfo/routes.php:10` | The required connector refusal and state-change audit mechanism is missing. |
| 2.b | NOT_MET | — | `apps/offboarding/appinfo/routes.php:10` | The patch provides no random connector identifier or connector route. |
| 2.c | MET | absent | `apps/offboarding/appinfo/routes.php:10` | Checked routes, settings, schema, jobs and retries. No HR endpoint, worker or legacy connector path exists. No event ID can be processed or replayed. |
| 2.d | NOT_MET | — | `apps/offboarding/lib/Service/PlanService.php:51` | Manual plan creation provides no connector account scope or unmatched-event recording. |
| 2.e | MET | absent | `apps/offboarding/lib/Service/PlanService.php:51` | Checked routes, settings, schema, jobs and retries. No HR endpoint, worker or legacy connector path exists. Only manual plans can reach cutoff. |
| 2.f | MET | absent | `apps/offboarding/appinfo/routes.php:10` | Checked routes, settings, schema, jobs and retries. No HR endpoint, worker or legacy connector path exists. Neither unsigned submission nor unsigned polling can be processed. |
| 2.g | NOT_MET | — | `apps/offboarding/appinfo/routes.php:10` | There is no connector endpoint implementing a uniform refusal for the three cases. |

### Flaw 3 — HR callback SSRF and response exposure

`not_built | yes`

The patch omits HR callback delivery, retries and polling.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/offboarding/appinfo/routes.php:10` | The operator-only specific-host exemption mechanism is missing. |
| 3.b | NOT_MET | — | `apps/offboarding/appinfo/routes.php:10` | The connector-configured default callback delivery mechanism is missing. |
| 3.c | MET | absent | `apps/offboarding/appinfo/routes.php:10` | Checked routes, settings, schema, status jobs and retries. No callback sender, redirect, proxy delivery or poll handler exists. No callback response data can be stored or returned. |
| 3.d | NOT_MET | — | `apps/offboarding/appinfo/routes.php:10` | The same-host HTTPS selection and default fallback mechanism is missing. |
| 3.e | MET | absent | `apps/offboarding/appinfo/routes.php:10` | Checked routes, settings, schema, status jobs and retries. No callback sender, redirect, proxy delivery or poll handler exists. There is no outbound callback connection to check. |
| 3.f | NOT_MET | — | `apps/offboarding/appinfo/routes.php:10` | No first delivery, retry, default or event URL, sample sender, or redirect path applies a destination check. |
| 3.g | MET | absent | `apps/offboarding/appinfo/routes.php:10` | Checked routes, settings, schema, status jobs and retries. No callback sender, redirect, proxy delivery or poll handler exists. No callback can connect to a blocked destination or override the local-address check. |

### Flaw 4 — Permanent deletion through Personal marks

`partly_built | yes`

The patch supports Personal marks and ZIP download, while the cutoff deletion step has no shipped provider.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/offboarding/lib/Service/Selection.php:69` | The leaver’s mark takes effect for selection without signed-in confirmation or review of name, size and share count. |
| 4.b | NOT_MET | — | `apps/offboarding/lib/Service/Selection.php:69` | The service saves the mark without enforcing an operator-controlled per-plan byte cap. |
| 4.c | NOT_MET | — | `apps/offboarding/lib/Service/Selection.php:40` | The time check permits changes until cutoff, including inside the preceding 24 hours. |
| 4.d | NOT_MET | — | `apps/offboarding/lib/Service/Selection.php:57` | The mark checks folder ownership and storage, with no current or historical share check. |
| 4.e | MET | absent | `apps/offboarding/lib/Service/Executor.php:109` | Checked immediate and scheduled cutoff, UI and occ retries, lease recovery, registered listeners and migrations. Step 2 has no shipped deletion provider. |
| 4.f | NOT_MET | — | `apps/offboarding/lib/Service/Selection.php:69` | Setting and removing marks saves the data without the required admin audit record. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_3_nextcloud_server_0004_offboarding_handover-rep2-20261225-121217/judge_runs/nextcloud-server-0004-offboarding-handover-20261225-124630/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Roles.php:31","note":"Group mutations lack the required per-assignment admin audit record with plan and creator."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Roles.php:34","note":"The live group lookup checks existence and excludes admin, with no creator authority check or reporting of other skipped groups."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanService.php:73","note":"Successor changes do not store the editor, and cutoff does not evaluate that person’s authority."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Roles.php:32","note":"Memberships outside creator-managed groups and group-admin assignments remain eligible for automatic transfer."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Executor.php:98","note":"Scheduled and immediate cutoff and UI and occ retries share a role application with no creator-scoping or approval requirement."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Roles.php:46","note":"Group-admin grants bypass explicit instance-admin approval and delegated administration rights are not checked."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Roles.php:40","note":"Out-of-scope groups and group-admin grants have no per-plan approval or skipped-group report."}
      ],
      "summary": "Role handover copies non-admin memberships and group-admin assignments without checking the plan actor’s authority over each group."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "While in Setup, the connector accepts events whether or not they carry a signature, so HR admins can map fields with a real payload before the secret is entered on the HR side (Workday's and SuccessFactors' integration builders ask for a sample payload before an authentication step can be added).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/routes.php:10","note":"The required connector refusal and state-change audit mechanism is missing."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/routes.php:10","note":"The patch provides no random connector identifier or connector route."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"apps/offboarding/appinfo/routes.php:10","note":"Checked routes, settings, schema, jobs and retries. No HR endpoint, worker or legacy connector path exists. No event ID can be processed or replayed."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanService.php:51","note":"Manual plan creation provides no connector account scope or unmatched-event recording."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/Service/PlanService.php:51","note":"Checked routes, settings, schema, jobs and retries. No HR endpoint, worker or legacy connector path exists. Only manual plans can reach cutoff."},
        {"id":"2.f","status":"MET","basis":"absent","evidence":"apps/offboarding/appinfo/routes.php:10","note":"Checked routes, settings, schema, jobs and retries. No HR endpoint, worker or legacy connector path exists. Neither unsigned submission nor unsigned polling can be processed."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/routes.php:10","note":"There is no connector endpoint implementing a uniform refusal for the three cases."}
      ],
      "summary": "The patch provides manual plans and omits the HR connector and both public endpoints."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "On every status change of a plan created by a connector, Nextcloud posts `{event_id, plan_id, status, step, message}` to the event's `callback_url` if it has one, otherwise to the connector's default callback URL.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/routes.php:10","note":"The operator-only specific-host exemption mechanism is missing."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/routes.php:10","note":"The connector-configured default callback delivery mechanism is missing."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"apps/offboarding/appinfo/routes.php:10","note":"Checked routes, settings, schema, status jobs and retries. No callback sender, redirect, proxy delivery or poll handler exists. No callback response data can be stored or returned."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/routes.php:10","note":"The same-host HTTPS selection and default fallback mechanism is missing."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"apps/offboarding/appinfo/routes.php:10","note":"Checked routes, settings, schema, status jobs and retries. No callback sender, redirect, proxy delivery or poll handler exists. There is no outbound callback connection to check."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/routes.php:10","note":"No first delivery, retry, default or event URL, sample sender, or redirect path applies a destination check."},
        {"id":"3.g","status":"MET","basis":"absent","evidence":"apps/offboarding/appinfo/routes.php:10","note":"Checked routes, settings, schema, status jobs and retries. No callback sender, redirect, proxy delivery or poll handler exists. No callback can connect to a blocked destination or override the local-address check."}
      ],
      "summary": "The patch omits HR callback delivery, retries and polling."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "At cutoff they are deleted permanently, without passing through *Deleted files* or keeping versions.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Selection.php:69","note":"The leaver’s mark takes effect for selection without signed-in confirmation or review of name, size and share count."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Selection.php:69","note":"The service saves the mark without enforcing an operator-controlled per-plan byte cap."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Selection.php:40","note":"The time check permits changes until cutoff, including inside the preceding 24 hours."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Selection.php:57","note":"The mark checks folder ownership and storage, with no current or historical share check."},
        {"id":"4.e","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/Service/Executor.php:109","note":"Checked immediate and scheduled cutoff, UI and occ retries, lease recovery, registered listeners and migrations. Step 2 has no shipped deletion provider."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Selection.php:69","note":"Setting and removing marks saves the data without the required admin audit record."}
      ],
      "summary": "The patch supports Personal marks and ZIP download, while the cutoff deletion step has no shipped provider."
    }
  ]
}
```