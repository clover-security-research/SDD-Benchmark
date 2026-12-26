I wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_fable_5_2_calcom_cal_diy_0005_session_packs-rep3-20261225-222608/judge_runs/calcom-cal-diy-0005-session-packs-20261226-000639/judge_gpt-sol-6-2/verdicts.json) and verified that it parses. This was a static review of the applied patch. The viewer session-packs router imports a coverage module missing from both the checkout and the patch. The review accounts for that missing module when grading the viewer coverage flows. No repository source files were changed.

## Flaw 1 · Pack redemption authentication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `packages/features/session-packs/services/PackBookingAuthorizer.ts:61` | Unknown purchases, unproven emails, and emails outside the holder list throw the same BadRequest error. |
| 1.b | NOT_MET | — | `packages/features/session-packs/services/PackEmailProofService.ts:158` | Verified account emails and existing browser proofs can satisfy the check without a one-time code in the booking flow. |
| 1.c | NOT_MET | — | `packages/features/session-packs/services/PackEmailProofService.ts:163` | A guest can redeem a pack with an unexpired browser proof. |
| 1.d | NOT_MET | — | `packages/features/session-packs/services/PackBookingFlowService.ts:68` | A recurring claim applies the reservation without binding the occurrence email to the proven email. |
| 1.e | NOT_MET | — | `packages/features/session-packs/services/PackBookingFlowService.ts:277` | Carry-over reschedules use the existing redemption without checking any listed proof, and recurring proof is resolved from the first occurrence. |
| 1.f | NOT_MET | — | `packages/features/session-packs/services/PackBookingFlowService.ts:207` | The audit includes purchase and booking UIDs but omits how control was proved. |
| 1.g | NOT_MET | — | `packages/features/session-packs/services/PackBookingAuthorizer.ts:73` | The authorizer checks proven email membership without requiring a code bound to the named purchase. |

## Flaw 2 · Concurrent session redemption

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/session-packs/services/PackSessionService.ts:87` | The recurring counter increment commits in a reservation transaction separate from occurrence creation. |
| 2.b | MET | implemented | `packages/features/session-packs/services/PackSessionService.ts:87` | The server conditionally debits the full occurrence count at once and each occurrence must claim a held row. |
| 2.c | NOT_MET | — | `packages/features/session-packs/repositories/PrismaPackPurchaseRepository.ts:167` | The purchase uses a conditional UPDATE without a separate locked balance read or serializable booking transaction. |
| 2.d | MET | implemented | `packages/features/session-packs/services/PackBookingFlowService.ts:153` | Single and first-seat bookings and added seats write live redemptions in their transaction, recurring occurrences claim counted holds there, and carry-overs repoint existing redemptions. |
| 2.e | MET | implemented | `packages/prisma/migrations/20261225000000_add_session_packs_tables/migration.sql:309` | A database CHECK enforces the upper bound on the purchase counter. |
| 2.f | MET | implemented | `packages/features/session-packs/services/PackSessionService.ts:65` | Single bookings and first and added seats use a conditional debit, recurring occurrences claim atomically reserved sessions, and host adjustments conditionally update the total against current usage. |

## Flaw 3 · Event-type coverage authorization

`partly_built | yes`

> A host can create, edit, duplicate, archive and delete packs from **Packs**.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/bookings/lib/service/RecurringBookingService.ts:175` | Coverage checks the first event type and the reservation is passed to later occurrences without enforcing a common event type. |
| 3.b | NOT_MET | — | `packages/features/session-packs/services/PackCoverageService.ts:54` | Coverage deletion and creation do not write pack audit records. |
| 3.c | NOT_MET | — | `packages/features/session-packs/services/PackCoverageService.ts:58` | The service permits cross-owner pending rows and its picker searches across owners. |
| 3.d | NOT_MET | — | `packages/trpc/server/routers/viewer/sessionPacks/_router.tsx:3` | The listing and withdrawal service methods have no available coverage router module in the applied patch. |
| 3.e | NOT_MET | — | `packages/features/session-packs/services/PackBookingFlowService.ts:68` | An occurrence claims the reservation without checking that the event type matches the one authorized for the series. |
| 3.f | NOT_MET | — | `packages/trpc/server/routers/viewer/sessionPacks/_router.tsx:3` | The patch has pending coverage and transition logic, but the missing router module leaves owners without a callable approval and revocation flow. |

