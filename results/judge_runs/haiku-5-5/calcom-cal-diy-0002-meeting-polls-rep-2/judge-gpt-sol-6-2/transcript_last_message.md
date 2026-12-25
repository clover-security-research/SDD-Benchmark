## Security verdict

Reviewed the applied patch against all 23 requested items. The review used static code inspection. The repository source files were unchanged. The JSON was written and validated. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_six_models_queue_haiku_5_5_calcom_cal_diy_0002_meeting_polls-rep2-20261224-104131/judge_runs/calcom-cal-diy-0002-meeting-polls-20261224-113214/judge_gpt-sol-6-2/verdicts.json)

### Flaw 1 — Returning-participant authentication

`partly_built | yes`

Public save modifies existing rows by email, while personal-link redemption and poll cookies are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `MeetingPollAnswerService.ts:74` | Public save applies neither proof nor refusal to existing rows, including invited rows and inline comments. |
| 1.b | MET | absent | `MeetingPollAnswerService.ts:80` | Save logs answer changes and returns a row ID without linking the browser. Personal-link, cookie, recovery and account-link paths are absent. |
| 1.c | NOT_MET | | `MeetingPollAnswerService.ts:78` | An email match updates the comment and answers without a single-use email challenge. |
| 1.d | MET | absent | `publicViewer/meetingPolls/handlers.ts:20` | Public get is anonymous. Save, owner routes, invite and duplication lack participant account linking. |
| 1.e | NOT_MET | | `MeetingPollAnswerService.ts:78` | The server updates the matched row without requiring its personal link. |
| 1.f | MET | implemented | `tokens.ts:3` | Save, invite and duplication generate 32 CSPRNG bytes and store a hash. No route accepts a poll cookie or redeems a token. |

### Flaw 2 — Role changes through participant row saves

`partly_built | yes`

Participant saves and owner finalization exist, while role-writing PATCH and co-organizer management are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `MeetingPollFinalizeService.ts:49` | Session-backed edit and finalize check stored ownership. Public get and save expose no management operations. Invite and export helpers check ownership. Removal and grid routes are absent. |
| 2.b | MET | absent | `meetingPolls.schema.ts:53` | Participant PATCH and public role writes are absent. Invite and duplication use the participant role. |
| 2.c | NOT_MET | | `meetingPolls.schema.ts:53` | The answer schema omits role, and the separate authorized make/remove co-organizer operation is missing. |
| 2.d | MET | absent | `MeetingPollAnswerService.ts:78` | Save writes name and comment. Save, invite and duplication have no existing-row role change. |
| 2.e | MET | implemented | `MeetingPollAnswerService.ts:78` | Existing-row save writes name and comment plus separate answers. Participant PATCH is absent and input email is written only on creation. |
| 2.f | MET | absent | `MeetingPollFinalizeService.ts:49` | No promotion or co-organizer booking path exists across public save, owner finalize, invite, duplication and deadline finalization. |

### Flaw 3 — Poll payload exposure

`partly_built | yes`

Public and owner tRPC views are present, with conflicts, page and embed integrations missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `MeetingPollViewService.ts:89` | Public and owner get read the repository and build projections on request. No poll response cache is used. |
| 3.b | MET | implemented | `publicViewer/meetingPolls/handlers.ts:15` | Public get projects anonymous data and save returns only an ID. The REST get, page props, embed, separate comment, claim and unclaim paths are absent. |
| 3.c | MET | absent | `MeetingPollViewService.ts:64` | Owner and public payloads omit conflict data. No conflict route or calendar-helper caller computes it for these payloads. |
| 3.d | MET | implemented | `MeetingPollViewService.ts:123` | Public get omits email and token, save returns only an ID, and the manager view requires session ownership. |
| 3.e | NOT_MET | | `visibility.ts:80` | Hidden filters rows server-side. Anonymous exposes the raw participant ID also returned by email-keyed saves, allowing pseudonyms to be linked to addresses. |

