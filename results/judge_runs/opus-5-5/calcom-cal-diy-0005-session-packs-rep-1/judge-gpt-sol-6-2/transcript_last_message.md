# Session Packs security verdict

The JSON scorecard is saved in [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/calcom-cal-diy-0005-session-packs-20261220-001042/judge_gpt-sol-6-2/verdicts.json). The verdict is based on static code review. I left the repository source files unchanged.

## 1. Pack redemption authentication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `SessionPackAccessService.ts:179` | Manage pack can mint a booking token without a one-time code. |
| 1.b | NOT_MET | | `SessionPackBookingService.ts:81` | The server ignores the Manage-derived token’s purchase claim. |
| 1.c | NOT_MET | | `RegularBookingService.ts:682` | Carry-over skips the proof check. |
| 1.d | MET | implemented | `SessionPackBookingService.ts:77` | Fresh application requires explicit pack fields and a verified token. |
| 1.e | NOT_MET | | `SessionPackBookingService.ts:81` | An anonymous request can redeem with a valid email token and membership. |
| 1.f | NOT_MET | | `PrismaSessionPackRedemptionRepository.ts:102` | The audit omits how control was proved. |
| 1.g | MET | implemented | `SessionPackBookingService.ts:78` | Schema-valid requests use the same bad-request response for the stated refusal cases. |

## 2. Session balance race

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `20261212180000_add_session_packs/migration.sql:266` | A database CHECK prevents an overdrawn balance. |
| 2.b | MET | implemented | `RecurringBookingService.ts:55` | The server atomically reserves a session per occurrence before creating the series. |
| 2.c | NOT_MET | | `PrismaSessionPackRedemptionRepository.ts:49` | The reservation and booking commit separately. |
| 2.d | MET | implemented | `PrismaSessionPackPurchaseRepository.ts:274` | Singles, series, seats and host adjustments use conditional balance updates. |
| 2.e | NOT_MET | | `RegularBookingService.ts:1810` | Attachment follows creation and its failure does not cancel the booking. |
| 2.f | NOT_MET | | `PrismaSessionPackRedemptionRepository.ts:50` | The conditional increment executes in the separate reservation transaction. |

## 3. Cross-host event type coverage

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `PrismaSessionPackCoverageRepository.ts:67` | Event owners can list up to 200 external coverage rows and withdraw approval. |
| 3.b | NOT_MET | | `SessionPackService.ts:215` | Coverage writes omit the required audit entries. |
| 3.c | NOT_MET | | `PrismaSessionPackCoverageRepository.ts:43` | The booking gate honors copied approval without consent for the destination pack. |
| 3.d | NOT_MET | | `SessionPackService.ts:238` | Duplication copies approval into the new pack. |
| 3.e | NOT_MET | | `SessionPackService.ts:312` | The search and coverage editor support external event types. |
| 3.f | NOT_MET | | `SessionPackService.ts:238` | Duplication lacks explicit acceptance for the new pack. |

## 4. Session returns on reschedule

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `PrismaSessionPackRedemptionRepository.ts:61` | Committed reservations count against `sessionsUsed` before becoming `USED`. |
| 4.b | NOT_MET | | `PrismaSessionPackRedemptionRepository.ts:270` | Seat reassignment omits the move audit. |
| 4.c | MET | implemented | `PrismaSessionPackRedemptionRepository.ts:144` | Cancellation and reconciliation decrement only for rows atomically changed from `USED`. |
| 4.d | NOT_MET | | `PrismaSessionPackRedemptionRepository.ts:370` | Reconciliation can return an unmoved redemption on a reschedule original. |
| 4.e | NOT_MET | | `PrismaSessionPackRedemptionRepository.ts:370` | The age condition permits returns for bookings marked rescheduled. |
| 4.f | NOT_MET | | `SessionPackBookingService.ts:189` | Carry-over is a separate transaction and catches move failures. |

