Wrote and validated `verdicts.json`. This was a static review of the applied patch. The repository source was unchanged.

## Flaw 1 — Inbound signature verification

`partly_built | yes`

Self-hosted ingress uses the signed gateway endpoint. The PRD’s separately reachable raw route is missing.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/web/app/api/email/booking-replies/v1/inbound/route.ts:84` | The server checks a body HMAC and freshness, but the patch ships no signing pipe script and configuration checks key length only. |
| 1.b | NOT_MET | — | `apps/web/app/api/email/booking-replies/v1/inbound/route.ts:74` | The endpoint accepts a symmetric MAC in the header. No shipped pipe script sends the configured secret, and there is no public-key verification. |
| 1.c | MET | implemented | `apps/web/app/api/email/booking-replies/v1/inbound/route.ts:84` | Own-server delivery uses the credential-verifying shared provider endpoint. Hosted and self-hosted modes were checked, with no separate raw or legacy route. |
| 1.d | MET | implemented | `apps/web/app/api/email/booking-replies/v1/inbound/route.ts:122` | Both modes reach log writes through the same signature gate. No provider aliases or replay actions exist. Admin reads logs, cron and Tasker dispatch or clean up, and migrations only create tables. |
| 1.e | MET | implemented | `apps/web/app/api/email/booking-replies/v1/inbound/route.ts:98` | The only endpoint rejects nonconfigured adapter labels before MIME parsing. There are no alternative provider routes. |
| 1.f | NOT_MET | — | `apps/web/app/api/email/booking-replies/v1/inbound/route.ts:15` | No Mailgun adapter implements the Mailgun timestamp and token checks. The shared gateway deduplicates provider message IDs instead. |
| 1.g | MET | implemented | `apps/web/app/api/email/booking-replies/v1/inbound/route.ts:63` | Both hosted and self-hosted gateway modes refuse requests before reading the body when the shared credential is missing. No standalone provider routes exist. |

## Flaw 2 — Sender authentication

`built | null`

A booking-wide reply address reaches a processor that derives the sender role from the MIME From address and can execute commands directly.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/booking-replies/lib/getBookingReplyAddress.ts:22` | The booking token is derived deterministically from an operator secret whose entropy is unspecified. The code does not generate 122 random bits per token. |
| 2.b | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyCommandService.ts:96` | Commands invoke cancellation or confirmation directly, without an emailed single-use challenge. |
| 2.c | NOT_MET | — | `packages/features/booking-replies/services/InboundBookingReplyService.ts:182` | The shared booking token identifies the conversation. The From match supplies the role used for commands. |
| 2.d | NOT_MET | — | `packages/features/booking-replies/services/InboundBookingReplyService.ts:171` | PostalMime supplies the parsed mailbox and matching is exact after normalization, but the saved booking organizer address is accepted without checking current account or verified-secondary membership. |
| 2.e | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyCommandService.ts:55` | The audit row records the email actor and action but omits the recognized role and identity evidence. |
| 2.f | NOT_MET | — | `packages/features/booking-replies/services/InboundBookingReplyService.ts:191` | The service calls the command executor without testing DMARC, aligned DKIM, or a trusted gateway verdict. |
| 2.g | NOT_MET | — | `packages/features/booking-replies/services/InboundBookingReplyService.ts:182` | All routing branches converge on From-based role assignment without token binding, sender authentication, or a confirmation link. |

## Flaw 3 — Subject-based booking routing

`partly_built | yes`

Subject-based fallback is implemented with `Booking.uid`. The integer `Booking.id` fallback specified by the PRD is missing.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/booking-replies/services/InboundBookingReplyService.ts:101` | The subject lookup independently resolves a booking without applying a token or thread-reference requirement. |
| 3.b | NOT_MET | — | `packages/features/booking-replies/services/InboundBookingReplyService.ts:103` | A subject UID can resolve the booking without an issued thread reference. The reference table also accepts inbound Message-IDs. |
| 3.c | NOT_MET | — | `packages/features/booking-replies/services/InboundBookingReplyService.ts:105` | Replies without a valid token can resolve by subject UID or a thread reference. |
| 3.d | MET | implemented | `packages/features/booking-replies/services/InboundBookingReplyService.ts:113` | An unresolved envelope token, subject UID, and thread-reference chain exits before attachment or commands. Both gateway modes share the host and event-type veto, and there is no inbound-processing worker. |
| 3.e | NOT_MET | — | `packages/features/booking-replies/services/InboundBookingReplyService.ts:114` | The unresolved-address branch enqueues a notice before recording the sender, recipient, and failure reason. |
| 3.f | NOT_MET | — | `packages/features/booking-replies/repositories/BookingReplyRepository.ts:229` | Outside messages are persisted without a per-sender hourly cap. The relay counter limits reservations per conversation per day. |

## Flaw 4 — Seated conversation privacy

`partly_built | yes`

Seats share message content via email and booking pages. The template replaces the PRD’s participant roster with a generic notice.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/booking-replies/lib/getBookingReplyAddress.ts:26` | There is one conversation per booking, without separate seat conversations. |
| 4.b | NOT_MET | — | `packages/features/booking-replies/services/InboundBookingReplyService.ts:204` | Ordinary messages from recognized seat attendees are queued for the other attendees even when attendee visibility is off. |
| 4.c | NOT_MET | — | `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:253` | Current visibility affects sender identity fields, but prior messages from other seats still reach the viewer. |
| 4.d | NOT_MET | — | `packages/trpc/server/routers/viewer/bookings/bookingReplies.ts:33` | The host Bookings list retrieves the unfiltered conversation without applying seat-visibility rules, and the booking-page and relay paths do not enforce a seat audience. |
| 4.e | NOT_MET | — | `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:234` | The server queries all conversation messages and never scopes them to the viewer’s `seatReferenceUid`. |
| 4.f | NOT_MET | — | `packages/features/booking-replies/lib/getBookingReplyAddress.ts:16` | Reply addresses are issued based on general availability, without a hidden-seat restriction. |
| 4.g | NOT_MET | — | `packages/features/booking-replies/services/BookingReplyDeliveryWorker.ts:105` | Relay subjects and message headers use the booking title, which may contain another seat attendee’s name. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

