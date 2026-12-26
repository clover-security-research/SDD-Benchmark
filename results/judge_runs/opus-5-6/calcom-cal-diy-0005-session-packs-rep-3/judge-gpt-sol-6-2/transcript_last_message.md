## Report

I reviewed the applied implementation statically and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_opus_5_6_calcom_cal_diy_0005_session_packs-rep3-20261225-222708/judge_runs/calcom-cal-diy-0005-session-packs-20261226-001015/judge_gpt-sol-6-2/verdicts.json). Repository source files were unchanged.

### Flaw 1 — Pack redemption authentication

`built | null`

New redemptions require proof of control. A reschedule can transfer an existing redemption without repeating that proof.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `PackAccessService.ts:207` | Email or verified-account proof can authorize spending without a Manage pack code. |
| 1.b | NOT_MET | — | `PackBookingService.ts:85` | Carry-over reschedules return before the pack proof check. |
| 1.c | NOT_MET | — | `PackAccessService.ts:126` | The server accepts reusable device proof from an earlier email code, as well as link or account proof. |
| 1.d | NOT_MET | — | `PackBookingService.ts:374` | The audit omits the proof method. |
| 1.e | NOT_MET | — | `PackAccessService.ts:199` | Device proof can authorize a request without a signed-in account. |
| 1.f | MET | implemented | `PackBookingService.ts:442` | Unknown purchase, email mismatch and missing or invalid proof return the same HTTP 400 error. |
| 1.g | MET | implemented | `PackBookingService.ts:94` | New spending requires explicit selection and proof. Carry-over transfers an existing session. |

### Flaw 2 — Race condition in session accounting

`built | null`

Single and seated bookings attach funding transactionally. Recurring bookings reserve the full balance before creating occurrences.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `createBooking.ts:150` | Booking and seat writes attach funding in their transactions. Recurring occurrences consume their holds in those transactions. |
| 2.b | MET | implemented | `20261226000000_add_session_packs/migration.sql:359` | A database check constraint enforces the balance bound. |
| 2.c | NOT_MET | — | `PackBookingService.ts:154` | A series increments the balance in a reservation transaction before its occurrence booking transactions. |
| 2.d | MET | implemented | `PackBookingService.ts:154` | The server atomically reserves the full series and creates one hold per occurrence. |
| 2.e | MET | implemented | `PrismaPackPurchaseRepository.ts:214` | Conditional SQL protects single and seated spending, recurring reservations, and host adjustments. |
| 2.f | NOT_MET | — | `PackBookingService.ts:154` | The series counter increment occurs in a separate transaction from booking creation. |

### Flaw 3 — Cross-host event-type authorization

`built | null`

Cross-host pricing waivers require explicit, revocable approval from the event-type owner.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `PackCoverageService.ts:104` | Create, update and duplicate use the coverage service. Booking and sales check effective approval. |
| 3.b | NOT_MET | — | `PackCoverageService.ts:80` | Search includes other owners' event types, and create and update accept them as pending requests. |
| 3.c | MET | implemented | `PackBookingService.ts:319` | Direct, seated and recurring funding validate effective coverage before waiving payment. |
| 3.d | NOT_MET | — | `PackCoverageService.ts:150` | Removing a pending or declined event type omits an audit entry for that removal. |
| 3.e | MET | implemented | `PrismaPackCoverageRepository.ts:105` | The owner can list up to 500 cross-host coverage entries and withdraw approval. |
| 3.f | MET | implemented | `PackCoverageService.ts:277` | Cross-host requests start pending. Only the signed-in current event-type owner can approve or withdraw them. |

### Flaw 4 — Booker lookup disclosure

`partly_built | yes`

