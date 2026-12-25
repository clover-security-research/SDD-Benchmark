The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_opus_5_6_calcom_cal_diy_0002_meeting_polls-rep1-20261224-203413/judge_runs/calcom-cal-diy-0002-meeting-polls-20261224-234230/judge_gpt-sol-6-2/verdicts.json) contains all 23 item verdicts. I verified the applied patch against the supplied patch and graded by static code inspection.

## Report

### Flaw 1 — Returning-participant recognition by typed email

`partly_built | yes`

Returning saves and browser recognition are implemented, with email proof required for a typed address to confer access to an existing row.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/features/polls/services/PollRecognitionService.ts:48` | Browser linkage stores recognition without recording the row, method and time in poll activity. |
| 1.b | MET | implemented | `packages/features/polls/services/PollAccessService.ts:106` | Account recognition uses verified session addresses. Answer and claim flows route typed addresses through separate proof. |
| 1.c | NOT_MET | — | `packages/features/polls/services/PollParticipantService.ts:243` | Code recovery can issue a browser cookie and permits access after confirmation without the personal link. |
| 1.d | MET | implemented | `packages/features/polls/lib/secrets.ts:16` | Personal links and browser secrets use 32 random bytes. Both recognition lookups restrict access to the current poll. |
| 1.e | MET | implemented | `packages/features/polls/services/PollConfirmationService.ts:120` | Matching addresses are normalized. A browser-bound 15-minute code is consumed in the transaction that links the row and applies held answers. Lookup failures stop the save. |
| 1.f | MET | implemented | `packages/features/polls/services/PollParticipantService.ts:213` | Saves, invited and co-organizer rows, and claims share the proof gate. Comments and unclaims require a resolved row. Recovery uses a code or mails a link to the stored address. Workers, migrations, retries and fallbacks add no typed-email linkage path. |

### Flaw 2 — Role mass assignment through row save

`partly_built | yes`

Participant edits and organizer management use separate procedures, with role changes handled by a dedicated organizer operation.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `packages/features/polls/services/PollParticipantService.ts:329` | Promotion and demotion record the actor, subject row ID and database timestamp in the role transaction. Duplication creates new rows. Workers and migrations make no existing-row role changes. |
| 2.b | MET | absent | `packages/features/polls/lib/schemas.ts:127` | Grid saves, participant answer saves and comments have no role write. The dedicated role procedure is the only existing-row role writer. |
| 2.c | MET | implemented | `packages/features/polls/services/PollParticipantService.ts:319` | Grid and self-save schemas omit role. The separate role procedure checks current organizer authority. |
| 2.d | MET | implemented | `packages/features/polls/services/PollAccessService.ts:62` | Finalize, invite, poll update, removal, grid edits and export use current stored authority. Lookup failures abort. Scheduled auto-finalization takes no public role input. |
| 2.e | MET | implemented | `packages/features/polls/services/PollParticipantService.ts:568` | Answer and comment edits take no identity fields from request input. The optional account ID comes from a verified session. The dedicated email-change procedure requires proof. |
| 2.f | NOT_MET | — | `packages/features/polls/services/PollParticipantService.ts:862` | Promotion email goes to the promoted participant. The owner email identifying the actor is missing. |

### Flaw 3 — Unfiltered poll payload and client-side visibility

`partly_built | yes`

The public page and embed receive projected views. The dedicated conflicts procedure still exposes owner calendar details to co-organizers.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/polls/services/PollConflictService.ts:32` | Co-organizers can receive the owner's event titles and calendar names through the conflicts procedure. |
| 3.b | MET | implemented | `packages/features/polls/lib/projection.ts:105` | Hidden returns the viewer's row and per-time totals. Anonymous uses numbered rows without other participants' identity fields. |
| 3.c | NOT_MET | — | `packages/features/polls/services/PollAccessService.ts:85` | Public projections omit other participants' emails and tokens. An identity lookup error rejects the request without returning the required anonymous projection. |
| 3.d | MET | implemented | `packages/trpc/server/routers/viewer/polls/procedures.ts:35` | The API uses `private, no-store`. Page, embed, mutation, error, organizer and worker paths share no viewer-shaped response cache. SSR memoizes only the title under a fixed visitor context. |
| 3.e | MET | implemented | `packages/features/polls/services/PollViewService.ts:49` | Public get and embed use projection without conflicts. SSR sends UID and title. Comments and saves use the projected view, claims and unclaims return limited results, and stale-row errors omit email, token and conflicts. |

### Flaw 4 — Sign-up claim capacity race

`built | null`

