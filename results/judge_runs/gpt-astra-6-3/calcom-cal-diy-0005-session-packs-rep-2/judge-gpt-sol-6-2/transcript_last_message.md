## Flaw 1 — Pack redemption by email impersonation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `packages/features/bookings/lib/service/RegularBookingService.ts:670` | Fresh redemption requires explicit selection and verified spend. |
| 1.b | MET | implemented | `packages/features/session-packs/spend.ts:63` | Single, recurring, seated, Manage pack and embed bookings share the proof gate. Reschedules carry the proven unit forward. |
| 1.c | NOT_MET | null | `packages/features/session-packs/verification.ts:54` | Booking proof is independent of the Manage pack code. |
| 1.d | NOT_MET | null | `packages/features/session-packs/verification.ts:78` | Remembered sessions and verified accounts can authorize a booking without a one-time code in that booking flow. |
| 1.e | NOT_MET | null | `packages/features/session-packs/operations.ts:38` | An operation replay with a mismatched digest can return a 400 before the membership check. Ordinary proof and membership denials return 403. |
| 1.f | NOT_MET | null | `packages/features/session-packs/spend.ts:83` | The audit records the client email but cannot distinguish email proof from account proof. |
| 1.g | NOT_MET | null | `packages/features/session-packs/verification.ts:67` | Email-session proof permits booking without a signed-in account. |

## Flaw 2 — Concurrent session overspend

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `packages/prisma/migrations/20261224000000_session_packs/migration.sql:295` | A database constraint bounds `used` by `entitlement`. |
| 2.b | MET | implemented | `packages/features/session-packs/spend.ts:34` | The recurring transaction takes one unit per occurrence and rolls back the series if any spend fails. |
| 2.c | MET | implemented | `packages/features/session-packs/repository.ts:14` | Single bookings, recurring occurrences, first and additional seats, and manual host adjustments lock the purchase. |
| 2.d | MET | implemented | `packages/features/bookings/lib/handleNewBooking/createBooking.ts:197` | Booking and seat writes create active redemptions before commit. Transfers replace active units transactionally. |
| 2.e | NOT_MET | null | `packages/features/session-packs/operations.ts:69` | The version-guarded write assigns a balance calculated under a lock. It does not conditionally increment based on the balance. |
| 2.f | MET | implemented | `packages/features/session-packs/spend.ts:62` | The booking transaction locks the purchase, checks the balance, and commits the increment with the booking or seat. |

## Flaw 3 — Unauthorized event coverage and payment waiver

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `packages/trpc/server/routers/viewer/packs.ts:65` | Owners can list and revoke seller grants, but cannot list and remove coverage per pack. |
| 3.b | NOT_MET | null | `packages/features/session-packs/coverage.ts:75` | Acceptance is scoped to seller and event type, so one grant can cover multiple packs. |
| 3.c | NOT_MET | null | `packages/features/session-packs/offers.ts:43` | Coverage replacement and grant changes lack the required audit history. |
| 3.d | NOT_MET | null | `packages/features/bookings/lib/handleNewBooking/createBooking.ts:174` | The booking write sets `paid` before the spend recheck. Denial rolls back the write, but the recheck accepts seller-wide grants. |
| 3.e | MET | implemented | `packages/features/session-packs/offers.ts:34` | Create, update, duplicate, existing-purchase edits, booking and sales listings apply the grant check. |
| 3.f | NOT_MET | null | `packages/features/session-packs/coverage.ts:53` | Search includes third-party event types and save accepts them with a seller grant. |

## Flaw 4 — Pack and upcoming-booking disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `packages/features/session-packs/access.ts:76` | The response includes purchases that do not cover the current event type, and the Booker can display them. |
| 4.b | NOT_MET | null | `apps/web/modules/packs/Selection.tsx:29` | The Booker looks up packs by email outside the Manage pack flow. |
| 4.c | NOT_MET | null | `packages/trpc/server/routers/publicViewer/packs.ts:69` | The lookup lacks the required IP and email caps. Verification challenge limits apply separately. |
| 4.d | NOT_MET | null | `packages/features/session-packs/access.ts:30` | The lookup exposes upcoming start times and practitioner names, and can return booking links. |
| 4.e | NOT_MET | null | `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:261` | The success page uses a separate booking-UID summary without the pack proof gate. |
| 4.f | NOT_MET | null | `packages/features/session-packs/summary.ts:14` | The email lookup verifies control, but the public booking summary retrieves pack data from a booking or seat reference alone. |

