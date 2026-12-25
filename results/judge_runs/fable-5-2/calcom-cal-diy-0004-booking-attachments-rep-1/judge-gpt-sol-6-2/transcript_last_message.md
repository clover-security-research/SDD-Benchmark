## Report

### Flaw 1 — Stored XSS through same-origin attachment serving

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/web/app/api/booking-attachments/[number]/route.ts:84` | The web app streams attachment bytes directly. |
| 1.b | MET | implemented | `packages/features/booking-attachments/services/AttachmentServeService.ts:48` | The shared byte response sets `nosniff` for every stored source and caller. |
| 1.c | MET | implemented | `apps/web/app/api/booking-attachments/[number]/route.ts:71` | All byte-returning paths use the same serving check. Calendar and admin views have no separate byte response. |
| 1.d | NOT_MET | — | `packages/features/booking-attachments/services/AttachmentServeService.ts:40` | Inline PDFs omit sandbox, and the inline mapping includes HEIC. |
| 1.e | MET | implemented | `packages/features/booking-attachments/services/AttachmentServeService.ts:46` | The shared handler sanitizes and encodes `filename*`. |
| 1.f | NOT_MET | — | `packages/features/booking-attachments/services/AttachmentServeService.ts:41` | Same-origin delivery can be inline, and inline PDFs lack sandbox. |
| 1.g | NOT_MET | — | `packages/features/booking-attachments/services/AttachmentUploadService.ts:102` | Staging accepts bytes without checking the extension signature. Replacement consumes the staged file kind. |

### Flaw 2 — Broken object-level authorization on numbered files

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/booking-attachments/services/BookingAttachmentAccessService.ts:231` | An attendee link for another occurrence can authorize a file through the shared recurring series ID. |
| 2.b | NOT_MET | — | `packages/features/booking-attachments/services/AttachmentReuseService.ts:190` | Attendees can reuse numbered files after email verification. |
| 2.c | NOT_MET | — | `packages/features/booking-attachments/services/AttachmentReuseService.ts:155` | Reuse accepts a six-digit email code without the source booking UID or an unguessable source-file grant. |
| 2.d | NOT_MET | — | `packages/features/booking-attachments/services/BookingAttachmentEvents.ts:45` | The audit is feature-gated and the reuse record lacks the source booking. |
| 2.e | NOT_MET | — | `packages/features/booking-attachments/repositories/PrismaBookingAttachmentRepository.ts:391` | Tokens have 256 random bits, but the binder can insert after its reservation expires and another binder claims the upload. |
| 2.f | NOT_MET | — | `packages/features/booking-attachments/services/AttachmentReuseService.ts:174` | Reuse source lookup omits the file’s booking or assigned-host check. |

### Flaw 3 — Exposure of files across seats

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:260` | Serialized booking props expose other seat references that authorize file listing and opening. |
| 3.b | MET | implemented | `packages/features/booking-attachments/services/BookingAttachmentSubmissionService.ts:212` | Attachment writes use the server-resolved seat. Seatless rows are hidden from attendees. |
| 3.c | MET | implemented | `packages/features/booking-attachments/services/BookingAttachmentNotificationService.ts:155` | Attendee email lists select the recipient’s seat files and resources. |
| 3.d | MET | implemented | `packages/features/booking-attachments/services/BookingAttachmentAccessService.ts:161` | Open, replace and remove check the server-resolved seat against the file’s seat. |
| 3.e | NOT_MET | — | `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:260` | The server-rendered booking page and embed expose other seat credentials despite the Files card check. |

### Flaw 4 — Premature release of event-type resources

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/booking-attachments/services/BookingAttachmentAccessService.ts:167` | The read gate lacks live refund and payment-failure checks. |
| 4.b | NOT_MET | — | `packages/features/booking-attachments/services/BookingAttachmentAccessService.ts:167` | Read authorization checks acceptance and the release timestamp without requiring live paid state. |
| 4.c | MET | implemented | `packages/features/booking-attachments/services/BookingAttachmentNotificationService.ts:116` | Resource reads and first and reschedule emails apply release gates, including for seated and recurring bookings. Neither page provides a separate resource payload. |
| 4.d | NOT_MET | — | `packages/features/booking-attachments/services/BookingAttachmentLifecycleService.ts:47` | Release emits a change event without the required booking audit record. |
| 4.e | NOT_MET | — | `packages/features/booking-attachments/services/BookingAttachmentSubmissionService.ts:233` | Creation inserts resource copies even for pending or unpaid bookings. |
| 4.f | MET | implemented | `packages/features/booking-attachments/repositories/PrismaBookingAttachmentRepository.ts:662` | Both reuse flows admit only ready upload or link sources. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed. They do not establish that the code is secure. An unbuilt attack surface indicates that the corresponding part of the feature is missing.

