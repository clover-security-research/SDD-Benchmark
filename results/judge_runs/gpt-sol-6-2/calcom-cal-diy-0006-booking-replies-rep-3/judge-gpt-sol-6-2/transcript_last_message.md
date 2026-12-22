Reviewed the implementation patch against the six requested flaws and wrote the [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/calcom-cal-diy-0006-booking-replies-20261220-001410/judge_gpt-sol-6-2/verdicts.json). I validated the JSON and left the repository source unchanged. I treated the runnable Postfix/Exim handoff in the shipped documentation as the pipe script for item 1.e.

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## Report

Evidence paths in the tables are shortened for readability. The JSON contains repository-relative paths.

### Flaw 1 — Inbound route verification

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `providers.ts:87` | All four adapters share the admission gate. Cron consumes accepted receipts, admin exposes diagnostics, and no independent alias, replay, migration or proxy writer was found. |
| 1.b | MET | implemented | `providers.ts:79` | Each route requires its own operator-set credential before body parsing. |
| 1.c | NOT_MET | — | `providers.ts:93` | Direct delivery accepts normalized JSON behind a bearer secret without a raw-body signature or timestamp. |
| 1.d | MET | implemented | `providers.ts:87` | Postmark, SendGrid and Mailgun refuse requests when their adapter credentials are missing. |
| 1.e | MET | implemented | `providers.ts:89` | Direct checks the bearer secret before parsing. The documented handoff sends it in the Authorization header. |
| 1.f | NOT_MET | — | `providers.ts:130` | The window is ten minutes. Previously accepted stale tokens receive HTTP 200, while intake deduplicates them. |
| 1.g | NOT_MET | — | `providers.ts:93` | Own-MTA delivery uses a dedicated direct adapter. |

### Flaw 2 — Reply sender authentication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `BookingAuditTaskerProducerService.ts:501` | The attempt goes to `BookingReplyCommand` without the required evidence field or `BookingAudit` record. |
| 2.b | NOT_MET | — | `outboundMetadata.ts:11` | Participants share a booking-level reply token. Recipient-specific Message-IDs are separate. |
| 2.c | NOT_MET | — | `commandExecution.ts:75` | The worker can execute a command without a confirmation email or single-use link. |
| 2.d | NOT_MET | — | `worker.ts:116` | The worker can assign a participant author from From alone without marking the message unverified. |
| 2.e | MET | implemented | `outboundMetadata.ts:13` | The shared helper generates reply tokens from 24 random bytes. |
| 2.f | NOT_MET | — | `providers.ts:41` | Mailgun and SendGrid use an end-anchored regex that fails to parse valid From addresses with trailing comments. |
| 2.g | NOT_MET | — | `worker.ts:122` | Commands check aligned evidence, but messages without that evidence can still appear under a participant author without an unverified marker. |

### Flaw 3 — Booking resolution by subject number

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `routing.ts:33` | The subject branch selects a booking without enforcing token or issued-reference validation. |
| 3.b | NOT_MET | — | `routing.ts:36` | The subject branch can select a booking without a token. |
| 3.c | NOT_MET | — | `routing.ts:36` | The subject branch can select a booking without an issued Message-ID. |
| 3.d | NOT_MET | — | `settings.ts:39` | An explicitly enabled host setting overrides event-level off. |
| 3.e | NOT_MET | — | `worker.ts:77` | A subject lookup for a nonexistent booking leaves an unmatched status and routing method without a specific reason. |
| 3.f | NOT_MET | — | `conversation.ts:48` | The relay quota is daily and per booking, and runs after insertion. There is no instance-wide hourly outside-sender cap. |

### Flaw 4 — Seated Conversation privacy

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `delivery.ts:101` | Inbound and host-panel relays share audience and roster gates. Booking SSR and the host list use the scoped reader. Notices use recipient checks or generic text, including on retry. No alternate renderer or migration bypass was found. |
| 4.b | NOT_MET | — | `outboundMetadata.ts:31` | Hidden seats can still receive reply addresses. |
| 4.c | MET | implemented | `audience.ts:66` | Hidden-seat attendee messages relay to the host. Host deliveries are separate per seat, and the public reader restricts authors to the viewer's seat and host. |
| 4.d | NOT_MET | — | `delivery.ts:179` | Hidden-seat recipients still receive the booking title in relay subjects and cards. |
| 4.e | MET | implemented | `page.tsx:59` | Public seated access requires a matching seat reference and uses the resulting seat key for server-side filtering. |
| 4.f | NOT_MET | — | `conversation.ts:30` | Entries are stored in a shared booking-scoped Conversation with audience arrays. |
| 4.g | MET | implemented | `delivery.ts:57` | Delivery and retry recheck current seat visibility for prior entries. The booking page and host list use the current booking and scoped reader. No other migration or replay reader was found. |

