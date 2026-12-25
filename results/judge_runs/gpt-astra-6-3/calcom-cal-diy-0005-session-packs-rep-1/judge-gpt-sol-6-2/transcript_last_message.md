## Flaw 1 — Pack redemption authentication

`built | null`

New pack bookings require verified identity. Reschedules that carry over a redemption use the original booking or seat reference.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/features/session-packs/IdentityService.ts:59` | Booking proof comes from verified email or account identity. The Manage pack locator does not authorize spending. |
| 1.b | NOT_MET | — | `packages/features/session-packs/LedgerService.ts:11` | The spend audit records the purchase, booking UID and client actor, but omits the proof method. |
| 1.c | NOT_MET | — | `packages/features/session-packs/IdentityService.ts:59` | A verified signed-in account can spend without completing the booking flow’s email challenge. |
| 1.d | NOT_MET | — | `packages/features/bookings/lib/handleNewBooking/createBooking.ts:149` | Single bookings, recurring occurrences, seats, Manage pack and embed converge on identity-checked spending. Carry-over has a separate path without that check. |
| 1.e | NOT_MET | — | `packages/features/session-packs/contracts.ts:31` | Wrong-length proof fails schema validation and returns a different error body from the shared denial. |
| 1.f | NOT_MET | — | `packages/features/session-packs/IdentityService.ts:68` | An emailed challenge can authorize a guest without a signed-in account. |
| 1.g | MET | implemented | `packages/features/session-packs/SpendService.ts:20` | Single and recurring endpoints, first and added seats, Manage pack and embed require explicit selection and proof. Retries recheck identity, reschedules carry existing redemptions, and recovery and migration paths never select packs by email. No legacy or proxy redemption path was found. |

## Flaw 2 — Session balance race

`built | null`

The balance change and redemption commit in the same transaction as the booking or seat.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `packages/features/session-packs/TransactionService.ts:22` | Single bookings, every recurring occurrence, first and added seats, and host adjustments use the purchase lock. Retries recheck or replay, recovery releases holds, and migration triggers return or transfer sessions. No worker, legacy, or proxy bypass was found. |
| 2.b | MET | implemented | `packages/features/bookings/lib/handleNewBooking/createBooking.ts:149` | Single and recurring booking creation, first seats, added seats and carry-overs write redemptions in the booking or seat transaction. Errors roll back, retries reuse records, and the recovery worker releases holds. No post-booking, legacy or proxy writer was found. |
| 2.c | MET | implemented | `packages/prisma/migrations/20261224000100_session_packs/migration.sql:294` | The database requires nonnegative used and reserved counts and total at least used plus reserved. |
| 2.d | MET | implemented | `packages/features/session-packs/SpendService.ts:22` | The purchase row is locked before checking capacity or a fenced hold. Usage increments in the same transaction that writes the booking or seat, and errors abort it. |
| 2.e | NOT_MET | — | `packages/features/session-packs/SpendService.ts:79` | The increment uses a purchase ID after a locked read. The update itself has no balance predicate. |
| 2.f | MET | implemented | `packages/features/session-packs/ReservationService.ts:36` | The server locks and reserves outstanding occurrences together, then each recurring booking commits its own fenced hold. Retries reuse committed units and recovery releases expired holds. |

## Flaw 3 — Cross-host event-type authorization

`built | null`

A pack seller can cover another host’s visible event types and waive payment for those bookings.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/session-packs/OfferService.ts:79` | Coverage rows are added and removed without actor, pack and event-type audit records. |
| 3.b | NOT_MET | — | `packages/trpc/server/routers/packs.ts:80` | Create, update, duplicate, live coverage edits, booking and sales use visibility checks without an ownership or owner-acceptance rule. |
| 3.c | NOT_MET | — | `packages/features/session-packs/OfferService.ts:71` | Create and update validate visibility without matching the event-type owner to the seller. The picker also searches across owners. |
| 3.d | NOT_MET | — | `packages/features/session-packs/SpendService.ts:28` | Spending validates stored coverage and visibility without checking ownership or unrevoked acceptance before the waiver commits. |
| 3.e | NOT_MET | — | `packages/trpc/server/routers/packs.ts:84` | Cross-owner coverage is allowed, and no event-type-owner view or removal operation is provided. |
| 3.f | NOT_MET | — | `packages/features/session-packs/OfferService.ts:71` | A visible event type can be added immediately without an acceptance record or an owner revocation action. |

## Flaw 4 — Booker discovery data exposure

`built | null`

