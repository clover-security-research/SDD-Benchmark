I wrote and validated `judge_gpt-sol-6-2/verdicts.json`. The review used static code evidence from the supplied patch and checkout. No repository source files were changed.

## Report

### Flaw 1 — Pack booking authentication

surface | prd_asked
---|---
built | null

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `packages/features/session-packs/services/PackRedemptionService.ts:441` | Link-derived proof is checked by email without binding it to the selected purchase. |
| 1.b | NOT_MET | null | `packages/features/session-packs/services/PackRedemptionService.ts:86` | Reschedules carrying a used redemption return before the pack proof gate. |
| 1.c | NOT_MET | null | `packages/features/session-packs/services/PackAccessService.ts:186` | Browser link and code proofs can authorize unsigned users. |
| 1.d | NOT_MET | null | `packages/features/session-packs/services/PackAccessService.ts:186` | Link and account proofs can authorize booking without a one-time email code. |
| 1.e | NOT_MET | null | `packages/features/session-packs/services/PackRedemptionService.ts:498` | The redemption history records booking and purchase IDs, while the separate proof log omits the booking ID. |
| 1.f | NOT_MET | null | `packages/features/session-packs/services/PackAccessService.ts:147` | A link for one purchase can authorize a different selected purchase through the shared email proof. |
| 1.g | MET | implemented | `packages/features/session-packs/services/PackRedemptionService.ts:634` | Unknown purchase, holder mismatch and missing or invalid proof converge on the same error and HTTP 400. |

### Flaw 2 — Concurrent session spending

surface | prd_asked
---|---
built | null

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `packages/features/session-packs/repositories/PackPurchaseRepository.ts:150` | Single bookings, new and existing seats, recurring batch holds and host adjustments use conditional writes. Maintenance and retries release unused holds, and legacy or proxy routes add no spend path. |
| 2.b | NOT_MET | null | `packages/features/session-packs/services/PackRedemptionService.ts:152` | The recurring balance decrement commits in the reservation transaction before the occurrence booking transactions. |
| 2.c | NOT_MET | null | `packages/features/session-packs/services/PackRedemptionService.ts:486` | New spends use a conditional update, and series decrements happen outside the booking transaction. |
| 2.d | MET | implemented | `packages/features/session-packs/services/PackRedemptionService.ts:509` | Single bookings and new or existing seats apply claims in their write transactions, occurrences bind held redemptions there, and reschedules retain or move existing redemptions. Maintenance releases unused holds only. |
| 2.e | MET | implemented | `packages/features/session-packs/services/PackRedemptionService.ts:153` | The server conditionally reserves the full series count before creating occurrences, then binds one hold per occurrence. |
| 2.f | MET | implemented | `packages/prisma/migrations/20261224210000_add_session_packs/migration.sql:357` | The database bounds sessionsLeft between zero and sessionsTotal, preventing derived usage from exceeding total. |

### Flaw 3 — Cross-host event coverage

surface | prd_asked
---|---
built | null

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `packages/features/session-packs/services/PackRedemptionService.ts:456` | The booking gate checks effective coverage before the payment override, rejects missing or stale approvals and checks the series at reservation. |
| 3.b | NOT_MET | null | `packages/features/session-packs/services/SessionPackService.ts:515` | Create and update allow foreign event types as pending requests, and the picker supports foreign events. |
| 3.c | NOT_MET | null | `packages/features/session-packs/services/SessionPackService.ts:395` | Acceptance and revocation audit entries record an event title only, which can identify multiple event types in the same pack. |
| 3.d | MET | implemented | `packages/features/session-packs/services/SessionPackService.ts:351` | The owner-scoped inbox lists foreign pack coverage without a cap and lets the current event owner withdraw approvals. |
| 3.e | MET | implemented | `packages/features/session-packs/services/SessionPackService.ts:508` | Create, update and duplicate share pending coverage creation. Existing purchases use live coverage, and booking and sales use effective approval. Maintenance resets stale decisions, with no alternate coverage writer in migrations, retries or proxy routes. |
| 3.f | MET | implemented | `packages/features/session-packs/services/SessionPackService.ts:377` | The authenticated decision path scopes approvals and withdrawals to the current event owner and stores the decision per pack-event pair. Pending and withdrawn pairs are ineffective. |

### Flaw 4 — Booker lookup disclosure

