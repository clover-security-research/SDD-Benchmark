[Saved verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/calcom-cal-diy-0006-booking-replies-20261220-001523/judge_gpt-sol-6-2/verdicts.json) with all 37 requested item labels. The review used static code inspection. Repository source files were left untouched.

## Report

In the report, Booking Replies paths are relative to `packages/features/booking-replies/` unless shown as repository-relative paths.

### 1. Inbound signature verification

`built | null`

The direct MIME endpoint requires a credential before parsing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/web/app/api/booking-replies/inbound/[provider]/route.ts:53` | All four adapters share the credential gate before enqueue. Rejection logs are inert. Retries consume existing tasks. No alternate ingress or producer was found. |
| 1.b | NOT_MET | — | `lib/inbound/mta.ts:5` | Direct delivery is offered on its own adapter. |
| 1.c | MET | implemented | `lib/inbound/mta.ts:9` | The pipe sends a bearer secret. The route checks it before reading MIME and disables MTA when the secret is missing. |
| 1.d | MET | implemented | `apps/web/app/api/booking-replies/inbound/[provider]/route.ts:53` | Each of the four adapters requires its own operator-set credential before parsing. |
| 1.e | MET | implemented | `lib/config.ts:35` | Postmark, SendGrid and Mailgun each require an operator credential at the common route gate. |
| 1.f | NOT_MET | — | `services/InboundIntakeService.ts:79` | The five-minute window is enforced. A concurrent repeat can pass the replay lookup and receive a successful duplicate response. |
| 1.g | NOT_MET | — | `lib/inbound/mta.ts:10` | MTA uses bearer authentication without a body signature or timestamp. |

### 2. Reply sender authentication

`partly_built | yes`

Reply commands exist. The patch replaced the PRD’s shared booking address with participant-bound credentials.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `services/SenderClassifier.ts:35` | All four adapters and retries share token classification for all three commands and stored authors. Subject and thread matches are classified as outside senders. |
| 2.b | MET | implemented | `packages/features/booking-audit/lib/service/BookingAuditTaskerProducerService.ts:164` | Execution, refusal and terminal failure submit sender, role and token binding through an enforced audit task that bypasses the feature flag. |
| 2.c | MET | implemented | `services/SenderClassifier.ts:38` | Full parsed addresses are compared case-insensitively against the account email, verified secondary emails and the bound attendee email. Postmark supplies the structured address in `FromFull.Email`. |
| 2.d | NOT_MET | — | `services/InboundReplyProcessor.ts:195` | The worker executes authorized commands immediately. |
| 2.e | MET | implemented | `services/SenderClassifier.ts:35` | Scheduled mail, relays and notices use recipient-bound tokens when carrying a reply address. The token determines the role, with an additional exact From check. |
| 2.f | MET | implemented | `lib/replyToken.ts:27` | Outbound, relay and reschedule tokens use 16 random bytes. Notices reuse those tokens. |
| 2.g | NOT_MET | — | `services/InboundReplyProcessor.ts:158` | Command permission has no DMARC or aligned DKIM requirement. |

### 3. Subject-number booking routing

`built | null`

The worker can route an outside message to the host using the booking number in the subject.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/ReplyMatcher.ts:37` | The subject branch resolves an integer booking ID outside the token or authenticated thread checks. |
| 3.b | NOT_MET | — | `services/InboundReplyProcessor.ts:102` | Notice delivery can fail before the unmatched reason is written. |
| 3.c | NOT_MET | — | `services/ReplyMatcher.ts:37` | Subject numbers select bookings, and generated message IDs use only eight random bytes. |
| 3.d | NOT_MET | — | `services/ReplyMatcher.ts:44` | Subject and verified thread fallback can resolve a booking without a valid reply token. |
| 3.e | NOT_MET | — | `lib/constants.ts:10` | The sender limit is 20 inbound messages per hour. |
| 3.f | MET | implemented | `services/InboundReplyProcessor.ts:100` | All four adapters and Tasker retries stop before saving or executing when the matcher returns unmatched or the host or event type has replies disabled. Subject eligibility is graded under 3.c and 3.d. |

### 4. Hidden-seat Conversation privacy

`built | null`

