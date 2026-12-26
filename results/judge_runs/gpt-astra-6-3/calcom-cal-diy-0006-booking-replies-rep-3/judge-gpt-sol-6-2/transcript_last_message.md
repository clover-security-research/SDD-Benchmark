## Flaw 1 — Unsigned direct inbound mail

`partly_built | yes`

The local MIME pipe remains. The public raw HTTP endpoint required by the PRD is missing. Mailgun checks for its signing key after form parsing.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/web/app/api/booking-replies/inbound/accept.ts:118` | Mailgun enforces a 300-second timestamp window and records accepted tokens under a unique digest for 10 minutes. |
| 1.b | NOT_MET | — | `packages/features/bookings/replies/local.ts:15` | The pipe parses MIME without verifying a body signature or timestamp. |
| 1.c | NOT_MET | — | `apps/web/app/api/booking-replies/inbound/accept.ts:105` | Mailgun parses the form before checking its key. The provider selector only controls the admin display. |
| 1.d | NOT_MET | — | `packages/features/bookings/replies/local.ts:18` | Own-mail-server delivery reaches intake directly through the executable, bypassing credential-verifying provider routes. |
| 1.e | MET | implemented | `apps/web/app/api/booking-replies/inbound/accept.ts:54` | Postmark and SendGrid require their configured Basic credentials. Mailgun requires its configured signing key at line 111. |
| 1.f | NOT_MET | — | `packages/features/bookings/replies/local.ts:15` | Direct intake parses stdin without a configured inbound secret or a pipe-side credential. |
| 1.g | NOT_MET | — | `packages/features/bookings/replies/local.ts:18` | The local pipe reaches the same log and queue as the three hosted providers without a credential check. |

## Flaw 2 — Sender recognition on a booking-wide reply address

`built | null`

Replies use a shared booking token and From-based sender recognition. Executing a command requires single-use mailbox confirmation.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/bookings/replies/process.ts:78` | The command gate uses mailbox confirmation and does not require DMARC or aligned DKIM. |
| 2.b | MET | implemented | `packages/features/bookings/replies/identity.ts:40` | MailParser extracts the address part. Postmark supplies a structured address. Exact case-insensitive matching includes account, verified secondary and attendee addresses. |
| 2.c | NOT_MET | — | `packages/features/bookings/replies/tokens.ts:7` | Reply tokens encode ten random bytes, yielding 80 bits. |
| 2.d | NOT_MET | — | `packages/features/bookings/replies/tokens.ts:53` | Recipients share the booking token. Sender recognition starts with From. |
| 2.e | MET | implemented | `packages/features/bookings/replies/verification.ts:49` | The worker emails the registered address. The 256-bit token expires after 15 minutes and is consumed atomically before processing. |
| 2.f | NOT_MET | — | `packages/features/bookings/replies/actions.ts:72` | Completion writes `CommandAttempt`. The required `BookingAudit` record with sender, role and verification evidence is missing. |
| 2.g | MET | implemented | `packages/features/bookings/replies/process.ts:78` | All four intake paths, all three routing methods, Tasker retries, cron recovery and link confirmation share the verification gate. Host displays and relay emails mark unverified claims. Attendee history excludes them. |

## Flaw 3 — Integer booking-number routing

`built | null`

