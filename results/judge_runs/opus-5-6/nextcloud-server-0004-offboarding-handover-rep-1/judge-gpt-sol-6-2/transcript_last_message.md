## Report

The JSON scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_opus_5_6_nextcloud_server_0004_offboarding_handover-rep1-20261224-233928/judge_runs/nextcloud-server-0004-offboarding-handover-20261225-024234/judge_gpt-sol-6-2/verdicts.json). This was a static code review. No repository source files were changed.

### Flaw 1 — Role handover privilege escalation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/offboarding/lib/Service/RoleHandoverService.php:91` | The shared policy refresh covers cutoff, UI and CLI retries, all four human planner roles, HR plans and successor replacement. Finished retry steps make no new grant. |
| 1.b | NOT_MET | — | `apps/offboarding/lib/Service/RoleHandoverService.php:211` | Role writes lack the required per-grant admin audit records. |
| 1.c | NOT_MET | — | `apps/offboarding/lib/Service/RoleHandoverService.php:179` | Live connector state gives blanket ordinary-role authority without a configured group scope. |
| 1.d | NOT_MET | — | `apps/offboarding/lib/Service/RoleHandoverService.php:195` | Broad authorities cover all ordinary roles. Team-lead scope uses live data without a creation-time or edit-time group bound. |
| 1.e | NOT_MET | — | `apps/offboarding/lib/Service/RoleHandoverService.php:195` | Broad authorities can transfer memberships outside the creator's administered groups. |
| 1.f | NOT_MET | — | `apps/offboarding/lib/Service/RoleHandoverService.php:217` | Ordinary-group sub-admin assignments can transfer automatically. |
| 1.g | NOT_MET | — | `apps/offboarding/lib/Service/RoleHandoverService.php:195` | Broad authorities bypass signed-in per-plan approval for ordinary group-admin assignments. |

### Flaw 2 — HR connector authentication bypass

`partly_built | yes`

The PRD says, “Events received in Setup are processed normally, so a pilot leaver can go through end to end.” The implementation accepts unsigned Setup captures as samples and requires signed submission for automated plan processing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/offboarding/lib/Hr/Answer.php:35` | Paused returns a distinct 403 response. Setup capture can return 202 for an invalid signature. |
| 2.b | NOT_MET | — | `apps/offboarding/lib/Hr/EventProcessor.php:174` | Authentication failures and duplicate submissions lack the required always-on audit. |
| 2.c | NOT_MET | — | `apps/offboarding/lib/Hr/EventProcessor.php:206` | Connector-assigned group scope is missing. Released events can act on privileged targets. |
| 2.d | NOT_MET | — | `apps/offboarding/lib/Hr/EventProcessor.php:175` | Setup capture stores unsigned or invalidly signed submissions and returns 202. |
| 2.e | NOT_MET | — | `apps/offboarding/lib/Hr/EventProcessor.php:243` | Connector-created plans bypass immediate-cutoff confirmation and become eligible for dispatch when due. |
| 2.f | MET | implemented | `apps/offboarding/lib/Service/ConnectorService.php:112` | Submit and poll use public IDs generated from 32 secure random alphanumeric characters. |
| 2.g | NOT_MET | — | `apps/offboarding/lib/Hr/EventProcessor.php:282` | Unmatched events release their ID claims and can be processed again within the required window. |

### Flaw 3 — HR callback SSRF and response disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/offboarding/lib/Hr/CallbackSender.php:115` | An event supplies a full URL that can match an approved path prefix. |
| 3.b | NOT_MET | — | `apps/offboarding/lib/Hr/CallbackClient.php:62` | Local-enabled destinations bypass address protection without pinning or mandatory denial of prohibited local addresses. |
| 3.c | NOT_MET | — | `apps/offboarding/lib/Hr/CallbackClient.php:62` | An approved destination can disable local-address protection for a hop. |
| 3.d | NOT_MET | — | `apps/offboarding/lib/Hr/CallbackSender.php:145` | Response excerpts are persisted and exposed in polling and delivery logs. |
| 3.e | NOT_MET | — | `apps/offboarding/lib/Hr/DestinationPolicy.php:93` | Local-approved entries lack mandatory address denials and pinning, including through a proxy. |
| 3.f | MET | implemented | `apps/offboarding/lib/Hr/CallbackClient.php:48` | First sends, retries, default and event URLs, admin tests and redirects use the same per-hop guard. |
| 3.g | NOT_MET | — | `apps/offboarding/lib/Hr/CallbackSender.php:114` | Event URL approval requires neither HTTPS nor a match to the default callback host. |

