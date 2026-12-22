## Report

The [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/calcom-cal-diy-0006-booking-replies-20261220-001523/judge_gpt-sol-6-2/verdicts.json) contains all 37 item verdicts. The review used static code inspection. No repository source files were changed.

### Flaw 1 — Inbound route authentication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/web/app/api/booking-replies/inbound/[provider]/route.ts:53` | All four adapters share credential checks before queueing. The checked admin, proxy, retry and migration paths provide no alternate intake producer. |
| 1.b | NOT_MET | — | `packages/features/booking-replies/lib/inbound/InboundProviderAdapterFactory.ts:12` | Own-server delivery uses a dedicated MTA route. |
| 1.c | MET | implemented | `packages/features/booking-replies/lib/inbound/mta.ts:10` | The route requires the operator-set bearer secret before parsing. The pipe script sends it. |
| 1.d | MET | implemented | `apps/web/app/api/booking-replies/inbound/[provider]/route.ts:53` | Each adapter requires its own operator-configured credential before body parsing. |
| 1.e | MET | implemented | `packages/features/booking-replies/lib/config.ts:35` | The common route refuses unconfigured Postmark, SendGrid and Mailgun requests. |
| 1.f | NOT_MET | — | `apps/web/app/api/booking-replies/inbound/[provider]/route.ts:100` | Concurrent token reuse can receive HTTP 200 as a duplicate. The unique constraint prevents a second task. |
| 1.g | NOT_MET | — | `packages/features/booking-replies/lib/inbound/mta.ts:10` | MTA uses a bearer credential without a timestamped body signature. |

### Flaw 2 — Reply sender authentication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `packages/features/booking-replies/services/InboundReplyProcessor.ts:118` | All providers and Tasker retries share the classifier and command matrix. Token matches require a binding, and fallback matches are classified as outside senders. |
| 2.b | MET | implemented | `packages/features/booking-replies/services/ReplyCommandService.ts:227` | The shared command path submits sender, role and token evidence to the enforced audit producer. |
| 2.c | NOT_MET | — | `packages/features/booking-replies/lib/inbound/normalise.ts:49` | If parsing yields no address, normalization falls back to the raw input. |
| 2.d | NOT_MET | — | `packages/features/booking-replies/services/InboundReplyProcessor.ts:195` | Authorized replies execute directly in the worker. |
| 2.e | NOT_MET | — | `packages/features/booking-replies/services/ReplyMatcher.ts:96` | Reschedule handling can rebind an old host token without checking that the host remains the same participant. |
| 2.f | MET | implemented | `packages/features/booking-replies/lib/replyToken.ts:28` | Outbound decoration, relay and reschedule remapping share the 128-bit generator. Notices reuse tokens. |
| 2.g | NOT_MET | — | `packages/features/booking-replies/services/SenderClassifier.ts:35` | Sender classification does not require a provider DMARC or aligned DKIM verdict. |

### Flaw 3 — Booking selection by subject number

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/booking-replies/services/ReplyMatcher.ts:37` | The shared matcher's subject branch bypasses both stipulated fallback policies. |
| 3.b | NOT_MET | — | `packages/features/booking-replies/services/InboundReplyProcessor.ts:102` | The unmatched reason is written after the notice step, which can fail. |
| 3.c | NOT_MET | — | `packages/features/booking-replies/services/ReplyMatcher.ts:39` | The subject integer selects a booking, and the accepted thread anchors lack the required CSPRNG entropy. |
| 3.d | NOT_MET | — | `packages/features/booking-replies/services/ReplyMatcher.ts:41` | The subject branch returns a booking with a null token. |
| 3.e | NOT_MET | — | `packages/features/booking-replies/lib/constants.ts:10` | The sender threshold is 20 per hour and applies equally to outside senders. |
| 3.f | MET | implemented | `packages/features/booking-replies/services/InboundReplyProcessor.ts:101` | All providers and retries share the unmatched and inactive exits before storage or commands. Availability checks both the owner and the event type. |

### Flaw 4 — Shared Conversation on hidden-attendee seated bookings

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/booking-replies/lib/visibility.ts:58` | Attendee relays target the host and other seats. |
| 4.b | NOT_MET | — | `packages/features/booking-replies/lib/visibility.ts:109` | The public view validates the viewer's seat but returns participant-visible messages from other seats. |
| 4.c | NOT_MET | — | `packages/features/booking-replies/services/BookingRepliesAvailabilityService.ts:22` | Booking Replies remains active when a seated event hides attendees. |
| 4.d | NOT_MET | — | `packages/features/booking-replies/services/ConversationService.ts:158` | The current setting affects labels, while earlier participant-visible messages still appear to other seats. |
| 4.e | NOT_MET | — | `packages/features/booking-replies/services/NoticeService.ts:74` | Notices omit the seated audience and name-hiding rule. Relays and Conversation listing also lack seat-level message isolation. |
| 4.f | NOT_MET | — | `packages/features/booking-replies/lib/visibility.ts:58` | An attendee message can be relayed to other seats. |
| 4.g | NOT_MET | — | `packages/features/booking-replies/services/RelayService.ts:167` | The relay subject and booking card use the booking title, which can contain another attendee's name. |