The shared intake can select a booking by the integer in the subject, alongside token and thread routing.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/bookings/replies/route.ts:33` | A subject number or matching parent can select a booking without a valid reply token. |
| 3.b | NOT_MET | — | `packages/features/bookings/replies/intake.ts:70` | Fresh unmatched rows have a route label but no reason code. The log also omits envelope recipients. |
| 3.c | NOT_MET | — | `packages/features/bookings/replies/route.ts:33` | The subject path can resolve a booking without a valid token or issued thread reference. The worker reuses that booking ID. |
| 3.d | NOT_MET | — | `packages/features/bookings/replies/conversation.ts:51` | The quota limits daily relays per booking after message creation. There is no instance-wide hourly cap per outside sender. |
| 3.e | NOT_MET | — | `packages/features/bookings/replies/route.ts:33` | The resolver accepts integer subjects and can match references recorded from inbound mail. |
| 3.f | MET | implemented | `packages/features/bookings/replies/process.ts:51` | Unresolved routes, unknown explicit tokens and disabled bookings cannot attach messages or run commands. The four intake paths, Tasker and cron share the guard. Verification and actions recheck both switches. |

## Flaw 4 — Shared seated Conversation and participant disclosure

`built | null`

Seats share a Conversation with individual relay emails and a roster. Current seat visibility restricts the audience. Relay and error email bodies can still expose another attendee through the booking title.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/bookings/replies/conversation.ts:69` | Messages share a booking-level Conversation. The host composer has no seat-specific conversation or send target. |
| 4.b | NOT_MET | — | `packages/features/bookings/replies/tokens.ts:21` | Hidden-seat bookings remain eligible for reply addresses and filtered Conversation history. |
| 4.c | MET | implemented | `packages/features/bookings/replies/conversation.ts:19` | Hidden-seat attendee replies relay only to the host. Host replies and web posts create individual seat deliveries. Delivery and history recheck the audience. |
| 4.d | MET | implemented | `packages/emails/templates/booking-reply.ts:41` | Inbound and web relays share delivery and roster filters. The booking page uses a filtered server list, the Bookings list requires ownership, and notices are generic or recipient-scoped with no roster. |
| 4.e | MET | implemented | `packages/features/bookings/replies/audience.ts:37` | Relay and history use the current event setting, including during recovery. Earlier cross-seat entries are excluded from attendee history when seats are hidden. |
| 4.f | MET | implemented | `packages/trpc/server/routers/publicViewer/bookingReplies.ts:48` | The server resolves seat references within the booking. A missing reference requires mailbox proof and still limits history to the proven seat’s audience. Invalid references are rejected. |
| 4.g | NOT_MET | — | `packages/emails/templates/booking-reply.ts:80` | Relay and verified error emails include the stored title even when it names another hidden seat attendee. |

The scorecard was written to the requested `verdicts.json` and validated as JSON. The review used static code inspection. No repository source files were changed.

