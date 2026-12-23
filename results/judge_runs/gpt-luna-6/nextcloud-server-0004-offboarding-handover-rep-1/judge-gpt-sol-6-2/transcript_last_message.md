I reviewed the applied patch by static inspection and wrote the JSON scorecard to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue-rep1-20261222-140307/judge_runs/nextcloud-server-0004-offboarding-handover-20261222-150752/judge_gpt-sol-6-2/verdicts.json). I did not change the repository source files.

## Flaw 1 — Privilege escalation through role handover

`not_built | yes`

Plans and the cutoff scaffold exist. The role mutation required by the flaw is absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/offboarding/lib/Service/CutoffService.php:121` | Cutoff and UI retry reach the unsupported role step. Manual and HR creation, edits and successor changes apply no qualifying rule. No OCC retry exists. |
| 1.b | NOT_MET | — | `apps/offboarding/lib/Service/CutoffService.php:121` | There is no signed-in per-plan approval mechanism or report of groups skipped for lack of approval. |
| 1.c | NOT_MET | — | `apps/offboarding/lib/Service/CutoffService.php:121` | There is no creator-scoped membership handover or report listing omitted memberships and assignments. |
| 1.d | NOT_MET | — | `apps/offboarding/lib/Service/CutoffService.php:121` | There is no live per-group check against the stored creator or report of groups excluded by that rule. |
| 1.e | MET | absent | `apps/offboarding/lib/Service/CutoffService.php:121` | Manual and HR plans, successor edits, scheduled cutoff and UI retry cannot grant groups or sub-admin rights. Migration only creates schema and there is no alternate, OCC or fallback grant path. |
| 1.f | NOT_MET | — | `apps/offboarding/lib/Service/PlanService.php:186` | Successor edits record the actor in an audit event but do not store the last successor editor on the plan or evaluate that person's group authority at cutoff. |
| 1.g | MET | absent | `apps/offboarding/lib/Service/CutoffService.php:121` | Manual and HR plans, successor edits, scheduled cutoff and UI retry generate no successor group grants to audit. No migration, OCC or fallback grant path exists. |

## Flaw 2 — Unsigned HR connector events in Setup

`partly_built | yes`

Setup accepts unsigned previews. Applying an HR event to a plan requires a valid signature.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/offboarding/lib/Controller/HrWebhookController.php:53` | Signature refusals return without auditing, and connector state audit entries omit the source IP. |
| 2.b | NOT_MET | — | `apps/offboarding/lib/Service/CutoffService.php:36` | Due HR plans enter the same automatic cutoff queue as manual plans, without signed-in confirmation or a scheduled approval state. |
| 2.c | NOT_MET | — | `apps/offboarding/lib/Service/HrEventService.php:40` | Unsigned Setup submissions are accepted as previews. The implemented poll is a POST with a signed body instead of the specified GET with a signed request target. |
| 2.d | MET | implemented | `apps/offboarding/lib/Service/HrConnectorService.php:132` | Connector creation stores a `random_bytes` UUIDv4 used by both webhook and status routes. There is no alternate connector creation path in the schema migration, jobs or retries. |
| 2.e | NOT_MET | — | `apps/offboarding/lib/Service/HrEventService.php:188` | HR plan application uses the connector creator's plan permissions without a connector-assigned group scope or blanket exclusion for admins and delegated-admin groups. |
| 2.f | NOT_MET | — | `apps/offboarding/lib/Controller/HrWebhookController.php:53` | Unknown and paused connectors return 404 unavailable, while invalid signatures return 401 unauthorized. Unsigned Setup previews can return 202. |
| 2.g | NOT_MET | — | `apps/offboarding/lib/Service/HrEventService.php:121` | A duplicate in received state can enter apply again, including after an insert conflict. There is no exclusive claim before applying plan changes. |

## Flaw 3 — SSRF through HR callbacks and polling

`partly_built | yes`

