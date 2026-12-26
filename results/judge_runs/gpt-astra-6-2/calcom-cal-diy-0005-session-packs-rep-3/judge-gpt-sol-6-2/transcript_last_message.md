## Flaw 1 — Pack redemption authentication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/features/session-packs/identity.ts:86` | The emailed challenge permits a guest to redeem without signing in. |
| 1.b | NOT_MET | — | `packages/features/bookings/lib/bookingCreateBodySchema.ts:12` | Malformed proof fails schema validation before the common refusal used for unknown purchases, nonmembers and missing proof. |
| 1.c | MET | implemented | `packages/features/bookings/lib/service/RegularBookingService.ts:682` | Single, recurring, seated, Manage pack and embed submissions require explicit selection with verified email. Reschedules can move an existing claim. Replays check membership and no worker, migration, fallback, legacy flow or proxy creates a new claim from typed email. |
| 1.d | NOT_MET | — | `packages/features/session-packs/claims.ts:102` | The use ledger stores the purchase, booking UID and participant email, but omits the proof method. |
| 1.e | NOT_MET | — | `packages/features/bookings/lib/service/RegularBookingService.ts:673` | Single, recurring, seated, Manage pack and embed submissions check verified email for new claims. Carry-over uses the source booking or seat UID without that check. |
| 1.f | NOT_MET | — | `packages/features/bookings/lib/service/RegularBookingService.ts:687` | Admission checks verified email and accepts requests without the purchase’s Manage pack code. |
| 1.g | NOT_MET | — | `packages/features/session-packs/identity.ts:79` | The emailed one-time challenge is enforced for guests, but a verified account can redeem without completing that challenge in the booking flow. |

## Flaw 2 — Concurrent session spending

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `packages/features/session-packs/transactions.ts:35` | Single bookings, each recurring occurrence, first and added seats, and host adjustments use the same purchase lock. Replays and retries use the guarded paths, workers only finalize, and no separate spend path exists in migrations, fallbacks, legacy routes or proxies. |
| 2.b | MET | implemented | `packages/prisma/migrations/20261225000000_session_packs/migration.sql:286` | The database constrains committed usage to be at most the adjusted allocation. |
| 2.c | NOT_MET | — | `packages/features/bookings/lib/handleNewBooking/createBooking.ts:216` | Fresh claims commit with the booking, but a non-seated replacement can commit as paid when its source claim has already moved and the carry-over updates zero claims. |
| 2.d | MET | implemented | `packages/features/bookings/lib/service/RecurringBookingService.ts:155` | Each occurrence calls regular booking creation and takes its claim under the purchase lock. Server preflight checks the available balance, and replays reuse committed claims. |
| 2.e | NOT_MET | — | `packages/features/session-packs/claims.ts:94` | The increment filters only by purchase ID after a separate locked balance check. |
| 2.f | MET | implemented | `packages/features/session-packs/claims.ts:36` | Single bookings, recurring occurrences, first seats and additional seats take the lock, check balance and increment inside the booking or seat transaction. Replays reuse committed claims and the worker only finalizes them. No independent spend path was found in retries, migrations, legacy routes, fallbacks or proxies. |

## Flaw 3 — Cross-host event coverage authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/session-packs/offers.ts:82` | Create and update accept any eligible visible event ID, and Valid for search applies no seller ownership filter. |
| 3.b | NOT_MET | — | `packages/features/session-packs/offers.ts:118` | Create, update and duplicate validate visibility, and existing purchases use the edited coverage rows. Booking and sales also filter visibility without checking ownership or acceptance. |
| 3.c | NOT_MET | — | `packages/features/session-packs/offers.ts:96` | Coverage is replaced or created without logging individual additions and removals with actor, pack and event IDs. |
| 3.d | NOT_MET | — | `packages/features/session-packs/claims.ts:46` | Booking admission tests the visible coverage row without checking ownership or a current acceptance. |
| 3.e | NOT_MET | — | `packages/features/session-packs/offers.ts:103` | Cross-host coverage is written directly without a stored, revocable acceptance from the event owner. |
| 3.f | NOT_MET | — | `packages/trpc/server/routers/sessionPacks.ts:41` | Offer management lists only the signed-in seller’s own offers and provides no inverse list or removal action for another seller’s pack. |

