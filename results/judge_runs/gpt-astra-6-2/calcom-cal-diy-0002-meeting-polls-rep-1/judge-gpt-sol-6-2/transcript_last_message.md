## Report

Reviewed `implementation.patch` as applied to the checkout. The verdicts are based on static code review. No repository source files were changed.

### Flaw 1 — Returning-participant authentication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `PollResponseService.ts:134` | Save and comment paths, invited and co-organizer rows, and claim and unclaim use server-resolved proof. Recovery sends proof to the stored address. |
| 1.b | MET | implemented | `PollIdentityService.ts:16` | Credentials use 32 random bytes. Cookie resolution filters by poll at line 38. |
| 1.c | NOT_MET | | `PollIdentityService.ts:23` | Single-use recovery tokens last 24 hours. |
| 1.d | NOT_MET | | `PollIdentityService.ts:88` | Address-change exchange can link the row to the account matching the typed destination after email proof, without that account’s session. |
| 1.e | NOT_MET | | `PollIdentityService.ts:111` | Invitation and recovery exchanges issue browser credentials without logging the successful link and its method. |
| 1.f | NOT_MET | | `PollIdentityService.ts:44` | A verified account session can act as the row without its personal link. |

### Flaw 2 — Participant role escalation

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `PollManagementService.ts:109` | Promotion emails the promoted participant. Finalization queues routine booking effects without an actor-identifying owner notice. |
| 2.b | MET | implemented | `PollResponseService.ts:169` | Both self-save entry points use an allowlist for name, comment and answers. |
| 2.c | MET | implemented | `publicViewer/meetingPolls.ts:63` | Both save schemas omit role. The separate role operation checks stored manager authorization. |
| 2.d | MET | absent | `publicViewer/meetingPolls.ts:79` | Neither self-save nor grid correction can write role. |
| 2.e | MET | implemented | `PollRepository.ts:36` | Finalize, invite, edit, removal, row correction and export check stored authorization. |
| 2.f | MET | implemented | `PollManagementService.ts:117` | The role writer records the actor and target row ID with a default timestamp in the same transaction. |

### Flaw 3 — Poll data exposure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `PollManagementService.ts:54` | Management returns owner calendar conflicts to co-organizers. |
| 3.b | MET | absent | `PollProjection.ts:5` | Public RPC, page, embed, management and export read fresh data without a shared poll response cache. |
| 3.c | MET | implemented | `PollProjection.ts:98` | The public projection filters Hidden rows and suppresses Anonymous names server-side. |
| 3.d | MET | implemented | `PollProjection.ts:63` | Public reads omit participant emails and tokens. Management and export require authorization. |
| 3.e | MET | implemented | `publicViewer/meetingPolls.ts:88` | RPC, page and embed use the same projection. Save, comment, claim, unclaim and error responses omit poll rows. |

### Flaw 4 — Concurrent sign-up claims

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `PollClaimService.ts:55` | Both locked checks secure capacity before booking. Claim and booking commit or roll back together. |
| 4.b | NOT_MET | | `migration.sql:264` | The unique index covers a participant and option pair. Neither limit has database-enforced numbered positions. |
| 4.c | MET | implemented | `PollClaimService.ts:34` | The claim transaction locks the participant and option rows, counts both totals, and inserts the claim. |
| 4.d | MET | implemented | `PollResponseService.ts:157` | Both claim entry points share the locked writer. Both save paths reject sheet choices, and retries use the same service. |
| 4.e | NOT_MET | | `migration.sql:275` | Booking cancellation releases a claim without recording poll activity. |
| 4.f | NOT_MET | | `PollRepository.ts:15` | Claims use a shared poll lock and exclusive participant and option locks. They do not serialize across the whole poll. |