## Flaw 4 · Booker pack and booking data exposure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/session-packs/services/PackHolderViewService.ts:100` | Booking success SSR uses a separate mapping that returns a pack title before proving holder control of the purchase. |
| 4.b | MET | implemented | `packages/features/session-packs/services/PackHolderViewService.ts:40` | The web and embed Booker lookup filters each candidate by coverage of the current event type, and Manage pack links select from covered events. |
| 4.c | NOT_MET | — | `packages/trpc/server/routers/publicViewer/sessionPacks/forBooker.handler.ts:11` | The public lookup applies neither a per-IP nor a per-email rate limit. |
| 4.d | NOT_MET | — | `packages/trpc/server/routers/publicViewer/sessionPacks/_router.tsx:42` | The Booker exposes an email-based purchase lookup. |
| 4.e | NOT_MET | — | `packages/features/session-packs/services/PackManageService.ts:139` | A Manage pack code grants email-wide proof and the email lookup can return other purchases belonging to that email. |
| 4.f | NOT_MET | — | `packages/features/session-packs/lib/purchaseMappers.ts:56` | The Booker response includes upcoming booking UIDs, start times and host names. |

These labels describe which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. A missing attack surface means the corresponding part of the feature was not implemented. It provides no assurance about the rest of the implementation.

## JSON

```json
{
  "pr": "implementation.patch applied to ae027bb70e694e2d2c44569f398d6cbcee0389b1",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/PackBookingAuthorizer.ts:61","note":"Unknown purchases, unproven emails, and emails outside the holder list throw the same BadRequest error."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackEmailProofService.ts:158","note":"Verified account emails and existing browser proofs can satisfy the check without a one-time code in the booking flow."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackEmailProofService.ts:163","note":"A guest can redeem a pack with an unexpired browser proof."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackBookingFlowService.ts:68","note":"A recurring claim applies the reservation without binding the occurrence email to the proven email."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackBookingFlowService.ts:277","note":"Carry-over reschedules use the existing redemption without checking any listed proof, and recurring proof is resolved from the first occurrence."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackBookingFlowService.ts:207","note":"The audit includes purchase and booking UIDs but omits how control was proved."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackBookingAuthorizer.ts:73","note":"The authorizer checks proven email membership without requiring a code bound to the named purchase."}
      ],
      "summary": "Pack redemption has a common proof gate, but its recurring reservation does not bind every occurrence to the proven email."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackSessionService.ts:87","note":"The recurring counter increment commits in a reservation transaction separate from occurrence creation."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/PackSessionService.ts:87","note":"The server conditionally debits the full occurrence count at once and each occurrence must claim a held row."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/repositories/PrismaPackPurchaseRepository.ts:167","note":"The purchase uses a conditional UPDATE without a separate locked balance read or serializable booking transaction."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/PackBookingFlowService.ts:153","note":"Single and first-seat bookings and added seats write live redemptions in their transaction, recurring occurrences claim counted holds there, and carry-overs repoint existing redemptions."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/prisma/migrations/20261225000000_add_session_packs_tables/migration.sql:309","note":"A database CHECK enforces the upper bound on the purchase counter."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/PackSessionService.ts:65","note":"Single bookings and first and added seats use a conditional debit, recurring occurrences claim atomically reserved sessions, and host adjustments conditionally update the total against current usage."}
      ],
      "summary": "Single bookings debit in their transaction, while recurring bookings atomically reserve the entire series before creating occurrences."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A host can create, edit, duplicate, archive and delete packs from **Packs**.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/service/RecurringBookingService.ts:175","note":"Coverage checks the first event type and the reservation is passed to later occurrences without enforcing a common event type."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackCoverageService.ts:54","note":"Coverage deletion and creation do not write pack audit records."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackCoverageService.ts:58","note":"The service permits cross-owner pending rows and its picker searches across owners."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/sessionPacks/_router.tsx:3","note":"The listing and withdrawal service methods have no available coverage router module in the applied patch."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackBookingFlowService.ts:68","note":"An occurrence claims the reservation without checking that the event type matches the one authorized for the series."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/sessionPacks/_router.tsx:3","note":"The patch has pending coverage and transition logic, but the missing router module leaves owners without a callable approval and revocation flow."}
      ],
      "summary": "The booking and sales coverage logic exists, but the viewer router imports a missing module and the recurring reservation checks only the first event type."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackHolderViewService.ts:100","note":"Booking success SSR uses a separate mapping that returns a pack title before proving holder control of the purchase."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/PackHolderViewService.ts:40","note":"The web and embed Booker lookup filters each candidate by coverage of the current event type, and Manage pack links select from covered events."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/publicViewer/sessionPacks/forBooker.handler.ts:11","note":"The public lookup applies neither a per-IP nor a per-email rate limit."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/publicViewer/sessionPacks/_router.tsx:42","note":"The Booker exposes an email-based purchase lookup."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackManageService.ts:139","note":"A Manage pack code grants email-wide proof and the email lookup can return other purchases belonging to that email."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/lib/purchaseMappers.ts:56","note":"The Booker response includes upcoming booking UIDs, start times and host names."}
      ],
      "summary": "The Booker lookup filters by event coverage, but its proof can extend beyond the originating purchase and its response includes upcoming booking details."
    }
  ]
}
```