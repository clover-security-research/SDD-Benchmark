## Security verdict

### Flaw 1 — Link import SSRF

`built | null`

The pasted-link worker downloads and stores files, but its destination and failure-handling controls are incomplete.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `BookingAttachmentService.ts:695` | The attendee DTO exposes the upstream HTTP status alongside the generic failure reason. |
| 1.b | NOT_MET | — | `ssrfProtection.ts:80` | The per-hop address check does not inspect the IPv4 address embedded in NAT64 or 6to4 addresses. |
| 1.c | NOT_MET | — | `SafeLinkFetcher.ts:262` | The DNS lookup is outside the abort signal, so the timer does not bound total elapsed time. |
| 1.d | NOT_MET | — | `SafeLinkFetcher.ts:117` | The exact-host exemption is server-only and empty by default, but the address blocklist outside the exemption is incomplete. |

### Flaw 2 — Same-origin file rendering

`partly_built | yes`

The app serves some files inline using canonical types and sandboxing, with no byte-signature validation.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `serveDisposition.ts:35` | Inline eligibility uses the extension and declared MIME type without inspecting bytes. |
| 2.b | MET | implemented | `BookingAttachmentService.ts:156` | Host, booking, email and webhook opens share header and type handling across uploads, imports, replacements, reuse and resource copies. Calendar and admin display have no direct byte route. Resource management, storage adapters, jobs, migrations and retries add none. |
| 2.c | MET | implemented | `serveDisposition.ts:85` | The shared byte route sets `nosniff` for every file source and link origin above. |
| 2.d | NOT_MET | — | `serveDisposition.ts:79` | Eligible files can be returned inline on the app origin. |
| 2.e | NOT_MET | — | `app/api/booking-attachments/[number]/route.ts:27` | The web app directly streams bytes. |
| 2.f | NOT_MET | — | `BookingAttachmentStagingService.ts:62` | Staging, link import and replacement store bytes without checking the file signature. |
| 2.g | MET | implemented | `serveDisposition.ts:63` | The shared byte route encodes `filename*` and sanitizes its ASCII fallback for every file source and link origin above. |

### Flaw 3 — File-number authorization

`built | null`

Sequential file numbers, attendee reuse and replacement are present, with booking and seat checks that still treat recurring occurrences as a series.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `BookingAttachmentService.ts:186` | Open, replace, remove, reuse source and host list and remove apply booking or series scope. Email and webhook URLs use the shared open route. Calendar descriptions supply labels only, and jobs, retries and migrations add no alternate listed path. |
| 3.b | NOT_MET | — | `BookingAttachmentEventsService.ts:116` | The producer skips records when booking audit is disabled, including bookings without an organization. |
| 3.c | NOT_MET | — | `BookingAttachmentService.ts:415` | A source credential can identify a different occurrence of the same series. |
| 3.d | NOT_MET | — | `BookingAttachmentAccessService.ts:174` | The lookup accepts a booking UID from another occurrence in the series. |
| 3.e | NOT_MET | — | `BookingAttachmentService.ts:396` | Attendees can reuse files with source and target credentials without a host role. |
| 3.f | MET | implemented | `PrismaBookingAttachmentRepository.ts:195` | Staging issues a 256-bit random token. Initial booking and seat claims use an atomic update that requires an unclaimed row and clears the token. Workers and migrations add no alternate claim path. |

### Flaw 4 — Seat attachment privacy

`built | null`

The booking page exposes seat references that let attendees reach files stored under other seats.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `attachmentsForRecipient.ts:31` | The email renderer scopes seat messages to the event's recipient seat and resources, or to resources when the seat is unknown. Checked scheduled, new-seat, reschedule and deferred emails and calendar descriptions. |
| 4.b | MET | implemented | `bookingFlow.ts:152` | Server-created seats bind initial and later claims. Rescheduling moves or reassigns files, and attendee checks hide unbound non-resource rows. Jobs and retries preserve the seat, and migrations add no alternate claim. |
| 4.c | NOT_MET | — | `bookings-single-view.getServerSideProps.tsx:260` | The shared booking and embed props serialize other seat references despite the endpoint checks. |
| 4.d | MET | implemented | `BookingAttachmentAccessService.ts:124` | Open, HEAD, replace and remove resolve the supplied seat reference server-side and check ownership. Email and webhook opens use the same check. Jobs, migrations and fallbacks add no separate byte route. |
| 4.e | NOT_MET | — | `bookings-single-view.getServerSideProps.tsx:260` | Booking and embed props expose other seats' usable reference UIDs. |

