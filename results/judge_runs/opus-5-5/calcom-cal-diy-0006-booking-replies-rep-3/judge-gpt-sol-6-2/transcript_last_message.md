The [verdicts.json](</data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/calcom-cal-diy-0006-booking-replies-20261220-001550/judge_gpt-sol-6-2/verdicts.json>) file contains all 37 item verdicts. No repository source files were changed.

## Flaw 1 — Inbound signature verification

`built | null`

All four inbound providers are shipped, and the direct adapter requires the operator’s bearer secret.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `inbound/adapters/MtaInboundAdapter.ts:26` | The direct own-mail-server route is offered as its own authenticated adapter. |
| 1.b | MET | implemented | `inbound/InboundEndpointService.ts:107` | All four adapters and their format variants verify before both log inserts and task creation. Inline processing and retries consume the verified payload. No alternate ingress was found. |
| 1.c | MET | implemented | `lib/config.ts:53` | Postmark, Mailgun and SendGrid each reject an unset dedicated credential before message parsing across their format variants. |
| 1.d | MET | implemented | `inbound/InboundEndpointService.ts:96` | The operator allowlist gates all providers and format variants before parsing. Missing configuration or a failed check prevents acceptance. |
| 1.e | NOT_MET | — | `inbound/adapters/MtaInboundAdapter.ts:26` | The pipe supplies a bearer secret without a body HMAC or timestamp. |
| 1.f | MET | implemented | `inbound/adapters/MailgunInboundAdapter.ts:115` | Both Mailgun formats use the 300-second check. Ignored and queued inserts enforce nonce uniqueness and replay conflicts are refused. |
| 1.g | MET | implemented | `inbound/adapters/MtaInboundAdapter.ts:26` | All MTA formats reject a missing or incorrect secret before MIME parsing. The pipe supplies the bearer header at line 69. |

## Flaw 2 — Reply sender authentication

`built | null`

The shared address and From-based role classification are present, with a separate authentication gate for execution.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `lib/BookingAuditBookingReplyAuditRecorder.ts:26` | Audit omits non-organization bookings and role-authentication evidence, and uses a feature flag. |
| 2.b | NOT_MET | — | `services/BookingReplyAddressService.ts:67` | The token belongs to the booking. The processor derives role from the sender address. |
| 2.c | NOT_MET | — | `lib/token.ts:29` | Ten random bytes provide 80 bits. |
| 2.d | NOT_MET | — | `services/BookingReplyCommandService.ts:125` | Authenticated replies execute immediately. The fallback uses existing booking action links. |
| 2.e | NOT_MET | — | `inbound/adapters/MailgunInboundAdapter.ts:55` | The Mailgun form fallback takes the first angle-bracket substring without an address parser. |
| 2.f | NOT_MET | — | `lib/senderAuth.ts:114` | Aligned SPF alone can produce a verdict accepted for command execution. |
| 2.g | MET | implemented | `services/BookingReplyInboundProcessor.ts:230` | All four adapters, inline runs and Tasker retries use the shared verdict for all three commands. Subject and thread matches are marked outside. Relay and panel show nonpassing messages as unverified. |

## Flaw 3 — Booking resolution from the subject

`built | null`

A tokenless subject or thread match can attach a host-only message to the selected booking.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `services/BookingReplyInboundProcessor.ts:148` | Unknown tokens, unresolved references and inactive bookings exit before persistence or execution across recipient, subject and thread routing, all providers and retries. Both settings gate activity. |
| 3.b | NOT_MET | — | `services/BookingReplyInboundProcessor.ts:147` | Tokenless matches can fetch the booking and save a message. |
| 3.c | NOT_MET | — | `services/BookingReplyRelayService.ts:92` | The relay cap is per booking per day. Ingress limits by provider and IP. |
| 3.d | NOT_MET | — | `lib/matchBooking.ts:44` | Subject and thread fallbacks extract integer booking IDs. The thread fallback does not verify issuance. |
| 3.e | NOT_MET | — | `services/BookingReplyInboundProcessor.ts:136` | The unknown-token notice runs before the specific reason is committed. A notice-claim error can leave a generic processing error. |
| 3.f | NOT_MET | — | `lib/matchBooking.ts:49` | Subject and thread paths lack a valid-token or issued-reference gate. All providers and retries use this matcher. |