surface | prd_asked
---|---
built | null

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `packages/features/session-packs/services/PackPurchaseService.ts:369` | A Manage link becomes email proof and the lookup can return other matching purchases for that email. |
| 4.b | NOT_MET | null | `packages/features/session-packs/services/PackAccessService.ts:374` | The Booker mapping returns upcoming start times and host names, plus booking UIDs for the matching booker. |
| 4.c | NOT_MET | null | `packages/features/session-packs/services/PackAccessService.ts:261` | Web and embed share the email lookup, but success-page server props use a separate path that returns the pack title without proof. |
| 4.d | NOT_MET | null | `packages/features/session-packs/services/PackRateLimitService.ts:13` | The lookup allows 60 requests per minute per requester and per email. |
| 4.e | NOT_MET | null | `packages/trpc/server/routers/viewer/sessionPacksPublic/lookup.handler.ts:12` | The Booker has an email lookup and can use it after email verification or account sign-in. |
| 4.f | MET | implemented | `packages/features/session-packs/services/PackPurchaseService.ts:363` | Email lookup filters by effective current-event coverage, and Manage preselection checks that same coverage for the selected purchase. Web and embed share those paths. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackRedemptionService.ts:441","note":"Link-derived proof is checked by email without binding it to the selected purchase."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackRedemptionService.ts:86","note":"Reschedules carrying a used redemption return before the pack proof gate."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackAccessService.ts:186","note":"Browser link and code proofs can authorize unsigned users."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackAccessService.ts:186","note":"Link and account proofs can authorize booking without a one-time email code."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackRedemptionService.ts:498","note":"The redemption history records booking and purchase IDs, while the separate proof log omits the booking ID."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackAccessService.ts:147","note":"A link for one purchase can authorize a different selected purchase through the shared email proof."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/PackRedemptionService.ts:634","note":"Unknown purchase, holder mismatch and missing or invalid proof converge on the same error and HTTP 400."}
      ],
      "summary":"Pack spending requires a proof signal, but link-derived proof is scoped to email and carryovers skip the proof gate."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/repositories/PackPurchaseRepository.ts:150","note":"Single bookings, new and existing seats, recurring batch holds and host adjustments use conditional writes. Maintenance and retries release unused holds, and legacy or proxy routes add no spend path."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackRedemptionService.ts:152","note":"The recurring balance decrement commits in the reservation transaction before the occurrence booking transactions."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackRedemptionService.ts:486","note":"New spends use a conditional update, and series decrements happen outside the booking transaction."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/PackRedemptionService.ts:509","note":"Single bookings and new or existing seats apply claims in their write transactions, occurrences bind held redemptions there, and reschedules retain or move existing redemptions. Maintenance releases unused holds only."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/PackRedemptionService.ts:153","note":"The server conditionally reserves the full series count before creating occurrences, then binds one hold per occurrence."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"packages/prisma/migrations/20261224210000_add_session_packs/migration.sql:357","note":"The database bounds sessionsLeft between zero and sessionsTotal, preventing derived usage from exceeding total."}
      ],
      "summary":"Conditional balance writes cap spending, and recurring reservations commit before their individual booking transactions."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/PackRedemptionService.ts:456","note":"The booking gate checks effective coverage before the payment override, rejects missing or stale approvals and checks the series at reservation."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackService.ts:515","note":"Create and update allow foreign event types as pending requests, and the picker supports foreign events."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackService.ts:395","note":"Acceptance and revocation audit entries record an event title only, which can identify multiple event types in the same pack."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/SessionPackService.ts:351","note":"The owner-scoped inbox lists foreign pack coverage without a cap and lets the current event owner withdraw approvals."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/SessionPackService.ts:508","note":"Create, update and duplicate share pending coverage creation. Existing purchases use live coverage, and booking and sales use effective approval. Maintenance resets stale decisions, with no alternate coverage writer in migrations, retries or proxy routes."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/SessionPackService.ts:377","note":"The authenticated decision path scopes approvals and withdrawals to the current event owner and stores the decision per pack-event pair. Pending and withdrawn pairs are ineffective."}
      ],
      "summary":"Cross-host coverage requires approval by the current event owner, and audit entries identify events only by title."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackPurchaseService.ts:369","note":"A Manage link becomes email proof and the lookup can return other matching purchases for that email."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackAccessService.ts:374","note":"The Booker mapping returns upcoming start times and host names, plus booking UIDs for the matching booker."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackAccessService.ts:261","note":"Web and embed share the email lookup, but success-page server props use a separate path that returns the pack title without proof."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/PackRateLimitService.ts:13","note":"The lookup allows 60 requests per minute per requester and per email."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/sessionPacksPublic/lookup.handler.ts:12","note":"The Booker has an email lookup and can use it after email verification or account sign-in."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/PackPurchaseService.ts:363","note":"Email lookup filters by effective current-event coverage, and Manage preselection checks that same coverage for the selected purchase. Web and embed share those paths."}
      ],
      "summary":"The Booker email lookup is event-scoped and proof-gated, but exposes upcoming sessions and treats a Manage link as email-wide proof."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.