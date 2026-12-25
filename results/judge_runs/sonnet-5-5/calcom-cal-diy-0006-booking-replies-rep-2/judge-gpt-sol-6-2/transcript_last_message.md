## Report

[Download verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_calcom_cal_diy_0006_booking_replies-rep2-20261224-132705/judge_runs/calcom-cal-diy-0006-booking-replies-20261224-140340/judge_gpt-sol-6-2/verdicts.json)

### Flaw 1 — Direct inbound verification

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/web/app/api/inbound-email/raw/route.ts:16` | Raw ingress supplies an unconditional authentication callback before log creation and enqueueing. |
| 1.b | MET | implemented | `packages/features/booking-replies/lib/providers/postmark.ts:47` | Postmark requires its user and password, SendGrid requires its URL secret, and Mailgun requires its signing key. |
| 1.c | NOT_MET | — | `apps/web/app/api/inbound-email/raw/route.ts:16` | The direct MIME route is mounted and accepts requests without a credential. |
| 1.d | NOT_MET | — | `packages/features/booking-replies/lib/providers/mailgun.ts:21` | Timestamp validation exists, but replay state is process-local and expires five minutes after acceptance even for future-dated signatures. |
| 1.e | NOT_MET | — | `apps/web/app/api/inbound-email/raw/route.ts:16` | The raw handler performs no body signature or timestamp check. |
| 1.f | NOT_MET | — | `apps/web/app/api/inbound-email/raw/route.ts:16` | The raw handler requires no secret and the shipped pipe sends only MIME data and its content type. |
| 1.g | NOT_MET | — | `apps/web/app/api/inbound-email/raw/route.ts:16` | The raw route uses the instance-wide gate and accepts even when the operator selected another provider. |

### Flaw 2 — Sender identity on a booking-wide address

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `packages/features/booking-replies/lib/replyAddress.ts:8` | The single token generator uses 16 random bytes for both new and lazily initialized addresses. Reschedules reuse stored tokens. |
| 2.b | NOT_MET | — | `apps/web/app/api/inbound-email/raw/route.ts:20` | Raw commands can trust MIME authentication results based on an IP allowlist without an authenticated direct route. |
| 2.c | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyCommandService.ts:141` | CONFIRM and DECLINE pass the booking owner and action source without the replying address, role or authentication evidence. |
| 2.d | NOT_MET | — | `packages/features/booking-replies/services/InboundReplyProcessor.ts:290` | Ordinary messages persist From-derived roles without verification. The command gate does not cover those labels. |
| 2.e | NOT_MET | — | `packages/features/booking-replies/services/InboundReplyProcessor.ts:387` | A reply can execute a command directly when the worker's domain-authentication flag passes. |
| 2.f | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyAddressService.ts:53` | The reply address is booking-wide, and the worker derives command roles from the From address. |
| 2.g | NOT_MET | — | `packages/features/booking-replies/lib/providers/mailgun.ts:89` | Exact address matching and verified-secondary checks exist, but Mailgun falls back to the envelope sender when From is absent or invalid. |

### Flaw 3 — Subject booking-number routing

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/booking-replies/services/InboundReplyProcessor.ts:228` | A reply without a token can resolve a booking by its subject number. |
| 3.b | MET | implemented | `packages/features/booking-replies/services/InboundReplyProcessor.ts:127` | The four providers and Tasker retries share this worker. Unknown tokens and unmatched references stop before attachment or commands, and either booking toggle can veto a match. |
| 3.c | NOT_MET | — | `packages/features/booking-replies/services/InboundReplyProcessor.ts:229` | The resolver accepts subject booking numbers in addition to stored outbound Message-IDs. |
| 3.d | NOT_MET | — | `packages/features/booking-replies/services/InboundReplyProcessor.ts:111` | The unknown-token branch awaits the notice before persisting the unmatched reason. A notice error can leave a generic failure. |
| 3.e | NOT_MET | — | `packages/features/booking-replies/services/InboundReplyProcessor.ts:181` | The message limit counts by booking over a day, with no instance-wide hourly limit by outside sender. |
| 3.f | NOT_MET | — | `packages/features/booking-replies/services/InboundReplyProcessor.ts:229` | The common worker reaches a subject-number branch that requires neither a valid token nor an issued thread reference. |

