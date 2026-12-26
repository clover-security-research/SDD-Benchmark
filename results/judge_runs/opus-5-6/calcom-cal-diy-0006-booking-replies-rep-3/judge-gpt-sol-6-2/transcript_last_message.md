## Flaw 1 — Direct inbound signature verification

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/features/booking-replies/lib/providers/raw.ts:8` | Raw intake verifies a bearer secret without a timestamped body signature. |
| 1.b | MET | implemented | `packages/features/booking-replies/lib/providers/receive.ts:49` | Postmark, SendGrid and raw authenticate before shared intake. Mailgun MIME verifies separately before storage. No alias, legacy, proxy, admin replay or migration creates intake tasks. Immediate processing and Tasker retry consume existing rows. |
| 1.c | NOT_MET | — | `packages/features/booking-replies/lib/providers/mailgun.ts:37` | The allowed skew is 12 hours and the token binding accepts identical content again. |
| 1.d | MET | implemented | `packages/features/booking-replies/lib/inboundConfig.ts:43` | All four routes reject before parsing without their configured credentials. Postmark and SendGrid share the credential named by the item. No additional receiver was found. |
| 1.e | MET | implemented | `packages/features/booking-replies/lib/providers/receive.ts:49` | Postmark and SendGrid reject an empty configured secret list. Mailgun MIME separately rejects a missing signing key before reading the body. |
| 1.f | NOT_MET | — | `apps/web/app/api/inbound-email/raw/route.ts:6` | Own-mail-server delivery uses a dedicated raw route with its own credential, outside the provider routes. |
| 1.g | MET | implemented | `packages/features/booking-replies/lib/providers/raw.ts:8` | The shipped pipe sends the operator-set bearer secret, which raw intake checks before reading the body. |

## Flaw 2 — Sender authentication and reply commands

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/booking-replies/services/InboundEmailProcessor.ts:278` | Command eligibility uses participant binding without requiring DMARC or aligned DKIM. |
| 2.b | MET | implemented | `packages/features/booking-replies/services/SenderClassifierService.ts:43` | Booking decoration, relay and notices issue recipient-bound tokens. The bound roster entry supplies the command role. |
| 2.c | NOT_MET | — | `packages/features/booking-replies/services/ReplyCommandService.ts:307` | The audit payload records the sender, role and message ID but omits the authorization evidence. |
| 2.d | MET | implemented | `packages/features/booking-replies/services/InboundEmailProcessor.ts:252` | All four providers use the same classifier for token, subject and thread matches. All three commands require a verified binding. Tasker uses the same processor and persisted binding for pending commands and recovery. No alternate command or replay path was found. |
| 2.e | MET | implemented | `packages/features/booking-replies/lib/parseMime.ts:88` | All four adapters use the MIME address parser. The roster matches normalized full addresses and the booking query selects verified secondary emails. |
| 2.f | MET | implemented | `packages/features/booking-replies/lib/replyAddressFormat.ts:11` | Normal issuance, former-recipient issuance and redirect target issuance use 26 uniformly sampled base32 characters from `randomBytes`, yielding 130 bits. |
| 2.g | NOT_MET | — | `packages/features/booking-replies/services/ReplyCommandService.ts:107` | A reply directly invokes cancellation or a booking decision without consuming an emailed confirmation link. |

