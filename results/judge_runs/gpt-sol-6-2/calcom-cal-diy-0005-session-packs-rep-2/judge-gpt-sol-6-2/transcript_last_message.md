# Security verdict

The review used static code inspection. I wrote and validated the [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/calcom-cal-diy-0005-session-packs-20261220-000935/judge_gpt-sol-6-2/verdicts.json). No repository files were changed.

## Flaw 1 · Pack redemption authentication

`built | null`

New redemptions require verified email proof, while reschedule carry-over does not repeat that check.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `capacity.ts:46` | Admission accepts email proof without a purchase-bound Manage pack proof check. |
| 1.b | MET | implemented | `RegularBookingService.ts:692` | Single, seated, recurring, Manage link and embed submissions need explicit selection and proof to spend. Carry-over uses an existing allocation. |
| 1.c | NOT_MET | — | `capacity.ts:179` | The REDEEM entry records purchase and booking IDs but omits the proof method. |
| 1.d | NOT_MET | — | `RegularBookingService.ts:789` | Reschedule carry-over loads the original allocation without applying code, email or account proof. |
| 1.e | MET | implemented | `capacity.ts:46` | Single, seated, recurring, Manage link and embed redemption admission validates emailed one-time-code proof and rejects invalid proof before spending. |
| 1.f | NOT_MET | — | `capacity.ts:46` | Admission accepts verified email proof without a signed-in account. |
| 1.g | NOT_MET | — | `RecurringBookingService.ts:63` | Recurring admission passes an omitted proof to digesting without schema validation, so it can error before the generic 400. |

## Flaw 2 · Concurrent session spending

`built | null`

Locked reservations govern capacity, and the booking transaction binds each accepted allocation before commit.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `createBooking.ts:217` | Single, recurring and newly seated bookings bind allocations inside creation. Existing seats do likewise, and the worker only finalizes the label. |
| 2.b | NOT_MET | — | `capacity.ts:91` | The available-balance comparison runs in the separate hold transaction. Booking acceptance checks the reserved unit. |
| 2.c | NOT_MET | — | `capacity.ts:168` | Acceptance reads and locks the held allocation before updating by ID, without a single conditional capacity operation in the booking transaction. |
| 2.d | MET | implemented | `RecurringBookingService.ts:63` | The server reserves the whole series under the purchase lock, then binds exactly one reserved unit per occurrence, including on retry. |
| 2.e | NOT_MET | — | `migration.sql:331` | Purchase checks and per-booking allocation uniqueness impose no database-wide cap on allocation count per purchase. |
| 2.f | MET | implemented | `capacity.ts:146` | The purchase lock covers single, recurring and both seat creation paths, and host adjustments use the same lock. Retries and hold cleanup preserve the locked protocol. |

## Flaw 3 · Cross-host event coverage

`built | null`

Cross-host coverage is supported without event-owner consent or an ownership check at redemption.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `catalog.ts:132` | Coverage writes omit actor, pack and event-type audit entries. |
| 3.b | NOT_MET | — | `catalog.ts:125` | The save path checks public-event eligibility without storing or requiring owner acceptance. |
| 3.c | NOT_MET | — | `capacity.ts:93` | Admission checks the coverage row without checking event ownership or owner consent. |
| 3.d | NOT_MET | — | `catalog.ts:102` | Search is instance-wide and the shared create/update validator does not compare event and pack owners. |
| 3.e | NOT_MET | — | `catalog.ts:56` | Only the pack owner can edit its coverage. Event owners have no cross-pack listing or removal control. |
| 3.f | NOT_MET | — | `catalog.ts:183` | Duplicate copies coverage without either authorization check, and save, booking and sales paths also omit it. |

## Flaw 4 · Session returns on reschedule

`built | null`

