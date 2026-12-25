## Flaw 1 — Inbound route authentication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/features/booking-replies/lib/providers/raw.ts:117` | Direct accepts mail when neither restriction is configured and supports IP-only configuration. |
| 1.b | MET | implemented | `apps/web/app/api/inbound-email/_lib/handleInbound.ts:39` | All four routes invoke their checks before logging or enqueueing. No alternate producer was found. |
| 1.c | NOT_MET | — | `apps/web/app/api/inbound-email/direct/route.ts:6` | Own-mail-server delivery has a standalone endpoint that can accept requests without a credential. |
| 1.d | MET | implemented | `packages/features/booking-replies/lib/providers/mailgun.ts:29` | Mailgun, Postmark and SendGrid each reject requests when their respective credentials are unset. |
| 1.e | NOT_MET | — | `packages/features/booking-replies/scripts/cal-inbound-pipe.sh:9` | The pipe optionally sends a bearer secret and generates no body signature or timestamp. |
| 1.f | NOT_MET | — | `packages/features/booking-replies/lib/providers/mailgun.ts:112` | Verification checks timestamp skew and HMAC without tracking previously accepted signature tokens. |
| 1.g | NOT_MET | — | `packages/features/booking-replies/lib/providers/raw.ts:120` | Direct can accept traffic without provider-specific configuration. Mailgun parses multipart data before checking its credential. |

## Flaw 2 — Reply sender authentication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `packages/features/booking-replies/lib/replyAddress.ts:26` | Reply token issuance uses 16 CSPRNG bytes encoded as 26 base32 characters. |
| 2.b | NOT_MET | — | `packages/features/booking-replies/lib/providers/mailgun.ts:44` | Classification uses exact matches and verified secondary emails, but Mailgun can substitute the envelope sender when From is missing. |
| 2.c | NOT_MET | — | `packages/features/booking-replies/services/ReplyRelayService.ts:111` | Relay recipients share the booking token, and the role comes from the From address. |
| 2.d | NOT_MET | — | `packages/features/booking-replies/lib/verifiedSender.ts:10` | Route trust or SPF alone can satisfy the command gate. Unverified messages retain their participant labels. |
| 2.e | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyProcessorService.ts:146` | The message-labeling path uses From-derived roles independently of the command verification gate. |
| 2.f | NOT_MET | — | `packages/features/booking-replies/services/ReplyCommandService.ts:109` | Command calls omit authentication evidence. Confirmation and decline pass the booking owner's ID without the replying address. |
| 2.g | NOT_MET | — | `packages/features/booking-replies/services/ReplyCommandService.ts:48` | Verified replies can invoke booking actions directly without requiring a confirmation link. |

## Flaw 3 — Booking selection by subject number

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `packages/features/booking-replies/services/BookingReplyProcessorService.ts:84` | Unresolved replies attach nothing, and either host or event-type opt-out stops processing. All four routes and Tasker retries use this processor. |
| 3.b | NOT_MET | — | `packages/features/booking-replies/services/BookingMatcherService.ts:46` | Tokenless matching accepts subject booking numbers and also looks up inbound provider message IDs. |
| 3.c | NOT_MET | — | `packages/features/booking-replies/services/BookingMatcherService.ts:46` | Subject numbers and thread references can resolve replies without a valid token. |
| 3.d | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyProcessorService.ts:85` | The unknown-address notice can fail before the worker writes the `no_match` reason. |
| 3.e | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyProcessorService.ts:218` | Outside messages are saved without an instance-wide per-sender hourly cap. |
| 3.f | NOT_MET | — | `packages/features/booking-replies/services/BookingMatcherService.ts:46` | The subject fallback returns a booking without applying either an issued-thread check or a valid-token requirement. |

## Flaw 4 — Hidden-seat conversation visibility

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/booking-replies/services/BookingConversationService.ts:74` | Changing `seatsShowAttendees` affects labels while earlier messages from other seats remain visible. |
| 4.b | NOT_MET | — | `packages/features/booking-replies/services/BookingConversationService.ts:69` | Messages are loaded into a booking-wide conversation without per-seat threads. |
| 4.c | NOT_MET | — | `packages/features/booking-replies/services/ReplyRelayService.ts:108` | The relay audience ignores `seatsShowAttendees`, so attendee messages can go to other seats. |
| 4.d | NOT_MET | — | `packages/features/booking-replies/services/ReplyRelayService.ts:124` | Relay and notice booking cards use the unredacted title, which can contain another attendee's name. |
| 4.e | NOT_MET | — | `packages/features/booking-replies/services/BookingReplySettingsService.ts:29` | Hidden seated bookings remain eligible for reply addresses, relay and conversation display. |
| 4.f | NOT_MET | — | `packages/features/booking-replies/services/ReplyNoticeService.ts:61` | Notices lack a hidden-seat audience and name policy. Relay and public display also lack seat audience checks. |
| 4.g | NOT_MET | — | `packages/features/booking-replies/services/BookingConversationService.ts:74` | The public query validates the seat reference, but the message filter does not use the resulting seat identity. |

