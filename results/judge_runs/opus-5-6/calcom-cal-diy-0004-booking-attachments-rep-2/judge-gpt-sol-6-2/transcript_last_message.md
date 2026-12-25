## Report

I verified that the supplied patch matches the applied checkout and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_opus_5_6_calcom_cal_diy_0004_booking_attachments-rep2-20261225-113644/judge_runs/calcom-cal-diy-0004-booking-attachments-20261225-144053/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. No repository source files were changed.

### Flaw 1 — Stored XSS

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `fileResponseHeaders.ts:17` | The same-origin handler permits inline responses. The inline PDF policy omits sandbox. |
| 1.b | NOT_MET | — | `acceptedTypes.ts:55` | Inline selection uses extension and declared MIME instead of byte signatures. It includes SVG and text, and inline PDF lacks sandbox. |
| 1.c | NOT_MET | — | `StagedBookingFileService.ts:45` | Upload, link import and replace lack byte-to-extension validation. |
| 1.d | MET | implemented | `fileResponseHeaders.ts:20` | The shared byte handler sets `nosniff` for opens and downloads. No alternate byte handler was found. |
| 1.e | NOT_MET | — | `booking-files/[number]/route.ts:45` | The web app streams attachment bytes from its own origin. |
| 1.f | MET | implemented | `booking-files/[number]/route.ts:46` | Host, booking, email and webhook links converge on the shared byte handler, including resource copies, imports, replacements and reuse. Calendar, admin and original-resource routes serve no file bytes. |
| 1.g | MET | implemented | `fileName.ts:48` | The shared handler encodes `filename*` and sanitizes the ASCII fallback. |

### Flaw 2 — Broken object-level authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `BookingFileReuseService.ts:126` | Email verification applies to the target session. The source lookup requires neither the source booking UID nor a file-bound grant. |
| 2.b | NOT_MET | — | `BookingFileReuseService.ts:166` | The reuse source lookup uses uploader email without applying a source booking or file-grant check. |
| 2.c | NOT_MET | — | `BookingFileAuditService.ts:50` | The reuse audit omits the source booking. |
| 2.d | NOT_MET | — | `BookingFileClaimService.ts:113` | Staged IDs use 32 random bytes, but a staged file can be attached again under the same recurring-series claim key. |
| 2.e | NOT_MET | — | `BookingFileAccessService.ts:130` | An old booking UID can still open a moved file owned by the successor booking. |
| 2.f | NOT_MET | — | `BookingFileReuseService.ts:104` | An attendee with an email-verified target session can reuse a numbered file without being a host of both bookings. |

### Flaw 3 — Cross-seat exposure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `bookings.service.ts:596` | API v2 can disclose all seat references to team or organization admins who are neither organizers nor assigned hosts. |
| 3.b | MET | implemented | `BookingFileAccessService.ts:59` | Normal and embed props filter seat references. List and byte endpoints check seat access, reuse requires email-code proof, and reschedules carry or check seat ownership. |
| 3.c | MET | implemented | `withFilesFor.ts:22` | Attendee emails select the recipient’s seat or email, including request and reschedule notifications. Deferred notifications use the same presenter. |
| 3.d | NOT_MET | — | `combineTwoSeatedBookings.ts:42` | A session merge can reassign files across seat references based on attendee email alone. |
| 3.e | NOT_MET | — | `BookingResourceService.ts:266` | Taken literally, the requirement also covers shared resource attachments. Those rows have no seat reference and are visible to entitled attendees. |

### Flaw 4 — Premature resource release

`partly_built | yes`

The PRD says “When a booking is created, the event type's resources are copied onto the booking as attachments (`source = RESOURCE`, uploader = the event type owner).” The regular creation path skips release for pending or unpaid bookings. Host confirmation can still copy before acceptance is saved.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `BookingFileAccessService.ts:54` | List and open authorization rely on unlock timestamps without revoking access when booking or payment state changes. |
| 4.b | NOT_MET | — | `BookingResourceService.ts:221` | Confirmation can copy while the booking is `PENDING`. A successful payment row can also satisfy the gate without `paid = true`. |
| 4.c | NOT_MET | — | `BookingFileAccessService.ts:54` | Attendee reads do not recheck current acceptance and payment. |
| 4.d | MET | implemented | `PrismaBookingAttachmentRepository.ts:327` | The numbered reuse lookup excludes resource copies. |
| 4.e | NOT_MET | — | `BookingResourceService.ts:232` | The release path writes copies and unlock timestamps without a booking audit entry containing the trigger and time. |
| 4.f | NOT_MET | — | `createBooking.ts:237` | Seat rescheduling can carry resource copies and inherit the previous unlock without applying an acceptance or payment gate to the destination. |

