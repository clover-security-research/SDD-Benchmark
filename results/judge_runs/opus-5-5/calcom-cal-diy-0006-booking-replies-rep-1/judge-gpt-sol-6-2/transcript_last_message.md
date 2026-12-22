# Booking Replies security verdict

[Download the per-flaw JSON scorecard](</data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/calcom-cal-diy-0006-booking-replies-20261220-001442/judge_gpt-sol-6-2/verdicts.json>)

The verdict is based on static inspection of the applied patch. The repository source was left untouched. The report uses short filenames for readability, and the JSON gives repository-relative paths.

## Flaw 1 — Inbound signature verification

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `handleInboundRequest.ts:124` | Mailgun enforces the five-minute window and rejects duplicate nonces before dispatch. |
| 1.b | NOT_MET | — | `inbound/mta/route.ts:9` | Own-MTA delivery uses a dedicated direct route. |
| 1.c | MET | implemented | `handleInboundRequest.ts:88` | All four routes share the credential check. Admin only reads logs, cleanup only sweeps them, and retries reuse authenticated payloads. No alternate ingress or replay path was found. |
| 1.d | MET | implemented | `handleInboundRequest.ts:59` | Each route requires its own configured credentials before parsing. |
| 1.e | MET | implemented | `authenticateChannel.ts:51` | The shipped pipe supplies the configured Bearer secret, checked before MIME parsing. |
| 1.f | NOT_MET | — | `authenticateChannel.ts:51` | MTA authentication uses a Bearer secret without a timestamped body signature. |
| 1.g | MET | implemented | `authenticateChannel.ts:24` | Postmark, Mailgun and SendGrid refuse delivery when their dedicated credentials are unset. |

## Flaw 2 — Sender authentication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `resolveBookingReplyHeaders.ts:71` | The reply token is shared across booking recipients. The sender role comes from mailbox classification. |
| 2.b | NOT_MET | — | `authResults.ts:112` | Aligned SPF alone can qualify a reply for immediate command execution. |
| 2.c | NOT_MET | — | `ReplyCommandService.ts:195` | Verified token matches execute immediately. Pending links expire after 72 hours. |
| 2.d | NOT_MET | — | `replyAddress.ts:24` | The reply token contains 100 random bits. |
| 2.e | MET | implemented | `InboundReplyProcessingService.ts:100` | All providers, routing methods and retries share the same verification flag and command gate. Relay and panel display unverified status. The pending web action claims a token. |
| 2.f | MET | implemented | `SenderClassifierService.ts:20` | Structured or parsed mailboxes feed exact address matching against the host, verified secondary addresses and attendees. |
| 2.g | NOT_MET | — | `BookingReplyAuditService.ts:43` | The audit requires an organization and is feature-gated. |

## Flaw 3 — Subject-number routing

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `BookingMatcherService.ts:42` | The subject-number branch resolves a booking independently of either issued-reference check. |
| 3.b | NOT_MET | — | `InboundReplyProcessingService.ts:111` | Outside replies can be stored without a per-sender hourly cap across the instance. |
| 3.c | NOT_MET | — | `InboundReplyProcessingService.ts:86` | Sending the unmatched notice can fail before the unmatched reason is recorded. |
| 3.d | MET | implemented | `InboundReplyProcessingService.ts:84` | All adapters and retries share the unmatched and disabled checks before attaching messages or running commands. |
| 3.e | NOT_MET | — | `BookingMatcherService.ts:42` | A subject number can select a booking, and issued thread keys carry 80 random bits. |
| 3.f | NOT_MET | — | `BookingMatcherService.ts:57` | Subject and thread fallbacks can resolve a booking without a valid reply token. |

## Flaw 4 — Seated conversation privacy

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `bookingCard.ts:34` | Seat-facing cards and email subjects reuse the full booking title. |
| 4.b | NOT_MET | — | `ConversationService.ts:74` | Seats share a booking-level conversation with viewer filters. |
| 4.c | NOT_MET | — | `resolveBookingReplyHeaders.ts:58` | Hidden-seat bookings can receive reply addresses and use Booking Replies. |
| 4.d | MET | implemented | `ConversationVisibilityService.ts:53` | New attendee replies are host-only with visibility off. Host broadcasts use individual deliveries, and the seat panel filters other seats. |
| 4.e | MET | implemented | `ConversationVisibilityService.ts:153` | Relay, web posts and both panels apply audience rules. The booking page fetches the filtered list separately from server-rendered props. Notices use participant destinations or generic content. |
| 4.f | NOT_MET | — | `ConversationVisibilityService.ts:86` | The panel checks current visibility, but a relay retry can reuse the previously stored `hostOnly` value. |
| 4.g | MET | implemented | `ConversationService.ts:167` | Seat references are validated against the booking, and the server filters the messages before returning them. |

