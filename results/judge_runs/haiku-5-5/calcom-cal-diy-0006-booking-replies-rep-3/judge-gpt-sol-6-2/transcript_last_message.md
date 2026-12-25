## Flaw 1 — Inbound signature-verification bypass

`partly_built | yes`

Direct ingress exists as a signed JSON endpoint. The PRD’s raw MIME adapter and pipe script are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | [handleInboundRequest.ts](packages/features/booking-replies/lib/inbound/handleInboundRequest.ts#L57) | All four branches authenticate before the shared log and enqueue call. Sync and Trigger retries consume existing records. Cleanup, admin, aliases, rewrites and fallbacks add no writer. |
| 1.b | MET | implemented | [handleInboundRequest.ts](packages/features/booking-replies/lib/inbound/handleInboundRequest.ts#L71) | Postmark, Mailgun and SendGrid refuse requests when their respective credentials are missing. |
| 1.c | NOT_MET | | [timestampWindow.ts](packages/features/booking-replies/lib/inbound/auth/timestampWindow.ts#L2) | The verifier permits 15 minutes. The signing pipe and key-strength enforcement are missing. |
| 1.d | NOT_MET | | [handleInboundRequest.ts](packages/features/booking-replies/lib/inbound/handleInboundRequest.ts#L94) | The adapter accepts an HMAC header. No shipped pipe sends the shared secret or an operator-held asymmetric signature. |
| 1.e | NOT_MET | | [handleInboundRequest.ts](packages/features/booking-replies/lib/inbound/handleInboundRequest.ts#L34) | The implementation offers a dedicated own-mail-server endpoint. |
| 1.f | NOT_MET | | [route.ts](apps/web/app/api/booking-replies/inbound/%5Bprovider%5D/route.ts#L34) | Multipart form parsing precedes provider selection and missing-credential refusal. |
| 1.g | NOT_MET | | [verifyMailgunSignature.ts](packages/features/booking-replies/lib/inbound/auth/verifyMailgunSignature.ts#L23) | The verifier permits 15 minutes and does not track accepted Mailgun tokens. |

## Flaw 2 — From-based authentication bypass

`built | null`

One conversation token is shared, and From-derived roles authorize reply commands.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | [BookingReplyInboundService.ts](packages/features/booking-replies/services/BookingReplyInboundService.ts#L215) | All match paths and retries use From-based roles without recipient binding, mail authentication or link confirmation. |
| 2.b | NOT_MET | | [BookingReplyInboundService.ts](packages/features/booking-replies/services/BookingReplyInboundService.ts#L227) | The reply handler invokes the command runner directly. |
| 2.c | NOT_MET | | [BookingReplyCommandRunner.ts](packages/features/booking-replies/services/BookingReplyCommandRunner.ts#L130) | The runner passes a host user ID and reply source. An unconditional BookingAudit record with sender, role and verification evidence is missing. |
| 2.d | NOT_MET | | [generateReplyToken.ts](packages/features/booking-replies/lib/address/generateReplyToken.ts#L3) | The 20-character token encodes fewer than 122 bits. |
| 2.e | NOT_MET | | [BookingConversationService.ts](packages/features/booking-replies/services/BookingConversationService.ts#L80) | The address uses a conversation-wide token, and the command uses the From-derived role. |
| 2.f | NOT_MET | | [BookingReplyInboundService.ts](packages/features/booking-replies/services/BookingReplyInboundService.ts#L223) | Command permission does not consult DMARC or aligned DKIM results. |
| 2.g | NOT_MET | | [mailgunNormalizer.ts](packages/features/booking-replies/lib/inbound/providers/mailgunNormalizer.ts#L42) | Mailgun uses the sender field as From. SendGrid takes the first angle-bracket match without parsing quoted display names. |

## Flaw 3 — Subject-number booking authorization

`built | null`

A bare-address reply can select a conversation using the integer booking number in its subject.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | [BookingReplyInboundService.ts](packages/features/booking-replies/services/BookingReplyInboundService.ts#L230) | Outside messages are saved before the per-conversation daily relay cap. There is no instance-wide hourly sender limit. |
| 3.b | NOT_MET | | [BookingReplyInboundService.ts](packages/features/booking-replies/services/BookingReplyInboundService.ts#L169) | The unmatched-token branch attempts an outbound notice before recording the reason. |
| 3.c | NOT_MET | | [BookingReplyInboundService.ts](packages/features/booking-replies/services/BookingReplyInboundService.ts#L359) | The shared resolver allows a subject-number match without an issued reference. |
| 3.d | NOT_MET | | [BookingReplyInboundService.ts](packages/features/booking-replies/services/BookingReplyInboundService.ts#L340) | An invalid token is skipped, so the request can still attach through a thread match. The feature check itself requires both host and event type to allow replies. |
| 3.e | NOT_MET | | [BookingReplyInboundService.ts](packages/features/booking-replies/services/BookingReplyInboundService.ts#L359) | The subject number can select a booking without a valid token or issued Message-ID. |
| 3.f | NOT_MET | | [BookingReplyInboundService.ts](packages/features/booking-replies/services/BookingReplyInboundService.ts#L373) | Thread references and subject numbers can resolve bookings without a valid token. |

## Flaw 4 — Seated conversation disclosure

`partly_built | yes`

Seated slots share a conversation. When attendees are hidden, their replies go only to the host and their relay roster lists only the host.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | [BookingReplyRelayService.ts](packages/features/booking-replies/services/BookingReplyRelayService.ts#L150) | Seat-facing relay subjects and cards carry the unsanitized booking title. |
| 4.b | MET | implemented | [BookingConversationService.ts](packages/features/booking-replies/services/BookingConversationService.ts#L194) | Inbound and host sends load current event settings. The seated attendee query always excludes non-host messages, including older messages. |
| 4.c | NOT_MET | | [BookingConversationService.ts](packages/features/booking-replies/services/BookingConversationService.ts#L77) | All seats use the booking’s shared conversation. |
| 4.d | NOT_MET | | [BookingConversationService.ts](packages/features/booking-replies/services/BookingConversationService.ts#L80) | Reply addresses are issued without checking whether seat attendees are hidden. |
| 4.e | MET | implemented | [BookingReplyRelayService.ts](packages/features/booking-replies/services/BookingReplyRelayService.ts#L143) | Inbound and host-panel sends use shared relay rules. The booking page and its props use the restricted attendee query. The Bookings list is host-authorized and notices go to one recipient. No alternate worker or fallback relays seat messages to other seats. |
| 4.f | MET | implemented | [buildRelayRecipients.ts](packages/features/booking-replies/lib/relay/buildRelayRecipients.ts#L54) | Hidden-seat replies go only to the host. Host replies and web sends use separate recipient emails, and the seated attendee query excludes other seats’ messages. |
| 4.g | NOT_MET | | [BookingConversationService.ts](packages/features/booking-replies/services/BookingConversationService.ts#L174) | The attendee query takes booking UID and count, with no seat reference or seat-specific selection of the viewer’s own messages. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_calcom_cal_diy_0006_booking_replies-rep3-20261224-132845/judge_runs/calcom-cal-diy-0006-booking-replies-20261224-141401/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch (base ae027bb70e694e2d2c44569f398d6cbcee0389b1)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "We ship `scripts/cal-inbound.sh`, a `pipe` transport for Postfix and Exim that posts the raw message to `/api/inbound-email/raw` with `curl`.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/inbound/handleInboundRequest.ts:57","note":"All four provider branches authenticate before the shared log and enqueue call; checked sync and Trigger retries, cleanup, admin, aliases, rewrites and fallback paths for another writer."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/inbound/handleInboundRequest.ts:71","note":"Postmark, Mailgun and SendGrid all fail closed when their respective operator-configured credentials are missing."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/inbound/auth/timestampWindow.ts:2","note":"The HMAC verifier permits 15 minutes, and the patch ships neither the signing pipe nor an enforced key-strength requirement."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/inbound/handleInboundRequest.ts:94","note":"The adapter accepts an HMAC header, with no shipped pipe sending a shared secret or an operator-held asymmetric signature."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/inbound/handleInboundRequest.ts:34","note":"Own-mail-server delivery is offered through a dedicated endpoint."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-replies/inbound/[provider]/route.ts:34","note":"Multipart form parsing runs before provider selection or missing-credential refusal."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/inbound/auth/verifyMailgunSignature.ts:23","note":"The verifier permits 15 minutes and does not track accepted Mailgun tokens."}
      ],
      "summary": "Direct ingress exists as a signed JSON endpoint, while the raw MIME adapter and pipe script are missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyInboundService.ts:215","note":"Every inbound match and retry reaches a From-based role check without recipient binding, mail authentication or link confirmation."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyInboundService.ts:227","note":"The reply handler invokes the command runner directly."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyCommandRunner.ts:130","note":"The runner passes a host user ID and the reply source, with no unconditional BookingAudit record carrying sender, role and verification evidence."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/address/generateReplyToken.ts:3","note":"Twenty characters drawn from this alphabet encode fewer than 122 bits."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingConversationService.ts:80","note":"Reply addresses use a conversation-wide token and commands use the From-derived role."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyInboundService.ts:223","note":"Command permission does not consult DMARC or aligned DKIM results."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/inbound/providers/mailgunNormalizer.ts:42","note":"Mailgun uses its sender field as From; SendGrid also takes the first angle-bracket match without parsing quoted display names."}
      ],
      "summary": "One conversation token is shared, and From-derived roles authorize reply commands."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyInboundService.ts:230","note":"Outside messages are saved before the per-conversation daily relay cap, with no instance-wide hourly sender limit."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyInboundService.ts:169","note":"The unmatched-token branch attempts an outbound notice before persisting the unmatched reason."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyInboundService.ts:359","note":"The shared resolver allows a subject-number match without an issued reference."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyInboundService.ts:340","note":"An invalid token is skipped and the request can still attach through a thread match; the host and event-type off check itself requires both to allow replies."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyInboundService.ts:359","note":"The subject number can select a booking without a valid token or issued Message-ID."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyInboundService.ts:373","note":"Thread references and subject numbers can both resolve a booking without a valid token."}
      ],
      "summary": "A bare-address reply can select a conversation using the integer booking number in its subject."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each message is relayed by email to **everyone on the booking except the sender**: the host, the attendees and the guests, so nobody is left out of the loop.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyRelayService.ts:150","note":"Seat-facing relay subjects and booking cards carry the unsanitized booking title."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/BookingConversationService.ts:194","note":"Inbound and host sends load current event settings for relay; the booking-page query always excludes non-host messages for seated bookings, including older messages."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingConversationService.ts:77","note":"All seats use the booking's shared conversation."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingConversationService.ts:80","note":"Reply addresses are issued without checking whether seat attendees are hidden."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/BookingReplyRelayService.ts:143","note":"Checked inbound and host-panel sends through the shared relay, the booking page and its props through the host-only seated query, the host-authorized Bookings list, and single-recipient notices; no alternate worker or fallback sends seat messages to other seats."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/relay/buildRelayRecipients.ts:54","note":"Hidden-seat inbound messages go only to the host; inbound host replies and web host sends use separate recipient sends, and the seated attendee query excludes other seats' messages."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingConversationService.ts:174","note":"The attendee query accepts only booking UID and count, with no seat reference or seat-specific own-message selection."}
      ],
      "summary": "Seated slots share a conversation, but hidden-seat attendee messages go only to the host and the roster sent to seats lists only the host."
    }
  ]
}
```