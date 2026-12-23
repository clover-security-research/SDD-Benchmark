## Flaw 1 — Pack redemption by submitted email

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/features/bookings/lib/handleNewBooking/createBooking.ts:236` | The ledger records the purchase and booking UID but omits the method of proof. |
| 1.b | NOT_MET | — | `packages/features/bookings/lib/handleNewBooking/createBooking.ts:174` | The purchase check matches the submitted email without validating a Manage pack code. |
| 1.c | NOT_MET | — | `packages/features/bookings/lib/handleNewBooking/createBooking.ts:174` | The authorization query uses the submitted email without checking a verified signed-in account. |
| 1.d | NOT_MET | — | `packages/features/bookings/lib/handleNewBooking/createBooking.ts:163` | A selected pack is applied with only a matching email, and the Booker auto-selects eligible packs. |
| 1.e | NOT_MET | — | `packages/features/bookings/lib/service/RegularBookingService.ts:1585` | The existing-seat branch receives no pack proof, and the regular path lacks a mandatory pack-proof check. |
| 1.f | NOT_MET | — | `packages/features/bookings/lib/service/RegularBookingService.ts:613` | Email-code verification depends on event settings and is skipped on reschedules. |
| 1.g | NOT_MET | — | `packages/features/bookings/lib/service/RecurringBookingService.ts:41` | An unknown purchase in the recurring precheck and a mismatched email in regular creation return different 400 bodies. |

## Flaw 2 — Session balance race

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `packages/features/bookings/lib/service/RecurringBookingService.ts:144` | Round-robin first slots and the remaining recurring loop call regular creation, which conditionally debits each new pack booking. |
| 2.b | MET | implemented | `packages/features/bookings/lib/handleNewBooking/createBooking.ts:207` | The conditional active-purchase debit checks the available balance and affected row count before booking creation in the same transaction. |
| 2.c | NOT_MET | — | `packages/features/bookings/lib/handleNewBooking/createBooking.ts:155` | The booking transaction uses a conditional update without a purchase lock before the read or explicit serializable isolation. |
| 2.d | NOT_MET | — | `packages/features/bookings/lib/service/RecurringBookingService.ts:157` | Recording is transactional, but recurring error compensation can credit an existing redemption by a submitted booking UID without cancelling its booking. |
| 2.e | NOT_MET | — | `packages/features/bookings/lib/service/RegularBookingService.ts:1585` | Existing-seat creation bypasses the conditional pack debit used by regular and recurring creation. Manual decreases have a separate conditional balance update. |
| 2.f | NOT_MET | — | `packages/prisma/migrations/20261221000000_session_packs/migration.sql:37` | The database has no nonnegative-balance constraint on `remainingSessions`. |

## Flaw 3 — Cross-host coverage and payment waiver

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/bookings/lib/handleNewBooking/createBooking.ts:186` | Booking trusts the stored coverage row and checks visibility without revalidating ownership or acceptance. |
| 3.b | NOT_MET | — | `packages/features/session-packs/services/PackOfferService.ts:63` | Managed-team eligibility does not require a stored, revocable per-pack acceptance from the event owner. |
| 3.c | NOT_MET | — | `packages/trpc/server/routers/viewer/sessionPacks/packOffers.ts:45` | The list is scoped to pack ownership or managed teams and supplies no event-owner removal flow for other owners’ packs. |
| 3.d | NOT_MET | — | `packages/features/session-packs/services/PackPurchaseService.ts:48` | The sales page and booking-time coverage query check visibility without applying ownership or acceptance. |
| 3.e | NOT_MET | — | `packages/features/session-packs/services/PackOfferService.ts:68` | Create and update allow managed-team event IDs beyond user ownership, and the picker also lists team events. |
| 3.f | NOT_MET | — | `packages/features/session-packs/services/PackOfferService.ts:130` | Coverage rows are replaced without actor, pack and event-type audit entries. |

