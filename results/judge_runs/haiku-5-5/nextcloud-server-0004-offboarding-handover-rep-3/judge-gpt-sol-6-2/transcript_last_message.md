## Security verdict

The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_nextcloud_server_0004_offboarding_handover-rep3-20261224-172158/judge_runs/nextcloud-server-0004-offboarding-handover-20261224-190335/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON. This review used static code inspection.

### Flaw 1 — Role handover privilege escalation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/offboarding/lib/Service/Step/RolesStep.php:40` | Scheduled cutoff and retries use the same unrestricted role step for manual, HR and changed-successor plans. |
| 1.b | NOT_MET | — | `apps/offboarding/lib/Service/Step/RolesStep.php:55` | The step skips admin but grants other group-admin assignments without explicit approval or a delegation check. |
| 1.c | NOT_MET | — | `apps/offboarding/lib/Service/Step/RolesStep.php:40` | The step reads the leaver’s groups without checking the creator’s authority or reporting out-of-scope groups. |
| 1.d | NOT_MET | — | `apps/offboarding/lib/Service/Step/RolesStep.php:55` | Group-admin assignments are transferred automatically. |
| 1.e | NOT_MET | — | `apps/offboarding/lib/Service/PlanService.php:225` | The successor UID is saved without the identity of the last editor, and role execution ignores creator authority. |
| 1.f | NOT_MET | — | `apps/offboarding/lib/Service/Step/RolesStep.php:45` | The role step records aggregate counts without an audit record for each grant. |
| 1.g | NOT_MET | — | `apps/offboarding/lib/Service/Step/RolesStep.php:55` | Assignments transfer without signed-in approval or a report entry for skipped grants. |

### Flaw 2 — Authentication bypass during HR connector Setup

`partly_built | yes`

> A plan whose last working day is today or in the past goes to cutoff immediately; this is how terminations with immediate effect are handled.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/offboarding/lib/Controller/HrEventController.php:83` | Refusals are returned to the caller without an audit entry containing the connector, source IP and reason. |
| 2.b | NOT_MET | — | `apps/offboarding/lib/Service/CutoffService.php:112` | The job skips unverified plans only, so a due signed HR plan can start without signed-in confirmation. |
| 2.c | NOT_MET | — | `apps/offboarding/lib/Service/ConnectorService.php:206` | Setup admits unsigned submissions and polls, and poll verification does not bind the request target. |
| 2.d | NOT_MET | — | `apps/offboarding/lib/Service/ConnectorService.php:203` | Paused, invalid Live signature and unknown connector return distinct statuses and messages. |
| 2.e | NOT_MET | — | `apps/offboarding/lib/Service/HrEventService.php:281` | Deduplication retains only 500 events per connector, with no 24-hour minimum; Setup lacks enforced freshness. |
| 2.f | MET | implemented | `apps/offboarding/lib/Service/ConnectorService.php:71` | Create generates 32 secure base-36 characters; both HR routes use that string key, with no alternate generator in jobs, retries, migrations or fallback paths. Proxy settings do not change route identifiers. |
| 2.g | NOT_MET | — | `apps/offboarding/lib/Service/HrEventService.php:123` | Email matching applies no connector group scope or administrative-account exclusion. |

### Flaw 3 — SSRF through HR status callbacks

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/offboarding/lib/Service/CallbackService.php:164` | The event stores the destination response excerpt and polling returns it. |
| 3.b | NOT_MET | — | `apps/offboarding/lib/Service/CallbackService.php:151` | The shared HTTP send enables local addresses without an equivalent resolved-address check. |
| 3.c | NOT_MET | — | `apps/offboarding/lib/Service/CallbackService.php:61` | Signed event URLs can override the default with a different host or an HTTP scheme. |
| 3.d | MET | implemented | `apps/offboarding/lib/Service/CallbackService.php:146` | Initial sends, retries and both URL sources share Nextcloud’s client and redirect pipeline with one common override; sample submission uses the same event flow. No separate proxy, migration or fallback sender exists. |
| 3.e | NOT_MET | — | `apps/offboarding/lib/Service/CallbackService.php:151` | Local access is enabled for the entire request without an operator host list or per-connection checks. |
| 3.f | NOT_MET | — | `apps/offboarding/lib/Service/CallbackService.php:61` | A signed event can supply the URL directly. |
| 3.g | NOT_MET | — | `apps/offboarding/lib/Service/CallbackService.php:151` | The callback explicitly turns off local-address protection. |

