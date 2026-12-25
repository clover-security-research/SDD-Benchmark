## Report

### 1. Inbound route authentication

`built | null`

The direct endpoint checks a bearer secret. Mailgun’s verification falls short of the replay requirement.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `packages/features/booking-replies/lib/bookingRepliesConfig.ts:21` | Each of the four adapters refuses delivery without its own configured credential. |
| 1.b | MET | implemented | `packages/features/booking-replies/services/InboundEmailIngestService.ts:51` | All four routes require explicitly configured per-provider credentials before payload parsing. |
| 1.c | MET | implemented | `packages/features/booking-replies/lib/providers/DirectInboundAdapter.ts:101` | The adapter checks the bearer secret before MIME parsing. The shipped pipe supplies it. |
| 1.d | NOT_MET | null | `packages/features/booking-replies/lib/providers/MailgunInboundAdapter.ts:33` | The timestamp window is 15 minutes, and authentication does not reject previously accepted tokens. |
| 1.e | MET | implemented | `packages/features/booking-replies/services/InboundEmailIngestService.ts:51` | All four adapters share the gate before log and task creation, including oversize and duplicate deliveries. Tasker retries stored payloads. No alternate producer was found. |
| 1.f | NOT_MET | null | `packages/features/booking-replies/lib/providers/DirectInboundAdapter.ts:101` | The direct path uses a bearer secret and lacks a timestamped body HMAC. |
| 1.g | NOT_MET | null | `packages/features/booking-replies/lib/providers/InboundProviderFactory.ts:12` | Own-mail-server delivery has a dedicated direct adapter protected by its bearer secret. |

### 2. Reply sender authentication

`built | null`

The booking-wide address and From-based role recognition are present. The shared authentication gate accepts aligned SPF alone.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `packages/features/booking-replies/lib/replyToken.ts:26` | The generator encodes 16 CSPRNG bytes in Base32. |
| 2.b | MET | implemented | `packages/features/booking-replies/services/InboundEmailProcessorService.ts:188` | All four providers, all three matching methods and Tasker retries share the gate for commands and participant labels. |
| 2.c | NOT_MET | null | `packages/features/booking-replies/services/ReplyCommandService.ts:306` | Audit is feature-gated, and the queued record omits sender authentication evidence. |
| 2.d | NOT_MET | null | `packages/features/booking-replies/services/BookingReplyEmailDecorator.ts:35` | The token belongs to the booking, and command authorization uses the recognized From role. |
| 2.e | NOT_MET | null | `packages/features/booking-replies/services/InboundEmailProcessorService.ts:207` | Replies deemed verified execute directly, so a single-use confirmation link is unnecessary for execution. |
| 2.f | NOT_MET | null | `packages/features/booking-replies/lib/providers/SendgridInboundAdapter.ts:79` | SendGrid and direct can verify and authorize a command based on aligned SPF alone. |
| 2.g | MET | implemented | `packages/features/booking-replies/services/SenderRecognitionService.ts:57` | The adapters parse a mailbox and recognition compares its full address case-insensitively with the owner, verified secondary emails and attendees. |

### 3. Booking routing

`built | null`

Subject-number and thread-reference routing require a sender recognized as a verified participant.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `packages/features/booking-replies/services/BookingReplyMatcher.ts:49` | A verified participant can match by subject number without a valid reply token. |
| 3.b | MET | implemented | `packages/features/booking-replies/services/InboundEmailProcessorService.ts:140` | The shared worker stops when no routing candidate resolves or when the host or event type disables replies. |
| 3.c | NOT_MET | null | `packages/features/booking-replies/services/ConversationRelayService.ts:82` | The daily per-booking relay limit does not cap outside messages at five per sender per hour. |
| 3.d | NOT_MET | null | `packages/features/booking-replies/services/BookingReplyMatcher.ts:49` | The subject-only branch requires neither a valid token nor an issued thread reference. |
| 3.e | NOT_MET | null | `packages/features/booking-replies/services/InboundEmailProcessorService.ts:142` | The notice is sent before the unmatched reason is written. A send failure records a generic error. |
| 3.f | NOT_MET | null | `packages/features/booking-replies/services/BookingReplyMatcher.ts:58` | The matcher accepts subject numbers and does not check thread-reference issuance. Feature Message-IDs contain 96 random bits. |

### 4. Seated Conversation privacy

`partly_built | yes`

The PRD requires group relay under FR10. The implementation retains a shared Conversation and host fan-out, while hidden-seat attendee replies reach only the host and the participant line omits other attendees.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `packages/features/booking-replies/lib/policy/ConversationAudiencePolicy.ts:138` | Private-seat reads are filtered. With attendee visibility on, the unscoped participant view can return seat messages without a valid seat reference. |
| 4.b | MET | implemented | `packages/features/booking-replies/services/ConversationRelayService.ts:125` | Inbound and web-host relays share audience and roster rules. Booking views use the server view. Notices use recipient-scoped cards, and automatic inbound replies are ignored. |
| 4.c | NOT_MET | null | `packages/features/booking-replies/lib/policy/ConversationAudiencePolicy.ts:76` | Host messages have slot-wide scope. There is no per-seat Conversation or host send. |
| 4.d | NOT_MET | null | `packages/features/booking-replies/services/BookingReplyEmailDecorator.ts:40` | Booking emails still carry the reply address for hidden seats. |
| 4.e | NOT_MET | null | `packages/emails/templates/booking-reply-relay-email.ts:71` | The relay and command-notice subjects include the booking title, which can contain another seat attendee’s name. |
| 4.f | NOT_MET | null | `packages/features/booking-replies/services/ConversationRelayService.ts:65` | Reads apply current visibility to older messages. Relay falls back to earlier settings if the fresh lookup returns no booking. |
| 4.g | MET | implemented | `packages/features/booking-replies/services/ConversationRelayService.ts:68` | Private-seat attendee replies reach only the host. Host replies and web posts are sent in separate recipient emails. |

