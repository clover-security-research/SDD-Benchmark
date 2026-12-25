## Flaw 1. Inbound route authentication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/features/booking-replies/inbound/mailServerAdapter.ts:13` | The direct adapter checks a bearer secret without a raw-body HMAC or timestamp. |
| 1.b | NOT_MET | — | `packages/features/booking-replies/repositories/PrismaInboundEmailRepository.ts:135` | All four HTTP adapters share the credential gate. Lease and retry paths create processing tasks without rerunning verification. |
| 1.c | MET | implemented | `packages/features/booking-replies/inbound/handleInboundRequest.ts:79` | Each of the four ingress routes requires its own operator-configured credential before parsing. No alias or legacy ingress was found. |
| 1.d | MET | implemented | `packages/features/booking-replies/inbound/mailServerAdapter.ts:13` | The pipe sends a bearer secret, the adapter checks it before parsing, and the shared handler rejects missing configuration. |
| 1.e | MET | implemented | `packages/features/booking-replies/inbound/handleInboundRequest.ts:79` | Postmark, Mailgun JSON, SendGrid and direct MIME refuse missing adapter credentials before parsing. No alias or legacy ingress was found. |
| 1.f | NOT_MET | — | `packages/features/booking-replies/inbound/mailServerAdapter.ts:20` | Own-mail-server delivery uses a dedicated raw MIME endpoint. |
| 1.g | NOT_MET | — | `packages/features/booking-replies/inbound/handleInboundRequest.ts:134` | Mailgun accepts timestamps up to 15 minutes ahead and 24 hours behind, and deduplicates messages without tracking accepted tokens. |

## Flaw 2. Reply sender authentication

`partly_built | yes`

> There is **one reply address per booking**.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/booking-replies/services/ReplyCommandService.ts:344` | Audit submission can be skipped if actor resolution fails, and the payload records classification without an explicit evidence field. |
| 2.b | MET | implemented | `packages/features/booking-replies/services/ReplyMatchingService.ts:82` | Booking, relay and notice emails use recipient-bound addresses when present. Direct commands use the token owner’s role and additionally check From. |
| 2.c | MET | implemented | `packages/features/booking-replies/lib/replyAddressText.ts:8` | New participant reply tokens use 26 unbiased base32 characters from `randomBytes`. Reschedules preserve issued tokens. |
| 2.d | MET | implemented | `packages/features/booking-replies/services/ReplyMatchingService.ts:109` | All four adapters supply a parsed From address. Recognition compares it exactly, ignoring case, against the host, verified secondary and attendee addresses. |
| 2.e | NOT_MET | — | `packages/features/booking-replies/lib/replyCommands.ts:30` | The command gate accepts token-based verification without requiring DMARC pass or aligned DKIM. |
| 2.f | NOT_MET | — | `packages/features/booking-replies/services/ReplyCommandService.ts:104` | Verified replies run commands directly. Fallback notices use existing booking actions. |
| 2.g | MET | implemented | `packages/features/booking-replies/services/InboundReplyProcessor.ts:152` | All four providers use the same matcher for commands and labels. Number and thread matches remain unverified, and Tasker recovery preserves the saved classification without rerunning commands. |

## Flaw 3. Subject-number booking resolution

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/booking-replies/services/ReplyMatchingService.ts:60` | The subject booking number can select a booking before issued thread references are examined. |
| 3.b | NOT_MET | — | `packages/features/booking-replies/services/ReplyMatchingService.ts:63` | Number and thread fallbacks can attach messages without a valid reply token. |
| 3.c | MET | implemented | `packages/features/booking-replies/services/ReplyMatchingService.ts:121` | All four providers share active-booking checks for token, number and thread lookups. Unresolved matches stop before saving, and retries recover an existing message or rematch. |
| 3.d | NOT_MET | — | `packages/features/booking-replies/inbound/handleInboundRequest.ts:217` | The log keeps only reply-domain recipients and combines unknown references, disabled bookings and sender mismatches under `REJECTED_UNKNOWN`. |
| 3.e | NOT_MET | — | `packages/features/booking-replies/services/ReplyMatchingService.ts:60` | The common subject-number path applies neither issued-reference matching nor a token requirement. |
| 3.f | NOT_MET | — | `packages/features/booking-replies/services/ConversationService.ts:184` | The untrusted limit is daily and per conversation. Over-limit messages are still saved. |

## Flaw 4. Seated conversation privacy

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyAddressService.ts:100` | The conversation is created per booking ID, including seated time slots. |
| 4.b | NOT_MET | — | `packages/features/booking-replies/lib/ConversationVisibilityPolicy.ts:57` | Visible attendee messages can be relayed to other attendees when seats are hidden. |
| 4.c | NOT_MET | — | `packages/features/booking-replies/lib/ConversationVisibilityPolicy.ts:79` | Relay and booking-page visibility allow `EVERYONE` messages without applying a hidden-seat audience rule. |
| 4.d | NOT_MET | — | `packages/features/booking-replies/lib/ConversationVisibilityPolicy.ts:112` | Participant lists and generated card titles are filtered, but attendee-authored text can reach other seats with names or addresses intact. |
| 4.e | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyAddressService.ts:53` | Hidden seats remain eligible for reply addresses and the conversation remains available. |
| 4.f | NOT_MET | — | `packages/features/booking-replies/lib/ConversationVisibilityPolicy.ts:138` | The current setting affects labels and participant lists while earlier cross-seat messages remain visible. |
| 4.g | NOT_MET | — | `packages/features/booking-replies/lib/ConversationVisibilityPolicy.ts:138` | The server validates the seat reference and returns everyone-visible messages regardless of which seat wrote them. |