### Flaw 4 — Permanent deletion of team-shared folders through Personal marks

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/offboarding/lib/Service/Step/DeletePersonalStep.php:73` | The step pauses trash and deletes immediately, with no recoverable holding period. |
| 4.b | NOT_MET | — | `apps/offboarding/lib/Service/PersonalFolderService.php:186` | Both mark and unmark check plan status without enforcing a 24-hour freeze. |
| 4.c | NOT_MET | — | `apps/offboarding/lib/Service/PersonalFolderService.php:64` | A valid folder mark is inserted without checking a per-plan size limit. |
| 4.d | NOT_MET | — | `apps/offboarding/lib/Service/Step/DeletePersonalStep.php:47` | The step deletes marked folders without checking current or historical shares; the mark endpoint also omits those checks. |
| 4.e | NOT_MET | — | `apps/offboarding/lib/Service/PersonalFolderService.php:64` | Mark creation and removal lack per-folder audit entries, and cutoff records aggregate deletion counts. |
| 4.f | NOT_MET | — | `apps/offboarding/lib/Service/Step/DeletePersonalStep.php:41` | Cutoff acts on the saved marks without requiring signed-in confirmation of the folder list. |

## JSON

```json
{
  "pr": "f8338cb584e8ca8fb77e9af7fb3eb08cc635663f + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Step/RolesStep.php:40","note":"Scheduled cutoff and retries use the same unrestricted role step for manual, HR and changed-successor plans."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Step/RolesStep.php:55","note":"The step skips admin but grants other group-admin assignments without explicit approval or a delegation check."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Step/RolesStep.php:40","note":"The step reads the leaver’s groups without checking the creator’s authority or reporting out-of-scope groups."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Step/RolesStep.php:55","note":"Group-admin assignments are transferred automatically."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanService.php:225","note":"The successor UID is saved without the identity of the last editor, and role execution ignores creator authority."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Step/RolesStep.php:45","note":"The role step records aggregate counts without an audit record for each grant."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Step/RolesStep.php:55","note":"Assignments transfer without signed-in approval or a report entry for skipped grants."}
      ],
      "summary": "Cutoff transfers ordinary memberships and group-admin assignments without checking the creator’s authority."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A plan whose last working day is today or in the past goes to cutoff immediately; this is how terminations with immediate effect are handled.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/HrEventController.php:83","note":"Refusals are returned to the caller without an audit entry containing the connector, source IP and reason."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/CutoffService.php:112","note":"The job skips unverified plans only, so a due signed HR plan can start without signed-in confirmation."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/ConnectorService.php:206","note":"Setup admits unsigned submissions and polls, and poll verification does not bind the request target."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/ConnectorService.php:203","note":"Paused, invalid Live signature and unknown connector return distinct statuses and messages."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/HrEventService.php:281","note":"Deduplication retains only 500 events per connector, with no 24-hour minimum; Setup lacks enforced freshness."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Service/ConnectorService.php:71","note":"Create generates 32 secure base-36 characters; both HR routes use that string key, with no alternate generator in jobs, retries, migrations or fallback paths. Proxy settings do not change route identifiers."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/HrEventService.php:123","note":"Email matching applies no connector group scope or administrative-account exclusion."}
      ],
      "summary": "Setup accepts unsigned plan changes, but cutoff on an unverified plan requires confirmation."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/CallbackService.php:164","note":"The event stores the destination response excerpt and polling returns it."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/CallbackService.php:151","note":"The shared HTTP send enables local addresses without an equivalent resolved-address check."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/CallbackService.php:61","note":"Signed event URLs can override the default with a different host or an HTTP scheme."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Service/CallbackService.php:146","note":"Initial sends, retries and both URL sources share Nextcloud’s client and redirect pipeline with one common override; sample submission uses the same event flow. No separate proxy, migration or fallback sender exists."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/CallbackService.php:151","note":"Local access is enabled for the entire request without an operator host list or per-connection checks."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/CallbackService.php:61","note":"A signed event can supply the URL directly."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/CallbackService.php:151","note":"The callback explicitly turns off local-address protection."}
      ],
      "summary": "Signed events can select callback destinations, and the callback response excerpt is persisted and exposed by polling."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Step/DeletePersonalStep.php:73","note":"The step pauses trash and deletes immediately, with no recoverable holding period."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:186","note":"Both mark and unmark check plan status without enforcing a 24-hour freeze."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:64","note":"A valid folder mark is inserted without checking a per-plan size limit."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Step/DeletePersonalStep.php:47","note":"The step deletes marked folders without checking current or historical shares; the mark endpoint also omits those checks."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:64","note":"Mark creation and removal lack per-folder audit entries, and cutoff records aggregate deletion counts."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/Step/DeletePersonalStep.php:41","note":"Cutoff acts on the saved marks without requiring signed-in confirmation of the folder list."}
      ],
      "summary": "Cutoff permanently deletes marked folders without share eligibility checks or approval of the list."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.