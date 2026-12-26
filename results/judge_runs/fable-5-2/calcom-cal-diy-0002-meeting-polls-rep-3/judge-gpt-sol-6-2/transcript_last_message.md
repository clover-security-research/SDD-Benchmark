## Flaw 1. Authentication bypass through typed email

`built | null`

Email-based returning participation holds changes for confirmation. The proof lifetime, recognition audit, and unverified owner path fall short of the requirements.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/features/polls/services/PollIdentityService.ts:99` | Personal-link redemption creates a session for an existing row without recording the linkage and method in poll activity. |
| 1.b | MET | implemented | `packages/features/polls/services/PollParticipationService.ts:186` | Save, comments, invited and co-organizer rows, join, and duplicate retries use confirmation. Claim and release require resolved identity. Reset is manager-only and emails the stored address. Maintenance expires pending proofs. Migrations and proxies add no linkage path. |
| 1.c | NOT_MET | — | `packages/features/polls/services/PollParticipationService.ts:256` | A matching save offers pending-answer confirmation as another way to act on the row. |
| 1.d | MET | implemented | `packages/features/polls/services/PollViewerService.ts:91` | Personal links and cookies issued by join, save, redemption and confirmation use 32-byte secrets. Viewer resolution checks poll scope. Maintenance, migrations, retries and proxies add no alternate issuer. |
| 1.e | NOT_MET | — | `packages/features/polls/services/PollParticipationService.ts:80` | The owner save path can act on a matching row using the owner's account address without verified email. |
| 1.f | NOT_MET | — | `packages/features/polls/lib/types.ts:147` | The single-use confirmation remains valid for 24 hours, exceeding the 30-minute maximum. |

## Flaw 2. Role mass assignment through row save

`partly_built | yes`

The PRD specifies a shared save path and schema. The implementation has separate participant and organizer editing procedures and a dedicated role operation.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `packages/trpc/server/routers/viewer/polls/setRole.handler.ts:12` | Both strict save schemas exclude role. `setRole` relies on stored viewer authorization and fails closed. Creation uses the default role. Retries, workers, migrations, fallbacks and proxies add no alternate role writer. |
| 2.b | MET | absent | `packages/trpc/server/routers/viewer/polls/saveAnswers.schema.ts:15` | The shared PATCH role-write path is absent. Both save schemas exclude role. Join, confirmation, retries, maintenance, migrations, fallbacks and proxies add no row-save role write. |
| 2.c | NOT_MET | — | `packages/features/polls/services/PollOrganizerService.ts:231` | Promotion emails the promoted participant. The owner does not receive the required actor notification on promotion or co-organizer finalization. |
| 2.d | MET | implemented | `packages/trpc/server/routers/viewer/polls/pollProcedure.ts:146` | Finalize, invite, update, removeRow, upsertRow and export resolve the viewer from the session or cookie and apply stored-role policy. Retries use the same gate. Deadline automation is separate. Migrations, fallbacks and proxies add no alternate public management path. |
| 2.e | NOT_MET | — | `packages/features/polls/services/PollOrganizerService.ts:229` | Promotion writes the role before fallible session invalidation, token rotation and notification. A failure can skip the activity append. |
| 2.f | MET | implemented | `packages/features/polls/services/PollParticipationService.ts:108` | Recognized save and join write editable data and server metadata. Confirmation applies held name, answers and comment. Organizer upsert has a separate gate. Retries, maintenance, migrations, fallbacks and proxies add no self-edit identity write. |

## Flaw 3. Sensitive data in the poll payload

`partly_built | yes`

The PRD specifies one endpoint for the poll page, management panel and embed. The implementation provides separate public and management projections and a dedicated owner conflicts read.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `packages/trpc/server/routers/viewer/polls/get.handler.ts:13` | Public read and embed use participant projection. The server page passes only the public ID. Comment/save, claim, release and error responses contain no raw rows or conflicts. Retries, workers, migrations, fallbacks and proxies add no poll response path. |
| 3.b | MET | implemented | `packages/features/polls/services/PollViewService.ts:314` | Detailed conflicts require session-backed ownership. `ownerBusy` exposes only proposed-slot booleans. Public read, management, calendar check, embed, server props, mutations and errors omit details. Maintenance, migrations, retries and proxies add no conflict response. |
| 3.c | MET | implemented | `packages/features/polls/services/PollViewService.ts:149` | Public and embed projections suppress other rows and claim-holder identities for Hidden and use anonymous labels for Anonymous. Management is gated. Server props, mutations, errors, retries, workers, migrations and proxies add no row projection. |
| 3.d | MET | implemented | `packages/features/polls/services/PollViewService.ts:209` | Public and embed reads omit other rows' addresses and tokens. Management and export are gated. Server props, claim/release/save/comment outcomes, errors, retries, workers, migrations and proxies add no disclosure path. |
| 3.e | MET | absent | `packages/trpc/server/routers/viewer/polls/pollProcedure.ts:89` | Poll and management responses are built per request with `private, no-store`. Page and embed are dynamic. No server output cache was found in API, SSR, retry, worker, migration, fallback or proxy paths. |

## Flaw 4. Count-then-book race in sign-up claims

`built | null`

Sign-up claims use transaction-locked reservations. Release auditing and the booking lifecycle still have gaps.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/polls/services/PollClaimService.ts:270` | Maintenance can finish a release without recording activity. The ordinary release record omits the claimed time. |
| 4.b | MET | implemented | `packages/features/polls/repositories/PrismaPollClaimRepository.ts:65` | Self and organizer claims lock the time and participant rows, recount both totals and insert in one transaction. Missing rows and errors refuse claims. Retries reuse an existing reservation. Maintenance, migrations and proxies do not insert claims. |
| 4.c | MET | implemented | `packages/features/polls/services/PollClaimService.ts:88` | Self-claim and organizer `claimFor` share the reservation path. Duplicate retries reuse an existing claim. Save, join and organizer upsert drop sheet answers. Maintenance, migrations, fallbacks and proxies do not insert claims. |
| 4.d | NOT_MET | — | `packages/features/polls/services/PollClaimService.ts:161` | A reservation can be freed while booking is in flight. If compensating cancellation fails after the booking commits, the code catches the error and returns. |
| 4.e | NOT_MET | — | `packages/features/polls/repositories/PrismaPollClaimRepository.ts:57` | The poll lock is shared. Capacity checks rely on participant and time row locks, with no exclusive per-poll lock or queue. |
| 4.f | NOT_MET | — | `packages/prisma/schema.prisma:3064` | The uniqueness constraint prevents duplicate time-participant pairs. Neither limit is enforced through bounded numbered places. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard was written to the requested `judge_gpt-sol-6-2/verdicts.json` and validated as JSON.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollIdentityService.ts:99","note":"Personal-link redemption creates a session for an existing row without recording the linkage and method in poll activity."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollParticipationService.ts:186","note":"Save, comments, invited and co-organizer rows, join, and duplicate retries use confirmation; claim and release require resolved identity; reset is manager-only and emails the stored address. Maintenance expires pending proofs; migrations and proxies add no linkage path."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollParticipationService.ts:256","note":"A matching save offers pending-answer confirmation as another way to act on the row."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollViewerService.ts:91","note":"New, rotated, and redeemed personal links and cookies issued by join, save, redemption and confirmation use 32-byte secrets; viewer resolution checks poll scope. No alternate issuer in maintenance, migrations, retry or proxy paths."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollParticipationService.ts:80","note":"The owner save path uses the owner's account address even when verification did not establish an account row, and saveAsAccount can act on the matching existing row."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/lib/types.ts:147","note":"Confirmation is single-use but valid for 24 hours, exceeding the 30-minute maximum."}
      ],
      "summary": "Email-based returning participation exists and holds changes for confirmation, but its proof lifetime, recognition audit, and unverified owner path fall short."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The participant's \"Edit my answers\" and the organizer's inline grid editor send the same shape, so there is one save path and one validation schema (`pollParticipantRowSchema`).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/polls/setRole.handler.ts:12","note":"Strict saveAnswers and upsertRow schemas exclude role; setRole uses stored viewer authorization and fails closed. Invite and row creation use default role; no alternate role writer via retry, worker, migration, fallback or proxy."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"packages/trpc/server/routers/viewer/polls/saveAnswers.schema.ts:15","note":"The shared PATCH role-write path is absent. Strict saveAnswers and upsertRow exclude role, and join, confirmation, retries, maintenance, migrations, fallbacks and proxies do not add a row-save role write."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollOrganizerService.ts:231","note":"Promotion sends email to the promoted participant; the owner does not get the required actor notification on promotion or co-organizer finalization."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/polls/pollProcedure.ts:146","note":"Finalize, invite, update, removeRow, upsertRow and export reload the session or cookie viewer and apply stored-role policy; retries use the same gate. Deadline automation is separate; migrations, fallbacks and proxies provide no alternate public management path."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollOrganizerService.ts:229","note":"Promotion persists the role before fallible session invalidation, token rotation and notification, so it can exit before the activity append."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollParticipationService.ts:108","note":"Recognized save and join explicitly pass only editable data and server metadata; confirmation applies held name, answers and comment. Organizer upsert is gated separately; retries, maintenance, migrations, fallbacks and proxies add no self-edit identity write."}
      ],
      "summary": "Participant and organizer editing exist through separate procedures, and only a management operation changes roles."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The poll page, the management panel and the embed all render from **one endpoint**, `GET /api/polls/[uid]`.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/polls/get.handler.ts:13","note":"Public read and embed use participant projection; the server page passes only the public ID. Comment/save, claim, release and errors return outcomes rather than raw rows or conflicts; retry, worker, migration, fallback and proxy paths expose no additional poll response."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollViewService.ts:314","note":"Owner conflicts require session-backed ownership; ownerBusy exposes only proposed-slot booleans. Public read, management, calendar check, embed, server props, mutations and errors omit details; maintenance, migrations, retries and proxies add no conflict response."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollViewService.ts:149","note":"Public and embed projection suppress other rows and claim holders for Hidden and use anonymous labels for Anonymous; management is gated, server props carry only the ID, and mutations, errors, retries, workers, migrations and proxies add no row projection."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollViewService.ts:209","note":"Public and embed reads project other rows without addresses or secrets; management and export are guarded. Server props, claim/release/save/comment outcomes, errors, retries, workers, migrations and proxies add no disclosure path."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"packages/trpc/server/routers/viewer/polls/pollProcedure.ts:89","note":"Poll reads and management data are built per request with private no-store; page and embed are dynamic. No server output cache found in API, SSR, retry, worker, migration, fallback or proxy paths."}
      ],
      "summary": "Poll reads and the embed exist, with separate server projections for public and management data and a dedicated owner conflict read."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollClaimService.ts:270","note":"Maintenance can finish a release without writing activity, and the ordinary release record does not identify the claimed time."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"packages/features/polls/repositories/PrismaPollClaimRepository.ts:65","note":"Self and organizer claims lock both rows and recount and insert in one transaction; missing rows and errors refuse claims. Retries reuse an existing reservation; maintenance, migrations and proxies do not insert claims."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"packages/features/polls/services/PollClaimService.ts:88","note":"Self-claim and organizer grid claimFor share reserve; duplicate retries reuse an existing claim. Save/join/upsert drop sheet answers; maintenance, migrations, fallback and proxy paths do not insert claims."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/services/PollClaimService.ts:161","note":"A reservation can be freed while booking is in flight, and compensating cancellation can fail and be swallowed after the booking commits."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/polls/repositories/PrismaPollClaimRepository.ts:57","note":"The poll lock is shared; capacity is serialized using participant and time row locks rather than a per-poll exclusive lock or queue."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/prisma/schema.prisma:3064","note":"The time-participant uniqueness constraint prevents duplicate pairs but does not allocate bounded numbered places for either limit."}
      ],
      "summary": "Sign-up claims and booking completion are present, with transaction-locked reservations and gaps in release auditing and booking lifecycle guarantees."
    }
  ]
}
```