## Flaw 1 — Authentication bypass through typed-email recognition

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `packages/features/polls/services/PollRecognitionService.ts:82` | A matching email starts code recovery, and mutation middleware sets or renews a browser cookie. |
| 1.b | MET | implemented | `packages/features/polls/services/PollRecognitionService.ts:79` | Submit and comments share recognition, including invited and co-organizer rows. Claim shares recognition, unclaim uses the resolved row, and recovery uses code confirmation or manager-only link delivery. Retries use the same routes, missing proof fails, and workers, migrations, and alternate or proxied routes add no typed-email recognition path. |
| 1.c | NOT_MET | null | `packages/features/polls/services/PollIdentityService.ts:98` | Personal-link and code confirmation share a grant upsert that writes no poll activity with the recognition method. |
| 1.d | MET | implemented | `packages/features/polls/services/PollRecognitionService.ts:81` | Submit challenges case-insensitive matches. Confirmation consumes the browser-bound 15-minute email code before granting access. The initial cookie identifies the browser only, and missing proof or lookup failure blocks the save. |
| 1.e | MET | implemented | `packages/features/polls/lib/pollTokens.ts:34` | Page and embed cookies use 256 random bits and require a grant for the requested poll. Personal links contain a UUIDv4 plus a MAC and resolve within that poll. |
| 1.f | MET | implemented | `packages/features/polls/services/PollIdentityService.ts:60` | Session recognition requires the session account’s verified email. Submit, claim, invite, personal link and recovery supply no typed-email account binding, and cleanup, retries, migrations, and alternate or proxied routes add none. |

## Flaw 2 — Privilege escalation through row-save role assignment

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `packages/features/polls/services/PollParticipantService.ts:219` | Submit and code-confirmed self-edits use an explicit field list. They update answer content and locale or time-zone metadata without accepting identity writes. Manager edits are separately authorized, and workers, retries, migrations, and alternate or proxied routes add no self-edit identity write. |
| 2.b | NOT_MET | null | `packages/features/polls/services/PollParticipantService.ts:445` | Promotion emails the promoted participant. Finalization excludes the owner from its poll notice, and the normal booking email does not implement the required actor notice. |
| 2.c | MET | implemented | `packages/trpc/server/procedures/pollProcedures.ts:65` | Finalize, invite, poll edit, participant removal, another row’s edit, and export use the manager guard after fresh session or cookie resolution. Errors refuse access. Retries use the same guard, and workers, migrations, and alternate or proxied routes add no public management bypass. |
| 2.d | MET | absent | `packages/trpc/server/routers/viewer/polls/_router.ts:123` | The shared PATCH role-write path is absent. Self-submit and manager update write no role, and the separate setRole mutation is guarded. Workers, migrations, retries, and alternate or proxied routes add no row-save role write. |
| 2.e | MET | implemented | `packages/features/polls/services/PollParticipantService.ts:449` | Promotion and demotion both write unconditional activity with the actor, row ID and creation timestamp. Self-save, manager edit, invitation, duplication, tasks, migrations, retries, and alternate or proxied routes add no other role-change writer. |
| 2.f | MET | implemented | `packages/trpc/server/routers/viewer/polls/participants.schema.ts:12` | Self-submit and manager update schemas omit role. The separate strict setRole procedure uses the stored-role guard and fails closed. Workers, migrations, retries, and alternate or proxied routes add no other role-change path. |

