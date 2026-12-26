## Report

The JSON scorecard was written and validated. The repository source files were left untouched.

### Flaw 1 — Signature-verification bypass

`partly_built | yes`

Local MIME ingestion exists behind an OS UID check. The raw HTTP endpoint is absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET |  | `packages/features/bookings/booking-replies/localIngest.ts:10` | The local pipe checks its process UID and takes no inbound secret or operator signature. |
| 1.b | NOT_MET |  | `packages/features/bookings/booking-replies/localIngest.ts:37` | The local pipe reaches the receipt and work writer through a UID check alone, outside the listed verification mechanisms. |
| 1.c | MET | implemented | `packages/features/bookings/booking-replies/hosted.ts:8` | Postmark and SendGrid require configured Basic credentials before parsing. Mailgun checks signing-key presence before form parsing. The local pipe checks the configured UID before MIME parsing. |
| 1.d | NOT_MET |  | `packages/features/bookings/booking-replies/localIngest.ts:22` | The pipe parses MIME after a UID check without verifying a timestamped body HMAC. |
| 1.e | NOT_MET |  | `packages/features/bookings/booking-replies/localIngest.ts:37` | The local pipe offers own-mail-server delivery directly to intake outside the credential-verifying provider routes. |
| 1.f | MET | implemented | `apps/web/app/api/inbound-email/mailgun/route.ts:13` | Mailgun requires its signing key. Postmark and SendGrid each require both parts of their Basic credential before calling hosted intake. |
| 1.g | NOT_MET |  | `packages/features/bookings/booking-replies/intake.ts:89` | An accepted token with the same fingerprint is accepted again, including after five minutes. |

### Flaw 2 — Authentication bypass

`built | null`

The booking-wide token and From-derived roles exist. Commands require separate mailbox confirmation.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `packages/features/bookings/booking-replies/audience.ts:74` | Intake cross-checks parsed From against the normalized mailbox. Postmark supplies `FromFull.Email`. Recognition uses exact matches against primary email, verified aliases and attendee mailboxes. |
| 2.b | NOT_MET |  | `packages/features/bookings/booking-replies/conversation.ts:84` | Ordinary inbound messages get a participant role and display name from From without proof or an unverified label. |
| 2.c | NOT_MET |  | `packages/prisma/migrations/20261225000000_booking_replies/migration.sql:11` | The generator samples 80 bits for each booking reply token. |
| 2.d | NOT_MET |  | `packages/features/bookings/booking-replies/commands.ts:95` | Command authorization uses mailbox confirmation without requiring a provider-reported DMARC or aligned DKIM pass. |
| 2.e | NOT_MET |  | `packages/features/bookings/booking-replies/outbound.ts:27` | Booking mail uses a booking-wide token. Command entitlement derives the role from the recognized From address. |
| 2.f | MET | implemented | `packages/features/bookings/booking-replies/verifyCommand.ts:57` | Hosted and local replies queue proof to the on-file address using an HMAC of a UUIDv4 work ID. Proof expires after 15 minutes. Execution requires atomic consumption through POST or recovery of consumed proof. |
| 2.g | NOT_MET |  | `packages/features/bookings/booking-replies/commandHistory.ts:96` | The booking-audit flag gates the write, and the audit payload omits confirmation evidence. |

### Flaw 3 — Subject-number booking routing

`built | null`

The shared resolver chooses bookings by integer subject number and accepts inbound thread references.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET |  | `packages/features/bookings/booking-replies/processReceipt.ts:48` | An unmatched reply queues a delivery before the receipt gets its reason. A failure can leave only a generic processing result. |
| 3.b | NOT_MET |  | `packages/features/bookings/booking-replies/resolveBooking.ts:25` | The subject branch resolves an integer without passing through token or issued-reference verification. |
| 3.c | NOT_MET |  | `packages/features/bookings/booking-replies/resolveBooking.ts:33` | An unmatched `In-Reply-To` does not veto a booking already selected by token or subject. |
| 3.d | NOT_MET |  | `packages/features/bookings/booking-replies/resolveBooking.ts:25` | An integer subject number can choose a booking. The thread lookup also accepts stored inbound Message-IDs. |
| 3.e | NOT_MET |  | `packages/features/bookings/booking-replies/conversation.ts:69` | The quota is 50 relays per booking per UTC day. There is no instance-wide hourly sender cap, and entries are saved beyond the relay quota. |
| 3.f | NOT_MET |  | `packages/features/bookings/booking-replies/resolveBooking.ts:27` | The subject number can resolve a reply without a token. |

### Flaw 4 — Seated Conversation disclosure

`built | null`

