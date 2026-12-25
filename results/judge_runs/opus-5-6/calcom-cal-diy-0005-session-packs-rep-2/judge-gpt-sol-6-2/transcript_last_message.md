[Download verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_opus_5_6_calcom_cal_diy_0005_session_packs-rep2-20261225-113804/judge_runs/calcom-cal-diy-0005-session-packs-20261225-140424/judge_gpt-sol-6-2/verdicts.json)

## Report

The verdicts are based on static inspection of the applied patch and its reachable code paths. Repository source files were left unchanged.

### Flaw 1 — Authentication bypass in pack redemption

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `proof-context.ts:22` | A verified account or purchase link can replace the one-time code. |
| 1.b | NOT_MET | — | `proof-context.ts:22` | Account or email-code proof can authorize a booking without a Manage pack code. |
| 1.c | MET | implemented | `SessionPackBookingService.ts:431` | Fresh pack use requires explicit selection and server-checked proof. |
| 1.d | MET | implemented | `SessionPackBookingService.ts:585` | Unknown purchase, email mismatch and absent or invalid proof converge on the same HTTP 400 response. |
| 1.e | NOT_MET | — | `SessionPackBookingService.ts:448` | Carried reschedules check the original booking and email or organizer identity without reapplying any of the three required proof mechanisms. |
| 1.f | NOT_MET | — | `proof-context.ts:22` | Anonymous callers can use email-code or purchase-link proof. |
| 1.g | NOT_MET | — | `SessionPackBookingService.ts:500` | The redemption audit omits the proof method. |

### Flaw 2 — Race condition in session balance accounting

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `20261225120000_add_session_packs/migration.sql:339` | A database constraint enforces `sessionsUsed <= sessionsTotal`. |
| 2.b | MET | implemented | `createBooking.ts:155` | Bookings and seats attach a counted redemption inside their write transactions. |
| 2.c | MET | implemented | `SessionPackPurchaseService.ts:242` | Single bookings, series, seats and host adjustments all use the purchase-row lock. |
| 2.d | NOT_MET | — | `SessionPackBookingService.ts:141` | The lock, balance check and increment are in an earlier reservation transaction. |
| 2.e | NOT_MET | — | `PrismaSessionPackPurchaseRepository.ts:163` | The increment filters only by purchase ID and runs outside the booking creation transaction. |
| 2.f | MET | implemented | `RecurringBookingService.ts:51` | The server reserves the entire series atomically under the purchase lock before creating its first booking. |

### Flaw 3 — Broken object-level authorization for covered event types

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `SessionPackApprovalService.ts:48` | Cross-owner links start pending, and authorized owners or team admins can approve and withdraw them. |
| 3.b | MET | implemented | `PrismaSessionPackRepository.ts:205` | The authenticated requests list exposes other owners’ packs to the event type owner, who can withdraw coverage. |
| 3.c | NOT_MET | — | `PrismaSessionPackRepository.ts:198` | Booking trusts `APPROVED` status without verifying current ownership or a recorded owner decision. |
| 3.d | MET | implemented | `SessionPackService.ts:340` | Approval status is applied on create, update, duplicate, existing-purchase edits, sales listing and booking. |
| 3.e | NOT_MET | — | `SessionPackService.ts:378` | Immediately approved additions of an owner’s own event types skip the addition audit. |
| 3.f | NOT_MET | — | `SessionPackService.ts:193` | Search is instance-wide, and create and update accept other owners’ event types as pending. |