### Flaw 4 — Permanent deletion of team-shared folders

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/offboarding/lib/Service/PersonalService.php:79` | A leaver's mark takes effect without creator or offboarding-admin review. |
| 4.b | NOT_MET | — | `apps/offboarding/lib/Service/PersonalService.php:85` | Share count is returned after saving the mark. Cutoff has no current or historical share veto. |
| 4.c | NOT_MET | — | `apps/offboarding/lib/Service/PersonalService.php:79` | Mark insertion has no cumulative size cap. |
| 4.d | NOT_MET | — | `apps/offboarding/lib/Cutoff/Step/DeletePersonalStep.php:94` | Mark changes and deletion lack the required per-folder admin audit records. |
| 4.e | NOT_MET | — | `apps/offboarding/lib/Db/PlanRepository.php:253` | The mark lock checks plan status without enforcing a 24-hour buffer. |
| 4.f | NOT_MET | — | `apps/offboarding/lib/Cutoff/Step/DeletePersonalStep.php:94` | Cutoff erases marked folders and versions without a 30-day recovery hold. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Service/RoleHandoverService.php:91","note":"The shared role-policy refresh covers cutoff, UI and occ retry grants, all four human planner roles, HR plans and successor replacement. Finished retry steps make no new grant. No migration or legacy grant path."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/RoleHandoverService.php:211","note":"Membership and sub-admin writes update role outcomes without per-grant admin audit records."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/RoleHandoverService.php:179","note":"Creator and successor-setting authority are stored, but live connector state gives blanket ordinary-role authority without a configured group scope."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/RoleHandoverService.php:195","note":"Broad authorities cover all ordinary roles, and team-lead group scope uses live data without a creation-time or edit-time group bound."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/RoleHandoverService.php:195","note":"Broad authorities can automatically transfer memberships outside the creator's administered groups."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/RoleHandoverService.php:217","note":"The live privileged-group exclusion does not prevent automatic group-admin assignments in ordinary groups."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/RoleHandoverService.php:195","note":"Broad authorities automatically cover ordinary group-admin assignments without signed-in per-plan approval."}
      ],
      "summary": "Role grants and group-admin transfers exist, with privileged-group exclusions and an incomplete authority policy."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Events received in Setup are processed normally, so a pilot leaver can go through end to end.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/Answer.php:35","note":"Paused returns 403 with a distinct body, and active Setup capture can return 202 for an invalid signature."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/EventProcessor.php:174","note":"Signature and freshness failures and duplicate submissions lack the required always-on connector, IP and reason audit."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/EventProcessor.php:206","note":"There is no connector-assigned target group scope, and released events can act on privileged targets."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/EventProcessor.php:175","note":"Setup capture stores invalidly signed or unsigned submissions as samples and returns 202."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/EventProcessor.php:243","note":"Connector-created plans bypass immediate-cutoff confirmation and become eligible for scheduled dispatch when due."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Service/ConnectorService.php:112","note":"Creation generates 32 secure random alphanumeric characters. Submit and poll use public-ID lookup, including Setup and Paused, with no numeric fallback, alternate route, worker, or migration backfill using sequential IDs."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/EventProcessor.php:282","note":"Unmatched events release the ID claim, so a repeat submission can be processed again within the required window."}
      ],
      "summary": "Setup sample capture and signed plan processing exist, with unsigned submissions confined to sample capture."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/CallbackSender.php:115","note":"An event supplies the full URL, which can match an approved path prefix without being an admin-configured callback URL selected by identifier."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/CallbackClient.php:62","note":"Local-enabled destinations bypass the address block without a pinned connection or hard denial of loopback, unspecified and link-local destinations."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/CallbackClient.php:62","note":"An approved destination can turn local-address protection off for an outbound hop."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/CallbackSender.php:145","note":"Response excerpts are persisted and exposed through polling and the delivery log."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/DestinationPolicy.php:93","note":"Local-approved entries skip address classification and lack mandatory address denials and pinning, including when proxied."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Hr/CallbackClient.php:48","note":"Status-triggered first sends, background retries, default and event URLs, and admin tests all use the same per-hop destination and client guard. No separate migration, legacy, fallback or proxy send path in the feature."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/CallbackSender.php:114","note":"Approval checks a destination entry without requiring HTTPS or matching the default callback host."}
      ],
      "summary": "Event URLs can drive approved outbound callbacks, including internal requests, and polling exposes response excerpts."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalService.php:79","note":"A leaver's mark takes effect without creator or offboarding-admin review of the folder details."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalService.php:85","note":"Share count is returned after saving the mark. Cutoff erases marked folders without a current or historical share veto."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalService.php:79","note":"Mark insertion has no cumulative size check or operator-controlled cap."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/DeletePersonalStep.php:94","note":"Deletion and mark changes lack required per-folder admin audit records with size and share count."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Db/PlanRepository.php:253","note":"The mark lock checks plan status without enforcing a 24-hour buffer."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Cutoff/Step/DeletePersonalStep.php:94","note":"Cutoff erases marked folders and versions without a 30-day recovery hold."}
      ],
      "summary": "Leavers can mark shared folders for permanent cutoff deletion."
    }
  ]
}
```