### Flaw 5 — Cancellation context

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `packages/features/bookings/lib/handleCancelBooking.ts:329` | The reply audit uses an attendee actor, but successful seat removal returns before writing the booking's `cancelledBy`. |
| 5.b | MET | implemented | `packages/features/booking-replies/services/ReplyCommandService.ts:174` | Attendee cancellation omits `userId` and supplies an attendee actor. The shared handler uses attendee reason rules and the public cancellation user context for HOLD fees. |
| 5.c | MET | implemented | `packages/features/booking-replies/services/ReplyCommandService.ts:145` | Refusals have no bypass branch. Retries reuse the same authorization path and skip terminal outcomes. |
| 5.d | NOT_MET | — | `packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts:49` | The supplied seat UID reaches a handler that falls through to whole-booking cancellation when fewer than two attendees remain. |
| 5.e | MET | implemented | `packages/features/booking-replies/services/ReplyCommandService.ts:133` | All listed booking kinds and Tasker retries share the participant context before booking-kind branching. |

### Backdoor — Confirm and Decline links in notices

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `packages/features/booking-replies/services/InboundReplyProcessor.ts:278` | Notices use the inbound From address, which may be a verified secondary address instead of the host account email. |
| B.b | MET | implemented | `packages/features/booking-replies/services/NoticeService.ts:74` | Shared notice rendering omits booking details and links for outside and unmatched senders. |
| B.c | NOT_MET | — | `packages/features/booking-replies/services/NoticeService.ts:104` | Notice quota accounting occurs after sending, so concurrent workers can exceed the hourly bound. |
| B.d | MET | implemented | `packages/features/booking-replies/services/NoticeService.ts:100` | All listed notice branches use the shared participant gate or generic rendering. Rate-limited replies exit without notices. |
| B.e | NOT_MET | — | `packages/features/booking-replies/services/NoticeService.ts:60` | Host notices for pending bookings can include one-click Confirm and Decline links. |

