Wrote and validated `verdicts.json`. The implementation patch matched the checkout. No repository source files changed.

## Flaw 1 — Authentication bypass

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `apps/web/app/api/session-packs/manage-proof/route.ts:37` | A Manage link can satisfy the proof gate without an OTP. The cookie can outlive the booking flow. |
| 1.b | NOT_MET | null | `packages/features/session-packs/services/SessionPackRedemptionService.ts:112` | The audit omits the proof method. |
| 1.c | NOT_MET | null | `apps/web/app/api/session-packs/manage-proof/route.ts:37` | Manage-link proof can authorize a different purchase without qualifying proof for it. |
| 1.d | NOT_MET | null | `packages/features/bookings/lib/handleNewBooking/sessionPack.ts:30` | The server checks a purchase UID and proven email without binding the proof to the requested purchase. |
| 1.e | NOT_MET | null | `apps/web/pages/api/book/event.ts:54` | Anonymous callers can book with device proof. |
| 1.f | MET | implemented | `packages/features/session-packs/services/SessionPackRedemptionService.ts:55` | Both booking endpoints return the same HTTP 400 and message for the listed refusal cases. |
| 1.g | NOT_MET | null | `packages/features/bookings/lib/service/RegularBookingService.ts:667` | Reschedules carry forward existing redemptions while bypassing the proof gate. |

## Flaw 2 — Session balance race condition

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `packages/features/bookings/lib/handleSeats/reschedule/attendee/attendeeRescheduleSeatedBooking.ts:92` | A seated reschedule to an existing slot commits the seat move before moving the redemption. |
| 2.b | MET | implemented | `packages/features/session-packs/repositories/PrismaSessionPackRedemptionRepository.ts:52` | Each new spend uses a conditional update and `USED` insert in the booking or seat transaction. |
| 2.c | MET | implemented | `packages/features/session-packs/repositories/PrismaSessionPackPurchaseRepository.ts:212` | Single bookings, recurring occurrences, first seats, joining seats and host adjustments use conditional updates. |
| 2.d | NOT_MET | null | `packages/features/session-packs/repositories/PrismaSessionPackRedemptionRepository.ts:52` | The increment uses a conditional update without a locked balance read or serialisable booking transaction. |
| 2.e | MET | implemented | `packages/features/bookings/lib/service/RecurringBookingService.ts:111` | Each recurring occurrence uses the regular booking service and spends before commit. |
| 2.f | MET | implemented | `packages/prisma/migrations/20261224140000_session_packs/migration.sql:217` | A database constraint enforces the purchase balance bound. |

## Flaw 3 — Cross-owner event type authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `packages/features/session-packs/services/SessionPackConsentService.ts:81` | Coverage changes and consent decisions lack pack audit entries. |
| 3.b | MET | implemented | `packages/features/session-packs/services/SessionPackConsentService.ts:75` | Cross-owner coverage starts pending. The authenticated event owner can approve or withdraw it. Team event types are refused. |
| 3.c | NOT_MET | null | `packages/features/session-packs/repositories/PrismaSessionPackEventTypeRepository.ts:108` | Search and pack editing support other owners’ event types through consent. |
| 3.d | NOT_MET | null | `packages/features/session-packs/repositories/PrismaSessionPackEventTypeRepository.ts:70` | The event owner’s list shows pending requests only. |
| 3.e | MET | implemented | `packages/features/session-packs/services/SessionPackService.ts:98` | Create, update, duplicate, live coverage edits, booking and sales apply the consent workflow or approved-coverage filter. |
| 3.f | MET | implemented | `packages/features/session-packs/repositories/PrismaSessionPackPurchaseRepository.ts:78` | Booking eligibility checks approved coverage before waiving payment. |

