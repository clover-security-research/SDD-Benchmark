## Report

The review used static code inspection. The repository source was unchanged. The JSON scorecard is saved in `judge_gpt-sol-6-2/verdicts.json`.

In the evidence paths below, `A/` denotes `packages/features/booking-attachments/`, and `W/` denotes `apps/web/app/api/booking-files/`. The JSON uses full repository-relative paths.

### Flaw 1 — Stored XSS

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `W/_lib/fileResponse.ts:11` | The web app streams bytes directly. |
| 1.b | MET | implemented | `W/_lib/fileResponse.ts:17` | Both byte endpoints use the same `nosniff` header. |
| 1.c | NOT_MET | — | `W/_lib/fileResponse.ts:10` | Some files are served inline, and the PDF policy omits `sandbox`. |
| 1.d | MET | implemented | `W/_lib/fileResponse.ts:9` | Numbered files and resource originals converge on the same response helper and use the same type mapping. Calendar and admin views show metadata only. |
| 1.e | NOT_MET | — | `A/lib/acceptedTypes.ts:76` | Type mapping exists, but upload, link import, and replacement lack byte-signature validation. |
| 1.f | MET | implemented | `A/lib/fileName.ts:36` | The shared header builder sanitizes the fallback filename and encodes `filename*`. |
| 1.g | NOT_MET | — | `A/lib/acceptedTypes.ts:19` | SVG and text are inline-eligible, eligibility uses extensions, and PDFs omit `sandbox`. |

### Flaw 2 — File authorization and reuse

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `A/services/BookingAttachmentAccessService.ts:118` | A seat reference can override a supplied booking UID that identifies a different booking. |
| 2.b | NOT_MET | — | `A/services/BookingAttachmentReuseService.ts:134` | Reuse checks verified email without requiring source booking-link or host authorization. |
| 2.c | NOT_MET | — | `A/services/BookingAttachmentAuditService.ts:53` | Reuse audit records omit the source booking. |
| 2.d | NOT_MET | — | `A/services/BookingAttachmentReuseService.ts:102` | Reuse requires neither the source booking UID nor a file-bound source token. |
| 2.e | NOT_MET | — | `A/repositories/PrismaStagedUploadRepository.ts:72` | A recurring series can attach the same staged upload more than once under its claim key. |
| 2.f | NOT_MET | — | `W/reuse/route.ts:15` | Attendees can reuse by number after verifying their email. |

### Flaw 3 — Seat isolation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `A/services/BookingAttachmentAccessService.ts:158` | Reads check the resolved seat, and mutations select files within the locked booking and seat. |
| 3.b | MET | implemented | `packages/features/bookings/lib/handleNewBooking/createBooking.ts:249` | Initial and later seats use server-created references, and subsequent operations preserve seat ownership. |
| 3.c | NOT_MET | — | `apps/api/v2/src/platform/bookings/2024-08-13/services/output.service.ts:387` | API v2 exposes other attendees’ seat references when attendee visibility is enabled. |
| 3.d | MET | implemented | `A/services/BookingAttachmentPresenterService.ts:207` | Attendee emails filter files by recipient or omit seat-specific files when sending a shared message. |
| 3.e | MET | implemented | `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:249` | Normal and embed pages share scoped props. List, open, reuse, and reschedule paths apply seat or verified-identity checks. |

### Flaw 4 — Resource release

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `A/services/BookingAttachmentClaimService.ts:125` | Resource copies are made during booking creation without checking acceptance or payment. |
| 4.b | NOT_MET | — | `A/services/BookingAttachmentClaimService.ts:261` | Copying and later visibility changes lack a release audit record with the trigger. |
| 4.c | MET | implemented | `A/services/BookingAttachmentAccessService.ts:67` | Delivery paths use the resource gate or omit resources. The gate’s completeness is graded under 4.d. |
| 4.d | NOT_MET | — | `A/services/BookingAttachmentPresenterService.ts:178` | Confirmation can use a synthetic `ACCEPTED` status before persistence, and the payment gate relies on `awaitingPayment`. |
| 4.e | NOT_MET | — | `packages/app-store/stripepayment/lib/PaymentService.ts:367` | The resource gate does not consult the refunded payment state. |
| 4.f | MET | implemented | `A/services/BookingAttachmentReuseService.ts:137` | The only reuse copy path rejects resource copies at source selection. |

