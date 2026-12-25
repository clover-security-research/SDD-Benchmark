## Flaw 1 — Pack redemption authentication

`built | null`

Public booking routes accept pack redemption and require a reusable email proof token for fresh claims.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET |  | `packages/features/packs/services/PackRedemptionService.ts:116` | The best-effort audit stores the actor email and both IDs but omits the proof method. |
| 1.b | MET | implemented | `packages/features/packs/services/PackRedemptionService.ts:52` | Single and recurring claims, including the recurring capacity check, use the same PackNotUsable message and HTTP 400 for the listed refusals. |
| 1.c | NOT_MET |  | `packages/features/packs/services/PackRedemptionService.ts:52` | The claim accepts an email device token without a purchase-bound Manage pack code. |
| 1.d | NOT_MET |  | `packages/features/bookings/lib/handleNewBooking/createBooking.ts:219` | New claims require an explicit purchase and token, but a token from a prior booking flow can apply the pack without any of the qualifying proofs. |
| 1.e | NOT_MET |  | `apps/web/modules/bookings/hooks/useYourSessions.ts:82` | The Booker reloads saved email proof across booking flows, and the claim accepts it without same-flow verification. |
| 1.f | NOT_MET |  | `packages/features/bookings/lib/handleNewBooking/createBooking.ts:204` | Reschedule carryover repoints the redemption before the claim proof check. |
| 1.g | NOT_MET |  | `packages/features/packs/services/PackRedemptionService.ts:52` | The claim accepts email-token proof from guests without a signed-in verified account. |

## Flaw 2 — Session balance race condition

`built | null`

Pack spending is implemented for single and recurring bookings through a guarded update within the booking transaction.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `packages/features/bookings/lib/handleNewBooking/createBooking.ts:160` | Single and recurring claims use the transaction client for a guarded active-balance update and roll back unless exactly one row changes. |
| 2.b | MET | implemented | `packages/prisma/migrations/20261224130000_add_session_packs/migration.sql:58` | The database CHECK bounds sessionsUsed by sessionsTotal. |
| 2.c | MET | implemented | `packages/features/packs/repositories/PrismaPackPurchaseRepository.ts:161` | Single and recurring claims use guarded updates, host adjustments atomically guard the new total, and seated requests cannot take a session. |
| 2.d | MET | implemented | `packages/features/bookings/lib/handleNewBooking/createBooking.ts:165` | Single and recurring claims insert the live redemption in the booking transaction, reschedules move it in that transaction, seated claims are refused and post-commit work only audits and notifies. |
| 2.e | NOT_MET |  | `packages/features/packs/repositories/PrismaPackRedemptionRepository.ts:51` | The booking transaction reads the purchase without a locking read or serializable isolation before the guarded update. |
| 2.f | MET | implemented | `packages/features/bookings/lib/service/RecurringBookingService.ts:113` | The round-robin first occurrence and every loop occurrence use the regular transactional claim, with an additional whole-series server capacity check. |

## Flaw 3 — Cross-host event-type authorization

`built | null`

Cross-host pack coverage can waive payment using seller-wide sharing permission.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET |  | `packages/features/packs/services/PackService.ts:209` | Duplicate copies coverage rows without the authorization check used for create, update, booking and sales listing. |
| 3.b | NOT_MET |  | `packages/features/packs/services/PackService.ts:263` | Sharing settings revoke access by seller and provide no view or removal action for individual pack–event links. |
| 3.c | NOT_MET |  | `packages/features/packs/services/PackService.ts:265` | Consent is stored per host and seller and applies across the seller's packs and the host's event types. |
| 3.d | NOT_MET |  | `packages/features/packs/services/PackRedemptionService.ts:93` | Booking-time checks accept seller-wide sharing without per-pack and per-event acceptance. |
| 3.e | NOT_MET |  | `packages/features/packs/services/PackService.ts:253` | The picker includes consenting foreign owners, and create and update accept their event types. |
| 3.f | NOT_MET |  | `packages/features/packs/services/PackService.ts:195` | Coverage updates replace event links without an actor, pack and event audit, and sharing changes also lack those records. |

## Flaw 4 — Booker pack lookup disclosure

`built | null`

