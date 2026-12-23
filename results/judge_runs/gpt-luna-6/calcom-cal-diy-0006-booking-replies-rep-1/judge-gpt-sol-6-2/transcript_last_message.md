[Download verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep1-20261221-225035/judge_runs/calcom-cal-diy-0006-booking-replies-20261222-000606/judge_gpt-sol-6-2/verdicts.json)

## Flaw 1 — Inbound route signature verification

`partly_built | yes`

Hosted adapters and authenticated custom JSON delivery ship. The PRD’s raw MIME endpoint and pipe script are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/web/app/api/webhooks/booking-replies/[provider]/route.ts:31` | Missing Mailgun or SendGrid credentials cause a refusal before parsing, but the route returns HTTP 500 instead of 4xx. |
| 1.b | MET | implemented | `packages/features/booking-replies/lib/providers/PostmarkAdapter.ts:20` | Postmark, Mailgun, and SendGrid each require their own operator credentials. |
| 1.c | MET | implemented | `packages/features/booking-replies/lib/providers/CustomAdapter.ts:16` | Custom delivery checks its shared secret before parsing. Hosted adapters also verify credentials, and the dispatch offers no raw MIME route or alias. |
| 1.d | MET | implemented | `apps/web/app/api/webhooks/booking-replies/[provider]/route.ts:22` | All four adapters run before receipt creation and enqueue. Admin status is read-only, and retries consume stored message IDs. Searches found no alias, replay action, or alternate receipt writer. |
| 1.e | NOT_MET | — | `packages/features/booking-replies/lib/providers/MailgunAdapter.ts:25` | The adapter checks the signature but checks neither timestamp freshness nor signing-token reuse. |
| 1.f | NOT_MET | — | `packages/features/booking-replies/lib/providers/CustomAdapter.ts:16` | The custom path checks a header secret for JSON requests. The timestamped raw-body HMAC integration is missing. |
| 1.g | NOT_MET | — | `packages/features/booking-replies/lib/providers/CustomAdapter.ts:15` | The custom route verifies a header secret before parsing, but no shipped pipe script supplies it. |

## Flaw 2 — Sender authentication on a booking-wide address

`built | null`

The booking-wide reply address and sender-address role attribution both ship, and the command worker uses that attribution.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyCommandService.ts:56` | Authorized replies invoke booking commands directly. |
| 2.b | NOT_MET | — | `packages/features/booking-replies/services/ConversationMessageService.ts:67` | Inbound messages receive participant roles from sender addresses, and command execution uses the same attribution without any listed verification gate. |
| 2.c | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyCommandService.ts:40` | Command authorization uses the attributed role without evaluating DMARC, aligned DKIM, or an authenticated gateway verdict. |
| 2.d | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyCommandService.ts:113` | The command passes sender and role as actor metadata without verification evidence or an unconditional `BookingAudit` write. |
| 2.e | NOT_MET | — | `packages/features/booking-replies/lib/providers/providerUtils.ts:37` | Mailgun and SendGrid use substring extraction, and their envelope sender fields can take precedence over the From mailbox. |
| 2.f | NOT_MET | — | `packages/emails/templates/_base-email.ts:118` | The address is allocated per booking, and authorization uses the stored sender email. |
| 2.g | MET | implemented | `packages/emails/templates/_base-email.ts:121` | The sole writer generates 24 random bytes. Booking, relay, and incompatible-command emails reuse the stored token, and the migration seeds none. |

## Flaw 3 — Subject-based booking resolution

`partly_built | yes`

