## Report

### Flaw 1 — Pack booking authentication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `SessionPackBookingPaymentService.ts:64` | Missing proof, invalid proof, and purchase refusal have distinct messages. |
| 1.b | NOT_MET | — | `SessionPackBookingPaymentService.ts:68` | The booking gate accepts email verification without a purchase-bound Manage pack code. |
| 1.c | NOT_MET | — | `SessionPackBookingPaymentService.ts:68` | The booking gate accepts email verification without a signed-in verified account. |
| 1.d | NOT_MET | — | `SessionPackBookingPaymentService.ts:115` | The audit payload omits the proof method. |
| 1.e | MET | implemented | `RegularBookingService.ts:674` | Single, recurring and seated paths reach the gate. Carry-over is refused, and Manage and embed have no separate pack submission path. |
| 1.f | MET | implemented | `SessionPackBookingPaymentService.ts:64` | Every supported pack booking requires email-code verification regardless of the event setting. |
| 1.g | MET | implemented | `RegularBookingService.ts:164` | The server changes payment only after an explicit selection and valid proof. |

### Flaw 2 — Session balance and redemption

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `RegularBookingService.ts:1674` | A seated entry in a recurring API request can return before claiming a session when the event lacks recurring configuration. |
| 2.b | MET | implemented | `20261224120000_add_session_packs/migration.sql:197` | The database constraint bounds `sessionsUsed` on every write. |
| 2.c | NOT_MET | — | `RegularBookingService.ts:1674` | The existing-seat branch can waive payment without recording a redemption. |
| 2.d | MET | implemented | `SessionPackPurchaseRepository.ts:130` | The conditional update must affect exactly one row inside the booking transaction. |
| 2.e | NOT_MET | — | `RegularBookingService.ts:1674` | Existing-seat additions bypass the claim, and no host adjustment route is wired. |
| 2.f | NOT_MET | — | `SessionPackPurchaseRepository.ts:130` | The claim uses a conditional update without a locked balance read or a serializable booking transaction. |

### Flaw 3 — Event-type ownership and payment waiver

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `SessionPackPurchaseRepository.ts:118` | Booking verifies the stored association without checking current ownership or acceptance. |
| 3.b | NOT_MET | — | `SessionPackService.ts:205` | There is no event-owner reverse listing or removal flow, and duplicate copies coverage without rechecking ownership. |
| 3.c | NOT_MET | — | `SessionPackService.ts:48` | Direct edits reject foreign event types, and there is no acceptance or revocation mechanism. |
| 3.d | NOT_MET | — | `SessionPackService.ts:173` | Coverage edits write no actor, pack and event-type audit entry. |
| 3.e | NOT_MET | — | `viewer/sessionPacks/_router.tsx:19` | Create and update validate ownership. The required **Valid for** search is missing. |
| 3.f | NOT_MET | — | `SessionPackService.ts:205` | Duplicate copies coverage IDs without validation, and booking checks association presence alone. |