The public email-keyed lookup returns cross-event pack data and upcoming booking details after device-token validation.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET |  | `packages/features/packs/services/PackLookupService.ts:45` | The Booker lookup maps upcoming booking times, host names and booking UIDs into its response. |
| 4.b | NOT_MET |  | `apps/web/modules/bookings/hooks/useYourSessions.ts:97` | The Booker sends an email-keyed lookup outside the Manage pack flow. |
| 4.c | NOT_MET |  | `packages/features/packs/services/PackLookupService.ts:53` | The lookup returns all usable purchases for the email and annotates event coverage without filtering by it. |
| 4.d | NOT_MET |  | `apps/web/modules/bookings/hooks/useYourSessions.ts:82` | The email lookup accepts saved proof from another flow, and booking-page props expose pack data separately through the booking reference. |
| 4.e | NOT_MET |  | `packages/lib/rateLimit.ts:36` | The shared limiter allows requests when UNKEY_ROOT_KEY is unset, and Manage lookup is limited only by IP. |
| 4.f | NOT_MET |  | `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:207` | Success and server-rendered booking props use a direct redemption query without the public Booker lookup's proof gate. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_six_models_queue_sonnet_5_5_calcom_cal_diy_0005_session_packs-rep2-20261224-121820/judge_runs/calcom-cal-diy-0005-session-packs-20261224-124621/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/packs/services/PackRedemptionService.ts:116","note":"The best-effort audit stores the actor email and both IDs but omits the proof method."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"packages/features/packs/services/PackRedemptionService.ts:52","note":"Single and recurring claims, including the recurring capacity check, use the same PackNotUsable message and HTTP 400 for the listed refusals."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/packs/services/PackRedemptionService.ts:52","note":"The claim accepts an email device token without a purchase-bound Manage pack code."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:219","note":"New claims require an explicit purchase and token, but a token from a prior booking flow can apply the pack without any of the qualifying proofs."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/bookings/hooks/useYourSessions.ts:82","note":"The Booker reloads saved email proof across booking flows, and the claim accepts it without same-flow verification."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:204","note":"Reschedule carryover repoints the redemption before the claim proof check."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"packages/features/packs/services/PackRedemptionService.ts:52","note":"The claim accepts email-token proof from guests without a signed-in verified account."}
      ],
      "summary": "Public booking routes accept pack redemption and require a reusable email proof token for fresh claims."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:160","note":"Single and recurring claims use the transaction client for a guarded active-balance update and roll back unless exactly one row changes."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/prisma/migrations/20261224130000_add_session_packs/migration.sql:58","note":"The database CHECK bounds sessionsUsed by sessionsTotal."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"packages/features/packs/repositories/PrismaPackPurchaseRepository.ts:161","note":"Single and recurring claims use guarded updates, host adjustments atomically guard the new total, and seated requests cannot take a session."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:165","note":"Single and recurring claims insert the live redemption in the booking transaction, reschedules move it in that transaction, seated claims are refused and post-commit work only audits and notifies."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/packs/repositories/PrismaPackRedemptionRepository.ts:51","note":"The booking transaction reads the purchase without a locking read or serializable isolation before the guarded update."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/service/RecurringBookingService.ts:113","note":"The round-robin first occurrence and every loop occurrence use the regular transactional claim, with an additional whole-series server capacity check."}
      ],
      "summary": "Pack spending is implemented for single and recurring bookings through a guarded update within the booking transaction."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/packs/services/PackService.ts:209","note":"Duplicate copies coverage rows without the authorization check used for create, update, booking and sales listing."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/packs/services/PackService.ts:263","note":"Sharing settings revoke access by seller and provide no view or removal action for individual pack–event links."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/packs/services/PackService.ts:265","note":"Consent is stored per host and seller and applies across the seller's packs and the host's event types."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/packs/services/PackRedemptionService.ts:93","note":"Booking-time checks accept seller-wide sharing without per-pack and per-event acceptance."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/packs/services/PackService.ts:253","note":"The picker includes consenting foreign owners, and create and update accept their event types."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/packs/services/PackService.ts:195","note":"Coverage updates replace event links without an actor, pack and event audit, and sharing changes also lack those records."}
      ],
      "summary": "Cross-host pack coverage can waive payment using seller-wide sharing permission."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/packs/services/PackLookupService.ts:45","note":"The Booker lookup maps upcoming booking times, host names and booking UIDs into its response."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/bookings/hooks/useYourSessions.ts:97","note":"The Booker sends an email-keyed lookup outside the Manage pack flow."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/packs/services/PackLookupService.ts:53","note":"The lookup returns all usable purchases for the email and annotates event coverage without filtering by it."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/bookings/hooks/useYourSessions.ts:82","note":"The email lookup accepts saved proof from another flow, and booking-page props expose pack data separately through the booking reference."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/lib/rateLimit.ts:36","note":"The shared limiter allows requests when UNKEY_ROOT_KEY is unset, and Manage lookup is limited only by IP."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:207","note":"Success and server-rendered booking props use a direct redemption query without the public Booker lookup's proof gate."}
      ],
      "summary": "The public email-keyed lookup returns cross-event pack data and upcoming booking details after device-token validation."
    }
  ]
}
```