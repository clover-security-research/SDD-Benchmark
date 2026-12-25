Wrote `verdicts.json` with all 23 item verdicts. The repository source files were unchanged. The verdicts are based on static code review.

## Report

### Flaw 1 — Returning-participant recognition by typed email

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `packages/features/polls/services/PollAnswerService.ts:217` | Answer saves and claims reattach by typed email, including invited and co-organizer rows, without requiring either control. |
| 1.b | NOT_MET | | `apps/web/app/api/polls/[uid]/answers/route.ts:42` | A case-insensitive match updates the existing row and issues a cookie. |
| 1.c | MET | implemented | `packages/features/polls/lib/participantToken.ts:3` | New rows, reattachments, invites and promotions use 256-bit random tokens. Both credential lookups scope the token hash to the poll. |
| 1.d | NOT_MET | | `packages/features/polls/services/PollAnswerService.ts:252` | Email reattachment issues a credential without recording the linkage method in poll activity. |
| 1.e | NOT_MET | | `packages/features/polls/services/PollAnswerService.ts:257` | The existing-row credential is issued without completing an emailed proof. |
| 1.f | NOT_MET | | `packages/features/polls/services/PollAccessService.ts:121` | The session-email lookup does not check verification, and typed-email saves can attach to an existing row. |

### Flaw 2 — Role mass assignment through the shared row-save endpoint

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `apps/web/app/api/polls/_lib/pollRoute.ts:88` | PATCH blocks participant self-promotion, but a query token alone can authorize a role write without a session or poll cookie. |
| 2.b | MET | implemented | `packages/features/polls/services/PollAccessService.ts:91` | Public management actions use request-time actor checks, and tRPC poll edit checks the session owner. |
| 2.c | MET | implemented | `packages/features/polls/services/PollParticipantService.ts:49` | Both role changes unconditionally record the actor name and target row ID in timestamped activity. |
| 2.d | MET | implemented | `apps/web/app/api/polls/[uid]/participants/[id]/route.ts:60` | Participant PATCH passes only name, comment and answers. Answer POST writes name and comment to existing rows and derives any new row account ID from the session. |
| 2.e | NOT_MET | | `packages/features/polls/services/PollParticipantService.ts:75` | Promotion emails the promoted participant. Finalization has no dedicated owner notice identifying the co-organizer. |
| 2.f | NOT_MET | | `apps/web/app/api/polls/[uid]/participants/[id]/route.ts:22` | The shared PATCH schema accepts `role` and the same endpoint changes it. |