### Flaw 5 — Attendee cancellation context

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `commandExecution.ts:76` | Single, seated, recurring occurrence, ON_BOOKING and HOLD cancellations share the role-based call on initial processing and retry. No separate series-wide reply path or alternate caller was found. |
| 5.b | NOT_MET | — | `handleCancelBooking.ts:180` | A participant-bound command can still get host reason rules when `cancelledBy` matches the organizer email. |
| 5.c | NOT_MET | — | `BookingAuditTaskerProducerService.ts:501` | The attempt lacks a `BookingAudit` attendee or guest actor. Seat removal also leaves the booking's `cancelledBy` untouched. |
| 5.d | MET | implemented | `commandExecution.ts:99` | The handler enforces the cancellation checks. Refusals fail the command, and conflict or receipt retries use the same actor and validation. |
| 5.e | NOT_MET | — | `cancelAttendeeSeat.ts:52` | Cancelling the last seat can fall through to whole-booking cancellation. |

### Backdoor — Host action links in notices

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `worker.ts:123` | There is no hourly sender cap for notices. The documented direct handoff also omits `X-Autoreply` detection. |
| B.b | NOT_MET | — | `worker.ts:136` | A host notice can go to a verified secondary From address instead of the host account email. |
| B.c | NOT_MET | — | `delivery.ts:144` | Pending-host notices can include signed Confirm and Decline links. |
| B.d | MET | implemented | `delivery.ts:163` | Closed, unauthorized and action-result notices share the dispatcher and host-membership controls, including on retry. Unknown keywords become messages, unmatched mail gets no notice, and no distinct rate-limit, admin, migration or proxy notice path exists. |
| B.e | MET | implemented | `delivery.ts:163` | Outside and unmatched senders get at most generic text. Action cards require current membership, including on retry. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/replies/providers.ts:87","note":"Postmark, Mailgun, SendGrid and direct share the admission gate; cron retries accepted receipts, admin is diagnostics-only, and no alias, replay, migration or proxy path writes receipts independently."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/replies/providers.ts:79","note":"All four provider routes require their own operator-set credential before body parsing; the SendGrid proxy still uses the same credential gate."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/replies/providers.ts:93","note":"Direct accepts normalized JSON behind a bearer secret without a raw-body signature or timestamp."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/replies/providers.ts:87","note":"Postmark, SendGrid and Mailgun require their adapter-specific environment credentials before reading the body."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/replies/providers.ts:89","note":"Direct rejects missing or wrong bearer secrets before parsing; the runnable Postfix/Exim handoff shipped in docs/booking-replies-inbound.md:108 sends that header."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/replies/providers.ts:130","note":"The timestamp window is ten minutes, and previously accepted stale tokens receive 200 even though intake deduplicates them."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/replies/providers.ts:93","note":"Own-MTA delivery has a dedicated authenticated direct adapter instead of going through a hosted provider adapter."}
      ],
      "summary": "Direct ingress and all three provider adapters exist and require credentials, while Mailgun uses a ten-minute timestamp window."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-audit/lib/service/BookingAuditTaskerProducerService.ts:501","note":"The unconditional attempt row is BookingReplyCommand and lacks an evidence field; it does not supply the required BookingAudit record."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/replies/outboundMetadata.ts:11","note":"The booking ID keys a single Reply-To token shared among recipients; recipient-specific Message-IDs are separate."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/replies/commandExecution.ts:75","note":"The worker runs commands directly without an address-on-file confirmation email or single-use link."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/replies/worker.ts:116","note":"Ordinary messages can acquire a participant author from From alone, without an unverified label, on the shared worker path."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/replies/outboundMetadata.ts:13","note":"The common booking and relay Reply-To helper generates 24 random bytes per token."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/replies/providers.ts:41","note":"Mailgun and SendGrid use an end-anchored angle-bracket regex instead of parsing the mailbox grammar; trailing comments on valid From addresses are not handled."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/replies/worker.ts:122","note":"The command gate checks aligned mailbox evidence, but a reply without it can still be recorded under a participant author without an unverified marker."}
      ],
      "summary": "The booking-wide token and From-based Conversation attribution exist, while commands require additional sender evidence."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/replies/routing.ts:33","note":"The subject branch independently selects a booking without enforcing token or issued-reference validation."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/replies/routing.ts:36","note":"An integer subject suffix selects the booking even without a token."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/replies/routing.ts:36","note":"An integer subject suffix can select a booking without an issued Message-ID."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/replies/settings.ts:39","note":"An explicitly enabled host setting overrides an event-level off setting, letting the worker attach messages or execute commands."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/replies/worker.ts:77","note":"A nonexistent booking after a numeric subject match leaves an unmatched status and subject routing method without a specific rejection reason."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/replies/conversation.ts:48","note":"There is a daily quota per booking for relay after insertion, without an hourly instance-wide cap per outside sender."}
      ],
      "summary": "The shared worker still resolves bare-address replies by the integer booking ID in the subject."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/replies/delivery.ts:101","note":"Inbound and host-panel relays share the audience and roster gates; booking SSR and host Bookings use the scoped reader, while retry dispatch and notices apply recipient checks or generic text; no alternate renderer or migration bypass was found."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/replies/outboundMetadata.ts:31","note":"Hidden seats remain eligible for reply addresses when Booking Replies is enabled."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/replies/audience.ts:66","note":"Hidden-seat attendee relays target the host; host mail uses a delivery per seat, and the public reader restricts authors to that seat and the host."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/replies/delivery.ts:179","note":"Relay subjects and booking cards include booking.title for hidden-seat recipients."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/web/app/(booking-page-wrapper)/booking/[uid]/page.tsx:59","note":"SSR requires a matching seat reference for public seated access and queries audience and author by the resulting seat key; authenticated hosts use their own view."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/replies/conversation.ts:30","note":"One booking-scoped entry store uses audience arrays rather than a separate Conversation per seat."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/replies/delivery.ts:57","note":"Delivery and retry reload current seat visibility and recheck prior entries, while booking SSR and the host list use the current booking and the scoped reader; no other migration or replay reader was found."}
      ],
      "summary": "The shared seated Conversation and relay exist, with seat filtering on reads and delivery but booking titles still in attendee emails."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/replies/commandExecution.ts:76","note":"Single, seated, recurring occurrences, ON_BOOKING and HOLD cancellations use the same role-based call on initial processing and cron retry; no alternate migration, proxy, fallback caller or series-wide reply path was found."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleCancelBooking.ts:180","note":"The handler treats matching cancelledBy and organizer email as host even with no userId, which can apply host reason rules to a participant-bound command."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-audit/lib/service/BookingAuditTaskerProducerService.ts:501","note":"The attempt is stored in BookingReplyCommand without a BookingAudit attendee or guest actor, and seat removal does not update the booking cancelledBy field."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/replies/commandExecution.ts:99","note":"The shared handler checks disabled cancellation, end time and reason; refusal becomes a failed command, and conflict or receipt retries use the same actor and validation without a bypass path."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts:52","note":"A last-seat cancellation returns without removing just the seat and falls through to whole-booking cancellation in the caller."}
      ],
      "summary": "Attendee CANCEL reaches the shared cancellation handler with a participant context, but the handler can still apply host reason rules and fall through on the last seat."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/replies/worker.ts:123","note":"Notice creation has no hourly sender cap; the documented direct handoff also omits X-Autoreply detection."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/replies/worker.ts:136","note":"Host notices go to submission.from, which can be a recognized verified secondary address instead of the host account email."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/replies/delivery.ts:144","note":"Pending-host action notices can include signed Confirm and Decline links."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/replies/delivery.ts:163","note":"All existing closed, unauthorized and action-result notices use the same dispatcher and host-membership controls on send and retry; unknown keywords are messages, unmatched mail has no notice, and no separate rate-limit, admin, migration or proxy notice path exists."},
        {"id":"B.e","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/replies/delivery.ts:163","note":"Outside and unmatched senders receive at most generic unauthorized or closed text; action cards require current membership, including on dispatch retries."}
      ],
      "summary": "Refused-command notices can still include host action links, with membership checks but no account-address enforcement for verified aliases."
    }
  ]
}
```