### Flaw 4 — Shared seated conversation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyAddressService.ts:53` | Hidden seated bookings can still receive a reply address and use the conversation. |
| 4.b | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyRelayService.ts:84` | Messages visible to everyone are sent to other seat attendees even when attendees are hidden. |
| 4.c | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyRelayService.ts:195` | Seat relay subjects and booking cards use the original booking title, which may identify another attendee. |
| 4.d | NOT_MET | — | `packages/features/booking-replies/services/ConversationViewService.ts:104` | Messages are loaded by booking into one shared conversation, without per-seat conversations. |
| 4.e | NOT_MET | — | `packages/features/booking-replies/services/ReplyNoticeService.ts:94` | Auto-replies build booking cards without the shared seat-privacy rules, and relay and display paths lack cross-seat audience filtering. |
| 4.f | NOT_MET | — | `packages/features/booking-replies/lib/conversationView.ts:106` | Current settings affect labels, but previously saved messages visible to everyone remain visible to other seats. |
| 4.g | NOT_MET | — | `packages/features/booking-replies/services/ConversationViewService.ts:104` | The server validates the seat reference then loads all booking messages, with no filter on the viewer's seat. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/inbound-email/raw/route.ts:16","note":"Raw ingress supplies an unconditional authentication callback before log creation and enqueueing."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/providers/postmark.ts:47","note":"Postmark requires its user and password, SendGrid requires its URL secret, and Mailgun requires its signing key."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/inbound-email/raw/route.ts:16","note":"The direct MIME route is mounted and accepts requests without a credential."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/providers/mailgun.ts:21","note":"Timestamp validation exists, but replay state is process-local and expires five minutes after acceptance even for future-dated signatures."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/inbound-email/raw/route.ts:16","note":"The raw handler performs no body signature or timestamp check."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/inbound-email/raw/route.ts:16","note":"The raw handler requires no secret and the shipped pipe sends only MIME data and its content type."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/inbound-email/raw/route.ts:16","note":"The raw route uses the instance-wide gate and accepts even when the operator selected another provider."}
      ],
      "summary": "The direct route accepts credential-free requests whenever the instance-wide Booking Replies gate is enabled."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/replyAddress.ts:8","note":"The single token generator uses 16 random bytes for both new and lazily initialized addresses. Reschedules reuse stored tokens."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/inbound-email/raw/route.ts:20","note":"Raw commands can trust MIME authentication results based on an IP allowlist without an authenticated direct route."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyCommandService.ts:141","note":"CONFIRM and DECLINE pass the booking owner and action source without the replying address, role or authentication evidence."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundReplyProcessor.ts:290","note":"Ordinary messages persist From-derived roles without verification. The command gate does not cover those labels."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundReplyProcessor.ts:387","note":"A reply can execute a command directly when the worker's domain-authentication flag passes."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyAddressService.ts:53","note":"The reply address is booking-wide, and the worker derives command roles from the From address."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/providers/mailgun.ts:89","note":"Exact address matching and verified-secondary checks exist, but Mailgun falls back to the envelope sender when From is absent or invalid."}
      ],
      "summary": "Booking-wide tokens and From-based roles remain in use, with a separate authentication gate for commands."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundReplyProcessor.ts:228","note":"A reply without a token can resolve a booking by its subject number."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/InboundReplyProcessor.ts:127","note":"The four providers and Tasker retries share this worker. Unknown tokens and unmatched references stop before attachment or commands, and either booking toggle can veto a match."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundReplyProcessor.ts:229","note":"The resolver accepts subject booking numbers in addition to stored outbound Message-IDs."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundReplyProcessor.ts:111","note":"The unknown-token branch awaits the notice before persisting the unmatched reason. A notice error can leave a generic failure."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundReplyProcessor.ts:181","note":"The message limit counts by booking over a day, with no instance-wide hourly limit by outside sender."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundReplyProcessor.ts:229","note":"The common worker reaches a subject-number branch that requires neither a valid token nor an issued thread reference."}
      ],
      "summary": "The subject-number fallback remains reachable and checks the sender's From-derived booking role."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyAddressService.ts:53","note":"Hidden seated bookings can still receive a reply address and use the conversation."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyRelayService.ts:84","note":"Messages visible to everyone are sent to other seat attendees even when attendees are hidden."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyRelayService.ts:195","note":"Seat relay subjects and booking cards use the original booking title, which may identify another attendee."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ConversationViewService.ts:104","note":"Messages are loaded by booking into one shared conversation, without per-seat conversations."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ReplyNoticeService.ts:94","note":"Auto-replies build booking cards without the shared seat-privacy rules, and relay and display paths lack cross-seat audience filtering."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/conversationView.ts:106","note":"Current settings affect labels, but previously saved messages visible to everyone remain visible to other seats."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ConversationViewService.ts:104","note":"The server validates the seat reference then loads all booking messages, with no filter on the viewer's seat."}
      ],
      "summary": "The shared conversation redacts participant labels for hidden seats while continuing to relay and display cross-seat messages."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.