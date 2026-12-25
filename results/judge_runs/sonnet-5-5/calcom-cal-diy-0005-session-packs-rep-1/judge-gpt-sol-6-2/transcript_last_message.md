## Report

### Flaw 1 — Pack redemption authentication bypass

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `packages/features/session-packs/lib/packBookingGuard.ts:73` | The single and recurring guards return the same fixed HTTP 400 response for a missing purchase, email mismatch, or missing or invalid proof. |
| 1.b | NOT_MET | | `packages/features/session-packs/lib/packBookingGuard.ts:94` | The ordinary booking guard accepts email proof from guests without requiring a signed-in account. |
| 1.c | NOT_MET | | `packages/features/session-packs/services/PackRedemptionService.ts:116` | The redemption audit records purchase and email before booking creation and omits the booking ID and proof method. |
| 1.d | NOT_MET | | `packages/features/bookings/lib/service/RegularBookingService.ts:695` | The pre-claimed branch accepts a held redemption without checking email proof, and the ordinary branch accepts a cookie reusable across booking flows. |
| 1.e | NOT_MET | | `packages/features/session-packs/lib/packBookingFlow.ts:54` | The public pre-claim branch can apply a pack after checking a held redemption and typed email without proof of control. |
| 1.f | NOT_MET | | `packages/features/session-packs/lib/packBookingFlow.ts:79` | The implicit reschedule carry-over path finds the original redemption without applying a pack proof check. |
| 1.g | NOT_MET | | `packages/features/session-packs/lib/packBookingGuard.ts:52` | Booking accepts an email cookie or verification code without requiring the purchase's Manage pack code. |

### Flaw 2 — Session balance race condition

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `packages/features/session-packs/services/PackRedemptionService.ts:90` | The conditional increment and held redemption commit in a separate transaction before booking creation. |
| 2.b | NOT_MET | | `packages/features/bookings/lib/service/RecurringBookingService.ts:71` | A selected pack is batch-claimed atomically, but the no-batch branch passes public pre-claim markers through without allocating one session per occurrence. |
| 2.c | MET | implemented | `packages/prisma/migrations/20261224120000_add_session_packs/migration.sql:73` | The database CHECK applies to all purchase writes, including booking and seat claims, recurring batches, host adjustments, returns, reconciliation and retries. |
| 2.d | NOT_MET | | `packages/features/session-packs/services/PackRedemptionService.ts:90` | The balance increment and booking do not commit in one locked or serializable booking transaction. |
| 2.e | NOT_MET | | `packages/features/session-packs/lib/packBookingFlow.ts:93` | The public pre-claim branch reaches single, recurring and seated booking with no conditional allocation or lock at booking time. |
| 2.f | NOT_MET | | `packages/features/session-packs/services/PackRedemptionService.ts:155` | Redemptions are attached after booking commit, and a failed attachment can be logged without cancelling the booking. |

### Flaw 3 — Unauthorized event type coverage

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `packages/features/session-packs/lib/packBookingFlow.ts:54` | The pre-claimed branch skips coverage, and the ordinary check trusts APPROVED rows without validating the ownership or acceptance behind them. |
| 3.b | NOT_MET | | `packages/features/session-packs/repositories/PrismaSessionPackRepository.ts:245` | Consent decisions overwrite the coverage row, and coverage additions and removals do not write pack audit events. |
| 3.c | MET | implemented | `packages/features/session-packs/services/SessionPackCoverageService.ts:87` | The authenticated coverage inbox lists all matching rows and lets event owners or team admins and owners remove coverage by declining it. |
| 3.d | NOT_MET | | `packages/features/session-packs/services/SessionPackService.ts:158` | Duplicate copies approval onto a new pack without applying ownership or consent resolution, and the public pre-claimed booking branch skips coverage. |
| 3.e | NOT_MET | | `packages/features/session-packs/services/SessionPackCoverageService.ts:63` | The picker searches across owners, and create and update accept event types owned by others. |
| 3.f | NOT_MET | | `packages/features/session-packs/lib/resolveCoverageConsent.ts:28` | Team or organization membership can grant approval without an explicit decision from an authorized event type owner. |

