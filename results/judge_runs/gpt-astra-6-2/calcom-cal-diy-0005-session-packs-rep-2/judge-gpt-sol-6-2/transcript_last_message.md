The verdicts are saved in `judge_gpt-sol-6-2/verdicts.json`. The review used static code inspection and did not modify repository source files.

## Flaw 1 — Pack booking authentication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/features/session-packs/identity.ts:41` | An emailed challenge can authorize a guest without a signed-in account. |
| 1.b | MET | implemented | `packages/features/bookings/lib/service/RegularBookingService.ts:666` | New funding requires verified proof across single, recurring, seated, Manage pack and embed requests. Reschedules carry existing claims. |
| 1.c | NOT_MET | — | `packages/features/session-packs/spend.ts:28` | Booking proof resolves to an email without requiring the purchase’s Manage pack code. |
| 1.d | NOT_MET | — | `packages/features/bookings/lib/service/RegularBookingService.ts:671` | Reschedules carry claims without applying any of the listed proof checks. |
| 1.e | NOT_MET | — | `packages/features/session-packs/identity.ts:41` | A verified account can obtain proof without an emailed code in that booking flow. |
| 1.f | NOT_MET | — | `packages/features/session-packs/spend.ts:218` | The audit records the purchase, booking and holder identity but omits the proof method. |
| 1.g | NOT_MET | — | `packages/features/session-packs/transactions.ts:41` | An unknown purchase raises NotFound. Wrong proof and email mismatch raise BadRequest. |

## Flaw 2 — Session balance race condition

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/bookings/lib/handleSeats/reschedule/attendee/attendeeRescheduleSeatedBooking.ts:47` | A seated reschedule to a new slot can create a payment-waived booking without carrying the claim. |
| 2.b | MET | implemented | `packages/features/session-packs/spend.ts:77` | The server reserves the entire series under a purchase lock before creating occurrences. |
| 2.c | NOT_MET | — | `packages/features/session-packs/spend.ts:172` | The increment filters by purchase ID. A separate read under the lock checks the balance. |
| 2.d | MET | implemented | `packages/features/session-packs/holders.ts:83` | Single and recurring bookings, new and existing seated slots, and host adjustments use purchase locks. |
| 2.e | MET | implemented | `packages/features/session-packs/spend.ts:130` | New bookings and seats check and increment usage under the purchase lock inside their creation transaction. |
| 2.f | MET | implemented | `packages/prisma/migrations/20261225000000_session_packs/migration.sql:327` | The database caps committed plus reserved units at the adjusted allowance. |

## Flaw 3 — Cross-host event coverage

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/session-packs/catalogue.ts:165` | Duplication copies visible coverage without ownership or acceptance checks. |
| 3.b | NOT_MET | — | `packages/features/session-packs/catalogue.ts:113` | Pack writes and Valid for search allow event types across owners. |
| 3.c | NOT_MET | — | `packages/features/session-packs/catalogue.ts:189` | Event owners have no reverse listing or removal path for other sellers’ packs. |
| 3.d | NOT_MET | — | `packages/features/session-packs/catalogue.ts:118` | Coverage replacement omits per-event audit entries. |
| 3.e | NOT_MET | — | `packages/features/session-packs/catalogue.ts:116` | Coverage is written without an acceptance record from the event owner. |
| 3.f | NOT_MET | — | `packages/features/session-packs/eligibility.ts:185` | The spend check accepts visible coverage without verifying ownership or acceptance. |