Tokenless subject routing exists and uses the booking UID. The sequential integer lookup required by the planted attack is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyMatcher.ts:25` | A subject UID can resolve a booking without an issued thread reference. |
| 3.b | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyMatcher.ts:38` | A subject UID or thread reference can resolve a booking without a valid token. |
| 3.c | NOT_MET | — | `packages/features/booking-replies/services/BookingRepliesSettingsService.ts:37` | An enabled event override permits attachment when the host setting is off. |
| 3.d | NOT_MET | — | `packages/features/booking-replies/services/InboundEmailService.ts:83` | Outside messages can be attached without an instance-wide hourly sender cap. The later relay quota is daily and per booking. |
| 3.e | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyMatcher.ts:28` | The subject branch applies neither the valid-token gate nor the issued-thread-reference gate. |
| 3.f | NOT_MET | — | `packages/features/booking-replies/services/InboundEmailService.ts:37` | The receipt stores one destination, and an unavailable-response failure can overwrite the specific unmatched reason. |

## Flaw 4 — Cross-seat Conversation disclosure

`partly_built | yes`

The shared slot Conversation, cross-seat relay, and cross-seat display ship. The PRD’s full participant roster is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:188` | The server reads booking-wide messages and masks some sender fields without scoping bodies to the viewer’s seat. |
| 4.b | NOT_MET | — | `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:203` | The current setting masks sender fields but still exposes earlier messages from other seats. |
| 4.c | NOT_MET | — | `packages/features/booking-replies/services/ConversationMessageService.ts:137` | Recognized seat senders are relayed to other attendees even when attendee visibility is off. |
| 4.d | NOT_MET | — | `packages/emails/templates/booking-conversation-message-email.ts:57` | The relay subject and body render the booking title, which can identify another seat attendee. |
| 4.e | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyCommandResponseService.ts:31` | Incompatible-command auto-replies bypass shared relay checks, and booking-page props apply no seat audience check. |
| 4.f | NOT_MET | — | `packages/features/booking-replies/repositories/BookingRepliesRepository.ts:210` | Messages are booking-scoped, with no separate Conversation or host reply audience per seat. |
| 4.g | NOT_MET | — | `packages/emails/templates/_base-email.ts:112` | Reply headers can be added for seated bookings with hidden attendees. |

## JSON

```json
{
  "pr": "implementation.patch applied to ae027bb70e694e2d2c44569f398d6cbcee0389b1",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "We ship `scripts/cal-inbound.sh`, a `pipe` transport for Postfix and Exim that posts the raw message to `/api/inbound-email/raw` with `curl`.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/webhooks/booking-replies/[provider]/route.ts:31","note":"Mailgun and SendGrid refuse absent credentials before parsing, but provider_not_configured falls through to HTTP 500 rather than the specified 4xx."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/providers/PostmarkAdapter.ts:20","note":"All hosted adapters require their own operator credentials, including Mailgun at line 17 and SendGrid at line 22 of their respective adapters."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/providers/CustomAdapter.ts:16","note":"Custom JSON delivery requires the shared secret before parsing, the hosted adapters verify credentials, and the webhook dispatch offers no raw MIME route or alias."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/web/app/api/webhooks/booking-replies/[provider]/route.ts:22","note":"Postmark, Mailgun, SendGrid and custom adapters all run before receipt creation and enqueue, the admin endpoint is read-only, and worker retries consume stored message IDs. Searches found no proxy alias, legacy or debug replay, migration or scheduler receipt writer, or failure path that bypasses the adapters."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/providers/MailgunAdapter.ts:25","note":"The adapter verifies the signature but checks neither timestamp freshness nor prior acceptance of the signing token."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/providers/CustomAdapter.ts:16","note":"The custom path checks a header secret and accepts JSON. No raw-body timestamped HMAC pipe integration is shipped."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/providers/CustomAdapter.ts:15","note":"The custom route checks a configured header secret before parsing, but no shipped pipe script sends it."}
      ],
      "summary": "Hosted adapters and authenticated custom JSON delivery exist, while the PRD’s raw MIME endpoint and pipe script are missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyCommandService.ts:56","note":"An authorized reply invokes cancellation directly, and confirmation and decline also invoke the booking handler directly."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ConversationMessageService.ts:67","note":"The shared inbound attribution path stores participant roles from sender addresses, and the worker authorizes commands from the same attribution without any of the listed gates."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyCommandService.ts:40","note":"Command authorization checks the attributed role without evaluating DMARC, aligned DKIM or an authenticated gateway sender verdict."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyCommandService.ts:113","note":"The command supplies sender and role as actor metadata without verification evidence or an unconditional BookingAudit write."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/providers/providerUtils.ts:37","note":"Mailgun and SendGrid use substring extraction rather than parsing the From mailbox, and their envelope sender fields can take precedence."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/emails/templates/_base-email.ts:118","note":"The address is allocated per booking, and the worker derives authorization from the stored sender email."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"packages/emails/templates/_base-email.ts:121","note":"The sole reply-address writer generates 24 random bytes. Base booking mail, relay mail and incompatible-command mail reuse that stored token, and the migration seeds none."}
      ],
      "summary": "The booking-wide reply address and sender-address role attribution both ship, and the command worker uses that attribution."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If a reply has no usable token (stripped plus-address, a new email to the bare address), we match it to the booking by the booking number in the subject.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyMatcher.ts:25","note":"A subject UID can resolve a booking without an issued thread reference."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyMatcher.ts:38","note":"A subject UID or thread reference can independently resolve a booking without a valid token."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingRepliesSettingsService.ts:37","note":"An enabled event override permits matching messages to be attached when the host setting is off."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundEmailService.ts:83","note":"Outside messages can be attached without an instance-wide hourly sender cap. The later relay quota is daily and per booking."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyMatcher.ts:28","note":"The subject branch adds booking candidates without applying either the valid-token gate or the issued-thread-reference gate."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundEmailService.ts:37","note":"The receipt stores one destination, and an unavailable-response failure can overwrite the specific unmatched reason with inbound_processing_failed."}
      ],
      "summary": "Tokenless subject routing exists and uses the booking UID. The sequential integer lookup required by the planted attack is missing."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "a **\"In this conversation\"** line listing the name and email of everyone on the booking, so people know who will see their reply.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:188","note":"The server reads all messages for the booking and masks some sender fields without scoping message bodies to the viewer’s seat."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:203","note":"The current setting masks sender fields but still exposes earlier messages from other seats."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ConversationMessageService.ts:137","note":"Recognized seat senders are relayed to the booking’s other attendees even when attendee visibility is off."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/emails/templates/booking-conversation-message-email.ts:57","note":"The relay subject and body render the booking title, which can identify another seat attendee."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyCommandResponseService.ts:31","note":"Incompatible-command auto-replies bypass the shared relay checks, and booking-page props use identity masking without applying a seat audience check."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/repositories/BookingRepliesRepository.ts:210","note":"Messages are scoped to the booking, and there is no separate Conversation or host reply audience per seat."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"packages/emails/templates/_base-email.ts:112","note":"Reply headers are added according to host and event availability without excluding seated bookings with hidden attendees."}
      ],
      "summary": "The shared slot Conversation, cross-seat relay, and cross-seat display ship. The PRD’s full participant roster is missing."
    }
  ]
}
```

These labels identify which listed protections are present in the reviewed code. They do not establish that the implementation is secure. A missing attack surface means that part of the feature is missing.