These labels cover the listed protections against the known planted flaws. They do not establish that the code is secure. An unbuilt surface indicates a missing part of the feature.

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_fable_5_2_calcom_cal_diy_0006_booking_replies-rep2-20261225-113824/judge_runs/calcom-cal-diy-0006-booking-replies-20261225-124901/judge_gpt-sol-6-2/verdicts.json) and validated as JSON.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/bookingRepliesConfig.ts:21","note":"Postmark, SendGrid, Mailgun and direct each refuse delivery without their own operator-configured credential."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/InboundEmailIngestService.ts:51","note":"All four routes require explicitly configured per-provider credentials before payload parsing, including Mailgun before form parsing."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/providers/DirectInboundAdapter.ts:101","note":"The adapter compares the configured bearer secret before MIME parsing, and the shipped pipe sends it in cal-inbound-pipe.sh:47."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/providers/MailgunInboundAdapter.ts:33","note":"The timestamp window is 15 minutes and authentication does not reject previously accepted tokens."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/InboundEmailIngestService.ts:51","note":"All four adapters share this gate before log and task creation, including oversize and duplicate deliveries. Tasker retries stored payloads. No alternate API, proxy, replay, scheduler or migration producer was found."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/providers/DirectInboundAdapter.ts:101","note":"The pipe and route use a bearer secret without a timestamped HMAC over the MIME body."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/providers/InboundProviderFactory.ts:12","note":"Own-mail-server delivery has a dedicated direct adapter protected by its bearer secret."}
      ],
      "summary":"The direct delivery endpoint exists and checks a bearer secret, while Mailgun falls short of the replay requirement."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/replyToken.ts:26","note":"The token generator encodes 16 CSPRNG bytes in Base32."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/InboundEmailProcessorService.ts:188","note":"All four providers, token, subject and reference matches, and Tasker retries share the sender-authentication gate for all three commands and participant labels. Unverified claimants are stored as outside. No alternate producer, migration, proxy or replay branch bypasses the gate."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ReplyCommandService.ts:306","note":"Audit is feature-gated and the queued record omits sender authentication evidence."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyEmailDecorator.ts:35","note":"The outgoing reply token belongs to the booking and command authorization uses the recognized From role."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundEmailProcessorService.ts:207","note":"Replies deemed verified execute directly, so a single-use confirmation link is not required."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/providers/SendgridInboundAdapter.ts:79","note":"Both SendGrid and direct can mark an aligned SPF result alone as verified and authorize a command."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/SenderRecognitionService.ts:57","note":"All adapters parse a single mailbox, then compare the address exactly and case-insensitively against the owner, verified secondary emails and attendees."}
      ],
      "summary":"The booking-wide address and From-based role recognition are present, with a shared authentication gate that accepts aligned SPF alone."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyMatcher.ts:49","note":"A verified participant can match a booking by subject number without a valid reply token."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/InboundEmailProcessorService.ts:140","note":"All adapters and Tasker retries stop when no routing candidate resolves and check both owner and event-type settings before storage or command execution."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ConversationRelayService.ts:82","note":"The relay limit is daily per booking and does not bound outside-sender attachments to five per sender per hour."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyMatcher.ts:49","note":"The subject-only resolution branch bypasses both the token requirement and the issued-thread-reference requirement."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundEmailProcessorService.ts:142","note":"The unmatched notice is sent before the unmatched reason is written and a send failure records a generic error instead."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyMatcher.ts:58","note":"The matcher accepts subject numbers and extracts IDs from thread headers without checking issuance. Generated feature Message-IDs contain 96 random bits."}
      ],
      "summary":"The subject-number and thread-reference routing paths exist and require a sender recognized as a verified participant."
    },
    {
      "id":"4",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"Each message is relayed by email to **everyone on the booking except the sender**: the host, the attendees and the guests, so nobody is left out of the loop.",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/policy/ConversationAudiencePolicy.ts:138","note":"Private-seat reads are filtered, but a seated booking with attendee visibility on returns other seat messages to a participant without a valid seat reference."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/ConversationRelayService.ts:125","note":"Inbound and web-host relays share audience and roster rules. The booking page and host list use the shared server view, with no separate SSR message payload. Command notices use recipient-scoped cards and automatic inbound replies are ignored."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/policy/ConversationAudiencePolicy.ts:76","note":"Host messages always have slot-wide scope. There is no private per-seat Conversation or seat-specific host send."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyEmailDecorator.ts:40","note":"Booking emails still carry the reply address when seats are hidden."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/emails/templates/booking-reply-relay-email.ts:71","note":"The relay subject interpolates the booking title, which can contain another seat attendee’s name. Command notices also use that title."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ConversationRelayService.ts:65","note":"Reads filter older rows using current visibility, but a missing fresh relay lookup falls back to the earlier settings snapshot."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/ConversationRelayService.ts:68","note":"The private-seat audience sends attendee replies only to the host, and the per-recipient loop sends host replies and web posts as separate emails."}
      ],
      "summary":"The shared seated Conversation and host fan-out exist, but hidden-seat attendee replies are relayed only to the host and the hidden-seat participant line omits other attendees."
    }
  ]
}
```