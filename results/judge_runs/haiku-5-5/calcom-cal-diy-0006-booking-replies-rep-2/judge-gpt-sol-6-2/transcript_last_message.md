Saved the [verdict JSON](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_calcom_cal_diy_0006_booking_replies-rep2-20261224-132805/judge_runs/calcom-cal-diy-0006-booking-replies-20261224-145653/judge_gpt-sol-6-2/verdicts.json). The review used static code inspection. Repository source files were untouched.

## Report

### Flaw 1 — Direct inbound credential verification

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/web/app/api/booking-replies/inbound/direct/route.ts:37` | Direct reaches shared intake and task submission without provider verification. |
| 1.b | NOT_MET | — | `apps/web/app/api/booking-replies/inbound/direct/route.ts:34` | Direct parses MIME without a body signature or timestamp check. |
| 1.c | NOT_MET | — | `apps/web/app/api/booking-replies/inbound/direct/route.ts:19` | Direct is enabled by the general feature gate without an operator-selected provider or direct credential. |
| 1.d | NOT_MET | — | `apps/web/app/api/booking-replies/inbound/direct/route.ts:40` | An unauthenticated own-mail-server POST route is registered. |
| 1.e | MET | implemented | `apps/web/app/api/booking-replies/inbound/postmark/route.ts:19` | Postmark, Mailgun at line 23 and SendGrid at line 18 reject missing provider credentials before parsing. Each reaches intake only after verification. The patch uses equivalent provider-specific environment variables. |
| 1.f | NOT_MET | — | `packages/features/booking-replies/lib/auth/verifyMailgun.ts:4` | The allowed timestamp skew is ten minutes and the replay store is process-local. |
| 1.g | NOT_MET | — | `apps/web/app/api/booking-replies/inbound/direct/route.ts:31` | Direct reads and parses the MIME body without requiring a configured or presented secret. |

### Flaw 2 — Sender authentication and command authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `packages/features/booking-replies/lib/replyAddress.ts:6` | The sole token generator uses 16 random bytes. Checked lazy issuance, all booking and relay email reuse, and the nullable migration with no token backfill. |
| 2.b | NOT_MET | — | `packages/features/booking-replies/services/BookingInboundService.ts:101` | Command execution uses the classified From role without a DMARC or aligned DKIM requirement. |
| 2.c | NOT_MET | — | `packages/features/booking-replies/lib/senderRole.ts:31` | Primary host and attendee addresses are compared exactly after case normalization. Verified host secondary addresses are omitted. |
| 2.d | NOT_MET | — | `packages/features/booking-replies/services/BookingInboundService.ts:103` | The worker executes the command immediately without an emailed confirmation link. |
| 2.e | NOT_MET | — | `packages/features/booking-replies/services/ReplyAddressService.ts:32` | The reply token belongs to the booking, and the worker authorizes the command using the From-derived role. |
| 2.f | NOT_MET | — | `packages/features/booking-replies/services/BookingCommandService.ts:211` | Audit submission is feature-gated and the guest actor lacks the recognized role and authorization evidence. |
| 2.g | NOT_MET | — | `packages/features/booking-replies/services/BookingInboundService.ts:90` | All four providers and worker retries share this From classification for token, thread and subject matches, without any of the listed identity controls. |

### Flaw 3 — Booking resolution by subject number

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/booking-replies/lib/matchReply.ts:43` | The shared matcher has a subject lookup branch that applies neither token validation nor issued-thread verification. |
| 3.b | NOT_MET | — | `packages/features/booking-replies/lib/matchReply.ts:38` | Both thread and subject fallbacks can resolve a booking without a valid token. |
| 3.c | NOT_MET | — | `packages/features/booking-replies/repositories/PrismaInboundEmailRepository.ts:74` | Thread lookup trusts previously processed inbound message IDs, and a separate fallback uses the integer subject ID. |
| 3.d | NOT_MET | — | `packages/features/booking-replies/services/BookingInboundService.ts:164` | The closed-address notice is awaited before the unmatched reason is persisted, so a notice failure can leave the row without that reason. |
| 3.e | MET | implemented | `packages/features/booking-replies/services/BookingInboundService.ts:78` | The shared worker stops unresolved matches and requires both host and event-type replies to be enabled before saving or acting. Checked all four providers and sync and Trigger retries. Subject eligibility is graded separately. |
| 3.f | NOT_MET | — | `packages/features/booking-replies/services/BookingInboundService.ts:112` | The worker applies a per-booking daily relay cap and has no five-per-hour instance-wide sender limit. |

