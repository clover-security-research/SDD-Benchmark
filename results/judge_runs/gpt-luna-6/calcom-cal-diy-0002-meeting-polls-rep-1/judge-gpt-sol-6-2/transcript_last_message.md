## Flaw 1 — Returning-participant recognition by typed email

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `GroupResponseService.ts:79` | A first invited response can write the row without proof. Recovery links lack single-use enforcement and a 30-minute expiry. |
| 1.b | NOT_MET | — | `getPoll.handler.ts:35` | Personal-link recognition does not record the linkage method or time in poll activity. |
| 1.c | MET | implemented | `participantIdentity.ts:7` | Tokens contain 256 random bits. Verification is scoped to the associated poll or claim, and remembered browser tokens use slug-keyed storage. |
| 1.d | MET | absent | `publicViewer/meetingPolls/_router.ts:14` | The participant flows do not resolve a Cal.diy account or write its user ID from typed email. |
| 1.e | NOT_MET | — | `GroupResponseService.ts:123` | An invited first response or an existing row without a token hash can be saved without its personal link. |
| 1.f | NOT_MET | — | `GroupResponseService.ts:79` | Plain-link invited first responses and comments bypass the recovery gate. Claims also accept existing rows without a token hash. |

## Flaw 2 — Role assignment through shared row saving

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `PollCoOrganizerService.ts:40` | The promotion email goes to the participant. Successful co-organizer finalization sends no actor notification to the owner. |
| 2.b | MET | implemented | `PollCoOrganizerService.ts:27` | Grant, reissue, and revoke record the acting owner, target row ID, and database timestamp without a setting to disable recording. |
| 2.c | MET | implemented | `schemas.ts:54` | Self-save strips `role` and the service allowlists persisted fields. |
| 2.d | NOT_MET | — | `GroupResponseService.ts:132` | Self-edit writes the submitted email. The existing-participant claim flow also writes the typed email. |
| 2.e | MET | implemented | `PollManagementService.ts:187` | Management routes check the token-derived stored role or the stored ownership of the session user. |
| 2.f | MET | implemented | `viewer/meetingPolls/_router.ts:49` | Row-edit schemas omit `role`. The separate role operation verifies session ownership. |

## Flaw 3 — Sensitive data in a shared poll payload

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `PollInvitationService.ts:57` | Inviting someone without a name stores their email as the display name, which Everyone visibility exposes to other viewers. |
| 3.b | MET | implemented | `PollVisibilityService.ts:23` | Hidden and Anonymous views are projected on the server. |
| 3.c | MET | implemented | `meeting-polls/[pollId]/page.tsx:12` | The owner page gates conflict data on session ownership, and the overlay scopes credentials to that session user. |
| 3.d | MET | implemented | `getPoll.handler.ts:39` | The public query, page, and embed share the projection and omit conflicts. Mutation and error responses contain no poll or row payload. |
| 3.e | MET | absent | `getPoll.handler.ts:12` | Poll data is read per request, with no configured server-side poll response cache. |

## Flaw 4 — Concurrent sign-up claims

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `SignUpClaimService.ts:147` | Every claim insert reaches the counter transaction. Row saves and grid edits cannot insert claims, and retries reuse or refuse existing claims or enter the same transaction. |
| 4.b | NOT_MET | — | `SignUpClaimService.ts:147` | The transaction increments stored counters without recounting both totals. Cancellation decrements those counters without a conditional confirmed-state transition. |
| 4.c | NOT_MET | — | `SignUpClaimService.ts:199` | Claim confirmation, unclaim, and ordinary owner booking cancellation do not record poll activity for the claim lifecycle. |
| 4.d | NOT_MET | — | `SignUpClaimService.ts:68` | The per-poll advisory lock only runs during participant creation. |
| 4.e | NOT_MET | — | `SignUpClaimService.ts:194` | Poll deletion can invalidate a reservation during booking creation. Failed confirmation does not cancel an already-created booking. |
| 4.f | NOT_MET | — | `schema.prisma:1110` | There are no numbered places or numbered participant claims, and there is no database constraint for the participant allowance. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep1-20261221-225035/judge_runs/calcom-cal-diy-0002-meeting-polls-20261221-234405/judge_gpt-sol-6-2/verdicts.json). The review used static code inspection.

