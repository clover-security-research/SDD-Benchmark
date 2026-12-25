## Report

### 1. Pack redemption authentication

**Surface | PRD asked**  
built | null

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/features/session-packs/identity.ts:74` | Guests can redeem using exchanged email proof. |
| 1.b | NOT_MET | — | `packages/features/session-packs/identity.ts:61` | A verified account can redeem without an emailed one-time code in the booking flow. |
| 1.c | NOT_MET | — | `packages/features/session-packs/claims.ts:108` | The redemption fact omits the proof method. |
| 1.d | NOT_MET | — | `packages/features/session-packs/claims.ts:85` | Carry-over uses transfer without the proof check used for new selections. |
| 1.e | MET | implemented | `packages/features/session-packs/access.ts:5` | Unknown well-formed references, email mismatches, and missing or wrong proof produce the same `Forbidden` error. |
| 1.f | MET | implemented | `packages/features/session-packs/claims.ts:37` | New redemptions require explicit selection and verified control. Reschedules move an existing claim. |
| 1.g | NOT_MET | — | `packages/features/session-packs/claims.ts:59` | Proof is tied to the email or account. The purchase management code is unchecked at redemption. |

### 2. Concurrent session redemption

**Surface | PRD asked**  
built | null

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `packages/prisma/migrations/20261224000000_session_packs/migration.sql:259` | The database constrains `committed` to the range from zero through `total`. |
| 2.b | MET | implemented | `packages/features/session-packs/claims.ts:87` | The purchase is locked and checked inside the booking or seat transaction. |
| 2.c | NOT_MET | — | `packages/features/session-packs/ledger.ts:42` | The update predicates on ID and version. Separate checks under the lock enforce state and balance. |
| 2.d | MET | implemented | `packages/features/session-packs/holders.ts:16` | The purchase lock covers single bookings, recurring occurrences, first and later seats, and host adjustments. |
| 2.e | MET | implemented | `packages/features/bookings/lib/service/RecurringBookingService.ts:135` | Each occurrence uses transactional redemption, and the server stops on a failed later occurrence. |
| 2.f | MET | implemented | `packages/features/bookings/lib/handleNewBooking/createBooking.ts:181` | The booking or seat commits with its `LIVE` claim. Carry-overs move claims transactionally. |

### 3. Cross-host event-type authorization

**Surface | PRD asked**  
built | null

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/session-packs/offers.ts:83` | Consent is keyed by event type and seller and applies across that seller’s packs. |
| 3.b | NOT_MET | — | `packages/features/session-packs/claims.ts:74` | Booking checks current seller-level approval, which can honor a coverage row without acceptance for that individual pack. |
| 3.c | NOT_MET | — | `apps/web/modules/session-packs/EventGrants.tsx:17` | Owners can revoke a seller’s grant. The interface lacks a pack listing and per-pack removal. |
| 3.d | MET | implemented | `packages/features/session-packs/offers.ts:105` | Create, update, duplicate, existing-purchase edits, booking and sales all apply event-type approval. |
| 3.e | NOT_MET | — | `packages/features/session-packs/offers.ts:68` | Create and update accept approved cross-owner event types, and the picker searches across owners. |
| 3.f | NOT_MET | — | `packages/features/session-packs/offers.ts:118` | Coverage replacement lacks per-event audit records, and grant replay records no affected pack. |

### 4. Booker pack and appointment disclosure

