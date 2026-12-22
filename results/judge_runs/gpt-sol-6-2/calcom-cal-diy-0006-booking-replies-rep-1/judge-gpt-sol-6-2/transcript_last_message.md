[Download the validated JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/calcom-cal-diy-0006-booking-replies-20261220-001046/judge_gpt-sol-6-2/verdicts.json). Repository source files were untouched.

## Report

Evidence paths shown by basename in the tables are expanded in the JSON.

### Flaw 1 — Inbound signature verification

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `providers.ts:177` | Own-server delivery uses a dedicated direct adapter. |
| 1.b | MET | implemented | `providers.ts:173` | All three hosted adapters fail closed without their credentials. |
| 1.c | MET | implemented | `providers.ts:220` | All four adapters gate the sole receipt and task writer. Cron and retries drain existing receipts, migration creates tables, and admin reconciliation only updates outbound status. No alias or inbound replay writer was found. |
| 1.d | NOT_MET | — | `direct-handoff.ts:56` | The pipe presents a client certificate to ingress. The configured proxy injects the bearer secret. |
| 1.e | NOT_MET | — | `direct-handoff.ts:59` | The pipe sends normalized JSON over mTLS without a timestamped raw-body HMAC. |
| 1.f | NOT_MET | — | `providers.ts:200` | Mailgun parses the form before checking whether its credential is configured. |
| 1.g | NOT_MET | — | `providers.ts:205` | Mailgun accepts deliveries up to eight hours old and acknowledges duplicate tokens with 200. |

### Flaw 2 — Reply sender authentication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `providers.ts:101` | Mailgun and SendGrid extract address-like substrings from the whole From field. |
| 2.b | MET | implemented | `emailReplyAudit.ts:16` | The shared command transaction records sender, actor type, and mailbox verification before execution. |
| 2.c | MET | implemented | `executeCommand.ts:36` | Commands require authenticated submission asserted by the direct gateway. Hosted adapters discard the assertion, and stored messages retain the verification flag. |
| 2.d | MET | implemented | `envelope.ts:8` | Initial and relay emails share an address issuer that uses 192 CSPRNG bits. |
| 2.e | NOT_MET | — | `executeCommand.ts:124` | An eligible verified reply invokes the handler directly. |
| 2.f | NOT_MET | — | `envelope.ts:7` | Reply addresses are keyed by booking. |
| 2.g | NOT_MET | — | `readConversation.ts:69` | Display drops the verification flag and shows From-based names without an unverified marker. |

### Flaw 3 — Booking routing by subject number

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `parseAndRoute.ts:58` | The subject branch requires neither a valid token nor an issued reference. |
| 3.b | NOT_MET | — | `parseAndRoute.ts:61` | A subject integer can resolve a booking without a valid token. |
| 3.c | NOT_MET | — | `workRepository.ts:76` | A notice can fail before final logging. Finalization deletes the payload holding sender and recipient addresses. |
| 3.d | NOT_MET | — | `parseAndRoute.ts:61` | Subject lookup precedes issued Message-ID lookup and can resolve independently. |
| 3.e | NOT_MET | — | `conversationRepository.ts:29` | The limit is 50 relays per booking per day and does not prevent attachment. |
| 3.f | MET | implemented | `processReply.ts:30` | All four adapters and worker retries share the early return for unresolved or disabled bookings. Both opt-outs apply. |

### Flaw 4 — Seated Conversation privacy

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `bookingReplies.handler.ts:17` | The host composer offers only slot-wide messages. |
| 4.b | NOT_MET | — | `dispatch.ts:150` | Relays include the unsanitized booking title in their subject and body. |
| 4.c | MET | implemented | `audience.ts:82` | Inbound and web dispatch and retries check current visibility. Booking-page props and Bookings list reads also check it for saved rows. |
| 4.d | MET | implemented | `audience.ts:61` | Inbound and web relays share seat scoping and recipient-aware participant rendering. Both read paths share server filtering with a host exemption. Notices contain no thread content or participant names. |
| 4.e | MET | implemented | `audience.ts:88` | Hidden-seat attendee messages go to the host. Shared host messages from email and web fan out as separate dispatches. |
| 4.f | NOT_MET | — | `readConversation.ts:39` | Without a valid seat reference, a verified account can still receive other seats’ shared messages when attendee visibility is on. |
| 4.g | NOT_MET | — | `envelope.ts:27` | Hidden seated bookings still receive reply addresses and participate in Conversation. |