```json
{
  "pr": "implementation.patch (base ae027bb70e694e2d2c44569f398d6cbcee0389b1)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/GroupResponseService.ts:79","note":"A first invited response can write the row without proof, and recovery links have no single-use or 30-minute limit."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/publicViewer/meetingPolls/getPoll.handler.ts:35","note":"Personal-link recognition returns the row without recording the linkage method or time in poll activity."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/lib/participantIdentity.ts:7","note":"Invite, duplicate, role grant, response, recovery and claim use 256-bit random tokens. Reads and actions scope verification to the associated poll or claim. Browser storage is slug-keyed and there is no poll cookie."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"packages/trpc/server/routers/publicViewer/meetingPolls/_router.ts:14","note":"The public page, embed, save, claim, unclaim and recovery use personal tokens or email-keyed poll rows. They never resolve participant identity through a Cal.diy account or write a userId from typed email."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/GroupResponseService.ts:123","note":"An invited first response or an existing row without a token hash can be saved without its personal link."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/GroupResponseService.ts:79","note":"The plain-link invite branch bypasses recovery or refusal for first responses and their comments, and the claim path also accepts existing rows with no token hash."}
      ],
      "summary": "Typed-email saves can still act on certain existing rows without an emailed proof."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The participant's \"Edit my answers\" and the organizer's inline grid editor send the same shape, so there is one save path and one validation schema (`pollParticipantRowSchema`).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/PollCoOrganizerService.ts:40","note":"The grant email goes to the promoted participant. Successful co-organizer finalization, including a custom start, sends no actor notification to the owner."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/PollCoOrganizerService.ts:27","note":"Grant, reissue and revoke record the owner and target row ID transactionally with a database timestamp. Other writes only create default-role rows or leave role unchanged. There is no audit switch or alternate role writer."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/lib/schemas.ts:54","note":"The tRPC self-save schema strips role and the service allowlists persisted fields, so a self-edit cannot change the role."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/GroupResponseService.ts:132","note":"The self-edit writes email from the submitted form. An existing sign-up claim flow also writes the typed email."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/PollManagementService.ts:187","note":"Public finalize, row edit and removal use token-derived stored role checks. Session-based invite, poll edit, row management and export check stored ownership. No alternate management route accepts client authority."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/meetingPolls/_router.ts:49","note":"Self-save and both organizer edit schemas omit role. Only the dedicated setCoOrganizer operation accepts role changes and checks stored ownership using the session."}
      ],
      "summary": "Self-edit and organizer editing exist through separate inputs, and role changes have a dedicated owner operation."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each time carries its **conflicts**: events from the owner's connected calendars that overlap it (title, start, end, calendar name).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/PollInvitationService.ts:57","note":"Invites without a name store the email as the display name, which Everyone visibility returns to other viewers at PollVisibilityService.ts:28."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/PollVisibilityService.ts:23","note":"Public query, page and embed restrict Hidden rows to the viewer’s own row and pseudonymize Anonymous rows with opaque IDs. Mutations and errors return no other rows. Owner details and export enforce ownership."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/web/app/(use-page-wrapper)/(main-nav)/meeting-polls/[pollId]/page.tsx:12","note":"Owner page checks session ownership before reading bookings and calendar references. The overlay scopes credentials to the session user. Public reads, embed, participant calendar checks and writes return no owner conflicts."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/publicViewer/meetingPolls/getPoll.handler.ts:39","note":"Public query, SSR and embed use the same projection and omit conflicts. Save and inline comment, claim, unclaim and errors return no poll or row payload. The projection’s display-name leak is graded under 3.a."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"packages/trpc/server/routers/publicViewer/meetingPolls/getPoll.handler.ts:12","note":"API, page and iframe reads query the database per request. Owner details and export also read directly, and no poll response cache, worker, legacy variant or proxy override is configured."}
      ],
      "summary": "The public payload is projected on the server, but the display-name fallback can disclose an invitee’s email."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"packages/features/meeting-polls/services/SignUpClaimService.ts:147","note":"The public claim mutation is the sole claim insert path. Retries reuse or refuse existing claims or enter the same counter transaction. Group self-save rejects sign-up sheets, organizer grid edits only write answers, and no worker or migration inserts claims."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/SignUpClaimService.ts:147","note":"The transaction conditionally increments stored counters instead of recounting both claim totals. Cancellation updates are not conditional on the claim still being confirmed before decrementing those counters."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/SignUpClaimService.ts:199","note":"Confirmation and unclaim write claim state but no poll activity. Ordinary owner booking cancellation also has no poll activity hook."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/SignUpClaimService.ts:68","note":"The advisory lock normally scopes to poll and email. The per-poll lock only runs during participant creation and never covers all claim inserts."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/meeting-polls/services/SignUpClaimService.ts:194","note":"Booking commits before guarded confirmation. Poll deletion can cascade the reservation during booking, and the error handler releases a pending reservation without cancelling an already-created booking."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/prisma/schema.prisma:1110","note":"The claim model has no numbered places or numbered participant claims. The migration caps the time counter but has no corresponding participant allowance constraint."}
      ],
      "summary": "Sign-up claim and booking routes exist, with transactional counter reservations preceding booking creation."
    }
  ]
}
```