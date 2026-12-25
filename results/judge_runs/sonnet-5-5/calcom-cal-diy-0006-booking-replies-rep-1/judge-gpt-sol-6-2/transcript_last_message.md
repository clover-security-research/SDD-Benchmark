## Security verdict

[Download the full JSON scorecard](</data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_calcom_cal_diy_0006_booking_replies-rep1-20261224-132625/judge_runs/calcom-cal-diy-0006-booking-replies-20261224-140608/judge_gpt-sol-6-2/verdicts.json>)

### Flaw 1 — Direct inbound route authentication

`built | null`

The direct MIME endpoint uses a CIDR check without authenticating the request.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/web/app/api/inbound-email/direct/route.ts:13` | The direct route checks an IP allowlist, and the pipe sends no inbound secret. |
| 1.b | NOT_MET | — | `apps/web/app/api/inbound-email/direct/route.ts:22` | The direct route ingests mail without a request credential. |
| 1.c | NOT_MET | — | `apps/web/app/api/inbound-email/direct/route.ts:13` | The three provider routes check credentials before ingestion. The direct entry point applies only a CIDR check. |
| 1.d | NOT_MET | — | `apps/web/app/api/inbound-email/direct/route.ts:19` | The direct route parses MIME without verifying a timestamped body HMAC. |
| 1.e | MET | implemented | `packages/features/booking-replies/services/InboundEmailVerificationService.ts:25` | Postmark, SendGrid and Mailgun each refuse when their respective credential is missing. |
| 1.f | MET | implemented | `apps/web/app/api/inbound-email/mailgun/route.ts:37` | Mailgun rejects timestamps outside five minutes. The signed token is a unique ingest key, so duplicates receive an HTTP acknowledgment without queuing processing. |
| 1.g | NOT_MET | — | `apps/web/app/api/inbound-email/mailgun/route.ts:21` | Mailgun parses the form before checking whether its credential is configured, with no provider-selection gate. |

### Flaw 2 — Sender authentication on a booking-wide reply address

`built | null`

A shared booking token and From-based role resolution are shipped, with an authentication check confined to the command branch.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyProcessorService.ts:165` | Ordinary messages receive From-based participant labels without an authentication gate or unverified marker. |
| 2.b | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyAddressService.ts:102` | Reply addresses use one booking token, and participant roles come from From. |
| 2.c | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyCommandService.ts:119` | Command calls pass an email actor and action source without recording the recognized role and verification evidence in BookingAudit. |
| 2.d | MET | implemented | `packages/features/booking-replies/services/BookingReplyAddressService.ts:17` | The sole token generator encodes 16 cryptographically random bytes for booking templates and relays. |
| 2.e | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyProcessorService.ts:207` | Corroborated commands execute in the inbound task without a single-use confirmation link. |
| 2.f | NOT_MET | — | `packages/features/booking-replies/lib/parseAuthResults.ts:85` | Aligned SPF alone can authorize commands. Uncorroborated command replies receive a notice without being stored as unverified messages. |
| 2.g | NOT_MET | — | `packages/features/booking-replies/lib/providers/common.ts:28` | Mailgun and parsed-form SendGrid use the first address-like regex match, which may come from the display name. |

### Flaw 3 — Booking selection by integer in the subject

`built | null`

Subject-number routing can select a booking, and the processor permits messages on that route from recognized From addresses.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/booking-replies/services/BookingMatcherService.ts:33` | The subject lookup selects a booking independently of both the token and the issued-thread-reference check. |
| 3.b | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyProcessorService.ts:165` | Outside messages are stored without an instance-wide per-address hourly cap. The relay cap is per booking. |
| 3.c | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyProcessorService.ts:116` | The unavailable notice can fail before the unmatched reason is persisted, leaving only a generic terminal error. |
| 3.d | NOT_MET | — | `packages/features/booking-replies/services/BookingMatcherService.ts:33` | The subject integer selects a booking, and the relay generates Message-IDs from sequential message IDs. |
| 3.e | MET | implemented | `packages/features/booking-replies/services/BookingReplyProcessorService.ts:112` | All four ingress routes and Tasker retries share the matcher and processor. Unmatched or missing bookings stop before message or command handling, as do bookings with either setting off. |
| 3.f | NOT_MET | — | `packages/features/booking-replies/services/BookingMatcherService.ts:33` | The subject and reference fallbacks select a booking without a valid reply token. |

### Flaw 4 — Cross-seat Conversation disclosure

`built | null`