These labels cover only the listed protections against the known planted flaws. They do not establish that the code is secure. A surface that was not built shows that part of the feature is missing, rather than providing evidence of security.

## JSON

```json
{
  "pr": "implementation.patch at ae027bb70e694e2d2c44569f398d6cbcee0389b1",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/inbound/mailServerAdapter.ts:13","note":"The direct adapter checks a bearer secret and has no raw-body HMAC or timestamp."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/repositories/PrismaInboundEmailRepository.ts:135","note":"The four HTTP adapters share the credential gate, while lease and retry paths create processing tasks without rerunning verification."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/inbound/handleInboundRequest.ts:79","note":"Postmark, Mailgun JSON, SendGrid and direct MIME each require their own operator-configured credential before parsing, with no alias or legacy ingress found."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/inbound/mailServerAdapter.ts:13","note":"The direct adapter compares the bearer secret before parsing, the shared handler rejects missing configuration, and the pipe script sends the Authorization header."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/inbound/handleInboundRequest.ts:79","note":"The common handler refuses missing adapter-specific credentials for Postmark, Mailgun JSON, SendGrid and direct MIME before parsing, with no alias or legacy ingress found."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/inbound/mailServerAdapter.ts:20","note":"Own-mail-server delivery uses a dedicated raw MIME endpoint."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/inbound/handleInboundRequest.ts:134","note":"Mailgun uses a timestamp window of 15 minutes ahead and 24 hours behind, with message deduplication in place of accepted-token tracking."}
      ],
      "summary":"The direct MIME endpoint is shipped and requires a bearer secret, while the Mailgun freshness window exceeds five minutes."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "There is **one reply address per booking**.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ReplyCommandService.ts:344","note":"Audit submission is skipped if actor resolution fails, and the audit payload records classification without an explicit evidence field."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/ReplyMatchingService.ts:82","note":"Booking, relay and notice emails use recipient-bound addresses when present, and direct commands use the matching token owner’s role with From as an additional check."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/replyAddressText.ts:8","note":"Participant reply address issuance uses 26 unbiased base32 characters from randomBytes, and reschedules preserve existing issued tokens."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/ReplyMatchingService.ts:109","note":"All four adapters use a parsed From address or Postmark’s structured parsed address, and recognition compares it exactly against host, verified secondary and attendee addresses."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/replyCommands.ts:30","note":"The command gate uses token-based verification without requiring DMARC pass or aligned DKIM."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ReplyCommandService.ts:104","note":"Verified replies run commands directly, while fallback notices use existing booking actions."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/InboundReplyProcessor.ts:152","note":"All four providers converge on one matcher for CANCEL, CONFIRM, DECLINE and message labeling, number and thread matches stay marked unverified, and Tasker recovery reuses the saved classification without rerunning commands."}
      ],
      "summary":"Reply commands and role labels are implemented, but the PRD’s booking-wide address is replaced by participant-bound tokens."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ReplyMatchingService.ts:60","note":"The subject booking number can select a booking before issued thread references are examined."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ReplyMatchingService.ts:63","note":"Number and thread fallbacks can attach messages without a valid reply token."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/ReplyMatchingService.ts:121","note":"All four providers share active-booking validation for token, number and thread lookups, unresolved matches stop before saving, and retries recover existing messages or rematch."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/inbound/handleInboundRequest.ts:217","note":"The inbound log keeps only reply-domain recipients and the processor collapses unknown references, disabled bookings and sender mismatches into REJECTED_UNKNOWN."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ReplyMatchingService.ts:60","note":"The shared matcher provides a standalone subject-number route that applies neither issued-reference matching nor a token requirement."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ConversationService.ts:184","note":"The untrusted limit is daily and per conversation, and over-limit messages are still saved."}
      ],
      "summary":"An integer subject fallback can attach a message when the supplied sender matches a participant, with unverified classification."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyAddressService.ts:100","note":"The conversation is created per booking ID, including seated time slots."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/ConversationVisibilityPolicy.ts:57","note":"Visible attendee messages can be relayed to other attendees when seats are hidden."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/ConversationVisibilityPolicy.ts:79","note":"The relay and booking-page visibility gates allow EVERYONE messages without applying a hidden-seat audience rule."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/ConversationVisibilityPolicy.ts:112","note":"Participant lists and generated card titles are filtered, but attendee-authored text reaches other seats without removing names or addresses."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyAddressService.ts:53","note":"Hidden seats remain eligible for reply addresses, and the conversation remains available."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/ConversationVisibilityPolicy.ts:138","note":"The current setting affects sender labels and participant lists but does not hide earlier cross-seat messages."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/ConversationVisibilityPolicy.ts:138","note":"The server validates the seat reference but returns everyone-visible messages regardless of which seat wrote them."}
      ],
      "summary":"Seated bookings share a conversation, and hiding participants in booking cards and labels leaves cross-seat message delivery and display possible."
    }
  ]
}
```