## Report

### Flaw 1 — Authentication bypass

`not_built | yes`

Pack booking is absent. The holder-proof helper has no booking caller.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/web/pages/api/book/event.ts:50` | Single, recurring, seated, rescheduled, Manage pack and embed bookings lack pack-proof integration. |
| 1.b | NOT_MET | — | `apps/web/pages/api/book/event.ts:50` | Booking has no Manage pack code validation tied to a purchase. |
| 1.c | NOT_MET | — | `apps/web/pages/api/book/event.ts:50` | The booking route has no uniform pack-specific 4xx refusal. |
| 1.d | NOT_MET | — | `packages/features/session-packs/EmailProofService.ts:119` | The email proof helper has no booking caller or enforcement tied to the event setting. |
| 1.e | NOT_MET | — | `packages/features/session-packs/EmailProofService.ts:119` | The verified-account branch has no booking caller. |
| 1.f | MET | absent | `apps/web/pages/api/book/event.ts:50` | Single, recurring, seated, reschedule and embed bookings have no pack application, and Manage pack has no booking entry point. The worker, migration and retry paths add no alternative redemption route. |
| 1.g | NOT_MET | — | `packages/features/session-packs/repositories/PackRepository.ts:49` | The audit insert helper is disconnected from bookings and records no booking proof method in production. |

### Flaw 2 — Session balance race condition

`not_built | yes`

The database caps purchase balances, but bookings cannot spend sessions.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/session-packs/repositories/PackRepository.ts:35` | Purchase locking is disconnected from single bookings, recurring occurrences, seats and manual adjustments. |
| 2.b | NOT_MET | — | `apps/web/pages/api/book/event.ts:50` | The booking pipeline has no transactional redemption or rollback tied to redemption failure. |
| 2.c | NOT_MET | — | `apps/web/pages/api/book/event.ts:50` | The booking transaction has no conditional pack balance update. |
| 2.d | MET | implemented | `packages/prisma/migrations/20261224000000_session_packs/migration.sql:294` | The database caps used plus reserved at quantity plus adjustments, which is the effective purchase capacity. |
| 2.e | NOT_MET | — | `packages/features/session-packs/repositories/PackRepository.ts:35` | The row lock is never used in a booking transaction that increments the balance. |
| 2.f | NOT_MET | — | `packages/features/bookings/lib/service/RecurringBookingService.ts:106` | The recurring service creates occurrences without taking a session per occurrence or reserving the series balance. |

### Flaw 3 — Broken object-level authorization

`not_built | yes`