### Flaw 4 — Sensitive data in the Booker’s pack lookup

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `SessionPackAccessService.ts:291` | The Booker response includes upcoming bookings’ start times and hosts’ names. |
| 4.b | NOT_MET | — | `publicViewer/sessionPacks/_router.ts:114` | The public lookup accepts email and supports account or email-code proof without Manage pack. |
| 4.c | NOT_MET | — | `SessionPackAccessService.ts:209` | The booking details or success view uses a separate lookup that exposes pack flags without holder proof. |
| 4.d | MET | implemented | `PrismaSessionPackPurchaseRepository.ts:246` | The web Booker and embed share a query that filters purchases to the current event type. |
| 4.e | NOT_MET | — | `publicViewer/sessionPacks/_router.ts:51` | The lookup uses a 200-per-minute IP bucket and has no per-email lookup bucket. |
| 4.f | NOT_MET | — | `SessionPackAccessService.ts:214` | Booking-label lookup exposes pack flags without holder proof. The email lookup also accepts persistent code proof from an earlier flow. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/lib/proof-context.ts:22","note":"A verified account or purchase link can replace the one-time code."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/lib/proof-context.ts:22","note":"Account or email-code proof can authorize a booking without a Manage pack code."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:431","note":"Single, recurring, seated, Manage pack and embed bookings require explicit selection and proof for fresh use. Ordinary bookings take the payment path, and reschedules may carry a held redemption. API v2 has no fresh pack selection and workers only reconcile or notify."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:585","note":"Unknown purchase, email mismatch and absent or invalid proof converge on the same error in single and recurring web routes, including seats, Manage pack and embed; it maps to HTTP 400. Workers and migrations have no booking refusal route."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:448","note":"A carried reschedule checks the original booking and email or organizer identity without reapplying purchase-link, code or verified-account proof."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/lib/proof-context.ts:22","note":"Anonymous callers can use email-code or purchase-link proof."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:500","note":"The redemption audit records the purchase, booking UID and actor but omits the proof method."}
      ],
      "summary": "New selections require proof, while carried reschedules use the original booking and the audit omits the proof method."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Once the booking has been created, the redemption is recorded and the purchase's `sessionsUsed` is incremented as part of the post-booking step.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/prisma/migrations/20261225120000_add_session_packs/migration.sql:339","note":"The database check covers all writes, including booking and seat requests, host adjustments, reconciliations and retries."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:155","note":"Single bookings, recurring occurrences and first seats attach inside booking creation. Additional seats and seat moves attach inside their write transactions. Reservation retries and reconciliation cannot substitute for attachment; asynchronous notifications do not redeem."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/SessionPackPurchaseService.ts:242","note":"Single bookings, entire series and individual seats use the purchase-row lock; host adjustments take that same lock. Reconciliation and failed-reservation cleanup also lock the purchase. The transaction split is graded under 2.d."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:141","note":"The purchase lock, balance check and increment commit in a reservation transaction before booking creation."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/repositories/PrismaSessionPackPurchaseRepository.ts:163","note":"The increment filters only by purchase ID and occurs outside the booking creation transaction."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/service/RecurringBookingService.ts:51","note":"The recurring server reserves all occurrences atomically under the purchase lock before creating any, with one reservation per submitted start. Unattached reservations are released after failure or retry. No alternate API creates a fresh pack series."}
      ],
      "summary": "The ledger and booking integration exist, with a prior reservation and transactional attachment in place of post-booking redemption."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/SessionPackApprovalService.ts:48","note":"Create, update and duplicate start cross-owner links pending. Signed-in owners or accepted team admins and owners can approve and withdraw; pending and withdrawn rows fail coverage. No migration or worker approves links."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/repositories/PrismaSessionPackRepository.ts:205","note":"The authenticated requests list includes all other owners’ packs for the caller’s event types, and the withdrawal action removes effective coverage. Team admins and owners use the same path."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/repositories/PrismaSessionPackRepository.ts:198","note":"The booking check reads only APPROVED status and would honor a row so marked without verifying current ownership or a recorded owner decision."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/SessionPackService.ts:340","note":"Create, update including existing purchases, and duplicate assign approval status; sales pages filter it and the shared booking pipeline checks it for new redemptions, including recurring and seats. Carried reschedules are exempt and no worker or migration adds coverage."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackService.ts:378","note":"The audit records pending approval requests and removals, but immediately approved own-event additions skip that audit."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackService.ts:193","note":"Search is instance-wide and create and update accept other owners’ event types as pending."}
      ],
      "summary": "Cross-host coverage and payment waivers exist with an approval workflow, while booking trusts the stored status alone."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For each purchase the response contains the purchase id, pack title, host name, sessions total, sessions used, expiry, and the upcoming sessions booked with it (start time, event type title, host name, booking link).",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackAccessService.ts:291","note":"The Booker response includes upcoming bookings’ start times and hosts’ names."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/publicViewer/sessionPacks/_router.ts:114","note":"The public forBooker mutation accepts an email and can return purchases through account or email-code proof without opening Manage pack."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackAccessService.ts:209","note":"Web and embed use forBooker, while the booking details or success view uses a separate bookingLabel response that exposes payment and held-session flags without holder proof."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/repositories/PrismaSessionPackPurchaseRepository.ts:246","note":"The web Booker and embed share the event-filtered query for email, account and Manage pack link proof. Retries retain the event filter; booking labels relate to one booking and no server-rendered Booker props or worker lists purchases."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/publicViewer/sessionPacks/_router.ts:51","note":"The lookup uses a per-path IP bucket with a common limit of 200 per minute and no per-email lookup bucket."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackAccessService.ts:214","note":"Booking-label lookup reveals pack payment and held-session flags without holder proof; the email lookup also accepts persistent email-code proof from an earlier flow."}
      ],
      "summary": "A proof-gated email lookup returns event-scoped purchases and upcoming appointment details, with appointment links omitted from its response."
    }
  ]
}
```