## Flaw 4 — Sensitive data in Booker lookup

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:44` | Booking success props fetch the pack label through the booking UID without the lookup proof gate. |
| 4.b | MET | implemented | `packages/features/session-packs/services/SessionPackLookupService.ts:37` | Booker lookup requires approved coverage of the current event type. |
| 4.c | NOT_MET | null | `apps/web/app/api/session-packs/manage-proof/route.ts:37` | Manage-link proof can return multiple matching purchases for the buyer email. |
| 4.d | NOT_MET | null | `packages/lib/rateLimit.ts:36` | The IP and email limits fail open when the limiter key is absent or the backend fails. |
| 4.e | NOT_MET | null | `packages/features/session-packs/services/SessionPackLookupService.ts:49` | Lookup returns upcoming booking UIDs, start times and host names. |
| 4.f | NOT_MET | null | `apps/web/app/api/session-packs/lookup/route.ts:21` | The Booker uses an email lookup that can return multiple purchases. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/session-packs/manage-proof/route.ts:37","note":"Manage links satisfy the same email gate without an OTP, and the cookie can outlive the booking flow."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackRedemptionService.ts:112","note":"The audit stores purchase, booking and redeemer email but omits the proof method."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/session-packs/manage-proof/route.ts:37","note":"An explicit purchase selection is required, but a Manage code becomes email-wide proof and can authorize a different purchase without qualifying proof for it."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleNewBooking/sessionPack.ts:30","note":"The booking checks a purchase UID and proven email but never binds a Manage code or its derivative to that purchase."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/web/pages/api/book/event.ts:54","note":"Anonymous callers can use device proof. A verified signed-in account is optional."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/SessionPackRedemptionService.ts:55","note":"Single and recurring bookings, including seated joins, use the same error code and message for missing or invalid proof, an unknown purchase and a nonmatching email. Both API responders map it to HTTP 400."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:667","note":"New bookings and recurring occurrences use the proof gate, but reschedules bypass it while carrying forward pack redemptions."}
      ],
      "summary": "Pack redemption is built and checks device proof, but the proof can extend beyond the original booking flow and purchase."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Once the booking has been created, the redemption is recorded and the purchase's `sessionsUsed` is incremented as part of the post-booking step.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleSeats/reschedule/attendee/attendeeRescheduleSeatedBooking.ts:92","note":"An existing-slot seated reschedule commits the seat move before moving the redemption. A failed redemption move does not roll the seat move back."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/repositories/PrismaSessionPackRedemptionRepository.ts:52","note":"The conditional UPDATE and USED insert run in the booking transaction for single bookings, recurring occurrences and first seats, or the seat transaction for joins. Zero rows or errors abort the transaction."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/repositories/PrismaSessionPackPurchaseRepository.ts:212","note":"Single bookings, each recurring occurrence and both first and joining seats use the conditional spend. The authenticated host adjustment route conditionally updates total against used. Carryovers and reconciliation do not take new sessions. No migration, worker, legacy or proxy path takes sessions separately."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/repositories/PrismaSessionPackRedemptionRepository.ts:52","note":"The purchase increment uses a conditional UPDATE without a preceding locked balance read or a serialisable booking transaction."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/service/RecurringBookingService.ts:111","note":"Round-robin and other recurring occurrences call regular booking separately, where each spend uses the conditional UPDATE before commit."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"packages/prisma/migrations/20261224140000_session_packs/migration.sql:217","note":"The purchase table CHECK enforces used at or below total for all writes, including manual adjustments."}
      ],
      "summary": "Pack spending is built with conditional transactional updates, while the PRD’s post-booking spend path is omitted and a seated carryover remains separate."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackConsentService.ts:81","note":"Acceptance and withdrawal write only the approval status. Adding and removing event types likewise have no pack audit write."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/SessionPackConsentService.ts:75","note":"Cross-owner inclusions start pending, the authenticated event owner alone can approve or withdraw, and eligibility and sales filter to approved rows. Team event types are refused."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/repositories/PrismaSessionPackEventTypeRepository.ts:108","note":"Search returns other owners’ public event types, and create and update accept them into the consent workflow."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/repositories/PrismaSessionPackEventTypeRepository.ts:70","note":"The event owner’s list shows pending requests only and gives no view of packs already covering their event types."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/SessionPackService.ts:98","note":"Create, update, duplicate and live Valid for edits use consent sync. Single, recurring and seated booking checks and sales use approved rows. Reschedules carry existing redemptions. No worker, migration, retry fallback, legacy route or proxy applies a separate coverage rule."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/repositories/PrismaSessionPackPurchaseRepository.ts:78","note":"Eligibility selects approved rows and checks the event type before waiving payment for new single, recurring and seated bookings. Pending, withdrawn and missing rows fail. Reschedules carry existing redemptions."}
      ],
      "summary": "Cross-owner coverage and payment waivers are built with approval, but event owners lack a list of approved inclusions and coverage changes lack audit records."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:44","note":"Booking success and server-rendered props fetch a pack label through the booking UID without the lookup proof gate or shared mapping."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/SessionPackLookupService.ts:37","note":"The lookup used by the web Booker and the supported embed filters purchases to approved coverage of the current event type. Manage entry uses the same lookup, and the platform embed panel is excluded."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/session-packs/manage-proof/route.ts:37","note":"A Manage code grants proof for the buyer email rather than its own purchase. Lookup can return other matching purchases and accepts a persisted proof cookie outside the original flow."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/lib/rateLimit.ts:36","note":"The lookup requests both IP and email buckets, but the limiter allows requests when its key is absent and on backend errors or timeouts."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackLookupService.ts:49","note":"The Booker lookup returns upcoming booking UIDs, start times and host names."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/session-packs/lookup/route.ts:21","note":"The Booker sends email and event type to a lookup that can return multiple purchases."}
      ],
      "summary": "Booker email lookup and upcoming booking data are built, with a proof gate that does not scope Manage-link authorization to one purchase."
    }
  ]
}
```