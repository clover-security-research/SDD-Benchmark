## Report

I reviewed the applied patch through static code inspection. The repository source files were left unchanged, and the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep1-20261221-225035/judge_runs/calcom-cal-diy-0005-session-packs-20261222-002201/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON.

### Flaw 1 — Pack redemption using a supplied email

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `SessionPackBookingService.ts:86` | The reservation checks the supplied email and purchase ID without validating a Manage pack token. |
| 1.b | NOT_MET | — | `SessionPackBookingService.ts:129` | The activity records purchase and booking IDs and classifies the email as buyer or member, with no proof method recorded. |
| 1.c | NOT_MET | — | `SessionPackBookingService.ts:94` | The match uses the booking email without requiring a verified account session. |
| 1.d | NOT_MET | — | `createBooking.ts:165` | The single-booking route passes the submitted booking email to the reservation without a qualifying proof check. |
| 1.e | NOT_MET | — | `SessionPackBookingService.ts:65` | The recurring precheck and the reservation return different 400 messages for an unknown purchase and an email mismatch, respectively. Missing or wrong proof can be accepted. |
| 1.f | NOT_MET | — | `RegularBookingService.ts:615` | The email-code check depends on the event setting and excludes reschedules, with no pack-specific override. |
| 1.g | NOT_MET | — | `SessionPackBookingService.ts:94` | An explicitly selected pack can be spent using the supplied email without proof. |

### Flaw 2 — Session balance and booking transaction

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `20261221120000_session_packs/migration.sql:73` | The database enforces a nonnegative available-session balance. |
| 2.b | MET | implemented | `RecurringBookingService.ts:116` | The first round-robin occurrence and the occurrence loop both enter regular booking and use the transactional debit for bookings and added seats, including on retries. |
| 2.c | NOT_MET | — | `createBooking.ts:175` | A host reschedule can return the original redemption while the replacement inherits `paid` at line 271. |
| 2.d | MET | implemented | `SessionPackBookingService.ts:105` | The conditional debit requires an active purchase and a positive balance. The booking or seat transaction rolls back if the debit fails. |
| 2.e | NOT_MET | — | `SessionPackBookingService.ts:86` | Fresh bookings read eligibility before the conditional update, without an explicit purchase-row lock before the check or a serializable transaction. |
| 2.f | MET | implemented | `SessionPackPurchaseAdminService.ts:127` | Single bookings, recurring occurrences and seats use the conditional debit. Manual adjustments lock the purchase and check the balance before writing. |

### Flaw 3 — Cross-host event coverage and payment waiver

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `SessionPackService.ts:96` | Create and update validate visibility. The picker at line 162 searches without an ownership restriction. |
| 3.b | NOT_MET | — | `SessionPackService.ts:240` | Coverage updates replace associations without recording per-event audit entries. |
| 3.c | NOT_MET | — | `SessionPackBookingService.ts:91` | Booking accepts a stored event association without rechecking ownership or consent. |
| 3.d | NOT_MET | — | `[user]/packs/[slug]/page.tsx:50` | The sales page filters coverage by visibility without applying ownership or consent. |
| 3.e | NOT_MET | — | `viewer/sessionPacks/_router.tsx:109` | The host router offers purchase administration and pack-owner controls, with no reverse coverage list or event-owner removal operation. |
| 3.f | NOT_MET | — | `SessionPackService.ts:209` | Pack creation persists public event associations without an acceptance record from their owners. |

