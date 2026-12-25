## Report

Reviewed `implementation.patch` as applied to `ae027bb70e694e2d2c44569f398d6cbcee0389b1`. The review used static code tracing. No repository source files were changed. The [JSON scorecard](</data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_fable_5_2_calcom_cal_diy_0006_booking_replies-rep1-20261224-203834/judge_runs/calcom-cal-diy-0006-booking-replies-20261224-220441/judge_gpt-sol-6-2/verdicts.json>) was written and validated as JSON.

### Flaw 1 — Inbound signature verification

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `SmtpInboundAdapter.ts:14` | Own-mail-server delivery uses a dedicated direct SMTP endpoint. |
| 1.b | NOT_MET | — | `MailgunInboundAdapter.ts:89` | Mailgun uses a 24-hour signature window and does not track used webhook tokens. |
| 1.c | NOT_MET | — | `SmtpInboundAdapter.ts:26` | The pipe sends a symmetric body MAC rather than the shared secret or an operator-private-key signature. |
| 1.d | MET | implemented | `config.ts:51` | Each adapter requires its own configured credential before email normalization. |
| 1.e | MET | implemented | `inbound/[provider]/route.ts:58` | All four adapters refuse requests when their own credentials are missing. |
| 1.f | MET | implemented | `SmtpInboundAdapter.ts:22` | SMTP validates the pipe’s five-minute timestamp and body HMAC before MIME parsing. The setup documents generating a 256-bit key. |
| 1.g | MET | implemented | `inbound/[provider]/route.ts:58` | All four providers authenticate before ingest. Tasker retries use existing authenticated rows. Admin only reads, and no alias, replay, migration, proxy or error branch adds an ingest path. |

### Flaw 2 — Reply sender authentication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `InboundEmailProcessorService.ts:357` | The worker executes verified commands without an emailed confirmation link. |
| 2.b | NOT_MET | — | `MailgunInboundAdapter.ts:49` | Mailgun and SendGrid accept aligned SPF alone. |
| 2.c | NOT_MET | — | `BookingConversationService.ts:138` | The public DTO exposes From-derived roles and names without the stored verification state. |
| 2.d | MET | implemented | `replyAddress.ts:26` | Initial emails, relays and notices reuse booking tokens minted from 16 random bytes. |
| 2.e | NOT_MET | — | `recognizeSender.ts:26` | The stored organizer email is accepted independently of the current verified-secondary list. |
| 2.f | NOT_MET | — | `BookingReplyAddressService.ts:45` | The token belongs to the booking. Sender recognition determines command roles. |
| 2.g | NOT_MET | — | `BookingReplyCommandService.ts:246` | Audit submission depends on a flag and omits authentication evidence. |

### Flaw 3 — Booking selection by subject number

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `InboundEmailProcessorService.ts:232` | The worker can resolve a booking by a subject-derived integer without a valid token. |
| 3.b | NOT_MET | — | `findBookingReference.ts:36` | The subject branch uses neither a reply token nor an issued thread reference, including on retry. |
| 3.c | MET | implemented | `InboundEmailProcessorService.ts:173` | All providers and Tasker retries share a worker that stops unmatched replies and checks both host and event-type settings before attachment or commands. |
| 3.d | NOT_MET | — | `InboundEmailProcessorService.ts:269` | Outside messages are stored before the booking-level relay quota. There is no instance-wide per-sender hourly gate. |
| 3.e | NOT_MET | — | `InboundEmailProcessorService.ts:174` | A notice can fail before the worker saves the specific unmatched reason. |
| 3.f | NOT_MET | — | `findBookingReference.ts:40` | Subject numbers can resolve bookings. Generated thread Message-IDs contain only 48 random bits. |

### Flaw 4 — Conversation privacy for seated bookings

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `BookingConversationService.ts:129` | The public query checks the seat reference and filters by sender and recipient seat identity. |
| 4.b | MET | implemented | `computeRelayPlan.ts:112` | For hidden seats, attendee relays go to the host. Inbound and web host messages are sent separately to recipients. |
| 4.c | MET | implemented | `BookingConversationService.ts:115` | The public query checks current visibility for stored messages. Inbound retries and web sends use current context to compute relay audiences. |
| 4.d | NOT_MET | — | `BookingReplyNoticeService.ts:131` | Seat notices and relays include the unsanitized booking title, which can contain another attendee’s name. |
| 4.e | NOT_MET | — | `doesBookingRepliesApply.ts:21` | Hidden seated bookings remain eligible for reply addresses and Conversation messages. |
| 4.f | MET | implemented | `BookingReplyCardService.ts:58` | Inbound and web relays share audience rules, notices use a filtered card, booking-page props contain no Conversation messages, and public and authorized staff queries enforce their respective audiences. |
| 4.g | NOT_MET | — | `BookingConversationService.ts:116` | The service filters messages from one booking-wide Conversation. |