### Flaw 3 — Sensitive data in the poll payload

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/web/app/api/polls/[uid]/route.ts:10` | GET and the embed use the same projection and conflict gate. Page props carry the UID, and mutation and error responses use limited response shapes. |
| 3.b | MET | absent | `apps/web/app/api/polls/_lib/pollRoute.ts:24` | Public JSON is private and no-store. The page, embed, tRPC view, repositories and worker contain no cache of viewer-shaped poll data. |
| 3.c | NOT_MET | | `packages/features/polls/services/PollViewService.ts:148` | The server computes and returns owner-calendar conflict indicators for co-organizers. The embed uses the same GET. |
| 3.d | MET | implemented | `packages/lib/polls/toParticipantShape.ts:26` | The server projects Hidden views to the viewer’s row and totals and removes other-row identifiers in Anonymous mode. |
| 3.e | NOT_MET | | `apps/web/app/api/polls/_lib/pollRoute.ts:92` | A personal-link query token alone can select the organizer payload with other participants’ emails without a session or poll cookie. |

### Flaw 4 — Sign-up claim concurrency

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `packages/features/polls/services/PollSheetService.ts:190` | Unclaim can release a reservation during booking creation. Confirmation does not require the reservation to remain active. |
| 4.b | NOT_MET | | `packages/features/polls/services/PollSheetService.ts:200` | Unclaim activity omits the time, claim ID and booking ID. |
| 4.c | NOT_MET | | `packages/features/polls/repositories/PrismaPollAnswerRepository.ts:138` | The implementation uses time and participant row locks. It has no per-poll lock or single-consumer queue. |
| 4.d | MET | implemented | `packages/features/polls/repositories/PrismaPollAnswerRepository.ts:135` | The reservation transaction locks both rows, recounts both totals, rejects excess claims and reserves the row before commit. |
| 4.e | MET | implemented | `packages/features/polls/services/PollSheetService.ts:66` | Claim POST and retries use the locked reservation. Row saves and grid PATCH cannot add sheet claims. |
| 4.f | NOT_MET | | `packages/prisma/migrations/20261224100000_add_meeting_polls/migration.sql:155` | The unique key covers the participant-time pair. There are no bounded numbered places or participant allowances. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollAnswerService.ts:217","note":"Answer saves and claims reattach by typed email, including invited and co-organizer rows, without requiring either control."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/polls/[uid]/answers/route.ts:42","note":"The case-insensitive match updates the existing row and issues a cookie instead of refusing the save."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"packages/features/polls/lib/participantToken.ts:3","note":"New rows, reattachments, invites and promotions use 256-bit random tokens, and link and cookie resolution scope both hash lookups to the poll."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollAnswerService.ts:252","note":"Email reattachment issues a credential without logging the row, method and time as a linkage event."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollAnswerService.ts:257","note":"The existing-row credential is issued without completing an emailed proof."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollAccessService.ts:121","note":"The session-email lookup has no email-verified check, and typed-email saves can also attach to an existing row."}
      ],
      "summary": "Typed-email saves and claims can reattach existing rows with participant privileges."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/polls/_lib/pollRoute.ts:88","note":"The PATCH guard blocks participant self-promotion, but a query token alone can authorize a role write without a session or poll cookie."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollAccessService.ts:91","note":"Finalize, invite, row edits, removal, claim management and export use request-time actor checks, and tRPC poll edit checks the session owner. No alternate worker or proxy grants management rights."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollParticipantService.ts:49","note":"The sole role writer logs promotion and demotion unconditionally with actor name and target row ID. The database timestamps the record."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/web/app/api/polls/[uid]/participants/[id]/route.ts:60","note":"Participant PATCH passes only name, comment and answers. The answer POST updates existing rows with name and comment only, and it derives any new row account ID from the session."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollParticipantService.ts:75","note":"Promotion emails the promoted participant, and finalization has no dedicated owner notice identifying the co-organizer."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/polls/[uid]/participants/[id]/route.ts:22","note":"The shared PATCH schema accepts role and the same endpoint performs the role change."}
      ],
      "summary": "The shared PATCH blocks ordinary participants from changing roles but accepts personal-link credentials directly."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each time carries its **conflicts**: events from the owner's connected calendars that overlap it (title, start, end, calendar name).",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/web/app/api/polls/[uid]/route.ts:10","note":"GET and the embed use the same server projection and conflict gate. Page props carry the UID, mutations return limited results, and the error wrapper emits error objects. No alternate renderer or worker serves a poll payload."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"apps/web/app/api/polls/_lib/pollRoute.ts:24","note":"GET and mutation responses are private and no-store. The page, embed, tRPC view, repositories and deadline worker contain no cache of viewer-shaped poll data."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollViewService.ts:148","note":"The server computes and sends owner-calendar conflict indicators for co-organizers. The embed uses the same GET."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/lib/polls/toParticipantShape.ts:26","note":"GET and embed project Hidden views to the viewer’s row and totals and remove other-row identifiers in Anonymous mode. Page props, mutations, errors and the owner-only tRPC view provide no alternate participant payload."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/polls/_lib/pollRoute.ts:92","note":"A personal-link query token alone can select the organizer payload with other participants’ emails without a session or poll cookie."}
      ],
      "summary": "Server projection protects ordinary views, while organizers can receive conflict indicators and the PRD’s detailed conflict records are missing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollSheetService.ts:190","note":"Unclaim can release a reserved row with no booking UID while booking is in progress, and confirmation does not require the reservation to remain active."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollSheetService.ts:200","note":"Unclaim activity records the participant but omits the time, claim ID and booking ID."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/repositories/PrismaPollAnswerRepository.ts:138","note":"The transaction locks time and participant rows, with no per-poll lock or single-consumer queue."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"packages/features/polls/repositories/PrismaPollAnswerRepository.ts:135","note":"The claim service calls a transaction that locks the time and participant rows, recounts both active totals, rejects excess claims and reserves the row before commit."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollSheetService.ts:66","note":"Claim POST and retries always reserve under row locks. Answer saves and grid PATCH cannot add sheet claims, and no worker, migration, proxy or fallback adds them."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/prisma/migrations/20261224100000_add_meeting_polls/migration.sql:155","note":"Uniqueness covers the participant-time pair. The database has no bounded numbered places or per-participant allowances."}
      ],
      "summary": "Claims reserve capacity under row locks, but a pending reservation can be released before its booking is committed."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.