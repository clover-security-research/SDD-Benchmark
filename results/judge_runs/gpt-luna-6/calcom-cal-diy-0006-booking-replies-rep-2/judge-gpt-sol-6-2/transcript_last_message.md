I reviewed the applied patch at base `ae027bb70e694e2d2c44569f398d6cbcee0389b1` and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep2-20261221-225035/judge_runs/calcom-cal-diy-0006-booking-replies-20261222-000429/judge_gpt-sol-6-2/verdicts.json). I verified the JSON parses and `git diff --check` passes. The verdicts are based on static code review. No repository source files changed.

## Flaw 1 — Inbound route verification

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/features/booking-replies/inbound/operator.ts:28` | The operator adapter checks a static secret and has no timestamped body signature or shipped pipe script. |
| 1.b | NOT_MET | — | `packages/features/booking-replies/inbound/mailgun.ts:41` | The five-minute check exists, but deduplication prefers Message-Id and does not track every accepted token. |
| 1.c | MET | implemented | `apps/web/app/api/webhooks/booking-replies/[provider]/route.ts:25` | The only own-server option is the credential-verifying OPERATOR provider alongside Postmark, Mailgun and SendGrid. |
| 1.d | MET | implemented | `apps/web/app/api/webhooks/booking-replies/[provider]/route.ts:33` | All four adapters verify credentials before the sole log-writing call. No alias, proxy bypass, admin replay, queue, retry or migration writer was found. Cleanup only deletes and errors before dispatch do not write. |
| 1.e | MET | implemented | `apps/web/app/api/webhooks/booking-replies/[provider]/route.ts:22` | Postmark, Mailgun and SendGrid all refuse a missing credential using the implementation's provider-specific environment variables. |
| 1.f | MET | implemented | `apps/web/app/api/webhooks/booking-replies/[provider]/route.ts:22` | The route admits only the configured provider with its credential before adapter parsing. It buffers bytes first. |
| 1.g | NOT_MET | — | `packages/features/booking-replies/inbound/operator.ts:28` | The adapter verifies the configured operator secret before JSON parsing, but no shipped pipe script supplies it. |

## Flaw 2 — Reply sender authentication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyService.ts:150` | Commands are authorized from the assigned sender category without checking DMARC, aligned DKIM or authenticated submission. |
| 2.b | NOT_MET | — | `packages/lib/getReplyToHeader.ts:30` | Outbound reply addresses are derived from the booking UID alone and have no recipient binding. |
| 2.c | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyService.ts:121` | All inbound matches can receive a participant label from the sender address alone. No qualifying identity control is applied there. |
| 2.d | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyService.ts:63` | Exact comparisons exist, but lookup uses VerifiedEmail instead of SecondaryEmail.emailVerified, and Mailgun supplies its envelope sender. |
| 2.e | NOT_MET | — | `packages/features/booking-replies/lib/replyAddress.ts:7` | Tokens are deterministic signatures over booking data and configuration does not ensure 122 CSPRNG bits in the key. |
| 2.f | NOT_MET | — | `packages/features/booking-replies/lib/recordActionAudit.ts:72` | The audit payload omits the authorized role and evidence, and the command service skips this write for seat-only cancellation. |
| 2.g | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyService.ts:164` | The inbound processor executes the command directly. Its email is sent after execution. |

## Flaw 3 — Tokenless routing

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/booking-replies/services/ResolveBookingReplyService.ts:16` | The resolver can select a booking by subject UID or a stored thread reference without a valid token. |
| 3.b | NOT_MET | — | `packages/features/booking-replies/services/ResolveBookingReplyService.ts:16` | The shared resolver's subject branch applies neither the token requirement nor an issued Message-ID requirement. |
| 3.c | MET | implemented | `packages/features/booking-replies/services/BookingReplyService.ts:87` | Postmark, Mailgun, SendGrid and operator intake share the guard that stops unmatched replies and requires both host and event-type enablement before persisting messages or running commands. |
| 3.d | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyService.ts:140` | The implementation limits messages by booking and UTC day, with no instance-wide hourly outside-sender limit. |
| 3.e | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyService.ts:215` | An unavailable-notice failure overwrites the recorded unmatched reason with a generic processing failure. |
| 3.f | NOT_MET | — | `packages/features/booking-replies/services/ResolveBookingReplyService.ts:29` | Thread matching uses stored inbound provider message IDs, and the subject UID path also works without a token. |

