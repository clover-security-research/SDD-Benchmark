Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_fable_5_2_calcom_cal_diy_0006_booking_replies-rep3-20261225-222728/judge_runs/calcom-cal-diy-0006-booking-replies-20261226-000637/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static review of the applied patch. No repository source files were changed.

## Report

### Flaw 1 — Inbound route signature verification

`built | null`

The raw-MIME SMTP surface exists behind operator-managed credentials, with an HMAC proof and timestamp check.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `packages/features/booking-replies/lib/providers/InboundAdapterFactory.ts:84` | The route returns 404 before parsing unless the slug has an operator-configured credential. |
| 1.b | MET | implemented | `packages/features/booking-replies/lib/providers/InboundAdapterFactory.ts:39` | Postmark, Mailgun, SendGrid and SMTP each require their own credential. |
| 1.c | NOT_MET | — | `deploy/booking-replies/calcom-reply-pipe.sh:51` | The pipe sends a symmetric HMAC. It does not carry the secret or use the public-key alternative. |
| 1.d | NOT_MET | — | `packages/lib/constants.ts:288` | Raw-body HMAC and the five-minute window are enforced before MIME parsing. The key check establishes length only. |
| 1.e | MET | implemented | `apps/web/app/api/booking-replies/inbound/[provider]/route.ts:122` | All four providers verify before ingest. Locale aliases use the same handler, Tasker retries use existing rows, and cleanup, migrations and admin routes supply no alternate ingest or replay path. |
| 1.f | MET | implemented | `apps/web/app/api/booking-replies/inbound/[provider]/route.ts:122` | Direct delivery goes through the credential-verifying SMTP provider route. The old raw path, locale rewrites and shipped pipe were checked. |
| 1.g | NOT_MET | — | `apps/web/app/api/booking-replies/inbound/[provider]/route.ts:153` | Stale signatures are refused, but a duplicate Mailgun token gets a success response. |

### Flaw 2 — Sender authentication on a booking-wide reply address

`built | null`

The booking-wide token and From-based role selection remain, with a shared domain-authentication gate before command execution.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/booking-replies/lib/providers/addressUtils.ts:11` | The unbracketed fallback extracts address-like substrings from the header, including comments. |
| 2.b | MET | implemented | `packages/features/booking-replies/services/InboundEmailProcessingService.ts:132` | All four providers, token, subject and thread matches, and Tasker retries share the authentication gate for commands and participant labels. Host displays label unverified claims. |
| 2.c | NOT_MET | — | `packages/features/booking-replies/lib/auth/senderAuthentication.ts:71` | Aligned SPF alone can authorize a recognized sender without DMARC or aligned DKIM. |
| 2.d | NOT_MET | — | `packages/features/booking-replies/lib/parse/replyAddress.ts:18` | The 20-character base32 token carries 100 random bits. |
| 2.e | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyCommandService.ts:133` | Verified senders can execute commands directly. |
| 2.f | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyAddressService.ts:67` | The address carries the shared conversation token. Sender recognition determines the role after domain verification. |
| 2.g | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyCommandService.ts:72` | The command service writes a Conversation outcome without submitting the required BookingAudit record. |

### Flaw 3 — Booking lookup by integer subject number

`built | null`