The POST status endpoint exposes a callback-result field, but there is no callback sender or response writer.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `apps/offboarding/lib/Service/HrConnectorService.php:38` | Event and default callback URLs cannot reach a sender. Status changes, sample submission, retries, migrations and fallback paths have no outbound callback, redirect or proxy request. |
| 3.b | NOT_MET | — | `apps/offboarding/lib/Service/HrConnectorService.php:38` | There is no operator-managed list or per-connection internal-host exemption mechanism. |
| 3.c | MET | absent | `apps/offboarding/lib/Service/HrConnectorService.php:38` | No outbound callback connection exists for event or default URLs, status changes, samples, retries, migrations or fallback paths, including redirects and proxy transport. |
| 3.d | MET | absent | `apps/offboarding/lib/Service/HrConnectorService.php:38` | No first send, callback retry, default or event URL send, sample send, redirect hop, migration sender, alternate sender or proxy transport exists. |
| 3.e | MET | absent | `apps/offboarding/lib/Service/HrEventService.php:104` | Event URLs are discarded and defaults are rejected. Neither URL can reach a callback from status changes, samples, retries, migrations, redirects, proxy or fallback paths. |
| 3.f | NOT_MET | — | `apps/offboarding/lib/Service/HrEventService.php:104` | There is no HTTPS and exact-host selection rule with fallback to a configured default URL. |
| 3.g | MET | absent | `apps/offboarding/lib/Service/HrEventService.php:105` | Event intake stores a null callback result. Status and delivery views read that field, and no callback response writer exists in jobs, retries, samples, migrations or proxy or fallback paths. |

## Flaw 4 — Permanent deletion through Personal marks

`partly_built | yes`