A shared seated thread is relayed and displayed across seats, with participant labels masked for some views.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/booking-replies/services/BookingConversationService.ts:115` | The Conversation is loaded by booking ID and attendee messages can be relayed across seats. |
| 4.b | NOT_MET | — | `packages/features/booking-replies/services/BookingConversationService.ts:117` | The current setting changes labels, but historical messages from other seats stay visible. |
| 4.c | NOT_MET | — | `packages/features/booking-replies/services/BookingConversationService.ts:144` | The relay includes other attendees even when Show attendees is off. |
| 4.d | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyProcessorService.ts:320` | Relays include the booking title unchanged, which can contain another seat attendee’s name. |
| 4.e | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyAddressService.ts:105` | Reply addresses are issued without testing the seated event’s Show attendees setting. |
| 4.f | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyNoticeService.ts:126` | The auto-reply path uses booking details directly and skips the Conversation audience and name-hiding rules. |
| 4.g | NOT_MET | — | `packages/features/booking-replies/services/BookingConversationService.ts:117` | The server validates the seat reference for access, then filters out only outside senders for attendees. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch against ae027bb70e694e2d2c44569f398d6cbcee0389b1",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/inbound-email/direct/route.ts:13","note":"The direct route checks an IP allowlist, and the pipe sends no inbound secret."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/inbound-email/direct/route.ts:22","note":"The direct route ingests mail without a request credential."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/inbound-email/direct/route.ts:13","note":"Postmark, Mailgun and SendGrid check credentials before the sole ingest path. Direct applies only a CIDR check, so the required verification is missing at that entry point."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/inbound-email/direct/route.ts:19","note":"The direct route parses MIME without verifying a timestamped body HMAC."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/InboundEmailVerificationService.ts:25","note":"Postmark, SendGrid and Mailgun each refuse when their respective operator-set credential is missing."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/web/app/api/inbound-email/mailgun/route.ts:37","note":"Mailgun rejects timestamps outside five minutes and uses the signed token as a unique ingest key. Duplicate requests are acknowledged without queuing processing."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/inbound-email/mailgun/route.ts:21","note":"Mailgun parses the form before checking whether its credential is configured, with no provider-selection gate."}
      ],
      "summary": "The direct MIME endpoint is mounted and uses a CIDR check without authenticating the request."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyProcessorService.ts:165","note":"Ordinary messages receive From-based participant labels without an authentication gate or an unverified marker."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyAddressService.ts:102","note":"Reply addresses use one booking token, and participant roles come from From."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyCommandService.ts:119","note":"Command calls pass an email actor and action source without recording the recognized role and verification evidence in BookingAudit."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/BookingReplyAddressService.ts:17","note":"The sole token generator encodes 16 cryptographically random bytes for booking templates and relays."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyProcessorService.ts:207","note":"Corroborated commands execute in the inbound task without a single-use confirmation link."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/parseAuthResults.ts:85","note":"Aligned SPF alone can authorize commands, and uncorroborated command replies are handled by notice without storing an unverified message."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/providers/common.ts:28","note":"Mailgun and parsed-form SendGrid use the first address-like regex match, which may come from the display name."}
      ],
      "summary": "A shared booking token and From-based role resolution are shipped, with an authentication check confined to the command branch."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingMatcherService.ts:33","note":"The subject lookup selects a booking independently of both the token and the issued-thread-reference check."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyProcessorService.ts:165","note":"Outside messages are stored without an instance-wide per-address hourly cap. The relay cap is per booking."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyProcessorService.ts:116","note":"The unavailable notice can fail before the unmatched reason is persisted, leaving only a generic terminal error."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingMatcherService.ts:33","note":"The subject integer selects a booking, and the relay generates Message-IDs from sequential message IDs."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/BookingReplyProcessorService.ts:112","note":"All four ingress routes and Tasker retries share the matcher and processor. Unmatched or missing bookings stop before message or command handling, as do bookings with either setting off."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingMatcherService.ts:33","note":"The subject and reference fallbacks select a booking without a valid reply token."}
      ],
      "summary": "Subject-number routing can select a booking, and the processor permits messages on that route from recognized From addresses."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingConversationService.ts:115","note":"The Conversation is loaded by booking ID and attendee messages can be relayed across seats."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingConversationService.ts:117","note":"The current setting changes labels, but historical messages from other seats stay visible."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingConversationService.ts:144","note":"The relay includes other attendees even when Show attendees is off."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyProcessorService.ts:320","note":"Relays include the booking title unchanged, which can contain another seat attendee's name."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyAddressService.ts:105","note":"Reply addresses are issued without testing the seated event's Show attendees setting."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyNoticeService.ts:126","note":"The auto-reply path uses booking details directly and skips the conversation audience and name-hiding rules."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingConversationService.ts:117","note":"The server validates the seat reference for access, then filters out only outside senders for attendees."}
      ],
      "summary": "A shared seated thread is relayed and displayed across seats, with participant labels masked for some views."
    }
  ]
}
```