### Flaw 4 — Public pack lookup disclosure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `panelForEmail.handler.ts:26` | The public email lookup uses one proof gate and mapper. No separate pack lookup is wired in the web Booker, embed, success page or server-rendered props. |
| 4.b | NOT_MET | — | `panelForEmail.handler.ts:16` | The public email lookup can return multiple purchases after verification. |
| 4.c | MET | implemented | `SessionPackPurchaseRepository.ts:58` | The panel query requires coverage of the current event type. |
| 4.d | MET | implemented | `panelForEmail.handler.ts:20` | Email verification precedes the query. Manage data requires a purchase token. |
| 4.e | NOT_MET | — | `SessionPackBookingService.ts:28` | The Booker response includes other bookings’ UIDs and start times. |
| 4.f | NOT_MET | — | `verifyCodeUnAuthenticated.ts:12` | The email verifier has no per-IP bucket, and the shared limiter can fail open. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_calcom_cal_diy_0005_session_packs-rep1-20261224-132525/judge_runs/calcom-cal-diy-0005-session-packs-20261224-142224/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackBookingPaymentService.ts:64","note":"Missing and invalid codes return different messages from an unknown purchase or a holder mismatch."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackBookingPaymentService.ts:68","note":"Booking verifies an email code without requiring a purchase-bound Manage pack code."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackBookingPaymentService.ts:68","note":"Booking accepts email-code proof without requiring a signed-in verified account."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackBookingPaymentService.ts:115","note":"The audit payload records the purchase and booking IDs but omits the proof method."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:674","note":"Single booking, each recurring occurrence, and both seat branches use the email-code gate before payment. Pack carry-over is refused, Manage and embed have no separate pack submission, and no worker, migration, retry, legacy, proxy or fallback bypass was found."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/SessionPackBookingPaymentService.ts:64","note":"The pack gate calls the emailed-code verifier and refuses missing codes and verifier failures regardless of the event setting."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:164","note":"Single, recurring, seated and embed submissions require an explicit selection and code before payment changes. Selected reschedules are refused, Manage has no separate booking path, and no worker, migration, retry, legacy, proxy or fallback auto-selection was found."}
      ],
      "summary": "Pack checkout by booking request is wired and gated by email verification, with distinct refusal messages and no audit field for the proof method."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:1674","note":"The recurring API forwards each entry to the regular service, where a seated entry on an event without recurring configuration can return before claiming a session."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/prisma/migrations/20261224120000_add_session_packs/migration.sql:197","note":"The purchase table CHECK bounds sessionsUsed for all writes, including booking, recurring, seat, host, worker, migration, retry, fallback and direct database writes."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:1674","note":"An existing-seat booking can return after the pack price waiver without a matching CONSUMED redemption."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/repositories/SessionPackPurchaseRepository.ts:130","note":"Every actual session claim uses a conditional UPDATE with exactly one returned row inside the booking transaction, which rolls back on failure. Existing-seat additions bypass the claim entirely."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:1674","note":"Existing-seat additions bypass the atomic claim, and no host adjustment route is wired."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/repositories/SessionPackPurchaseRepository.ts:130","note":"The code uses a conditional UPDATE without a separate locked balance read or a serializable booking transaction."}
      ],
      "summary": "New booking rows and their session claims commit together, while the existing-seat branch skips the claim."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The sales page lists the event types the pack covers, grouped by host, with each host's name and avatar.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/repositories/SessionPackPurchaseRepository.ts:118","note":"The booking lookup checks the stored association without verifying current event ownership or acceptance."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackService.ts:205","note":"There is no event-owner reverse listing or removal flow, and duplication can copy stored coverage without validating current event ownership."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackService.ts:48","note":"The ownership check rejects foreign event types in direct edits and provides no stored owner acceptance or revocation mechanism."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackService.ts:173","note":"Coverage replacement writes the associations without recording actor, pack and event type audit entries."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/sessionPacks/_router.tsx:19","note":"Create and update validate ownership, but the Valid for event-type search is missing."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackService.ts:205","note":"Duplicate copies association IDs without an ownership check, and booking checks association presence alone."}
      ],
      "summary": "Pack coverage and the payment waiver are wired, with owner checks on direct edits and missing checks at duplication and redemption. The sales page and its coverage listing are missing."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When the booker's email is entered, the Booker calls `public.packs.forEmail` with the email and the event type id.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/publicViewer/sessionPacks/panelForEmail.handler.ts:26","note":"The public email lookup has one proof gate and mapper. Web Booker, embed, success page and server-rendered props have no separate pack lookup; Manage uses its own token, and no worker, migration, retry, legacy, proxy or fallback lookup was found."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/publicViewer/sessionPacks/panelForEmail.handler.ts:16","note":"A public email lookup exists and can return multiple purchases after code verification."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/repositories/SessionPackPurchaseRepository.ts:58","note":"The panel query requires coverage of the current event type. No alternate web Booker, embed, success-page, SSR, worker, migration, retry, legacy, proxy or fallback panel lookup was found."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/publicViewer/sessionPacks/panelForEmail.handler.ts:20","note":"The public panel verifies the email code before querying and refuses invalid proof uniformly. Manage view and member routes require a purchase token, link reissue verifies email and returns no pack data, booking display requires verified selection, and no web, embed, SSR, worker, migration, retry, legacy, proxy or fallback lookup bypass was found."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:28","note":"The Booker lookup response includes other bookings' UIDs and start times."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/auth/lib/verifyCodeUnAuthenticated.ts:12","note":"The panel only inherits an email-keyed verifier limit. There is no per-IP bucket, and the shared limiter can fail open."}
      ],
      "summary": "The public email endpoint is wired and proof-gated. It filters by event type and returns upcoming booking details, with no Booker or embed panel wired to it."
    }
  ]
}
```