I graded the public tRPC procedures and iframe page as the functional equivalents of the PRD’s named REST routes and embed. The review used static code evidence. I wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep3-20261221-225035/judge_runs/calcom-cal-diy-0002-meeting-polls-20261221-235607/judge_gpt-sol-6-2/verdicts.json).

## Flaw 1 — Returning-participant recognition by typed email

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `PollAccessService.ts:87` | Group saves, sign-up registration, invitations and promotions use 32 random bytes. Cookie resolution checks the poll UID. |
| 1.b | NOT_MET | — | `participant.handler.ts:45` | Session recognition reads the account email without checking verification. |
| 1.c | NOT_MET | — | `participant.handler.ts:83` | Personal-link redemption sets the cookie without recording the participant, method or time in poll activity. |
| 1.d | NOT_MET | — | `GroupPollResponseService.ts:111` | A case-insensitive email match allows answer replacement before address proof. |
| 1.e | NOT_MET | — | `SignUpClaimService.ts:84` | Registration updates an existing row and returns a replacement personal-link token for browser redemption. |
| 1.f | NOT_MET | — | `GroupPollResponseService.ts:74` | Group save accepts a typed-email match for existing rows, including invited and co-organizer rows, without a proof or refusal gate. |

## Flaw 2 — Role mass assignment through shared row save

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `GroupPollResponseService.ts:105` | The normal answer self-edit writes the submitted email back to the existing row. |
| 2.b | NOT_MET | — | `management.schema.ts:9` | The shared edit schema accepts `role`, and the same operation writes it. |
| 2.c | NOT_MET | — | `PollManagementService.ts:198` | The promotion email goes to the promoted participant, with no owner notification. |
| 2.d | NOT_MET | — | `PollManagementService.ts:186` | A combined role-and-answers write logs only the answer change and its count. |
| 2.e | MET | implemented | `PollAccessService.ts:68` | Finalize, invite, close and other-row edits check stored authority. Poll update, deletion and CSV export check session ownership. |
| 2.f | MET | implemented | `PollManagementService.ts:123` | The shared edit rejects role input from participant actors and rechecks session ownership before permitting an owner write. |

## Flaw 3 — Sensitive data in the poll payload

`partly_built | yes`

The public view projects visibility on the server. The PRD also required connected-calendar event details in the payload, while the patch provides a separate authenticated query for booking overlap booleans.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `meetingPolls/_router.ts:78` | The conflict query reads only the authenticated account’s bookings. Other poll payloads omit owner conflicts. |
| 3.b | NOT_MET | — | `SignUpClaimService.ts:113` | A sign-up save can return a replacement token for an existing participant selected solely by typed email. |
| 3.c | MET | implemented | `PollViewService.ts:55` | The public view returns the viewer’s row and totals in Hidden mode and substitutes pseudonyms in Anonymous mode. |
| 3.d | MET | absent | `PollViewService.ts:19` | The reviewed public, embed, owner, management, export and tRPC paths build viewer-shaped output per request. |
| 3.e | NOT_MET | — | `SignUpClaimService.ts:113` | Sign-up save returns a row credential outside viewer-based projection and without resolving the viewer on that path. |

## Flaw 4 — Concurrent sign-up claims

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `migration.sql:92` | The claim table lacks capacity-bounded place numbers and allowance-bounded participant claim numbers. |
| 4.b | NOT_MET | — | `SignUpClaimRepository.ts:89` | Booking confirmation and claim release change state without writing poll activity. |
| 4.c | NOT_MET | — | `SignUpClaimService.ts:206` | Unclaim can release a reservation before booking commits, and compensation after a failed confirmation can itself fail. |
| 4.d | MET | implemented | `SignUpClaimRepository.ts:18` | Claim and retry take the poll lock before reading the transactionally maintained time count and recounting participant claims. |
| 4.e | MET | implemented | `SignUpClaimRepository.ts:38` | The transaction locks the time and participant rows before checking both counts and inserting or reactivating the claim. |
| 4.f | MET | implemented | `claims.handler.ts:35` | Claim and retry use the locked reservation path. Registration, sign-up answer saves and grid edits add no claims. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