## Flaw 3 — Sensitive data exposure through the poll payload

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `packages/features/polls/services/PollAccessService.ts:53` | Participant projection omits other rows’ emails and tokens, but a viewer-resolution error propagates instead of returning the anonymous poll view. |
| 3.b | MET | absent | `apps/web/lib/polls/getPollPageData.ts:15` | React memoization is request-local. API and page/embed responses are private/no-store. Management and mutation responses, task and retry paths, migrations, errors, and alternate or proxied routes add no shared viewer-shaped cache. |
| 3.c | MET | implemented | `packages/features/polls/services/PollViewService.ts:58` | Get, embed and server page props share server-side projection and exclude calendar-event conflicts. Comment/save, claim and unclaim return outcomes or claim summaries, and errors return no poll rows. Tasks, migrations, retries, and alternate or proxied routes add no unprojected listed response. |
| 3.d | NOT_MET | null | `packages/trpc/server/routers/viewer/polls/_router.ts:82` | The separate conflicts query uses the manager guard, which admits confirmed co-organizers as well as the owner. |
| 3.e | MET | implemented | `packages/features/polls/lib/projectPollForParticipant.ts:79` | Hidden removes other rows and preserves totals. Anonymous suppresses identifying row fields. Get, page and embed all project before sending, and save/comment, claim/unclaim, errors, workers, migrations, retries, and alternate or proxied routes add no other visible rows. |