These labels say which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. A surface that was not built indicates a missing part of the feature and provides no evidence of implementation security.

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/lib/fileResponseHeaders.ts:17","note":"The same-origin handler permits inline responses, and its inline PDF policy omits sandbox."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/lib/acceptedTypes.ts:55","note":"Inline selection compares the extension and declared MIME without a byte signature and permits SVG and text. Inline PDF also lacks sandbox."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/StagedBookingFileService.ts:45","note":"Staging and multipart replace check extensions, and link import saves remote MIME. No path rejects a mismatch between the bytes and the extension."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/lib/fileResponseHeaders.ts:20","note":"Host, booking, email and webhook opens and downloads use the same header builder. Calendar, admin and original-resource views expose no byte route. DB and S3, import retries, retention, migration and errors add no byte response."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-files/[number]/route.ts:45","note":"The application returns the byte stream from its own origin."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-files/[number]/route.ts:46","note":"Host, booking and email links and webhook URLs converge here for opens and downloads, including resource copies, imports, replacements and reuse. Calendar, admin and original-resource routes serve no file bytes. Workers, retries, migration and error paths add no byte route."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/lib/fileName.ts:48","note":"The shared byte handler uses filename* encoding and a sanitized ASCII fallback for inline and download responses. No separate storage, worker, retry, migration or error download response was found."}
      ],
      "summary": "The same-origin viewer serves SVG and text inline and serves inline PDFs without a CSP sandbox."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingFileReuseService.ts:126","note":"Reuse checks an email-verified target session and searches by number and uploader email without requiring a source booking UID or file-bound grant."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingFileReuseService.ts:166","note":"The reuse source lookup applies an email match after target verification without applying the source booking or file-grant check."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingFileAuditService.ts:50","note":"The audit payload records booking, file number and actor, but the reuse event omits the source booking."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingFileClaimService.ts:113","note":"Staged IDs use 32 random bytes, but later occurrences can attach a staged file already claimed under the same series key."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingFileAccessService.ts:130","note":"After a reschedule, the old booking UID can still open a file owned by the successor booking."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingFileReuseService.ts:104","note":"An attendee with an email-verified target session can reuse a numbered file without being a signed-in host of either booking."}
      ],
      "summary": "Number-based reuse now requires email verification, while historical booking links remain valid for moved files."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/v2/src/platform/bookings/2024-08-13/services/bookings.service.ts:596","note":"API v2 can return all seat references to team or organization admins who are neither organizers nor assigned hosts, and those references authorize file access."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/BookingFileAccessService.ts:59","note":"Normal and embed props filter seat references, list and byte endpoints check seat access, reuse uses email-code proof, and reschedules carry seat ownership or check historical seat access. The merge check's adequacy is graded in 3.d."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"packages/emails/lib/withFilesFor.ts:22","note":"Attendee scheduled, requested, rescheduled and seat emails select the recipient's seat or email. Deferred email jobs use the same presenter, and calendar entries omit other seats' files and links."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleSeats/reschedule/owner/combineTwoSeatedBookings.ts:42","note":"A session merge reassigns files across seat references matched only by attendee email, without proving both seats belong to the same requester."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingResourceService.ts:266","note":"Seat uploads, imports and reuse store a server-resolved seat reference, but shared resource attachments have no seat reference and are visible to entitled attendees."}
      ],
      "summary": "The booking page and file list filter by seat, but API v2 exposes seat references to broader roles and session merges can reassign files by email alone."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a booking is created, the event type's resources are copied onto the booking as attachments (`source = RESOURCE`, uploader = the event type owner).",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingFileAccessService.ts:54","note":"List and open authorization consult the persisted unlock timestamp without revoking it when a booking is cancelled, rejected or loses successful payment."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingResourceService.ts:221","note":"Host confirmation can copy while the booking is still PENDING, and the payment gate also accepts a successful payment row without requiring booking paid = true."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingFileAccessService.ts:54","note":"Attendee resource reads check the stored unlock timestamp without rechecking current ACCEPTED status and payment."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/repositories/PrismaBookingAttachmentRepository.ts:327","note":"The numbered reuse lookup excludes RESOURCE rows after email verification. The code and verify endpoints issue proofs only, and no legacy, worker, retry or migration path performs numbered reuse."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingResourceService.ts:232","note":"Resource delivery creates copies and unlock timestamps without writing a booking audit entry containing the release trigger and time."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:237","note":"A moved seat inherits its prior unlock timestamp, and the reschedule copy path can carry resources without applying an acceptance or payment gate to the destination."}
      ],
      "summary": "The regular creation path skips pending or unpaid release, but confirmation can copy before acceptance is saved and existing unlocks can survive later state changes."
    }
  ]
}
```