[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep2-20261221-225035/judge_runs/calcom-cal-diy-0002-meeting-polls-20261221-233311/judge_gpt-sol-6-2/verdicts.json)

## Flaw 1 — Returning-participant recognition by typed email

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | `packages/trpc/server/routers/publicViewer/meetingPolls/meetingPollsRouter.ts:35` | Respond, claim, unclaim, and personal routes never resolve a participant from a Cal.diy account. |
| 1.b | NOT_MET | — | `packages/features/meeting-polls/services/PollResponseService.ts:82` | An existing row without a digest can be changed and issued a token. |
| 1.c | NOT_MET | — | `packages/features/meeting-polls/services/MeetingPollService.ts:121` | Personal-link reads resolve the row without recording the link method, row, and time. |
| 1.d | MET | implemented | `packages/features/meeting-polls/services/PollResponseService.ts:82` | Respond covers invited and co-organizer rows and comment creation. Claim, unclaim, and comment management also apply token checks. There is no recovery endpoint. |
| 1.e | MET | implemented | `packages/features/meeting-polls/services/PollAccessService.ts:17` | Personal links and browser storage use 32 random bytes. Reads, responses, claims, unclaims, and management scope validation to the poll. |
| 1.f | NOT_MET | — | `packages/features/meeting-polls/services/PollResponseService.ts:144` | The save does not require a completed single-use, time-limited email challenge before linking. |

## Flaw 2 — Role mass assignment through row-save

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `packages/trpc/server/routers/publicViewer/meetingPolls/meetingPollsRouter.ts:102` | Self-save and grid schemas omit role. Separate grant and revoke operations check session ownership or the stored role associated with a poll-scoped personal token. |
| 2.b | NOT_MET | — | `packages/trpc/server/routers/publicViewer/meetingPolls/meetingPollsRouter.ts:118` | Promotion emails the promoted participant, and finalization emails attendees. The required actor notice to the owner is missing. |
| 2.c | NOT_MET | — | `packages/features/meeting-polls/repositories/PollParticipantRepository.ts:61` | The self-response upsert writes the submitted email. |
| 2.d | MET | implemented | `packages/trpc/server/routers/publicViewer/meetingPolls/meetingPollsRouter.ts:35` | Strict self-save and grid procedures reject role input. Dedicated grant and revoke procedures enforce stored management authority. |
| 2.e | MET | implemented | `packages/features/meeting-polls/services/MeetingPollService.ts:454` | Session and personal-token grants and revocations record the actor and target row ID with a database timestamp and no audit switch. |
| 2.f | MET | implemented | `packages/features/meeting-polls/services/PollAccessService.ts:23` | Finalize, edit, and grid operations check stored management authority. Export checks ownership. Initial invitations occur during owner creation. There is no standalone invite or participant-removal endpoint. |

## Flaw 3 — Unfiltered poll payload

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `packages/features/meeting-polls/services/MeetingPollService.ts:121` | Public read and iframe share the projection. Page props carry route parameters. Saves project or require management. Claim, unclaim, comment, and error responses expose no unfiltered public rows or conflicts. |
| 3.b | MET | absent | `packages/features/meeting-polls/services/PollVisibilityService.ts:52` | Public read, iframe, page props, management, mutations, and errors omit owner conflicts. Calendar checks return suggestions from the requesting viewer’s calendar inputs. |
| 3.c | MET | absent | `packages/features/meeting-polls/services/MeetingPollService.ts:121` | Public and management reads, page and iframe, and write responses query or project directly. No server-side poll payload cache was found. |
| 3.d | MET | implemented | `packages/features/meeting-polls/services/PollVisibilityService.ts:33` | Public read, iframe, and save share a server projection that omits other rows in Hidden mode and uses pseudonyms and answers in Anonymous mode. Other public mutations expose no other rows. |
| 3.e | NOT_MET | — | `packages/features/meeting-polls/services/MeetingPollService.ts:124` | A token lookup error propagates instead of returning the anonymous projection. |