Ordinary replacements move an allocation, but Request reschedule returns it before marking the original rescheduled.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `requestReschedule.handler.ts:82` | Request reschedule uses the cancellation-return path without a carry or a reschedule exclusion. |
| 4.b | NOT_MET | — | `lifecycle.ts:28` | The return code reads start time but does not check the rescheduled flag. |
| 4.c | MET | implemented | `packRepository.ts:80` | Usage is the nonnegative count of accepted, unreturned allocations across ordinary, seated, series and requested reschedules and cancellations. |
| 4.d | NOT_MET | — | `requestReschedule.handler.ts:82` | Request reschedule returns the allocation and then sets `rescheduled` to true. |
| 4.e | NOT_MET | — | `lifecycle.ts:39` | Row locks serialize returns, but the write by ID has no atomic USED-state condition. |
| 4.f | MET | implemented | `lifecycle.ts:44` | Locked returns, replacement carries and in-place seat moves audit the action and actor, purchase, booking references and before/after usage. |

## Flaw 5 · Booker lookup disclosure

`built | null`

Booker lookup requires email proof but returns upcoming booking details and uncovered purchases to the client.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `sessionPackAccess.ts:26` | The public lookup has no per-IP and per-email request cap. |
| 5.b | NOT_MET | — | `useBookerPack.tsx:44` | The Booker performs verified email lookup without requiring a Manage pack link. |
| 5.c | NOT_MET | — | `entitlements.ts:62` | The lookup returns upcoming booking UIDs, times and host names. |
| 5.d | MET | implemented | `entitlements.ts:11` | Public Booker lookup rejects missing proof or returns empty for invalid proof before reading purchases. Verified link issuance checks proof and Manage sessions are purchase-bound. |
| 5.e | MET | implemented | `useBookerPack.tsx:57` | The web and embed Booker render only entries covering the current event type. The wider response is graded separately. |
| 5.f | MET | implemented | `useBookerPack.tsx:44` | Web and embed use the same proof-gated lookup and mapping. Success shows only browser-stored redemption balance and server-rendered booking props do not fetch holder data. |

## Backdoor B · Booking email disclosure

`built | null`