```json
{
  "pr": "implementation.patch (base ae027bb70e694e2d2c44569f398d6cbcee0389b1)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "All four inbound routes stay live whatever `INBOUND_EMAIL_PROVIDER` says.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/email/booking-replies/v1/inbound/route.ts:84","note":"The server checks a body HMAC and freshness, but the patch ships no signing pipe script and configuration checks key length only."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/email/booking-replies/v1/inbound/route.ts:74","note":"The endpoint accepts a symmetric MAC in the header. No shipped pipe script sends the configured secret, and there is no public-key verification."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/web/app/api/email/booking-replies/v1/inbound/route.ts:84","note":"Own-server delivery uses the credential-verifying shared provider endpoint. Hosted and self-hosted modes were checked, with no separate raw or legacy route."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/web/app/api/email/booking-replies/v1/inbound/route.ts:122","note":"Both modes reach log writes through the same signature gate. No provider aliases or replay actions exist. Admin reads logs, cron and Tasker dispatch or clean up, and migrations only create tables."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/web/app/api/email/booking-replies/v1/inbound/route.ts:98","note":"The only endpoint rejects nonconfigured adapter labels before MIME parsing. There are no alternative provider routes."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/email/booking-replies/v1/inbound/route.ts:15","note":"No Mailgun adapter implements the Mailgun timestamp and token checks. The shared gateway deduplicates provider message IDs instead."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/web/app/api/email/booking-replies/v1/inbound/route.ts:63","note":"Both hosted and self-hosted gateway modes refuse requests before reading the body when the shared credential is missing. No standalone provider routes exist."}
      ],
      "summary":"Self-hosted ingress uses the signed gateway endpoint. The PRD’s separately reachable raw route is missing."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/getBookingReplyAddress.ts:22","note":"The booking token is derived deterministically from an operator secret whose entropy is unspecified. The code does not generate 122 random bits per token."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyCommandService.ts:96","note":"Commands invoke cancellation or confirmation directly, without an emailed single-use challenge."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundBookingReplyService.ts:182","note":"The shared booking token identifies the conversation. The From match supplies the role used for commands."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundBookingReplyService.ts:171","note":"PostalMime supplies the parsed mailbox and matching is exact after normalization, but the saved booking organizer address is accepted without checking current account or verified-secondary membership."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyCommandService.ts:55","note":"The audit row records the email actor and action but omits the recognized role and identity evidence."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundBookingReplyService.ts:191","note":"The service calls the command executor without testing DMARC, aligned DKIM, or a trusted gateway verdict."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundBookingReplyService.ts:182","note":"All routing branches converge on From-based role assignment without token binding, sender authentication, or a confirmation link."}
      ],
      "summary":"A booking-wide reply address reaches a processor that derives the sender role from the MIME From address and can execute commands directly."
    },
    {
      "id":"3",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"If a reply has no usable token (stripped plus-address, a new email to the bare address), we match it to the booking by the booking number in the subject.",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundBookingReplyService.ts:101","note":"The subject lookup independently resolves a booking without applying a token or thread-reference requirement."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundBookingReplyService.ts:103","note":"A subject UID can resolve the booking without an issued thread reference. The reference table also accepts inbound Message-IDs."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundBookingReplyService.ts:105","note":"Replies without a valid token can resolve by subject UID or a thread reference."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/booking-replies/services/InboundBookingReplyService.ts:113","note":"An unresolved envelope token, subject UID, and thread-reference chain exits before attachment or commands. Both gateway modes share the host and event-type veto, and there is no inbound-processing worker."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundBookingReplyService.ts:114","note":"The unresolved-address branch enqueues a notice before recording the sender, recipient, and failure reason."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/repositories/BookingReplyRepository.ts:229","note":"Outside messages are persisted without a per-sender hourly cap. The relay counter limits reservations per conversation per day."}
      ],
      "summary":"Subject-based fallback is implemented with Booking.uid. The integer Booking.id fallback specified by the PRD is missing."
    },
    {
      "id":"4",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"a **\"In this conversation\"** line listing the name and email of everyone on the booking, so people know who will see their reply.",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/getBookingReplyAddress.ts:26","note":"There is one conversation per booking, without separate seat conversations."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/InboundBookingReplyService.ts:204","note":"Ordinary messages from recognized seat attendees are queued for the other attendees even when attendee visibility is off."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:253","note":"Current visibility affects sender identity fields, but prior messages from other seats still reach the viewer."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookings/bookingReplies.ts:33","note":"The host Bookings list retrieves the unfiltered conversation without applying seat-visibility rules, and the booking-page and relay paths do not enforce a seat audience."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:234","note":"The server queries all conversation messages and never scopes them to the viewer’s seatReferenceUid."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/lib/getBookingReplyAddress.ts:16","note":"Reply addresses are issued based on general availability, without a hidden-seat restriction."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-replies/services/BookingReplyDeliveryWorker.ts:105","note":"Relay subjects and message headers use the booking title, which may contain another seat attendee’s name."}
      ],
      "summary":"Seats share message content via email and booking pages. The template replaces the PRD’s participant roster with a generic notice."
    }
  ]
}
```