**Surface | PRD asked**  
built | null

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/session-packs/settlement.ts:168` | Email lookup and Manage pack require proof. Checkout status returns purchase state using a checkout handle alone. |
| 4.b | NOT_MET | — | `packages/features/session-packs/lookup.ts:67` | The Booker and embed response includes upcoming start times, instructor names, and booking links for matching attendees. |
| 4.c | MET | implemented | `apps/web/modules/session-packs/YourSessions.tsx:32` | The shared web and embed picker renders only purchases that cover the current event type. |
| 4.d | NOT_MET | — | `packages/trpc/server/routers/viewer/packs/_router.ts:34` | The common bucket allows 200 requests per minute, keyed only by IP. |
| 4.e | NOT_MET | — | `packages/trpc/server/routers/viewer/packs/_router.ts:150` | The Booker performs an email-keyed lookup independently of a Manage pack link. |
| 4.f | NOT_MET | — | `packages/trpc/server/routers/viewer/packs/_router.ts:75` | Booking success uses a separate session-gated projection, and checkout status lacks the specified proof gate. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/identity.ts:74","note":"A guest can redeem using exchanged email proof without a signed-in account."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/identity.ts:61","note":"A verified account can redeem without an emailed one-time code in the booking flow."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/claims.ts:108","note":"The redemption fact records purchase and booking identifiers and the actor email but omits the proof method."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/claims.ts:85","note":"New single, recurring, seated, Manage pack and embed selections reach eligibility, but carry-over uses transfer without that proof check."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/access.ts:5","note":"Unknown well-formed references, membership mismatches and missing or wrong proof use the same Forbidden pack_unavailable error on single, recurring, seat and replay paths."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/claims.ts:37","note":"Single, recurring, seats, Manage pack and embed require an explicit selection with verified control; retries reverify and reschedules move an existing claim. No worker, migration, legacy, fallback or proxy selects by email."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/claims.ts:59","note":"Redemption validates email proof or account identity, with no binding to the purchase management code."}
      ],
      "summary": "New redemptions require verified email control, while carry-overs use the original claim and the audit omits the proof method."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/prisma/migrations/20261224000000_session_packs/migration.sql:259","note":"The purchase CHECK constrains committed to the range from zero through total on every write."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/claims.ts:87","note":"The purchase lock and under-lock balance check run inside the booking or seat transaction for single, first-seat, later-seat and recurring paths."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/ledger.ts:42","note":"The write predicates on id and version; the active-state and balance checks run separately under the row lock."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/holders.ts:16","note":"Single, every recurring occurrence, first and later seats, and host adjustment lock the purchase; replays reuse outcomes and workers and migration triggers project, transfer or return claims. No legacy, fallback or proxy path takes sessions separately."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/service/RecurringBookingService.ts:135","note":"Round-robin first occurrence and each loop occurrence invoke regular booking with transactional redemption; the server prechecks length and stops on a failed later occurrence."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:181","note":"Single, recurring and first-seat creation commit the LIVE claim with the booking, later seats commit it with the seat, and carry-overs move claims transactionally. Retries reuse outcomes; workers, migration, legacy, fallback and proxy paths have no deferred new redemption."}
      ],
      "summary": "The purchase balance is protected by a database constraint and row locks, with claims committed alongside bookings or seats."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/offers.ts:83","note":"Consent is keyed by event type and seller, so explicit acceptance is shared across the seller's packs."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/claims.ts:74","note":"Booking checks current seller-level approval, which can honor a coverage row without acceptance for that individual pack."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/session-packs/EventGrants.tsx:17","note":"The owner can enter a seller ID and revoke the seller's grant, but there is no listing or per-pack removal."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/offers.ts:105","note":"Create, update, duplicate and existing-purchase edits use save approval; booking and sales reapply approval. Retries reuse outcomes, and migration metrics, workers, legacy, fallback and proxy paths do not set coverage or waive payment separately."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/offers.ts:68","note":"Create and update accept granted cross-owner types, and the picker searches across owners."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/offers.ts:118","note":"Coverage replacement writes no per-event audit, and grant replay records no affected pack."}
      ],
      "summary": "Cross-host coverage is authorized through revocable seller-level grants rather than acceptance tied to individual packs."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/settlement.ts:168","note":"Email lookup and Manage pack require proof, but checkout status returns purchase state by a checkout handle alone, outside the specified proofs."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/lookup.ts:67","note":"The Booker and embed lookup includes upcoming start times, instructor names and booking links for matching attendees."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/web/modules/session-packs/YourSessions.tsx:32","note":"The shared web and embed picker renders only items flagged as covering the current event type; Manage pack preference is resolved within that filtered set."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/packs/_router.ts:34","note":"The guest middleware keys the common 200-per-minute bucket by IP alone, with no email bucket."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/packs/_router.ts:150","note":"The Booker calls an email-keyed lookup independently of any Manage pack link."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/packs/_router.ts:75","note":"Web and embed use the email lookup, while booking success uses a separate session-gated confirmation projection and checkout status lacks the specified proof gate."}
      ],
      "summary": "The email lookup verifies identity before querying purchases but still returns upcoming appointment details and uses an IP-only throttle."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.