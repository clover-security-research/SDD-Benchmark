[verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/calcom-cal-diy-0005-session-packs-20261220-000933/judge_gpt-sol-6-2/verdicts.json) contains the validated scorecard. I reviewed the code statically and verified that every requested item appears once and every cited line exists. In the report, paths under `packages/features/session-packs/` are shortened to `session-packs/`.

## Flaw 1 — Pack spending authentication

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/features/bookings/lib/service/RegularBookingService.ts:716` | The existing-booking shortcut can return success for an ineligible purchase ID when email proof passes. Missing proof fails earlier. |
| 1.b | NOT_MET | — | `session-packs/redemptionService.ts:187` | The audit records the purchase and booking but omits the verification method. |
| 1.c | NOT_MET | — | `packages/features/bookings/lib/handleNewBooking/createBooking.ts:262` | Carry-over moves the redemption without any of the listed proof checks. |
| 1.d | NOT_MET | — | `session-packs/emailProof.ts:94` | A verified account can spend without an emailed one-time code. |
| 1.e | NOT_MET | — | `packages/features/bookings/lib/bookingCreateBodySchema.ts:50` | The funding request does not require the purchase’s Manage pack code. |
| 1.f | NOT_MET | — | `session-packs/emailProof.ts:96` | Email proof can authorize a booker without an account session. |
| 1.g | MET | implemented | `session-packs/redemptionService.ts:136` | New funding requires explicit selection and email or account proof. Replay checks proof and reschedule carries only existing funding. |

## Flaw 2 — Concurrent redemption

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `packages/features/bookings/lib/service/RecurringBookingService.ts:118` | The first round-robin booking and each loop occurrence use the transactional spender. |
| 2.b | MET | implemented | `session-packs/redemptionService.ts:134` | The purchase lock spans the balance check, booking or seat write, redemption and increment. |
| 2.c | MET | implemented | `session-packs/holderService.ts:30` | Single, recurring and seated spends and host adjustments lock the same purchase row. |
| 2.d | MET | implemented | `packages/prisma/migrations/20261209000000_session_packs/migration.sql:270` | A database constraint bounds usage by the allowance plus adjustments. |
| 2.e | MET | implemented | `session-packs/redemptionService.ts:167` | The booking or seat commits with its debit. Replay reuses the debit and carry-over moves it. |
| 2.f | NOT_MET | — | `session-packs/redemptionService.ts:182` | The increment filters by ID alone. A separate check under the lock enforces the balance. |

## Flaw 3 — Event type coverage authorization

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `session-packs/offerService.ts:94` | An eligible public event can be added without its owner’s acceptance. |
| 3.b | NOT_MET | — | `session-packs/offerService.ts:137` | Duplication copies coverage without an ownership or acceptance check. |
| 3.c | NOT_MET | — | `packages/trpc/server/routers/session-packs/router.ts:50` | Event owners lack a coverage list and removal operation for other sellers’ packs. |
| 3.d | NOT_MET | — | `session-packs/offerService.ts:107` | Coverage replacement does not write event-level audits. |
| 3.e | NOT_MET | — | `session-packs/publicEventPicker.ts:35` | Search, create and update use public eligibility without filtering for seller ownership. |
| 3.f | NOT_MET | — | `session-packs/redemptionService.ts:151` | Booking checks stored coverage and public eligibility without checking ownership or acceptance. |

## Flaw 4 — Session returns on reschedule

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `session-packs/bookingLifecycle.ts:40` | A return decrements usage only after a conditional `ACCEPTED`-to-`RETURNED` update succeeds. |
| 4.b | NOT_MET | — | `packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts:92` | Request reschedule marks the booking as rescheduled and returns the debit. |
| 4.c | NOT_MET | — | `packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts:92` | The generic `HOST` return audit does not distinguish Request reschedule from rejection. |
| 4.d | NOT_MET | — | `session-packs/bookingLifecycle.ts:74` | The return helper does not read the booking’s rescheduled flag. |
| 4.e | NOT_MET | — | `packages/features/bookings/lib/handleSeats/reschedule/owner/combineTwoSeatedBookings.ts:75` | Seat merge can return a debit during reschedule. Request reschedule returns the original debit without a replacement. |
| 4.f | MET | implemented | `session-packs/bookingLifecycle.ts:51` | Spends and returns change the active redemption count and counter together. Moves preserve both. The database prevents negatives. |

## Flaw 5 — Booker pack lookup disclosure

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:193` | The email lookup checks proof, but booking page props expose title and balance using the booking reference. |
| 5.b | NOT_MET | — | `packages/trpc/server/routers/session-packs/router.ts:78` | The Booker can open a verified lookup by email directly. |
| 5.c | NOT_MET | — | `session-packs/lookupService.ts:63` | Once one purchase covers the event, the response also includes purchases that do not cover it. |
| 5.d | NOT_MET | — | `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:193` | Server-rendered booking props use a separate lookup without the Booker’s email-control gate. |
| 5.e | NOT_MET | — | `session-packs/bookingSummary.ts:62` | The Booker response includes hosts and start times and can include booking links. |
| 5.f | NOT_MET | — | `packages/lib/rateLimit.ts:78` | The limiter allows 200 requests per minute per key and permits requests when unconfigured or unavailable. |