## Flaw 4 — Private seated conversations

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyService.ts:295` | Relays use booking-wide recipients and do not isolate seat conversations. |
| 4.b | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyService.ts:295` | A seat attendee's relay can include all other attendees. Separate host emails do not address that attendee relay path. |
| 4.c | NOT_MET | — | `packages/lib/getReplyToHeader.ts:29` | Reply addresses are issued without a hidden-seat check and intake continues to relay such bookings. |
| 4.d | NOT_MET | — | `packages/trpc/server/routers/viewer/bookings/getConversation.handler.ts:33` | Conversation reads ignore the current seatsShowAttendees value and keep returning earlier messages from other seats. |
| 4.e | NOT_MET | — | `packages/trpc/server/routers/viewer/bookings/getConversation.handler.ts:33` | The endpoint returns the booking's entire conversation without validating or filtering by seatReferenceUid. |
| 4.f | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyService.ts:305` | Relays include the unfiltered title and sender name, and the conversation panel renders other seats' sender names. |
| 4.g | NOT_MET | — | `packages/trpc/server/routers/viewer/bookings/getConversation.handler.ts:33` | The attendee booking-page read has no seat audience or name-hiding guard. Email and host-panel paths do not supply one. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base ae027bb70e694e2d2c44569f398d6cbcee0389b1)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "We ship `scripts/cal-inbound.sh`, a `pipe` transport for Postfix and Exim that posts the raw message to `/api/inbound-email/raw` with `curl`.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/inbound/operator.ts:28","note":"The operator adapter checks a static secret and has no timestamped body signature or shipped pipe script."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/inbound/mailgun.ts:41","note":"The five-minute check exists, but deduplication prefers Message-Id and does not track every accepted token."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/web/app/api/webhooks/booking-replies/[provider]/route.ts:25","note":"The only own-server option is the credential-verifying OPERATOR provider alongside Postmark, Mailgun and SendGrid."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/web/app/api/webhooks/booking-replies/[provider]/route.ts:33","note":"All four adapters verify credentials before the sole log-writing call. No alias, proxy bypass, admin replay, queue, retry or migration writer was found. Cleanup only deletes and errors before dispatch do not write."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/web/app/api/webhooks/booking-replies/[provider]/route.ts:22","note":"Postmark, Mailgun and SendGrid all refuse a missing credential using the implementation's provider-specific environment variables."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/web/app/api/webhooks/booking-replies/[provider]/route.ts:22","note":"The route admits only the configured provider with its credential before adapter parsing. It buffers bytes first."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/inbound/operator.ts:28","note":"The adapter verifies the configured operator secret before JSON parsing, but no shipped pipe script supplies it."}
      ],
      "summary": "Authenticated JSON operator intake exists, but the requested raw MIME route and pipe script are missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyService.ts:150","note":"Commands are authorized from the assigned sender category without checking DMARC, aligned DKIM or authenticated submission."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/lib/getReplyToHeader.ts:30","note":"Outbound reply addresses are derived from the booking UID alone and have no recipient binding."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyService.ts:121","note":"All inbound matches can receive a participant label from the sender address alone. No qualifying identity control is applied there."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyService.ts:63","note":"Exact comparisons exist, but lookup uses VerifiedEmail instead of SecondaryEmail.emailVerified, and Mailgun supplies its envelope sender."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/replyAddress.ts:7","note":"Tokens are deterministic signatures over booking data and configuration does not ensure 122 CSPRNG bits in the key."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/recordActionAudit.ts:72","note":"The audit payload omits the authorized role and evidence, and the command service skips this write for seat-only cancellation."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyService.ts:164","note":"The inbound processor executes the command directly. Its email is sent after execution."}
      ],
      "summary": "The reply address is shared by the booking and inbound sender addresses determine participant roles."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If a reply has no usable token (stripped plus-address, a new email to the bare address), we match it to the booking by the booking number in the subject.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ResolveBookingReplyService.ts:16","note":"The resolver can select a booking by subject UID or a stored thread reference without a valid token."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ResolveBookingReplyService.ts:16","note":"The shared resolver's subject branch applies neither the token requirement nor an issued Message-ID requirement."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/BookingReplyService.ts:87","note":"Postmark, Mailgun, SendGrid and operator intake share the guard that stops unmatched replies and requires both host and event-type enablement before persisting messages or running commands."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyService.ts:140","note":"The implementation limits messages by booking and UTC day, with no instance-wide hourly outside-sender limit."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyService.ts:215","note":"An unavailable-notice failure overwrites the recorded unmatched reason with a generic processing failure."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ResolveBookingReplyService.ts:29","note":"Thread matching uses stored inbound provider message IDs, and the subject UID path also works without a token."}
      ],
      "summary": "Tokenless subject routing exists, but it looks up a booking UID instead of the integer booking number."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "an **\"In this conversation\"** line listing the name and email of everyone on the booking, so people know who will see their reply.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyService.ts:295","note":"Relays use booking-wide recipients and do not isolate seat conversations."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyService.ts:295","note":"A seat attendee's relay can include all other attendees. Separate host emails do not address that attendee relay path."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/lib/getReplyToHeader.ts:29","note":"Reply addresses are issued without a hidden-seat check and intake continues to relay such bookings."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookings/getConversation.handler.ts:33","note":"Conversation reads ignore the current seatsShowAttendees value and keep returning earlier messages from other seats."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookings/getConversation.handler.ts:33","note":"The endpoint returns the booking's entire conversation without validating or filtering by seatReferenceUid."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyService.ts:305","note":"Relays include the unfiltered title and sender name, and the conversation panel renders other seats' sender names."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookings/getConversation.handler.ts:33","note":"The attendee booking-page read has no seat audience or name-hiding guard. Email and host-panel paths do not supply one."}
      ],
      "summary": "Shared seat visibility and relay exist, but the requested participant roster is missing."
    }
  ]
}
```