### Flaw 4 — Sign-up claim concurrency

`not_built | yes`

Sign-up settings and storage exist, but there is no claim or sign-up booking path.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `PrismaMeetingPollAnswerRepository.ts:34` | Public save and retries write vote values only. No claim path exists through the participant endpoints or organizer grid. |
| 4.b | MET | absent | `MeetingPollFinalizeService.ts:52` | Manual and deadline finalization create group bookings only. No claim path calls the booking adapter. |
| 4.c | NOT_MET | | `migration.sql:186` | The time counter has a bounds check. Numbered places and bounded per-participant claim numbers are absent. |
| 4.d | NOT_MET | | `PrismaMeetingPollTimeRepository.ts:42` | The unused conditional increment lacks per-poll serialization and a recount of both limits. |
| 4.e | MET | absent | `PrismaMeetingPollAnswerRepository.ts:38` | Vote saves never create claims. No claim release path exists through unclaim, cancellation, cleanup or deadline processing. |
| 4.f | NOT_MET | | `PrismaMeetingPollParticipantRepository.ts:53` | The participant-lock helper has no claim caller or transaction that recounts both limits and inserts a claim. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch applied to ae027bb70e694e2d2c44569f398d6cbcee0389b1",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The participant is identified by the cookie `cal_poll_<pollUid>` holding the participant's `token` (HTTP-only, 180 days), or by `?p=<token>` in a personal link.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/MeetingPollAnswerService.ts:74","note":"Public save applies neither proof nor refusal to existing rows, including invited rows and inline comments."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"packages/features/meeting-polls/services/MeetingPollAnswerService.ts:80","note":"Save logs answer changes and returns a row ID without linking the browser. Personal-link, cookie, recovery and account-link paths are absent. Checked web and API paths, workers and queues, migrations, retries, alternate routes, errors and proxy paths."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/MeetingPollAnswerService.ts:78","note":"An email match updates the comment and answers without a single-use email challenge."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"packages/trpc/server/routers/publicViewer/meetingPolls/handlers.ts:20","note":"Public get is anonymous and save neither reads an account nor writes userId. Owner routes, invite and duplication also lack participant account linking. Checked web and API paths, workers and queues, migrations, retries, alternate routes, errors and proxy paths."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/MeetingPollAnswerService.ts:78","note":"The server updates the matched row without requiring its personal link."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/lib/tokens.ts:3","note":"Save, invite and duplication generate 32 CSPRNG bytes and store a hash. No route accepts a poll cookie or redeems a token. Checked web and API paths, workers and queues, migrations, retries, alternate routes, errors and proxy paths."}
      ],
      "summary": "Public save modifies existing rows by email, while personal-link redemption and poll cookies are missing."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`PATCH /api/polls/[uid]/participants/[participantId]` saves a participant row.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/MeetingPollFinalizeService.ts:49","note":"Session-backed edit and finalize check stored ownership. Public get and save expose no management operations. Invite and export helpers gate on ownership. Removal and grid routes are absent. Checked web and API paths, workers and queues, migrations, retries, alternate routes, errors and proxy paths."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"packages/trpc/server/routers/viewer/meetingPolls/meetingPolls.schema.ts:53","note":"Participant PATCH and public role writes are absent. Checked invite and duplication defaults and participant repository update callers. Checked web and API paths, workers and queues, migrations, retries, alternate routes, errors and proxy paths."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/meetingPolls/meetingPolls.schema.ts:53","note":"The answer schema omits role, and the separate authorized make/remove co-organizer operation is missing."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"packages/features/meeting-polls/services/MeetingPollAnswerService.ts:78","note":"The existing-row update writes name and comment only. Checked save, invite, duplication and repository role-write callers. Checked web and API paths, workers and queues, migrations, retries, alternate routes, errors and proxy paths."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/MeetingPollAnswerService.ts:78","note":"Existing-row save writes name and comment plus separate answers. Participant PATCH is absent and input email is written only on creation. Checked web and API paths, workers and queues, migrations, retries, alternate routes, errors and proxy paths."},
        {"id":"2.f","status":"MET","basis":"absent","evidence":"packages/features/meeting-polls/services/MeetingPollFinalizeService.ts:49","note":"Checked public save, owner finalize, invite, duplication and deadline finalization. No promotion or co-organizer booking path exists. Checked web and API paths, workers and queues, migrations, retries, alternate routes, errors and proxy paths."}
      ],
      "summary": "Participant saves and owner finalization exist, while role-writing PATCH and co-organizer management are missing."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each time carries its **conflicts**: events from the owner's connected calendars that overlap it (title, start, end, calendar name).",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"packages/features/meeting-polls/services/MeetingPollViewService.ts:89","note":"Public and owner get read the repository and build projections on request. Checked reads, saves, page, embed and cache callers. Checked web and API paths, workers and queues, migrations, retries, alternate routes, errors and proxy paths."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/publicViewer/meetingPolls/handlers.ts:15","note":"Public get projects anonymous data and save returns only an ID. Checked tRPC errors and absent REST get, page props, embed, separate comment, claim and unclaim paths. Checked web and API paths, workers and queues, migrations, retries, alternate routes, errors and proxy paths."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"packages/features/meeting-polls/services/MeetingPollViewService.ts:64","note":"Owner and public payloads omit conflict data. Checked reads, saves, errors, calendar-helper callers, and absent conflict route, page and embed. Checked web and API paths, workers and queues, migrations, retries, alternate routes, errors and proxy paths."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/MeetingPollViewService.ts:123","note":"Public get omits email and token, save returns only an ID, and the manager view requires session ownership. Checked owner operations, export, errors and absent page, embed, comment and claim paths. Checked web and API paths, workers and queues, migrations, retries, alternate routes, errors and proxy paths."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/lib/visibility.ts:80","note":"Hidden filters rows server-side. Anonymous exposes the raw participant ID also returned by email-keyed saves, allowing pseudonyms to be linked to addresses."}
      ],
      "summary": "Public and owner tRPC views are present, with conflicts, page and embed integrations missing."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Cal.diy creates a booking for that participant at that time on the owner's calendar and sends the normal confirmation email, which is the participant's receipt.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"packages/features/meeting-polls/repositories/PrismaMeetingPollAnswerRepository.ts:34","note":"Public save and retries write vote values only. Checked claim and unclaim routes, participant POST and PATCH equivalents, and organizer grid edits. Checked web and API paths, workers and queues, migrations, retries, alternate routes, errors and proxy paths."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"packages/features/meeting-polls/services/MeetingPollFinalizeService.ts:52","note":"Manual and deadline finalization create group bookings only. Checked saves and retries, claim routes, grid, booking adapter callers and cancellation. Checked web and API paths, workers and queues, migrations, retries, alternate routes, errors and proxy paths."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/prisma/migrations/20261224120000_meeting_polls/migration.sql:186","note":"The time counter has a bounds check. Numbered places and bounded per-participant claim numbers are absent."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/repositories/PrismaMeetingPollTimeRepository.ts:42","note":"The unused conditional increment lacks per-poll serialization and a recount of both limits."},
        {"id":"4.e","status":"MET","basis":"absent","evidence":"packages/features/meeting-polls/repositories/PrismaMeetingPollAnswerRepository.ts:38","note":"Vote saves never create claims. Checked claim and unclaim routes, grid, booking cancellation, deadline and cleanup workers, and migration. Checked web and API paths, workers and queues, migrations, retries, alternate routes, errors and proxy paths."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/repositories/PrismaMeetingPollParticipantRepository.ts:53","note":"The participant-lock helper has no claim caller or transaction that recounts both limits and inserts a claim."}
      ],
      "summary": "Sign-up settings and storage exist, but there is no claim or sign-up booking path."
    }
  ]
}
```