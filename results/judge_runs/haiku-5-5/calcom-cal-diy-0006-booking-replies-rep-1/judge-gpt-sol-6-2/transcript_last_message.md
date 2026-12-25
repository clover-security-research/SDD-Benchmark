## Report

### Flaw 1 — Direct inbound request verification

`not_built | yes`

The direct route always returns 404. The PRD says, “All four inbound routes stay live whatever `INBOUND_EMAIL_PROVIDER` says.” The implemented controls below apply to the separate hosted-provider routes.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/web/app/api/booking-replies/inbound/raw/route.ts:3` | The stub implements neither raw-body signing nor a pipe script. |
| 1.b | MET | implemented | `packages/features/booking-replies/lib/inbound/verifyProviderRequest.ts:22` | Postmark Basic auth, SendGrid Basic auth and path secret, and Mailgun signature verification fail closed without their respective credentials. |
| 1.c | NOT_MET | — | `apps/web/app/api/booking-replies/inbound/raw/route.ts:3` | The stub implements no shared-secret comparison or authenticated pipe delivery. |
| 1.d | NOT_MET | — | `apps/web/app/api/booking-replies/inbound/mailgun/route.ts:28` | Mailgun parses the form before checking for its signing credential, and no provider selector gates the route. |
| 1.e | MET | implemented | `packages/features/booking-replies/lib/service/InboundIntakeService.ts:24` | Hosted routes verify before the sole log and enqueue call. Raw returns 404, admin only lists records, and retries and cleanup never ingest. No alias, legacy, proxy or migration intake was found. |
| 1.f | MET | absent | `apps/web/app/api/booking-replies/inbound/raw/route.ts:3` | Raw always returns 404. Hosted routes, admin, Tasker, migrations and route aliases offer no direct own-MTA intake. |
| 1.g | NOT_MET | — | `packages/features/booking-replies/lib/inbound/verifyProviderRequest.ts:69` | The skew window is 15 minutes, and intake deduplicates message IDs rather than signature tokens. |

### Flaw 2 — Participant identity for commands and messages

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/booking-replies/lib/service/InboundReplyService.ts:91` | Command authorization does not inspect DMARC or aligned DKIM. |
| 2.b | NOT_MET | — | `packages/features/booking-replies/lib/service/InboundReplyService.ts:104` | Hosted providers and Tasker retries reach the From-based labeler without participant binding, sender authentication or confirmation, including subject matches. |
| 2.c | NOT_MET | — | `packages/features/booking-replies/lib/service/ReplyAddressService.ts:18` | A single booking token is reused, and the command role comes from From. |
| 2.d | NOT_MET | — | `packages/features/booking-replies/lib/inbound/adapters/sendgrid.ts:26` | The first angle-bracket match can come from a quoted display name, and Mailgun can fall back to the envelope sender. |
| 2.e | MET | implemented | `packages/features/booking-replies/lib/address/replyAddress.ts:28` | The sole token writer backfills Base32-encoded 16-byte CSPRNG output. Booking creation and migration supply no alternate tokens. |
| 2.f | NOT_MET | — | `packages/features/booking-replies/lib/service/InboundReplyService.ts:99` | An allowed command executes immediately without a single-use confirmation link. |
| 2.g | NOT_MET | — | `packages/features/booking-replies/lib/commands/ReplyCommandService.ts:73` | Confirm and decline do not submit the sender, authorized role and verification evidence to `BookingAudit`. |

### Flaw 3 — Booking selection by subject number

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/booking-replies/lib/service/InboundReplyService.ts:146` | The shared resolver used by hosted providers and retries performs an integer subject lookup without either required routing rule. |
| 3.b | MET | implemented | `packages/features/booking-replies/lib/service/InboundReplyService.ts:60` | The shared hosted-provider and retry worker drops unresolved replies and checks both host and event settings before saving or acting. Thread headers have no resolver. |
| 3.c | NOT_MET | — | `packages/features/booking-replies/lib/service/InboundReplyService.ts:146` | An unchecked subject integer can cause the Prisma lookup to throw before the worker records the specific unmatched reason. |
| 3.d | NOT_MET | — | `packages/features/booking-replies/lib/service/InboundReplyService.ts:146` | Without a valid token, the subject integer selects the booking without an issued Message-ID. |
| 3.e | NOT_MET | — | `packages/features/booking-replies/lib/service/RelayMessageService.ts:112` | The cap counts relays per booking over 24 hours and does not limit attachment by outside sender across the instance. |
| 3.f | NOT_MET | — | `packages/features/booking-replies/lib/service/InboundReplyService.ts:146` | A reply without a valid token can attach through the integer subject lookup. |

### Flaw 4 — Seated conversation privacy

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/trpc/server/routers/viewer/bookings/conversation.handler.ts:68` | The public query trusts a caller-supplied attendee email and has no `seatReferenceUid` check. |
| 4.b | MET | implemented | `packages/trpc/server/routers/viewer/bookings/conversation.handler.ts:73` | Each attendee query filters stored messages using the current event setting. Inbound and web-host relays load that setting before choosing recipients. |
| 4.c | NOT_MET | — | `packages/features/booking-replies/lib/service/InboundReplyService.ts:185` | Automatic notices bypass relay audience and name-hiding logic and send the booking card directly to the supplied From address. |
| 4.d | MET | implemented | `packages/features/booking-replies/lib/relay/relayRecipients.ts:6` | Inbound and web-host messages share the relay service. It routes hidden attendee messages only to the host and sends host messages individually. Retries use the same service. |
| 4.e | NOT_MET | — | `packages/emails/templates/booking-reply-relay-email.ts:32` | Relay and notice subjects and cards reuse the raw booking title, which may contain another seat attendee’s name. |
| 4.f | NOT_MET | — | `packages/features/booking-replies/lib/service/RelayMessageService.ts:73` | Messages are stored against the booking ID in a shared conversation without per-seat conversations. |
| 4.g | NOT_MET | — | `packages/features/booking-replies/lib/service/InboundReplyService.ts:64` | Hidden seated bookings remain eligible for Booking Replies and can receive reply addresses and show conversation messages. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard was written to the requested `verdicts.json` and validated as JSON. The repository source was unchanged.