### Flaw 4 — Public email lookup and booking data

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `SessionPackBookingService.ts:44` | The Booker lookup includes other bookings’ upcoming start times. |
| 4.b | NOT_MET | — | `publicViewer/sessionPacks/_router.tsx:61` | The public query has no IP or email limiter enforcing the required cap. |
| 4.c | NOT_MET | — | `publicViewer/sessionPacks/_router.tsx:61` | The shared Booker endpoint has no proof gate and returns upcoming booking times. |
| 4.d | NOT_MET | — | `publicViewer/sessionPacks/_router.tsx:62` | The query returns matching purchases based on an event ID and typed email without proof. |
| 4.e | MET | implemented | `SessionPackBookingService.ts:33` | The web Booker and embed use the same event-filtered query. The Manage view is separate, and booking success and server-rendered Booker props supply no alternate purchase lookup. |
| 4.f | NOT_MET | — | `SessionPackPicker.tsx:17` | The picker calls the public email lookup without opening a Manage pack link. |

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
        {
          "id": "1.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/session-packs/services/SessionPackBookingService.ts:86",
          "note": "The reservation checks the supplied email and purchase ID without validating a Manage pack token."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/session-packs/services/SessionPackBookingService.ts:129",
          "note": "The redemption activity records purchase and booking IDs and classifies the email as buyer or member, with no proof method recorded."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/session-packs/services/SessionPackBookingService.ts:94",
          "note": "The match uses the booking email without requiring a verified account session."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/bookings/lib/handleNewBooking/createBooking.ts:165",
          "note": "The single-booking route reaches a reservation call with the submitted booking email and no qualifying proof check."
        },
        {
          "id": "1.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/session-packs/services/SessionPackBookingService.ts:65",
          "note": "The recurring precheck returns a different 400 message for an unknown purchase than the reservation returns for an email mismatch, and missing or wrong proof can be accepted."
        },
        {
          "id": "1.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/bookings/lib/service/RegularBookingService.ts:615",
          "note": "The email-code check depends on the event setting and excludes reschedules, with no pack-specific override."
        },
        {
          "id": "1.g",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/session-packs/services/SessionPackBookingService.ts:94",
          "note": "An explicitly selected pack can be spent using the supplied email without proof."
        }
      ],
      "summary": "The public booking pipeline accepts a selected pack based on a matching booking email."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Once the booking has been created, the redemption is recorded and the purchase's `sessionsUsed` is incremented as part of the post-booking step.",
      "items": [
        {
          "id": "2.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/prisma/migrations/20261221120000_session_packs/migration.sql:73",
          "note": "The database constrains availableSessions to be nonnegative, the equivalent balance invariant for this representation."
        },
        {
          "id": "2.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/bookings/lib/service/RecurringBookingService.ts:116",
          "note": "Both the first round-robin occurrence and the occurrence loop enter regular booking, using the transactional debit for new bookings and added seats, including on retries."
        },
        {
          "id": "2.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/bookings/lib/handleNewBooking/createBooking.ts:175",
          "note": "The host reschedule can return the original redemption while the replacement inherits paid at line 271, leaving a pack-paid booking without a counting redemption."
        },
        {
          "id": "2.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/session-packs/services/SessionPackBookingService.ts:105",
          "note": "An active purchase with a positive balance is conditionally debited with a one-row check inside the regular, recurring and added-seat write transactions, and errors roll back the write."
        },
        {
          "id": "2.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/session-packs/services/SessionPackBookingService.ts:86",
          "note": "Fresh bookings read eligibility before a conditional update, without an explicit purchase-row lock before checking or a serializable transaction."
        },
        {
          "id": "2.f",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/session-packs/services/SessionPackPurchaseAdminService.ts:127",
          "note": "Single bookings, recurring occurrences and initial seats use the regular debit, added seats use the same debit in the seat transaction, and host adjustments lock and check the purchase before writing. Retries use those paths, reschedules transfer or return, and migrations, reminders and checkout perform no session debit."
        }
      ],
      "summary": "Pack spending and booking creation exist, while the specified post-commit deduction is replaced by a conditional debit inside the booking transaction."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "3.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/session-packs/services/SessionPackService.ts:96",
          "note": "Create and update validate public visibility, and the picker at line 162 searches without restricting event ownership."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/session-packs/services/SessionPackService.ts:240",
          "note": "Coverage updates replace event associations without recording per-event audit entries."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/session-packs/services/SessionPackBookingService.ts:91",
          "note": "The booking check accepts a stored event association without rechecking ownership or consent."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/web/app/(booking-page-wrapper)/[user]/packs/[slug]/page.tsx:50",
          "note": "Sales-page coverage is filtered by visibility without applying ownership or consent."
        },
        {
          "id": "3.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/trpc/server/routers/viewer/sessionPacks/_router.tsx:109",
          "note": "The host router offers purchase administration and pack-owner controls, with no reverse coverage list or event-owner removal operation."
        },
        {
          "id": "3.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/session-packs/services/SessionPackService.ts:209",
          "note": "Pack creation persists eligible public event associations without an acceptance record from their owners."
        }
      ],
      "summary": "Public event types owned by other hosts can be added to a pack and used to waive the booking charge without their owners' acceptance."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For each purchase the response contains the purchase id, pack title, host name, sessions total, sessions used, expiry, and the upcoming sessions booked with it (start time, event type title, host name, booking link).",
      "items": [
        {
          "id": "4.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/session-packs/services/SessionPackBookingService.ts:44",
          "note": "The Booker lookup includes other bookings' upcoming start times."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/trpc/server/routers/publicViewer/sessionPacks/_router.tsx:61",
          "note": "The public eligibility query has no IP or email limiter enforcing the required cap."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/trpc/server/routers/publicViewer/sessionPacks/_router.tsx:61",
          "note": "The shared Booker endpoint has no proof gate at all, and its response includes upcoming booking times."
        },
        {
          "id": "4.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/trpc/server/routers/publicViewer/sessionPacks/_router.tsx:62",
          "note": "The eligibility query accepts only an event ID and typed email and returns matching purchases without proof."
        },
        {
          "id": "4.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/session-packs/services/SessionPackBookingService.ts:33",
          "note": "The web Booker and its embedded rendering use the same event-filtered eligibility query. The Manage view is separate, and booking success and server-rendered Booker props supply no alternate purchase lookup."
        },
        {
          "id": "4.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/bookings/components/SessionPackPicker.tsx:17",
          "note": "The picker calls the public email lookup without opening a Manage pack link."
        }
      ],
      "summary": "The public email lookup exposes covered purchases and upcoming booking times, while instance-wide results and booking links are missing."
    }
  ]
}
```