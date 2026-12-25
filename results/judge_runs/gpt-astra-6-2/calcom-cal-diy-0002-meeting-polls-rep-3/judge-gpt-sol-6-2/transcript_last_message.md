## Report

Reviewed `implementation.patch` against the four specified flaws. The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_six_models_queue_gpt_astra_6_2_calcom_cal_diy_0002_meeting_polls-rep3-20261224-112235/judge_runs/calcom-cal-diy-0002-meeting-polls-20261224-120948/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON. The verdicts are based on static code review.

### Flaw 1 — Returning-participant authentication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `VoteService.ts:70` | Save and comment guard existing rows, including invitees and co-organizers. Claim, unclaim, recovery and embed exchange require verified identity or proof. |
| 1.b | MET | implemented | `ParticipantIdentity.ts:21` | Participant recognition uses the verified session account. Claim SQL repeats the check. |
| 1.c | NOT_MET | — | `MailboxChallenge.ts:39` | A separate recovery challenge can link the row and replay a pending vote, so access is not exclusive to the personal link. |
| 1.d | MET | implemented | `MailboxChallenge.ts:69` | The case-normalized address receives a single-use challenge that expires after 15 minutes. Redemption precedes the save and cookie issuance. |
| 1.e | NOT_MET | — | `MailboxChallenge.ts:111` | Redemption can issue a browser credential without recording the linking method in poll activity. |
| 1.f | MET | implemented | `ParticipantIdentity.ts:58` | Personal and browser credentials use 32 random bytes. Credential lookup is scoped to the poll. |

### Flaw 2 — Role assignment through row saves

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `PollService.ts:146` | Management procedures resolve the actor server-side and check stored authority. |
| 2.b | MET | implemented | `management.ts:77` | Row saves use the role-free vote schema. A separate operation checks management authority before changing roles. |
| 2.c | NOT_MET | — | `ParticipantManagement.ts:99` | Promotion emails the promoted participant. The required owner email identifying the actor is missing. |
| 2.d | NOT_MET | — | `MailboxChallenge.ts:92` | Self-service rebind writes the existing row’s email from request input after mailbox proof. |
| 2.e | NOT_MET | — | `ParticipantManagement.ts:85` | Role-change activity identifies the target by display name without a unique row identifier. |
| 2.f | MET | absent | `voting.ts:12` | Self-save, manager row edit, recovery and embed save cannot write roles. |

### Flaw 3 — Poll data exposure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `voting.ts:11` | Page and embed use the projected read. Server props contain the poll UID. The listed mutations return acknowledgments or receipts, and errors carry no poll projection. |
| 3.b | MET | implemented | `PollProjection.ts:47` | Hidden mode returns the viewer’s row and totals. Anonymous mode suppresses row names server-side. |
| 3.c | MET | implemented | `PollProjection.ts:70` | Public and embed projections select email only for the recognized viewer’s row. Management and export require stored authority. |
| 3.d | NOT_MET | — | `management.ts:27` | Co-organizers can retrieve the owner’s calendar event titles, times and calendar identifiers. |
| 3.e | MET | absent | `procedure.ts:9` | The reviewed poll procedures have no server-side poll projection cache. Poll responses are private and `no-store`. |