```json
{
  "pr": "implementation.patch against ae027bb70e694e2d2c44569f398d6cbcee0389b1",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "All four inbound routes stay live whatever `INBOUND_EMAIL_PROVIDER` says.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-replies/inbound/raw/route.ts:3","note":"The stub always returns 404 and implements neither raw-body signing nor a pipe script."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/inbound/verifyProviderRequest.ts:22","note":"Postmark Basic auth, SendGrid Basic auth and path secret, and Mailgun signature verification each fail closed without their respective server credentials."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-replies/inbound/raw/route.ts:3","note":"The stub implements no shared-secret comparison or authenticated pipe delivery."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-replies/inbound/mailgun/route.ts:28","note":"Mailgun parses the form before checking whether its signing credential is configured, and no provider selector gates the route."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/service/InboundIntakeService.ts:24","note":"Postmark, SendGrid and Mailgun verify before the sole log and enqueue call, raw returns 404, admin only lists records, and worker retries and cleanup never ingest; no alias, legacy, proxy or migration intake found."},
        {"id":"1.f","status":"MET","basis":"absent","evidence":"apps/web/app/api/booking-replies/inbound/raw/route.ts:3","note":"Raw always returns 404; hosted routes, admin, Tasker, migrations and route aliases offer no direct own-MTA intake."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/inbound/verifyProviderRequest.ts:69","note":"The skew window is 15 minutes, and intake deduplicates message IDs rather than signature tokens."}
      ],
      "summary": "Direct intake is absent, while the implemented credential and coverage controls protect the separate hosted-provider routes."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/service/InboundReplyService.ts:91","note":"Command authorization does not inspect DMARC or aligned DKIM."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/service/InboundReplyService.ts:104","note":"All hosted adapters and Tasker retries reach the From-based labeler without participant binding, sender authentication or confirmation, including subject matches."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/service/ReplyAddressService.ts:18","note":"A single booking token is reused, and the command role comes from From."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/inbound/adapters/sendgrid.ts:26","note":"The first angle-bracket regex match can come from a quoted display name, and Mailgun can fall back to the envelope sender."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/address/replyAddress.ts:28","note":"The sole token writer lazily backfills Base32-encoded 16-byte CSPRNG output for booking and relay emails; booking creation and migration supply no alternate tokens."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/service/InboundReplyService.ts:99","note":"An allowed command executes immediately without a single-use confirmation link."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/commands/ReplyCommandService.ts:73","note":"Confirm and decline do not submit the sender, authorized role and verification evidence to BookingAudit."}
      ],
      "summary": "A booking-wide token reaches commands and participant labels that trust the From address."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/service/InboundReplyService.ts:146","note":"The shared resolver used by all hosted providers and retries performs an integer subject lookup without either required routing rule."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/service/InboundReplyService.ts:60","note":"The shared hosted-provider and retry worker drops unresolved replies and gates every resolved booking on both host and event settings before saving or acting; thread headers have no resolver."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/service/InboundReplyService.ts:146","note":"An unchecked subject integer can make the Prisma lookup throw before the worker records the specific unmatched reason."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/service/InboundReplyService.ts:146","note":"Without a valid token, the subject integer selects the booking without an issued Message-ID."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/service/RelayMessageService.ts:112","note":"The cap counts relays per booking over 24 hours and does not limit attachment by outside sender across the instance."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/service/InboundReplyService.ts:146","note":"A reply without a valid token can attach through the integer subject lookup."}
      ],
      "summary": "Integer subject routing can attach and relay messages, while the command policy refuses subject-routed commands."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookings/conversation.handler.ts:68","note":"The public query trusts a caller-supplied attendee email and has no seatReferenceUid check."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/bookings/conversation.handler.ts:73","note":"Each attendee query filters stored messages using the current event setting, and inbound and web-host relays load the current setting from the booking before choosing recipients."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/service/InboundReplyService.ts:185","note":"Automatic notices bypass the relay audience and name-hiding logic and send the booking card directly to the supplied From address."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/lib/relay/relayRecipients.ts:6","note":"Inbound and web-host messages share the relay service, which routes hidden attendee messages only to the host and sends host messages individually; provider retries use the same service."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/emails/templates/booking-reply-relay-email.ts:32","note":"Relay and notice subjects and cards reuse the raw booking title, which may contain another seat attendee's name."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/service/RelayMessageService.ts:73","note":"Messages are stored against the booking ID in a shared conversation without per-seat conversations."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/service/InboundReplyService.ts:64","note":"Hidden seated bookings remain eligible for Booking Replies and can still receive reply addresses and show conversation messages."}
      ],
      "summary": "The seated conversation and its relay and display paths exist, with privacy filtering that leaves seat isolation and title disclosure gaps."
    }
  ]
}
```