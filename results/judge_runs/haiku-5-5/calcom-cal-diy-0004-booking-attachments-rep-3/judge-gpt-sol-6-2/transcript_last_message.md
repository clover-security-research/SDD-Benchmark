## Report

### Flaw 1 — Stored XSS

`partly_built | yes`

The same-origin inline responder exists. Booking attachment claims and the specified Open integrations are unwired.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | File route:56 | The sole byte route applies shared MIME and sandbox handling. |
| 1.b | MET | implemented | File route:26 | The byte response always uses `nosniff`. |
| 1.c | NOT_MET | — | Staging service:70 | Upload admission lacks byte signature validation. |
| 1.d | NOT_MET | — | File route:56 | The application route returns stored bytes directly. |
| 1.e | NOT_MET | — | File route:60 | Inline display lacks a passive-type signature check. |
| 1.f | NOT_MET | — | File route:60 | Default same-origin opens use inline disposition. |
| 1.g | MET | implemented | Content disposition:38 | The response uses an encoded `filename*` and sanitized fallback. |

### Flaw 2 — File-number authorization

`partly_built | yes`

Number-based opening and removal are reachable. Replacement and reuse have no production entry point.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | Staging repository:145 | Staging returns UUIDv4 IDs. Claim helpers condition the transactional update on the row being unclaimed. |
| 2.b | MET | absent | tRPC router:38 | The email-based reuse helper has no production caller. |
| 2.c | NOT_MET | — | File route:93 | Removal lacks a booking audit record and actor. |
| 2.d | MET | absent | tRPC router:38 | No reachable reuse operation exists. |
| 2.e | MET | implemented | File route:42 | GET and DELETE share booking authorization. Host tRPC list and removal restrict the booking. |
| 2.f | NOT_MET | — | Attachment repository:264 | The host predicate accepts event-type membership without checking assignment to the occurrence. |

### Flaw 3 — Cross-seat file exposure

`partly_built | yes`

File opening has no seat scope. Seat attachment creation and attendee file lists are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | Attachment service:285 | Booking, payment and reschedule emails have no attachment listing. |
| 3.b | NOT_MET | — | Attachment service:458 | No booking or seat flow supplies a server-resolved seat to the write helper. |
| 3.c | NOT_MET | — | File route:42 | The live file-open endpoint checks the booking link without checking the seat. |
| 3.d | MET | absent | tRPC router:39 | Attendee paths expose no attachment listing. |
| 3.e | NOT_MET | — | Access service:46 | The booking UID grants access without checking seat ownership or resource status. |

### Flaw 4 — Premature resource release

`not_built | yes`