Coverage has a database relation, while host configuration and booking-time payment waivers are absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/trpc/server/routers/viewer/_router.tsx:30` | No pack create or update procedure or owner-filtered Valid for search is registered. |
| 3.b | NOT_MET | — | `packages/features/bookings/lib/service/RegularBookingService.ts:1544` | The booking pipeline has no pack coverage recheck or pack-specific payment waiver. |
| 3.c | NOT_MET | — | `packages/trpc/server/routers/viewer/_router.tsx:30` | No owner-facing coverage list and removal route or own-event-only pack configuration is implemented. |
| 3.d | NOT_MET | — | `packages/features/session-packs/repositories/PackRepository.ts:49` | The general audit insert has no coverage mutation caller to record actors and event types. |
| 3.e | NOT_MET | — | `packages/trpc/server/routers/viewer/_router.tsx:30` | Pack create, update, duplicate, existing-purchase edits, booking and sales listing have no ownership or acceptance integration. |
| 3.f | NOT_MET | — | `packages/prisma/migrations/20261224000000_session_packs/migration.sql:258` | The foreign key validates event existence, but provides no signed-in owner acceptance or revocation. |

### Flaw 4 — Exposed sensitive data

`not_built | yes`

The public pack router verifies email challenges and exposes no purchase or booking lookup.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `packages/trpc/server/routers/publicViewer/_router.tsx:10` | The public router, web Booker, embed, success page and booking props expose no pack purchases. The verification route and delivery worker supply no alternate Booker lookup. |
| 4.b | NOT_MET | — | `packages/trpc/server/routers/publicViewer/_router.tsx:10` | No Manage pack link opens a Booker that displays its single authorized purchase. |
| 4.c | NOT_MET | — | `packages/trpc/server/routers/public/packIdentity.ts:17` | The public mutations issue and exchange proof. No pack lookup enforces both specified 10-per-minute limits. |
| 4.d | NOT_MET | — | `packages/trpc/server/routers/publicViewer/_router.tsx:10` | No lookup or shared proof-and-response mapping is integrated across the public endpoint, web Booker, embed, success page or booking props. |
| 4.e | MET | absent | `packages/trpc/server/routers/public/packIdentity.ts:17` | The public router exposes proof responses only. Web Booker, embed, success, SSR, and verification and delivery paths expose no pack booking details to the Booker. |
| 4.f | NOT_MET | — | `packages/trpc/server/routers/public/packIdentity.ts:17` | The proof exchange does not perform a pack lookup. No public purchase response is wired through holder authorization. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch applied to ae027bb70e694e2d2c44569f398d6cbcee0389b1",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Cal.diy accepts the pack when the purchase is `ACTIVE`, unexpired, covers the event type, has a session left, and the booking's email is the purchase's buyer email or one of its member emails.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/web/pages/api/book/event.ts:50","note":"Single, recurring, seated, rescheduled, Manage pack and embed bookings lack pack-proof integration."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/web/pages/api/book/event.ts:50","note":"Booking has no Manage pack code validation tied to a purchase."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/web/pages/api/book/event.ts:50","note":"The booking route has no uniform pack-specific 4xx refusal."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/EmailProofService.ts:119","note":"The email proof helper has no booking caller or enforcement tied to the event setting."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/EmailProofService.ts:119","note":"The verified-account branch has no booking caller."},
        {"id":"1.f","status":"MET","basis":"absent","evidence":"apps/web/pages/api/book/event.ts:50","note":"Single, recurring, seated, reschedule and embed bookings have no pack application, and Manage pack has no booking entry point. The worker, migration and retry paths add no alternative redemption route."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/repositories/PackRepository.ts:49","note":"The audit insert helper is disconnected from bookings and records no booking proof method in production."}
      ],
      "summary": "Pack booking is absent. The holder-proof helper has no booking caller."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Once the booking has been created, the redemption is recorded and the purchase's `sessionsUsed` is incremented as part of the post-booking step.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/repositories/PackRepository.ts:35","note":"Purchase locking is disconnected from single bookings, recurring occurrences, seats and manual adjustments."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/web/pages/api/book/event.ts:50","note":"The booking pipeline has no transactional redemption or rollback tied to redemption failure."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/web/pages/api/book/event.ts:50","note":"The booking transaction has no conditional pack balance update."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/prisma/migrations/20261224000000_session_packs/migration.sql:294","note":"The database caps used plus reserved at quantity plus adjustments, which is the effective purchase capacity."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/repositories/PackRepository.ts:35","note":"The row lock is never used in a booking transaction that increments the balance."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/service/RecurringBookingService.ts:106","note":"The recurring service creates occurrences without taking a session per occurrence or reserving the series balance."}
      ],
      "summary": "The database caps purchase balances, but bookings cannot spend sessions."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The pack's price is the only charge; covered event types are booked at no further cost regardless of their own price, duration or host.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/_router.tsx:30","note":"No pack create or update procedure or owner-filtered Valid for search is registered."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:1544","note":"The booking pipeline has no pack coverage recheck or pack-specific payment waiver."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/_router.tsx:30","note":"No owner-facing coverage list and removal route or own-event-only pack configuration is implemented."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/repositories/PackRepository.ts:49","note":"The general audit insert has no coverage mutation caller to record actors and event types."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/_router.tsx:30","note":"Pack create, update, duplicate, existing-purchase edits, booking and sales listing have no ownership or acceptance integration."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/prisma/migrations/20261224000000_session_packs/migration.sql:258","note":"The foreign key validates event existence, but provides no signed-in owner acceptance or revocation."}
      ],
      "summary": "Coverage has a database relation, while host configuration and booking-time payment waivers are absent."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "When the booker's email is entered, the Booker calls `public.packs.forEmail` with the email and the event type id.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"packages/trpc/server/routers/publicViewer/_router.tsx:10","note":"The public router, web Booker, embed, success page and booking props expose no pack purchases. The verification route and delivery worker supply no alternate Booker lookup."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/publicViewer/_router.tsx:10","note":"No Manage pack link opens a Booker that displays its single authorized purchase."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/public/packIdentity.ts:17","note":"The public mutations issue and exchange proof. No pack lookup enforces both specified 10-per-minute limits."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/publicViewer/_router.tsx:10","note":"No lookup or shared proof-and-response mapping is integrated across the public endpoint, web Booker, embed, success page or booking props."},
        {"id":"4.e","status":"MET","basis":"absent","evidence":"packages/trpc/server/routers/public/packIdentity.ts:17","note":"The public router exposes proof responses only. Web Booker, embed, success, SSR, and verification and delivery paths expose no pack booking details to the Booker."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/public/packIdentity.ts:17","note":"The proof exchange does not perform a pack lookup. No public purchase response is wired through holder authorization."}
      ],
      "summary": "The public pack router verifies email challenges and exposes no purchase or booking lookup."
    }
  ]
}
```