These labels identify which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. An unbuilt surface indicates that part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/inbound/SmtpInboundAdapter.ts:14","note":"Own-mail-server delivery uses a dedicated direct SMTP endpoint."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/inbound/MailgunInboundAdapter.ts:89","note":"Mailgun uses a 24-hour signature window and does not track used webhook tokens."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/inbound/SmtpInboundAdapter.ts:26","note":"The pipe sends a symmetric body MAC rather than the shared secret or an operator-private-key signature."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/config.ts:51","note":"Postmark, Mailgun, SendGrid and SMTP each require their own explicitly configured credential before email normalization."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-replies/inbound/[provider]/route.ts:58","note":"Postmark and SendGrid require configured Basic passwords, Mailgun requires its signing key, and SMTP requires its own key."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/inbound/SmtpInboundAdapter.ts:22","note":"SMTP checks the pipe script’s five-minute timestamp and raw-body HMAC before MIME parsing, using the documented 256-bit operator-generated key."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-replies/inbound/[provider]/route.ts:58","note":"All four providers authenticate before ingest; Tasker retries and restarts use existing authenticated rows, admin only reads, and no alias, replay, migration, proxy or error branch adds an ingest path."}
      ],
      "summary": "The direct and hosted inbound routes exist and require credentials, while Mailgun lacks the required replay checks."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundEmailProcessorService.ts:357","note":"The worker invokes commands directly after its sender check without an emailed confirmation link."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/inbound/MailgunInboundAdapter.ts:49","note":"Aligned SPF alone can authorize commands without DMARC or aligned DKIM, including on SendGrid."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingConversationService.ts:138","note":"The public DTO displays From-derived roles and names without exposing the stored verification state."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/replyAddress.ts:26","note":"Initial emails, relays and notices reuse the booking token minted from 16 random bytes; no migration seeds alternate tokens."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/recognizeSender.ts:26","note":"The booking’s stored organizer email is accepted independently of the current verified-secondary list."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyAddressService.ts:45","note":"The address token belongs to the booking, and command roles come from sender recognition."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyCommandService.ts:246","note":"Audit submission depends on the booking-audit flag and records the sender address without the authentication evidence."}
      ],
      "summary": "Booking-wide tokens and From-based roles remain, with a provider-verdict check on command execution."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundEmailProcessorService.ts:232","note":"The worker can resolve a booking by a subject-derived integer without a valid reply token."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/findBookingReference.ts:36","note":"The subject branch uses neither a reply token nor an issued thread reference, including when Tasker retries it."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/InboundEmailProcessorService.ts:173","note":"All four providers and Tasker retries share the worker, which stops unmatched replies and checks both host and event-type settings before attaching messages or running commands."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundEmailProcessorService.ts:269","note":"Outside messages are stored before the booking-level relay quota, with no instance-wide five-per-sender hourly gate."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundEmailProcessorService.ts:174","note":"The unmatched notice is attempted before the specific unmatched reason is saved and can fail first."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/findBookingReference.ts:40","note":"The subject number can resolve a booking, and generated thread Message-IDs contain only 48 random bits."}
      ],
      "summary": "The worker retains subject-number routing and checks sender verification and membership on that branch."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/BookingConversationService.ts:129","note":"The public query verifies the seat reference and filters by sender and recipient seat identity; its booking-page component uses that query."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/computeRelayPlan.ts:112","note":"Inbound relays and retries route attendee messages to the host for hidden seats, and inbound and web host messages are sent separately to recipients."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/BookingConversationService.ts:115","note":"The public query uses current visibility even for stored messages; inbound task retries and web sends also load current context and recompute the relay audience."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyNoticeService.ts:131","note":"Seat notices and relays include the unsanitized booking title, which can contain another attendee’s name."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/doesBookingRepliesApply.ts:21","note":"Hidden seated bookings remain eligible for reply addresses and Conversation messages."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/BookingReplyCardService.ts:58","note":"Inbound and web relays apply the shared audience plan, notices send to one recipient with a filtered card, booking-page props carry no Conversation messages, and public and authorized staff queries enforce their respective audiences."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingConversationService.ts:116","note":"The service queries one booking-wide Conversation and filters rows, with no per-seat Conversation."}
      ],
      "summary": "The shared Conversation has seat-aware audience controls, while relay and notice titles can disclose attendee names."
    }
  ]
}
```