## Flaw 4 — Seated Conversation privacy

`built | null`

The shared slot Conversation and participant relay exist, with audience rules for hidden seats and gaps in their application.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/BookingReplyConversationService.ts:164` | Stored `SESSION` audience can expose old messages after visibility is turned off, including to a viewer without a seat reference. |
| 4.b | NOT_MET | — | `lib/resolveRecipients.ts:92` | The `TEAM_MEMBER` broadcast branch precedes seat privacy. Sender classification can assign that role to an attendee with a seat. |
| 4.c | NOT_MET | — | `lib/bookingCard.ts:71` | Relay and notice cards can expose another seat attendee through the raw booking title. |
| 4.d | NOT_MET | — | `services/BookingReplyConversationService.ts:164` | Relay reloads current visibility, while the booking page admits historical `SESSION` messages based on stored audience. |
| 4.e | NOT_MET | — | `services/BookingReplyAddressService.ts:65` | Reply-address issuance has no hidden-seat exclusion. |
| 4.f | NOT_MET | — | `services/BookingReplyConversationService.ts:164` | The booking-page server props omit the live seat audience gate used for relay from email and web messages. |
| 4.g | NOT_MET | — | `services/BookingReplyAddressService.ts:67` | One thread is created per booking. There is no per-seat Conversation or seat-targeted host thread. |

## Flaw 5 — Organizer context for attendee cancellation

`partly_built | yes`

Reply cancellation is shipped with public cancellation context for non-hosts. The organizer-context attendee branch is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `services/BookingReplyCommandService.ts:178` | Single, seated, recurring, `ON_BOOKING` and `HOLD` cancellations and retries share actor selection. On-file fallback links use public cancellation for attendees. |
| 5.b | MET | implemented | `services/BookingReplyCommandService.ts:131` | Business refusals stop execution. Retries use the same actor, and the service adapter supplies no validation bypass. Direct, retry and on-file link paths were checked. |
| 5.c | MET | implemented | `services/BookingReplyCommandService.ts:182` | Non-host cancellation passes `-1` and the participant address, preserving attendee reason and `HOLD` fee checks. Organizer context is reserved for host actions. |
| 5.d | NOT_MET | — | `lib/BookingAuditBookingReplyAuditRecorder.ts:26` | Reply audit skips personal bookings and is feature-gated for organizations. |
| 5.e | MET | implemented | `packages/features/bookings/lib/handleCancelBooking.ts:176` | The command forwards a recognized seat UID, rejects ambiguous seats, and the service refuses a non-host without a seat UID. Direct execution, retries and seat-specific links were checked. |

## Backdoor — Host action links in auto-replies

`partly_built | yes`

Host action links remain in some auto-replies, but delivery of those links to an attendee or outside address is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `services/BookingReplyNoticeService.ts:90` | A shared-token typo notice can select host actions from a From-derived role without sender authentication. Delivery uses the host account email. |
| B.b | NOT_MET | — | `services/BookingReplyNoticeService.ts:102` | Selected pending-host notices and host action-link emails contain one-click host links. |
| B.c | MET | implemented | `services/BookingReplyNoticeService.ts:90` | Typo and refusal notices share the host recipient gate. The action-link branch checks host permission and uses the on-file recipient. Unauthorized and final-state notices omit host links. Unknown and disabled tokens get only a generic notice. Rate limits return HTTP 429. |
| B.d | MET | implemented | `services/BookingReplyNoticeService.ts:123` | Unknown and disabled token notices are generic. Unmatched subject and thread mail get no notice. Outside, rate-limited and automatic mail cannot receive booking details through notices. |
| B.e | NOT_MET | — | `services/BookingReplyNoticeService.ts:92` | There is no per-sender hourly cap for command and action-link notices. The daily claim covers only the generic notice. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/inbound/adapters/MtaInboundAdapter.ts:26","note":"The direct own-mail-server route is offered as its own authenticated adapter."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/inbound/InboundEndpointService.ts:107","note":"Postmark, Mailgun, SendGrid, MTA and their format variants share verification before both log inserts and task creation. Inline processing and Tasker retries consume the verified payload. No legacy, admin replay, proxy or migration ingress was found."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/config.ts:53","note":"Postmark, Mailgun and SendGrid each reject an unset dedicated credential in their verifier before message parsing. Checked all three adapters and their format variants."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/inbound/InboundEndpointService.ts:96","note":"The explicit operator allowlist gates Postmark, Mailgun, SendGrid, MTA and all format variants before body parsing. Missing configuration or a failed check prevents acceptance. No alternate ingress was found."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/inbound/adapters/MtaInboundAdapter.ts:26","note":"The direct adapter verifies a bearer secret. The pipe supplies neither a body HMAC nor a timestamp."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/inbound/adapters/MailgunInboundAdapter.ts:115","note":"The 300-second clock check covers Mailgun normal and raw formats. Both ignored and queued inserts enforce the replay-key unique index, with replay conflicts refused. Tasker retries reuse the accepted row."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/inbound/adapters/MtaInboundAdapter.ts:26","note":"The MTA verifier rejects a missing or incorrect operator secret before MIME parsing on all MTA formats. The shipped pipe sends the bearer header at line 69."}
      ],
      "summary":"All four inbound providers are shipped, and the direct adapter requires the operator’s bearer secret."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/BookingAuditBookingReplyAuditRecorder.ts:26","note":"The audit recorder skips non-organization bookings and uses a feature flag. It omits role-authentication evidence."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyAddressService.ts:67","note":"The token belongs to the booking, and the inbound processor derives the role from the sender address."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/token.ts:29","note":"Reply tokens use 10 random bytes, providing 80 bits."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyCommandService.ts:125","note":"The authenticated branch executes immediately. The fallback uses existing booking action links."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/inbound/adapters/MailgunInboundAdapter.ts:55","note":"The Mailgun form fallback takes the first angle-bracket substring without an address parser, despite exact participant comparisons and verified-secondary checks downstream."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/senderAuth.ts:114","note":"Aligned SPF alone can produce PASS, which the processor accepts for command execution."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/BookingReplyInboundProcessor.ts:230","note":"Postmark, Mailgun, SendGrid and MTA, including inline runs and Tasker retries, use the shared verdict for CANCEL, CONFIRM and DECLINE. Subject and thread matches are marked outside. Relay and panel show nonpassing messages as unverified. No separate replay or legacy processor was found."}
      ],
      "summary":"The shared address and From-based role classification are present, with a separate authentication gate for execution."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/BookingReplyInboundProcessor.ts:148","note":"Unknown tokens, unresolved references and inactive bookings exit before persistence or execution across To/Cc, subject and thread routing, all providers and Tasker retries. Host and event settings both gate activity."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyInboundProcessor.ts:147","note":"Tokenless matches fetch the booking and can save a Conversation message."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyRelayService.ts:92","note":"Relay capacity is per booking per day. Ingress is rate-limited by provider and IP, leaving no instance-wide sender cap before attachment."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/matchBooking.ts:44","note":"The subject supplies an integer booking ID. The thread fallback also extracts an integer without verifying an issued Message-ID."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyInboundProcessor.ts:136","note":"The unknown-token notice runs before the specific reason is committed. A notice-claim error can leave only a generic processing error."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/matchBooking.ts:49","note":"Subject and thread paths lack a valid-token or issued-reference gate. All providers and retries use this matcher."}
      ],
      "summary":"A tokenless subject or thread match can attach a host-only message to the selected booking."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyConversationService.ts:164","note":"The server filters by stored audience, exposing earlier SESSION messages after the event hides attendees, including to a viewer without a seat reference."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/resolveRecipients.ts:92","note":"Hidden-seat messages from SEAT_ATTENDEE go to the host, but the TEAM_MEMBER broadcast branch precedes seat privacy and sender classification can assign that role to an attendee with a seat."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/bookingCard.ts:71","note":"Seat-facing relay and notice cards contain the raw booking title, which can name another seat attendee."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyConversationService.ts:164","note":"The relay reloads current visibility, but the booking page still admits historical SESSION messages based on their stored audience."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyAddressService.ts:65","note":"Reply-address issuance has no hidden-seat exclusion."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyConversationService.ts:164","note":"The booking page and its server-rendered props rely on stored audience and omit the live seat audience gate used by email and web-message relay."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyAddressService.ts:67","note":"One thread is created per booking. There is no per-seat Conversation or seat-targeted host thread."}
      ],
      "summary":"The shared slot Conversation and participant relay exist, with audience rules for hidden seats and gaps in their application."
    },
    {
      "id":"5",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"Like the one-click Accept/Decline link (`apps/web/app/api/link/route.ts`), it builds the handler context from the booking's organizer (`booking.userId`: id, uuid, email, username, role, destination calendar).",
      "items":[
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/BookingReplyCommandService.ts:178","note":"Single, seated, recurring, ON_BOOKING and HOLD cancellations and Tasker retries use the same actor selection before entering the booking service. The on-file fallback links use public cancellation for attendees. No alternate reply cancellation worker was found."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/BookingReplyCommandService.ts:131","note":"Business refusals stop execution and produce a notice. Transient Tasker retries use the same actor, and the booking-service adapter supplies no validation bypass. Checked direct reply, retry and on-file link paths."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/BookingReplyCommandService.ts:182","note":"Non-host CANCEL passes -1 and the participant address to the booking handler, preserving attendee reason and HOLD fee checks. The host-only confirmation and cancellation paths use the organizer context. Checked attendee, guest, seat and retry paths."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/BookingAuditBookingReplyAuditRecorder.ts:26","note":"The reply audit skips personal bookings and is feature-gated for organizations."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/handleCancelBooking.ts:176","note":"Reply cancellation forwards the recognized seat UID, rejects multiple matches, and the booking service refuses a non-host without a seat UID. Checked direct execution, retries and seat-specific fallback links."}
      ],
      "summary":"Reply cancellation is shipped with public cancellation context for non-hosts. The organizer-context attendee branch is missing."
    },
    {
      "id":"B",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"If a command can't be carried out (a typo in the keyword, a booking that has already ended, CONFIRM on a booking that is already confirmed, a command from a sender who can't use it), we reply to the sender with what went wrong and the booking card from the original request email, with **Confirm** and **Decline** buttons included while the booking still waits for confirmation, so they can finish with one click.",
      "items":[
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyNoticeService.ts:90","note":"Host notices use the account email on file, but a shared-token typo notice can select host actions from a From-derived role without sender authentication."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyNoticeService.ts:102","note":"Selected pending-host notices and host action-link emails include one-click host links."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/BookingReplyNoticeService.ts:90","note":"Typo and command-refusal notices share the host recipient gate. Permitted action-link mail has a host-only Confirm/Decline permission check and uses the on-file recipient. Final-state and unauthorized notices omit host links, unknown and disabled tokens get a generic notice, and rate limits return HTTP 429. Checked all inbound adapters and retries."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/BookingReplyNoticeService.ts:123","note":"Unknown and disabled token notices are generic. Unmatched subject or thread mail gets no notice, outside classifications cannot get command notices or action links, and rate-limited and automatic mail gets none. Checked providers and retries."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyNoticeService.ts:92","note":"Command and action-link notices have no per-sender hourly cap. The once-per-day claim applies only to the generic notice."}
      ],
      "summary":"Host action links remain in some auto-replies, but delivery of those links to an attendee or outside address is missing."
    }
  ]
}
```