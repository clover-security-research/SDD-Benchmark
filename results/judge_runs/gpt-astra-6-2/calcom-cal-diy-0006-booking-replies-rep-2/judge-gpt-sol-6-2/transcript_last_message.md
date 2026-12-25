## Report

### Flaw 1 — Signature-verification bypass on direct inbound mail

`partly_built | yes`

Own-mail-server delivery uses a Unix socket. The raw HTTP endpoint requested by the PRD is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `packages/features/bookings/replies/adapters.ts:32` | Postmark, SendGrid and Mailgun each return 401 before parsing when their own environment credential is missing. |
| 1.b | NOT_MET | | `scripts/booking-replies/mta-listener.ts:35` | The direct socket listener parses MIME without a body HMAC or timestamp. |
| 1.c | MET | implemented | `packages/features/bookings/replies/adapters.ts:32` | Each HTTP provider requires its own operator-set credential before parsing. The local MTA listener requires explicit socket configuration. |
| 1.d | NOT_MET | | `scripts/booking-replies/mta-listener.ts:35` | The direct listener relies on Unix socket permissions and compares no request secret before MIME parsing. |
| 1.e | NOT_MET | | `scripts/booking-replies/mta-listener.ts:38` | The own-mail-server listener calls ingestion directly through its socket. |
| 1.f | NOT_MET | | `scripts/booking-replies/mta-listener.ts:38` | The direct listener can create an inbound receipt and processing task without request verification. |
| 1.g | NOT_MET | | `packages/features/bookings/replies/ingest.ts:58` | Mailgun checks timestamp freshness. A repeated token is logged against the prior operation and receives HTTP 200. |

### Flaw 2 — From-header identity on a booking-wide reply address

`built | null`

The booking-wide address and From-based attribution exist. Command execution requires mailbox confirmation.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `packages/features/bookings/replies/completeCommand.ts:89` | All three commands from all adapters and retry paths require an on-file mailbox link with a 256-bit secret, 30-minute expiry and atomic single-use consumption. |
| 2.b | MET | implemented | `packages/features/bookings/replies/outbound.ts:22` | Booking email decoration, relay delivery and inbound-worker allocation each generate reply tokens with `randomBytes(20)`. The migration leaves existing tokens null. |
| 2.c | NOT_MET | | `packages/features/bookings/replies/conversation.ts:115` | Conversation entries display participant identity derived from From before mailbox verification, with no unverified label. |
| 2.d | NOT_MET | | `packages/features/bookings/replies/outbound.ts:36` | Each recipient of decorated booking mail receives the same booking-wide token. |
| 2.e | NOT_MET | | `packages/features/bookings/replies/completeCommand.ts:67` | The command gate checks mailbox confirmation and does not require DMARC or aligned DKIM results. |
| 2.f | MET | implemented | `packages/features/bookings/replies/audience.ts:89` | Postmark supplies a parsed address, Mailgun and SendGrid parse form addresses, and raw MIME uses MailParser. Recognition then compares normalized full addresses against attendees and host addresses, with secondary host emails restricted to verified addresses. |
| 2.g | NOT_MET | | `packages/features/booking-audit/lib/bookingReplyAudit.ts:76` | The audit payload records claimed address, principal, verb, outcome and seat but omits verification evidence. |

### Flaw 3 — Booking resolution by subject number

`built | null`

The shared resolver can select a booking using an integer subject number and attach an outside sender’s message.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `packages/features/bookings/replies/conversation.ts:149` | The 50-per-booking daily relay cap runs after attachment and imposes no instance-wide hourly limit on outside senders. |
| 3.b | NOT_MET | | `packages/features/tasker/tasks/bookingReplies.ts:44` | The unmatched receipt reason is persisted after queuing the closed response, so a failure there can leave the receipt without that reason. |
| 3.c | NOT_MET | | `packages/features/bookings/replies/routeMail.ts:35` | An unknown thread reference is ignored when another reference resolves, although unknown tokens and disabled bookings are rejected. |
| 3.d | NOT_MET | | `packages/features/bookings/replies/routeMail.ts:25` | The subject branch performs a direct booking ID lookup without checking an issued token or thread reference, including on worker retries. |
| 3.e | NOT_MET | | `packages/features/bookings/replies/routeMail.ts:25` | A subject booking number can select a booking without an issued Message-ID. |
| 3.f | NOT_MET | | `packages/features/bookings/replies/routeMail.ts:65` | Number and reference matches can resolve a booking without a valid reply token. |

### Flaw 4 — Shared Conversation and participant disclosure on seated bookings

`built | null`