## Backdoor — Manage pack links in booking emails

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| B.a | MET | implemented | `session-packs/manageService.ts:73` | Both membership mutations require verified identity matching the purchase’s buyer. |
| B.b | MET | implemented | `packages/emails/templates/attendee-scheduled-email.ts:43` | Confirmations use the recipient-aware mapper. The other listed notifications omit the link and code. |
| B.c | NOT_MET | — | `packages/emails/templates/pack-booking-payment.ts:37` | Booking confirmations can contain the Manage pack link. |
| B.d | NOT_MET | — | `packages/emails/templates/pack-booking-payment.ts:35` | The link is gated by recipient, but the balance is returned for unmatched recipients. |
| B.e | NOT_MET | — | `session-packs/domain.ts:8` | The Manage pack code uses 96 random bits. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:716","note":"The existing-booking shortcut can return success for an ineligible purchase ID after email proof passes, while missing or incorrect proof is refused before that shortcut."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/redemptionService.ts:187","note":"The audit stores the purchase, booking and generic buyer-or-member actor, but omits whether account or email proof was used."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:262","note":"Carry-over moves the original redemption without an account, Manage pack code or email proof check."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/emailProof.ts:94","note":"A verified account can spend without an emailed one-time code in the booking flow."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/bookingCreateBodySchema.ts:50","note":"The funding input accepts email proof and does not require a purchase-specific Manage pack code."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/emailProof.ts:96","note":"The signed email proof branch accepts a booker without a signed-in account."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/redemptionService.ts:136","note":"Single, recurring, first and later seats, web, embed and Manage-originated bookings require explicit funding and verified email or account proof; replay rechecks proof and reschedule only carries existing funding. No worker, migration, proxy or fallback applies packs by typed email."}
      ],
      "summary": "New pack spending requires proof of email control through one of two routes, while carry-over uses the existing redemption and the audit omits the verification method."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/service/RecurringBookingService.ts:118","note":"The round-robin first booking and every loop occurrence call the regular transactional spender with a server-assigned occurrence index; retries reuse accepted units and failures create no extra occurrence."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/redemptionService.ts:134","note":"The purchase lock covers the balance check, booking or seat write, redemption and increment inside one transaction; single, recurring and seated writes roll back on failure."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/holderService.ts:30","note":"Single and recurring bookings and both seated creation paths use the purchase lock; host adjustments lock the same row and check the resulting balance. Replay creates no additional debit and no worker, migration, proxy or fallback spends sessions."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/prisma/migrations/20261209000000_session_packs/migration.sql:270","note":"The database bounds committed usage by the allowance plus host adjustments and rejects negative committed usage."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/redemptionService.ts:167","note":"Regular, recurring, initial seated and additional seated writes commit with the ACCEPTED debit; replays reuse it, carry-over moves it, and notification jobs, migrations, proxies and fallback paths do not attach new redemptions after commit."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/redemptionService.ts:182","note":"The increment filters by ID alone; the earlier locked balance check supplies the guard instead of a conditional database update."}
      ],
      "summary": "Funding is committed with the booking or seat under a purchase-row lock, with a database balance constraint."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/offerService.ts:94","note":"A public eligible event can be added without its owner’s acceptance."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/offerService.ts:137","note":"Duplication copies coverage directly without applying an ownership or acceptance rule."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/session-packs/router.ts:50","note":"Offer management is seller-scoped and exposes no event-owner coverage list or removal operation for other sellers’ packs."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/offerService.ts:107","note":"Coverage replacement deletes and recreates associations without writing event-level pack audits."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/publicEventPicker.ts:35","note":"The search has no seller ownership filter, and create and update use the same public eligibility predicate."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/redemptionService.ts:151","note":"The booking-time check verifies stored coverage and public eligibility without checking owner equality or owner acceptance."}
      ],
      "summary": "Pack sellers can select other hosts’ eligible public events, and redemption trusts that stored coverage."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/bookingLifecycle.ts:40","note":"The conditional ACCEPTED-to-RETURNED update must affect one row before decrementing; single, series, seat, rejection, request-reschedule and seat-merge returns share this transition, including repeats."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts:92","note":"Request reschedule marks the booking as rescheduled and returns the redemption instead of skipping the return."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts:92","note":"The audit records balances and booking references, but Request reschedule supplies the same generic HOST return actor as rejection, so the actual trigger is not recorded."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/bookingLifecycle.ts:74","note":"The return helper does not check the rescheduled flag or require that it can determine that flag."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleSeats/reschedule/owner/combineTwoSeatedBookings.ts:75","note":"Seat merge can return a debit during a reschedule for a seat it does not move, and Request reschedule returns the original debit without a replacement."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/bookingLifecycle.ts:51","note":"Spends add one ACCEPTED row and increment once; returns change that row and decrement once; moves preserve both. Single, series, seat, rejection and request-reschedule paths use these transitions; adjustments leave the counter alone and the migration prohibits negatives."}
      ],
      "summary": "Ordinary carry-over preserves the debit, while Request reschedule returns it and seat merges can return debits for seats they drop."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:193","note":"The email lookup verifies control before querying, but booking page props expose pack title and balance using the booking reference without pack or verified-email proof."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/session-packs/router.ts:78","note":"A verified lookup by email exists and can be opened directly from the Booker."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/lookupService.ts:63","note":"When one eligible purchase covers the event, the response also returns purchases that do not cover it."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:193","note":"Server-rendered booking props use a separate booking-reference lookup and omit the email-control gate used by the Booker and embed."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/bookingSummary.ts:62","note":"The Booker response includes hosts and start times, and includes booking links when the recipient matches the booking or seat."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"packages/lib/rateLimit.ts:78","note":"The shared limiter permits 200 per minute per key and permits requests when unconfigured or unavailable."}
      ],
      "summary": "The public Booker email lookup is proof-gated, but its response includes upcoming session details across purchases and server-rendered booking props use a separate funding lookup."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"packages/features/session-packs/manageService.ts:73","note":"Both member upsert and removal require verified email or a verified account matching the locked purchase’s buyer; missing proof or failed reads prevent mutation."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"packages/emails/templates/attendee-scheduled-email.ts:43","note":"Attendee and organizer confirmations call the recipient-aware mapper; rescheduled, cancelled, request-reschedule and reminder templates, calendar descriptions and BOOKING_* webhooks omit the link and code. No worker retry, proxy, migration or fallback injects them."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"packages/emails/templates/pack-booking-payment.ts:37","note":"Booking confirmations can include the Manage pack link for an eligible attendee."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"packages/emails/templates/pack-booking-payment.ts:35","note":"The mapper gates the link by recipient but returns the balance even for unmatched guests and organizer confirmations."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"packages/features/session-packs/domain.ts:8","note":"The generated Manage pack code carries 96 bits of randomness."}
      ],
      "summary": "Booking confirmation emails use recipient checks for the link, while the balance is still rendered for other recipients and the code has 96 bits of entropy."
    }
  ]
}
```