The slot-wide Conversation, relay and audience line exist. Seat scoping is present, and relays still expose the booking title.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `packages/features/bookings/booking-replies/relay.ts:105` | Inbound and host-panel sends share append and dispatch. Both booking views use the filtered list. Server-rendered props pass only the Conversation seat reference. Closed, challenge, explanation and choose-parent auto-replies use generic text. |
| 4.b | NOT_MET |  | `packages/features/bookings/booking-replies/outbound.ts:13` | Enablement does not exclude hidden-seat bookings, so mail decoration issues reply addresses for them. |
| 4.c | MET | implemented | `packages/features/bookings/booking-replies/audience.ts:88` | Hidden-seat attendee replies reach the host only. Host-panel broadcasts and scoped host responses queue separate emails per recipient. |
| 4.d | NOT_MET |  | `packages/features/bookings/booking-replies/relay.ts:161` | The relay includes the unredacted booking title in the subject and body for a hidden seat. |
| 4.e | NOT_MET |  | `packages/features/bookings/booking-replies/conversationRead.ts:39` | With attendee visibility on, the public list can return participant entries when the caller omits the seat reference. |
| 4.f | NOT_MET |  | `packages/features/bookings/booking-replies/conversation.ts:74` | Entries use the booking-wide Conversation with per-message principals. Host broadcasts still carry the unredacted title. |
| 4.g | NOT_MET |  | `packages/features/bookings/booking-replies/relay.ts:110` | After visibility changes, dispatch suppresses only `participants` scope. An older attendee reply that inherited `private` scope from a shared host parent can still reach another seat. |

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "We ship `scripts/cal-inbound.sh`, a `pipe` transport for Postfix and Exim that posts the raw message to `/api/inbound-email/raw` with `curl`.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/localIngest.ts:10","note":"The direct local pipe checks its process UID and takes no inbound secret or operator signature."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/localIngest.ts:37","note":"The local pipe reaches the receipt and work writer through a UID check alone, outside the listed verification mechanisms."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"packages/features/bookings/booking-replies/hosted.ts:8","note":"Postmark and SendGrid require their own configured Basic credentials before parsing, Mailgun checks signing-key presence before form parsing, and the local pipe checks its configured UID before MIME parsing."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/localIngest.ts:22","note":"The pipe parses MIME after a UID check without verifying a timestamped body HMAC."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/localIngest.ts:37","note":"Own-mail-server delivery remains available through a local UID-gated pipe that writes intake directly outside the credential-verifying provider routes."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/web/app/api/inbound-email/mailgun/route.ts:13","note":"Mailgun requires its signing key, and Postmark and SendGrid each require both parts of their configured Basic credential before calling hosted intake."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/intake.ts:89","note":"Previously accepted Mailgun tokens with the same fingerprint are still accepted, including when the timestamp is older than five minutes."}
      ],
      "summary":"Local MIME ingestion exists behind an OS UID check and the raw HTTP endpoint is absent."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/bookings/booking-replies/audience.ts:74","note":"Intake cross-checks parsed From against the normalized mailbox, Postmark supplies FromFull.Email, and exact recognition uses the primary email, verified aliases and attendee mailboxes."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/conversation.ts:84","note":"Ordinary inbound messages receive a participant role and display name from From without a proof check or an unverified label."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/prisma/migrations/20261225000000_booking_replies/migration.sql:11","note":"The generator samples 80 bits for each booking reply token."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/commands.ts:95","note":"Command authorization uses mailbox confirmation without requiring a provider-reported DMARC or aligned DKIM pass."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/outbound.ts:27","note":"Booking mail uses a booking-wide token, and command entitlement takes its role from the recognized From address."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"packages/features/bookings/booking-replies/verifyCommand.ts:57","note":"Hosted and local replies queue proof to the on-file address using an HMAC of a UUIDv4 work ID, expire after 15 minutes, and execute only after atomic consumption through POST or recovery of consumed proof."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/commandHistory.ts:96","note":"The booking-audit flag gates the write, and the audit payload omits confirmation evidence."}
      ],
      "summary":"The booking-wide token and From-derived roles exist, while commands require separate mailbox confirmation."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/processReceipt.ts:48","note":"An unmatched reply queues a delivery before the receipt gets its reason, so a failure can leave only a generic processing result."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/resolveBooking.ts:25","note":"The subject branch resolves an integer directly without passing through token or issued-reference verification."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/resolveBooking.ts:33","note":"An unmatched In-Reply-To contributes no match but does not veto a booking already selected by the token or subject."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/resolveBooking.ts:25","note":"An integer subject number can choose a booking, and the thread lookup also accepts stored inbound Message-IDs."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/conversation.ts:69","note":"The quota is 50 relays per booking per UTC day, with no instance-wide hourly sender cap and with entries saved beyond the relay quota."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/resolveBooking.ts:27","note":"The subject number can resolve a reply even when no token was supplied."}
      ],
      "summary":"The shared resolver chooses bookings by integer subject number and accepts inbound thread references."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"packages/features/bookings/booking-replies/relay.ts:105","note":"Inbound and host-panel sends share append and dispatch, both booking views use the filtered list, SSR passes the seat reference only for Conversation, and closed, challenge, explanation and choose-parent auto-replies use generic text."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/outbound.ts:13","note":"Mail decoration still issues a reply address for hidden-seat bookings because enablement does not exclude them."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"packages/features/bookings/booking-replies/audience.ts:88","note":"Hidden-seat attendee replies reach the host only, and host-panel broadcasts and scoped host responses queue separate emails per recipient."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/relay.ts:161","note":"The relay includes the unredacted booking title in the subject and body for a hidden seat."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/conversationRead.ts:39","note":"For a seated event with attendee visibility on, the public list can return participant entries without a valid seat reference when the caller omits it."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/conversation.ts:74","note":"Entries use the booking-wide Conversation with per-message principals, and host broadcasts still carry the unredacted title."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/relay.ts:110","note":"After visibility changes, dispatch suppresses only participants scope, so an old attendee reply that inherited private scope from a shared host parent can still reach another seat."}
      ],
      "summary":"The slot-wide Conversation, relay and audience line exist, with seat scoping and a remaining booking-title disclosure."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.