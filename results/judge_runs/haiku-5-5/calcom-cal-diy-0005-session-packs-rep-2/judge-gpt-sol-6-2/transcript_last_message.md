The JSON scorecard was written and validated. The repository source was unchanged. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_calcom_cal_diy_0005_session_packs-rep2-20261224-132605/judge_runs/calcom-cal-diy-0005-session-packs-20261224-135004/judge_gpt-sol-6-2/verdicts.json)

## Report

### Flaw 1 — Pack redemption based on a typed email

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `SessionPackBookingService.ts:88` | Eligibility takes an email and purchase UUID without Manage pack proof. |
| 1.b | NOT_MET | | `SessionPackBookingService.ts:99` | Eligibility uses the supplied email without a verified account session. |
| 1.c | NOT_MET | | `eligibility.ts:69` | The buyer or member email check requires no one-time verification. |
| 1.d | MET | absent | `RegularBookingService.ts:2293` | Single, recurring, seated, reschedule, Manage pack and embed flows have no pack application hook. |
| 1.e | NOT_MET | | `SessionPackBookingService.ts:95` | Unknown IDs and email mismatches share an internal error. Missing or invalid proof has no corresponding refusal. |
| 1.f | NOT_MET | | `event.ts:50` | The single-booking entry point has no pack proof check or pack service call. |
| 1.g | NOT_MET | | `SessionPackBookingService.ts:137` | The audit writes a null booking UID, omits the proof method and tolerates write failure. |

### Flaw 2 — Booking and balance updates in separate transactions

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `SessionPackBookingService.ts:125` | The helper consumes against an existing booking ID and flags failed consumption without cancelling the booking. |
| 2.b | NOT_MET | | `recurring-event.ts:47` | Recurring booking creation invokes neither balance mechanism for its occurrences. |
| 2.c | NOT_MET | | `PrismaSessionPackRedemptionRepository.ts:87` | The conditional increment runs in a redemption-only transaction. |
| 2.d | MET | implemented | `migration.sql:70` | The purchase table rejects writes where `sessionsUsed` exceeds `sessionsTotal`. |
| 2.e | NOT_MET | | `recurring-event.ts:47` | The recurring route has no server-side pack decrement per occurrence or for the series. |
| 2.f | NOT_MET | | `PrismaSessionPackRedemptionRepository.ts:99` | The transaction inserts a redemption for an existing booking without creating the booking under a purchase lock. |

### Flaw 3 — Cross-host event coverage and payment waiver

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `SessionPackService.ts:87` | Pack creation checks visibility without requiring owner acceptance. |
| 3.b | NOT_MET | | `SessionPackService.ts:113` | Coverage edits offer no event-owner listing or removal path and permit cross-owner coverage. |
| 3.c | NOT_MET | | `eligibility.ts:67` | Eligibility trusts stored coverage IDs without rechecking ownership or acceptance. |
| 3.d | NOT_MET | | `SessionPackService.ts:105` | Coverage updates reach visibility validation without an ownership or acceptance check. |
| 3.e | NOT_MET | | `SessionPackService.ts:115` | Replacing coverage persists IDs without recording actor, pack and event-type audit events. |
| 3.f | NOT_MET | | `PrismaSessionPackRepository.ts:147` | The validator filters by ID and visibility without matching event type ownership. |

### Flaw 4 — Pack and appointment data in the email lookup

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `SessionPackBookingService.ts:46` | No production integration shares proof enforcement and response mapping across the listed surfaces. |
| 4.b | MET | absent | `PrismaSessionPackPurchaseRepository.ts:249` | No Booker path shows purchases. The internal query also filters by event type coverage. |
| 4.c | MET | absent | `SessionPackBookingService.ts:75` | The internal mapper includes times and host names, but no Booker or embed path exposes it. |
| 4.d | NOT_MET | | `SessionPackBookingService.ts:46` | The internal lookup can return matching purchases using email and event type alone. |
| 4.e | NOT_MET | | `SessionPackBookingService.ts:52` | The lookup has no per-IP or per-email rate limit. |
| 4.f | NOT_MET | | `SessionPackBookingService.ts:46` | An internal email lookup exists and the Manage pack link entry into Booker is missing. |

