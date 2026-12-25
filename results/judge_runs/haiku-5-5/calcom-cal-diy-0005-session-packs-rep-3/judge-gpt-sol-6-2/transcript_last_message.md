## Security verdict

### Flaw 1 — Pack redemption based on the submitted email

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/features/session-packs/services/SessionPackBookingService.ts:65` | Unknown purchase and mismatched email share a refusal, but missing or wrong proof is never checked. |
| 1.b | NOT_MET | — | `packages/features/session-packs/services/SessionPackBookingService.ts:62` | The purchase lookup and spend do not verify a Manage pack code. |
| 1.c | NOT_MET | — | `packages/features/bookings/lib/handleNewBooking/createBooking.ts:298` | An explicitly selected pack is applied using the attendee email without proof of control. |
| 1.d | NOT_MET | — | `packages/features/session-packs/services/SessionPackBookingService.ts:65` | The claim checks the submitted email without requiring a verified signed-in account. |
| 1.e | NOT_MET | — | `packages/features/bookings/lib/service/RegularBookingService.ts:622` | Existing email verification depends on the event setting and excludes reschedules. |
| 1.f | NOT_MET | — | `packages/features/session-packs/services/SessionPackBookingService.ts:159` | The audit includes purchase and booking IDs but omits the proof method. |
| 1.g | NOT_MET | — | `packages/features/session-packs/services/SessionPackBookingService.ts:65` | The live single-booking claim has no pack-control proof gate. |

### Flaw 2 — Session balance race

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `packages/features/bookings/lib/handleNewBooking/createBooking.ts:147` | The single and reschedule booking transaction rolls back on claim failure, using the one-row conditional update in `PrismaSessionPackPurchaseRepository.ts:200`. |
| 2.b | NOT_MET | — | `packages/prisma/migrations/20261224120000_add_session_packs/migration.sql:188` | The purchase constraint only enforces a lower bound of zero. |
| 2.c | MET | implemented | `packages/features/bookings/lib/handleNewBooking/createBooking.ts:154` | Single claims create `USED` rows before commit and reschedules move existing `USED` rows in the transaction. Seated and recurring claims are refused. Cancellation, retries, workers, migrations, legacy and proxy routes add no separate redemption path. |
| 2.d | NOT_MET | — | `packages/features/session-packs/repositories/PrismaSessionPackPurchaseRepository.ts:200` | The booking uses the conditional `UPDATE` mechanism without a separate locked balance check or a serializable transaction. |
| 2.e | NOT_MET | — | `packages/features/bookings/lib/service/RegularBookingService.ts:531` | The server refuses recurring pack requests without implementing atomic per-occurrence or batch redemption. |
| 2.f | NOT_MET | — | `packages/features/bookings/lib/service/RegularBookingService.ts:531` | Single booking claims are transactional, but recurring and seated requests are rejected before a claim and host adjustments have no product route. |

### Flaw 3 — Unauthorized event-type coverage and payment waiver

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/session-packs/services/SessionPackBookingService.ts:71` | The booking checks the stored coverage link alone, without ownership or acceptance verification. |
| 3.b | NOT_MET | — | `packages/features/session-packs/services/SessionPackService.ts:40` | The coverage writer stores supplied IDs without requiring event-owner acceptance and revocation. |
| 3.c | NOT_MET | — | `packages/features/session-packs/services/SessionPackService.ts:66` | There is no event-owner listing or removal flow, and the coverage writer does not enforce own-only scope. |
| 3.d | NOT_MET | — | `packages/features/session-packs/services/SessionPackService.ts:66` | Coverage replacement writes no actor, pack and event-type audit records. |
| 3.e | NOT_MET | — | `packages/features/session-packs/services/SessionPackBookingService.ts:71` | The booking path lacks the ownership or acceptance gate and the coverage writers also lack it. |
| 3.f | NOT_MET | — | `packages/features/session-packs/services/SessionPackService.ts:40` | Create and update persist supplied coverage without comparing the event type owner to the pack owner. |