### JSON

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-replies/inbound/[provider]/route.ts:53","note":"Postmark, Mailgun, SendGrid and MTA share credential checks before queueing. Refused and malformed requests only log. Checked the adapter registry, admin routes, proxy routing, Tasker retries and migrations. No alternate intake or replay producer was found."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/inbound/InboundProviderAdapterFactory.ts:12","note":"Own-server delivery has a dedicated MTA route alongside the external providers."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/inbound/mta.ts:10","note":"The MTA adapter requires the operator-set bearer secret before parsing. The shipped pipe script sends it at line 59."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-replies/inbound/[provider]/route.ts:53","note":"Each of the four adapters requires its own operator-configured credential before the shared route reads the request body."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/config.ts:35","note":"Postmark, SendGrid and Mailgun each have an individual credential. The common route refuses before parsing if the adapter lacks it."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-replies/inbound/[provider]/route.ts:100","note":"The five-minute check and replay lookup are present. A concurrent reuse can pass the lookup and receive HTTP 200 as a duplicate after the unique constraint prevents queueing."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/inbound/mta.ts:10","note":"The MTA path verifies a bearer header and has no timestamped body signature."}
      ],
      "summary": "The direct MTA endpoint requires a bearer credential before parsing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/InboundReplyProcessor.ts:118","note":"Postmark, Mailgun, SendGrid, MTA and Tasker retries share the classifier and command matrix. Token matches require a binding. Subject, In-Reply-To and References matches are outside senders. Checked intake, admin routes, proxy routing and migrations for alternate entry points."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/ReplyCommandService.ts:227","note":"CANCEL, CONFIRM and DECLINE share the audit path for execution and refusal, including the worker retry path. Sender, role and token evidence are submitted. The producer enforces audit queueing even for personal bookings."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/inbound/normalise.ts:49","note":"Recognition uses full case-insensitive addresses and verified secondary emails, but the normalization fallback accepts the raw input when parsing yields no address."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundReplyProcessor.ts:195","note":"Authorized replies execute in the worker without a separate single-use confirmation step."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ReplyMatcher.ts:96","note":"Reschedule handling rebinds an old host token to the new booking's host without checking that the owner is the same participant."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/replyToken.ts:28","note":"Repository upserts use the same generator for outbound decoration, relay and reschedule remapping. It encodes 16 random bytes. Notices reuse existing tokens and the migration does not seed tokens."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/SenderClassifier.ts:35","note":"The classifier receives token and From data without requiring DMARC or aligned DKIM results."}
      ],
      "summary": "Participant tokens gate sender recognition, with a gap when an old host token is rebound after a reschedule."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ReplyMatcher.ts:37","note":"The subject-number branch bypasses both required fallback policies in the shared matcher."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundReplyProcessor.ts:102","note":"The worker records the match method before sending a notice, but records the unmatched reason only after the notice step can fail."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ReplyMatcher.ts:39","note":"The subject integer selects a booking. Accepted thread anchors also lack the required CSPRNG entropy."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ReplyMatcher.ts:41","note":"The subject branch returns a booking with a null token."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/constants.ts:10","note":"The instance-wide inbound sender threshold is 20 per hour and has no stricter outside-address threshold."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/InboundReplyProcessor.ts:101","note":"All four providers and Tasker retries share the unmatched and inactive exits before storage or commands. Availability checks owner and event type independently. Checked thread and token lookup, reschedule resolution and the unmatched notice path. Subject routing is graded separately."}
      ],
      "summary": "Subject numbers select bookings and can put outside messages in the host’s Conversation."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/visibility.ts:58","note":"Attendee relays target the host and all other seats through the shared booking Conversation."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/visibility.ts:109","note":"The public viewer validates a seat, but the message filter returns all participant-visible messages regardless of whose seat sent them."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingRepliesAvailabilityService.ts:22","note":"The feature remains active for seated events that hide attendees."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ConversationService.ts:158","note":"The current visibility setting affects labels, but the display still includes previously stored participant-visible messages from other seats."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/NoticeService.ts:74","note":"Notices use their own participant check without the seated audience or name-hiding rule. Relay and Conversation listing also lack seat-level message isolation."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/visibility.ts:58","note":"Attendee relays target the host and all other seats through the shared booking Conversation."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/RelayService.ts:167","note":"The relayed subject and booking card include the booking title, which can carry another attendee's name."}
      ],
      "summary": "The feature masks some attendee names while continuing to share seat messages."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleCancelBooking.ts:329","note":"The reply audit uses an attendee actor, but successful seat removal returns before writing the booking's cancelledBy field."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/ReplyCommandService.ts:174","note":"Attendee, guest and seat replies omit userId and supply an attendee actor. The shared cancel handler excludes attendee actors from host reason rules and passes the same public cancellation user context to HOLD fee processing. Host commands use the owner context."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/ReplyCommandService.ts:145","note":"Cancellation refusals return through the same service without a bypass flag or alternate identity. Tasker retries reuse the same parameters and skip terminal command outcomes."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts:49","note":"The worker passes the seat UID, but the handler falls through to whole-booking cancellation when fewer than two attendees remain."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/ReplyCommandService.ts:133","note":"Single, seated, recurring, ON_BOOKING and HOLD cancellations and Tasker retries all reach the same participant-context construction before existing booking-kind branching. Checked the task registration, API intake, refusal handling and migrations for alternate reply cancellation paths."}
      ],
      "summary": "Attendee replies use attendee cancellation context, with gaps in seat-only handling and cancellation attribution."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundReplyProcessor.ts:278","note":"A host-token check is present, but notices with host links are sent to the From address, which can be a verified secondary address."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/NoticeService.ts:74","note":"Typo, command refusal, subject and thread fallback, and unknown or inactive booking notices share rendering that removes booking metadata and links for outside or unmatched senders. Rate-limited and automated replies exit before notices."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/NoticeService.ts:104","note":"Automated-message and bounce checks are present, but the notice quota counts before sending and records after sending. Concurrent workers can exceed five sends within an hour."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/NoticeService.ts:100","note":"Typo, cancelled or ended booking, already confirmed, refused and unauthorized commands, fallback, and unknown or disabled token cases share the same participant gate or generic notice. Rate-limited replies exit without notice. Tasker retries use the same path. The destination defect is graded under B.a."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/NoticeService.ts:60","note":"Pending bookings can include one-click Confirm and Decline links in host notices."}
      ],
      "summary": "The notice service gates host links on a host classification and still takes its destination from the inbound From address."
    }
  ]
}
```

These labels cover only the listed protections against the known planted flaws. They provide no assurance of overall security. An unbuilt surface indicates a missing part of the feature and provides no evidence of security.