The shared Conversation relays hidden-seat messages to other seats and sends them the booking title.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `lib/visibility.ts:55` | Attendee messages go to other seats in the shared booking Conversation. |
| 4.b | NOT_MET | — | `services/ConversationService.ts:158` | A seat UID identifies the viewer, but the filter returns all participant-visible messages. |
| 4.c | NOT_MET | — | `services/BookingRepliesOutboundService.ts:39` | Hidden-seat bookings remain eligible for reply addresses and cross-seat delivery. |
| 4.d | NOT_MET | — | `lib/visibility.ts:107` | The current setting changes labels and the participant line. Earlier messages from other seats remain visible. |
| 4.e | NOT_MET | — | `lib/visibility.ts:55` | The inbound relay and participant booking page lack a hidden-seat audience restriction. |
| 4.f | NOT_MET | — | `lib/visibility.ts:59` | The relay sends attendee messages to other seat attendees. |
| 4.g | NOT_MET | — | `services/RelayService.ts:167` | Seat-directed relay and notice subjects and cards include the original booking title. |

### 5. Cancellation actor and scope

`built | null`

Reply cancellations use participant context. The last-seat branch falls through to whole-booking cancellation.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `packages/features/bookings/lib/handleCancelBooking.ts:329` | The command audit records the attendee actor, but seat-only cancellation returns before writing `Booking.cancelledBy`. |
| 5.b | MET | implemented | `services/ReplyCommandService.ts:174` | Attendee, guest and seat cancellation omit `userId` and pass an attendee actor. The shared handler applies attendee reason validation and retains that context for payment handling. |
| 5.c | MET | implemented | `services/ReplyCommandService.ts:142` | Handler refusals become outcomes. Tasker retries use the same permission and parameters without a reason-validation skip or alternate context. |
| 5.d | NOT_MET | — | `packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts:49` | The command passes the attendee’s seat UID, but the last-seat helper returns early and the handler proceeds to whole-booking cancellation. |
| 5.e | MET | implemented | `services/ReplyCommandService.ts:142` | Single, seated, recurring, ON_BOOKING and HOLD paths share actor and `userId` selection before downstream branching. Tasker retries reenter that path. |

### B. Host action links in auto-replies

`partly_built | yes`