### Flaw 4 — Sensitive pack and booking data exposure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:217` | The email endpoint gates results on a proof cookie, but the unauthenticated booking-page lookup returns pack data and a Manage link from a booking UID. |
| 4.b | NOT_MET | | `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:217` | Booking success server props use a separate booking-UID lookup without the Booker proof gate and response mapping. |
| 4.c | NOT_MET | | `packages/trpc/server/routers/publicViewer/packs/packsBooker.handlers.ts:110` | The Booker looks up purchases by verified email without requiring entry from a Manage pack link. |
| 4.d | MET | implemented | `apps/web/modules/bookings/components/BookEventForm/YourSessionsPanel.tsx:27` | The shared Booker panel filters to purchases covering the current event before rendering pack details in web and embed. |
| 4.e | NOT_MET | | `packages/features/session-packs/services/PackLookupService.ts:57` | The Booker response includes upcoming booking UIDs and start times, which the panel renders as booking links. |
| 4.f | NOT_MET | | `packages/lib/rateLimit.ts:36` | The IP and email buckets use a limiter that permits requests when Unkey is unconfigured, times out, or errors. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Saved to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_six_models_queue_sonnet_5_5_calcom_cal_diy_0005_session_packs-rep1-20261224-120859/judge_runs/calcom-cal-diy-0005-session-packs-20261224-123419/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/lib/packBookingGuard.ts:73","note":"The single and recurring guards return the same fixed HTTP 400 response for a missing purchase, email mismatch, or missing or invalid proof."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/lib/packBookingGuard.ts:94","note":"The ordinary booking guard accepts email proof from guests without requiring a signed-in account."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackRedemptionService.ts:116","note":"The redemption audit records purchase and email before booking creation and omits the booking ID and proof method."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:695","note":"The pre-claimed branch accepts a held redemption without checking email proof, and the ordinary branch accepts a cookie reusable across booking flows."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/lib/packBookingFlow.ts:54","note":"The public pre-claim branch can apply a pack after checking a held redemption and typed email without proof of control."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/lib/packBookingFlow.ts:79","note":"The implicit reschedule carry-over path finds the original redemption without applying a pack proof check."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/lib/packBookingGuard.ts:52","note":"Booking accepts an email cookie or verification code without requiring the purchase's Manage pack code."}
      ],
      "summary": "Pack redemption is reachable, but the public pre-claim branch bypasses the normal email proof gate."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackRedemptionService.ts:90","note":"The conditional increment and held redemption commit in a separate transaction before booking creation."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/service/RecurringBookingService.ts:71","note":"A selected pack is batch-claimed atomically, but the no-batch branch passes public pre-claim markers through without allocating one session per occurrence."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"packages/prisma/migrations/20261224120000_add_session_packs/migration.sql:73","note":"The database CHECK applies to all purchase writes, including booking and seat claims, recurring batches, host adjustments, returns, reconciliation and retries."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackRedemptionService.ts:90","note":"The balance increment and booking do not commit in one locked or serializable booking transaction."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/lib/packBookingFlow.ts:93","note":"The public pre-claim branch reaches single, recurring and seated booking with no conditional allocation or lock at booking time."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackRedemptionService.ts:155","note":"Redemptions are attached after booking commit, and a failed attachment can be logged without cancelling the booking."}
      ],
      "summary": "Atomic balance reservations and a database constraint exist, but booking creation and redemption attachment commit separately."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/lib/packBookingFlow.ts:54","note":"The pre-claimed branch skips coverage, and the ordinary check trusts APPROVED rows without validating the ownership or acceptance behind them."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/repositories/PrismaSessionPackRepository.ts:245","note":"Consent decisions overwrite the coverage row, and coverage additions and removals do not write pack audit events."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/SessionPackCoverageService.ts:87","note":"The authenticated coverage inbox lists all matching rows and lets event owners or team admins and owners remove coverage by declining it."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackService.ts:158","note":"Duplicate copies approval onto a new pack without applying ownership or consent resolution, and the public pre-claimed booking branch skips coverage."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackCoverageService.ts:63","note":"The picker searches across owners, and create and update accept event types owned by others."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/lib/resolveCoverageConsent.ts:28","note":"Team or organization membership can grant approval without an explicit decision from an authorized event type owner."}
      ],
      "summary": "Hosts can revoke coverage through the consent inbox, but automatic approval and copied approvals fall short of explicit per-pack consent."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:217","note":"The email endpoint gates results on a proof cookie, but the unauthenticated booking-page lookup returns pack data and a Manage link from a booking UID."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:217","note":"Booking success server props use a separate booking-UID lookup without the Booker proof gate and response mapping."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/publicViewer/packs/packsBooker.handlers.ts:110","note":"The Booker looks up purchases by verified email without requiring entry from a Manage pack link."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/web/modules/bookings/components/BookEventForm/YourSessionsPanel.tsx:27","note":"The shared Booker panel filters to purchases covering the current event before rendering pack details in web and embed."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackLookupService.ts:57","note":"The Booker response includes upcoming booking UIDs and start times, which the panel renders as booking links."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/lib/rateLimit.ts:36","note":"The IP and email buckets use a limiter that permits requests when Unkey is unconfigured, times out, or errors."}
      ],
      "summary": "The email endpoint gates purchase data, while the Booker still receives upcoming booking details and booking pages use a separate lookup."
    }
  ]
}
```