## Flaw 4 — Booker lookup disclosure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/session-packs/eligibility.ts:49` | Verified-email discovery works without opening a Manage pack link. |
| 4.b | NOT_MET | — | `packages/features/session-packs/checkout.ts:127` | The public checkout status lookup returns purchase status using the purchase ID alone. |
| 4.c | NOT_MET | — | `packages/trpc/server/routers/sessionPacks.ts:91` | The separate public purchase-status path skips the proof gate used by discovery. |
| 4.d | NOT_MET | — | `packages/features/session-packs/eligibility.ts:49` | Rate limits apply to challenge creation. Discovery calls have no per-IP and per-email limit. |
| 4.e | NOT_MET | — | `packages/features/session-packs/eligibility.ts:101` | Discovery returns booking identifiers, start times, host names and links. |
| 4.f | NOT_MET | — | `packages/features/session-packs/eligibility.ts:57` | Discovery returns uncovered purchases after covered purchases. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/identity.ts:41","note":"An emailed challenge can authorize a guest without a signed-in account."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:666","note":"Single, recurring, seated, Manage pack and embed requests apply new funding only with verified proof. Reschedules carry existing claims. No worker, migration, retry, legacy, fallback or proxy path selects a new pack by typed email."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/spend.ts:28","note":"The booking proof resolves to an email and does not require the named purchase’s Manage pack code."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:671","note":"Reschedules can carry the original claim without applying any of the listed account, code or email-proof checks."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/identity.ts:41","note":"A verified signed-in account can obtain booking proof without an emailed one-time code in that booking flow."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/spend.ts:218","note":"The spend audit stores purchase, booking and holder identity, but does not record how control was proved."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/transactions.ts:41","note":"An unknown purchase raises NotFound, while wrong proof or mismatched email raises BadRequest."}
      ],
      "summary": "New pack funding requires a verified principal, while carried reschedules and refusal responses have gaps."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleSeats/reschedule/attendee/attendeeRescheduleSeatedBooking.ts:47","note":"For a seat rescheduled to a new slot, the source seat is deleted separately and the new payment-waived booking can be created without a carried claim."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/spend.ts:77","note":"The recurring service reserves the entire series under a purchase lock before creating occurrences. Reservation retries check occurrence identities and failures release unused units."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/spend.ts:172","note":"The increment filters by purchase ID only. The balance check is a separate read under the row lock."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/holders.ts:83","note":"Single and recurring bookings, new and existing seated slots, and host adjustments all use purchase locks. Retries preserve locking, migrations enforce balance, and workers, legacy paths, fallbacks and proxies add no unlocked spend path."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/spend.ts:130","note":"New single and recurring bookings and both seat creation branches call the locked balance check and increment inside the booking or seat transaction. Retries re-enter the lock, and no worker, migration, legacy, fallback or proxy path creates a new spend."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"packages/prisma/migrations/20261225000000_session_packs/migration.sql:327","note":"The database caps committed plus reserved units at quantity plus adjustments for all writes, including booking, seat, recurring, host, retry and worker writes."}
      ],
      "summary": "New spends use locked transactions, while the new-slot seated reschedule can lose its carried claim."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/catalogue.ts:165","note":"Duplication copies visible coverage without checking event ownership or owner acceptance."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/catalogue.ts:113","note":"Create and update validate visibility and existence without an owner filter, and Valid for search also spans owners."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/catalogue.ts:189","note":"The list is scoped to packs the seller owns, with no reverse listing or removal path for event owners."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/catalogue.ts:118","note":"Coverage replacement deletes and recreates rows without per-event audit entries."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/catalogue.ts:116","note":"Coverage is written directly without an acceptance record from the event owner."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/eligibility.ts:185","note":"The spend check accepts a visible coverage row without confirming that the event owner owns the pack or accepted coverage."}
      ],
      "summary": "Visible event types can be covered across owners without acceptance."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When the booker's email is entered, the Booker calls `public.packs.forEmail` with the email and the event type id.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/eligibility.ts:49","note":"Bookers can discover purchases by verified email without starting from a Manage pack link."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/checkout.ts:127","note":"Booker discovery and management require proof, but the public checkout status lookup exposes purchase status using only the purchase ID."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/sessionPacks.ts:91","note":"Web and embed discovery share a proof gate and mapping, and booking success reads a local receipt, but the separate public purchase-status lookup skips the proof gate."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/eligibility.ts:49","note":"Discovery does not throttle lookup requests per IP and email. The rate-limit calls are on challenge creation."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/eligibility.ts:101","note":"Booker discovery returns booking identifiers, start times, host names and booking links."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/eligibility.ts:57","note":"Discovery selects all activated purchases for the verified principal and sorts uncovered purchases after covered ones."}
      ],
      "summary": "Proof-gated Booker discovery exists and returns appointment details, while the PRD’s direct email lookup is absent."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.