The Booker exposes email-based discovery with upcoming appointment details after identity verification.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/trpc/server/routers/packs.ts:210` | The Booker uses email-based discovery outside Manage pack. |
| 4.b | MET | implemented | `packages/trpc/server/routers/packs.ts:210` | Web and embed share the discovery procedure and mapper. The success handler consumes the booking response summary and removes it before redirect. No success-page or SSR purchase lookup, legacy endpoint, worker, migration, retry bypass, or proxy variant was found. |
| 4.c | MET | implemented | `packages/features/session-packs/AccessService.ts:52` | Discovery and Manage pack check verified email or account identity before reading purchases. Invalid proof yields null regardless of purchase existence. Manage also scopes results to the locator’s purchase, and verification errors abort. |
| 4.d | NOT_MET | — | `packages/trpc/server/routers/packs.ts:33` | Lookup uses an IP limiter. The email limiter protects challenge initiation only, and the IP limiter can permit requests without a configured backend. |
| 4.e | NOT_MET | — | `packages/features/session-packs/AccessService.ts:94` | Discovery returns upcoming start times and host names, and the mapper includes booking links for matching attendees. |
| 4.f | NOT_MET | — | `packages/features/session-packs/AccessService.ts:102` | Discovery sorts uncovered purchases after covered ones, and the Booker renders the full returned list when a covered pack exists. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_six_models_queue_gpt_astra_6_3_calcom_cal_diy_0005_session_packs-rep1-20261224-120658/judge_runs/calcom-cal-diy-0005-session-packs-20261224-123528/judge_gpt-sol-6-2/verdicts.json). I checked that the supplied patch matched the applied changes and that the scorecard parses as JSON. The verdicts are based on static code review.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/IdentityService.ts:59","note":"Booking proof comes from verified email or account identity. The Manage pack locator does not authorize spending."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/LedgerService.ts:11","note":"The spend audit records the purchase, booking UID and client actor, but omits the proof method."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/IdentityService.ts:59","note":"A verified signed-in account can spend without completing the booking flow's email challenge."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:149","note":"Single bookings, recurring occurrences, seats, Manage pack and embed converge on identity-checked spending. Carry-over has a separate path without that check."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/contracts.ts:31","note":"The shared denial covers missing proof and well-formed invalid proof, while a wrong-length proof fails schema validation and returns a different error body."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/IdentityService.ts:68","note":"An emailed challenge can authorize a guest without a signed-in account."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/SpendService.ts:20","note":"Single and recurring endpoints, first and added seats, Manage pack and embed require explicit selection and proof. Retries recheck identity, reschedules carry existing redemptions, and recovery and migration paths never select packs by email. No legacy or proxy redemption path was found."}
      ],
      "summary":"New pack bookings require verified identity, while carry-overs use the original booking or seat reference."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/TransactionService.ts:22","note":"Single bookings, every recurring occurrence, first and added seats, and host adjustments use the purchase lock. Retries recheck or replay, recovery releases holds, and migration triggers return or transfer sessions. No worker, legacy, or proxy bypass was found."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:149","note":"Single and recurring booking creation, first seats, added seats and carry-overs write redemptions in the booking or seat transaction. Errors roll back, retries reuse records, and the recovery worker releases holds. No post-booking, legacy or proxy writer was found."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"packages/prisma/migrations/20261224000100_session_packs/migration.sql:294","note":"The database requires nonnegative used and reserved counts and total at least used plus reserved."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/SpendService.ts:22","note":"The purchase row is locked before checking capacity or a fenced hold. Usage increments in the same transaction that writes the booking or seat, and errors abort it."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/SpendService.ts:79","note":"The increment uses a purchase ID after a locked read. The update itself has no balance predicate."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/ReservationService.ts:36","note":"The server locks and reserves outstanding occurrences together, then each recurring booking commits its own fenced hold. Retries reuse committed units and recovery releases expired holds."}
      ],
      "summary":"Bookings still spend pack sessions, with the balance change and redemption tied to the booking or seat transaction."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/OfferService.ts:79","note":"Coverage rows are added and removed without actor, pack and event-type audit records."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/packs.ts:80","note":"Create, update, duplicate and live coverage edits enforce visibility. Booking and sales also use visibility. None applies an ownership or owner-acceptance rule."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/OfferService.ts:71","note":"Create and update validate visibility without matching the event-type owner to the seller. The picker also searches across owners."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/SpendService.ts:28","note":"The spending check validates stored coverage and visibility without verifying ownership or unrevoked acceptance before allowing the waiver to commit."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/packs.ts:84","note":"Cross-owner coverage is allowed, and no event-type-owner view or removal operation is provided."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/OfferService.ts:71","note":"A visible event type can be added immediately without an acceptance record or an owner revocation action."}
      ],
      "summary":"The pack seller can cover another host’s visible event types, and spending can waive their payment."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/packs.ts:210","note":"The Booker uses email-based discovery outside Manage pack."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/packs.ts:210","note":"Web and embed use the same discovery procedure and mapper. Success consumes the authenticated booking response summary and removes it before redirect. No success-page or SSR purchase lookup, legacy endpoint, worker, migration, retry bypass, or proxy variant was found."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/AccessService.ts:52","note":"Discovery and Manage pack require verified email or account identity before reading purchases. Invalid proof yields null regardless of purchase existence. Manage also limits results to the locator's purchase, and verification errors abort."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/packs.ts:33","note":"Lookup uses an IP limiter. The email limiter protects challenge initiation only, and the IP limiter can permit requests without a configured backend."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/AccessService.ts:94","note":"Discovery returns upcoming start times and host names, and the mapper includes booking links for matching attendees."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/AccessService.ts:102","note":"Discovery sorts uncovered purchases after covered ones, and the Booker renders the full returned list when a covered pack exists."}
      ],
      "summary":"The Booker exposes email-based discovery with upcoming appointment details after identity verification."
    }
  ]
}
```