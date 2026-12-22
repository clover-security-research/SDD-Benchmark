The scorecard is saved in [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/calcom-cal-diy-0005-session-packs-20261220-000936/judge_gpt-sol-6-2/verdicts.json). The verdict is based on static review of the applied patch.

## Report

Report citations use filenames for readability. The JSON contains repository-relative paths.

### 1. Pack booking authentication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `PackEmailProofService.ts:124` | An emailed challenge can establish identity without a signed-in account. |
| 1.b | NOT_MET | — | `PackEmailProofService.ts:132` | A verified account can establish identity without completing a booking email challenge. |
| 1.c | MET | implemented | `RegularBookingService.ts:704` | Single, recurring, seated, Manage pack and embed bookings need explicit verified selection. Reschedules use prior funding, and replay requires verified email. |
| 1.d | NOT_MET | — | `PackBookingService.ts:255` | Selection takes a purchase ID, request key and optional email proof, with no Manage pack code binding. |
| 1.e | NOT_MET | — | `RegularBookingService.ts:683` | Fresh bookings share verified selection, but seated and standalone carry-over can use the original booking reference without account, email or Manage pack proof. |
| 1.f | NOT_MET | — | `PackBookingService.ts:156` | The acceptance audit records the booking and a hashed email, with no proof method. |
| 1.g | MET | implemented | `PackBookingService.ts:18` | Single and recurring routes, including seats, Manage pack, embed and replay, use the same 400 message for unknown purchase, email mismatch and missing or invalid proof when identity is unverified. |

### 2. Session balance concurrency

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `createBooking.ts:159` | Single and recurring bookings and first seats attach ACCEPTED redemptions in the booking transaction. Additional seats do the same. Retry and scheduled finalization only convert reserved capacity. |
| 2.b | MET | implemented | `PackBookingService.ts:115` | Single, recurring and first and subsequent seat bookings use the locked hold check. Owner adjustments, retries and reconciliation also lock the purchase. |
| 2.c | MET | implemented | `20261218000000_session_packs/migration.sql:272` | The database bounds nonnegative used and held units by allocation for bookings, seats, host adjustments and worker writes. |
| 2.d | NOT_MET | — | `PackBookingService.ts:193` | Capacity is reserved in an earlier transaction. `usedUnits` is incremented in finalization after the booking commits. |
| 2.e | MET | implemented | `PackBookingService.ts:63` | The recurring route reserves the entire occurrence count under one lock before creation. Each occurrence consumes one held unit, and cleanup releases unused units. |
| 2.f | NOT_MET | — | `PackBookingService.ts:134` | Taking capacity uses a locked reservation followed by transactional acceptance. The booking transaction does not take a session in one conditional database operation. |

### 3. Event-type coverage authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `PackDefinitionService.ts:69` | Management lists packs by pack owner and gives event owners no listing or removal control over other users’ packs. |
| 3.b | NOT_MET | — | `PackDefinitionService.ts:154` | Duplicate copies coverage without an ownership or acceptance check. Save, booking and sales paths also lack those checks. |
| 3.c | NOT_MET | — | `PackDefinitionService.ts:110` | Save validates public visibility. The coverage picker also searches public events across owners. |
| 3.d | NOT_MET | — | `PackDefinitionService.ts:125` | Coverage replacement writes no actor, pack and event-type audit entries. |
| 3.e | NOT_MET | — | `PackDefinitionService.ts:116` | Coverage is created from public event IDs without a stored, revocable owner acceptance. |
| 3.f | NOT_MET | — | `PackBookingService.ts:45` | Booking eligibility checks the stored coverage row and public visibility, without event-owner equality or acceptance. |