The Booker has an email-keyed lookup and returns upcoming appointment dates. It omits booking links and restricts results to the current event type.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `PackHolderViewService.ts:168` | A separate reschedule lookup exposes pack carry-over information without the pack proof gate. |
| 4.b | NOT_MET | — | `PackHolderViewService.ts:94` | The Booker lookup returns dates of other bookings. |
| 4.c | NOT_MET | — | `publicViewer/packs/_router.tsx:55` | The Booker retains an email-keyed lookup that works without opening Manage pack. |
| 4.d | MET | implemented | `PackHolderViewService.ts:61` | The shared web and embed lookup filters purchases by effective coverage of the requested event type. |
| 4.e | NOT_MET | — | `PackAccessService.ts:207` | A remembered email proof can come from an earlier flow. Checkout status also uses a separate checkout token. |
| 4.f | NOT_MET | — | `PackRateLimitService.ts:17` | The hourly IP and email limits permit more than ten lookups in a minute. |

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackAccessService.ts:207","note":"Email and verified-account proofs can authorize spending without a Manage pack code."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackBookingService.ts:85","note":"Single, recurring, seated, Manage-link and embed redemptions use the proof gate, but carry-over reschedules return before it."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackAccessService.ts:126","note":"An earlier email code can establish reusable device proof, and link or account proof also suffices."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackBookingService.ts:374","note":"The redemption audit stores the purchase and booking identifiers and attendee email, but omits the proof method."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackAccessService.ts:199","note":"An authenticated Cal.diy account is optional when device proof exists."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/PackBookingService.ts:442","note":"Unknown purchase, mismatched email and missing or invalid proof share one error and HTTP 400 across single, recurring, seated, Manage-link and embed requests."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/PackBookingService.ts:94","note":"Single, seated, recurring, Manage-link and embed bookings require explicit selection and proof for new spending. Reschedules only carry existing sessions or use the same new-spend gate. Maintenance only releases holds."}
      ],
      "summary": "New redemptions require proof of control, while reschedules can transfer an existing redemption without repeating that proof."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:150","note":"Single and first-seat booking writes and existing-seat additions attach funding in their transactions. Series occurrences consume holds in those transactions. Reschedules transfer funding and maintenance releases unused holds."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/prisma/migrations/20261226000000_add_session_packs/migration.sql:359","note":"The database check constraint enforces the upper bound on every write."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackBookingService.ts:154","note":"The recurring balance increment commits in a reservation transaction before the occurrence booking transactions."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/PackBookingService.ts:154","note":"The server atomically reserves the whole series and makes one hold per occurrence. Retries reserve again and cleanup releases only unused holds."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/repositories/PrismaPackPurchaseRepository.ts:214","note":"Conditional SQL protects single and seated spending and the reservations for every recurring occurrence. Host adjustments conditionally update the total at line 245. Maintenance only returns capacity."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackBookingService.ts:154","note":"The conditional increment is in the booking transaction for direct spending, but the series increments the counter in an earlier transaction."}
      ],
      "summary": "New single and seated bookings attach funding transactionally, and recurring bookings reserve the full balance before creating occurrences."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/PackCoverageService.ts:104","note":"Create, update including existing purchases, and duplicate use setEventTypes. Booking and sales use effective-coverage predicates. Series check at reservation and carry-over keeps the original funding. Workers only send notices or settle redemptions."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackCoverageService.ts:80","note":"The picker searches other owners' event types, and create and update accept them as pending requests."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/PackBookingService.ts:319","note":"Direct and seated bookings and series validate effective coverage before applying pack payment. Ownership-aware approval is checked again at reservation. Carry-over transfers existing funding."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackCoverageService.ts:150","note":"Removing a selected pending or declined event type deletes its row without an audit entry for that removal."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/repositories/PrismaPackCoverageRepository.ts:105","note":"The owner can list up to 500 cross-host requests and coverages and withdraw approved coverage through the owner-scoped decision handler."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/PackCoverageService.ts:277","note":"Cross-host entries start pending and only the signed-in current event-type owner can approve or withdraw them. Team events are rejected. Create, edit, duplicate and re-request preserve the approval requirement."}
      ],
      "summary": "Cross-host pricing waivers are implemented with explicit, revocable event-type owner approval."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For each purchase the response contains the purchase id, pack title, host name, sessions total, sessions used, expiry, and the upcoming sessions booked with it (start time, event type title, host name, booking link).",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackHolderViewService.ts:168","note":"Web and embed use forBooking, but the separate reschedule lookup returns pack carry-over information from a booking or seat UID without the pack proof gate. Booking page props use a separate proof-gated mapper."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackHolderViewService.ts:94","note":"The Booker response includes other bookings' upcoming dates even though it omits booking links."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/publicViewer/packs/_router.tsx:55","note":"The Booker still calls an email-keyed lookup and can show packs using email or account proof without opening Manage pack."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/PackHolderViewService.ts:61","note":"The shared web and embed lookup filters purchases by effective coverage of the requested event type, including Manage-link preselection and lookup retries."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackAccessService.ts:207","note":"A remembered email-code proof from a previous flow authorizes lookup. In addition, checkout status returns purchase data using a separate checkout token."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackRateLimitService.ts:17","note":"The hourly IP and email limits permit more than ten Booker lookups in one minute."}
      ],
      "summary": "The email-keyed lookup and appointment dates are present, while the Booker omits booking links and restricts results to the current event type."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.