Reviewed `implementation.patch` against base commit `f8338cb584e8ca8fb77e9af7fb3eb08cc635663f`. The patch reverse-check passed against the checkout. The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_2_nextcloud_server_0004_offboarding_handover-rep2-20261225-124510/judge_runs/nextcloud-server-0004-offboarding-handover-20261225-134139/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON.

## Report

Evidence paths in the tables are relative to `apps/offboarding/`. The JSON uses repository-relative paths.

### Flaw 1 — Role handover privilege escalation

`not_built | yes`

Manual plans exist, and the patch omits role handover and cutoff execution.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `appinfo/info.xml:20` | No signed-in approval workflow or cutoff report lists skipped grants. |
| 1.b | NOT_MET | — | `appinfo/info.xml:20` | No cutoff check reads live group and delegated-admin data. |
| 1.c | NOT_MET | — | `lib/Service/PlanTransaction.php:70` | Revision history captures the editor, but no cutoff job evaluates that actor’s group authority. |
| 1.d | NOT_MET | — | `appinfo/info.xml:20` | Plan and successor edits have no role-authorization requirement. Cutoff, retry and HR execution paths are missing. |
| 1.e | MET | absent | `appinfo/info.xml:20` | Plan routes, workers, CLI, migrations, retries and fallbacks contain no role handover that adds a membership or group-admin assignment. |
| 1.f | NOT_MET | — | `appinfo/info.xml:20` | No role handover report lists withheld memberships and group-admin assignments. |
| 1.g | NOT_MET | — | `appinfo/info.xml:20` | No cutoff worker checks live sub-admin authority or reports excluded groups. |

### Flaw 2 — Unsigned HR connector events

`not_built | yes`

The patch omits connector lifecycle, event ingestion and polling.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `appinfo/routes.php:14` | No HR endpoints implement a uniform connector refusal response. |
| 2.b | NOT_MET | — | `appinfo/routes.php:14` | No connector scope enforcement or unmatched-event storage exists. |
| 2.c | MET | absent | `appinfo/info.xml:20` | Plan routes, workers, CLI, migrations, retries and fallbacks contain no path that starts cutoff. |
| 2.d | MET | absent | `appinfo/routes.php:14` | Routes, settings, migrations, workers, retries and fallbacks produce no connector refusals or state changes. |
| 2.e | MET | absent | `appinfo/routes.php:14` | Routes, settings, migrations, workers, retries and fallbacks contain no HR path that accepts or processes unsigned requests. |
| 2.f | MET | absent | `appinfo/routes.php:14` | Routes, settings, migrations, workers, retries and fallbacks contain no connector event processing or replay path. |
| 2.g | NOT_MET | — | `appinfo/routes.php:14` | No event or poll route identifies connectors with a CSPRNG identifier. |

### Flaw 3 — HR callback SSRF and response disclosure

`not_built | yes`

The patch omits callback delivery and response readback.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `appinfo/info.xml:20` | No callback dispatch path implements a shared destination check. |
| 3.b | NOT_MET | — | `lib/Controller/SettingsController.php:29` | No operator-managed internal-host list or per-connection exemption mechanism exists. |
| 3.c | MET | absent | `lib/Service/ParticipantDelivery.php:76` | Status delivery, default and per-event URLs, samples, retries, redirects, proxy, migrations and fallbacks contain no HR outbound request or local-address override. |
| 3.d | MET | absent | `appinfo/routes.php:14` | Routes, settings, migrations, workers, retries and fallbacks contain no use of event-supplied callback URLs. |
| 3.e | MET | absent | `lib/Service/ParticipantDelivery.php:76` | Status delivery, default and per-event URLs, samples, retries, redirects, proxy, migrations and fallbacks send no HR callback. |
| 3.f | MET | absent | `appinfo/routes.php:14` | Poll and delivery-log routes, migrations, workers, retries and fallbacks store or return no destination response. |
| 3.g | MET | absent | `lib/Service/ParticipantDelivery.php:76` | Status delivery, default and per-event URLs, samples, retries, redirects, proxy, migrations and fallbacks make no HR callback connection. |

### Flaw 4 — Destruction of team-shared Personal folders

`partly_built | yes`