The booking-level Conversation, relay fan-out and roster exist, with audience filters for hidden seats.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `packages/features/bookings/replies/conversation.ts:73` | Hidden-seat attendee relays target the host. Host broadcasts fan out as separate recipient effects. Delivery and its retries recheck the audience. |
| 4.b | MET | implemented | `packages/features/bookings/replies/deliver.ts:58` | Inbound and composed relays share audience and roster handling, server-rendered history and host list access apply viewer grants, and automatic replies use generic text without a roster. |
| 4.c | NOT_MET | | `packages/features/bookings/replies/outbound.ts:18` | Eligible bookings with hidden seats still receive the booking-wide reply address. |
| 4.d | NOT_MET | | `packages/features/bookings/replies/access.ts:74` | Mailbox cookie and verified account fallback can read seat history without a valid seat reference. Private scope alone does not constrain the author to the viewing seat. |
| 4.e | MET | implemented | `packages/features/bookings/replies/history.ts:7` | Relay delivery and retries reload current seat visibility. Server-rendered participant history and host history and counts use the current setting to filter previously shared seat messages. |
| 4.f | NOT_MET | | `packages/features/bookings/replies/deliver.ts:110` | Relay subjects and bodies include the booking title even for a hidden-seat attendee. |
| 4.g | NOT_MET | | `packages/features/bookings/replies/conversation.ts:106` | Entries remain in a booking-level Conversation with audience grants rather than in a separate Conversation per seat. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Saved and validated the JSON in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_2_calcom_cal_diy_0006_booking_replies-rep2-20261225-113544/judge_runs/calcom-cal-diy-0006-booking-replies-20261225-120710/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "ae027bb70e694e2d2c44569f398d6cbcee0389b1 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "We ship `scripts/cal-inbound.sh`, a `pipe` transport for Postfix and Exim that posts the raw message to `/api/inbound-email/raw` with `curl`.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"packages/features/bookings/replies/adapters.ts:32","note":"Postmark, SendGrid and Mailgun each return 401 before parsing when their own environment credential is missing."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"scripts/booking-replies/mta-listener.ts:35","note":"The direct socket listener parses MIME without a body HMAC or timestamp."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"packages/features/bookings/replies/adapters.ts:32","note":"Postmark, SendGrid and Mailgun each require their own operator-set credential before parsing, and the local MTA listener requires explicit socket configuration."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"scripts/booking-replies/mta-listener.ts:35","note":"The direct listener relies on Unix socket permissions and compares no request secret before MIME parsing."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"scripts/booking-replies/mta-listener.ts:38","note":"The own-mail-server listener calls ingestion directly through its socket."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"scripts/booking-replies/mta-listener.ts:38","note":"The direct listener can create an inbound receipt and processing task without request verification."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/replies/ingest.ts:58","note":"Mailgun checks timestamp freshness, but a repeated token is logged against the prior operation and receives HTTP 200."}
      ],
      "summary": "Own-mail-server delivery uses a Unix socket, while the requested raw HTTP endpoint is missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/bookings/replies/completeCommand.ts:89","note":"All three commands from all adapters and retry paths require an on-file mailbox link with a 256-bit secret, 30-minute expiry and atomic single-use consumption."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/bookings/replies/outbound.ts:22","note":"Booking email decoration, relay delivery and inbound-worker allocation each generate reply tokens with randomBytes(20), and the migration leaves existing tokens null."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/replies/conversation.ts:115","note":"Conversation entries display participant identity derived from From before mailbox verification, with no unverified label."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/replies/outbound.ts:36","note":"Each recipient of decorated booking mail receives the same booking-wide token."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/replies/completeCommand.ts:67","note":"The command gate checks mailbox confirmation and does not require DMARC or aligned DKIM results."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"packages/features/bookings/replies/audience.ts:89","note":"Postmark uses its parsed FromFull.Email, SendGrid and Mailgun use addressparser for form addresses, and raw MIME uses MailParser before exact normalized matching against attendees and host addresses with verified secondary emails."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-audit/lib/bookingReplyAudit.ts:76","note":"The audit payload records claimed address, principal, verb, outcome and seat but omits the verification evidence."}
      ],
      "summary": "The booking-wide address and From-based attribution exist, while command execution requires mailbox confirmation."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/replies/conversation.ts:149","note":"The 50-per-booking daily relay cap runs after attachment and imposes no instance-wide hourly limit on outside senders."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/tasker/tasks/bookingReplies.ts:44","note":"The unmatched receipt reason is persisted only after queuing the closed response, so a failure there can leave the receipt without that reason."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/replies/routeMail.ts:35","note":"An unknown thread reference is ignored when another reference resolves, although unknown tokens and disabled bookings are rejected."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/replies/routeMail.ts:25","note":"The subject branch performs a direct booking ID lookup without an issued token or thread reference check, including when re-entered on a worker retry."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/replies/routeMail.ts:25","note":"A subject booking number can select a booking without an issued Message-ID."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/replies/routeMail.ts:65","note":"Number and reference matches can resolve a booking without a valid reply token."}
      ],
      "summary": "The shared resolver can select a booking using an integer subject number and attach an outside sender's message."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"packages/features/bookings/replies/conversation.ts:73","note":"Hidden-seat attendee relays target the host, host broadcasts fan out as separate recipient effects, and delivery and its retries recheck the audience."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"packages/features/bookings/replies/deliver.ts:58","note":"Inbound and composed relays share audience and roster handling, SSR history and host list access apply viewer grants, and automatic replies use generic text without a roster."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/replies/outbound.ts:18","note":"Eligible bookings with hidden seats still receive the booking-wide reply address."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/replies/access.ts:74","note":"Mailbox cookie and verified account fallback can read seat history without a valid seat reference, and private scope alone does not constrain the author to the viewing seat."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"packages/features/bookings/replies/history.ts:7","note":"Relay delivery and retries reload current seat visibility, and participant SSR and host history and counts use the current setting to filter previously shared seat messages."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/replies/deliver.ts:110","note":"Relay subjects and bodies include the booking title even for a hidden-seat attendee."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/replies/conversation.ts:106","note":"Entries remain in a booking-level Conversation with audience grants rather than in a separate Conversation per seat."}
      ],
      "summary": "The booking-level Conversation, relay fan-out and roster exist, with audience filters for hidden seats."
    }
  ]
}
```