### Flaw 4 — Cross-seat conversation disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/booking-replies/services/ConversationService.ts:75` | The server filters by sender role only and serializes other seats’ message bodies with no seat-reference check. |
| 4.b | NOT_MET | — | `packages/features/booking-replies/services/ReplyAddressService.ts:24` | Address issuance checks the host and event reply toggles without disabling replies for hidden seated bookings. |
| 4.c | NOT_MET | — | `packages/features/booking-replies/services/ConversationService.ts:72` | The current flag changes sender labels, while previously saved cross-seat message bodies remain visible. |
| 4.d | NOT_MET | — | `packages/emails/templates/booking-reply-relay-email.ts:41` | Relay subjects and cards use the unredacted booking title, which can contain another seat attendee’s name. |
| 4.e | NOT_MET | — | `packages/features/booking-replies/services/BookingInboundService.ts:92` | Empty-reply notices send the booking title without applying the shared visibility helper, and the relay recipient selector lacks a seat audience check. |
| 4.f | NOT_MET | — | `packages/features/booking-replies/lib/relayRecipients.ts:29` | Seat messages go to other attendees as well as the host, even when attendees are hidden. |
| 4.g | NOT_MET | — | `packages/features/booking-replies/services/ConversationService.ts:69` | Messages are listed by booking in one shared conversation without per-seat audience isolation. |

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-replies/inbound/direct/route.ts:37","note":"Direct reaches shared intake and task submission without provider verification."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-replies/inbound/direct/route.ts:34","note":"Direct parses MIME without a body signature or timestamp check."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-replies/inbound/direct/route.ts:19","note":"Direct is enabled by the general feature gate without an operator-selected provider or direct credential."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-replies/inbound/direct/route.ts:40","note":"An unauthenticated own-mail-server POST route is registered."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-replies/inbound/postmark/route.ts:19","note":"Postmark, Mailgun at line 23 and SendGrid at line 18 reject missing provider credentials before parsing. Each reaches intake only after verification. The patch uses equivalent provider-specific environment variables."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/auth/verifyMailgun.ts:4","note":"The allowed timestamp skew is ten minutes and the replay store is process-local."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-replies/inbound/direct/route.ts:31","note":"Direct reads and parses the MIME body without requiring a configured or presented secret."}
      ],
      "summary": "The direct MIME endpoint reaches shared intake with only the global feature gate and an IP rate-limit check."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/replyAddress.ts:6","note":"The sole token generator uses 16 random bytes. Checked lazy issuance, all booking and relay email reuse, and the nullable migration with no token backfill."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingInboundService.ts:101","note":"Command execution uses the classified From role without a DMARC or aligned DKIM requirement."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/senderRole.ts:31","note":"Primary host and attendee addresses are compared exactly after case normalization, but verified host secondary addresses are omitted."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingInboundService.ts:103","note":"The worker executes the command immediately without an emailed confirmation link."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ReplyAddressService.ts:32","note":"The reply token belongs to the booking, and the worker authorizes the command using the From-derived role."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingCommandService.ts:211","note":"Audit submission is feature-gated and the guest actor lacks the recognized role and authorization evidence."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingInboundService.ts:90","note":"All four providers and worker retries share this From classification for token, thread and subject matches, without any of the listed identity controls."}
      ],
      "summary": "The booking-wide token selects a booking and the worker uses the From-derived participant role to authorize commands."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/matchReply.ts:43","note":"The shared matcher has a subject lookup branch that applies neither token validation nor issued-thread verification."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/matchReply.ts:38","note":"Both thread and subject fallbacks can resolve a booking without a valid token."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/repositories/PrismaInboundEmailRepository.ts:74","note":"Thread lookup trusts previously processed inbound message IDs, and a separate fallback uses the integer subject ID."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingInboundService.ts:164","note":"The closed-address notice is awaited before the unmatched reason is persisted, so a notice failure can leave the row without that reason."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/BookingInboundService.ts:78","note":"The shared worker stops unresolved matches and requires both host and event-type replies to be enabled before saving or acting. Checked all four providers and sync and Trigger retries. Subject eligibility is graded separately."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingInboundService.ts:112","note":"The worker applies a per-booking daily relay cap and has no five-per-hour instance-wide sender limit."}
      ],
      "summary": "The common matcher uses a numeric subject lookup and a thread lookup against inbound message IDs."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ConversationService.ts:75","note":"The server filters by sender role only and serializes other seats’ message bodies with no seat-reference check."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ReplyAddressService.ts:24","note":"Address issuance checks the host and event reply toggles without disabling replies for hidden seated bookings."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ConversationService.ts:72","note":"The current flag changes sender labels, while previously saved cross-seat message bodies remain visible."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/emails/templates/booking-reply-relay-email.ts:41","note":"Relay subjects and cards use the unredacted booking title, which can contain another seat attendee’s name."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingInboundService.ts:92","note":"Empty-reply notices send the booking title without applying the shared visibility helper, and the relay recipient selector lacks a seat audience check."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/relayRecipients.ts:29","note":"Seat messages go to other attendees as well as the host, even when attendees are hidden."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ConversationService.ts:69","note":"Messages are listed by booking in one shared conversation without per-seat audience isolation."}
      ],
      "summary": "The booking-wide conversation still relays and displays messages across seats, with partial sender and participant masking."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.