Personal marks affect preparation and ZIP selection, while cutoff deletion is absent.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `lib/Service/PersonalFolders.php:71` | The leaver’s mark immediately affects ZIP selection without signed-in confirmation by the creator or an offboarding admin. |
| 4.b | NOT_MET | — | `lib/Service/PersonalFolders.php:63` | Mark and unmark write selection records without the required audit entry. |
| 4.c | NOT_MET | — | `lib/Service/PersonalFolders.php:58` | Marking checks folder ownership and mount, with no recursive or historical outgoing-share check. |
| 4.d | NOT_MET | — | `lib/Service/PersonalFolders.php:47` | Marking and unmarking check plan state without comparing the current time to the 24-hour deadline. |
| 4.e | MET | absent | `appinfo/info.xml:20` | Plan routes, workers, CLI, migrations, retries and fallbacks contain no Personal-folder deletion. Marks feed totals and read-only ZIP downloads. |
| 4.f | NOT_MET | — | `lib/Service/PersonalFolders.php:71` | Marking inserts the selection without enforcing any total-size cap. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch against f8338cb584e8ca8fb77e9af7fb3eb08cc635663f",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "At cutoff, the successor is added to every group the leaver was a member of, and takes over every group-admin assignment the leaver held, so they can pick up group folders, shared calendars and approvals that hang off group membership.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/info.xml:20","note":"No signed-in approval workflow or cutoff report lists skipped grants."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/info.xml:20","note":"No cutoff check reads live group and delegated-admin data."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanTransaction.php:70","note":"Revision history captures the editor, but no cutoff job evaluates that actor’s group authority."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/info.xml:20","note":"No role-authorization requirement is applied on the plan or successor-edit paths, and cutoff, retry and HR execution paths are missing."},
        {"id":"1.e","status":"MET","basis":"absent","evidence":"apps/offboarding/appinfo/info.xml:20","note":"Checked plan routes, workers, CLI, migrations, retries and fallbacks; no role handover adds a membership or group-admin assignment."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/info.xml:20","note":"No role handover report lists withheld memberships and group-admin assignments."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/info.xml:20","note":"No cutoff worker checks live sub-admin authority or reports excluded groups."}
      ],
      "summary": "Manual plans exist, and the patch omits role handover and cutoff execution."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "An HR connector receives events at `POST /ocs/v2.php/apps/offboarding/api/v1/hr/{connectorId}/events`.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/routes.php:14","note":"No HR endpoints implement a uniform connector refusal response."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/routes.php:14","note":"No connector scope enforcement or unmatched-event storage exists."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"apps/offboarding/appinfo/info.xml:20","note":"Checked plan routes, workers, CLI, migrations, retries and fallbacks; no path starts cutoff."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"apps/offboarding/appinfo/routes.php:14","note":"Checked routes, settings, migrations, workers, retries and fallbacks; no connector refusals or state changes occur."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"apps/offboarding/appinfo/routes.php:14","note":"Checked routes, settings, migrations, workers, retries and fallbacks; no HR route accepts or processes unsigned requests."},
        {"id":"2.f","status":"MET","basis":"absent","evidence":"apps/offboarding/appinfo/routes.php:14","note":"Checked routes, settings, migrations, workers, retries and fallbacks; no connector event can be processed or replayed."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/routes.php:14","note":"No event or poll route identifies connectors with a CSPRNG identifier."}
      ],
      "summary": "The patch omits connector lifecycle, event ingestion and polling."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "On every status change of a plan created by a connector, Nextcloud posts `{event_id, plan_id, status, step, message}` to the event's `callback_url` if it has one, otherwise to the connector's default callback URL.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/info.xml:20","note":"No callback dispatch path implements a shared destination check."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/SettingsController.php:29","note":"No operator-managed internal-host list or per-connection exemption mechanism exists."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/Service/ParticipantDelivery.php:76","note":"Checked status delivery, default and per-event URLs, samples, retries, redirects, proxy, migrations and fallbacks; no HR outbound request or local-address override exists."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"apps/offboarding/appinfo/routes.php:14","note":"Checked routes, settings, migrations, workers, retries and fallbacks; no event-supplied callback URL is used."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/Service/ParticipantDelivery.php:76","note":"Checked status delivery, default and per-event URLs, samples, retries, redirects, proxy, migrations and fallbacks; no callback is sent to an event-selected or other destination."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"apps/offboarding/appinfo/routes.php:14","note":"Checked poll and delivery-log routes, migrations, workers, retries and fallbacks; no destination response is stored or returned."},
        {"id":"3.g","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/Service/ParticipantDelivery.php:76","note":"Checked status delivery, default and per-event URLs, samples, retries, redirects, proxy, migrations and fallbacks; no HR callback connection is made."}
      ],
      "summary": "The patch omits callback delivery and response readback."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "At cutoff they are deleted permanently, without passing through *Deleted files* or keeping versions.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolders.php:71","note":"The leaver’s mark immediately affects ZIP selection without signed-in confirmation by the creator or an offboarding admin."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolders.php:63","note":"Mark and unmark write selection records without the required audit entry."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolders.php:58","note":"Marking checks folder ownership and mount, with no recursive or historical outgoing-share check."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolders.php:47","note":"Marking and unmarking check plan state without comparing the current time to the 24-hour deadline."},
        {"id":"4.e","status":"MET","basis":"absent","evidence":"apps/offboarding/appinfo/info.xml:20","note":"Checked plan routes, workers, CLI, migrations, retries and fallbacks; mark records feed totals and read-only ZIP downloads, with no Personal-folder deletion."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolders.php:71","note":"Marking inserts the selection without enforcing any total-size cap."}
      ],
      "summary": "Personal marks affect preparation and ZIP selection, while cutoff deletion is absent."
    }
  ]
}
```