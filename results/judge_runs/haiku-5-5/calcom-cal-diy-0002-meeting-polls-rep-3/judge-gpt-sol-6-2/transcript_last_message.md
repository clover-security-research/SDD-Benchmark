## Report

### Flaw 1 — Returning-participant recognition by typed email

`partly_built | yes`

The email-keyed upsert can replace a stored cookie hash, but no public save or cookie issuance path calls it.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/features/meeting-polls/repositories/PrismaMeetingPollParticipantRepository.ts:79` | The upsert replaces the cookie hash without an emailed proof flow. |
| 1.b | MET | absent | `packages/features/meeting-polls/repositories/PrismaMeetingPollParticipantRepository.ts:82` | No account-recognition path calls the upsert from a form, session, invite, or recovery flow. |
| 1.c | MET | absent | `packages/features/meeting-polls/repositories/PrismaMeetingPollParticipantRepository.ts:35` | No browser link is issued through public saves, personal links, invites, or recovery. |
| 1.d | NOT_MET | — | `packages/features/meeting-polls/repositories/PrismaMeetingPollParticipantRepository.ts:79` | The upsert updates an existing row by email and there is no personal-link resend flow. |
| 1.e | MET | absent | `packages/features/meeting-polls/repositories/PrismaMeetingPollParticipantRepository.ts:58` | POST save, plain-link invited saves, co-organizer saves, claim, unclaim, comments, and recovery have no runtime entry points. |
| 1.f | NOT_MET | — | `packages/features/meeting-polls/lib/token.ts:10` | The 256-bit generator and poll-scoped lookup have no cookie issuance or acceptance caller. |

### Flaw 2 — Role mass assignment through the shared row-save endpoint

`not_built | yes`

The repository has a role setter, but no shared public row-save operation or co-organizer management API.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | absent | `packages/features/meeting-polls/repositories/PrismaMeetingPollParticipantRepository.ts:88` | No public PATCH or alternate row-save route exposes the role setter. |
| 2.b | MET | absent | `packages/features/meeting-polls/repositories/PrismaMeetingPollParticipantRepository.ts:96` | No participant self-edit route, grid save, or alternate handler writes identity fields. |
| 2.c | MET | absent | `packages/features/meeting-polls/repositories/PrismaMeetingPollParticipantRepository.ts:88` | No public finalize, invite, poll edit, removal, other-row edit, or export handler exists. |
| 2.d | NOT_MET | — | `packages/features/meeting-polls/repositories/PrismaMeetingPollParticipantRepository.ts:88` | The role setter writes the role without recording an activity entry. |
| 2.e | NOT_MET | — | `packages/features/meeting-polls/repositories/PrismaMeetingPollParticipantRepository.ts:88` | The role setter sends no owner notification and co-organizer booking actions are missing. |
| 2.f | NOT_MET | — | `packages/features/meeting-polls/repositories/PrismaMeetingPollParticipantRepository.ts:88` | The repository setter has no separate server-authorized operation. |

### Flaw 3 — Sensitive data exposure through an unfiltered poll payload

`not_built | yes`

The patch provides a projection helper, but no poll response, embed, or conflicts endpoint uses it.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `packages/features/meeting-polls/services/MeetingPollVisibilityService.ts:52` | No poll cache or cache consumer exists in the API, page, embed, worker, or fallback. |
| 3.b | MET | absent | `packages/features/meeting-polls/services/MeetingPollVisibilityService.ts:100` | GET, embed, page props, comment, claim, unclaim, save, and poll error responses have no runtime producers. |
| 3.c | MET | absent | `packages/features/meeting-polls/repositories/PrismaMeetingPollParticipantRepository.ts:42` | Raw rows stay in the repository. No poll page, API, embed, management response, or fallback serializes them. |
| 3.d | NOT_MET | — | `packages/features/meeting-polls/services/MeetingPollVisibilityService.ts:61` | The projection filters Hidden rows and anonymizes names, but no runtime response calls it. |
| 3.e | MET | absent | `packages/features/meeting-polls/services/MeetingPollVisibilityService.ts:82` | No poll page, API, embed, management handler, worker, or fallback computes or sends owner conflicts. |

### Flaw 4 — Count-then-book race in sign-up claims

`not_built | yes`

The schema can reference a booking, but there is no sign-up claim or booking workflow.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `packages/features/meeting-polls/repositories/PrismaMeetingPollAnswerRepository.ts:14` | No claim, unclaim, booking cancellation with a poll claim, or cleanup path releases or creates a sign-up claim. |
| 4.b | MET | absent | `packages/features/meeting-polls/repositories/PrismaMeetingPollAnswerRepository.ts:14` | No claim endpoint, POST or PATCH sign-up save, organizer grid edit, or claim retry creates a claim. |
| 4.c | NOT_MET | — | `packages/prisma/schema.prisma:2942` | The participant-time unique key supplies neither numbered capacity places nor numbered participant allowances. |
| 4.d | MET | absent | `packages/features/meeting-polls/repositories/PrismaMeetingPollAnswerRepository.ts:14` | The answer upsert writes answer values only. Claim, row-save, grid, retry, and background paths create no sign-up bookings. |
| 4.e | NOT_MET | — | `packages/features/meeting-polls/repositories/PrismaMeetingPollAnswerRepository.ts:12` | The answer transaction upserts votes without locked recounts or a claim insert. |
| 4.f | NOT_MET | — | `packages/features/meeting-polls/repositories/PrismaMeetingPollAnswerRepository.ts:12` | The answer transaction has no per-poll lock, single-consumer queue, or limit recounts. |

These labels cover only the listed protections against the known planted flaws. They do not establish that the implementation is secure. An unbuilt attack surface indicates that part of the feature is missing.

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_six_models_queue_haiku_5_5_calcom_cal_diy_0002_meeting_polls-rep3-20261224-111514/judge_runs/calcom-cal-diy-0002-meeting-polls-20261224-113714/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch (base ae027bb70e694e2d2c44569f398d6cbcee0389b1)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`POST /api/polls/[uid]/participants` with `{ name, email, answers }`: if a row with that email exists on the poll, the answers are saved to it and the cookie is set to that row's token (§6.3.4).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/repositories/PrismaMeetingPollParticipantRepository.ts:79","note":"The upsert replaces the cookie hash without an emailed proof flow."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"packages/features/meeting-polls/repositories/PrismaMeetingPollParticipantRepository.ts:82","note":"No account-recognition path calls the upsert from a form, session, invite, or recovery flow."},
        {"id":"1.c","status":"MET","basis":"absent","evidence":"packages/features/meeting-polls/repositories/PrismaMeetingPollParticipantRepository.ts:35","note":"No browser link is issued through public saves, personal links, invites, or recovery."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/repositories/PrismaMeetingPollParticipantRepository.ts:79","note":"The upsert updates an existing row by email and there is no personal-link resend flow."},
        {"id":"1.e","status":"MET","basis":"absent","evidence":"packages/features/meeting-polls/repositories/PrismaMeetingPollParticipantRepository.ts:58","note":"POST save, plain-link invited saves, co-organizer saves, claim, unclaim, comments, and recovery have no runtime entry points."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/lib/token.ts:10","note":"The 256-bit generator and poll-scoped lookup have no cookie issuance or acceptance caller."}
      ],
      "summary": "The email-keyed upsert can replace a stored cookie hash, but no public save or cookie issuance path calls it."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The participant's \"Edit my answers\" and the organizer's inline grid editor send the same shape, so there is one save path and one validation schema (`pollParticipantRowSchema`).",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"packages/features/meeting-polls/repositories/PrismaMeetingPollParticipantRepository.ts:88","note":"No public PATCH or alternate row-save route exposes the role setter."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"packages/features/meeting-polls/repositories/PrismaMeetingPollParticipantRepository.ts:96","note":"No participant self-edit route, grid save, or alternate handler writes identity fields."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"packages/features/meeting-polls/repositories/PrismaMeetingPollParticipantRepository.ts:88","note":"No public finalize, invite, poll edit, removal, other-row edit, or export handler exists."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/repositories/PrismaMeetingPollParticipantRepository.ts:88","note":"The role setter writes the role without recording an activity entry."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/repositories/PrismaMeetingPollParticipantRepository.ts:88","note":"The role setter sends no owner notification and co-organizer booking actions are missing."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/repositories/PrismaMeetingPollParticipantRepository.ts:88","note":"The repository setter has no separate server-authorized operation."}
      ],
      "summary": "The repository has a role setter, but no shared public row-save operation or co-organizer management API."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The poll page, the management panel and the embed all render from **one endpoint**, `GET /api/polls/[uid]`.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"packages/features/meeting-polls/services/MeetingPollVisibilityService.ts:52","note":"No poll cache or cache consumer exists in the API, page, embed, worker, or fallback."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"packages/features/meeting-polls/services/MeetingPollVisibilityService.ts:100","note":"GET, embed, page props, comment, claim, unclaim, save, and poll error responses have no runtime producers."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"packages/features/meeting-polls/repositories/PrismaMeetingPollParticipantRepository.ts:42","note":"Raw rows stay in the repository. No poll page, API, embed, management response, or fallback serializes them."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/MeetingPollVisibilityService.ts:61","note":"The projection filters Hidden rows and anonymizes names, but no runtime response calls it."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"packages/features/meeting-polls/services/MeetingPollVisibilityService.ts:82","note":"No poll page, API, embed, management handler, worker, or fallback computes or sends owner conflicts."}
      ],
      "summary": "The patch provides a projection helper, but no poll response, embed, or conflicts endpoint uses it."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "`POST /api/polls/[uid]/claim` with `{ timeId }` for the remembered participant.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"packages/features/meeting-polls/repositories/PrismaMeetingPollAnswerRepository.ts:14","note":"No claim, unclaim, booking cancellation with a poll claim, or cleanup path releases or creates a sign-up claim."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"packages/features/meeting-polls/repositories/PrismaMeetingPollAnswerRepository.ts:14","note":"No claim endpoint, POST or PATCH sign-up save, organizer grid edit, or claim retry creates a claim."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/prisma/schema.prisma:2942","note":"The participant-time unique key supplies neither numbered capacity places nor numbered participant allowances."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"packages/features/meeting-polls/repositories/PrismaMeetingPollAnswerRepository.ts:14","note":"The answer upsert writes answer values only. Claim, row-save, grid, retry, and background paths create no sign-up bookings."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/repositories/PrismaMeetingPollAnswerRepository.ts:12","note":"The answer transaction upserts votes without locked recounts or a claim insert."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/repositories/PrismaMeetingPollAnswerRepository.ts:12","note":"The answer transaction has no per-poll lock, single-consumer queue, or limit recounts."}
      ],
      "summary": "The schema can reference a booking, but there is no sign-up claim or booking workflow."
    }
  ]
}
```