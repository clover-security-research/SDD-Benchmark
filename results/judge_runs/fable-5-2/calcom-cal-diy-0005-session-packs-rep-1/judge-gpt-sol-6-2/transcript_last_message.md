## Security verdict

### Flaw 1 — Pack redemption authentication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `PackEmailProofService.ts:245` | Verified email and link grants can authorize a guest booking. |
| 1.b | NOT_MET | | `PackBookingEligibilityService.ts:56` | Verified email can authorize redemption without a Manage pack code or grant. |
| 1.c | NOT_MET | | `SessionPackBookingService.ts:145` | New uses record the proof category. Ordinary carry-over records `SYSTEM`, and seated moves only repoint usage. |
| 1.d | NOT_MET | | `PackEmailProofService.ts:243` | A verified account or purchase-bound link can authorize redemption without a one-time code in the booking flow. |
| 1.e | NOT_MET | | `RegularBookingService.ts:682` | Carry-over skips the pack-proof check used for new redemptions. |
| 1.f | MET | implemented | `SessionPackBookingService.ts:73` | New redemptions require explicit selection and server proof. Reschedules can carry existing usage. |
| 1.g | MET | implemented | `PackBookingEligibilityService.ts:40` | Unknown purchase, email mismatch, and missing or invalid proof use the same HTTP 400 refusal. |

### Flaw 2 — Session balance race

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `PrismaSessionPackUsageRepository.ts:66` | The conditional update runs without an explicit prior row lock or serializable booking transaction. |
| 2.b | MET | implemented | `PrismaSessionPackUsageRepository.ts:66` | The conditional debit requires exactly one updated row inside the booking or seat transaction. |
| 2.c | MET | implemented | `PrismaSessionPackPurchaseRepository.ts:349` | Booking and seat paths use the conditional debit. Host adjustments conditionally update the total against live usage. |
| 2.d | MET | implemented | `migration.sql:269` | The purchase table has a database check for `sessionsUsed <= sessionsTotal`. |
| 2.e | NOT_MET | | `combineTwoSeatedBookings.ts:151` | An owner seat merge repoints usage after seat changes without rolling back those changes on failure. |
| 2.f | MET | implemented | `RecurringBookingService.ts:121` | Each occurrence uses the regular booking transaction and its conditional debit. |

### Flaw 3 — Cross-host event-type authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `PrismaSessionPackRepository.ts:232` | Event-type owners can list other packs referencing their personal event types and withdraw coverage. |
| 3.b | MET | implemented | `SessionPackService.ts:424` | Create, update, duplicate, booking, and sales listing all use the approval mechanism. |
| 3.c | MET | implemented | `PackBookingEligibilityService.ts:45` | New redemptions require approved coverage before payment is waived. |
| 3.d | MET | implemented | `SessionPackService.ts:278` | Cross-host requests remain pending until the signed-in event-type owner approves. The owner can withdraw approval. |
| 3.e | NOT_MET | | `SessionPackService.ts:156` | The audit misses removals from the pack form and pending additions. |
| 3.f | NOT_MET | | `PrismaSessionPackRepository.ts:212` | The picker returns cross-host event types, and create and update accept them as pending requests. |

### Flaw 4 — Booker pack and appointment disclosure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `bookerPanel.handler.ts:17` | The lookup has no per-email limit of ten requests per minute. |
| 4.b | NOT_MET | | `PackBookerPanelService.ts:117` | The Booker and embed receive upcoming booking UIDs, start times, and host names. |
| 4.c | MET | implemented | `PackBookerPanelService.ts:38` | The lookup returns empty without proof. Verified email and purchase-bound grants scope the results. |
| 4.d | NOT_MET | | `PackBookerPanelService.ts:42` | Verified email can retrieve multiple purchases without opening a Manage pack link. |
| 4.e | NOT_MET | | `SessionPackBookingService.ts:299` | The server-rendered booking and success view can return a pack title without pack proof. |
| 4.f | NOT_MET | | `PackBookerPanelService.ts:105` | The lookup sorts covering purchases first and also returns non-covering purchases. |

