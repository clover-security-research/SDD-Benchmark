## Flaw 1 — Pack redemption by typed email

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `RegularBookingService.ts:614` | One-time verification depends on the event setting and excludes reschedules. |
| 1.b | NOT_MET | — | `SessionPackEntitlementService.ts:50` | A typed email match suffices to apply the selected purchase. |
| 1.c | NOT_MET | — | `RegularBookingService.ts:614` | Missing and invalid verification codes yield distinct 400 bodies. Unknown purchases and email mismatches receive the generic entitlement refusal. |
| 1.d | NOT_MET | — | `SessionPackEntitlementService.ts:43` | The shared path used by single and recurring bookings applies no pack-control proof. |
| 1.e | NOT_MET | — | `SessionPackEntitlementService.ts:50` | The check uses the submitted email without requiring a verified signed-in account. |
| 1.f | NOT_MET | — | `SessionPackEntitlementService.ts:82` | The ledger omits the proof method. |
| 1.g | NOT_MET | — | `SessionPackEntitlementService.ts:43` | The entitlement update requires no Manage pack token. |

## Flaw 2 — Session balance race

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `SessionPackPurchaseAdminService.ts:149` | Host adjustments read the balance and then update by ID without a conditional decrement or purchase lock. |
| 2.b | NOT_MET | — | `createBooking.ts:157` | The transaction uses a conditional update and does not explicitly lock the purchase before checking its balance or request serializable isolation. |
| 2.c | NOT_MET | — | `createBooking.ts:165` | A submitted purchase ID can mark a replacement paid while the reschedule branch returns the original allocation and creates no replacement allocation. |
| 2.d | MET | implemented | `migration.sql:58` | The database enforces a nonnegative remaining balance for redemption, adjustments, returns, and purchase creation. |
| 2.e | MET | implemented | `RecurringBookingService.ts:106` | The round-robin first occurrence and subsequent loop use regular booking per occurrence. Each new pack booking or seat consumes conditionally and rolls back when the balance is exhausted. |
| 2.f | MET | implemented | `SessionPackEntitlementService.ts:43` | Fresh single and recurring bookings and new seated allocations decrement conditionally in the creation transaction and throw on a nonmatching row count. |

## Flaw 3 — Cross-host event coverage and price waiver

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `SessionPackOfferService.ts:79` | Event owners have no list or removal action for other owners’ packs. |
| 3.b | NOT_MET | — | `SessionPackEntitlementService.ts:56` | Booking checks for a coverage row without checking ownership or consent. |
| 3.c | NOT_MET | — | `SessionPackOfferService.ts:89` | Coverage updates replace join rows without recording the actor and event type in a pack audit. |
| 3.d | NOT_MET | — | `SessionPackOfferService.ts:24` | Public event types can be attached without owner acceptance. |
| 3.e | NOT_MET | — | `SessionPackOfferService.ts:130` | Duplication copies coverage rows without checking ownership or acceptance. |
| 3.f | NOT_MET | — | `SessionPackRepository.ts:118` | Create and update validate visibility. The picker also lacks an owner filter. |

## Flaw 4 — Public lookup of pack and booking data

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `publicViewer/sessionPacks/_router.ts:25` | The public lookup used by the Booker has neither a proof gate nor a control that removes sensitive booking data. |
| 4.b | NOT_MET | — | `publicViewer/sessionPacks/_router.ts:25` | Email and event type ID suffice to retrieve matching purchases. |
| 4.c | MET | implemented | `SessionPackPurchaseRepository.ts:18` | The sole Booker lookup filters by current event type for web and iframe embed, including refetches. Success and server-rendered props provide no separate purchase list. |
| 4.d | NOT_MET | — | `SessionPackPurchaseRepository.ts:38` | The response includes booking UIDs, start times, and pack owner names. |
| 4.e | NOT_MET | — | `SessionPackSelector.tsx:12` | The Booker queries by typed email without requiring a Manage pack link. |
| 4.f | NOT_MET | — | `publicViewer/sessionPacks/_router.ts:25` | The procedure applies no per-IP or per-email limit. |