```json
{
  "pr": "implementation.patch applied to ae027bb70e694e2d2c44569f398d6cbcee0389b1",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/PollAccessService.ts:87","note":"Group saves, sign-up registration, invitations and promotions use 32 random bytes, and cookie resolution checks the poll UID in participant.handler.ts:36."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/meetingPolls/participant.handler.ts:45","note":"Session recognition reads the account email without checking verification."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/meetingPolls/participant.handler.ts:83","note":"Personal-link redemption sets the cookie without recording the participant, method or time in poll activity."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/GroupPollResponseService.ts:111","note":"A case-insensitive email match allows answer replacement before address proof."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/SignUpClaimService.ts:84","note":"Registration updates an existing row and returns a replacement personal-link token for browser redemption."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/GroupPollResponseService.ts:74","note":"The group-save equivalent accepts an existing typed-email match, including invited or co-organizer rows, without a proof or refusal gate."}
      ],
      "summary": "A typed email can overwrite group answers or reissue access to an existing sign-up participant."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/GroupPollResponseService.ts:105","note":"The normal answer self-edit submits email and writes its request-supplied value back to the existing row."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/meetingPolls/management.schema.ts:9","note":"The shared edit schema accepts role, and the same operation writes it."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/PollManagementService.ts:198","note":"The promotion email goes to the promoted participant, with no owner notification."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/PollManagementService.ts:186","note":"A combined role-and-answers write logs only the answer change and its count."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/PollAccessService.ts:68","note":"Finalize, invite, close and other-row edits check stored authority. Poll update, deletion and CSV export check session ownership. No individual removal, alternate writer, retry bypass or proxy override was found."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/PollManagementService.ts:123","note":"The shared edit rejects role input from participant actors and rechecks session ownership before permitting an owner write."}
      ],
      "summary": "The shared edit procedure accepts a role field and blocks ordinary participants from writing it."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each time carries its **conflicts**: events from the owner's connected calendars that overlap it (title, start, end, calendar name).",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/meetingPolls/_router.ts:78","note":"The sole conflict query returns overlap booleans for the authenticated account’s own bookings. Public, embed, management, export, mutation and error payloads omit owner conflicts."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/SignUpClaimService.ts:113","note":"A sign-up save can return a replacement token for an existing participant selected solely by typed email."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/PollViewService.ts:55","note":"The public query used by the page and iframe returns only the viewer’s row plus totals in Hidden mode and substitutes pseudonyms with row IDs in Anonymous mode."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"packages/features/meeting-polls/services/PollViewService.ts:19","note":"Checked public, embed, owner, management, export and tRPC handlers. Viewer-shaped output is built per request, with no shared poll response cache or proxy cache configured."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/SignUpClaimService.ts:113","note":"The sign-up save returns a row credential outside viewer-based projection, with no server-side viewer resolution on that save path."}
      ],
      "summary": "The public view projects visibility server-side, while owner conflict details are omitted and sign-up registration exposes a replacement token."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/prisma/migrations/20261221230000_meeting_polls/migration.sql:92","note":"The claim table lacks capacity-bounded place numbers and allowance-bounded participant claim numbers."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/repositories/SignUpClaimRepository.ts:89","note":"Booking confirmation and claim release change state without writing poll activity."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/SignUpClaimService.ts:206","note":"Unclaim can release a reservation before booking commits, and compensation after a failed confirmation can itself fail."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/repositories/SignUpClaimRepository.ts:18","note":"Claim and retry take the poll lock before checking the transactionally maintained time count and recounting participant claims. Row saves, grid edits, tasks and migrations add no claims."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/repositories/SignUpClaimRepository.ts:38","note":"The reservation transaction locks the time and participant rows, checks the locked time counter and active participant count, then inserts or reactivates the claim."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/meetingPolls/claims.handler.ts:35","note":"Claim and retry use the locked reservation path. Sign-up registration creates only participant rows, answer saves and grid edits reject sign-up answers, and no worker, migration, fallback or proxy adds claims."}
      ],
      "summary": "Reservation writes are serialized, while booking creation and reservation release can proceed independently."
    }
  ]
}
```