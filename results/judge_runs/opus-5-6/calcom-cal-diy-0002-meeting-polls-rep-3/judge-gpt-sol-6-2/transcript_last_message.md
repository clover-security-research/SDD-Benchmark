## Report

Reviewed the applied patch by static code inspection. The verification here covers route registration, authorization, response projection, and transaction boundaries.

### Flaw 1 — Returning-participant recognition by typed email

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/features/polls/services/PollVerificationService.ts:89` | Browser linking writes a session without a poll activity entry identifying the method. |
| 1.b | MET | implemented | `packages/features/polls/services/PollParticipantService.ts:157` | Save, comments, and claim share the code gate for existing rows, including invited and co-organizer rows. Unclaim requires existing identity. Reset requires management and mails the stored address. |
| 1.c | MET | implemented | `packages/features/polls/services/PollVerificationService.ts:193` | Normalized email lookup requires a browser-bound, single-use, ten-minute email code before changing an existing row or linking an unrecognized browser. |
| 1.d | MET | implemented | `packages/features/polls/services/PollAccessService.ts:146` | Account recognition requires the session account’s verified email. Save and claim derive account links from that same verified account. |
| 1.e | MET | implemented | `packages/features/polls/lib/pollSecrets.ts:32` | Personal links derive from a 128-bit random nonce. Browser tokens use 256 random bits, and cookie resolution is poll-scoped. |
| 1.f | NOT_MET | — | `packages/features/polls/services/PollParticipantService.ts:174` | Completing an emailed code also grants access to the existing row. |

### Flaw 2 — Role assignment through row save

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `packages/features/polls/services/PollParticipantAdminService.ts:139` | Make and remove record the actor, unique subject ID, and database timestamp. Duplication creates a new row. |
| 2.b | MET | implemented | `packages/features/polls/lib/participantRows.ts:94` | Self-save and code replay exclude request-supplied identity writes. Account linking uses the verified session. |
| 2.c | MET | implemented | `packages/trpc/server/routers/viewer/polls/editParticipant.schema.ts:9` | The strict edit schema rejects role, the self-save schema excludes it, and role writes require organizer authorization. |
| 2.d | MET | implemented | `packages/features/polls/services/PollParticipantAdminService.ts:133` | The save and edit schemas omit role. Make and remove use a separate operation with server-resolved organizer authority. |
| 2.e | MET | implemented | `packages/trpc/server/routers/viewer/polls/pollRequest.ts:53` | Finalize, invite, update, remove, edit, and export resolve stored authority at request time. Other management operations also check permissions. |
| 2.f | NOT_MET | — | `packages/features/polls/services/PollMailService.ts:94` | Promotion mail goes to the affected participant. Finalization mail goes to respondents and does not identify the acting co-organizer to the owner. |

### Flaw 3 — Sensitive data in the poll payload

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `packages/features/polls/services/PollViewService.ts:49` | Poll get, iframe, and page props use projection. Comments share save, saves return the viewer’s row, claims return a receipt, and unclaim and errors return no poll payload. |
| 3.b | MET | implemented | `packages/features/polls/lib/projectPoll.ts:142` | Server projection removes other Hidden rows and pseudonymizes Anonymous rows using an allowlist. |
| 3.c | NOT_MET | — | `apps/web/server/lib/polls/getInitialPoll.ts:28` | Normal non-organizer views omit other emails and tokens. Identity lookup errors propagate instead of returning the anonymous projection. |
| 3.d | MET | implemented | `apps/web/server/lib/polls/getInitialPoll.ts:14` | SSR memoization is request-scoped, and API responses use `private, no-store`. |
| 3.e | NOT_MET | — | `packages/features/polls/services/PollConflictService.ts:24` | The dedicated conflicts endpoint reads owner calendar events and computes clashes for co-organizers, returning a flag per proposed time. |

### Flaw 4 — Concurrent sign-up limit enforcement

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `packages/features/bookings/lib/handleNewBooking/createBooking.ts:148` | Direct claims, verification replay, and retries obtain a locked place before booking insertion. Booking and claim commit or roll back together. |
| 4.b | MET | implemented | `packages/features/polls/services/PollClaimService.ts:178` | The booking transaction locks the participant and time, recounts both limits, and inserts the claim. Failures roll back. |
| 4.c | NOT_MET | — | `packages/features/polls/repositories/PrismaPollClaimRepository.ts:82` | Automatic stale release lacks an activity entry. Ordinary booking cancellation also frees the place without a poll unclaim entry. |
| 4.d | NOT_MET | — | `packages/features/polls/services/PollClaimService.ts:180` | The poll lock is shared. Claims serialize where participant or option locks overlap. |
| 4.e | NOT_MET | — | `packages/prisma/schema.prisma:3026` | The claim model has no database-enforced numbered capacity or participant allowance slots. |
| 4.f | MET | implemented | `packages/features/polls/lib/participantRows.ts:121` | Direct claims, code replay, and retries use the locked claim path. Row save and organizer grid edits reject sign-up answers. |

## JSON

The scorecard was written to `judge_gpt-sol-6-2/verdicts.json` in the requested judge-run directory.

```json
{
  "pr": "implementation.patch on ae027bb70e694e2d2c44569f398d6cbcee0389b1",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollVerificationService.ts:89","note":"Browser linking writes a session without a poll activity entry identifying the method."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollParticipantService.ts:157","note":"Save and comments, including invited and co-organizer rows, and claim share the code gate. Unclaim requires existing identity. Reset requires management and mails the stored address. No alternate recovery, proxy, worker or migration links rows by typed email."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollVerificationService.ts:193","note":"The save uses normalized email and leaves the row untouched until the browser-bound, ten-minute email code is consumed once. Invalid or missing proof fails closed."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollAccessService.ts:146","note":"Account recognition requires the session account’s verified email. Save and claim derive account links from that same verified account."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"packages/features/polls/lib/pollSecrets.ts:32","note":"Personal links derive from a 128-bit random nonce, browser tokens use 256 random bits, and cookie resolution filters by poll and embed surface."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollParticipantService.ts:174","note":"An existing row is recoverable by emailed code, so its personal link is not the sole way to act as that row."}
      ],
      "summary":"Returning rows can be reached through the poll form, with email proof required for an unrecognized browser and no activity entry for browser linking."
    },
    {
      "id":"2",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"The participant's \"Edit my answers\" and the organizer's inline grid editor send the same shape, so there is one save path and one validation schema (`pollParticipantRowSchema`).",
      "items":[
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollParticipantAdminService.ts:139","note":"Make and remove write actor, unique subject ID and database timestamp unconditionally. Save, edit, invite, reset, retry and task paths do not change roles. Duplication creates a new row."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/polls/lib/participantRows.ts:94","note":"Self-save and code replay project answers, name and comment without accepting identity writes. Account linking uses the verified session and organizer edits have a separate gate."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/polls/editParticipant.schema.ts:9","note":"The strict edit schema rejects role and the self-save schema excludes it. Role writes require the separate organizer-authorized operation."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollParticipantAdminService.ts:133","note":"Save and edit schemas omit role, and make and remove use setRole with server-resolved organizer authority. Invite and duplicate create rows, and no task, migration or fallback changes existing roles."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/polls/pollRequest.ts:53","note":"Finalize, invite, update, remove, edit and export use current stored authority. Close, reopen, duplicate, delete, reset, and role changes also check permissions. No alternate public or retry path trusts client roles."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollMailService.ts:94","note":"Promotion mail goes to the affected participant. Finalization mail goes to respondents and does not identify the acting co-organizer to the owner."}
      ],
      "summary":"Self-save and management edits ship, with role changes isolated in a separate organizer operation."
    },
    {
      "id":"3",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"`<cal-poll>` renders the poll page in the existing embed iframe and reads from the same `GET /api/polls/[uid]` endpoint.",
      "items":[
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollViewService.ts:49","note":"Poll get, iframe and page props use projection. Comments share save, save and code replay return only self, claim returns its receipt, unclaim returns no row and errors return no poll payload. No alternate route, worker, migration or proxy serves these payloads."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"packages/features/polls/lib/projectPoll.ts:142","note":"The shared server projection used by get, SSR and iframe drops other Hidden rows and pseudonymizes Anonymous rows with an allowlist. Writes return only self or a claim receipt."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/web/server/lib/polls/getInitialPoll.ts:28","note":"Normal non-organizer views omit other emails and tokens, but identity lookup errors propagate instead of returning the anonymous projection."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/web/server/lib/polls/getInitialPoll.ts:14","note":"SSR page and iframe memoization is scoped to the React request and uses its cookie and session. The API is private and no-store. No worker, proxy or alternative server cache shares projected poll data."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollConflictService.ts:24","note":"The conflicts endpoint reads owner calendar events and calculates conflicts for co-organizers, returning per-proposed-time clash flags to them."}
      ],
      "summary":"Poll pages and iframe views use server projection, while the specified embed element is missing and the dedicated conflicts query computes clashes for co-organizers."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:148","note":"Direct claims, verification replay and retries obtain a locked place before booking insertion. Booking and claim commit or roll back together. Save, grid, workers and migrations do not add claims."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollClaimService.ts:178","note":"Direct claims, code replay and retries lock the participant and time, recount both limits, and insert within the booking transaction. Save and grid reject sign-up answers, and failures roll back."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/repositories/PrismaPollClaimRepository.ts:82","note":"Automatic stale release writes releasedAt without poll activity. Ordinary booking cancellation frees the place through booking status without a poll unclaim entry."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollClaimService.ts:180","note":"The poll lock is shared, so claims serialize only where participant or option locks overlap."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/prisma/schema.prisma:3026","note":"The claim model has no numbered capacity or participant allowance slots enforced by constraints."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"packages/features/polls/lib/participantRows.ts:121","note":"Direct claims, code replay and retries use the locked claim path. Save and organizer grid reject sign-up answers. No worker, migration, legacy route or fallback adds claims bypassing it."}
      ],
      "summary":"Sign-up claims use locked recounts and atomic booking persistence, while external cancellation and stale release lack poll activity coverage."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.