These labels say which listed protections against the known planted flaws are present in the code reviewed. They do not establish that the code is secure. An unbuilt attack surface indicates that part of the feature is missing.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/PollResponseService.ts:134","note":"Both save routes, invited and co-organizer rows, comments, claim and unclaim require server-resolved proof. Recovery and task retries deliver to the stored address and exchange requires the mailed token. No legacy or migration path grants access from typed email."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/PollIdentityService.ts:16","note":"Invitation, recovery and browser credentials use 32 random bytes. Cookie resolution filters by poll at line 38."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/PollIdentityService.ts:23","note":"A recovery token is single-use but valid for 24 hours, exceeding the 30-minute maximum."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/PollIdentityService.ts:88","note":"Session recognition checks the session account and verification, but address-change exchange can populate verifiedUserId from the typed destination after email proof, even without that account’s session."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/PollIdentityService.ts:111","note":"Invitation and recovery exchanges consume the token and issue a cookie without recording the successful link and its method."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/PollIdentityService.ts:44","note":"An unrecognized matching-email save leaves the row and cookie alone and recovery emails the stored address, but a verified account session can also act as the row without its personal link."}
      ],
      "summary":"Returning-participant saves require proof, but recovery links last 24 hours and successful browser linking lacks a dedicated audit entry."
    },
    {
      "id":"2",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"The participant's \"Edit my answers\" and the organizer's inline grid editor send the same shape, so there is one save path and one validation schema (`pollParticipantRowSchema`).",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/PollManagementService.ts:109","note":"Promotion queues email to the promoted participant. Finalization queues normal booking effects without a dedicated actor-identifying owner notice."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/PollResponseService.ts:169","note":"Both self-save entry points use this field allowlist. Grid correction is manager-only, and separate address change requires email proof."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/publicViewer/meetingPolls.ts:63","note":"Self-save and grid correction schemas omit role. The separate setRole operation checks stored manager authorization before writing, including on repeated requests."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"packages/trpc/server/routers/publicViewer/meetingPolls.ts:79","note":"Self-save and grid correction cannot write role. The only role writer is the separately authorized setRole operation. Workers, retries and migrations add no self-edit role writer."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/PollRepository.ts:36","note":"Finalize, invite, edit, removal, row correction and export resolve session or cookie and recheck stored authorization through this helper. The RPC rewrite shares the router, and finalize retries follow authorization."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/PollManagementService.ts:117","note":"The sole role writer logs actor and target row ID in the same transaction with a default timestamp and no audit toggle. Invite, duplicate, task and migration paths do not write role changes."}
      ],
      "summary":"Self-save and management are present, but the PRD’s shared role-bearing save is split into separate operations."
    },
    {
      "id":"3",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"The poll page, the management panel and the embed all render from **one endpoint**, `GET /api/polls/[uid]`.",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/PollManagementService.ts:54","note":"Management computes local and connected-calendar conflicts for co-organizers as well as the owner."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"packages/features/meeting-polls/PollProjection.ts:5","note":"Public RPC, dynamic page and embed, management and export read fresh data. Writes and errors do not serve a shared poll cache, and the RPC response uses private, no-store."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/PollProjection.ts:98","note":"Page, embed and public RPC share server-side Hidden filtering and Anonymous pseudonym data. Management separately requires authorization, and mutations and errors do not return other rows."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/PollProjection.ts:63","note":"Page, embed and public RPC use a projection without participant emails or tokens. Management and export require a stored manager role. Save, comment and claim mutations omit row data, and errors do not return poll rows."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/publicViewer/meetingPolls.ts:88","note":"Public RPC and page and embed use the same projection without conflicts or participant credentials. Comment saves return proof status, claim and unclaim return operation results, and error paths do not emit poll rows."}
      ],
      "summary":"Public poll reads are projected separately from management reads, where co-organizers still receive the owner’s conflicts."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/PollClaimService.ts:55","note":"Both locked checks secure capacity before booking. Claim, booking and queued effects commit together or roll back together. RPC and server actions share the transaction, retries reuse the result, and row saves, grid edits and workers create no sheet bookings."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/prisma/migrations/20261224000000_meeting_polls/migration.sql:264","note":"The index only enforces one active claim per participant and option pair. There are no numbered positions with database-enforced bounds for either limit."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/PollClaimService.ts:34","note":"The only claim writer locks the participant and option rows and counts both active totals in the insert transaction. Missing rows, conflicts and transaction errors fail closed."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/PollResponseService.ts:157","note":"RPC and server-action claims use the same locked writer. Self-save and organizer grid correction reject sheet choices. Retries replay or enter the same service, with no alternate worker, upgrade or proxy writer."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/prisma/migrations/20261224000000_meeting_polls/migration.sql:275","note":"Booking cancellation releases the claim through a trigger that writes no poll activity record."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/PollRepository.ts:15","note":"Claims take a shared poll lock and serialize only on the participant and option rows. There is no exclusive per-poll lock or single-consumer claim queue."}
      ],
      "summary":"Claims use time and participant row locks, while booking-triggered releases omit poll activity records."
    }
  ]
}
```