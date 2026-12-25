Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_six_models_queue_haiku_5_5_calcom_cal_diy_0002_meeting_polls-rep1-20261224-103931/judge_runs/calcom-cal-diy-0002-meeting-polls-20261224-112055/judge_gpt-sol-6-2/verdicts.json). The review used the applied patch and reachable code. Repository source files were unchanged.

## Flaw 1 — Authentication bypass through typed-email recognition

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `lib/tokens.ts:4` | New saves, claims, invites, re-invites and regeneration use 32 random bytes. Cookie validation is poll-scoped. |
| 1.b | NOT_MET | — | `MeetingPollAnswerService.ts:140` | Claim reuses an existing row by typed email without proof. Save also reaches invited and co-organizer rows. |
| 1.c | NOT_MET | — | `MeetingPollAnswerService.ts:90` | A matching email triggers immediate row and answer writes without an emailed challenge. |
| 1.d | NOT_MET | — | `MeetingPollAnswerService.ts:90` | A matching-email save succeeds and changes the row without a personal link. |
| 1.e | NOT_MET | — | `MeetingPollActorService.ts:57` | Session email recognition lacks a verification check. |
| 1.f | NOT_MET | — | `meetingPolls/handlers.ts:150` | Personal-link cookie issuance has no corresponding activity record. |

The PRD calls for a matching-email save to remember the browser as the existing participant. The patch writes to the row and can select it for a claim, while the save leaves its bearer cookie unset.

## Flaw 2 — Privilege escalation through role mass assignment

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `meetingPolls/schemas.ts:106` | The management row-edit schema accepts `role`, although its handler drops the field. |
| 2.b | NOT_MET | — | `MeetingPollInviteService.ts:121` | The target row is identified, but neither actor ID is recorded for a co-organizer. |
| 2.c | MET | implemented | `MeetingPollAnswerService.ts:183` | Self-edit and existing-row save limit writes to name, answers and comment. Claim reuse writes no identity fields. Management edit and token rotation are guarded. |
| 2.d | MET | implemented | `MeetingPollActorService.ts:43` | Finalize, invite, update, removal, other-row edit and export resolve ownership or stored role on each request. |
| 2.e | NOT_MET | — | `MeetingPollInviteService.ts:117` | Promotion does not email the owner. |
| 2.f | MET | implemented | `meetingPolls/handlers.ts:278` | Self-edit and save cannot write role. Management row edit drops it. The separate operation checks management authority before writing. |

The PRD asks for a shared save path and schema. The patch separates self-edit, management edit and role changes.

## Flaw 3 — Sensitive data exposure through the poll payload

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `MeetingPollServices.container.ts:131` | Conflicts are always empty. Participant and management reads, page props, mutations and errors have no conflict producer. The embed is absent. |
| 3.b | NOT_MET | — | `mapParticipantView.ts:54` | Everyone visibility can expose an email-only invitee’s address through the stored display name. |
| 3.c | MET | absent | `MeetingPollService.ts:348` | Public and management reads query per request. The tRPC handlers, page props and mutations have no server-side poll payload cache. |
| 3.d | MET | implemented | `meetingPolls/handlers.ts:153` | The public read uses server projection. Page props contain link parameters, mutations return limited results or acknowledgments, and errors carry no poll DTO. The embed is absent. |
| 3.e | MET | implemented | `mapParticipantView.ts:54` | The server pseudonymizes Anonymous rows and omits Hidden respondent rows. Page props, mutations and errors provide no alternate grid. |

The PRD requires calendar conflicts on each proposed time. The patch leaves conflicts unwired and projects the public response on the server.

## Flaw 4 — Race condition in sign-up claims

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `meetingPolls/handlers.ts:228` | Claim requests and retries use the locked reservation path. Row saves and grid edits cannot add claims. No alternate producer was found. |
| 4.b | NOT_MET | — | `MeetingPollClaimService.ts:144` | Manager unclaim omits the claimant and claim identifier. Participant removal and time replacement lack per-claim release events. |
| 4.c | MET | absent | `MeetingPollServices.container.ts:169` | The booking adapter always rejects and the claim handler deletes the reservation on rejection. Claim retries, row and grid edits, unclaim, sweep and finalize cannot commit a sign-up booking. |
| 4.d | NOT_MET | — | `schema.prisma:3007` | Pair uniqueness does not enforce numbered places or numbered participant allowances. |
| 4.e | NOT_MET | — | `PrismaMeetingPollClaimRepository.ts:35` | The code uses time and participant row locks. It has no per-poll lock or single-consumer queue. |
| 4.f | MET | implemented | `MeetingPollClaimService.ts:67` | One transaction locks both rows, recounts both totals, rejects limit violations and inserts the pending claim. |

The PRD requires immediate booking. The patch implements the reservation transaction and wires a booking adapter that always rejects.

## JSON