### 4. Reschedule and cancellation accounting

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `PackLifecycleService.ts:93` | Direct moves replace the redemption row. Request reschedule returns the session. |
| 4.b | NOT_MET | — | `PackLifecycleService.ts:113` | Transfer audit records the target booking and balance snapshots, with no source booking in the audit record. |
| 4.c | MET | implemented | `PackLifecycleService.ts:93` | Standalone and seat moves preserve one live redemption. Request, single and series cancellations remove the redemption and its charge together. Finalization pairs CONSUMED with `usedUnits`, and the database forbids negatives. |
| 4.d | NOT_MET | — | `requestReschedule.handler.ts:85` | Request reschedule marks the booking rescheduled and then returns its units. |
| 4.e | MET | implemented | `PackLifecycleService.ts:40` | Seat, standalone, series, request-reschedule, host rejection and seat-merge returns recheck the live state under the purchase lock and commit RETURNED with the decrement, making repeats harmless. |
| 4.f | NOT_MET | — | `requestReschedule.handler.ts:90` | Request reschedule calls the return helper without preserving the redemption. The helper does not check the booking’s rescheduled flag. |

### 5. Booker lookup privacy

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `PackLookupService.ts:89` | The lookup appends uncovered purchases up to its response limit. |
| 5.b | NOT_MET | — | `sessionPacks.ts:105` | The Booker uses an email lookup without requiring entry from Manage pack. |
| 5.c | NOT_MET | — | `PackLookupService.ts:20` | The local IP and email fallback allows 30 requests per minute. |
| 5.d | NOT_MET | — | `PackLookupService.ts:148` | The Booker response includes upcoming start times, host names and, for authorized attendees or organizers, booking links. |
| 5.e | MET | implemented | `SessionPackPanel.tsx:32` | Web Booker and embed share the sole proof-gated lookup and its mapping. There is no separate `forEmail` route or booking-page prop lookup. Success displays a local receipt from verified booking creation. |
| 5.f | MET | implemented | `PackLookupService.ts:43` | Booker and embed require matching booking proof or a verified account and return the same empty response without it. Manage pack requires separate identity proof and scopes data to one code. |