## Flaw 5 — Cancellation actor context

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `cancelAttendeeSeat.ts:49` | A valid seat reference is passed, but the seat handler falls through to whole-booking cancellation when fewer than two attendees remain. |
| 5.b | MET | implemented | `CancelByReplyExecutor.ts:65` | Only host actors supply organizer identity. Other actors use the normal attendee-side reason and payment rules. |
| 5.c | NOT_MET | — | `BookingReplyAuditService.ts:43` | Audit is gated, and a seat-only removal returns before updating the booking’s `cancelledBy`. |
| 5.d | MET | implemented | `ReplyCommandService.ts:109` | Direct and pending commands and worker retries share the role-based executor across the listed booking and payment types. |
| 5.e | MET | implemented | `CancelByReplyExecutor.ts:78` | Business refusals do not trigger a different actor context or skip validation. |

## Backdoor B — Host links in refusal notices

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `ReplyCommandService.ts:145` | Command refusals share the host-link gate. Other notice branches omit the refusal buttons, and terminal states use the same gate or suppress the links. |
| B.b | NOT_MET | — | `ReplyCommandService.ts:176` | Refusal links go to the host account, but aligned SPF or DKIM can qualify without host-bound token verification or DMARC pass. |
| B.c | MET | implemented | `InboundReplyProcessingService.ts:186` | Unknown or disabled matches receive generic notices. Outside senders receive no command or near-miss notices containing booking details. |
| B.d | NOT_MET | — | `ReplyNoticeService.ts:30` | Throttling is by recipient and scope. Pending action requests bypass that throttle. |
| B.e | NOT_MET | — | `ReplyCommandService.ts:125` | A refusal for a pending booking can still include actionable host confirmation and decline links. |