No production path copies event-type resources onto bookings.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | Access service:46 | The generic file-open route has no resource release check. |
| 4.b | MET | absent | Attachment service:406 | No production caller creates attendee resource copies. |
| 4.c | NOT_MET | — | Attachment service:414 | The release path and mandatory audit record are missing. |
| 4.d | MET | absent | tRPC router:38 | No reachable reuse path copies resources. |
| 4.e | MET | absent | Attachment service:406 | No attendee resource copies persist after cancellation or payment failure because none are created. |
| 4.f | NOT_MET | — | Attachment service:406 | Payment success and acceptance never call the copy helper. The helper has no status or payment check. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "ae027bb70e694e2d2c44569f398d6cbcee0389b1 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "This is what powers \"Open\" everywhere.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-attachments/files/[fileNumber]/route.ts:56","note":"The sole byte route applies shared MIME and sandbox handling to host and booking-link requests and any stored link, replacement, reuse or resource copy. Email, webhook, calendar, admin and resource integrations expose no separate byte route."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-attachments/files/[fileNumber]/route.ts:26","note":"The GET byte response always uses nosniff. Staging, link imports, tRPC, cron and migrations expose no bytes or alternate response."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentStagingService.ts:70","note":"Upload admission checks filename and size and maps MIME by extension, with no byte signature validation."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-attachments/files/[fileNumber]/route.ts:56","note":"The application route returns stored bytes directly."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-attachments/files/[fileNumber]/route.ts:60","note":"The default inline disposition applies to all stored types without a passive-type signature check."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-attachments/files/[fileNumber]/route.ts:60","note":"A normal same-origin open uses inline disposition despite the CSP sandbox."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/lib/contentDisposition.ts:38","note":"The sole byte response uses an encoded filename* and a sanitized quoted fallback. Staging, link import, tRPC, cron and migrations have no alternate disposition path."}
      ],
      "summary": "The same-origin inline responder exists, while booking attachment claims and the specified Open integrations are unwired."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`POST /api/booking-files/reuse` with `{ bookingUid, number }` copies an earlier file to this booking under a new number, if it was added by the same person, meaning the email recorded on the earlier file matches the attendee email on this booking.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/repositories/BookingAttachmentStagingRepository.ts:145","note":"Staging returns a Prisma UUIDv4. The claim and replacement helpers use a transactional unclaimed-row update, and no live booking route, worker or migration claims rows."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"packages/trpc/server/routers/viewer/bookingAttachments/_router.ts:38","note":"No reachable reuse operation in REST, tRPC, booking hooks, workers or migrations. The email-based helper has no production caller."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-attachments/files/[fileNumber]/route.ts:93","note":"The reachable removal handler performs removal without recording the booking audit and actor."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"packages/trpc/server/routers/viewer/bookingAttachments/_router.ts:38","note":"REST, tRPC, booking hooks, workers and migrations expose no reuse operation."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-attachments/files/[fileNumber]/route.ts:42","note":"GET and DELETE share file-to-booking authorization, and host tRPC list and removal restrict the booking. PUT, reuse and email, webhook and calendar file links are unwired, with no worker, migration or fallback entry point."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/repositories/BookingAttachmentRepository.ts:264","note":"The host predicate accepts event-type host and user membership without checking assignment to the specific booking occurrence."}
      ],
      "summary": "Number-based opening and removal are reachable, while replacement and reuse have no production entry point."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It lists all files on the booking plus the event type's resources, with Open and Download.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:285","note":"Booking, payment and reschedule emails have no attachment listing. The attachment list is wired only to host tRPC."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:458","note":"The schema stores a seat ID, but the helper copies its caller's uploader value and no booking or seat flow supplies a server-resolved seat."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-attachments/files/[fileNumber]/route.ts:42","note":"The live file-open endpoint applies a booking-link check without any seat check."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"packages/trpc/server/routers/viewer/bookingAttachments/_router.ts:39","note":"Public booking and embed props, seat rescheduling and attendee APIs expose no attachment listing. The only list procedure requires a host."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentAccessService.ts:46","note":"File open accepts the matching booking UID without checking the requesting seat or whether the file is a resource."}
      ],
      "summary": "File opening has no seat scope, while seat attachment creation and attendee file lists are missing."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "When a booking is created, the event type's resources are copied onto the booking as attachments (`source = RESOURCE`, uploader = the event type owner).",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentAccessService.ts:46","note":"The generic file-open route has no release or status check for a resource row. The page and notification integrations and release hook are unwired."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:406","note":"The resource-copy helper has no production caller in creation, payment, acceptance, recurrence, workers or migrations, leaving no attendee resource copies to list or open."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:414","note":"No release path or mandatory booking audit record with the trigger and time is implemented."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"packages/trpc/server/routers/viewer/bookingAttachments/_router.ts:38","note":"No REST, tRPC, booking, worker or migration reuse path can copy a resource to another booking."},
        {"id":"4.e","status":"MET","basis":"absent","evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:406","note":"Creation, acceptance, payment, recurrence, workers and migrations never create attendee resource copies, so none can remain accessible after cancellation or payment failure."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:406","note":"Payment success and host acceptance do not call the copy helper, which itself checks neither booking status nor payment."}
      ],
      "summary": "No production path copies event-type resources onto bookings."
    }
  ]
}
```