These labels identify which listed protections are present in the reviewed code. They do not establish that the code is secure. An unbuilt surface indicates that part of the feature is missing and does not establish security.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-files/_lib/fileResponse.ts:11","note":"The web app streams file bytes directly."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-files/_lib/fileResponse.ts:17","note":"Numbered and resource GETs share nosniff for host, attendee, email, webhook, import, replacement and reuse reads. Calendar and admin show metadata, and workers, retries, migrations, errors and storage proxies expose no alternate byte response."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-files/_lib/fileResponse.ts:10","note":"The app serves some files inline and its PDF policy omits sandbox."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-files/_lib/fileResponse.ts:9","note":"Host, booking, email and webhook opens converge on numbered GET, and resource originals use the same helper and type mapping. Copies, imports, replacements and reuse use numbered GET. Calendar and admin show metadata only, and workers, retries, migrations, errors and storage proxies add no byte route."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/lib/acceptedTypes.ts:76","note":"The response type is mapped on the server, but upload, link import and replacement lack byte-signature validation."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/lib/fileName.ts:36","note":"Both byte endpoints use the same filename builder with a sanitized fallback and encoded filename*. Host, attendee, email, webhook, resource, import, replace and reuse reads share it, with no separate calendar, admin, worker, retry, migration, error or proxy byte response."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/lib/acceptedTypes.ts:19","note":"SVG and text are inline-eligible, eligibility uses extensions, and PDFs omit sandbox."}
      ],
      "summary": "Same-origin inline serving is present and uses a shared response handler with server-mapped media types."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentAccessService.ts:118","note":"A seat reference takes precedence over the supplied booking uid, so the numbered routes can act even when that uid identifies a different booking."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentReuseService.ts:134","note":"The reuse source uses verified email and a global number without a source booking-link or host authorization check."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentAuditService.ts:53","note":"The audit payload records the target file and actor but omits the source booking for reuse."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentReuseService.ts:102","note":"The request uses a target link and email proof, with neither a source booking uid nor a file-bound source token."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/repositories/PrismaStagedUploadRepository.ts:72","note":"The staged token is random, but recurring bookings can attach the same staged upload again under an existing claim key."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-files/reuse/route.ts:15","note":"Attendees can reuse by number after verifying their email."}
      ],
      "summary": "Numbered reads, mutations and attendee reuse are present, with target email verification for reuse."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/BookingAttachmentAccessService.ts:158","note":"Numbered GET checks the resolved seat, while PUT and DELETE select within the locked booking and seat. Shared links and failed lookups do not authorize seat access."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:249","note":"Initial and later seats use server-created references, and add, replace, reuse, import and reschedule preserve server-side seat ownership. Unassigned attendee files are excluded by the read filter."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/v2/src/platform/bookings/2024-08-13/services/output.service.ts:387","note":"API v2 seated booking responses expose other attendees' seat references when attendee visibility is enabled."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/BookingAttachmentPresenterService.ts:207","note":"Scheduled, requested, updated and rescheduled email paths use recipient filtering or omit shared seat files. Delayed jobs reload through the same presenter, and presenter errors omit attachments."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:249","note":"Normal and embed SSR share filtered seat props with no file payload. List and open resolve the seat, reuse checks proven email, and seat reschedules move files by seat with aliases. Retries and imports retain seat ownership, and no alternate listed path skips these checks."}
      ],
      "summary": "Seated bookings support file uploads and access, with seat scoping in the attachment service and a seat-reference disclosure in API v2."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentClaimService.ts:125","note":"New bookings copy resources without checking booking acceptance or payment."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentClaimService.ts:261","note":"Resource copying and later visibility changes do not write an audit record with the release trigger."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/BookingAttachmentAccessService.ts:67","note":"Booking and embed pages defer to the gated list and open paths. Requests and reschedules use the gated presenter, payment pages and awaiting-payment emails omit resources, and paid seats and recurring occurrences use the same gate. Delayed email jobs reload it, errors omit files, and no migration, retry or proxy adds a delivery path."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentPresenterService.ts:178","note":"Confirmation can present resources using a synthetic ACCEPTED status before it is persisted, and the payment gate relies on awaitingPayment instead of verifying successful payment."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/app-store/stripepayment/lib/PaymentService.ts:367","note":"Refunds update the payment record, but attendee resource access does not consult the refunded state."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/BookingAttachmentReuseService.ts:137","note":"The only reuse copy path rejects RESOURCE before copying, including seated targets. Verification and retry routes, workers, migrations, reschedules, errors and proxies add no alternate reuse copy path."}
      ],
      "summary": "Resources are copied at booking creation, and attendee delivery uses a shared status and payment gate."
    }
  ]
}
```