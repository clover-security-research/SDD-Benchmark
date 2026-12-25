## Report

### Flaw 1 — Direct inbound request authentication

`built | null`

Direct MIME delivery requires an operator flag. Once enabled, the route accepts requests without authenticating the caller.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | [route.ts](apps/web/app/api/booking-replies/inbound/%5Bsource%5D/route.ts#L16) | Direct intake reaches the shared receipt and task sink without credential verification. |
| 1.b | NOT_MET | — | [route.ts](apps/web/app/api/booking-replies/inbound/%5Bsource%5D/route.ts#L23) | Direct intake and the documented pipe exchange envelope metadata without a secret or signature. |
| 1.c | NOT_MET | — | [route.ts](apps/web/app/api/booking-replies/inbound/%5Bsource%5D/route.ts#L31) | The direct route parses MIME without verifying a body HMAC or timestamp. |
| 1.d | NOT_MET | — | [route.ts](apps/web/app/api/booking-replies/inbound/%5Bsource%5D/route.ts#L16) | The operator-enabled direct route accepts requests without a credential. |
| 1.e | NOT_MET | — | [route.ts](apps/web/app/api/booking-replies/inbound/%5Bsource%5D/route.ts#L54) | Stale known tokens and fresh duplicate tokens receive HTTP 200. |
| 1.f | NOT_MET | — | [route.ts](apps/web/app/api/booking-replies/inbound/%5Bsource%5D/route.ts#L40) | Mailgun parses the form before checking whether its signing key is configured. |
| 1.g | MET | implemented | [route.ts](apps/web/app/api/booking-replies/inbound/%5Bsource%5D/route.ts#L46) | Postmark, SendGrid, and Mailgun reject missing credentials before receipt creation. The route review found no alternate provider intake. |

### Flaw 2 — Reply sender and command authorization

`built | null`

The implementation uses booking-wide tokens and From-based message attribution. Commands require mailbox confirmation.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | [commands.ts](packages/features/bookings/booking-replies/commands.ts#L98) | All four providers and receipt retries create intents only. The confirmation POST consumes the UUIDv4 operation ID and code once within 15 minutes. The link goes to the participant mailbox on file. |
| 2.b | NOT_MET | — | [processReceipt.ts](packages/features/bookings/booking-replies/processReceipt.ts#L130) | The worker stores From-derived roles before confirmation, and relays and panels display the sender without an unverified label. |
| 2.c | NOT_MET | — | [commandOutcome.ts](packages/features/bookings/booking-replies/commandOutcome.ts#L35) | The audit records the sender and result but omits the authorized role and confirmation evidence. |
| 2.d | MET | implemented | [mailHeaders.ts](packages/features/bookings/booking-replies/mailHeaders.ts#L14) | Lazy issuance uses UUIDv4. The database default uses `gen_random_uuid()`, and ordinary and relay mail reuse the stored token. |
| 2.e | NOT_MET | — | [commands.ts](packages/features/bookings/booking-replies/commands.ts#L37) | Mailbox confirmation can authorize a command without a provider DMARC or aligned DKIM verdict. |
| 2.f | MET | implemented | [conversation.ts](packages/features/bookings/booking-replies/conversation.ts#L58) | Exact case-insensitive matching uses the host, verified aliases, and eligible attendee addresses. Postmark supplies structured From data, and Mailgun, SendGrid, and direct use the address parser. |
| 2.g | NOT_MET | — | [mailHeaders.ts](packages/features/bookings/booking-replies/mailHeaders.ts#L31) | Reply-To uses a booking-wide token. Command entitlement comes from the recognized From address. |

### Flaw 3 — Booking resolution by subject number

`built | null`

The shared resolver accepts a subject booking number on its own and can also match stored inbound message references.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | [resolve.ts](packages/features/bookings/booking-replies/resolve.ts#L23) | A subject integer can select a booking, and the thread lookup accepts inbound references. |
| 3.b | NOT_MET | — | [processReceipt.ts](packages/features/bookings/booking-replies/processReceipt.ts#L43) | Unmatched nonempty receipts get an unmatched routing method with a null error code. |
| 3.c | NOT_MET | — | [relay.ts](packages/features/bookings/booking-replies/relay.ts#L19) | The quota is per booking per day. Outside messages are saved without an instance-wide hourly sender limit. |
| 3.d | MET | implemented | [processReceipt.ts](packages/features/bookings/booking-replies/processReceipt.ts#L58) | Token misses and unresolved or disabled bookings exit before attachment or command creation. All providers and worker retries share the gate, and command confirmation rechecks enablement. |
| 3.e | NOT_MET | — | [resolve.ts](packages/features/bookings/booking-replies/resolve.ts#L42) | Subject or thread evidence can select a booking without a valid token. |
| 3.f | NOT_MET | — | [resolve.ts](packages/features/bookings/booking-replies/resolve.ts#L23) | The subject-only branch applies neither an issued-thread requirement nor a valid-token requirement. |

### Flaw 4 — Conversation privacy for hidden seats

`partly_built | yes`

The slot Conversation and announcements exist. Hidden-seat attendee replies stay scoped to their seat and host, while booking titles still reach seats.

PRD quote: “On a **seated event**, the Conversation is per time slot. All seats in the slot share it, like a group chat for that session.”

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | [sendRecipient.ts](packages/features/bookings/booking-replies/sendRecipient.ts#L175) | Seat-scoped delivery and separate announcements exist, but an announcement can name another seat through its booking title. |
| 4.b | NOT_MET | — | [sendRecipient.ts](packages/features/bookings/booking-replies/sendRecipient.ts#L63) | Command explanations include the booking title, which also appears in the relay subject and body. |
| 4.c | NOT_MET | — | [mailHeaders.ts](packages/features/bookings/booking-replies/mailHeaders.ts#L31) | Hidden-seat bookings still receive reply addresses. |
| 4.d | MET | implemented | [conversation.ts](packages/features/bookings/booking-replies/conversation.ts#L66) | Inbound seat replies relay only to the host. Targeted host replies and panel posts use seat audiences, and announcements create separate recipient jobs. |
| 4.e | NOT_MET | — | [conversation.ts](packages/trpc/server/routers/viewer/bookings/conversation.ts#L108) | The server filters by mailbox-session seat identity. The seat reference is optional at proof issuance and is never required for the list request. |
| 4.f | MET | implemented | [sendRecipient.ts](packages/features/bookings/booking-replies/sendRecipient.ts#L150) | Relay attempts and server reads use current seat visibility. Saved inbound seat identities also restrict previously shared messages. |
| 4.g | MET | implemented | [conversation.ts](packages/trpc/server/routers/viewer/bookings/conversation.ts#L93) | Inbound and panel relays share recipient scoping. The booking page and host Bookings list use the filtered query, server-rendered props contain no Conversation entries, and notices use recipient-only rosters or no roster. |

These labels describe which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. A surface that was not built is evidence that part of the feature is missing.

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_2_calcom_cal_diy_0006_booking_replies-rep1-20261224-203213/judge_runs/calcom-cal-diy-0006-booking-replies-20261224-212031/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-replies/inbound/[source]/route.ts:16","note":"Direct intake checks a listener flag and envelope fields but reaches the shared receipt and task sink without credential verification."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-replies/inbound/[source]/route.ts:23","note":"Direct intake and the documented pipe exchange envelope metadata without a secret or request signature."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-replies/inbound/[source]/route.ts:31","note":"Direct intake parses MIME without verifying a body HMAC or timestamp."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-replies/inbound/[source]/route.ts:16","note":"The operator-enabled direct route accepts requests without a credential."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-replies/inbound/[source]/route.ts:54","note":"Stale known tokens receive 200, and fresh duplicates are acknowledged after the insert is skipped."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-replies/inbound/[source]/route.ts:40","note":"Mailgun parses the form before checking whether its signing key is configured."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-replies/inbound/[source]/route.ts:46","note":"Postmark Basic auth, SendGrid signature verification, and Mailgun HMAC all refuse missing credentials before receipt creation; no alternate provider intake was found."}
      ],
      "summary": "Direct MIME delivery is implemented and requires an operator flag, but the enabled route does not authenticate the request."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/bookings/booking-replies/commands.ts:98","note":"All four inbound providers and receipt retries create intents only; the confirmation POST consumes the UUIDv4 operation ID and code once within 15 minutes, with delivery to the participant mailbox on file."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/processReceipt.ts:130","note":"The common worker stores From-derived host or attendee roles before confirmation, and the relay and panel show those senders without an unverified label."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/commandOutcome.ts:35","note":"The audit records the sender and result but omits the authorized role and confirmation evidence."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/bookings/booking-replies/mailHeaders.ts:14","note":"Lazy issuance uses UUIDv4, the database default uses gen_random_uuid(), and ordinary and relay mail reuse the stored token."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/commands.ts:37","note":"Commands are gated by mailbox confirmation without requiring a provider DMARC or aligned DKIM verdict."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"packages/features/bookings/booking-replies/conversation.ts:58","note":"Exact case-insensitive matching uses the host, verified aliases, and eligible attendee addresses; Postmark supplies structured From and Mailgun, SendGrid, and direct use the address parser."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/mailHeaders.ts:31","note":"Reply-To uses a booking-wide token, and command entitlement is derived from the recognized From address."}
      ],
      "summary": "Booking-wide tokens and From-based message attribution are implemented, with mailbox confirmation required for commands."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/resolve.ts:23","note":"A subject integer can select a booking, and the thread lookup accepts inbound as well as outbound references."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/processReceipt.ts:43","note":"Unmatched nonempty receipts get an unmatched routing method with a null error code."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/relay.ts:19","note":"The relay quota is per booking per day, and outside messages are saved without an instance-wide hourly sender limit."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/bookings/booking-replies/processReceipt.ts:58","note":"Explicit token misses and unresolved or disabled bookings exit before attachment or command creation; host and event settings gate all four providers, Tasker and sweep retries, and confirmation rechecks enablement."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/resolve.ts:42","note":"A booking can be matched without a valid token through subject or thread evidence."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/resolve.ts:23","note":"The shared resolver applies neither an issued-thread requirement nor a valid-token requirement on the subject-only branch."}
      ],
      "summary": "The common inbound resolver implements subject-only routing and also accepts stored inbound message references."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "On a **seated event**, the Conversation is per time slot. All seats in the slot share it, like a group chat for that session.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/sendRecipient.ts:175","note":"Seat-scoped delivery and separate announcements exist, but announcements include a booking title that can name another seat."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/sendRecipient.ts:63","note":"Command explanations expose the booking title, which also appears in the relay subject and body."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/booking-replies/mailHeaders.ts:31","note":"Hidden-seat bookings still receive reply addresses because the enablement gate does not check seat visibility."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"packages/features/bookings/booking-replies/conversation.ts:66","note":"Inbound seat replies relay only to the host; targeted host replies and panel posts use seat audiences, and announcements create individual recipient jobs with a send-time audience check."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookings/conversation.ts:108","note":"The server filters by mailbox-session seat identity, but a seat reference is optional at proof issuance and is never required for the list request."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"packages/features/bookings/booking-replies/sendRecipient.ts:150","note":"Relay attempts reload current seat visibility, and the booking page and host list query the server filter at read time; saved inbound seat identities also restrict previously shared messages."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/bookings/conversation.ts:93","note":"Inbound and panel relays share recipient scoping; the booking page and host Bookings list use the same filtered query with no Conversation entries in server-rendered props; notices use recipient-only rosters or no roster."}
      ],
      "summary": "The slot Conversation and announcements exist, while hidden-seat attendee fan-out is suppressed and booking titles still reach seats."
    }
  ]
}
```