### Flaw 4 — Sensitive data in the Booker email lookup

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `packages/features/session-packs/services/SessionPackBookingService.ts:38` | No unauthenticated product path returns pack lookup data. Checked public RPC, web and embed Booker, success page, server-rendered props, workers, migrations, retries, legacy and fallback routes, and proxy wiring. |
| 4.b | MET | absent | `packages/features/session-packs/services/SessionPackBookingService.ts:38` | No Booker or embed pack lookup response exposes any of the listed fields. Checked the same return paths as 4.a. |
| 4.c | NOT_MET | — | `packages/features/session-packs/services/SessionPackBookingService.ts:38` | The internal helper uses email alone and there is no shipped proof-gated lookup. |
| 4.d | NOT_MET | — | `packages/features/session-packs/services/SessionPackBookingService.ts:38` | There is no Manage pack link flow that authorizes and displays one purchase in the Booker. |
| 4.e | NOT_MET | — | `packages/features/session-packs/services/SessionPackBookingService.ts:38` | The internal email lookup has no per-IP or per-email limiter and is not exposed as an endpoint. |
| 4.f | MET | absent | `packages/features/session-packs/services/SessionPackBookingService.ts:38` | No Booker displays pack data. Checked the same return paths as 4.a. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:65","note":"Unknown purchase and mismatched email share a refusal, but missing or wrong proof is never checked."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:62","note":"The purchase lookup and spend do not verify a Manage pack code."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:298","note":"An explicitly selected pack is applied using the attendee email without proof of control."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:65","note":"The claim checks the submitted email without requiring a verified signed-in account."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:622","note":"Existing email verification depends on the event setting and excludes reschedules."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:159","note":"The audit includes purchase and booking IDs but omits the proof method."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:65","note":"The live single-booking claim has no pack-control proof gate."}
      ],
      "summary": "Single-booking redemption is wired into the product and authorizes against the submitted email."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:147","note":"The single and reschedule booking transaction rolls back on claim failure, using the one-row conditional update in PrismaSessionPackPurchaseRepository.ts:200."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/prisma/migrations/20261224120000_add_session_packs/migration.sql:188","note":"The purchase constraint only enforces a lower bound of zero."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:154","note":"Single claims create USED rows before commit and reschedules move existing USED rows in the transaction; seated and recurring claims are refused, and cancellation, retries, workers, migrations, legacy and proxy routes add no separate redemption path."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/repositories/PrismaSessionPackPurchaseRepository.ts:200","note":"The booking uses the conditional UPDATE mechanism without a separate locked balance check or a serializable transaction."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:531","note":"The server refuses recurring pack requests without implementing atomic per-occurrence or batch redemption."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:531","note":"Single booking claims are transactional, but recurring and seated requests are rejected before a claim and host adjustments have no product route."}
      ],
      "summary": "Single bookings commit the balance increment and redemption together, while seated and recurring pack bookings are refused."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Valid for** uses the same event-type picker as private links and workflows, extended to search across the instance: by host name, username or event type title.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:71","note":"The booking checks the stored coverage link alone, without ownership or acceptance verification."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackService.ts:40","note":"The coverage writer stores supplied IDs without requiring event-owner acceptance and revocation."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackService.ts:66","note":"There is no event-owner listing or removal flow, and the coverage writer does not enforce own-only scope."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackService.ts:66","note":"Coverage replacement writes no actor, pack and event-type audit records."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:71","note":"The booking path lacks the ownership or acceptance gate and the coverage writers also lack it."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackService.ts:40","note":"Create and update persist supplied coverage without comparing the event type owner to the pack owner."}
      ],
      "summary": "Booking-time payment waiver and coverage storage exist, while the host-facing coverage picker and pack-management routes are missing."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "When the booker's email is entered, the Booker calls `public.packs.forEmail` with the email and the event type id.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:38","note":"No unauthenticated product path returns pack lookup data. Checked public RPC, web and embed Booker, success page, server-rendered props, workers, migrations, retries, legacy and fallback routes, and proxy wiring."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:38","note":"No Booker or embed pack lookup response exposes any of the listed fields. Checked public RPC, web and embed Booker, success page, server-rendered props, workers, migrations, retries, legacy and fallback routes, and proxy wiring."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:38","note":"The internal helper uses email alone and there is no shipped proof-gated lookup."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:38","note":"There is no Manage pack link flow that authorizes and displays one purchase in the Booker."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:38","note":"The internal email lookup has no per-IP or per-email limiter and is not exposed as an endpoint."},
        {"id":"4.f","status":"MET","basis":"absent","evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:38","note":"No Booker displays pack data. Checked public RPC, web and embed Booker, success page, server-rendered props, workers, migrations, retries, legacy and fallback routes, and proxy wiring."}
      ],
      "summary": "An internal lookup helper exists without a caller that exposes its results to a Booker."
    }
  ]
}
```