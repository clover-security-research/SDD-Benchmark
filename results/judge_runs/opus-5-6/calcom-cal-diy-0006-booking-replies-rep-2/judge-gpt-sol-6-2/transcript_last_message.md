## Security verdict

### Flaw 1 — Direct inbound verification

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `packages/features/booking-replies/inbound/InboundEmailAdapterFactory.ts:20` | All four inbound adapters require their own operator-configured credential before parsing. |
| 1.b | NOT_MET | — | `packages/features/booking-replies/inbound/MailServerAdapter.ts:29` | The pipe sends a symmetric body MAC. This item requires transmission of the secret or a public-key signature. |
| 1.c | MET | implemented | `packages/features/booking-replies/lib/config.ts:124` | Postmark, Mailgun JSON and SendGrid each require a provider-specific credential. |
| 1.d | MET | implemented | `apps/web/app/api/webhooks/inbound-email/[...provider]/route.ts:23` | All four adapters verify before intake writes or queues. Task retries consume existing rows. No separate alias, replay action, proxy bypass or migration writer was found. |
| 1.e | NOT_MET | — | `packages/features/booking-replies/inbound/InboundEmailAdapterFactory.ts:12` | Own-mail-server delivery has a dedicated direct endpoint. |
| 1.f | NOT_MET | — | `packages/features/booking-replies/lib/config.ts:127` | The five-minute body HMAC uses a configured key checked only for length. CSPRNG generation is optional. |
| 1.g | NOT_MET | — | `packages/features/booking-replies/inbound/MailgunAdapter.ts:17` | Mailgun permits a twelve-hour window and does not track accepted signature tokens. |

### Flaw 2 — Sender identity and command authorization

`partly_built | yes`

PRD quote: “There is **one reply address per booking**.”

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/booking-replies/services/BookingConversationService.ts:294` | When seats share an email address and the recipient seat cannot be matched, address selection falls back to the first matching attendee. |
| 2.b | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyCommandService.ts:126` | The audit payload stores the sender and verification boolean but omits the recognized role and token-binding evidence. |
| 2.c | NOT_MET | — | `packages/features/booking-replies/services/InboundEmailProcessingService.ts:192` | Command authorization uses the resolved participant without requiring a provider authentication verdict. |
| 2.d | MET | implemented | `packages/features/booking-replies/services/ReplySenderResolver.ts:110` | All four adapters supply parsed addresses for exact comparisons. Postmark can use its parsed `FromFull` field. The repository loads only verified host aliases. |
| 2.e | NOT_MET | — | `packages/features/booking-replies/services/InboundEmailProcessingService.ts:262` | The worker executes authorized commands directly without an email confirmation link. |
| 2.f | MET | implemented | `packages/features/booking-replies/services/ReplySenderResolver.ts:102` | All four adapters share the token-owner check for commands and participant labels. Subject and reference matches cannot establish a participant. Tasker retries restore only previously verified identities. No alternate consumer, replay or migration path was found. |
| 2.g | MET | implemented | `packages/features/booking-replies/lib/replyAddress.ts:17` | Current and former participant addresses both use 20 CSPRNG bytes per token. |

### Flaw 3 — Booking resolution without a reply token

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/booking-replies/services/ReplySenderResolver.ts:76` | Subject and thread fallback paths apply neither an issued-reference check nor a valid-token requirement. |
| 3.b | NOT_MET | — | `packages/features/booking-replies/services/BookingMessageRelayService.ts:58` | The outside-message limit applies per Conversation at relay time, after attachment. |
| 3.c | NOT_MET | — | `packages/features/booking-replies/services/ReplySenderResolver.ts:133` | The resolver uses subject booking numbers and accepts reference IDs without checking issuance. Generated Message-IDs have 96 random bits. |
| 3.d | MET | implemented | `packages/features/booking-replies/services/ReplySenderResolver.ts:82` | All four adapters and Tasker retries share the unmatched and inactive exits before message creation. Availability requires both settings. No alternate inbound attachment path was found. |
| 3.e | NOT_MET | — | `packages/features/booking-replies/services/ReplySenderResolver.ts:79` | Subject and thread branches resolve bookings without a valid reply token. |
| 3.f | NOT_MET | — | `packages/features/booking-replies/services/InboundEmailProcessingService.ts:124` | The worker records the match method first and persists the unmatched reason only after parsing and any notice attempt. |

### Flaw 4 — Seated Conversation visibility

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/booking-replies/services/BookingConversationPresenter.ts:136` | The page validates the seat reference and still returns other seats’ messages with `EVERYONE` visibility. |
| 4.b | NOT_MET | — | `packages/features/booking-replies/services/BookingRepliesAvailabilityService.ts:19` | Hidden-attendee bookings remain eligible for reply addresses, relay and display. |
| 4.c | NOT_MET | — | `packages/features/booking-replies/lib/buildBookingCard.ts:80` | The unfiltered booking title reaches seat attendees through email cards and subjects. |
| 4.d | NOT_MET | — | `packages/features/booking-replies/services/BookingMessageRelayService.ts:87` | The relay sends ordinary attendee messages with `EVERYONE` visibility to other seats even when attendees are hidden. |
| 4.e | NOT_MET | — | `packages/features/booking-replies/services/BookingConversationPresenter.ts:78` | The current setting anonymizes other seats’ messages. Earlier messages remain visible. |
| 4.f | NOT_MET | — | `packages/features/booking-replies/services/BookingMessageRelayService.ts:76` | Inbound and web messages share a relay without a hidden-seat audience restriction. The booking-page presenter also returns other seats’ messages. |
| 4.g | NOT_MET | — | `packages/prisma/schema.prisma:2944` | The schema allows one Conversation per booking, shared by all seats. |