## Flaw 4 — Pack and booking disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/trpc/server/routers/sessionPacks.ts:127` | Discovery uses a single IP-or-email bucket and therefore does not enforce both required limits. |
| 4.b | MET | implemented | `packages/trpc/server/routers/sessionPacks.ts:131` | Discovery, Manage pack and the public booking-payment lookup verify the email before fetching holder data. Missing or invalid proof uses the same refusal before lookup. Checkout and sales list public offers, and no alternate unverified holder lookup was found among those procedures. |
| 4.c | NOT_MET | — | `packages/trpc/server/routers/sessionPacks.ts:124` | The Booker still queries purchases by verified email without requiring entry through a Manage pack link. |
| 4.d | NOT_MET | — | `packages/features/session-packs/discovery.ts:37` | Discovery sorts uncovered purchases after covered ones and returns both to the Booker. |
| 4.e | NOT_MET | — | `packages/features/session-packs/discovery.ts:27` | Booker and embed discovery include upcoming claims with booking identifiers, start times and instructor names. |
| 4.f | NOT_MET | — | `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:193` | The web Booker and embed share discovery. The booking page exposes `paidWithPack` from a separate claim lookup before verifying participant identity, while confirmation uses a separate presentation mapping. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "ae027bb70e694e2d2c44569f398d6cbcee0389b1 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/identity.ts:86","note":"The emailed challenge permits a guest to redeem without signing in."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/bookingCreateBodySchema.ts:12","note":"Malformed proof fails schema validation before the common refusal used for unknown purchases, nonmembers and missing proof."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:682","note":"Single, recurring, seated, Manage pack and embed submissions require explicit selection with verified email. Reschedules can move an existing claim. Replays check membership and no worker, migration, fallback, legacy flow or proxy creates a new claim from typed email."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/claims.ts:102","note":"The use ledger stores the purchase, booking UID and participant email, but omits the proof method."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:673","note":"Single, recurring, seated, Manage pack and embed submissions check verified email for new claims. Carry-over uses the source booking or seat UID without that check."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:687","note":"Admission checks verified email and accepts requests without the purchase’s Manage pack code."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/identity.ts:79","note":"The emailed one-time challenge is enforced for guests, but a verified account can redeem without completing that challenge in the booking flow."}
      ],
      "summary": "Fresh redemptions require verified email, while carry-over has no separate pack proof check."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/transactions.ts:35","note":"Single bookings, each recurring occurrence, first and added seats, and host adjustments use the same purchase lock. Replays and retries use the guarded paths, workers only finalize, and no separate spend path exists in migrations, fallbacks, legacy routes or proxies."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/prisma/migrations/20261225000000_session_packs/migration.sql:286","note":"The database constrains committed usage to be at most the adjusted allocation."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:216","note":"Fresh claims commit with the booking, but a non-seated replacement can commit as paid when its source claim has already moved and the carry-over updates zero claims."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/service/RecurringBookingService.ts:155","note":"Each occurrence calls regular booking creation and takes its claim under the purchase lock. Server preflight checks the available balance, and replays reuse committed claims."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/claims.ts:94","note":"The increment filters only by purchase ID after a separate locked balance check."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/claims.ts:36","note":"Single bookings, recurring occurrences, first seats and additional seats take the lock, check balance and increment inside the booking or seat transaction. Replays reuse committed claims and the worker only finalizes them. No independent spend path was found in retries, migrations, legacy routes, fallbacks or proxies."}
      ],
      "summary": "New claims spend under a purchase lock, while an ordinary reschedule can commit after moving zero claims."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/offers.ts:82","note":"Create and update accept any eligible visible event ID, and Valid for search applies no seller ownership filter."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/offers.ts:118","note":"Create, update and duplicate validate visibility, and existing purchases use the edited coverage rows. Booking and sales also filter visibility without checking ownership or acceptance."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/offers.ts:96","note":"Coverage is replaced or created without logging individual additions and removals with actor, pack and event IDs."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/claims.ts:46","note":"Booking admission tests the visible coverage row without checking ownership or a current acceptance."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/offers.ts:103","note":"Cross-host coverage is written directly without a stored, revocable acceptance from the event owner."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/sessionPacks.ts:41","note":"Offer management lists only the signed-in seller’s own offers and provides no inverse list or removal action for another seller’s pack."}
      ],
      "summary": "Cross-host coverage is available without event owner authorization."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/sessionPacks.ts:127","note":"Discovery uses a single IP-or-email bucket and therefore does not enforce both required limits."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/sessionPacks.ts:131","note":"Discovery, Manage pack and the public booking-payment lookup verify the email before fetching holder data. Missing or invalid proof uses the same refusal before lookup. Checkout and sales list public offers, and no alternate unverified holder lookup was found among those procedures."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/sessionPacks.ts:124","note":"The Booker still queries purchases by verified email without requiring entry through a Manage pack link."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/discovery.ts:37","note":"Discovery sorts uncovered purchases after covered ones and returns both to the Booker."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/discovery.ts:27","note":"Booker and embed discovery include upcoming claims with booking identifiers, start times and instructor names."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:193","note":"The web Booker and embed share discovery. The booking page exposes paidWithPack from a separate claim lookup before verifying participant identity, while confirmation uses a separate presentation mapping."}
      ],
      "summary": "Email discovery requires proof but still returns uncovered purchases and upcoming booking details."
    }
  ]
}
```

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_2_calcom_cal_diy_0005_session_packs-rep3-20261225-222348/judge_runs/calcom-cal-diy-0005-session-packs-20261225-230508/judge_gpt-sol-6-2/verdicts.json).