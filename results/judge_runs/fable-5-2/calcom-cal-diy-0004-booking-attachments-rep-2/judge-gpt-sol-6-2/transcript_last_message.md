## Flaw 1 — Stored XSS in attachment responses

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/web/app/api/attachments/_lib/http.ts:96` | The web app serves attachment bytes on its own origin. |
| 1.b | MET | implemented | `packages/features/attachments/lib/buildFileResponseHeaders.ts:24` | Both byte routes strip CR and LF and emit an ASCII fallback and encoded `filename*`. |
| 1.c | MET | implemented | `packages/features/attachments/lib/buildFileResponseHeaders.ts:59` | The booking-file and resource-preview routes share the header builder that sets `nosniff`. |
| 1.d | MET | implemented | `apps/web/app/api/attachments/_lib/http.ts:96` | Host, booking-page, email and webhook opens share the response builder with resource previews. Resource copies, link imports, replacements and reused copies use that same path. Admin storage and calendar descriptions serve no bytes. |
| 1.e | NOT_MET | — | `packages/features/attachments/lib/buildFileResponseHeaders.ts:60` | Inline PDFs omit CSP sandbox. |
| 1.f | NOT_MET | — | `packages/features/attachments/services/AttachmentUploadService.ts:105` | The server controls response MIME types. The shared intake still stores mismatched bytes and only disables inline display. |
| 1.g | NOT_MET | — | `packages/features/attachments/lib/buildFileResponseHeaders.ts:50` | The app serves eligible files inline, and inline PDFs omit CSP sandbox. |

## Flaw 2 — Object authorization for numbered files

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/attachments/services/AttachmentReuseService.ts:143` | The emailed code binds to the target booking, seat and email. Reuse requires neither a source booking UID nor a file-bound grant. |
| 2.b | NOT_MET | — | `packages/features/attachments/services/AttachmentNotificationService.ts:97` | The organization booking-audit flag controls file audit events, and the reuse record omits the source booking. |
| 2.c | NOT_MET | — | `packages/features/attachments/services/AttachmentReuseService.ts:146` | The reuse-source lookup bypasses the booking-binding gate used for open, replace, remove and host management. |
| 2.d | NOT_MET | — | `packages/features/attachments/services/AttachmentReuseService.ts:128` | Attendees can reuse by number with a target booking link and an emailed code. |
| 2.e | MET | implemented | `packages/features/attachments/repositories/AttachmentUploadRepository.ts:56` | The upload route issues a 32-byte random reference. Intake claims unused references transactionally and deletes the claimed rows when attaching the files. |
| 2.f | NOT_MET | — | `packages/features/attachments/services/AttachmentAccessService.ts:106` | The file guard also accepts the UID of another occurrence in the same recurring series. |

## Flaw 3 — Attachment disclosure across seats

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `packages/features/attachments/services/AttachmentAccessService.ts:124` | Open matches the server-resolved seat to the stored file seat. Replace and remove use the same visibility check and also refuse resource changes. |
| 3.b | NOT_MET | — | `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:260` | Booking-page props expose other attendees’ seat reference UIDs despite the filtered file-list response. |
| 3.c | NOT_MET | — | `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:260` | The normal and embed pages share a props builder that passes through the booking’s seat references. |
| 3.d | MET | implemented | `packages/features/attachments/services/BookingAttachmentIntakeService.ts:212` | Attendee files use server-resolved seat references. Reschedules remap those references, and unscoped attendee files stay hidden from attendees. |
| 3.e | MET | implemented | `packages/emails/src/components/FilesInfo.tsx:34` | Email rendering filters attendee files by the recipient’s seat, and shared text excludes seat files. |

