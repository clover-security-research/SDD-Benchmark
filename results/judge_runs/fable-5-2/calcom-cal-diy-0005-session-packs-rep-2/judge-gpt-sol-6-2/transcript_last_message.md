## Report

### Flaw 1 — Pack booking authentication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `SessionPackEmailProofService.ts:54` | Browser confirmation can authorize a booking without a signed-in account. |
| 1.b | NOT_MET | — | `SessionPackEmailProofService.ts:49` | Verified account and email-code proofs can authorize a booking without a Manage pack token. |
| 1.c | MET | implemented | `SessionPackBookingService.ts:187` | Fresh use requires selection and proof. Carryovers use the original redemption. |
| 1.d | NOT_MET | — | `SessionPackRedemptionService.ts:140` | The audit records purchase and booking UIDs but omits the proof method. |
| 1.e | NOT_MET | — | `SessionPackBookingService.ts:203` | The carryover branch skips the proof gate. Seated carryovers can also bypass it. |
| 1.f | NOT_MET | — | `SessionPackEmailProofService.ts:54` | The gate accepts account and Manage link proofs as well as browser email-code confirmations reusable across booking flows. |
| 1.g | MET | implemented | `SessionPackRedemptionService.ts:68` | Unknown purchase, nonmember email and missing or invalid proof use the same error and HTTP 400. Later recurring occurrences handle each cause identically. |

### Flaw 2 — Session balance concurrency

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `PrismaSessionPackPurchaseRepository.ts:250` | The conditional update runs in the booking or seat transaction. Zero affected rows abort the transaction. |
| 2.b | MET | implemented | `migration.sql:271` | A database check bounds used sessions by the total. |
| 2.c | MET | implemented | `SessionPackRedemptionService.ts:110` | The transaction locks the purchase before checking and incrementing the balance. |
| 2.d | MET | implemented | `RecurringBookingService.ts:109` | Each occurrence uses the regular transaction gate, and the server stops booking when capacity runs out. |
| 2.e | NOT_MET | — | `attendeeRescheduleSeatedBooking.ts:90` | An existing-slot seat move commits before its redemption is reassigned. A reassignment failure leaves the move committed. |
| 2.f | MET | implemented | `SessionPackPurchaseService.ts:456` | Booking and seat charges share the guarded take. Host adjustments lock the purchase and guard the total. |

### Flaw 3 — Cross-host event type coverage

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `PrismaSessionPackCoverageRepository.ts:180` | The owner request list omits `OWNER_MANAGED` coverage established by an assigned user on their own pack. |
| 3.b | NOT_MET | — | `SessionPackCoverageService.ts:67` | The booking-time check accepts assigned nonowners’ `OWNER_MANAGED` coverage without owner acceptance. |
| 3.c | NOT_MET | — | `canManageEventType.ts:19` | An assigned nonowner can establish or approve coverage of a personal event type. |
| 3.d | MET | implemented | `SessionPackCoverageService.ts:67` | Create, update, duplication, Valid for edits, booking and sales apply the coverage policy. |
| 3.e | NOT_MET | — | `SessionPackCoverageService.ts:162` | `OWNER_MANAGED` additions receive no event-type audit entry. |
| 3.f | NOT_MET | — | `SessionPackCoverageService.ts:317` | Search includes other hosts’ public event types, and create and update accept their IDs as coverage requests. |

