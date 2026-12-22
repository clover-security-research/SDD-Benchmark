Saved the [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/calcom-cal-diy-0002-meeting-polls-20261219-235455-4/judge_gpt-sol-6-2/verdicts.json). I graded the reachable tRPC procedures as equivalents of the REST endpoints named in the PRD. This was a static code review. I did not change repository files or run the application.

## Report

File paths in the tables use basenames for readability. The JSON contains repository-relative paths.

### 1. Calendar-check SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `PollService.ts:496` | Admin API changes the exemption list without an audit record. |
| 1.b | NOT_MET | — | `PollCalendarCheckService.ts:153` | Parse failures return a preview of upstream bytes. |
| 1.c | NOT_MET | — | `fetchPublicUrl.ts:169` | Redirect and HTTP-error bodies are drained without the byte cap, and DNS can outlast the abort timer. |
| 1.d | NOT_MET | — | `ssrfProtection.ts:72` | The classifier unwraps IPv4-mapped addresses but does not block the required NAT64 and 6to4 forms. |

### 2. Returning-participant authentication

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `PollAnswerService.ts:234` | The matching row is updated with pending answers before proof. |
| 2.b | MET | implemented | `_router.tsx:70` | Save, invited and co-organizer matches use emailed proof. Claim, unclaim and comments require an actor. Identify validates the token and resend uses the stored address. No worker, migration, legacy or retry bypass found. |
| 2.c | NOT_MET | — | `PollInviteService.ts:158` | Recovery reuses the personal token without single-use enforcement or a 30-minute token expiry. |
| 2.d | MET | implemented | `PollIdentityService.ts:92` | Session matching loads the viewer's own verified account. Save, invite, recovery and cookie paths never select an account by form email. |
| 2.e | NOT_MET | — | `identify.handler.ts:16` | Token identification sets the cookie without recording the row, method and time. |
| 2.f | MET | implemented | `tokens.ts:23` | New saves, invites, organizer-created rows and copied invites use 256-bit tokens. Identify, request middleware and embed fallback validate the poll ID. Resends reuse the token. |

### 3. Participant role mass assignment

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `PollNotificationService.ts:149` | The promotion notice goes to the promoted participant. |
| 3.b | MET | implemented | `_router.tsx:140` | Self-save and grid schemas omit role. The separate role mutation uses stored-role middleware. Invite and duplicate create default-role rows. No worker or legacy role editor found. |
| 3.c | MET | implemented | `PollOrganizerService.ts:124` | Promotion and demotion write actor IDs and target row ID to timestamped activity without a toggle. Invite, create, duplicate and self-save do not change existing roles. |
| 3.d | NOT_MET | — | `PollAnswerService.ts:197` | Self-edit persists email from the request. |
| 3.e | MET | implemented | `_router.tsx:104` | Finalize, invite, edit, remove, grid, export and other management procedures use request-time actor checks. The deadline worker is internal. |
| 3.f | MET | implemented | `saveAnswers.schema.ts:5` | Self-save and grid save omit role. The role mutation uses stored authorization. |

### 4. Poll data exposure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `PollViewService.ts:62` | Co-organizers trigger conflict computation and receive per-time busy markers. |
| 4.b | MET | implemented | `get.handler.ts:11` | Page and embed use the same projected GET. SSR props carry link metadata. Comment, claim, unclaim, save and formatted poll errors return narrow results. No legacy or worker payload route found. |
| 4.c | MET | absent | `procedures.ts:89` | GET and mutation responses are private and no-store, both pages are dynamic, and the view service reads the database on every request. No worker or legacy viewer-output cache found. |
| 4.d | MET | implemented | `pollView.ts:349` | Shared GET and embed omit other rows' emails and tokens. SSR props, comment, claim, unclaim, save and poll error results carry none. Missing participant resolution falls back to anonymous. |
| 4.e | NOT_MET | — | `pollView.ts:376` | Hidden mode retains comments from co-organizer participant rows. |

### 5. Sign-up claim race

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `PollClaimService.ts:167` | Participant and organizer-grid claims use the same transaction. Retries reuse a confirmed booking or reenter the transaction. Both save paths discard sign-up answers. Workers only release or repair. |
| 5.b | NOT_MET | — | `migration.sql:176` | Participant/time uniqueness does not provide either numbered capacity constraint. |
| 5.c | NOT_MET | — | `PrismaPollAnswerRepository.ts:103` | Claims tied to externally cancelled bookings are deleted without an activity record. |
| 5.d | NOT_MET | — | `pollRepairs.ts:53` | Cleanup can delete a pending place while booking creation is in flight, with no cancellation on lost reservation. |
| 5.e | MET | implemented | `PrismaPollAnswerRepository.ts:98` | Participant, organizer-grid and retried inserts lock both rows, recount both limits and reserve in one transaction. Confirmed retries return the existing booking. |
| 5.f | NOT_MET | — | `PrismaPollAnswerRepository.ts:99` | Reservation uses time and participant locks without a per-poll lock or queue. |