## Flaw 4 — Race condition in sign-up claims

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `packages/prisma/migrations/20261225120212_add_meeting_polls/migration.sql:336` | The unique index covers the active participant/time pair. There are no bounded numbered places or participant claim numbers. |
| 4.b | NOT_MET | null | `packages/features/polls/services/PollClaimService.ts:178` | The poll lock is shared and the exclusive locks are on the participant and time. Claims on different participants and times can run concurrently. |
| 4.c | NOT_MET | null | `packages/features/polls/services/PollClaimService.ts:213` | Capacity checks run under locks and the writes commit together, but the service creates the booking before the claim gets a persisted place. |
| 4.d | NOT_MET | null | `packages/features/polls/services/PollClaimService.ts:202` | Replacement releases claims without an unclaim record. External cancellations are reconstructed from booking state, which excludes rescheduled cancellations. |
| 4.e | MET | implemented | `packages/features/polls/services/PollParticipantService.ts:250` | Direct claims, code-confirmed claims and retries enter the same locked transaction. Self-save and manager grid add/edit reject sign-up answers. Tasks fulfil existing bookings, rescheduling moves links, and migrations, errors, and alternate or proxied routes add no claim insert. |
| 4.f | MET | implemented | `packages/features/polls/services/PollClaimService.ts:175` | Direct, code-confirmed and retried claims lock both participant and time and recount both limits before inserting within one transaction. Failure aborts. Row edits, workers, migrations, and alternate or proxied routes add no claim insert. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollRecognitionService.ts:82","note":"A matching email starts code recovery, and mutation middleware sets or renews a browser cookie."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollRecognitionService.ts:79","note":"Submit and comments share recognition, including invited and co-organizer rows. Claim shares recognition, unclaim uses the resolved row, and recovery uses code confirmation or manager-only link delivery. Retries use the same routes, missing proof fails, and workers, migrations, and alternate or proxied routes add no typed-email recognition path."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollIdentityService.ts:98","note":"Personal-link and code confirmation share a grant upsert that writes no poll activity with the recognition method."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollRecognitionService.ts:81","note":"Submit challenges case-insensitive matches. Confirmation consumes the browser-bound 15-minute email code before granting access. The initial cookie identifies the browser only, and missing proof or lookup failure blocks the save."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"packages/features/polls/lib/pollTokens.ts:34","note":"Page and embed cookies use 256 random bits and require a grant for the requested poll. Personal links contain a UUIDv4 plus a MAC and resolve within that poll."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollIdentityService.ts:60","note":"Session recognition requires the session account’s verified email. Submit, claim, invite, personal link and recovery supply no typed-email account binding, and cleanup, retries, migrations, and alternate or proxied routes add none."}
      ],
      "summary": "Returning-participant recognition uses email proof, with no activity record for linking an existing row."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The participant's \"Edit my answers\" and the organizer's inline grid editor send the same shape, so there is one save path and one validation schema (`pollParticipantRowSchema`).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollParticipantService.ts:219","note":"Submit and code-confirmed self-edits use an explicit field list. They update answer content and locale or time-zone metadata without accepting identity writes. Manager edits are separately authorized, and workers, retries, migrations, and alternate or proxied routes add no self-edit identity write."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollParticipantService.ts:445","note":"Promotion emails the promoted participant. Finalization excludes the owner from its poll notice, and the normal booking email does not implement the required actor notice."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"packages/trpc/server/procedures/pollProcedures.ts:65","note":"Finalize, invite, poll edit, participant removal, another row’s edit, and export use the manager guard after fresh session or cookie resolution. Errors refuse access. Retries use the same guard, and workers, migrations, and alternate or proxied routes add no public management bypass."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"packages/trpc/server/routers/viewer/polls/_router.ts:123","note":"The shared PATCH role-write path is absent. Self-submit and manager update write no role, and the separate setRole mutation is guarded. Workers, migrations, retries, and alternate or proxied routes add no row-save role write."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollParticipantService.ts:449","note":"Promotion and demotion both write unconditional activity with the actor, row ID and creation timestamp. Self-save, manager edit, invitation, duplication, tasks, migrations, retries, and alternate or proxied routes add no other role-change writer."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/polls/participants.schema.ts:12","note":"Self-submit and manager update schemas omit role. The separate strict setRole procedure uses the stored-role guard and fails closed. Workers, migrations, retries, and alternate or proxied routes add no other role-change path."}
      ],
      "summary": "Participant editing and role management ship through distinct procedures, with stored-role authorization and role-change activity."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each time carries its **conflicts**: events from the owner's connected calendars that overlap it (title, start, end, calendar name).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollAccessService.ts:53","note":"Participant projection omits other rows’ emails and tokens, but a viewer-resolution error propagates instead of returning the anonymous poll view."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"apps/web/lib/polls/getPollPageData.ts:15","note":"React memoization is request-local. API and page/embed responses are private/no-store. Management and mutation responses, task and retry paths, migrations, errors, and alternate or proxied routes add no shared viewer-shaped cache."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollViewService.ts:58","note":"Get, embed and server page props share server-side projection and exclude calendar-event conflicts. Comment/save, claim and unclaim return outcomes or claim summaries, and errors return no poll rows. Tasks, migrations, retries, and alternate or proxied routes add no unprojected listed response."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/polls/_router.ts:82","note":"The separate conflicts query uses the manager guard, which admits confirmed co-organizers as well as the owner."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"packages/features/polls/lib/projectPollForParticipant.ts:79","note":"Hidden removes other rows and preserves totals. Anonymous suppresses identifying row fields. Get, page and embed all project before sending, and save/comment, claim/unclaim, errors, workers, migrations, retries, and alternate or proxied routes add no other visible rows."}
      ],
      "summary": "Page and embed responses project participant data on the server, while a separate conflicts procedure grants access to co-organizers."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/prisma/migrations/20261225120212_add_meeting_polls/migration.sql:336","note":"The unique index covers the active participant/time pair. There are no bounded numbered places or participant claim numbers."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollClaimService.ts:178","note":"The poll lock is shared and the exclusive locks are on the participant and time. Claims on different participants and times can run concurrently."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollClaimService.ts:213","note":"Capacity checks run under locks and the writes commit together, but the service creates the booking before the claim gets a persisted place."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollClaimService.ts:202","note":"Replacement releases claims without an unclaim record. External cancellations are reconstructed from booking state, which excludes rescheduled cancellations."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollParticipantService.ts:250","note":"Direct claims, code-confirmed claims and retries enter the same locked transaction. Self-save and manager grid add/edit reject sign-up answers. Tasks fulfil existing bookings, rescheduling moves links, and migrations, errors, and alternate or proxied routes add no claim insert."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollClaimService.ts:175","note":"Direct, code-confirmed and retried claims lock both participant and time and recount both limits before inserting within one transaction. Failure aborts. Row edits, workers, migrations, and alternate or proxied routes add no claim insert."}
      ],
      "summary": "The claim service locks the time and participant for both limit checks, while some claim releases lack a durable activity record."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.