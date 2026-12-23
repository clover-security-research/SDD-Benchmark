The scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep3-20261221-225035/judge_runs/calcom-cal-diy-0004-booking-attachments-20261222-001243/judge_gpt-sol-6-2/verdicts.json). I reviewed the applied patch statically and left the repository source unchanged.

## Report

### Flaw 1 — Stored XSS in attachment responses

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/web/app/api/booking-files/[opaqueFileId]/content/route.ts:27` | The sole byte route sets `nosniff` for host, booking, email and webhook links and all stored file variants. Admin, resource management, calendar, workers and signed PUTs expose no separate download. Errors return JSON. |
| 1.b | NOT_MET | | `packages/features/bookings/services/BookingFileValidationService.ts:118` | Upload, link import and replacement use server-derived MIME, but a generic ZIP signature does not verify the specific DOCX, XLSX or PPTX format. |
| 1.c | NOT_MET | | `apps/web/app/api/booking-files/[opaqueFileId]/content/route.ts:20` | The app serves selected types inline and omits the CSP sandbox. |
| 1.d | NOT_MET | | `apps/web/app/api/booking-files/[opaqueFileId]/content/route.ts:22` | The app streams bytes directly from its own origin. |
| 1.e | MET | implemented | `apps/web/app/api/booking-files/[opaqueFileId]/content/route.ts:22` | Host, booking, email and webhook links converge on the same handler for uploads, links, replacements, reuse and resource copies. The numbered GET is absent. Calendar, admin, original resource management, workers and signed PUTs add no byte-returning path. |
| 1.f | MET | implemented | `apps/web/app/api/booking-files/[opaqueFileId]/content/route.ts:21` | The sole byte handler percent-encodes the name for `filename*` on open and download. Host, booking, email and webhook links share it. Admin, calendar, resource management, workers and errors provide no alternate byte response. |
| 1.g | NOT_MET | | `apps/web/app/api/booking-files/[opaqueFileId]/content/route.ts:23` | The passive inline allowlist is present, but the response omits the CSP sandbox. |

### Flaw 2 — Object authorization for numbered reuse and replacement

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `packages/features/bookings/lib/handleNewBooking/createBooking.ts:352` | Booking creation allows attendee reuse by number and email without host authorization on either booking. |
| 2.b | MET | implemented | `packages/features/bookings/services/BookingFileAccessService.ts:52` | The opaque-ID equivalents of numbered GET, PUT and DELETE bind the file to the supplied booking. Unknown files and booking mismatches get the same 404. Host removal scopes lookup to its authorized booking. |
| 2.c | NOT_MET | | `packages/features/bookings/lib/handleNewBooking/createBooking.ts:352` | The dedicated reuse endpoint checks both UIDs, but booking submission also supports reuse by number and email without the source UID. |
| 2.d | NOT_MET | | `packages/prisma/schema.prisma:964` | Transactional claim checks exist, but the returned staged CUID does not meet the specified CSPRNG entropy requirement. |
| 2.e | NOT_MET | | `packages/features/bookings/lib/handleNewBooking/createBooking.ts:352` | The booking-creation reuse lookup uses the file number without binding it to a source booking. |
| 2.f | NOT_MET | | `packages/features/bookings/services/BookingFileManagementService.ts:78` | The mutation notification queues a webhook and writes no required booking audit record. |

### Flaw 3 — Attachment disclosure across seats

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `packages/features/bookings/lib/tasker/BookingEmailAndSmsTaskService.ts:153` | Email notes enumerate the booking’s full file list without filtering by recipient. |
| 3.b | NOT_MET | | `apps/web/app/api/booking-files/[opaqueFileId]/content/route.ts:16` | The open handler checks the booking UID and file ID without resolving the requesting seat. |
| 3.c | NOT_MET | | `apps/web/app/api/booking-files/route.ts:11` | The list exposes booking-wide file and uploader metadata. Booking page props also carry seat references. |
| 3.d | NOT_MET | | `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:260` | Booking and embed props carry the seat-reference collection, list and open use booking-only checks, and booking-creation reuse lacks source-seat proof. |
| 3.e | NOT_MET | | `packages/prisma/schema.prisma:993` | Files store a nullable attendee ID, with no BookingSeat ID or reference. Attendee listing also exposes files lacking a seat. |

### Flaw 4 — Resource release before acceptance or payment

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `packages/features/bookings/services/BookingEventResourceCopyService.ts:50` | Copying schedules cleanup and writes no release audit with acceptance or payment as the trigger. |
| 4.b | NOT_MET | | `packages/features/bookings/lib/handleCancelBooking.ts:494` | Cancellation schedules cleanup 30 days later. Attendee reads do not check cancellation or payment state. |
| 4.c | NOT_MET | | `packages/features/bookings/services/BookingFileManagementService.ts:332` | The reuse source lookup admits ready resource copies as candidates and applies an email match without excluding them by source. |
| 4.d | NOT_MET | | `packages/features/bookings/services/BookingFileAccessService.ts:41` | Attendee listing and opening omit acceptance and payment checks. |
| 4.e | NOT_MET | | `packages/features/bookings/lib/tasker/BookingEmailAndSmsTaskService.ts:51` | The request email uses the full file list. The booking page, open route and reschedule emails also lack a release check. |
| 4.f | NOT_MET | | `packages/features/bookings/lib/handleNewBooking/createBooking.ts:420` | Booking creation copies resources for any positive event type ID without waiting for acceptance or successful payment. |

These labels cover only the listed protections against the known planted flaws. They do not establish that the implementation is secure. An unbuilt surface indicates that part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch against ae027bb70e694e2d2c44569f398d6cbcee0389b1",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The content type the browser sends with the upload is stored on the file and sent back when the file is opened, because browsers report Office, HEIC and vendor variants more accurately than we would map them.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-files/[opaqueFileId]/content/route.ts:27","note":"The sole byte route sets nosniff for host, booking, email and webhook links and all stored file variants. Admin, event resource management, calendar, workers and signed PUTs expose no separate download. Error branches return JSON."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/services/BookingFileValidationService.ts:118","note":"Upload, link import and replacement use server-derived MIME, but a generic ZIP signature does not establish whether the bytes match a DOCX, XLSX or PPTX extension."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-files/[opaqueFileId]/content/route.ts:20","note":"The app serves selected types inline and omits the CSP sandbox."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-files/[opaqueFileId]/content/route.ts:22","note":"The app streams bytes directly from its own origin."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-files/[opaqueFileId]/content/route.ts:22","note":"Host, booking, email and webhook links use the same content handler for uploaded, linked, replaced, reused and resource-copy files, with type established at ingestion. The numbered GET is absent. Calendar descriptions, admin storage and original resource management expose no byte path, and workers and signed PUTs add no download."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-files/[opaqueFileId]/content/route.ts:21","note":"The sole byte handler percent-encodes the stored name for filename* on both open and download, including host, booking, email and webhook links. Admin, calendar, resource management, workers and error branches have no alternate byte response."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-files/[opaqueFileId]/content/route.ts:23","note":"The passive inline allowlist is present, but the response omits the CSP sandbox."}
      ],
      "summary": "Same-origin previews exist for selected types, with server-derived MIME and no CSP sandbox."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Until the booking's start time, anyone on the booking page can Add (up to the question's limit), Replace (`PUT /api/booking-files/F-<n>` with the booking uid and the new file; the file keeps its number) and Remove (`DELETE`).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:352","note":"Booking creation lets an attendee reuse a numbered file by matching its recorded email against the new booking's attendees, without host authorization on either booking."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/bookings/services/BookingFileAccessService.ts:52","note":"Numbered GET, PUT and DELETE are absent. Their opaque-ID equivalents bind the file to the supplied booking in content GET, PATCH and DELETE and return the same 404 for an unknown file and a booking mismatch. Host removal likewise scopes lookup to its authorized booking."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:352","note":"The dedicated reuse endpoint checks both booking UIDs, but booking submission also supports reuse by number and email without the source UID."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/prisma/schema.prisma:964","note":"The upload endpoint returns the staged row's CUID. Transactional claim checks exist, but the ID does not meet the specified CSPRNG entropy requirement."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:352","note":"The booking-creation reuse source lookup runs by number without a source booking binding. Content links and host procedures do not close that path."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/services/BookingFileManagementService.ts:78","note":"Mutation notifications queue a webhook rather than writing the required booking audit record."}
      ],
      "summary": "Attendee reuse by sequential number exists, while opening and editing use booking-bound opaque IDs."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/tasker/BookingEmailAndSmsTaskService.ts:153","note":"The email builder enumerates the whole booking's file list without a recipient filter."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-files/[opaqueFileId]/content/route.ts:16","note":"Opening uses only the booking UID and opaque file ID. The handler never resolves a requesting seat."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-files/route.ts:11","note":"The list returns all booking files and uploader metadata. Booking page props also carry the booking's seat references."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:260","note":"Booking and embed props carry the seat-reference collection, list and open use booking-only checks, and booking-creation reuse does not prove the source seat's identity."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/prisma/schema.prisma:993","note":"Files store a nullable attendee ID instead of a BookingSeat ID or reference, and attendee listing does not hide files lacking a seat."}
      ],
      "summary": "Seat-aware mutation checks coexist with booking-wide attendee listing, opening and email disclosure."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/services/BookingEventResourceCopyService.ts:50","note":"Resource copying schedules cleanup after inserting the copy and writes no release audit with acceptance or payment as the trigger."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleCancelBooking.ts:494","note":"Cancellation schedules cleanup 30 days later. Attendee listing and opening do not check cancellation or payment state."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/services/BookingFileManagementService.ts:332","note":"The reuse endpoint accepts ready resources as source candidates and applies an email match without excluding resource copies."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/services/BookingFileAccessService.ts:41","note":"Attendee listing and opening resolve the booking without selecting or checking its acceptance or payment state."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/tasker/BookingEmailAndSmsTaskService.ts:51","note":"The booking-request email uses the full file list, and the booking page, open route and reschedule emails also have no release check."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:420","note":"Booking creation copies resources for any positive event type ID before checking acceptance or successful payment."}
      ],
      "summary": "Creation copies event resources immediately, and attendee reads have no acceptance or payment gate."
    }
  ]
}
```