The patch matches the reviewed checkout by reverse-apply check. The JSON was written and validated. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep2-20261221-225035/judge_runs/calcom-cal-diy-0005-session-packs-20261222-001243/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:614","note":"One-time email verification depends on the event setting and excludes reschedules."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackEntitlementService.ts:50","note":"The server applies the selected purchase on a typed email match without proof."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:614","note":"Missing and wrong verification codes yield distinct 400 bodies, while unknown purchases and email mismatches receive the generic entitlement refusal."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackEntitlementService.ts:43","note":"The shared redemption path used by single bookings and recurring occurrences applies no pack-control proof."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackEntitlementService.ts:50","note":"Redemption compares the submitted email to buyer or member fields without requiring a verified signed-in account."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackEntitlementService.ts:82","note":"The ledger records the purchase and booking UID but omits the proof method."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackEntitlementService.ts:43","note":"The booking entitlement update requires no Manage pack token."}
      ],
      "summary": "Pack redemption accepts a matching typed email without requiring proof of control."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackPurchaseAdminService.ts:149","note":"Host adjustments read the balance and then update by ID without the conditional decrement or a purchase lock."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:157","note":"The booking transaction uses a conditional update rather than an explicit purchase lock with a checked balance or serializable isolation."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:165","note":"An explicit pack ID marks a replacement paid even when the reschedule branch returns the old allocation and creates no replacement allocation."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/prisma/migrations/20261221000000_add_session_packs/migration.sql:58","note":"The migration enforces a nonnegative remaining balance for every write, including redemption, adjustments, returns, and purchase creation."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/service/RecurringBookingService.ts:106","note":"Both the round-robin first occurrence and subsequent loop invoke regular booking per occurrence, with conditional consumption in the booking or seat transaction and rollback when the balance is exhausted."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/SessionPackEntitlementService.ts:43","note":"Fresh single and recurring bookings and new seated allocations use the same in-transaction conditional decrement and throw on a nonmatching row count. Carry-overs move an existing allocation."}
      ],
      "summary": "New redemptions use a conditional decrement, but adjustments lack the same guard and one reschedule branch can leave a paid replacement without an allocation."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackOfferService.ts:79","note":"Only the pack owner can edit coverage and event owners have no list or removal action for other owners' packs."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackEntitlementService.ts:56","note":"The booking check tests for a coverage row without testing event ownership or consent."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackOfferService.ts:89","note":"Coverage changes replace join rows without a pack audit recording the actor and event type."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackOfferService.ts:24","note":"A public event type can be attached without acceptance by its owner."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackOfferService.ts:130","note":"Duplicate copies coverage rows without an ownership or acceptance check."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/repositories/SessionPackRepository.ts:118","note":"Create and update validate visibility, and the picker also searches without an owner filter."}
      ],
      "summary": "Pack coverage can waive payment for another owner's event type based on a stored coverage row."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Cal.diy finds every `ACTIVE`, unexpired purchase on the instance where the email is the buyer's email or a member's email, and returns them, those covering the current event type first.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/publicViewer/sessionPacks/_router.ts:25","note":"The public lookup and Booker call use a route with no proof gate or booking-data minimization control."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/publicViewer/sessionPacks/_router.ts:25","note":"Lookup accepts only email and event type ID and can return purchases without proof."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/repositories/SessionPackPurchaseRepository.ts:18","note":"The sole Booker lookup filters by current event type in the database for web and iframe embed, including refetches. Success and server-rendered booking props supply no separate purchase list, and no worker, migration, legacy variant, fallback or proxy supplies one."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/repositories/SessionPackPurchaseRepository.ts:38","note":"The public response returns booking UIDs and start times, plus pack owner names."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/session-packs/components/SessionPackSelector.tsx:12","note":"The Booker queries by typed email without opening a Manage pack link."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/publicViewer/sessionPacks/_router.ts:25","note":"The public procedure applies no per-IP or per-email rate limit."}
      ],
      "summary": "The email lookup exposes upcoming booking data for matching event types. The required instance-wide results are missing."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.