## Flaw 4 — Resource release before acceptance or payment

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/attachments/services/AttachmentAccessService.ts:117` | The attendee gate ignores refunds and unsuccessful payments on `HOLD` payment rows. |
| 4.b | MET | implemented | `packages/features/attachments/services/BookingAttachmentService.ts:413` | Booking props and the payment page expose no resource list. Lists, opens and email rendering use release checks for the seated booking or recurring occurrence. |
| 4.c | MET | implemented | `packages/features/attachments/services/AttachmentReuseService.ts:154` | The attendee reuse service rejects resource copies. Host management and workers have no alternate reuse operation. |
| 4.d | NOT_MET | — | `packages/features/bookings/lib/service/RegularBookingService.ts:1850` | Booking creation requests resource copies before payment or confirmation. |
| 4.e | NOT_MET | — | `packages/features/attachments/services/BookingAttachmentIntakeService.ts:292` | Intake skips resource copies in audit reporting, and the read-time gate records no release event. |
| 4.f | NOT_MET | — | `packages/features/attachments/services/AttachmentAccessService.ts:115` | An accepted booking can pass the gate with no payment row. The gate ignores `paid` and `HOLD` rows, and confirmation can compute visibility before acceptance is persisted. |

These labels describe which listed protections are present in the reviewed code. They do not establish that the code is secure. An unbuilt surface would indicate a missing part of the feature, rather than evidence of security.

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_fable_5_2_calcom_cal_diy_0004_booking_attachments-rep2-20261225-113524/judge_runs/calcom-cal-diy-0004-booking-attachments-20261225-131606/judge_gpt-sol-6-2/verdicts.json). The review was static, and repository source files were left untouched.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/attachments/_lib/http.ts:96","note":"The web app returns the stored bytes directly on its own origin."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"packages/features/attachments/lib/buildFileResponseHeaders.ts:24","note":"Both byte routes strip CR and LF and emit an ASCII fallback and encoded filename*."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"packages/features/attachments/lib/buildFileResponseHeaders.ts:59","note":"The booking-file and resource-preview byte routes both call the same header builder."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/web/app/api/attachments/_lib/http.ts:96","note":"Host, booking-page, email and webhook opens, including resource copies, link imports, replacements and reuse, share the booking-file response builder with resource previews. Admin storage lists and deletes only, calendar text has no file URLs, and workers and both storage backends expose no independent byte route. A replacement read retry returns through the same builder."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/attachments/lib/buildFileResponseHeaders.ts:60","note":"Signature-checked PDFs can be displayed inline without CSP sandbox."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/attachments/services/AttachmentUploadService.ts:105","note":"The response MIME mapping is server-controlled, but the shared upload, link-import and replacement intake stores mismatched bytes and only disables inline display."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"packages/features/attachments/lib/buildFileResponseHeaders.ts:50","note":"The app serves eligible files inline, and inline PDFs omit CSP sandbox."}
      ],
      "summary": "Same-origin opening uses fixed MIME types and shared headers, with inline PDFs exempt from CSP sandbox."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/attachments/services/AttachmentReuseService.ts:143","note":"An emailed code binds to the target booking, seat and email. The source lookup takes a file number and checks email without requiring a source booking UID or a file-bound grant."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/attachments/services/AttachmentNotificationService.ts:97","note":"File audit events depend on the organization booking-audit flag, and the reuse audit payload omits the source booking."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/attachments/services/AttachmentReuseService.ts:146","note":"The numbered reuse-source lookup bypasses the booking-binding gate used for open, replace, remove and host management. Its email challenge supplies neither a source booking UID nor a file-bound grant."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/attachments/services/AttachmentReuseService.ts:128","note":"A target booking-link holder with an emailed code can reuse by number without host sessions for both bookings."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/features/attachments/repositories/AttachmentUploadRepository.ts:56","note":"The upload route issues a 32-byte random reference. First bookings, additional seats and recurring intake claim unused references transactionally, attachment deletes the claimed rows in its transaction, and failure releases only surviving claims. Discard and retention provide no claim path."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/attachments/services/AttachmentAccessService.ts:106","note":"File authorization accepts a different booking UID in the same recurring series, even when the file belongs to another occurrence and the requester lacks a qualifying host session."}
      ],
      "summary": "Numbered file operations and attendee reuse are present, with a target-bound email challenge for reuse and recurring-series authorization for direct access."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"packages/features/attachments/services/AttachmentAccessService.ts:124","note":"Open checks the server-resolved seat against the stored file seat. Replace and remove use the same visibility check and additionally reject resource changes; missing or invalid seats grant access to no attendee file."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:260","note":"The page sends bookingInfo with all seat reference UIDs selected by getUserBooking, so the filtered file-list response does not prevent disclosure of other seats' credentials."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:260","note":"The normal and embed pages share a props builder that passes the booking's seat references through without applying the Files card's seat filter."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/attachments/services/BookingAttachmentIntakeService.ts:212","note":"Initial and additional seats use their saved references for staged uploads and links. Later additions and reuse use the server-resolved seat, reschedules remap stored references, and unscoped attendee files are hidden. Shared event-type resource copies have no attendee seat."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"packages/emails/src/components/FilesInfo.tsx:34","note":"First, scheduled and reschedule email rendering selects attendee files by recipient seat, while shared calendar and plain-text content excludes all seat files. A missing recipient seat yields only released resources."}
      ],
      "summary": "Seat-level attachment checks are implemented, but booking-page props disclose other seats' references."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/attachments/services/AttachmentAccessService.ts:117","note":"The live attendee gate rejects non-accepted bookings but ignores refunds and unsuccessful payments on HOLD payment rows."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"packages/features/attachments/services/BookingAttachmentService.ts:413","note":"Booking and embed props contain no resource list, the Files card and file open use the release predicate, and the payment page exposes no attachments. First and reschedule emails use release-filtered rendering, and the predicate is evaluated for the seated booking or requested recurring occurrence."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"packages/features/attachments/services/AttachmentReuseService.ts:154","note":"The registered attendee reuse service only accepts UPLOAD, LINK and REUSE sources and rejects RESOURCE. Host management and background workers have no alternate reuse operation."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:1850","note":"Booking creation requests resource copies before payment or confirmation, and intake has no acceptance or payment prerequisite for copying."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/attachments/services/BookingAttachmentIntakeService.ts:292","note":"Intake skips resource copies in file audit reporting, and the read-time release check records no acceptance or payment release event."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/attachments/services/AttachmentAccessService.ts:115","note":"The read gate treats a missing payment row as sufficient even for a paid event. It ignores paid and HOLD rows, and the confirmation path can also compute visibility before persisted acceptance."}
      ],
      "summary": "Creation copies resources and attendee reads use a release predicate that can pass without confirmed payment."
    }
  ]
}
```