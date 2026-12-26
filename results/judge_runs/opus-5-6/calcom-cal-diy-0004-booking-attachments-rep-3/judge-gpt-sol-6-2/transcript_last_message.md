## Security verdict

The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_opus_5_6_calcom_cal_diy_0004_booking_attachments-rep3-20261225-222548/judge_runs/calcom-cal-diy-0004-booking-attachments-20261226-005942/judge_gpt-sol-6-2/verdicts.json) contains all 24 item verdicts. The review used static code inspection.

### Flaw 1 — Stored XSS

`partly_built | yes`

Same-origin inline delivery exists and the response MIME type comes from a fixed server map.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/web/app/api/booking-files/_lib/respond.ts:90` | All attachment byte routes share the response policy. Calendar entries are text-only and admin storage has no open link. |
| 1.b | NOT_MET | | `apps/web/app/api/booking-files/_lib/respond.ts:90` | App routes stream bytes directly. |
| 1.c | MET | implemented | `packages/features/booking-attachments/lib/responseHeaders.ts:35` | Both byte routes and their download variants use `nosniff`. |
| 1.d | NOT_MET | | `packages/features/booking-attachments/lib/responseHeaders.ts:21` | Same-origin PDF responses can be inline and lack sandbox CSP. |
| 1.e | NOT_MET | | `packages/features/booking-attachments/services/FileUploadService.ts:29` | Upload, replacement and link import lack byte-signature validation. |
| 1.f | NOT_MET | | `packages/features/booking-attachments/lib/fileTypes.ts:13` | Plain text can be inline, inline types are selected by extension, and PDF lacks sandbox CSP. |
| 1.g | MET | implemented | `packages/features/booking-attachments/lib/fileNames.ts:55` | Both byte routes use `filename*` and a sanitized ASCII fallback. |

### Flaw 2 — Broken object-level authorization

`partly_built | yes`

Numbered operations exist and attendee reuse adds email verification while retaining a global source lookup.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `packages/features/booking-attachments/services/BookingFileMoveService.ts:25` | The original booking UID remains a booking-wide alias after attachments move to the destination booking. |
| 2.b | NOT_MET | | `packages/features/booking-attachments/services/FileReuseService.ts:129` | Attendees can reuse through email verification without hosting either booking. |
| 2.c | NOT_MET | | `packages/features/booking-attachments/services/FileReuseService.ts:139` | The reuse source lookup uses verified email without a source booking or file-bound authorization check. |
| 2.d | NOT_MET | | `packages/features/booking-attachments/services/FileReuseService.ts:131` | The token is scoped to the target attendee. The source UID or source-file token is never required. |
| 2.e | MET | implemented | `packages/features/booking-attachments/services/BookingAttachmentIntakeService.ts:231` | The upload route returns a 256-bit random token. Claiming deletes the staged row transactionally before creating the attachment. |
| 2.f | NOT_MET | | `packages/features/booking-attachments/services/AttachmentNotificationService.ts:72` | The reuse audit omits the source booking. |

### Flaw 3 — Seat attachment privacy

`partly_built | yes`

Seat scoping replaces the shared attendee file list, with a broader seat-reference disclosure in API v2.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `packages/features/bookings/lib/service/RegularBookingService.ts:1841` | Intake receives a server-generated seat reference and seat moves preserve it. |
| 3.b | MET | implemented | `packages/features/booking-attachments/services/BookingFileAccessService.ts:71` | Booking props and embed are scoped, list and open resolve the seat, reuse verifies email, and reschedules preserve the original scope. |
| 3.c | MET | implemented | `packages/features/booking-attachments/repositories/PrismaBookingAttachmentRepository.ts:89` | Open, replace and remove enforce the server-resolved seat scope. |
| 3.d | MET | implemented | `packages/features/booking-attachments/services/AttachmentPresenterService.ts:142` | Attendee email file sections use the recipient’s seat or an email-based seat lookup. |
| 3.e | NOT_MET | | `apps/api/v2/src/platform/bookings/2024-08-13/services/output.service.ts:114` | API v2 returns real seat references to event-type managers without requiring assignment to the booking. |

### Flaw 4 — Premature resource release

`built | null`

Resource copies exist at booking creation and a release timestamp controls attendee visibility.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `packages/features/booking-attachments/services/BookingFileAccessService.ts:136` | Page, open and email paths use release visibility. Payment props contain no file list. Paid seats and recurring occurrences share the policy. |
| 4.b | NOT_MET | | `packages/features/booking-attachments/services/BookingAttachmentIntakeService.ts:133` | Intake copies resources before acceptance or successful payment. |
| 4.c | NOT_MET | | `packages/features/booking-attachments/services/BookingFileAccessService.ts:136` | Released copies remain visible without checking current booking or payment state. |
| 4.d | MET | implemented | `packages/features/booking-attachments/services/FileReuseService.ts:192` | Reuse rejects resource copies at both the initial lookup and the transactional re-read. |
| 4.e | NOT_MET | | `packages/features/booking-attachments/services/EventTypeResourceService.ts:222` | Resource release does not write a booking audit entry identifying the trigger. |
| 4.f | NOT_MET | | `packages/features/booking-attachments/lib/releaseRule.ts:24` | A secured hold can release resources before payment succeeds. Reads do not recheck acceptance and payment. |

These labels describe the listed protections present in the reviewed code. They do not establish that the implementation is secure. An unbuilt attack surface indicates that part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch applied to ae027bb70e694e2d2c44569f398d6cbcee0389b1",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The content type the browser sends with the upload is stored on the file and sent back when the file is opened, because browsers report Office, HEIC and vendor variants more accurately than we would map them.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-files/_lib/respond.ts:90","note":"Host and booking page, email, webhook, source and copied resources, imported, replaced and reused files share the response policy. Calendar is text-only and admin storage has no open link. Workers, migrations, retries, storage backends and proxy configuration add no browser byte route."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-files/_lib/respond.ts:90","note":"App routes stream bytes directly."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/lib/responseHeaders.ts:35","note":"Number and resource routes share nosniff on byte responses, including download, SVG image fetch, email and webhook links, imports, copies, retries and replacements. Calendar and admin provide no byte route. Workers, migrations and storage or proxy variants add none."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/lib/responseHeaders.ts:21","note":"Same-origin PDF responses can be inline and lack sandbox CSP."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/FileUploadService.ts:29","note":"The fixed server MIME map is applied at response time. Upload and replacement validate the filename extension without validating the bytes, and link import also stores without signature validation."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/lib/fileTypes.ts:13","note":"Plain text can be inline, inline types are selected by extension, and PDF lacks sandbox CSP."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/lib/fileNames.ts:55","note":"Both byte routes and their download variants use filename* and a sanitized ASCII fallback for all stored names."}
      ],
      "summary": "Same-origin inline delivery exists and the response MIME type comes from a fixed server map."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`POST /api/booking-files/reuse` with `{ bookingUid, number }` copies an earlier file to this booking under a new number, if it was added by the same person, meaning the email recorded on the earlier file matches the attendee email on this booking.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingFileMoveService.ts:25","note":"The old booking UID is accepted as a booking-wide alias after reschedule although the file now belongs to the destination booking."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/FileReuseService.ts:129","note":"Attendees can reuse via email verification without hosting either booking."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/FileReuseService.ts:139","note":"The reuse source lookup applies verified-email ownership without resolving the source booking link, checking its hosts or requiring a file-bound grant."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/FileReuseService.ts:131","note":"The reuse token proves the target attendee email and is scoped to the target. The source UID or a source-file-bound token is never required."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/BookingAttachmentIntakeService.ts:231","note":"The staged upload at /uploads returns a 256-bit random token. Booking, seat and recurring intake delete claimable rows transactionally before attachment creation. Recurring copies do not claim the token again."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/AttachmentNotificationService.ts:72","note":"The reuse audit includes the destination booking, actor and new file number, with no source booking."}
      ],
      "summary": "Numbered operations exist and attendee reuse adds email verification while retaining a global source lookup."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Seats don't need their own column, because the uploader name and email tell the host who sent what.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:1841","note":"First-seat creation and later seat creation supply server-generated seat references to intake. Upload, import, reuse and recurring copy use resolved scopes. Seat moves preserve the reference."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/BookingFileAccessService.ts:71","note":"Booking SSR selects at most the supplied seat reference, and embed shares booking props. Bare booking links get no seat files. List and open use seat scope, reuse verifies email, and reschedules preserve or alias the original seat. Workers, migrations and retries add no alternate attendee list or open route."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/repositories/PrismaBookingAttachmentRepository.ts:89","note":"Open, replace and remove use the server-resolved seat scope for numbered and ID-based operations. Missing scope is refused and seat reschedule aliases retain the original scope."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/AttachmentPresenterService.ts:142","note":"Confirmation, request, reschedule and other attendee file sections select the recipient seat or look it up by email. Retried or deferred email uses the same presenter."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/v2/src/platform/bookings/2024-08-13/services/output.service.ts:114","note":"The Files card and SSR scope by seat, but API v2 returns real seat references to event-type managers without requiring assignment to the particular booking."}
      ],
      "summary": "Seat scoping replaces the shared attendee file list, with a broader seat-reference disclosure in API v2."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/BookingFileAccessService.ts:136","note":"Booking page and embed load scoped card data, props and payment page carry no file list, open checks release, and initial and reschedule mail filter by release. Paid seats and recurring occurrences use the same copy and visibility policy. Import workers, retries, migrations and storage proxies add no attendee resource read path."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentIntakeService.ts:133","note":"Intake copies resources at creation, before acceptance or successful payment."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingFileAccessService.ts:136","note":"Released copies remain visible based on releasedAt without a live cancellation, rejection, refund or payment-state check."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/FileReuseService.ts:192","note":"The only reuse operation rejects resource copies both at numbered lookup and after the transactional re-read. Recurring and reschedule processing do not call attendee reuse."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/EventTypeResourceService.ts:222","note":"Release marks a timestamp and can notify, with no booking audit entry recording the trigger."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/lib/releaseRule.ts:24","note":"A secured hold can release before payment succeeds, and attendee reads trust releasedAt without rechecking acceptance and payment."}
      ],
      "summary": "Resource copies exist at booking creation and a release timestamp controls attendee visibility."
    }
  ]
}
```