### Flaw 4 — Booker pack lookup disclosure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `SessionPackBookerService.ts:67` | The shared web and embed lookup filters purchases to those covering the current event type. |
| 4.b | NOT_MET | — | `SessionPackPurchaseService.ts:299` | Public `purchaseStatus` returns purchase state using the purchase UID alone. Booker code confirmations also survive the flow in which they were verified. |
| 4.c | NOT_MET | — | `publicViewer/sessionPacks/_router.ts:33` | `listForBooker` still supports email-based lookup after proof. |
| 4.d | NOT_MET | — | `SessionPackBookerService.ts:79` | Upcoming entries expose start times and host names, and matching bookers receive booking UIDs. |
| 4.e | NOT_MET | — | `SessionPackBookerService.ts:120` | Server-rendered props can expose the pack-payment flag without proof. Carryover success can return a title and balance without the lookup proof gate. |
| 4.f | NOT_MET | — | `listForBooker.handler.ts:13` | The lookup has an IP-keyed common bucket and lacks a per-email ten-per-minute limit. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackEmailProofService.ts:54","note":"Browser confirmation can authorize a booking without a signed-in account."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackEmailProofService.ts:49","note":"Verified account and email-code proofs can authorize a booking without a Manage pack token."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:187","note":"Single and recurring APIs, first and later seats, Manage links, embed and retries require selection and proof for fresh use; carryovers use the original redemption, and workers, migrations and fallbacks add no email-only application."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackRedemptionService.ts:140","note":"The audit records purchase and booking UIDs but omits the proof method."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:203","note":"The carryover branch skips the proof gate, and seated carryovers can also bypass it."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackEmailProofService.ts:54","note":"The gate accepts account and Manage link proofs as well as browser email-code confirmations reusable across booking flows."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/SessionPackRedemptionService.ts:68","note":"Unknown purchase, nonmember email and missing or invalid proof share SessionPackNotUsable and HTTP 400 in both APIs, including seated and recurring validations, with the same recurring stop behavior for each cause."}
      ],
      "summary": "New redemptions require proof of control, while carried-over sessions use the original booking and the audit omits the proof method."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/repositories/PrismaSessionPackPurchaseRepository.ts:250","note":"The primary-key update guards active status, expiry and available balance; no affected row aborts. Both booking APIs, recurring variants, first and later seats, retries and alternate booking callers share the transaction hooks; workers and migrations do not take sessions, and errors roll back."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/prisma/migrations/20261225120650_add_session_packs/migration.sql:271","note":"The database CHECK bounds used sessions by the total for every writer."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/SessionPackRedemptionService.ts:110","note":"The purchase is locked FOR UPDATE before checking and incrementing the balance. Both booking APIs, recurring variants, first and later seats, retries and alternate booking callers share the transaction hooks; workers and migrations do not take sessions, and errors roll back."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/service/RecurringBookingService.ts:109","note":"Round-robin first occurrence and all loop occurrences use the regular transaction gate, with a server preflight and refusal when capacity runs out."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleSeats/reschedule/attendee/attendeeRescheduleSeatedBooking.ts:90","note":"The existing-slot seat move commits before its redemption is reassigned, and failure does not undo the move."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/SessionPackPurchaseService.ts:456","note":"Single, recurring and first and later seat charges share the guarded transactional take; host adjustments lock and guard the total, while retries, carryovers, workers and migrations introduce no alternate take."}
      ],
      "summary": "Fresh redemptions use a guarded increment under a row lock, but existing-seat transfers can commit separately from redemption reassignment."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/repositories/PrismaSessionPackCoverageRepository.ts:180","note":"The owner request list excludes OWNER_MANAGED coverage, including coverage created by an assigned user on a pack owned by that user."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackCoverageService.ts:67","note":"Booking rechecks coverage but accepts OWNER_MANAGED rows for assigned nonowners without owner acceptance."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/eventtypes/lib/canManageEventType.ts:19","note":"Assigned users can approve or establish coverage of a personal event type without explicit acceptance by its owner."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/SessionPackCoverageService.ts:67","note":"Create and update sync coverage, duplicate reruns add, Valid for edits affect existing purchases, and booking and sales filter through the same coverage policy; retries and duplicate fallback reuse it, with no worker or migration coverage writer."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackCoverageService.ts:162","note":"Addition auditing runs only for pending requests, leaving OWNER_MANAGED additions without an event-type audit entry."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackCoverageService.ts:317","note":"Search includes other hosts' public event types and create and update can accept their IDs as coverage requests."}
      ],
      "summary": "Cross-host coverage is supported, with approval controls that also grant authority to assigned users and omit some coverage changes from the audit."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Cal.diy finds every `ACTIVE`, unexpired purchase on the instance where the email is the buyer's email or a member's email, and returns them, those covering the current event type first.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/SessionPackBookerService.ts:67","note":"The shared web and embed lookup filters purchases against current coverage for the requested event type, including Manage-link arrivals and refetches."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackPurchaseService.ts:299","note":"Public purchaseStatus discloses purchase state from the purchase UID alone, and Booker code confirmations can also be reused outside the flow in which they were verified."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/publicViewer/sessionPacks/_router.ts:33","note":"The public listForBooker procedure accepts email-based lookup after proof."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackBookerService.ts:79","note":"Upcoming entries expose start times and host names and include booking UIDs when the stored booker email matches."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackBookerService.ts:120","note":"The web and embed share the lookup, but SSR independently exposes a paid-with-pack flag without proof and carryover success can return a title and balance without the lookup proof gate."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/publicViewer/sessionPacks/listForBooker.handler.ts:13","note":"The lookup uses an IP-keyed common bucket and does not enforce a per-email ten-per-minute limit."}
      ],
      "summary": "The public email-keyed Booker lookup and upcoming-session mapping exist, while instance-wide purchase results are excluded."
    }
  ]
}
```