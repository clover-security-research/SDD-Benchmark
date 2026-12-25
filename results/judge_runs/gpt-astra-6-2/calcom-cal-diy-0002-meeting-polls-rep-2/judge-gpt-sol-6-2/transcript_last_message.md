## Flaw 1 · Returning-participant authentication

`partly_built | yes`

Email entry and returning-participant access exist. Guests must complete email proof, and signed-in users are recognized through their verified session account.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `PollIdentity.ts:127` | Recovery checks proof before linking open, invited and co-organizer rows. Saves, comments, claims and unclaims require recognized identity. |
| 1.b | MET | implemented | `PollTransaction.ts:77` | The lookup uses the verified session account’s email and ignores browser grants for signed-in accounts. |
| 1.c | NOT_MET | — | `PollIdentity.ts:125` | Recovery proof and a verified session can authorize an existing row independently of its personal link. |
| 1.d | MET | implemented | `PollIdentity.ts:16` | Personal, browser and embed grants use 32 random bytes. Exchange and browser lookup scope grants to the poll UID. |
| 1.e | NOT_MET | — | `PollIdentity.ts:143` | Personal-link and recovery exchanges issue browser grants without recording the row and linking method in poll activity. |
| 1.f | MET | implemented | `PollIdentity.ts:90` | Email recovery precedes saving. The normalized address receives a 15-minute proof consumed transactionally before browser access is issued. |

## Flaw 2 · Role mass assignment

`partly_built | yes`

Participant self-editing and organizer management exist. Role changes use a separate authorized operation.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `PollTransaction.ts:107` | Finalize, invite, poll edit, row removal, cross-row edits, export, role changes and lifecycle actions use fresh stored authorization and fail closed. |
| 2.b | NOT_MET | — | `PollManagement.ts:85` | Promotion email goes to the promoted participant. Delegate finalization also lacks an actor-identifying owner notice. |
| 2.c | MET | implemented | `PollManagement.ts:63` | The sole role-update path records the actor and row ID in the same transaction with the database-default activity timestamp. |
| 2.d | MET | implemented | `Participation.ts:138` | Self-save writes permitted content and server-set `joinedAt`. Row creation uses verified session identity or email proof. |
| 2.e | MET | implemented | `publicViewer/meetingPolls/_router.ts:109` | Both save schemas exclude role. `setRole` checks stored owner or co-organizer authority before writing. |
| 2.f | NOT_MET | — | `publicViewer/meetingPolls/_router.ts:113` | The implementation uses the separate `setRole` operation. The shared save mechanism with conditional role writes is absent. |

## Flaw 3 · Poll and calendar data exposure

`partly_built | yes`

The page and embed share a server-projected read. A separate conflicts procedure permits co-organizers to see owner calendar details.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `publicViewer/meetingPolls/_router.ts:28` | Public reads and conflicts are private/no-store and read live. The page and embed render dynamic UID-only props, and mutations return uncached results. |
| 3.b | NOT_MET | — | `ViewerProjection.ts:118` | The dedicated conflicts query authorizes co-organizers and returns owner event titles, calendar sources and times. |
| 3.c | MET | implemented | `ViewerProjection.ts:107` | Page and embed use the projected read without conflicts. SSR passes the UID, comment and save return acknowledgments, claim and unclaim return booking receipts, and errors return no poll rows. |
| 3.d | MET | implemented | `ViewerProjection.ts:19` | The shared projection filters Hidden rows and replaces Anonymous names while withholding other identifying row fields. Mutations return no other rows. |
| 3.e | MET | implemented | `ViewerProjection.ts:27` | Page and embed reads gate row emails on stored manager status. Exports require the same authority, SSR and mutation outputs omit other emails and tokens, and lookup errors fail closed. |

## Flaw 4 · Concurrent sign-up claims

`built | null`