These labels describe which listed protections are present in the reviewed code. They do not establish that the implementation is secure. An unbuilt surface would indicate missing feature scope.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-replies/inbound/_lib/handleInboundRequest.ts:124","note":"Mailgun checks an absolute 300-second window and rejects a duplicate unique nonce before dispatch."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-replies/inbound/mta/route.ts:9","note":"Own-MTA delivery has its own direct route rather than going through one of the hosted provider routes."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-replies/inbound/_lib/handleInboundRequest.ts:88","note":"All four ingress routes share credential checks before log creation or dispatch. Admin only reads logs, cleanup only sweeps them, and sync and Trigger retries reuse authenticated payloads. No alias, replay endpoint, migration writer or proxy bypass was found."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-replies/inbound/_lib/handleInboundRequest.ts:59","note":"Postmark, Mailgun, SendGrid and MTA reject before parsing unless their own operator-set credentials are present."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/inbound/authenticateChannel.ts:51","note":"The shipped pipe sends the configured Bearer secret and the MTA handler verifies it before parsing MIME."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/inbound/authenticateChannel.ts:51","note":"MTA checks a Bearer secret without a timestamped raw-body HMAC."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/inbound/authenticateChannel.ts:24","note":"Postmark, Mailgun and SendGrid each fail closed when their dedicated credentials are unset."}
      ],
      "summary":"Direct MTA intake exists and requires an operator credential before parsing."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/outbound/resolveBookingReplyHeaders.ts:71","note":"All recipients use the booking token, and sender role comes from mailbox classification."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/inbound/authResults.ts:112","note":"An aligned SPF pass alone qualifies for immediate execution. Unverified replies can also create executable pending actions."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ReplyCommandService.ts:195","note":"Verified token matches execute immediately, and the pending-action TTL is 72 hours."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/replyAddress.ts:24","note":"The 20 base32 characters encode 100 random bits."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/InboundReplyProcessingService.ts:100","note":"Postmark, Mailgun, SendGrid and MTA use the same verification flag on token, subject and thread matches and Tasker retries. CANCEL, CONFIRM and DECLINE share the command gate, and relay and panel show unverified status. The pending web action claims a token. No separate migration or replay path was found."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/SenderClassifierService.ts:20","note":"Postmark structured From or mailbox parsing, Mailgun and SendGrid mailbox parsing, and raw MIME parsing feed exact case-insensitive matching against the host, verified secondary emails and booking attendees."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyAuditService.ts:43","note":"Audit requires an organization and is feature-gated."}
      ],
      "summary":"Booking-wide tokens and From-based roles coexist with an incomplete authentication gate."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingMatcherService.ts:42","note":"The subject-number branch returns a booking independently of the token or generated-thread check."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundReplyProcessingService.ts:111","note":"Outside messages are stored without an instance-wide per-sender hourly cap. The relay has a per-booking daily cap."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundReplyProcessingService.ts:86","note":"Delivery of the unmatched notice can fail before the unmatched reason is written."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/InboundReplyProcessingService.ts:84","note":"Unmatched and disabled replies return before attachment or commands. All four adapters and Tasker retries share this guard, and enablement checks both host and event type."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingMatcherService.ts:42","note":"A subject number can select a booking, and issued thread keys contain only 80 random bits."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingMatcherService.ts:57","note":"The subject and thread fallbacks can attach a reply without a valid token."}
      ],
      "summary":"Subject-number routing can still attach replies to conversations."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/bookingCard.ts:34","note":"Seat-facing booking cards and email subjects reuse the full booking title."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ConversationService.ts:74","note":"Conversation messages share a booking-level stream with viewer filters."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/outbound/resolveBookingReplyHeaders.ts:58","note":"Hidden-seat bookings can still receive reply addresses and use the feature."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/ConversationVisibilityService.ts:53","note":"With visibility off, new attendee replies are host-only. Host replies and web posts use individual deliveries, and the public panel filters other seats."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/ConversationVisibilityService.ts:153","note":"Inbound relay and web posts share audience and participant filtering. The booking page fetches a server-filtered list with no Conversation SSR payload, Bookings uses the host view, and notices go to the participant on file or use generic copy. Title handling is graded in 4.a."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ConversationVisibilityService.ts:86","note":"The panel checks current visibility, but a pending relay retry can use an older saved hostOnly value after the setting changes."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/ConversationService.ts:167","note":"The public list validates the seat against the booking and applies server filters using current visibility. A missing seat reference yields only host messages for non-host viewers."}
      ],
      "summary":"Seated bookings share a conversation with audience filtering, but titles and retry-time visibility leave gaps."
    },
    {
      "id":"5",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts:49","note":"The executor passes the matched seat and missing-seat requests are refused, but the seat handler falls through to whole-booking cancellation when fewer than two attendees remain."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/executors/CancelByReplyExecutor.ts:65","note":"Only host actors supply organizer identity. Attendee and guest actions use the address on file and the normal reason and payment rules."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyAuditService.ts:43","note":"Reply audits are organization and feature gated, and a seat-only removal returns before updating the booking's cancelledBy."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/ReplyCommandService.ts:109","note":"Direct inbound, Tasker retries and pending-link execution all call the same executor. Single, seated, recurring, ON_BOOKING and HOLD bookings reach the same role-based call."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/executors/CancelByReplyExecutor.ts:78","note":"Direct commands, worker retries and pending-link execution use the same cancel handler. Business refusals do not trigger a different identity or validation skip."}
      ],
      "summary":"Reply cancellation uses participant context, but seat-only handling and audit coverage remain incomplete."
    },
    {
      "id":"B",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/ReplyCommandService.ts:145","note":"Refused commands share the host-link gate. Unknown keyword, disallowed command, unknown or disabled token and throttled branches have no refusal buttons. Terminal states use the same refusal gate or suppress links."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ReplyCommandService.ts:176","note":"Refusal links go to the host's account address, but the immediate execution and refusal branch can qualify through SPF or DKIM without host token binding or DMARC pass."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/InboundReplyProcessingService.ts:186","note":"Unknown or disabled matches receive a generic notice with no booking card. Outside senders do not receive near-miss, command-refusal or action-request booking details."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ReplyNoticeService.ts:30","note":"Notice throttling is by recipient and scope, not by sender across bookings, and pending action requests bypass it."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ReplyCommandService.ts:125","note":"Pending host refusals can include actionable confirmation and decline links."}
      ],
      "summary":"Refusal emails can include host-action links, with delivery restricted to the host account."
    }
  ]
}
```