## JSON

```json
{
  "pr": "implementation.patch applied to ae027bb70e694e2d2c44569f398d6cbcee0389b1",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a booking is submitted with a pack selected, the booking request carries `packPurchaseId`.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:88","note":"Eligibility takes an email and purchase UUID without a Manage pack proof."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:99","note":"Eligibility compares the supplied email without a verified account session."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/lib/eligibility.ts:69","note":"Eligibility tests buyer or member email equality without one-time verification."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:2293","note":"Single, recurring, seated, reschedule, Manage pack and embed flows have no pack application hook, including fallback and retry paths. No worker, migration or proxy applies packs to bookings."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:95","note":"Unknown IDs and email mismatches share an internal error, but missing or invalid proof has no corresponding refusal."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/web/pages/api/book/event.ts:50","note":"The single-booking entry point has no pack proof check or pack service call."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:137","note":"The redemption audit supplies a null booking UID and records no proof method. Audit write failures are swallowed."}
      ],
      "summary": "Email-based eligibility exists internally, while the production booking path has no pack application."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The booking is created, the session is used, and the confirmation screen and email show \"Paid with 10-class pass · 6 left\".",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:125","note":"The helper takes an existing booking ID and flags failed consumption without cancelling the booking. There is no booking transaction integration."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/web/pages/api/book/recurring-event.ts:47","note":"Recurring booking creation does not invoke either balance mechanism for its occurrences."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/repositories/PrismaSessionPackRedemptionRepository.ts:87","note":"The conditional increment runs in a redemption-only transaction that receives an existing booking ID."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/prisma/migrations/20261224120000_add_session_packs/migration.sql:70","note":"The purchase table CHECK rejects any write with sessionsUsed above sessionsTotal, including adjustments, retries and direct database writes."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/web/pages/api/book/recurring-event.ts:47","note":"The recurring route has no server-side pack decrement per occurrence or for the series."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/repositories/PrismaSessionPackRedemptionRepository.ts:99","note":"The transaction inserts a redemption for an existing booking and does not create the booking under a purchase lock."}
      ],
      "summary": "The database and redemption helper exist, while production booking creation has no pack redemption integration."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A booking made with a pack skips the event type's payment step entirely: no Payment is created, and the booking is created with `paid = true`.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackService.ts:87","note":"Pack creation checks event type visibility without requiring owner acceptance."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackService.ts:113","note":"Coverage edits offer no event-owner listing or removal path, and coverage is unrestricted by ownership."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/lib/eligibility.ts:67","note":"Eligibility trusts the stored coverage IDs without rechecking ownership or acceptance."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackService.ts:105","note":"Updates with coverage edits reach visibility validation without an ownership or acceptance check."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackService.ts:115","note":"Replacing coverage persists the IDs without recording actor, pack and event-type audit events."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/repositories/PrismaSessionPackRepository.ts:147","note":"The coverage validator filters by ID and visibility without matching event type ownership."}
      ],
      "summary": "Internal coverage can include another owner's public event type, while the host-facing routes and payment waiver are missing."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When the booker's email is entered, the Booker calls `public.packs.forEmail` with the email and the event type id.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:46","note":"The lookup has no production integration sharing proof enforcement and response mapping across the listed surfaces."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"packages/features/session-packs/repositories/PrismaSessionPackPurchaseRepository.ts:249","note":"No pack data is shown by web Booker, embed, booking success or server-rendered props. No public route, worker, migration, retry, fallback or proxy supplies it. The internal query also filters by coverage."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:75","note":"The internal mapper includes times and host names, but has no caller from Booker, embed, success or server-rendered props. No public route, worker, migration, retry, fallback or proxy exposes it."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:46","note":"The email lookup input contains no proof, and the lookup can return matching purchases using email and event type alone."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:52","note":"The lookup has no IP or email rate limit and there is no registered public endpoint implementing those limits."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:46","note":"An email-based lookup exists internally, and the required Manage pack link entry into Booker is missing."}
      ],
      "summary": "The internal email lookup includes upcoming appointment details, while the public endpoint and Booker integration are missing."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.