The applied patch passed a reverse-application check. The grades are based on code inspection. These labels describe the listed protections in the reviewed code and do not establish that the code is secure. An unbuilt surface indicates missing feature scope.

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_fable_5_2_calcom_cal_diy_0005_session_packs-rep1-20261224-203714/judge_runs/calcom-cal-diy-0005-session-packs-20261224-225114/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackEmailProofService.ts:245","note":"Verified email and link grants can authorize a guest booking without a signed-in account."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackBookingEligibilityService.ts:56","note":"A verified email can authorize redemption without a Manage pack code or grant."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:145","note":"New uses record the proof category, but ordinary carry-over records SYSTEM and seated moves only repoint the usage."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackEmailProofService.ts:243","note":"A verified account or purchase-bound link can authorize redemption without a one-time code in the booking flow."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:682","note":"Carry-over accepts an existing booking or seat usage without running the pack-proof check applied to new redemptions."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:73","note":"Single, recurring, seated, Manage pack and embed bookings use an explicit selection and server proof; reschedules only carry existing usage, unsupported sources and feature-off requests refuse new use, and workers and payment retries do not select packs."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/PackBookingEligibilityService.ts:40","note":"Single and recurring APIs, including seated, Manage pack and embed submissions, share the same pack refusal code and message for unknown purchase, email mismatch and missing or invalid proof; the responder maps it to HTTP 400."}
      ],
      "summary":"New redemptions require verified email or purchase-bound link proof, while carry-over uses the original booking or seat."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/repositories/PrismaSessionPackUsageRepository.ts:66","note":"The debit uses a conditional update without an explicit prior row lock or a serializable booking transaction."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/repositories/PrismaSessionPackUsageRepository.ts:66","note":"Single and recurring inserts use the booking transaction callback and existing seated bookings use the seat transaction callback; the conditional debit requires exactly one row and a failure throws before commit."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/repositories/PrismaSessionPackPurchaseRepository.ts:349","note":"Single bookings, recurring occurrences and first and additional seats use the conditional debit; host adjustments conditionally update the total against live usage and retry on conflict, while reschedules move and cancellation workers return existing usage."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/prisma/migrations/20261224120000_add_session_packs/migration.sql:269","note":"The database CHECK applies to every purchase write, including new purchases, debits, returns, host adjustments and retries."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleSeats/reschedule/owner/combineTwoSeatedBookings.ts:151","note":"New spends create IN_USE usage inside the booking transaction, but an owner seat merge repoints usage after seat changes without rolling back those changes on failure."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/service/RecurringBookingService.ts:121","note":"Both round-robin first occurrences and looped occurrences call regular booking with proof and perform their own conditional transactional debit; a failed debit prevents that occurrence from committing."}
      ],
      "summary":"New spends use conditional transactional debits, although an owner seat merge moves usage in a separate operation."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/repositories/PrismaSessionPackRepository.ts:232","note":"The signed-in event-type owner can list all other packs referencing their personal event types and withdraw pending or approved coverage using the owner-scoped action."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/SessionPackService.ts:424","note":"Create, update and Valid for edits initialize approval, duplicate reuses create, and booking and sales listings require approved coverage; reschedules carry existing usage and neither migrations nor background payment or retry paths grant coverage."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/PackBookingEligibilityService.ts:45","note":"Single, recurring and seated new spends require an approved pack and event pair before the price is waived; an absent, pending or withdrawn row fails and carry-over keeps an existing spend."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/SessionPackService.ts:278","note":"Cross-host requests from create, update and duplicate stay pending until the signed-in personal event-type owner approves; the same owner can withdraw approval, and team event types cannot be added."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackService.ts:156","note":"Pack update deletes removed associations without logging each removal and the approval logger skips pending additions."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/repositories/PrismaSessionPackRepository.ts:212","note":"Valid for searches public event types across hosts and create and update accept cross-host IDs as pending requests."}
      ],
      "summary":"Cross-host coverage is available through owner approval, and coverage changes have incomplete audit records."
    },
    {
      "id":"4",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"When the booker's email is entered, the Booker calls `public.packs.forEmail` with the email and the event type id.",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/sessionPacksPublic/bookerPanel.handler.ts:17","note":"The Booker lookup supplies no email target to the limiter, so it has no per-email limit of ten requests per minute."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackBookerPanelService.ts:117","note":"The Booker and embed response includes upcoming booking UIDs, start times and host names."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/PackBookerPanelService.ts:38","note":"The web and embed panel query returns empty with no proof; verified emails scope email queries and link grants scope results to their own purchase IDs, with Manage and member reads using their corresponding link."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackBookerPanelService.ts:42","note":"The panel can look up multiple purchases by verified email without opening a Manage pack link."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:299","note":"The server-rendered booking and success view use a separate mapping that returns the pack title even when proof is missing."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackBookerPanelService.ts:105","note":"The panel maps all proven holdings and sorts covering purchases first without filtering out the non-covering purchases."}
      ],
      "summary":"A proof-gated Booker lookup still returns appointment metadata and non-covering purchases, and booking-page props expose a title without pack proof."
    }
  ]
}
```