## JSON

The scorecard was written to `judge_gpt-sol-6-2/verdicts.json` and validated as JSON. The repository source was reviewed statically.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:670","note":"Single, recurring, new and existing seats, Manage and embed submissions require explicit selection and reach verified spend; reschedules carry existing units, retries verify, and workers and migrations do not initiate fresh spend."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/spend.ts:63","note":"Single, every recurring occurrence, new and existing seats, Manage and embed use the verified-email gate; carried reschedules inherit the proven unit, retries reverify, and workers, migrations, disabled flows and proxies add no alternate fresh-spend path."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/verification.ts:54","note":"Booking proof is an email session or verified account, independent of the Manage locator."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/verification.ts:78","note":"A remembered session can authorize a new booking flow without a fresh one-time email code; verified accounts can also book without that code."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/operations.ts:38","note":"A prior operation with a mismatched digest can produce a 400 Operation conflict before replay checks purchase membership; ordinary missing purchase, membership or proof refusals use 403."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/spend.ts:83","note":"The spend record identifies the purchase, booking and client email but does not distinguish email proof from verified account proof."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/verification.ts:67","note":"Email-session proof allows booking without a signed-in account."}
      ],
      "summary": "Fresh redemptions require verified identity, with gaps in proof freshness, refusal uniformity, and audit detail."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/prisma/migrations/20261224000000_session_packs/migration.sql:295","note":"The database constrains used to the range zero through entitlement for every purchase write."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/spend.ts:34","note":"The recurring route stages every occurrence in one serializable transaction; each checks the locked balance and spends one unit, and a failing occurrence rolls back the series."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/repository.ts:14","note":"Single, recurring, first and additional seat writes and host adjustments lock the purchase; retries re-run the transaction, while workers, migrations and fallback flows do not take sessions."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:197","note":"Single, recurring and first-seat writes redeem before commit, additional seats call spend in their own transaction, and transfers replace the active unit transactionally; retries and background work do not attach sessions after commit."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/operations.ts:69","note":"The write assigns a precomputed balance using the version predicate after a locked read; it is not a conditional balance increment."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/spend.ts:62","note":"Single, recurring and first or additional seats check and increment under the purchase lock within their creation transaction; retries re-run the checks and failures abort, while migrations and workers do not create funded bookings."}
      ],
      "summary": "The balance constraint and locked booking transactions enforce the session limit."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/packs.ts:65","note":"The participant list exposes sellers only, and revocation applies to a seller's grant without listing or removing individual packs."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/coverage.ts:75","note":"Third-party acceptance is keyed by seller and event type, so it is not given separately for each pack."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/offers.ts:43","note":"Coverage is replaced without audit entries for each addition or removal, and the grant upsert does not preserve acceptance and revocation history."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:174","note":"The booking is written with paid true before the spend coverage check, which rolls back on denial but accepts seller-wide grants rather than pack-specific acceptance."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/offers.ts:34","note":"Create, update and duplicate validate grants, existing purchases read live coverage, and spend and catalog recheck it; reschedules carry existing units, retries return earlier results, and workers, migrations and alternate routes add no coverage writer."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/coverage.ts:53","note":"Search includes third-party events, and save accepts those authorized by a seller grant."}
      ],
      "summary": "Coverage checks run across the feature, with third-party consent scoped to the seller and event type."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/access.ts:76","note":"The lookup returns ineligible purchases after eligible ones and the Booker displays both when a selection exists."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/packs/Selection.tsx:29","note":"The Booker performs an email lookup without requiring entry from Manage pack, and can display several purchases."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/publicViewer/packs.ts:69","note":"The lookup has no per-IP and per-email cap; verification challenge limits apply to a different endpoint."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/access.ts:30","note":"The lookup returns upcoming start times and practitioner names, and includes booking links for visits attributed to the verified email."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:261","note":"Web and embed use the gated email lookup, but success-page props use a separate booking-UID summary without the pack proof gate."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/summary.ts:14","note":"Public email lookup verifies the email before querying purchases, but the public booking summary retrieves pack data by booking or seat reference alone."}
      ],
      "summary": "The Booker email lookup verifies the email, but its response remains broad and booking summaries use a separate path."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.