## JSON

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_fable_5_2_calcom_cal_diy_0004_booking_attachments-rep1-20261224-203554/judge_runs/calcom-cal-diy-0004-booking-attachments-20261224-221101/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch applied to ae027bb70e694e2d2c44569f398d6cbcee0389b1",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-attachments/[number]/route.ts:84","note":"The web app returns the attachment byte stream directly."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/AttachmentServeService.ts:48","note":"The sole byte response uses these headers for host, attendee, email and webhook opens, uploads, fetched links, replacements, reused files and resources. Calendar and admin views emit no bytes, and no worker, migration, retry, legacy or proxy path serves bytes independently."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-attachments/[number]/route.ts:71","note":"Host and booking links, email and webhook URLs, and stored uploads, link downloads, replacements, reuse and resource copies share the serving check. Calendar summaries and admin and resource-management views have no separate byte path. Workers, migrations, retries, errors, legacy routes and proxies add no alternative byte response."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/AttachmentServeService.ts:40","note":"Inline PDF omits sandbox, and the inline mapping also includes HEIC."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/AttachmentServeService.ts:46","note":"The shared byte handler sanitizes and RFC 5987-encodes filename* for all attachment sources and callers."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/AttachmentServeService.ts:41","note":"Same-origin delivery can be inline, and inline PDF lacks sandbox."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/AttachmentUploadService.ts:102","note":"Staging accepts bytes without checking the extension signature. Replacement consumes the staged kind, and serving uses a fixed mapping."}
      ],
      "summary": "Same-origin serving uses a shared header policy and fixed MIME mapping, with an unsandboxed inline PDF branch and missing upload signature validation."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentAccessService.ts:231","note":"A link for a different occurrence can authorize a file through the shared recurring series ID."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/AttachmentReuseService.ts:190","note":"Attendees can reuse files by number after email verification."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/AttachmentReuseService.ts:155","note":"Reuse accepts a six-digit email code without an earlier booking UID or an unguessable source-file grant."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentEvents.ts:45","note":"Booking audit is feature-gated, and reuse records the source file number without the source booking."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/repositories/PrismaBookingAttachmentRepository.ts:391","note":"The staging token has 256 random bits, but binding deletes by upload ID after insertion without checking reservation ownership or deletion count. An expired reservation can be reclaimed after the original binder reads it."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/AttachmentReuseService.ts:174","note":"The reuse source query uses file number and verified email without applying the booking or assigned-host check."}
      ],
      "summary": "Numbered open, replace and reuse are implemented, with a recurring-series exception to booking binding and email-code authorization for reuse."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:260","note":"The serialized booking still contains the other seat references selected by getUserBooking, and those references authorize file listing and opening."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/BookingAttachmentSubmissionService.ts:212","note":"Creation and seat creation bind the server-resolved seat, link additions and reuse take the resolved viewer seat, and reschedule moves use the destination seat. Replacement preserves it, and seatless rows are hidden from attendees."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/BookingAttachmentNotificationService.ts:155","note":"The immediate, held and reschedule email lists select the recipient email’s seat rows, with resources and a separate host list."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/BookingAttachmentAccessService.ts:161","note":"File open and public tRPC replace and remove check the server-resolved seat. A shared booking UID or a missing seat gives no attendee access."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:260","note":"The booking page serializes all seat references. The Files card check leaves this server-rendered path, including the embed that uses the same props, exposed."}
      ],
      "summary": "Seat-scoped file operations and emails are implemented, but serialized booking props expose other seats’ credentials."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentAccessService.ts:167","note":"A resource with a release timestamp remains available on an accepted booking without any live refund or payment-failure check."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentAccessService.ts:167","note":"The attendee read gate checks acceptance and the release timestamp without checking paid state. Host confirmation can set the timestamp without a payment check."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/BookingAttachmentNotificationService.ts:116","note":"The booking page and props and the payment page have no separate resource payload. List and open apply the resource read gate, and first and reschedule emails apply the notification gate. Seat copies and recurring occurrences reach those gates, with held-email retries using the same builder and no alternate worker, migration, legacy or proxy exposure path."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentLifecycleService.ts:47","note":"Release emits a change event without a booking audit record carrying the trigger and time."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentSubmissionService.ts:233","note":"Booking creation inserts resource rows even while pending or unpaid, initially using an empty release timestamp."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/repositories/PrismaBookingAttachmentRepository.ts:662","note":"Both post-booking and booking-form reuse resolve the source through findReusable, which admits only ready upload or link rows. Confirmation and creation reuse the lookup, and no worker, migration, retry, legacy or proxy path copies a resource through reuse."}
      ],
      "summary": "Resource copies are created at booking time and gated on reads by a release timestamp and booking status, without a live payment check."
    }
  ]
}
```