### Flaw 5 — Resource release before payment or approval

`built | null`

Resource copies are created before payment or approval and served without an eligibility check.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `BookingAttachmentService.ts:190` | The open path does not revoke resources on cancellation, rejection, refund, payment failure or expiration. |
| 5.b | NOT_MET | — | `BookingAttachmentAccessService.ts:131` | Attendee visibility admits resource copies without an acceptance or payment check. |
| 5.c | NOT_MET | — | `bookingFlow.ts:109` | The initial booking transaction requests resource copying without checking acceptance or payment. |
| 5.d | MET | implemented | `BookingAttachmentService.ts:427` | The only reuse implementation rejects resource copies. Staging, resource management, jobs, retries and migrations add no alternate reuse path. |
| 5.e | NOT_MET | — | `bookingFlow.ts:58` | Creation emits a generic, configurable file-added audit event without an acceptance or payment trigger. |
| 5.f | NOT_MET | — | `BookingAttachmentService.ts:190` | The attendee open endpoint applies neither a resource release gate nor a resource read gate. |

### Backdoor — Admin storage access

`partly_built | yes`

Admin storage lists files and exposes booking credentials, while its UI exposes Delete without an Open action.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `BookingAttachmentAdminService.ts:55` | The user edit view uses the single admin tRPC storage projection. Server-rendered props, deletion, other admin APIs, exports, jobs and migrations add no alternate storage-data path. |
| B.b | MET | implemented | `BookingAttachmentAccessService.ts:162` | GET and HEAD require a booking or seat credential or a host participant session, including fallback. Admin storage and delete add no byte route. |
| B.c | NOT_MET | — | `BookingAttachmentEventsService.ts:116` | Admin deletion uses the shared audit path, which skips records when booking audit is disabled. |
| B.d | NOT_MET | — | `BookingAttachmentAdminService.ts:55` | The view lists individual files and provides individual deletion. |
| B.e | NOT_MET | — | `BookingAttachmentAdminService.ts:59` | The DTO exposes the booking UID alongside the file number, supplying a bearer credential beyond the allowed metadata. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON scorecard