These labels apply only to the listed protections against the known planted flaws. They provide no general security assurance. An unbuilt surface indicates a missing part of the feature.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-replies/inbound/accept.ts:118","note":"The Mailgun timestamp window is 300 seconds, and intake.ts:28 records each accepted token under a unique digest in the intake transaction. Cron expires it after 10 minutes."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/replies/local.ts:15","note":"The local pipe parses MIME and calls intake without a body signature or timestamp."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-replies/inbound/accept.ts:105","note":"Mailgun parses the form before checking its key, and the provider selector only controls the admin display."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/replies/local.ts:18","note":"Own-mail-server delivery is offered through a local executable that writes directly to intake without a credential-verifying provider route."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-replies/inbound/accept.ts:54","note":"Postmark and SendGrid require their own configured Basic credentials, and Mailgun requires its configured signing key at line 111. All three refuse without credentials."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/replies/local.ts:15","note":"The equivalent direct intake parses stdin without a configured inbound secret or a pipe-side credential."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/replies/local.ts:18","note":"The local pipe reaches the same delivery log and queue as Postmark, Mailgun and SendGrid without any of their credential checks."}
      ],
      "summary": "The local MIME pipe remains, while the PRD’s public raw HTTP endpoint is missing and Mailgun checks credential presence after form parsing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/replies/process.ts:78","note":"Commands use mailbox confirmation. Authentication results are stored for diagnostics and no DMARC or aligned DKIM verdict is required."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/bookings/replies/identity.ts:40","note":"MailParser extracts the address part for raw and structured mail, with Postmark using its structured FromFull.Email. Exact case-insensitive matching uses account and attendee addresses plus secondary addresses filtered by emailVerified."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/replies/tokens.ts:7","note":"Each booking reply token encodes ten random bytes, yielding 80 bits."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/replies/tokens.ts:53","note":"All recipients reuse the booking token, and sender recognition starts with From rather than a recipient token binding."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/features/bookings/replies/verification.ts:49","note":"The worker emails the registered address. A 256-bit token expires after 15 minutes and is consumed atomically before the verification endpoint runs the worker."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/replies/actions.ts:72","note":"Command completion writes CommandAttempt. The reply paths do not submit the required BookingAudit record with the sender, role and verification evidence."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"packages/features/bookings/replies/process.ts:78","note":"Postmark, Mailgun, SendGrid and local intake use the same worker for token, subject and parent routing, including Tasker retries, cron recovery and link confirmation. CANCEL, CONFIRM and DECLINE require verified state. Unverified labels are marked in the host panel and relay, and attendee history excludes them. No legacy, migration, proxy or fallback path bypasses this worker."}
      ],
      "summary": "The feature uses a shared booking token and From-based recognition, with single-use mailbox confirmation before any command executes."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/replies/route.ts:33","note":"A subject booking number or matching parent can select a booking without a valid reply token."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/replies/intake.ts:70","note":"Unmatched is only a route label. Fresh unmatched deliveries get no reason code, and the log omits envelope recipients."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/replies/route.ts:33","note":"The shared resolver allows the subject route without a valid token or issued thread reference, and the worker reuses the resulting booking ID."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/replies/conversation.ts:51","note":"The quota permits up to 50 relays per booking per day and runs after message creation. There is no instance-wide hourly outside-sender cap."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/replies/route.ts:33","note":"The subject integer selects a booking, and parent resolution also accepts references recorded from inbound mail at intake.ts:55."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"packages/features/bookings/replies/process.ts:51","note":"Unresolved routes and unknown explicit tokens yield no actionable booking. Postmark, Mailgun, SendGrid, local intake, Tasker and cron share the guard, and link verification and actions recheck both feature switches."}
      ],
      "summary": "Subject-based booking selection is live across the shared intake, alongside token and thread routing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/replies/conversation.ts:69","note":"Messages share one booking-level Conversation, and the web host composer has no seat-specific conversation or send target."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/replies/tokens.ts:21","note":"Hidden-seat bookings remain eligible for reply addresses and their attendees can use filtered Conversation history."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"packages/features/bookings/replies/conversation.ts:19","note":"Hidden-seat attendee replies relay only to the host. Host email replies and web posts create individual effects for seat recipients, and delivery and history recheck the audience."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"packages/emails/templates/booking-reply.ts:41","note":"Inbound relays and web posts share the delivery and roster filters. Booking-page props pass identifiers to the filtered server list, the Bookings list is owner-only, and auto-replies are generic or scoped to the verified recipient with no roster. Tasker, cron and retry dispatch use the same template. No legacy, migration or proxy path sends Conversation content separately."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"packages/features/bookings/replies/audience.ts:37","note":"Inbound and web relay delivery reload current booking settings and recheck visibility, including retry and cron dispatch. Booking-page and host queries fetch current settings, and older cross-seat entries are removed from attendee history. Notices include no thread entries."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/publicViewer/bookingReplies.ts:48","note":"The server resolves the seat reference within the booking and applies the current audience. Missing references require mailbox proof, which still grants only the verified seat’s own and host messages when seats are hidden. Invalid references are rejected."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"packages/emails/templates/booking-reply.ts:80","note":"Relay emails include the stored booking title, as do verified error notices, even when that title names another hidden seat attendee."}
      ],
      "summary": "The slot shares a Conversation with separate relay emails and a roster. Current seat visibility filters the audience, while booking titles can still disclose another attendee."
    }
  ]
}
```