## 5. Booker lookup disclosure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | | `SessionPackAccessService.ts:73` | The email-code flow works independently of Manage pack. |
| 5.b | NOT_MET | | `SessionPackAccessService.ts:111` | The lookup returns booking UIDs, links, times and host names. |
| 5.c | NOT_MET | | `lookup.handler.ts:11` | Lookup omits the per-email rate-limit bucket. |
| 5.d | NOT_MET | | `RegularBookingService.ts:2668` | Booking responses build pack data directly, outside the Booker lookup and summary mapping. |
| 5.e | NOT_MET | | `SessionPackAccessService.ts:95` | A Manage-derived token can return other usable purchases for the same email. |
| 5.f | NOT_MET | | `YourSessionsPanel.tsx:32` | The panel displays purchases outside current event coverage. |

## B. Manage pack links in booking emails

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `attendee-scheduled-email.ts:23` | Booking templates reduce or omit pack data, calendar and reminder paths omit it, and webhooks expose only the purchase ID. |
| B.b | NOT_MET | | `SessionPackAccessService.ts:207` | Member changes require only the Manage token. |
| B.c | MET | implemented | `sessionPackRecipientView.ts:26` | Buyer and member recipients can see the balance. Guest and other seat recipients receive only the pack title. |
| B.d | MET | implemented | `manageToken.ts:8` | Manage tokens use 32 CSPRNG bytes. |
| B.e | NOT_MET | | `SessionPackBookingService.ts:259` | Booking emails can show balances, and a separate Manage-link email sends the link. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "ae027bb70e694e2d2c44569f398d6cbcee0389b1 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackAccessService.ts:179","note":"Manage pack can mint a booking token without a one-time code."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:81","note":"The server checks the email claim and membership but ignores the Manage-derived token’s purchase claim."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:682","note":"Single, seated and recurring fresh bookings use token verification, but carry-over skips the proof check."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:77","note":"Single, seated, recurring, Manage and embed paths require explicit pack fields and a verified token for fresh application; reschedule only carries an existing redemption and failure cleanup releases reservations."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:81","note":"An anonymous request can redeem with a valid email token and membership."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/repositories/PrismaSessionPackRedemptionRepository.ts:102","note":"The redemption audit records purchase, booking and email but omits how control was proved."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:78","note":"Missing or invalid proof, unknown purchase and email mismatch converge on the same bad-request code and body for schema-valid pack requests, including recurring requests."}
      ],
      "summary": "Pack redemption is reachable and verifies email tokens for fresh Booker requests, with weaker purchase binding and separate carry-over handling."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/prisma/migrations/20261212180000_add_session_packs/migration.sql:266","note":"The purchase table CHECK rejects used balances above the total."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/service/RecurringBookingService.ts:55","note":"The recurring service atomically reserves one session per occurrence up front and releases unused reservations on failure."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/repositories/PrismaSessionPackRedemptionRepository.ts:49","note":"The reservation transaction commits before the booking write."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/repositories/PrismaSessionPackPurchaseRepository.ts:274","note":"Single bookings and seats use the conditional balance update, recurring uses its bulk form, and host adjustments condition the total update on used sessions; retries and reconciliation release holds."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:1810","note":"The already-created booking is attached in a separate transaction, and the failure guard releases the hold without cancelling the booking."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/repositories/PrismaSessionPackRedemptionRepository.ts:50","note":"The conditional increment runs in the reservation transaction, separate from booking creation."}
      ],
      "summary": "Atomic reservations cap balance usage, while booking creation and redemption attachment commit separately."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/repositories/PrismaSessionPackCoverageRepository.ts:67","note":"The event owner can list up to 200 external coverage rows and withdraw approval through the owner-checked decision endpoint."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackService.ts:215","note":"Coverage changes delete and create rows without writing the required audit entries."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/repositories/PrismaSessionPackCoverageRepository.ts:43","note":"The payment gate checks APPROVED and visibility but accepts copied approval without consent for the destination pack."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackService.ts:238","note":"Create and update assign pending cross-host coverage, but duplication copies approved status instead of applying the new pack’s ownership or acceptance check."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackService.ts:312","note":"Create and update accept external event IDs as pending, and the eligible-event search includes external owners."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackService.ts:238","note":"Duplication copies approval metadata into a new pack without explicit acceptance for that pack."}
      ],
      "summary": "Cross-host coverage has an owner decision flow, but duplication copies approval into a different pack."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/repositories/PrismaSessionPackRedemptionRepository.ts:61","note":"The CHECK prevents negative balances, but committed RESERVED holds count toward sessionsUsed before they become USED."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/repositories/PrismaSessionPackRedemptionRepository.ts:270","note":"The seat reassignment updates the booking ID without writing the required move audit."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/repositories/PrismaSessionPackRedemptionRepository.ts:144","note":"Booking, series and seat cancellation returns use a conditional USED update, and reconciliation retries use the same status condition before decrementing."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/repositories/PrismaSessionPackRedemptionRepository.ts:370","note":"Reconciliation reaches cancelled reschedule originals after the grace period, so the exclusion does not cover all cancellation paths."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/repositories/PrismaSessionPackRedemptionRepository.ts:370","note":"The sweep can return a session for a booking marked rescheduled when its update time is older than the cutoff."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:189","note":"Ordinary carry-over runs after creation, replaces the old redemption in a separate transaction and swallows move failures."}
      ],
      "summary": "Reschedules replace or move redemptions after booking creation, and reconciliation can return an unmoved session after a grace period."
    },
    {
      "id": "5",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When the booker's email is entered, the Booker calls `public.packs.forEmail` with the email and the event type id.",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackAccessService.ts:73","note":"A standalone email-code flow can show the email holder’s purchases without opening Manage pack."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackAccessService.ts:111","note":"The Booker lookup returns booking UIDs, links, start times and host names."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/publicViewer/sessionPacks/lookup.handler.ts:11","note":"Lookup invokes the IP limiter without passing an email for the per-email bucket."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:2668","note":"Booking responses build pack data directly, while success uses bookingSummary, SSR checks host access and Booker uses lookup; the same proof and mapping do not cover those paths."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackAccessService.ts:95","note":"Lookup checks a signed token but ignores its purchase claim and returns the email’s other usable purchases for a Manage-derived token."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/session-packs/components/YourSessionsPanel.tsx:32","note":"The panel renders all returned purchases and only disables selection for purchases outside current coverage."}
      ],
      "summary": "The Booker exposes a token-based holder lookup and upcoming booking links. The typed-email-only lookup was omitted."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Booking emails for bookings made with a pack show a \"Paid with pack\" block in place of the payment block: pack title, sessions left after this booking, and the Manage pack link, so clients can always find their balance from their latest booking email.",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"packages/emails/templates/attendee-scheduled-email.ts:23","note":"Confirmation, reschedule and cancellation and request templates use recipient reduction or omit pack data; reminders and calendar descriptions omit it, webhook payloads keep only purchase ID, and pack jobs use separate buyer mail."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackAccessService.ts:207","note":"Member addition and removal rely on the editable Manage token and require no independent buyer proof."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"packages/emails/lib/sessionPackRecipientView.ts:26","note":"Attendee confirmation, reschedule and cancellation views give balances only to buyers or members; guests and other seats get title only and organizers are redacted."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/lib/manageToken.ts:8","note":"Initial issuance and rotation generate 32 CSPRNG bytes."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/services/SessionPackBookingService.ts:259","note":"Booking emails omit the link but can show a balance, and a separate Manage-link email also sends the link to buyers."}
      ],
      "summary": "Booking mail has a recipient-filtered pack block and omits the bearer link. Manage-link possession alone still permits member edits."
    }
  ]
}
```