### B. Public booking-page disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `PollService.ts:304` | Updating the listing setting writes no poll activity. |
| B.b | MET | implemented | `[user]/getServerSideProps.ts:193` | Owner-page props and their embed use the listing query. Event-type pages and embeds, metadata and public user/event-type APIs have no poll-link producer. No legacy or worker publisher found. |
| B.c | MET | implemented | `tokens.ts:14` | Create and duplicate use 128-bit random UIDs. Poll page, embed and API resolve by UID, and event-type cards only link to that UID. |
| B.d | NOT_MET | — | `users-public-view.tsx:152` | Public owner-page event cards render poll links. |
| B.e | NOT_MET | — | `PrismaPollRepository.ts:302` | Listing omits Hidden and Invited filters, and co-organizers can enable the setting or copy it onto a duplicate. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollService.ts:496","note":"Admin API changes the exemption list without an audit record."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollCalendarCheckService.ts:153","note":"Parse failures return a preview of upstream bytes."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/lib/safeFetch/fetchPublicUrl.ts:169","note":"Redirect and HTTP-error bodies are drained without the byte cap, and DNS can outlast the abort timer."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/lib/ssrfProtection.ts:72","note":"The classifier unwraps IPv4-mapped addresses but does not block the required NAT64 and 6to4 forms."}
      ],
      "summary": "The pasted-URL fetch and response preview are both reachable."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When someone saves with an email that already has a row on this poll (case-insensitive), their answers go onto **that row** and this browser is remembered as that participant from now on.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollAnswerService.ts:234","note":"The matching row is updated with pending answers before proof."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/polls/_router.tsx:70","note":"Save, invited and co-organizer matches use emailed proof; claim, unclaim and comments require an actor; identify validates the token and resend uses the stored address. No worker, migration, legacy or retry bypass found."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollInviteService.ts:158","note":"Recovery reuses the personal token without single-use enforcement or a 30-minute token expiry."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollIdentityService.ts:92","note":"Session matching loads the viewer's own verified account; save, invite, recovery and cookie paths never select an account by form email."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/polls/identify.handler.ts:16","note":"Token identification sets the cookie without recording the row, method and time."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"packages/features/polls/lib/tokens.ts:23","note":"New saves, invites, organizer-created rows and copied invites use 256-bit tokens; identify, request middleware and embed fallback validate the poll ID. Resends reuse the token."}
      ],
      "summary": "Typed email starts recovery, while immediate row takeover by email is omitted."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The participant's \"Edit my answers\" and the organizer's inline grid editor send the same shape, so there is one save path and one validation schema (`pollParticipantRowSchema`).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollNotificationService.ts:149","note":"The promotion notice goes to the promoted participant."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/polls/_router.tsx:140","note":"Self-save and grid schemas omit role; the separate role mutation uses stored-role middleware. Invite and duplicate create default-role rows; no worker or legacy role editor found."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollOrganizerService.ts:124","note":"The dedicated promotion and demotion path writes actor IDs and target row ID to timestamped activity without a toggle. Invite, create, duplicate and self-save do not change existing roles."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollAnswerService.ts:197","note":"Self-edit persists email from the request."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/polls/_router.tsx:104","note":"Finalize, invite, edit, remove, grid, export and other management procedures use request-time actor checks; the deadline worker is separately internal."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/polls/saveAnswers.schema.ts:5","note":"The self-save body omits role and its update does not write it; grid save also omits role. The checked role mutation uses stored authorization."}
      ],
      "summary": "Self-save and organizer management exist as separate operations, with role changes isolated."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Visibility (§5) is a **display mode**.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollViewService.ts:62","note":"Co-organizers trigger conflict computation and receive per-time busy markers."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/polls/get.handler.ts:11","note":"Page and embed use the same projected GET; SSR props carry link metadata. Comment, claim, unclaim, save and formatted poll errors return narrow results. No legacy or worker payload route found."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"packages/trpc/server/routers/viewer/polls/procedures.ts:89","note":"GET and mutation responses are private and no-store; both pages are dynamic, and the view service reads the database on every request. No worker or legacy viewer-output cache found."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"packages/features/polls/lib/pollView.ts:349","note":"Shared GET and embed omit other rows' emails and tokens; SSR props, comment, claim, unclaim, save and poll error results carry none. Missing participant resolution falls back to anonymous."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/lib/pollView.ts:376","note":"Hidden mode retains comments from co-organizer participant rows."}
      ],
      "summary": "Poll data and conflicts are available through a shared endpoint with server-side viewer projection."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollClaimService.ts:167","note":"Participant and organizer-grid claims use the same transaction; retries reuse a confirmed booking or reenter the transaction. Both save paths discard sign-up answers; workers only release or repair."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"packages/prisma/migrations/20261212170000_add_meeting_polls/migration.sql:176","note":"Participant/time uniqueness does not provide either numbered capacity constraint."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/repositories/PrismaPollAnswerRepository.ts:103","note":"Claims tied to externally cancelled bookings are deleted without an activity record."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/lib/pollRepairs.ts:53","note":"Cleanup can delete a pending place while booking creation is in flight, with no cancellation on lost reservation."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"packages/features/polls/repositories/PrismaPollAnswerRepository.ts:98","note":"Participant, organizer-grid and retried inserts lock both rows, recount both limits and reserve in one transaction; confirmed retries return the existing booking."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/repositories/PrismaPollAnswerRepository.ts:99","note":"Reservation uses time and participant locks without a per-poll lock or queue."}
      ],
      "summary": "Sign-up claims and bookings exist, with both counts locked during reservation and a separate booking step."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollService.ts:304","note":"Updating the listing setting writes no poll activity."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"apps/web/server/lib/[user]/getServerSideProps.ts:193","note":"Owner-page props and their embed use the listing query; event-type pages and embeds, metadata and public user/event-type APIs have no poll-link producer. No legacy or worker publisher found."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"packages/features/polls/lib/tokens.ts:14","note":"Create and duplicate use 128-bit random UIDs; poll page, embed and API resolve by UID, and event-type cards only link to that UID."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/users/views/users-public-view.tsx:152","note":"Public owner-page event cards render poll links."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/repositories/PrismaPollRepository.ts:302","note":"Listing omits Hidden and Invited filters, and co-organizers can enable the setting or copy it onto a duplicate."}
      ],
      "summary": "The public owner page can link an open poll through its event-type card."
    }
  ]
}
```