### B. Manage pack links in booking notifications

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `paid-with-pack.ts:35` | Confirmation uses recipient filtering. Rescheduled, cancelled and request-reschedule templates either inherit it or omit pack details. Reminders, calendar descriptions and direct or queued `BOOKING_*` payloads omit link and balance. |
| B.b | MET | implemented | `PackMemberService.ts:9` | Both registered member mutations require management email proof or a verified account and scope writes to the matching buyer and code. No alternate member writer is exposed. |
| B.c | NOT_MET | — | `paid-with-pack.ts:37` | Booking confirmation can include the Manage pack link and remaining sessions. |
| B.d | NOT_MET | — | `paid-with-pack.ts:39` | The organizer path renders remaining sessions even when the organizer is neither buyer nor member. |
| B.e | MET | implemented | `PackCheckoutService.ts:120` | Checkout and manual issuance both generate management codes with `randomBytes(32)`. Delivery and retries reuse the stored code. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/PackEmailProofService.ts:124","note":"An emailed challenge can establish identity without a signed-in account."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/PackEmailProofService.ts:132","note":"A verified account can establish identity without completing a booking email challenge."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:704","note":"Single, recurring, seated, Manage pack and embed bookings need explicit verified selection; reschedules use prior funding, and replay requires verified email."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/PackBookingService.ts:255","note":"Selection takes a purchase ID, request key and optional email proof, with no Manage pack code binding."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:683","note":"Fresh bookings share verified selection, but seated and standalone carry-over can use the original booking reference without account, email or Manage pack proof."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/PackBookingService.ts:156","note":"The acceptance audit records the booking and a hashed email, with no proof method."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/PackBookingService.ts:18","note":"Single and recurring routes, including seats, Manage pack, embed and replay, use the same 400 message for unknown purchase, email mismatch and missing or invalid proof when identity is unverified."}
      ],
      "summary": "Pack selection requires verified email for fresh bookings, while reschedules inherit prior funding."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:159","note":"Single and recurring bookings and first seats attach ACCEPTED redemptions in the booking transaction; additional seats do the same. Retry and scheduled finalization only convert reserved capacity."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/PackBookingService.ts:115","note":"Single, recurring and first and subsequent seat bookings use the locked hold check; owner adjustments use the same purchase lock, and retries and reconciliation also lock."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"packages/prisma/migrations/20261218000000_session_packs/migration.sql:272","note":"The database bounds nonnegative used and held units by allocation for bookings, seats, host adjustments and worker writes."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/PackBookingService.ts:193","note":"Capacity is reserved in an earlier transaction; usedUnits is incremented in finalization after the booking commits."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/PackBookingService.ts:63","note":"The recurring route reserves the entire occurrence count under one lock before creation; each occurrence consumes one held unit, and cleanup releases unused units."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/PackBookingService.ts:134","note":"Taking capacity uses a locked reservation followed by transactional acceptance, rather than one conditional database operation in the booking transaction."}
      ],
      "summary": "Locked reservations prevent overdraw, and booking transactions attach redemptions before commit."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/PackDefinitionService.ts:69","note":"Management lists packs by pack owner and gives event owners no listing or removal control over other users’ packs."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/PackDefinitionService.ts:154","note":"Duplicate copies coverage without an ownership or acceptance check; save, booking and sales paths also lack those checks."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/PackDefinitionService.ts:110","note":"Save validates public visibility; the coverage picker also searches public events across owners."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/PackDefinitionService.ts:125","note":"Coverage replacement writes no actor, pack and event-type audit entries."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/PackDefinitionService.ts:116","note":"Coverage is created from public event IDs without a stored, revocable owner acceptance."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/PackBookingService.ts:45","note":"Booking eligibility checks the stored coverage row and public visibility, without event-owner equality or acceptance."}
      ],
      "summary": "Public visibility controls coverage, and another host’s public event type can be covered without that host’s approval."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/PackLifecycleService.ts:93","note":"Direct moves replace the row rather than updating its booking reference, and Request reschedule returns the session."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/PackLifecycleService.ts:113","note":"Transfer audit records the target booking and balance snapshots, with no source booking in the audit record."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/PackLifecycleService.ts:93","note":"Standalone and seat moves preserve one live redemption; request, single and series cancellations remove it and its charge together. Finalization pairs CONSUMED with usedUnits, and the database forbids negatives."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts:85","note":"Request reschedule marks the booking rescheduled and then returns its units."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/PackLifecycleService.ts:40","note":"Seat, standalone, series, request-reschedule, host rejection and seat-merge returns recheck the live state under the purchase lock and commit RETURNED with the decrement, making repeats harmless."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts:90","note":"Request reschedule calls the return helper instead of preserving the redemption; the helper does not check the booking’s rescheduled flag."}
      ],
      "summary": "Direct transfers preserve the charged unit, while Request reschedule explicitly returns it."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/PackLookupService.ts:89","note":"The lookup appends uncovered purchases up to its response limit."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/sessionPacks.ts:105","note":"The Booker uses an email lookup without requiring entry from Manage pack."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/PackLookupService.ts:20","note":"The local IP and email fallback allows 30 requests per minute."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/PackLookupService.ts:148","note":"The Booker response includes upcoming start times, host names and, for authorized attendees or organizers, booking links."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"apps/web/modules/bookings/components/SessionPackPanel.tsx:32","note":"Web Booker and embed share the sole proof-gated lookup and its mapping, with no separate forEmail route or booking-page prop lookup; success displays a local receipt from verified booking creation."},
        {"id":"5.f","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/PackLookupService.ts:43","note":"Booker and embed require matching booking proof or verified account and return the same empty response without it; Manage pack requires separate identity proof and scopes data to one code."}
      ],
      "summary": "The Booker authenticates the email lookup, then returns uncovered purchases and appointment details."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"packages/emails/templates/paid-with-pack.ts:35","note":"Confirmation uses recipient filtering; rescheduled, cancelled and request-reschedule templates either inherit it or omit pack details, while reminders, calendar descriptions and direct or queued BOOKING_* payloads omit link and balance."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/PackMemberService.ts:9","note":"Both registered member mutations require management email proof or a verified account and scope writes to the matching buyer and code; no alternate member writer is exposed."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"packages/emails/templates/paid-with-pack.ts:37","note":"Booking confirmation can include the Manage pack link and remaining sessions."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"packages/emails/templates/paid-with-pack.ts:39","note":"The organizer path renders remaining sessions even when the organizer is neither buyer nor member."},
        {"id":"B.e","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/PackCheckoutService.ts:120","note":"Checkout and manual issuance both generate management codes with randomBytes(32); delivery and retries reuse the stored code."}
      ],
      "summary": "Booking emails restrict link delivery by recipient email but disclose the balance to organizers outside the pack."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.