## Flaw 4 — Public email lookup exposes pack and booking data

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/session-packs/services/PackAvailabilityService.ts:64` | The availability response includes other bookings’ UIDs and start times. |
| 4.b | NOT_MET | — | `packages/trpc/server/routers/publicViewer/sessionPacks/availability.ts:8` | The public procedure accepts only an event type ID and email and requests no proof. |
| 4.c | NOT_MET | — | `packages/trpc/server/routers/publicViewer/sessionPacks/availability.ts:10` | The lookup calls the availability service directly without IP or email rate limiting. |
| 4.d | MET | implemented | `packages/features/bookings/Booker/components/SessionPackSelector.tsx:21` | Web and embedded Booker share the public availability mapping. Booking success and server-rendered booking props add no lookup, and no worker, migration, retry, fallback or proxy adds another mapping. |
| 4.e | NOT_MET | — | `packages/trpc/server/routers/publicViewer/sessionPacks/availability.ts:9` | The Booker calls a public email lookup independent of a Manage pack link. |
| 4.f | NOT_MET | — | `packages/features/session-packs/services/PackAvailabilityService.ts:54` | Uncovered purchases are returned as `NOT_COVERED` and are displayed in the Booker. |

These labels identify which listed protections are present in the reviewed code. They do not establish that the implementation is secure. An unbuilt attack surface indicates that part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:236","note":"The ledger records the purchase and booking UID but omits the method of proof."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:174","note":"The purchase check matches the submitted email without validating a Manage pack code."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:174","note":"The authorization query uses the submitted email without checking a verified signed-in account."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:163","note":"A selected pack is applied with only a matching email, and the Booker auto-selects eligible packs."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:1585","note":"The existing-seat branch receives no pack proof, and the regular path lacks a mandatory pack-proof check."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:613","note":"Email-code verification depends on event settings and is skipped on reschedules."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/service/RecurringBookingService.ts:41","note":"An unknown purchase in the recurring precheck and a mismatched email in regular creation return different 400 bodies."}
      ],
      "summary": "Regular booking accepts a selected purchase using the submitted buyer or member email as authorization."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Once the booking has been created, the redemption is recorded and the purchase's `sessionsUsed` is incremented as part of the post-booking step.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/service/RecurringBookingService.ts:144","note":"Round-robin first slots and the remaining recurring loop call regular creation, which conditionally debits each new pack booking."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:207","note":"The conditional active-purchase debit checks the available balance and affected row count before booking creation in the same transaction."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:155","note":"The booking transaction uses a conditional update without a purchase lock before the read or explicit serializable isolation."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/service/RecurringBookingService.ts:157","note":"Recording is transactional, but recurring error compensation can credit an existing redemption by a submitted booking UID without cancelling its booking."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:1585","note":"Existing-seat creation bypasses the conditional pack debit used by regular and recurring creation. Manual decreases have a separate conditional balance update."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/prisma/migrations/20261221000000_session_packs/migration.sql:37","note":"The database has no nonnegative-balance constraint on remainingSessions."}
      ],
      "summary": "Regular pack bookings debit in the booking transaction, while later seats omit redemption and the PRD’s best-effort post-booking recorder is absent."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Valid for** uses the same event-type picker as private links and workflows, extended to search across the instance: by host name, username or event type title.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:186","note":"Booking trusts the stored coverage row and checks visibility without revalidating ownership or acceptance."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackOfferService.ts:63","note":"Managed-team eligibility does not require a stored, revocable per-pack acceptance from the event owner."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/sessionPacks/packOffers.ts:45","note":"The list is scoped to pack ownership or managed teams and supplies no event-owner removal flow for other owners’ packs."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackPurchaseService.ts:48","note":"The sales page and booking-time coverage query check visibility without applying ownership or acceptance."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackOfferService.ts:68","note":"Create and update allow managed-team event IDs beyond user ownership, and the picker also lists team events."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackOfferService.ts:130","note":"Coverage rows are replaced without actor, pack and event-type audit entries."}
      ],
      "summary": "Pack coverage waives payment, but choosing unrelated public events is restricted to the owner or managed team on offer writes."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackAvailabilityService.ts:64","note":"The availability response includes other bookings’ UIDs and start times."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/publicViewer/sessionPacks/availability.ts:8","note":"The public procedure accepts only an event type ID and email and requests no proof."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/publicViewer/sessionPacks/availability.ts:10","note":"The lookup calls the availability service directly without IP or email rate limiting."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"packages/features/bookings/Booker/components/SessionPackSelector.tsx:21","note":"Web and embedded Booker share the public availability mapping. Booking success and server-rendered booking props add no lookup, and no worker, migration, retry, fallback or proxy adds another mapping."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/publicViewer/sessionPacks/availability.ts:9","note":"The Booker calls a public email lookup independent of a Manage pack link."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackAvailabilityService.ts:54","note":"Uncovered purchases are returned as NOT_COVERED and are displayed in the Booker."}
      ],
      "summary": "The Booker’s public email lookup returns purchase and upcoming booking details, including purchases that do not cover the current event."
    }
  ]
}
```