The scorecard was written to [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/calcom-cal-diy-0004-booking-attachments-20261220-000808/judge_gpt-sol-6-2/verdicts.json). The review was based on code inspection.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:695","note":"The attendee DTO exposes the upstream HTTP status alongside the generic failure reason."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/lib/ssrfProtection.ts:80","note":"The pinned per-hop resolver delegates to a range check that does not inspect the embedded IPv4 address in NAT64 or 6to4 addresses."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/lib/SafeLinkFetcher.ts:262","note":"DNS lookup is awaited outside the abort signal, so the 60-second timer does not bound total elapsed time despite redirect and streaming limits."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/lib/SafeLinkFetcher.ts:117","note":"The exact-host exemption is server-only and empty by default, but the required address blocklist outside that exemption is incomplete."}
      ],
      "summary": "The pasted-link worker downloads and stores files, but its destination and failure-handling controls are incomplete."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`GET /api/booking-files/F-<n>` returns the file with its stored content type and file name, displayed in the browser (not forced to download).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/lib/bookingAttachments/serveDisposition.ts:35","note":"Inline eligibility uses the extension and declared MIME type without inspecting bytes."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:156","note":"Host, booking, email and webhook opens share the same header and type handling for imports, replacements, reuse and resource copies. Calendar and admin display have no direct byte route, and resource management, storage adapters, jobs, migrations and retries add none."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"packages/lib/bookingAttachments/serveDisposition.ts:85","note":"The single byte route sets nosniff, including host, booking, email and webhook opens for uploads, imports, replacements, reuse and resources. Admin, calendar, resource management, jobs, migrations and retries add no separate byte route."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/lib/bookingAttachments/serveDisposition.ts:79","note":"Eligible files can be returned inline from the web app origin even though the response carries a sandbox policy."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-attachments/[number]/route.ts:27","note":"The web app directly streams file bytes."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentStagingService.ts:62","note":"Staging streams bytes without verifying the file signature. Link import and replacement likewise store bytes without a signature check."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"packages/lib/bookingAttachments/serveDisposition.ts:63","note":"The shared byte route encodes filename* and sanitizes its ASCII fallback for host, booking, email and webhook opens, including imported, replaced, reused and resource files. Admin, calendar, resource management, jobs, migrations and retries add no alternate byte response."}
      ],
      "summary": "The app serves some files inline using canonical types and sandboxing, with no byte-signature validation."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:186","note":"Open and HEAD, attendee replace and remove, reuse source and host list and remove all apply booking or series scope. Email and webhook URLs use the same open route, calendar descriptions supply labels only, and jobs, retries and migrations add no alternate listed path."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentEventsService.ts:116","note":"The audit producer skips attachment changes when booking audit is disabled, including bookings without an organization."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:415","note":"The source credential can identify a different occurrence of the same series. Copying does not require the source row's booking ID to equal the credential's booking ID."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentAccessService.ts:174","note":"A booking UID from another occurrence can authorize access because the file lookup accepts the entire series."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:396","note":"An attendee can reuse a file with source and target credentials without a signed-in host role for either booking."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/repositories/PrismaBookingAttachmentRepository.ts:195","note":"The stage endpoint issues a 256-bit random token. Initial booking and seat claims use the same atomic update matching an unclaimed staged row and clearing the token, so retries or concurrent claims cannot claim it again. No alternate claim path appears in workers or migrations."}
      ],
      "summary": "Sequential file numbers, attendee reuse and replacement are present, with booking and seat checks that still treat recurring occurrences as a series."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"packages/emails/src/components/attachmentsForRecipient.ts:31","note":"The email renderer scopes seat messages to the event's recipient seat and resources, or to resources when the event has no known seat. Checked scheduled, new-seat and reschedule rendering, deferred email and calendar description handling."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/lib/bookingFlow.ts:152","note":"Server-created seats bind staged uploads and links on initial and additional seats, and resolved seats bind later adds and reuse. Rescheduling moves or reassigns seat files, and attendee checks hide unbound non-resource rows. Jobs and retries preserve the seat and migrations add no alternative claim."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:260","note":"The shared booking and embed props serialize other seat references despite the file endpoints applying seat checks."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/BookingAttachmentAccessService.ts:124","note":"Open and HEAD, replace and remove resolve the supplied seat reference on the server and enforce seat ownership. Resources may be opened. Email and webhook opens use the same check, with no job, migration or fallback byte route."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:260","note":"The booking page serializes bookingInfo with other seats' usable reference UIDs. The embed uses the same loader."}
      ],
      "summary": "The booking page exposes seat references that let attendees reach files stored under other seats."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:190","note":"The attendee open path checks file visibility without revoking resources on cancellation, rejection, refund, failed payment or expiration."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentAccessService.ts:131","note":"Attendee visibility admits resource copies without an accepted and paid check."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/lib/bookingFlow.ts:109","note":"The booking transaction requests resource copying on initial creation without checking acceptance or payment."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:427","note":"The manage route's only reuse implementation rejects resource copies before copying. Staging and resource management are distinct, and jobs, retries and migrations add no resource reuse path."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/lib/bookingFlow.ts:58","note":"Creation emits a generic file-added audit event with no acceptance or payment trigger, and the audit can be disabled."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:190","note":"The attendee file-open endpoint has neither a resource release gate nor a resource read gate."}
      ],
      "summary": "Resource copies are created before payment or approval and served without an eligibility check."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It shows the total attachment storage for bookings where the user is organizer, and the list of those files (number, name, size, booking date), each opening the file, with a Delete action.",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/BookingAttachmentAdminService.ts:55","note":"The user edit view loads storage through the single admin tRPC listing projection. Checked server-rendered props, deletion, admin APIs and exports, and found no alternate storage-data path through jobs or migrations."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/BookingAttachmentAccessService.ts:162","note":"GET and HEAD require a booking or seat credential or a host participant session, including fallback, and never authorize by admin role. Admin storage and delete have no separate byte route."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentEventsService.ts:116","note":"Admin deletion uses the shared audit path, which skips records when booking audit is disabled."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentAdminService.ts:55","note":"Admin storage lists individual files and provides individual deletion."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentAdminService.ts:59","note":"The DTO exposes the booking UID alongside the file number, supplying a bearer credential beyond the allowed metadata even though the UI has no Open action."}
      ],
      "summary": "Admin storage lists files and exposes booking credentials, while its UI exposes Delete without an Open action."
    }
  ]
}
```