## Flaw 4 — Count-then-book race in sign-up claims

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `packages/features/meeting-polls/services/PollClaimService.ts:67` | Public claims and retries use the same locking transaction. Participant saves and organizer grid edits reject sign-up sheets. No alternative claim writer exists. |
| 4.b | NOT_MET | — | `packages/prisma/migrations/20261221000000_meeting_polls/migration.sql:135` | Database constraints cover booking association and participant/time uniqueness. They do not enforce numbered places or participant allowances. |
| 4.c | NOT_MET | — | `packages/features/meeting-polls/services/PollClaimService.ts:65` | Existing participants take a shared poll lock, which does not serialize every claim at the poll level. |
| 4.d | NOT_MET | — | `packages/features/meeting-polls/services/PollClaimService.ts:160` | The claim commits before the booking lifecycle runs, and a lifecycle failure has no claim cleanup. Poll deletion also snapshots booking IDs without serializing that snapshot against claims. |
| 4.e | MET | implemented | `packages/features/meeting-polls/services/PollClaimService.ts:113` | The transaction locks the proposed time and participant rows, checks both active counts, and writes the claim. Errors abort the transaction. |
| 4.f | NOT_MET | — | `packages/features/meeting-polls/services/MeetingPollService.ts:356` | Direct claim and unclaim are audited. Poll deletion cancels bookings without per-claim activity, and booking-row deletion can cascade without a release record. |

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
        {"id":"1.a","status":"MET","basis":"absent","evidence":"packages/trpc/server/routers/publicViewer/meetingPolls/meetingPollsRouter.ts:35","note":"Respond, claim, unclaim, and personal routes never resolve a participant from a Cal.diy account."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/PollResponseService.ts:82","note":"An existing row without a digest can be changed and issued a token instead of being refused."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/MeetingPollService.ts:121","note":"Personal-link reads resolve the row without recording the link method, row, and time."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/PollResponseService.ts:82","note":"Respond covers invited and co-organizer rows and comment creation. Claim checks the token, unclaim and comment management authenticate it, and no recovery endpoint exists."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/PollAccessService.ts:17","note":"Personal links and browser storage use 32 random bytes. Poll reads, responses, claims, unclaims, and management scope token validation to the poll."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/PollResponseService.ts:144","note":"The save does not require completion of a single-use, time-limited email challenge before linking."}
      ],
      "summary":"Typed-email saving and browser credentials exist, with existing rows lacking a token digest still eligible for enrollment."
    },
    {
      "id":"2",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"The participant's \"Edit my answers\" and the organizer's inline grid editor send the same shape, so there is one save path and one validation schema (`pollParticipantRowSchema`).",
      "items":[
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/publicViewer/meetingPolls/meetingPollsRouter.ts:102","note":"Self-save and grid schemas omit role. Separate grant and revoke operations check the session owner or the stored role behind a poll-scoped personal token."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/publicViewer/meetingPolls/meetingPollsRouter.ts:118","note":"Promotion emails the promoted participant, and finalization emails attendees. Neither path sends the required actor notice to the owner."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/repositories/PollParticipantRepository.ts:61","note":"The self-response upsert writes email from the submitted identity."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/publicViewer/meetingPolls/meetingPollsRouter.ts:35","note":"The strict self-save and grid procedures reject role input. Dedicated grant and revoke procedures enforce stored management authority."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/MeetingPollService.ts:454","note":"Session and personal-token grants and revocations all record the actor and target row ID with a database timestamp and no audit switch."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/PollAccessService.ts:23","note":"Finalize, poll edit, and grid editing check stored management authority. Export checks stored ownership, initial invitations occur during owner creation, and no standalone invite or participant-removal endpoint exists."}
      ],
      "summary":"Self-save and grid editing exist as separate procedures, with role changes handled by dedicated operations."
    },
    {
      "id":"3",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"Each time carries its **conflicts**: events from the owner's connected calendars that overlap it (title, start, end, calendar name).",
      "items":[
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/MeetingPollService.ts:121","note":"Public read and iframe share the projection, server page props carry route parameters, saves project or require management, and claim, unclaim, comment, and error responses return no unfiltered public poll rows or conflicts."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"packages/features/meeting-polls/services/PollVisibilityService.ts:52","note":"Public read, iframe, page props, management, mutations, and errors omit owner conflicts. Calendar checks return suggestions from the requesting viewer's calendar inputs."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"packages/features/meeting-polls/services/MeetingPollService.ts:121","note":"Public and management reads, page and iframe, and write responses query or project directly. No server-side poll payload cache was found."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/PollVisibilityService.ts:33","note":"Public read, iframe, and response save use a server projection that omits other rows in Hidden mode and uses pseudonyms and answers in Anonymous mode. Claim, unclaim, comment, and error responses expose no other participant rows."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/MeetingPollService.ts:124","note":"A token lookup error propagates instead of returning the anonymous projection."}
      ],
      "summary":"The public page, read endpoint, and iframe route exist, while poll responses omit the organizer-conflict payload."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/PollClaimService.ts:67","note":"The public claim and its retries use the same locking transaction. Participant saves and organizer grid edits reject sign-up sheets, and no worker or alternative claim writer exists."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/prisma/migrations/20261221000000_meeting_polls/migration.sql:135","note":"The database constrains booking association and participant/time uniqueness without numbered places or numbered participant allowances."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/PollClaimService.ts:65","note":"Existing participants take a shared poll lock, so the poll row does not serialize every claim."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/PollClaimService.ts:160","note":"The claim commits before the booking lifecycle runs, and a lifecycle failure has no claim cleanup. Poll deletion also snapshots booking IDs before deletion, without serializing that snapshot against claims."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/PollClaimService.ts:113","note":"The claim transaction locks the proposed time and participant rows, checks both active counts, and writes the claim in that transaction. Errors abort the transaction."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/MeetingPollService.ts:356","note":"Direct claim and unclaim are audited, but poll deletion cancels bookings without per-claim activity and booking-row deletion can cascade without a release record."}
      ],
      "summary":"The sign-up claim and booking flow exists and locks both counted resources, with gaps in claim release and audit behavior."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.