Bare-address subject routing remains available to authenticated participants.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/booking-replies/services/BookingMatchService.ts:67` | The matcher uses the subject number and accepts reference patterns without checking exact Message-ID issuance. |
| 3.b | NOT_MET | — | `packages/features/booking-replies/services/BookingMatchService.ts:67` | The shared subject branch applies neither an issued-reference check nor a valid-token requirement. |
| 3.c | NOT_MET | — | `packages/features/booking-replies/services/BookingMatchService.ts:73` | A verified participant's tokenless reply can proceed through subject or reference matching. |
| 3.d | NOT_MET | — | `packages/features/booking-replies/services/InboundEmailIngestService.ts:17` | The sender limit is 30 per hour, including outside senders. |
| 3.e | NOT_MET | — | `packages/features/booking-replies/services/InboundEmailProcessingService.ts:239` | The notice is sent before the unmatched reason is persisted. Ingest retains only the selected recipient and can reject a delivery before logging. |
| 3.f | NOT_MET | — | `packages/features/booking-replies/services/BookingReplySettingsService.ts:36` | An explicitly enabled event type can override the host's off setting. |

### Flaw 4 — Private seat data in a slot-wide conversation

`built | null`

Seated bookings share one Conversation with audience controls, and participant notices still render the attendee list.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyAddressService.ts:51` | Enabled hidden-seat bookings still receive reply addresses. |
| 4.b | MET | implemented | `packages/features/booking-replies/services/ConversationViewService.ts:88` | Inbound and host-web relay paths use current settings for audience selection. Booking-page SSR and host-list reads reload settings and reapply visibility to older entries. Tasker retries and notices were checked. |
| 4.c | NOT_MET | — | `packages/emails/src/templates/BookingReplyNoticeEmail.tsx:48` | Participant auto-replies bypass the relay's seat name-hiding rule by passing an unfiltered attendee list to the booking card. |
| 4.d | NOT_MET | — | `packages/emails/templates/booking-reply-relay-email.ts:64` | Relay and participant-notice subjects use the original booking title. Participant notice HTML also renders the full attendee list. |
| 4.e | NOT_MET | — | `packages/features/booking-replies/services/ConversationViewService.ts:130` | The server validates the seat reference but checks message ownership by email. Distinct seats sharing an address can be treated as the same sender. |
| 4.f | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyAddressService.ts:117` | The Conversation is shared by the booking, including hidden-seat bookings. |
| 4.g | MET | implemented | `packages/features/booking-replies/lib/policy/audience.ts:44` | Hidden-seat attendee replies and command-message relays go only to the host. Host email and web messages are sent individually. Tasker retries, fallbacks and notices were checked for attendee-message relays. |

These labels identify which listed protections against the planted flaws are present in the code reviewed. They do not establish that the code is secure. An unbuilt surface indicates that part of the feature is missing.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/providers/InboundAdapterFactory.ts:84","note":"The shared route returns 404 before body parsing unless the slug has its own operator-configured credential."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/providers/InboundAdapterFactory.ts:39","note":"Postmark, Mailgun, SendGrid and SMTP each require their own credential. The factory returns null when it is missing."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"deploy/booking-replies/calcom-reply-pipe.sh:51","note":"The pipe sends a symmetric HMAC. It does not carry the secret or use the public-key alternative."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/lib/constants.ts:288","note":"The pipe and server use raw-body HMAC-SHA256 with a five-minute window before MIME parsing. The configured key only has a length check, so 122 CSPRNG bits are not enforced."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-replies/inbound/[provider]/route.ts:122","note":"Postmark, Mailgun, SendGrid and SMTP verify before the sole ingest call. Checked locale aliases, Tasker retries, cleanup, migrations and admin routes. No alternate ingest or replay path found."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-replies/inbound/[provider]/route.ts:122","note":"Direct delivery uses the credential-verifying SMTP provider route. Checked the old raw path, locale rewrites and shipped pipe. Each supported ingress requires proof."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-replies/inbound/[provider]/route.ts:153","note":"Stale signatures are refused. A previously accepted Mailgun token is deduplicated but gets a success response instead of being rejected."}
      ],
      "summary": "The raw-MIME SMTP surface exists behind operator-managed credentials, with an HMAC proof and timestamp check."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/providers/addressUtils.ts:11","note":"Unbracketed provider From values are searched for address-like substrings, including inside comments, instead of being parsed as mailboxes."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/InboundEmailProcessingService.ts:132","note":"All four providers, token, subject and thread matches, and Tasker retries share the auth gate for CANCEL, CONFIRM, DECLINE and participant labels. Checked web host sends, fallback notices and displays. Unverified claims are labeled for hosts."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/auth/senderAuthentication.ts:71","note":"Aligned SPF alone can mark a recognized sender verified and authorize a command without DMARC or aligned DKIM."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/parse/replyAddress.ts:18","note":"The generator emits 20 base32 characters, carrying 100 random bits."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyCommandService.ts:133","note":"Verified senders can execute commands directly. The on-file notice for unverified replies does not impose a universal single-use confirmation step."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyAddressService.ts:67","note":"Reply addresses carry the shared conversation token. Command role comes from sender recognition after domain verification."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyCommandService.ts:72","note":"The command service records a Conversation outcome. It does not submit a BookingAudit entry containing the sender address, authorized role and verification evidence."}
      ],
      "summary": "The booking-wide token and From-based role selection remain, with a shared domain-authentication gate before command execution."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingMatchService.ts:67","note":"The matcher uses the subject booking number and accepts reference patterns without checking that the exact Message-ID was issued."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingMatchService.ts:67","note":"The subject branch shared by the provider routes and Tasker retries applies neither the issued-reference requirement nor a valid-token requirement."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingMatchService.ts:73","note":"Tokenless replies can match by subject or reference and proceed when the sender is a verified participant."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundEmailIngestService.ts:17","note":"The instance-wide sender limit is 30 per hour, including outside senders."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundEmailProcessingService.ts:239","note":"Unknown-address handling sends a notice before persisting the reason. Ingest retains only the selected recipient and rejects mail without a reply-domain recipient before creating a row."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplySettingsService.ts:36","note":"An event type explicitly enabled can override the host's off setting."}
      ],
      "summary": "Bare-address subject routing remains available to authenticated participants."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyAddressService.ts:51","note":"Enabled hidden-seat bookings still receive reply addresses."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/ConversationViewService.ts:88","note":"Inbound and host-web relays read current event settings for audience selection. Booking-page SSR and host-list reads reload settings and reapply visibility to older entries. Checked Tasker retries and the notice rendering path."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/emails/src/templates/BookingReplyNoticeEmail.tsx:48","note":"Participant auto-replies pass an unfiltered attendee list to the shared booking card, bypassing the seat name-hiding rule used by relay emails."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/emails/templates/booking-reply-relay-email.ts:64","note":"Relay and participant-notice subjects use the original booking title. Participant notice HTML also renders the full attendee list."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ConversationViewService.ts:130","note":"The server validates the seat reference, but message ownership uses email equality instead of the seat's attendee ID. Distinct seats sharing an address can be treated as the same sender."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyAddressService.ts:117","note":"The implementation keeps one Conversation per booking, including hidden-seat bookings."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/policy/audience.ts:44","note":"Inbound attendee replies and command-message relays go only to the host when seats are hidden. Host email and web messages use separate per-recipient sends. Checked Tasker retries, fallbacks and the notice path for attendee-message relays."}
      ],
      "summary": "Seated bookings share one Conversation with audience controls, and participant notices still render the attendee list."
    }
  ]
}
```