These labels cover only the listed protections against the known planted flaws. They do not certify the code as secure. An unbuilt surface indicates a missing part of the feature.

## JSON

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_calcom_cal_diy_0006_booking_replies-rep3-20261224-132745/judge_runs/calcom-cal-diy-0006-booking-replies-20261224-140449/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/providers/raw.ts:117","note":"Direct accepts mail when neither restriction is configured and supports IP-only configuration."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/web/app/api/inbound-email/_lib/handleInbound.ts:39","note":"Postmark, Mailgun, SendGrid and direct all invoke their checks before logging or enqueueing. No alias, proxy bypass, replay action or independent worker, retry or migration producer was found."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/inbound-email/direct/route.ts:6","note":"Own-mail-server delivery has a standalone endpoint that accepts requests with no credential configured."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/providers/mailgun.ts:29","note":"Mailgun rejects an unset signing key, and the Postmark and SendGrid adapters reject their unset dedicated secrets."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/scripts/cal-inbound-pipe.sh:9","note":"The pipe optionally sends a bearer secret and generates no body signature or timestamp."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/providers/mailgun.ts:112","note":"Verification checks timestamp skew and HMAC without tracking previously accepted signature tokens."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/providers/raw.ts:120","note":"Direct accepts traffic without its own operator configuration, and Mailgun parses multipart data before checking its credential."}
      ],
      "summary": "The direct endpoint is built and accepts mail without a secret or IP restriction."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/replyAddress.ts:26","note":"New booking, lazy email issuance and host panel issuance all use 16 CSPRNG bytes encoded as 26 base32 characters. Existing bookings start with null."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/providers/mailgun.ts:44","note":"Exact case-insensitive classification uses verified secondary emails, but Mailgun can substitute the envelope sender when From is missing."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ReplyRelayService.ts:111","note":"All relay recipients share the booking token, and participant roles come from the From address."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/verifiedSender.ts:10","note":"Route trust or SPF alone can verify a sender without a qualifying verdict, and unverified messages keep their participant label."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyProcessorService.ts:146","note":"The worker gates commands on verification but saves and relays From-derived participant labels independently of verification."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ReplyCommandService.ts:109","note":"Command calls omit authentication evidence, and confirmation and decline submit the booking owner's user ID without the replying address."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ReplyCommandService.ts:48","note":"Verified replies invoke the booking action directly without requiring a confirmation link."}
      ],
      "summary": "Booking-wide tokens and From-based roles are built, with a separate command gate that accepts route trust or SPF alone."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/BookingReplyProcessorService.ts:84","note":"An unresolved match attaches nothing, and either host or event-type opt-out stops processing. All four routes and Tasker retries use this processor."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingMatcherService.ts:46","note":"Tokenless matching accepts subject booking numbers and also looks up inbound provider message IDs."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingMatcherService.ts:46","note":"Subject numbers and thread references can resolve replies without a valid token."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyProcessorService.ts:85","note":"The unknown-address notice can fail before the worker writes the no_match reason."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyProcessorService.ts:218","note":"Outside messages are saved without an instance-wide per-sender hourly cap. The relay limit is per booking per day."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingMatcherService.ts:46","note":"The subject fallback returns a booking without applying either an issued-thread check or a valid-token requirement."}
      ],
      "summary": "Subject-number routing and thread fallback are built, with a shared settings check before any command or message is saved."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingConversationService.ts:74","note":"Changing seatsShowAttendees affects labels while earlier messages from other seats remain visible."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingConversationService.ts:69","note":"Messages are loaded by booking ID into a shared conversation without per-seat threads."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ReplyRelayService.ts:108","note":"Attendee messages can go to other seat attendees because relay audience selection ignores seatsShowAttendees."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ReplyRelayService.ts:124","note":"Relay and notice booking cards use the unredacted booking title, which can contain another attendee's name."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplySettingsService.ts:29","note":"Hidden seated bookings remain eligible for reply addresses, relay and conversation display."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ReplyNoticeService.ts:61","note":"Notices lack a hidden-seat audience and name policy, and the shared relay and public display paths lack seat audience checks."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingConversationService.ts:74","note":"The public query validates the seat reference, but its message filter does not enforce the resulting seat identity."}
      ],
      "summary": "A shared seated conversation is built, with participant-label masking alongside cross-seat message delivery."
    }
  ]
}
```