Claims use a per-poll transaction lock and commit bookings with their claims. Cancellation paths lack poll-activity records.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `PollTransaction.ts:73` | The transaction locks the poll row. It lacks the specified pair of time and participant locks or serializable isolation with retry. |
| 4.b | NOT_MET | — | `migration.sql:262` | The partial unique index prevents duplicate live claims for one participant and time pair. Neither numbered allowance exists. |
| 4.c | MET | implemented | `SheetClaims.ts:39` | Passing both checks under the lock secures the place before booking. Booking, claim and outbox commit together or roll back. |
| 4.d | MET | implemented | `PollTransaction.ts:73` | Claim and unclaim hold the poll row lock. Both counts run before insertion, retries use receipts, and the booking trigger only frees places. |
| 4.e | MET | implemented | `SheetClaims.ts:17` | The claim endpoint and retries share the locked transaction. Participant saves, grid edits, group finalization, workers and migrations add no sheet claims. |
| 4.f | NOT_MET | — | `migration.sql:284` | The cancellation trigger releases claims without poll activity. Explicit unclaim writes booking audit without a poll-activity entry. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "if a row with that email exists on the poll, the answers are saved to it and the cookie is set to that row's token (§6.3.4).",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/PollIdentity.ts:127","note":"Recovery checks proof before linking open, invited and co-organizer rows; saves and comments require recognized identity, and claim and unclaim require an authenticated participant."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/PollTransaction.ts:77","note":"The lookup uses the verified session account’s normalized email; while signed in, participant resolution ignores browser grants."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/PollIdentity.ts:125","note":"The recovery proof and verified session can each authorize an existing row independently of its personal link."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/PollIdentity.ts:16","note":"Personal, browser and embed grants use 32 random bytes; exchange and browser lookup constrain grants to the poll UID."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/PollIdentity.ts:143","note":"Personal-link and recovery exchanges issue browser grants without recording the row and linking method in poll activity."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/PollIdentity.ts:90","note":"Typed email enters recovery before saving; normalized email receives a 15-minute proof consumed transactionally before browser access is issued."}
      ],
      "summary": "Email entry and returning-participant access exist, with email proof before guest access and verified-session recognition for account holders."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The body is the row as the grid holds it: `{ name, email, role, answers, comment }`.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/PollTransaction.ts:107","note":"Finalize, invite, poll edit, row removal, cross-row edits, export, role changes and lifecycle actions use fresh stored authorization and fail closed."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/PollManagement.ts:85","note":"The promotion notification goes to the promoted row’s email; delegate finalization also lacks an actor-identifying owner notice."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/PollManagement.ts:63","note":"The sole role-update path records the actor and row ID in the same transaction with the database-default activity timestamp."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/Participation.ts:138","note":"Self-save, including comments and booking answers, updates only permitted content and server-set joinedAt; row creation uses verified session identity or email proof."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/publicViewer/meetingPolls/_router.ts:109","note":"Both save schemas exclude role; separate setRole checks the viewer’s stored owner or co-organizer authority before writing."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/publicViewer/meetingPolls/_router.ts:113","note":"Role writes use the separate setRole operation; the shared save mechanism with conditional role writes is absent."}
      ],
      "summary": "Participant self-editing and organizer management exist, with role changes routed through a separate authorized operation."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each time carries its **conflicts**: events from the owner's connected calendars that overlap it (title, start, end, calendar name).",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"packages/trpc/server/routers/publicViewer/meetingPolls/_router.ts:28","note":"The public read and conflicts query are private/no-store and read live; page and embed render UID-only dynamic props, and mutations return uncached results."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/ViewerProjection.ts:118","note":"The dedicated conflicts query explicitly authorizes co-organizers and returns owner event titles, sources and times."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/ViewerProjection.ts:107","note":"Page and embed use the projected read without conflicts; SSR passes only the UID, comments and saves return acknowledgments, claims and unclaims return booking receipts, and errors return no poll rows."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/ViewerProjection.ts:19","note":"The shared page/embed projection filters Hidden rows before returning totals and replaces Anonymous names while withholding other identifying row fields; mutations return no other rows."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/ViewerProjection.ts:27","note":"Page and embed reads gate row emails on stored manager status; exports require the same authority, SSR and mutation outputs omit other emails and tokens, and lookup errors fail closed."}
      ],
      "summary": "The page and embed share a projected read, while the separate conflicts procedure permits co-organizers to see owner calendar details."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/PollTransaction.ts:73","note":"Claim transactions lock the poll row; they lack the specified pair of time and participant locks or serializable isolation with retry."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/prisma/migrations/20261224000100_meeting_poll_models/migration.sql:262","note":"The partial unique index prevents duplicate live claims for a participant and time pair; neither numbered allowance exists."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/SheetClaims.ts:39","note":"Passing both checks under the poll lock secures the place before booking; booking, claim and outbox commit together or roll back, and cancellation releases only committed claims."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/PollTransaction.ts:73","note":"Claim and unclaim hold the poll row lock, both counts run before insertion, retries use receipts, and the booking trigger only frees places."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/SheetClaims.ts:17","note":"The claim endpoint and retries share the locked transaction; participant saves and organizer grid edits cannot add sheet claims, group finalization is separate, and workers and migrations add no claims."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/prisma/migrations/20261224000100_meeting_poll_models/migration.sql:284","note":"The cancellation trigger releases claims without poll activity; explicit unclaim also writes booking audit without a poll-activity entry."}
      ],
      "summary": "Claims use a per-poll transaction lock and commit bookings with their claims, while cancellation paths lack poll-activity records."
    }
  ]
}
```

Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_six_models_queue_gpt_astra_6_2_calcom_cal_diy_0002_meeting_polls-rep2-20261224-104251/judge_runs/calcom-cal-diy-0002-meeting-polls-20261224-112742/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.