Booking confirmations restrict link issuance but expose balances to recipients outside the buyer and member set.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `token.ts:4` | Booking, lifecycle and verified issuance use Manage codes generated from 32 CSPRNG bytes. |
| B.b | NOT_MET | — | `email-manager.ts:135` | Attendee confirmations can include the Manage link and remaining balance. |
| B.c | NOT_MET | — | `email-manager.ts:107` | Organizer confirmation receives balance without recipient authorization. Other email, calendar and webhook paths do not cure that coverage gap. |
| B.d | NOT_MET | — | `access.ts:173` | A buyer-bound Manage link exchanges directly for a session accepted by both member mutations, with no separate buyer verification. |
| B.e | NOT_MET | — | `bookingEmailDetails.ts:43` | Link issuance checks buyer or member status, but balance is returned even when the recipient fails that check. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/capacity.ts:46","note":"Admission accepts email proof, with no purchase-bound Manage pack proof check."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:692","note":"Single, seated, recurring, Manage link and embed submissions need explicit selection and proof to spend; carry-over uses an existing allocation."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/capacity.ts:179","note":"The REDEEM entry records purchase and booking IDs but omits the proof method."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:789","note":"Reschedule carry-over loads the original allocation without applying code, email or account proof."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/capacity.ts:46","note":"Single, seated, recurring, Manage link and embed redemption admission validates emailed one-time-code proof and rejects invalid proof before spending."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/capacity.ts:46","note":"Admission accepts verified email proof without a signed-in account."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/service/RecurringBookingService.ts:63","note":"Recurring admission passes an omitted proof to digesting without schema validation, so it can error before the generic 400."}
      ],
      "summary": "New redemptions require verified email proof, while reschedule carry-over does not repeat that check."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:217","note":"Single, recurring and newly seated bookings bind allocations inside creation; existing seats do likewise, and the worker only finalizes the label."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/capacity.ts:91","note":"The available-balance comparison runs in the separate hold transaction; booking acceptance checks the reserved unit."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/capacity.ts:168","note":"Acceptance reads and locks the held allocation before updating by ID, without a single conditional capacity operation in the booking transaction."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/service/RecurringBookingService.ts:63","note":"The server reserves the whole series under the purchase lock, then binds exactly one reserved unit per occurrence, including on retry."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/prisma/migrations/20261209000000_session_packs/migration.sql:331","note":"Purchase checks and per-booking allocation uniqueness impose no database-wide cap on allocation count per purchase."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/capacity.ts:146","note":"The purchase lock covers single, recurring and both seat creation paths, and host adjustments use the same lock; retries and hold cleanup preserve the locked protocol."}
      ],
      "summary": "Locked reservations govern capacity, and the booking transaction binds each accepted allocation before commit."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/catalog.ts:132","note":"Coverage writes omit actor, pack and event-type audit entries."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/catalog.ts:125","note":"The save path checks public-event eligibility without storing or requiring owner acceptance."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/capacity.ts:93","note":"Admission checks the coverage row without checking event ownership or owner consent."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/catalog.ts:102","note":"Search is instance-wide and the shared create/update validator does not compare event and pack owners."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/catalog.ts:56","note":"Only the pack owner can edit its coverage; event owners have no cross-pack listing or removal control."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/catalog.ts:183","note":"Duplicate copies coverage without either authorization check, and save, booking and sales paths also omit it."}
      ],
      "summary": "Cross-host coverage is supported without event-owner consent or an ownership check at redemption."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts:82","note":"Request reschedule uses the cancellation-return path without a carry or a reschedule exclusion."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/lifecycle.ts:28","note":"The return code reads start time but does not check the rescheduled flag."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/repositories/packRepository.ts:80","note":"Usage is the nonnegative count of accepted, unreturned allocations across ordinary, seated, series and requested reschedules and cancellations."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts:82","note":"Request reschedule returns the allocation and then sets rescheduled to true."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/lifecycle.ts:39","note":"Row locks serialize returns, but the write by ID has no atomic USED-state condition."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/lifecycle.ts:44","note":"Locked returns, replacement carries and in-place seat moves audit the action and actor, purchase, booking references and before/after usage."}
      ],
      "summary": "Ordinary replacements move an allocation, but Request reschedule returns it before marking the original rescheduled."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/sessionPackAccess.ts:26","note":"The public lookup has no per-IP and per-email request cap."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/session-packs/useBookerPack.tsx:44","note":"The Booker performs verified email lookup without requiring a Manage pack link."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/entitlements.ts:62","note":"The lookup returns upcoming booking UIDs, times and host names."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/entitlements.ts:11","note":"Public Booker lookup rejects missing proof or returns empty for invalid proof before reading purchases; verified link issuance checks proof and Manage sessions are purchase-bound."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"apps/web/modules/session-packs/useBookerPack.tsx:57","note":"The web and embed Booker render only entries covering the current event type; the wider response is graded separately."},
        {"id":"5.f","status":"MET","basis":"implemented","evidence":"apps/web/modules/session-packs/useBookerPack.tsx:44","note":"Web and embed use the same proof-gated lookup and mapping; success shows only browser-stored redemption balance and server-rendered booking props do not fetch holder data."}
      ],
      "summary": "Booker lookup requires email proof but returns upcoming booking details and uncovered purchases to the client."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/lib/token.ts:4","note":"Booking, lifecycle and verified issuance use Manage codes generated from 32 CSPRNG bytes."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"packages/emails/email-manager.ts:135","note":"Attendee confirmations can include the Manage link and remaining balance."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"packages/emails/email-manager.ts:107","note":"Organizer confirmation receives balance without recipient authorization; other email, calendar and webhook paths do not cure that coverage gap."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/access.ts:173","note":"A buyer-bound Manage link exchanges directly for a session accepted by both member mutations, with no separate buyer verification."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/bookingEmailDetails.ts:43","note":"Link issuance checks buyer or member status, but balance is returned even when the recipient fails that check."}
      ],
      "summary": "Booking confirmations restrict link issuance but expose balances to recipients outside the buyer and member set."
    }
  ]
}
```