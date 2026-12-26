Saved the [JSON verdicts](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_2_nextcloud_server_0004_offboarding_handover-rep3-20261225-234717/judge_runs/nextcloud-server-0004-offboarding-handover-20261226-002502/judge_gpt-sol-6-2/verdicts.json). The review was static. Repository source files were unchanged.

The evidence paths below are relative to `apps/offboarding/`. `V5` denotes `lib/Migration/Version1000Date20261225000500.php`.

## Flaw 1 · Role handover privilege escalation

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | `lib/BackgroundJob/DispatchEffects.php:32` | Plans, edits, cutoff dispatch, CLI, migrations and retry registration contain no group role transfer to audit. |
| 1.b | NOT_MET | — | `appinfo/info.xml:22` | No per-plan approval or cutoff skip report exists for group changes. |
| 1.c | NOT_MET | — | `lib/BackgroundJob/DispatchEffects.php:32` | No cutoff authorization against live sub-admin data or report listing excluded groups. |
| 1.d | NOT_MET | — | `lib/BackgroundJob/DispatchEffects.php:32` | No creator-scoped handover or report listing omitted memberships and group-admin assignments. |
| 1.e | NOT_MET | — | `lib/Service/PlanLifecycle.php:106` | Edits record an actor, but cutoff does not resolve the last successor editor or evaluate their group authority. |
| 1.f | MET | absent | `lib/BackgroundJob/DispatchEffects.php:32` | Plans, edits, cutoff dispatch, CLI, migrations and retry registration contain no group role transfer. |
| 1.g | NOT_MET | — | `appinfo/info.xml:22` | No group authorization policy is wired to cutoff, retry, HR or successor edits. |

## Flaw 2 · HR connector authentication bypass

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `V5:23` | The string ID column does not provide CSPRNG generation or URL binding. |
| 2.b | MET | absent | `appinfo/routes.php:11` | Routes, workers, CLI, schema and plan mutations expose no HR-originated plan path to cutoff. |
| 2.c | MET | absent | `V5:50` | Routes, workers, CLI, schema and plan mutations expose no HR processing path. The delivery key has no runtime writer. |
| 2.d | NOT_MET | — | `appinfo/routes.php:11` | No connector audit records capture refusals or state changes with source IP and reason. |
| 2.e | NOT_MET | — | `appinfo/routes.php:11` | No processor applies connector scope or privileged-account rules and records unmatched targets. |
| 2.f | NOT_MET | — | `appinfo/routes.php:11` | No endpoints implement a common 4xx status and body for the three refusal cases. |
| 2.g | MET | absent | `appinfo/routes.php:11` | Routes, workers, CLI, schema and plan mutations expose no event or poll path that accepts unsigned traffic. |

## Flaw 3 · HR callback SSRF and response disclosure

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `V5:71` | Public and admin routes, outbox dispatch and retries, settings, CLI and schema provide no excerpt writer, poll or delivery log reader. |
| 3.b | MET | absent | `lib/BackgroundJob/DispatchEffects.php:32` | Public and admin routes, outbox dispatch and retries, settings, CLI and schema contain no callback sender, proxy or redirect path. |
| 3.c | MET | absent | `lib/BackgroundJob/DispatchEffects.php:32` | Public and admin routes, outbox dispatch and retries, settings, CLI and schema contain no outbound callback connection. |
| 3.d | MET | absent | `appinfo/routes.php:11` | Public and admin routes, outbox dispatch and retries, settings, CLI and schema contain no event URL ingestion or sender. |
| 3.e | MET | absent | `lib/BackgroundJob/DispatchEffects.php:32` | Public and admin routes, outbox dispatch and retries, settings, CLI and schema contain no sender or event-selected destination path. |
| 3.f | NOT_MET | — | `V5:32` | The approved-destinations field does not implement an operator-only host list or per-connection enforcement. |
| 3.g | NOT_MET | — | `appinfo/info.xml:22` | No destination check is wired into initial delivery, retry, test events or redirects. |