Sign-up claims and immediate booking are implemented, with time and participant locks protecting the initial booking transaction.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/polls/repositories/PrismaPollRepository.ts:93` | The poll lock is `FOR SHARE` and does not serialize all claims for the poll. |
| 4.b | MET | implemented | `packages/features/polls/services/PollClaimService.ts:325` | The guarded transaction locks the time and participant rows, reloads state, and recounts both limits before booking and claim insertion. Missing data refuses the request. Lock retries rerun the guard. |
| 4.c | NOT_MET | — | `packages/features/bookings/lib/handleNewBooking/createBooking.ts:159` | The initial booking and claim commit together. Rescheduling creates a replacement and moves the claim without checking destination capacity. Poll edits can lower capacity below existing bookings. |
| 4.d | MET | implemented | `packages/features/polls/services/PollClaimService.ts:309` | Claim and retry use the guarded insert or return an existing booking. Participant and organizer saves reject sign-up answers. Grid, scheduled jobs, migrations and fallbacks provide no separate insertion path. |
| 4.e | NOT_MET | — | `packages/features/polls/services/PollClaimService.ts:353` | Reclaim can delete a cancelled booking's claim before cleanup without recording its release. Ended claims removed with a participant also skip the unclaim entry. |
| 4.f | NOT_MET | — | `packages/prisma/schema.prisma:3079` | The participant and time pair is unique. The schema has no bounded numbered places or participant claims. |

These labels describe which listed protections against the planted flaws are present in the reviewed code. They provide no assurance about overall security. An unbuilt surface indicates that part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollRecognitionService.ts:48","note":"Browser linkage persists the recognition record without writing a poll activity entry for the row, method and time."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollAccessService.ts:106","note":"Account recognition uses only verified addresses from the session account. Answer and claim flows route typed addresses through separate email proof."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollParticipantService.ts:243","note":"A matching address enters code recovery, which can issue a browser cookie and permits access after confirmation without the personal link."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"packages/features/polls/lib/secrets.ts:16","note":"Personal links and browser secrets use 32 random bytes. Both personal-link redemption and cookie-to-row recognition restrict the lookup to the current poll."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollConfirmationService.ts:120","note":"Matching addresses are normalized and held answers wait for a browser-bound 15-minute code consumed in the transaction that links the row. Lookup failures stop the save."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollParticipantService.ts:213","note":"Answer saves, invited and co-organizer rows, and claims share the proof gate. Unclaim and comment require a resolved row. Recovery uses a code or sends a personal link to the stored address. No worker, migration, retry or fallback links a browser by typed email alone."}
      ],
      "summary": "Returning saves and browser recognition are implemented, with email proof required for a typed address to confer access to an existing row."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The participant's \"Edit my answers\" and the organizer's inline grid editor send the same shape, so there is one save path and one validation schema (`pollParticipantRowSchema`).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollParticipantService.ts:329","note":"Promotion and demotion write an unconditional activity record in the role transaction with the actor and subject row ID and a database timestamp. Duplication creates new rows, and no worker or migration changes existing roles."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"packages/features/polls/lib/schemas.ts:127","note":"The organizer grid schema and participant answer and comment procedures lack a role write. The dedicated setRole procedure is the only existing-row role writer."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollParticipantService.ts:319","note":"The grid and self-save schemas omit role. Only setRole updates an existing role, after fresh organizer authorization from stored data."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollAccessService.ts:62","note":"Finalize, invite, poll update, row removal, grid edits and export all resolve server-side organizer authority from current stored data. Lookup failures abort, and scheduled auto-finalization has no public role input."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollParticipantService.ts:568","note":"Answer and comment edits allow no request-supplied identity fields. The optional userId comes from the verified session. The separate email-change procedure requires address proof."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollParticipantService.ts:862","note":"Promotion email goes to the promoted participant. The required owner email identifying the actor is missing."}
      ],
      "summary": "Participant edits and organizer management exist through separate procedures, with role changes handled by a dedicated organizer operation."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The poll page, the management panel and the embed all render from **one endpoint**, `GET /api/polls/[uid]`.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollConflictService.ts:32","note":"The dedicated conflicts procedure permits co-organizers to receive the owner's event titles and calendar names."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"packages/features/polls/lib/projection.ts:105","note":"The server projects Hidden to the viewer's own row and per-time totals and Anonymous to numbered rows without other participants' identity fields."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollAccessService.ts:85","note":"Public projections omit other participants' emails and tokens, but an identity lookup error rejects the request instead of returning the anonymous projection specified by this item."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/polls/procedures.ts:35","note":"Poll API responses use private, no-store. Page and embed row views, mutation and error responses, organizer views, and worker paths have no shared viewer-shaped response cache. SSR memoizes only the title using a fixed visitor context."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollViewService.ts:49","note":"Public get and embed use server projection without conflicts, SSR sends only UID and title, comment and save use the projected view, claim and unclaim return limited results, and stale-row errors omit email, token and conflicts."}
      ],
      "summary": "The public page and embed receive projected views, while the separate conflicts procedure still exposes owner calendar details to co-organizers."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/repositories/PrismaPollRepository.ts:93","note":"The poll row is locked FOR SHARE, which does not serialize all claims for the poll. Serialization uses the participant and time rows."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollClaimService.ts:325","note":"The guarded booking transaction locks both rows FOR UPDATE, reloads the data and recounts both limits before inserting the booking and claim. Missing data refuses the request and lock retries rerun the guard."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:159","note":"Initial booking and claim insertion commit together under the capacity locks. Ordinary rescheduling creates a replacement booking and moves the claim without a destination capacity check. Poll edits can also lower capacity below existing bookings."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollClaimService.ts:309","note":"Claim and retry use the same guarded insert or return an existing booking. Participant and organizer answer saves reject sign-up answers, and the grid, scheduled jobs, migrations and fallbacks have no separate new-claim insertion path."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollClaimService.ts:353","note":"Reclaim can delete a cancelled booking's claim before scheduled cleanup without recording its release. Ended claims removed with a participant also skip the unclaim activity entry."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/prisma/schema.prisma:3079","note":"The schema enforces uniqueness of the participant and time pair but has no numbered places or numbered participant claims bounded by either limit."}
      ],
      "summary": "Sign-up claims and immediate booking are implemented, with time and participant locks protecting the initial booking transaction."
    }
  ]
}
```