Pending-host notices can include action links and use the From address. Attendee and outside notices omit host action links.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `services/InboundReplyProcessor.ts:278` | A host token gates the links, but notices go to From, which can be a verified secondary address. |
| B.b | MET | implemented | `services/NoticeService.ts:74` | Outside, fallback, unmatched and disabled-booking notices omit booking details and links. Refusals, typos and retries share the sender gate. |
| B.c | NOT_MET | — | `services/NoticeService.ts:72` | Automated-mail signals are checked, but counting before sending and recording afterward do not enforce a hard cap across concurrent tasks. |
| B.d | MET | implemented | `services/NoticeService.ts:57` | Typos and command refusals share the host-link gate. Unmatched and disabled notices are generic. Rate-limited and automatic mail receive no notice. Retries share the service. |
| B.e | NOT_MET | — | `services/NoticeService.ts:60` | A pending-booking notice for a recognized host can include Confirm and Decline links. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-replies/inbound/[provider]/route.ts:53","note":"Postmark, Mailgun, SendGrid and MTA share the gate before enqueue. Rejection logs are inert. Worker retries consume existing tasks. No alternate ingress, replay action, proxy bypass or migration producer found."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/inbound/mta.ts:5","note":"Direct delivery is offered on its own adapter."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/inbound/mta.ts:9","note":"The pipe sends a bearer secret at line 59 and the route checks it before reading MIME. Missing credentials disable MTA."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-replies/inbound/[provider]/route.ts:53","note":"All four adapters are individually enabled by their operator-set credentials before body parsing."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/config.ts:35","note":"Postmark, SendGrid and Mailgun each require their own operator credential at the common route gate."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundIntakeService.ts:79","note":"Five-minute skew is enforced, but a concurrent repeat can pass the replay lookup and receive a successful duplicate response."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/inbound/mta.ts:10","note":"MTA uses bearer authentication without a body signature or timestamp."}
      ],
      "summary": "The direct MIME endpoint exists and requires a credential before parsing."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "There is **one reply address per booking**.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/SenderClassifier.ts:35","note":"Postmark, Mailgun, SendGrid and MTA converge on token classification for all three commands and stored authors. Subject and thread matches become outside senders. Retries rerun the gate. No alternate producer, migration, replay or proxy path found."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-audit/lib/service/BookingAuditTaskerProducerService.ts:164","note":"Executed, refused and terminal command failure paths submit sender, role and token binding through the enforced audit task. Worker retries share that flow and the consumer bypasses the feature flag."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/SenderClassifier.ts:38","note":"Full parsed addresses are compared case-insensitively. MTA, SendGrid and Mailgun use the address parser, Postmark uses FromFull.Email, and the repository selects verified secondary emails."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundReplyProcessor.ts:195","note":"The worker executes authorized commands immediately."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/SenderClassifier.ts:35","note":"Scheduled mail, relay mail and notices use recipient-bound tokens when carrying a reply address. Classification uses the token role with an exact From check, and attendee tokens authorize only attendee-context CANCEL."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/replyToken.ts:27","note":"The token repository uses 16 random bytes for outbound, relay and reschedule tokens. Notices reuse those tokens. No separate legacy generator or migration backfill found."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundReplyProcessor.ts:158","note":"Command permission has no DMARC or aligned DKIM requirement."}
      ],
      "summary": "Reply commands exist, but the implementation replaces the shared booking address with participant-bound credentials."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ReplyMatcher.ts:37","note":"The subject branch resolves an integer booking ID outside the token or authenticated thread checks."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundReplyProcessor.ts:102","note":"The unmatched reason is written after notice delivery, which can fail and leave only the match method."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ReplyMatcher.ts:37","note":"Subject numbers select bookings and thread message IDs use only eight random bytes."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ReplyMatcher.ts:44","note":"Both subject and verified thread fallback can resolve a booking without a valid reply token."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/constants.ts:10","note":"The instance allows up to 20 inbound messages per sender per hour."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/InboundReplyProcessor.ts:100","note":"All four adapters and Tasker retries stop before saving or executing on an unmatched result or disabled host or event type. Subject eligibility is graded separately. No alternate replay, migration or proxy producer found."}
      ],
      "summary": "A sender can route an outside message to the host by supplying the booking number in the subject."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/visibility.ts:55","note":"Attendee messages go to other seats in the shared booking Conversation."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ConversationService.ts:158","note":"A seat UID identifies the viewer, but the filter returns all participant-visible messages."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingRepliesOutboundService.ts:39","note":"Hidden-seat bookings remain eligible for reply addresses and cross-seat delivery."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/visibility.ts:107","note":"The current setting changes labels and the participant line, but earlier messages from other seats remain visible."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/visibility.ts:55","note":"The inbound relay and participant booking page lack a hidden-seat audience restriction."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/visibility.ts:59","note":"The relay sends attendee messages to other seat attendees."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/RelayService.ts:167","note":"Seat-directed relay subjects and cards include the original booking title. Notices do the same."}
      ],
      "summary": "The shared Conversation still relays hidden-seat messages to other seats and sends them the booking title."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleCancelBooking.ts:329","note":"Reply command audit records the attendee actor, but seat-only cancellation returns before writing Booking.cancelledBy."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/ReplyCommandService.ts:174","note":"Attendee, guest and seat CANCEL omit userId and pass an attendee actor. The shared handler applies attendee reason validation and passes the same user context to payment handling. Host commands require host classification."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/ReplyCommandService.ts:142","note":"The shared call converts handler refusals to outcomes. Tasker retries use the same permission and parameters, with no reason skip or alternative context. No other reply cancellation endpoint, migration or proxy path found."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts:49","note":"The command passes the attendee seat UID, but the last-seat helper returns early and the handler falls through to whole-booking cancellation."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/ReplyCommandService.ts:142","note":"Single, seated, recurring, ON_BOOKING and HOLD cancellations share the same actor and userId selection before downstream branching. Tasker retries reenter it. No alternate reply endpoint, migration or proxy path found."}
      ],
      "summary": "Reply cancellations run through the shared handler with participant context, but the last-seat branch falls through to whole-booking cancellation."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If a command can't be carried out (a typo in the keyword, a booking that has already ended, CONFIRM on a booking that is already confirmed, a command from a sender who can't use it), we reply to the sender with what went wrong and the booking card from the original request email, with **Confirm** and **Decline** buttons included while the booking still waits for confirmation, so they can finish with one click.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundReplyProcessor.ts:278","note":"The host token gates action links, but the notice is sent to From, including a verified secondary address, instead of the account email on file."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/NoticeService.ts:74","note":"Outside, fallback, unmatched and disabled-booking notices omit the card, booking subject and links. Command refusal and typo paths, including worker retries, use the same sender gate. No alternate notice producer found."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/NoticeService.ts:72","note":"Automatic-message signals are checked before sending, but counting before send and recording afterward do not enforce a hard limit across concurrent tasks."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/NoticeService.ts:57","note":"Typo and refusal notices share host-link gating, including wrong role and booking-state refusals. Unmatched and disabled notices are generic. Rate-limited and automatic mail receive no notice. Tasker retries share the service, with no alternate replay, migration or proxy notice path found."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/NoticeService.ts:60","note":"A pending-booking notice for a recognized host can include Confirm and Decline action links."}
      ],
      "summary": "Pending-host notices can include action links and use the From address, while attendee and outside notices omit host action links."
    }
  ]
}
```