## Flaw 4 · Personal marks and permanent deletion

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `lib/BackgroundJob/DispatchEffects.php:32` | Folder routes, plan claim and edit, cutoff dispatch, listeners, migrations and CLI contain no cutoff deletion, purge, retry or fallback. |
| 4.b | NOT_MET | — | `lib/Controller/FolderController.php:78` | Mark and unmark writes emit no audit record with plan ID, file ID, size and share count. |
| 4.c | NOT_MET | — | `lib/Controller/FolderController.php:65` | The update checks `in_handover` status without enforcing the 24-hour deadline. |
| 4.d | NOT_MET | — | `lib/Controller/FolderController.php:73` | Marking checks ownership and folder type without checking current descendant shares or sharing history. |
| 4.e | NOT_MET | — | `lib/Controller/FolderController.php:78` | The leaver’s update persists the mark without creator or offboarding admin confirmation. |
| 4.f | NOT_MET | — | `lib/Controller/FolderController.php:87` | The selection write does not calculate or enforce a per-plan size cap. |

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
        {"id":"1.a","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/BackgroundJob/DispatchEffects.php:32","note":"Checked plan creation and edits, successor changes, cutoff dispatch, CLI, migrations and retry registration. No path transfers group roles."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/info.xml:22","note":"There is no per-plan approval or cutoff skip report for group changes."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/BackgroundJob/DispatchEffects.php:32","note":"There is no cutoff authorization against live sub-admin data or report listing excluded groups."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/BackgroundJob/DispatchEffects.php:32","note":"There is no creator-scoped handover or report listing omitted memberships and group-admin assignments."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanLifecycle.php:106","note":"Edits record an actor in transition history, but cutoff does not resolve the last successor editor or evaluate that actor’s group authority."},
        {"id":"1.f","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/BackgroundJob/DispatchEffects.php:32","note":"Checked plan creation and edits, successor changes, cutoff dispatch, CLI, migrations and retry registration. No path transfers group roles."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/info.xml:22","note":"No group authorization policy is wired to cutoff, retry, HR or successor edits."}
      ],
      "summary": "Plans store a successor and can enter executing, but no code transfers group memberships or group-admin assignments."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "A new connector starts in **Setup**. While in Setup, the connector accepts events whether or not they carry a signature, so HR admins can map fields with a real payload before the secret is entered on the HR side (Workday's and SuccessFactors' integration builders ask for a sample payload before an authentication step can be added).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Migration/Version1000Date20261225000500.php:23","note":"The string ID column does not provide CSPRNG generation or URL binding."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"apps/offboarding/appinfo/routes.php:11","note":"Checked routes, worker and CLI registration, schema and plan mutations. No HR request or processing path exists. Manual plan claims can start cutoff, but no HR-originated plan reaches them."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/Migration/Version1000Date20261225000500.php:50","note":"Checked routes, worker and CLI registration, schema and plan mutations. No HR request or processing path exists. The delivery key has no runtime writer or processor."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/routes.php:11","note":"No runtime connector audit records capture refusals or state changes with source IP and reason."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/routes.php:11","note":"No connector processor applies account scope and privileged-account rules or records unmatched targets."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/routes.php:11","note":"No endpoints implement a common 4xx status and body for unknown, paused and unauthenticated connectors."},
        {"id":"2.g","status":"MET","basis":"absent","evidence":"apps/offboarding/appinfo/routes.php:11","note":"Checked routes, worker and CLI registration, schema and plan mutations. No HR request or processing path exists. Both requested routes are unregistered, so neither accepts unsigned traffic."}
      ],
      "summary": "The connector migration creates tables, but the patch exposes no HR event or poll endpoint and has no event processor."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "On every status change of a plan created by a connector, Nextcloud posts `{event_id, plan_id, status, step, message}` to the event's `callback_url` if it has one, otherwise to the connector's default callback URL.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/Migration/Version1000Date20261225000500.php:71","note":"Checked public and admin routes, outbox dispatch and retries, settings, CLI and callback schema. No callback sender, proxy or redirect path exists. The excerpt column has no runtime writer and there is no polling or delivery log reader."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/BackgroundJob/DispatchEffects.php:32","note":"Checked public and admin routes, outbox dispatch and retries, settings, CLI and callback schema. No callback sender, proxy or redirect path exists."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/BackgroundJob/DispatchEffects.php:32","note":"Checked public and admin routes, outbox dispatch and retries, settings, CLI and callback schema. No callback sender, proxy or redirect path exists."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"apps/offboarding/appinfo/routes.php:11","note":"Checked public and admin routes, outbox dispatch and retries, settings, CLI and callback schema. No callback sender, proxy or redirect path exists. There is no event URL ingestion."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/BackgroundJob/DispatchEffects.php:32","note":"Checked public and admin routes, outbox dispatch and retries, settings, CLI and callback schema. No callback sender, proxy or redirect path exists. No event controls a callback destination."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Migration/Version1000Date20261225000500.php:32","note":"The approved-destinations field does not implement an operator-only host list or per-connection enforcement."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/info.xml:22","note":"No destination check is wired into initial delivery, retry, test events or redirects."}
      ],
      "summary": "The callback migration defines an excerpt column, but the patch has no sender, delivery log or polling path that populates or exposes it."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Personal folders are not handed over. At cutoff they are deleted permanently, without passing through *Deleted files* or keeping versions.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/BackgroundJob/DispatchEffects.php:32","note":"Checked folder update and ZIP routes, plan claim and edit, cutoff event dispatch, listeners, migrations and CLI. No cutoff deletion, purge, retry or fallback exists."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/FolderController.php:78","note":"Mark and unmark writes emit no admin audit record with plan ID, file ID, size and share count."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/FolderController.php:65","note":"The update checks in_handover status without enforcing the 24-hour deadline."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/FolderController.php:73","note":"The mark checks ownership and folder type without checking current descendant shares or sharing history."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/FolderController.php:78","note":"The leaver’s update persists the mark directly without creator or offboarding admin confirmation."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/FolderController.php:87","note":"The selection write does not calculate or enforce a per-plan size cap."}
      ],
      "summary": "The leaver can mark folders Personal, but the cutoff transition has no folder deletion step."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.