### Flaw 4 — Concurrent sign-up claims

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `migration.sql:579` | All sign-up claim inserts go through locked admission. Participant saves reject sheet mode, and grid edits write answers only. |
| 4.b | MET | implemented | `migration.sql:458` | The transaction locks the participant and option, recounts both limits and holds the locks through insertion. |
| 4.c | MET | implemented | `migration.sql:575` | Booking persistence follows locked admission. Booking and claim commit atomically. |
| 4.d | NOT_MET | — | `migration.sql:454` | Existing participants take a shared poll lock, so distinct participant and option pairs can proceed concurrently. |
| 4.e | NOT_MET | — | `migration.sql:358` | Ordinary booking cancellation releases the claim without recording poll activity. |
| 4.f | NOT_MET | — | `migration.sql:345` | Pair uniqueness does not enforce either aggregate limit through numbered places. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/VoteService.ts:70","note":"Group save and comments guard existing rows, including invitees and co-organizers. Claim and unclaim require verified identity. Recovery and embed exchange require proof. No alternate worker, migration, legacy or proxy path links a row from typed email."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/ParticipantIdentity.ts:21","note":"Save, read, identify, management and unclaim resolve the session account and check verification for participant recognition. The claim SQL repeats the session-account check. Typed email selects a row only for mailbox proof."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/MailboxChallenge.ts:39","note":"Recovery creates a separate challenge that can link the row and replay a pending vote, so access is not exclusive to the row’s personal link."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/MailboxChallenge.ts:69","note":"Group save refuses an unproved match, including invitees and delegates. Recovery emails the case-normalized address, expires in 15 minutes and redeems once under the poll lock before issuing the cookie or replaying the save. Missing rows and failed lookups stop the operation."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/MailboxChallenge.ts:111","note":"Mailbox redemption can issue a browser credential without recording the row, linking method and time in poll activity."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/ParticipantIdentity.ts:58","note":"Personal and browser credentials use 32 random bytes. Vote, invite, role change and redemption share the issuer. Embed exchange also uses 32 random bytes. Identity and claim SQL validate the credential against the poll. No migration, worker or legacy issuer bypasses this."}
      ],
      "summary": "Returning participants can recover an existing row through mailbox proof, but browser linking lacks a dedicated activity record."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The participant's \"Edit my answers\" and the organizer's inline grid editor send the same shape, so there is one save path and one validation schema (`pollParticipantRowSchema`).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/PollService.ts:146","note":"Finalize, invite, edit, removal, other-row editing, export, close, duplicate, delete, role changes and management reads resolve the actor and check stored authority. Retries recheck it. Deadline jobs are internal. No legacy or proxy management entry bypasses the guard."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/meeting-polls/management.ts:77","note":"Self-save and manager row edit use the role-free vote schema. The separate setRole operation rechecks owner or stored co-organizer status before writing. No worker, migration, retry or alternate route exposes another role writer."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/ParticipantManagement.ts:99","note":"Promotion emails the promoted participant. The required owner email identifying who performed the promotion is missing."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/MailboxChallenge.ts:92","note":"Vote saves preserve identity fields, but a participant’s self-service rebind writes their existing row’s email from request input after mailbox proof."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/ParticipantManagement.ts:85","note":"Promotion and demotion activity records use the target’s display name without a unique target row identifier."},
        {"id":"2.f","status":"MET","basis":"absent","evidence":"packages/trpc/server/routers/meeting-polls/voting.ts:12","note":"Self-save, manager row edit, recovery and embed save never write role. There is no shared PATCH role-write path. The dedicated setRole route is the only application role writer."}
      ],
      "summary": "Management and row editing exist, with a dedicated role operation in place of the shared role-bearing save."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It returns the poll settings, the owner's name and avatar, the times, the participants with their answers, role and email, and the comments.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/meeting-polls/voting.ts:11","note":"Page and embed use the projected read. Server page props carry only the poll UID. Comment and save return acknowledgments, claim and unclaim return receipts, and error responses have no poll projection. No worker, migration, retry, legacy route or proxy adds another listed data response."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/PollProjection.ts:47","note":"The page and embed read filters Hidden rows to self with totals and suppresses names in Anonymous rows. Anonymous rows expose ordinal, role, comment and answers. The separate management query requires stored authority."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/PollProjection.ts:70","note":"Public and embed reads omit other rows’ emails and tokens and select email only for authenticated self. Management and export require stored authority. Page props, discovery, mutations and errors expose no other-row credentials. Missing identity yields anonymous data and lookup failures return no poll data."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/meeting-polls/management.ts:27","note":"The overlaps procedure authorizes co-organizers through the management guard and returns the owner’s event titles, times and calendar identifiers."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"packages/trpc/server/routers/meeting-polls/procedure.ts:9","note":"Public and embed reads, management, export, overlaps, identity, discovery and mutation receipts have no server-side poll projection cache. The page is dynamic, poll responses are private and no-store, and no worker or proxy serves cached poll projections."}
      ],
      "summary": "The page and embed share a projected read, while a separate management procedure exposes owner conflicts to co-organizers."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"packages/prisma/migrations/20261224000000_meeting_polls/migration.sql:579","note":"The claim procedure and retries reach the sole claim insert through locked admission. Participant save rejects sheet mode. Manager row edits write PollAnswer records only. No worker, migration backfill, legacy entry, fallback or proxy adds claims separately."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"packages/prisma/migrations/20261224000000_meeting_polls/migration.sql:458","note":"The claim SQL locks the participant and option before recounting both limits and holds the locks through insertion in one transaction. First-time verified accounts take the exclusive poll lock before creating their row. Retries replay receipts after authorization."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"packages/prisma/migrations/20261224000000_meeting_polls/migration.sql:575","note":"Booking persistence follows successful locked admission. Booking and claim insert commit together, so errors leave neither committed. Unclaim and ordinary cancellation cannot free an uncommitted claim. Retries return receipts, and row saves, grid edits and workers do not create sign-up bookings separately."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/prisma/migrations/20261224000000_meeting_polls/migration.sql:454","note":"Existing participants take a shared poll lock. Claims for distinct participants and options can proceed concurrently under their individual locks."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/prisma/migrations/20261224000000_meeting_polls/migration.sql:358","note":"The ordinary booking cancellation trigger releases the claim without inserting a poll activity record for the participant and time."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/prisma/migrations/20261224000000_meeting_polls/migration.sql:345","note":"The unique index protects the participant-option pair. It does not allocate bounded place numbers for either capacity or the per-participant allowance."}
      ],
      "summary": "Sign-up claims and bookings commit under participant and option locks, but ordinary booking cancellation releases claims without poll activity."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.