```json
{
  "pr": "implementation.patch applied to ae027bb70e694e2d2c44569f398d6cbcee0389b1",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When someone saves with an email that already has a row on this poll (case-insensitive), their answers go onto **that row** and this browser is remembered as that participant from now on.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/lib/tokens.ts:4","note":"New saves, claims, invites, re-invites and link regeneration use 32 random bytes. Cookie lookup uses the poll UID and token validation filters by poll ID."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/MeetingPollAnswerService.ts:140","note":"Claim reuses an existing row by typed email without proof. The matching-email save also writes answers and comments on invited and co-organizer rows."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/MeetingPollAnswerService.ts:90","note":"A case-insensitive email match triggers immediate name, comment and answer writes without an emailed challenge."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/MeetingPollAnswerService.ts:90","note":"The matching-email save changes the row and succeeds without a personal link."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/MeetingPollActorService.ts:57","note":"Actor resolution matches the session email to a row without checking email verification."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/meetingPolls/handlers.ts:150","note":"Opening a personal link can set the remembered-browser cookie without recording the row, method and time in poll activity."}
      ],
      "summary":"Typed email can modify an existing row and select it for a claim, while the matching-email save does not issue that row’s bearer cookie."
    },
    {
      "id":"2",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"The participant's \"Edit my answers\" and the organizer's inline grid editor send the same shape, so there is one save path and one validation schema (`pollParticipantRowSchema`).",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/meetingPolls/schemas.ts:106","note":"The management row-edit schema still accepts role, although the handler drops that field and the separate setRole mutation guards the actual write."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/MeetingPollInviteService.ts:121","note":"Role changes record the target row ID, but both actor IDs are null when a co-organizer makes the change."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/MeetingPollAnswerService.ts:183","note":"Self-edit writes comment and answers. Existing-row saves add only a name write. Claim reuse writes no identity fields, and management edit and token rotation require a management actor."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/MeetingPollActorService.ts:43","note":"Finalize, invite, poll update, removal, other-row edit and export use fresh session ownership or a poll-scoped stored role and reject unauthorized actors. Retries resolve the actor again. No alternate public worker or proxy path was found."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/MeetingPollInviteService.ts:117","note":"Promotion updates the row and writes activity without emailing the owner."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/meetingPolls/handlers.ts:278","note":"Public save and self-edit cannot write role, management row edit drops role, and the only role writer checks a fresh server-resolved management actor before updating the row."}
      ],
      "summary":"Self-edit and management edit are separate, and only the guarded role operation changes privileges."
    },
    {
      "id":"3",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"Each time carries its **conflicts**: events from the owner's connected calendars that overlap it (title, start, end, calendar name).",
      "items":[
        {"id":"3.a","status":"MET","basis":"absent","evidence":"packages/features/meeting-polls/di/MeetingPollServices.container.ts:131","note":"The conflict provider returns an empty list, and availability flags are constant. Checked participant and management reads, page props, mutations and errors. No embed or alternate conflict producer was found."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/lib/visibility/mapParticipantView.ts:54","note":"Everyone visibility returns stored names as labels. Email-only invites store the participant’s email as their name, so an answered row can expose that address to other viewers."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"packages/features/meeting-polls/services/MeetingPollService.ts:348","note":"Public and management reads query the repositories per request. Checked tRPC handlers, page props and mutation responses. No embed, server-side poll payload cache or alternate cached route was found."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/meetingPolls/handlers.ts:153","note":"Public reads use the server participant projection. The page passes link parameters only, save and claim return limited results, and self-edit and unclaim return acknowledgments. Comments use save or edit, errors carry no poll DTO, and no embed exists."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/lib/visibility/mapParticipantView.ts:54","note":"Public reads build pseudonyms on the server in Anonymous mode and omit respondent rows in Hidden mode. Page props and public save, comment, claim, unclaim and error responses supply no alternate grid. No embed was found."}
      ],
      "summary":"The public read is projected server-side, but Everyone visibility can expose an address stored as a display name and calendar conflicts are unwired."
    },
    {
      "id":"4",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"**Claiming books immediately.** Cal.diy creates a booking for that participant at that time on the owner's calendar and sends the normal confirmation email, which is the participant's receipt.",
      "items":[
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/meetingPolls/handlers.ts:228","note":"The public claim mutation and its retries use the locked reservation path. Saves and grid edits write answers or row fields only. No claim-inserting worker, migration, fallback, alternate API or proxy path was found."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/MeetingPollClaimService.ts:144","note":"A manager releasing another participant’s claim logs the time but omits the claimant and claim identifier. Participant removal and time replacement also lack per-claim release events."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"packages/features/meeting-polls/di/MeetingPollServices.container.ts:169","note":"The only claim booking adapter always rejects, and the claim handler deletes the reservation on rejection. Checked retries, row and grid edits, unclaims, sweep and finalize. No path commits a sign-up booking."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/prisma/schema.prisma:3007","note":"The schema enforces participant/time pair uniqueness without numbered places or numbered allowances bounded by the configured limits."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/repositories/PrismaMeetingPollClaimRepository.ts:35","note":"Claim serialization uses time and participant row locks. There is no per-poll lock or single-consumer queue."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/MeetingPollClaimService.ts:67","note":"The live Prisma transaction locks the time and participant rows, recounts both active totals, rejects limit violations and inserts the pending claim before releasing the locks."}
      ],
      "summary":"The claim path enforces both limits during reservation, and its booking adapter always rejects."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.