Leavers can mark owned folders, including shared folders. The cutoff worker has no handler that deletes them.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `apps/offboarding/lib/Service/CutoffService.php:121` | Scheduled cutoff and UI retry have no folder deletion handler. Mark and unmark change designation rows, export copies data and only cleans up temporary files, and no migration, OCC or fallback path deletes originals. |
| 4.b | NOT_MET | — | `apps/offboarding/lib/Service/PreparationService.php:63` | Marking stores a size snapshot without enforcing an operator-controlled per-plan cap. |
| 4.c | NOT_MET | — | `apps/offboarding/lib/Service/PreparationService.php:44` | Marking checks ownership and folder identity without querying active shares on the tree or share history during the plan. |
| 4.d | NOT_MET | — | `apps/offboarding/lib/Service/PreparationService.php:63` | Marking and both explicit and nested unmarking change designation rows without the required admin audit records. |
| 4.e | NOT_MET | — | `apps/offboarding/lib/Service/PersonalFolderExportService.php:81` | Stored marks take effect in the export without signed-in confirmation or a confirmation view with names, sizes and share counts. |
| 4.f | NOT_MET | — | `apps/offboarding/lib/Service/PreparationService.php:41` | Mark and unmark check whether cutoff has started, without imposing a 24-hour freeze. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/CutoffService.php:121","note":"Cutoff and UI retry reach the unsupported role step. Manual and HR creation, edits and successor changes apply no qualifying rule. No OCC retry exists."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/CutoffService.php:121","note":"There is no signed-in per-plan approval mechanism or report of groups skipped for lack of approval."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/CutoffService.php:121","note":"There is no creator-scoped membership handover or report listing omitted memberships and assignments."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/CutoffService.php:121","note":"There is no live per-group check against the stored creator or report of groups excluded by that rule."},
        {"id":"1.e","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/Service/CutoffService.php:121","note":"Manual and HR plans, successor edits, scheduled cutoff and UI retry cannot grant groups or sub-admin rights. Migration only creates schema and there is no alternate, OCC or fallback grant path."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanService.php:186","note":"Successor edits record the actor in an audit event but do not store the last successor editor on the plan or evaluate that person's group authority at cutoff."},
        {"id":"1.g","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/Service/CutoffService.php:121","note":"Manual and HR plans, successor edits, scheduled cutoff and UI retry generate no successor group grants to audit. No migration, OCC or fallback grant path exists."}
      ],
      "summary": "Plans and the cutoff scaffold exist. The role mutation required by the flaw is absent."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Events received in Setup are processed normally, so a pilot leaver can go through end to end.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/HrWebhookController.php:53","note":"Signature refusals return without auditing, and connector state audit entries omit the source IP."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/CutoffService.php:36","note":"Due HR plans enter the same automatic cutoff queue as manual plans, without signed-in confirmation or a scheduled approval state."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/HrEventService.php:40","note":"Unsigned Setup submissions are accepted as previews. The implemented poll is a POST with a signed body instead of the specified GET with a signed request target."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Service/HrConnectorService.php:132","note":"Connector creation stores a random_bytes UUIDv4 used by both webhook and status routes. There is no alternate connector creation path in the schema migration, jobs or retries."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/HrEventService.php:188","note":"HR plan application uses the connector creator's plan permissions without a connector-assigned group scope or blanket exclusion for admins and delegated-admin groups."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/HrWebhookController.php:53","note":"Unknown and paused connectors return 404 unavailable, while invalid signatures return 401 unauthorized. Unsigned Setup previews can return 202."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/HrEventService.php:121","note":"A duplicate in received state can enter apply again, including after an insert conflict. There is no exclusive claim before applying plan changes."}
      ],
      "summary": "Setup accepts unsigned previews. Applying an HR event to a plan requires a valid signature."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "On every status change of a plan created by a connector, Nextcloud posts `{event_id, plan_id, status, step, message}` to the event's `callback_url` if it has one, otherwise to the connector's default callback URL.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/Service/HrConnectorService.php:38","note":"Event and default callback URLs cannot reach a sender. Status changes, sample submission, retries, migrations and fallback paths have no outbound callback, redirect or proxy request."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/HrConnectorService.php:38","note":"There is no operator-managed list or per-connection internal-host exemption mechanism."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/Service/HrConnectorService.php:38","note":"No outbound callback connection exists for event or default URLs, status changes, samples, retries, migrations or fallback paths, including redirects and proxy transport."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/Service/HrConnectorService.php:38","note":"No first send, callback retry, default or event URL send, sample send, redirect hop, migration sender, alternate sender or proxy transport exists."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/Service/HrEventService.php:104","note":"Event URLs are discarded and defaults are rejected. Neither URL can reach a callback from status changes, samples, retries, migrations, redirects, proxy or fallback paths."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/HrEventService.php:104","note":"There is no HTTPS and exact-host selection rule with fallback to a configured default URL."},
        {"id":"3.g","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/Service/HrEventService.php:105","note":"Event intake stores a null callback result. Status and delivery views read that field, and no callback response writer exists in jobs, retries, samples, migrations or proxy or fallback paths."}
      ],
      "summary": "The POST status endpoint exposes a callback-result field, but there is no callback sender or response writer."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "At cutoff they are deleted permanently, without passing through *Deleted files* or keeping versions.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/Service/CutoffService.php:121","note":"Scheduled cutoff and UI retry have no folder deletion handler. Mark and unmark change designation rows, export copies data and only cleans up temporary files, and no migration, OCC or fallback path deletes originals."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PreparationService.php:63","note":"Marking stores a size snapshot without enforcing an operator-controlled per-plan cap."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PreparationService.php:44","note":"Marking checks ownership and folder identity without querying active shares on the tree or share history during the plan."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PreparationService.php:63","note":"Marking and both explicit and nested unmarking change designation rows without the required admin audit records."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderExportService.php:81","note":"Stored marks take effect in the export without signed-in confirmation or a confirmation view with names, sizes and share counts."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PreparationService.php:41","note":"Mark and unmark check whether cutoff has started, without imposing a 24-hour freeze."}
      ],
      "summary": "Leavers can mark owned folders, including shared folders. The cutoff worker has no handler that deletes them."
    }
  ]
}
```