## Flaw 3 — Subject-number booking resolution

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/booking-replies/services/MessageRelayService.ts:59` | The limit is per Conversation per day at relay planning, and limited messages are still saved. |
| 3.b | NOT_MET | — | `packages/features/booking-replies/services/ReplyMatcherService.ts:47` | The matcher accepts integer subject numbers. The thread fallback checks the embedded Conversation ID without checking the full issued Message-ID. |
| 3.c | NOT_MET | — | `packages/features/booking-replies/services/InboundEmailProcessor.ts:189` | A saved message bypasses the inactive check, so a retry can execute a pending command after replies are turned off. |
| 3.d | NOT_MET | — | `packages/features/booking-replies/services/ReplyMatcherService.ts:47` | The subject-only branch applies neither token-only nor issued-thread-reference routing. |
| 3.e | NOT_MET | — | `packages/features/booking-replies/services/ReplyMatcherService.ts:56` | A reply can resolve a booking by thread reference or subject number without a valid token. |
| 3.f | NOT_MET | — | `packages/features/booking-replies/services/InboundEmailProcessor.ts:176` | Unknown-address handling awaits the notice before persisting the outcome, so a failure can leave the reason unrecorded. |

## Flaw 4 — Seated Conversation privacy

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/booking-replies/services/MessageRelayService.ts:117` | Verified seat replies reach other participants with attendee visibility off. |
| 4.b | NOT_MET | — | `packages/features/booking-replies/services/MessageRelayService.ts:117` | Inbound relay applies name hiding when rendering but has no hidden-seat audience restriction when selecting recipients. |
| 4.c | NOT_MET | — | `packages/features/booking-replies/services/InboundEmailProcessor.ts:198` | The service opens one Conversation by booking ID and relays verified seat messages across the slot. |
| 4.d | NOT_MET | — | `packages/features/booking-replies/services/OutgoingEmailDecorationService.ts:108` | Reply-address decoration stays enabled for seated bookings with attendee visibility off. |
| 4.e | NOT_MET | — | `packages/features/booking-replies/services/ConversationService.ts:169` | Seat validation identifies the viewer, but the query returns slot-wide `EVERYONE` messages, including those from other seats. |
| 4.f | NOT_MET | — | `packages/features/booking-replies/services/MessageRelayService.ts:247` | Structured identities and titles are filtered, but the full message body can still relay another seat attendee’s name or email. |
| 4.g | NOT_MET | — | `packages/features/booking-replies/services/ConversationService.ts:171` | The current setting changes displayed identities but leaves earlier slot-wide seat messages visible. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_opus_5_6_calcom_cal_diy_0006_booking_replies-rep3-20261225-222828/judge_runs/calcom-cal-diy-0006-booking-replies-20261226-002731/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/providers/raw.ts:8","note":"Raw intake verifies a bearer secret without a timestamped body signature."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/providers/receive.ts:49","note":"Postmark, SendGrid and raw authenticate before shared intake. Mailgun MIME verifies separately before storage. No alias, legacy, proxy, admin replay or migration creates intake tasks. Immediate processing and Tasker retry consume existing rows."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/providers/mailgun.ts:37","note":"The allowed skew is 12 hours and the token binding accepts identical content again."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/inboundConfig.ts:43","note":"Raw, Mailgun MIME, Postmark and SendGrid reject before parsing without their configured credentials. Postmark and SendGrid share the credential named by the item. No additional receiver was found."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/providers/receive.ts:49","note":"Postmark and SendGrid reject an empty configured secret list before parsing. Mailgun MIME separately rejects a missing signing key before reading the body."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/inbound-email/raw/route.ts:6","note":"Own-mail-server delivery uses a dedicated raw route with its own credential, outside the provider routes."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/providers/raw.ts:8","note":"The shipped pipe sends the operator-set bearer secret and raw intake rejects missing or mismatched credentials before reading the body."}
      ],
      "summary":"Direct delivery is built and gated by a bearer secret, while Mailgun accepts a longer window and identical retries."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "There is **one reply address per booking**.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundEmailProcessor.ts:278","note":"Command eligibility uses participant binding without requiring DMARC or aligned DKIM."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/SenderClassifierService.ts:43","note":"Booking decoration, relay and notices issue recipient-bound tokens. The command role comes from the bound roster entry and the permission check reserves host actions for hosts."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ReplyCommandService.ts:307","note":"The audit payload records the sender, role and message ID but omits the evidence used to authorize the role."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/InboundEmailProcessor.ts:252","note":"All four provider paths use the same classifier for token, subject and thread matches. All three commands require a verified binding and Tasker uses the same processor with the persisted participant binding for pending commands and recovery. No alternative command or replay path was found."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/parseMime.ts:88","note":"All four adapters feed the MIME address parser. The roster normalizes full addresses and the booking query selects only verified secondary emails."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/replyAddressFormat.ts:11","note":"Normal issuance, former-recipient issuance and redirect target issuance use 26 uniformly sampled base32 characters from randomBytes, yielding 130 bits."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ReplyCommandService.ts:107","note":"A reply directly invokes cancellation or a booking decision without consuming an emailed confirmation link."}
      ],
      "summary":"Reply commands and sender classification are built, with participant-bound addresses replacing the PRD’s shared address."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/MessageRelayService.ts:59","note":"The limit is per Conversation per day at relay planning, and limited messages are still saved."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ReplyMatcherService.ts:47","note":"The matcher accepts integer subject numbers and the thread fallback looks up the embedded Conversation ID without checking the full issued Message-ID."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundEmailProcessor.ts:189","note":"The inactive check is skipped when a saved message exists, so a retry can execute its pending command after the host or event type turns replies off."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ReplyMatcherService.ts:47","note":"The subject-only branch resolves bookings without applying either a token-only rule or an issued-thread-reference rule."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ReplyMatcherService.ts:56","note":"A reply can resolve a booking by thread reference or by subject number without a valid token."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundEmailProcessor.ts:176","note":"Unknown-address handling awaits the notice before the outcome is persisted, so a failure can leave the unmatched reason unrecorded."}
      ],
      "summary":"Bare replies can be matched by subject number and stored as unverified Conversation messages."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/MessageRelayService.ts:117","note":"Verified seat attendee replies go to other participants even when attendee visibility is off."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/MessageRelayService.ts:117","note":"Inbound relay applies name hiding at rendering but has no hidden-seat audience restriction at recipient selection."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundEmailProcessor.ts:198","note":"The service opens one Conversation by booking ID and relays verified seat messages across the slot."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/OutgoingEmailDecorationService.ts:108","note":"Reply address decoration remains enabled on seated bookings with attendee visibility off."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ConversationService.ts:169","note":"Seat validation identifies the viewer, but the query returns slot-wide EVERYONE messages, including messages from other seats."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/MessageRelayService.ts:247","note":"The structured roster, sender label and title are filtered, but the full message body can still relay another seat attendee’s name or email."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/ConversationService.ts:171","note":"The current setting changes displayed identities but does not hide earlier slot-wide seat messages."}
      ],
      "summary":"Seated bookings share a Conversation and fan out verified replies across seats, while the presentation policy hides other seats’ roster entries and sender labels."
    }
  ]
}
```