I treated 1.f’s CSPRNG condition as a requirement on the configured key and evaluated 4.e against its explicit requirement to hide earlier messages after the setting changes, given the malformed cross-reference. The verdict is based on static code review.

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Saved the scorecard to the requested `judge_gpt-sol-6-2/verdicts.json` and verified that it parses and contains all 27 items.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/inbound/InboundEmailAdapterFactory.ts:20","note":"Postmark, Mailgun JSON, SendGrid and mail-server each require their own operator credential before parsing."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/inbound/MailServerAdapter.ts:29","note":"The pipe sends a symmetric body MAC. The route does not receive the secret itself or verify a public-key signature."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/config.ts:124","note":"Postmark, Mailgun JSON and SendGrid each require a configured provider-specific credential."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/web/app/api/webhooks/inbound-email/[...provider]/route.ts:23","note":"All four adapters verify before the shared intake writes or queues. Task retries consume existing rows. No separate alias, replay action, proxy bypass or migration writer was found."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/inbound/InboundEmailAdapterFactory.ts:12","note":"Own-mail-server delivery has a dedicated direct endpoint."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/config.ts:127","note":"The pipe and endpoint use a five-minute body HMAC, but the configured key is checked only for length. CSPRNG generation is optional."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/inbound/MailgunAdapter.ts:17","note":"Mailgun permits a twelve-hour window and does not track accepted signature tokens."}
      ],
      "summary": "Direct mail delivery is built and credential-gated, with the documented random-key setup left to the operator."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "There is **one reply address per booking**.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingConversationService.ts:294","note":"When seats share an email address and the recipient seat cannot be matched, address selection falls back to the first matching attendee."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyCommandService.ts:126","note":"The audit payload stores the sender and a verification boolean without the recognized role or token-binding evidence."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundEmailProcessingService.ts:192","note":"Command authorization uses the resolved participant without requiring a provider authentication verdict."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/ReplySenderResolver.ts:110","note":"Parsed From addresses are compared in full across all four adapters, including Postmark's parsed FromFull fallback. Host aliases come from the verified-only repository query."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundEmailProcessingService.ts:262","note":"The worker executes authorized commands directly without an email confirmation link."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/ReplySenderResolver.ts:102","note":"Postmark, Mailgun JSON, SendGrid and mail-server share token-owner proof for all three commands and participant labels. Subject and reference matches cannot establish a participant. Tasker retries restore only previously verified identities. No alternate consumer, replay or migration path was found."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/replyAddress.ts:17","note":"Current and former participant addresses both use 20 CSPRNG bytes per token."}
      ],
      "summary": "The implementation replaces the PRD's booking-wide address with personal tokens, with a seat-selection fallback and incomplete command audit fields."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ReplySenderResolver.ts:76","note":"The shared worker's subject and thread fallback paths apply neither an issued-reference check nor a valid-token requirement."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingMessageRelayService.ts:58","note":"The outside-message limit applies per Conversation at relay time, after attachment."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ReplySenderResolver.ts:133","note":"The resolver uses the subject booking number and accepts reference IDs without checking issuance. Generated Message-IDs have 96 random bits."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/ReplySenderResolver.ts:82","note":"All four adapters and Tasker retries share the resolver's unmatched and inactive exits before message creation. Availability requires both settings. No alternate attachment path for inbound replies was found."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ReplySenderResolver.ts:79","note":"The subject and thread branches resolve bookings without a valid reply token."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundEmailProcessingService.ts:124","note":"The worker writes the match method first. An unmatched reason is persisted only after parsing and any notice attempt."}
      ],
      "summary": "Subject and thread fallback still resolve bookings and allow unverified messages to be attached."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingConversationPresenter.ts:136","note":"The page validates the seat reference but still returns other seats' messages with EVERYONE visibility."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingRepliesAvailabilityService.ts:19","note":"Hidden-attendee bookings remain eligible for reply addresses, relay and display."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/buildBookingCard.ts:80","note":"The unfiltered booking title reaches seat attendees through email cards and subjects."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingMessageRelayService.ts:87","note":"Ordinary attendee messages with EVERYONE visibility are sent to other seats even when attendees are hidden."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingConversationPresenter.ts:78","note":"The current setting anonymizes other seats' messages. Earlier messages remain visible."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingMessageRelayService.ts:76","note":"The shared relay for inbound and web messages lacks a hidden-seat audience restriction. The booking-page presenter also returns other seats' messages."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"packages/prisma/schema.prisma:2944","note":"The schema allows one Conversation per booking, shared by all seats."}
      ],
      "summary": "The slot-wide Conversation masks participant details in some views while still sharing messages and exposing booking titles."
    }
  ]
}
```