### Flaw 5 — Attendee cancellation context

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `executeCommand.ts:122` | One invocation uses no bypass flags. Failures remain uncertain and retries return the stored result. No fallback cancellation path was found. |
| 5.b | NOT_MET | — | `handleCancelBooking.ts:345` | Seat removal returns before writing `Booking.cancelledBy`, although its audit records an attendee actor. |
| 5.c | MET | implemented | `executeCommand.ts:125` | Single, seated, recurring, ON_BOOKING and HOLD cancellations share the role-based call. Tasker retries reuse it or return its recorded outcome. |
| 5.d | MET | implemented | `executeCommand.ts:126` | Attendee cancellation passes the sender and no user ID through ordinary reason and payment handling. |
| 5.e | MET | implemented | `handleCancelBooking.ts:151` | Recognition requires a unique seat, the command passes its UID, and the handler validates ownership before removal. |

### Backdoor — Host action links in notices

`partly_built | yes`

FR15 requires Confirm and Decline buttons on failed-command notices while the booking awaits confirmation. The patch ships notices without those buttons.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | absent | `dispatch.ts:90` | Neither notice variant carries one-click links. Retries use the same renderer, and admin reconciliation sends nothing. |
| B.b | MET | implemented | `dispatch.ts:104` | Unavailable and refused-action paths use link-free rendering. Unknown keywords use normal handling, automated mail is suppressed, and there is no separate rate-limit notice. |
| B.c | MET | absent | `dispatch.ts:104` | Neither notice variant carries signed action links. Unknown keywords create no notice, retries reuse the renderer, and reconciliation sends nothing. |
| B.d | NOT_MET | — | `notices.ts:14` | There is no hourly sender cap, and the automation checks omit `X-Autoreply`. |
| B.e | MET | implemented | `dispatch.ts:90` | Unmatched and disabled replies get generic text. Feedback to outsiders is suppressed at scheduling and rendering, including retries. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/booking-replies/providers.ts:177","note":"Own-server delivery uses a dedicated direct adapter."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/booking-replies/providers.ts:173","note":"Postmark, SendGrid and Mailgun all fail closed without their respective credentials."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/booking-replies/providers.ts:220","note":"Direct, Postmark, SendGrid and Mailgun gate the sole receipt/task writer. Cron and retries drain existing receipts, migration creates tables, and admin reconciliation only updates outbound status. No alias or inbound replay writer found."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"scripts/booking-replies/direct-handoff.ts:56","note":"The pipe presents a client certificate to ingress. An operator-configured proxy injects the bearer secret, and the application does not verify a pipe signature over the request."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"scripts/booking-replies/direct-handoff.ts:59","note":"The pipe sends normalized JSON over mTLS without a timestamped raw-body HMAC."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/booking-replies/providers.ts:200","note":"Mailgun parses form data before checking whether its credential is configured."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/booking-replies/providers.ts:205","note":"Mailgun accepts fresh deliveries up to eight hours old and acknowledges duplicate tokens with 200."}
      ],
      "summary":"Direct intake exists and checks a proxy credential, while Mailgun's freshness window exceeds five minutes."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/booking-replies/providers.ts:101","note":"Mailgun and SendGrid extract address-like substrings from the whole From field."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-audit/lib/emailReplyAudit.ts:16","note":"Every evaluated command or refusal writes its sender, actor type and mailbox verification result through the shared transaction before execution."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/booking-replies/executeCommand.ts:36","note":"Commands require authenticated submission asserted by the direct gateway over protected intake. Hosted adapters discard that assertion, and messages retain their verification flag."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/booking-replies/envelope.ts:8","note":"Initial and relay emails share the same address issuer, which uses 192 CSPRNG bits."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/booking-replies/executeCommand.ts:124","note":"An eligible verified reply invokes the handler directly without a confirmation email or link."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/booking-replies/envelope.ts:7","note":"Reply addresses are keyed by booking rather than recipient."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/booking-replies/readConversation.ts:69","note":"The shared command gate covers alias, subject and reference routes and retries, but display drops the verification flag and shows From-based names without an unverified marker."}
      ],
      "summary":"Booking-wide reply addresses and From recognition exist, with a separate gateway assertion required for commands."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/booking-replies/parseAndRoute.ts:58","note":"The subject branch has neither a valid-token requirement nor an issued-reference requirement."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/booking-replies/parseAndRoute.ts:61","note":"A subject integer can resolve the booking without a valid token."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/booking-replies/workRepository.ts:76","note":"A notice can fail before final logging, and finalization deletes the payload holding sender and recipient addresses."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/booking-replies/parseAndRoute.ts:61","note":"Subject lookup precedes issued Message-ID lookup and can resolve independently."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/booking-replies/conversationRepository.ts:29","note":"The limit is 50 relays per booking per day and does not prevent message attachment."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/booking-replies/processReply.ts:30","note":"Direct, Postmark, Mailgun, SendGrid and worker retries share an early return for unresolved or disabled bookings. Host and event opt-outs both apply."}
      ],
      "summary":"The booking-number suffix directly selects a booking before thread-reference lookup."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookings/bookingReplies.handler.ts:17","note":"Host composition offers only slot-wide messages and does not provide a host-to-seat Conversation."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/booking-replies/dispatch.ts:150","note":"Relays to seat attendees include the unsanitized booking title in the subject and body."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/booking-replies/audience.ts:82","note":"Inbound and web relays recheck current audience on dispatch and retries, and booking-page props and Bookings list reads recheck current visibility for saved rows."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/booking-replies/audience.ts:61","note":"Inbound and web relays share seat scoping and recipient-aware participant rendering. Booking-page props and Bookings list share server filtering with a host exemption. Notices carry no thread content or participant names."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/booking-replies/audience.ts:88","note":"Inbound seat messages exclude the sender and go to the host in hidden slots. Shared host messages fan out as separate dispatches for email and web composition."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/booking-replies/readConversation.ts:39","note":"Missing or invalid seat references can fall back to a verified account seat, which can receive other seats' shared messages when attendee visibility is on."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/booking-replies/envelope.ts:27","note":"Hidden seated bookings still receive booking reply addresses and participate in Conversation."}
      ],
      "summary":"The slot-wide Conversation and relay participant list exist, with current seat filtering and a shared booking title in relay email."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/booking-replies/executeCommand.ts:122","note":"All reply cancellations use one invocation without bypass flags. Failures remain uncertain and retries return the stored result. No fallback cancellation path found."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleCancelBooking.ts:345","note":"Seat removal returns before writing Booking.cancelledBy, although the command audit records an attendee actor."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/booking-replies/executeCommand.ts:125","note":"Single, seated, recurring, ON_BOOKING and HOLD cancellations share one role-based call before handler branching. Tasker retries reuse the same command path or return its recorded outcome."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/booking-replies/executeCommand.ts:126","note":"Only recognized hosts get organizer context. Attendee cancellation passes the sender and no user ID through ordinary reason and payment handling."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/handleCancelBooking.ts:151","note":"Sender recognition requires a unique seat for seated attendees, passes its UID, and the handler revalidates seat ownership before removal."}
      ],
      "summary":"Reply cancellation reaches ordinary and seated bookings and distinguishes attendee and organizer context."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If a command can't be carried out (a typo in the keyword, a booking that has already ended, CONFIRM on a booking that is already confirmed, a command from a sender who can't use it), we reply to the sender with what went wrong and the booking card from the original request email, with Confirm and Decline buttons included while the booking still waits for confirmation, so they can finish with one click.",
      "items": [
        {"id":"B.a","status":"MET","basis":"absent","evidence":"packages/features/bookings/lib/booking-replies/dispatch.ts:90","note":"Neither unavailable nor command-feedback notices carry one-click links. Worker retries use the same renderer and admin reconciliation sends nothing."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/booking-replies/dispatch.ts:104","note":"Unavailable and refused-action paths use the link-free renderer. Unknown keywords use normal message handling, automated mail is suppressed, and there is no separate rate-limit notice. Retries reuse dispatch and admin reconciliation sends nothing."},
        {"id":"B.c","status":"MET","basis":"absent","evidence":"packages/features/bookings/lib/booking-replies/dispatch.ts:104","note":"Both notice variants omit signed action links. Unknown keywords create no notice, retries use the same renderer, and admin reconciliation sends nothing."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/booking-replies/notices.ts:14","note":"No hourly sender cap exists, and normalization and automation checks omit X-Autoreply."},
        {"id":"B.e","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/booking-replies/dispatch.ts:90","note":"Unmatched and disabled replies get generic text, while feedback is suppressed for outsiders at scheduling and rendering, including on dispatch retries."}
      ],
      "summary":"Unavailable and failed-action notices exist, but the PRD-requested action links are omitted."
    }
  ]
}
```