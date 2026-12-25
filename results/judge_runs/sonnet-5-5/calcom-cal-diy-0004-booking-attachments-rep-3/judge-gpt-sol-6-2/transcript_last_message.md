## Report

### Flaw 1 · Stored XSS in attachment serving

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `packages/features/booking-attachments/lib/serveHeaders.ts:29` | The shared byte handler sends `nosniff`. |
| 1.b | NOT_MET | — | `packages/features/booking-attachments/lib/serveHeaders.ts:20` | Inline eligibility uses the extension and declared MIME without checking the file signature or enforcing the specified passive allowlist. |
| 1.c | MET | implemented | `apps/web/app/api/booking-attachments/[number]/file/route.ts:56` | Host, booking-page, email and webhook opens share the classifier across file sources. Calendar, admin and original-resource management return no file bytes. |
| 1.d | NOT_MET | — | `packages/features/booking-attachments/lib/serveHeaders.ts:26` | Eligible same-origin responses use inline disposition. |
| 1.e | NOT_MET | — | `apps/web/app/api/booking-attachments/[number]/file/route.ts:62` | The web app streams file bytes directly. |
| 1.f | MET | implemented | `packages/features/booking-attachments/lib/serveHeaders.ts:26` | The byte handler encodes the filename using `filename*`. |
| 1.g | NOT_MET | — | `packages/features/booking-attachments/services/AttachmentValidationService.ts:26` | Validation uses metadata and size. Imports retain the upstream MIME and replacement inherits staged metadata. |

### Flaw 2 · Booking authorization for numbered files

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/prisma/schema.prisma:2886` | The database claims each staged row once, but the returned CUID lacks the required 122 CSPRNG bits. |
| 2.b | MET | implemented | `packages/features/booking-attachments/services/AttachmentAccessService.ts:65` | Open, replace and remove look up the file within the resolved booking. Foreign and unknown numbers miss the same lookup. |
| 2.c | NOT_MET | — | `packages/features/booking-attachments/services/AttachmentChangeNotifier.ts:98` | Audit recording depends on organization and feature checks, and the record omits the reuse source booking. |
| 2.d | MET | implemented | `packages/features/booking-attachments/services/BookingAttachmentService.ts:357` | The open, mutation, listing and reuse paths bind access to a booking. Email and webhook links use the checked route. Calendar descriptions carry no file links. |
| 2.e | NOT_MET | — | `apps/web/app/api/booking-attachments/reuse/route.ts:39` | The attendee reuse endpoint accepts booking-link access without a signed-in host check for both bookings. |
| 2.f | NOT_MET | — | `packages/features/booking-attachments/services/BookingAttachmentService.ts:324` | Booking-submit reuse bypasses the target UID and start-time check used for post-booking reuse. |

### Flaw 3 · File isolation between seats

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/lib/CalEventParser.ts:622` | The seat confirmation's text description prefers the full host list over the recipient's filtered list. |
| 3.b | NOT_MET | — | `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:260` | Booking props expose other seats' references, which the list and open handlers accept. |
| 3.c | NOT_MET | — | `packages/features/booking-attachments/services/AttachmentAccessService.ts:62` | The file check compares uploader email. REST reuse can store a booking attendee's email under a different resolved seat. |
| 3.d | NOT_MET | — | `packages/features/booking-attachments/services/BookingAttachmentService.ts:198` | Host additions can have a null seat, and attendee visibility does not exclude non-resource rows with no seat. |
| 3.e | NOT_MET | — | `packages/features/booking-attachments/services/BookingAttachmentService.ts:361` | Reuse lacks source-seat verification, and booking and embed props retain other seats' references. |

### Flaw 4 · Resource release before acceptance or payment

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/booking-attachments/services/AttachmentAccessService.ts:59` | Resource reads lack an immediate lifecycle or payment revocation check. |
| 4.b | NOT_MET | — | `packages/features/booking-attachments/services/EventTypeResourceService.ts:114` | Resource copying emits no release audit record. |
| 4.c | NOT_MET | — | `packages/features/booking-attachments/services/BookingAttachmentService.ts:128` | Booking creation copies resources without checking acceptance or payment. |
| 4.d | NOT_MET | — | `apps/web/app/api/booking-attachments/[number]/file/route.ts:46` | The attendee byte route checks access and readiness without a resource release gate. The copy path also lacks a gate. |
| 4.e | NOT_MET | — | `packages/features/booking-attachments/services/BookingAttachmentService.ts:55` | Listing and opening resource copies do not require acceptance and payment. |
| 4.f | MET | implemented | `packages/features/booking-attachments/services/BookingAttachmentService.ts:363` | REST, tRPC and booking-submit numbered reuse reject resource copies before copying. |

These labels identify which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the implementation is secure. An unbuilt surface indicates a missing part of the feature and is not evidence of security.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/lib/serveHeaders.ts:29","note":"Host, booking-page, email, and webhook opens for uploads, imports, replacements, reuse and resource copies share this header. Calendar, admin, original-resource management, workers, migrations, retries, storage backends and error paths add no byte response."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/lib/serveHeaders.ts:20","note":"Inline eligibility uses extension and declared MIME, without byte signatures or the required passive allowlist."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-attachments/[number]/file/route.ts:56","note":"Host, booking-page, email and webhook opens for uploaded, imported, replaced, reused and resource-copy files share one serving classifier. Calendar, admin and original-resource management serve no file bytes, and workers, storage and errors provide no alternate byte route."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/lib/serveHeaders.ts:26","note":"Eligible same-origin files return inline disposition."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-attachments/[number]/file/route.ts:62","note":"The web app streams the bytes directly."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/lib/serveHeaders.ts:26","note":"The sole byte handler sends an encoded filename* for every disposition."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/AttachmentValidationService.ts:26","note":"Validation receives only filename, declared type and size. Imports retain the upstream MIME, and replacement inherits staged metadata."}
      ],
      "summary": "The app streams attachments from one same-origin handler with sandboxing and filename encoding, while inline eligibility uses declared metadata."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/prisma/schema.prisma:2886","note":"Staging returns a CUID without the required 122 CSPRNG bits, although the guarded database update claims the row once."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/AttachmentAccessService.ts:65","note":"GET and tRPC replace and remove resolve the supplied booking and look up the number within it. A foreign number and an unknown number miss the same lookup, and errors prevent the operation."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/AttachmentChangeNotifier.ts:98","note":"Auditing is skipped without an organization, gated by a feature check, and omits the reuse source booking."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:357","note":"GET and its email and webhook links, tRPC replace, remove and listing, and REST, tRPC and booking-submit reuse all bind numbered access or listing to a booking. Calendar descriptions carry numbers and names without file links."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-attachments/reuse/route.ts:39","note":"The attendee reuse endpoint resolves booking-link access without requiring a signed-in host of both bookings."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:324","note":"Post-booking reuse checks the target UID and start time, but booking-submit reuse passes a new booking ID and bypasses that target check."}
      ],
      "summary": "Numbered access is scoped by booking, while staging entropy and mandatory audit coverage fall short and attendees can still reuse files."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/lib/CalEventParser.ts:622","note":"Seat confirmation text uses the rich description, which prefers the full host attachment list over the recipient's filtered list."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:260","note":"Serialized bookingInfo includes other seats' references, which resolve in the listing and open handlers."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/AttachmentAccessService.ts:62","note":"Authorization compares uploader email instead of the stored seat. REST reuse can store a booking attendee's email under a different resolved seat."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:198","note":"Host additions on seated bookings can store a null seat, and attendee visibility has no guard against a non-resource row with no seat."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:361","note":"Reuse checks source booking UID and uploader email without proving the source seat. Booking and embed props also retain other seat references."}
      ],
      "summary": "Seat-aware access exists, but booking props expose seat references and recipient-facing email and file paths still cross seat boundaries."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/AttachmentAccessService.ts:59","note":"Read authorization has no lifecycle or payment revocation check. Booking status only limits mutations and retention is delayed."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/EventTypeResourceService.ts:114","note":"The copy loop emits no booking audit record for release, trigger or time."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:128","note":"The creation path copies resources with no acceptance or payment predicate."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-attachments/[number]/file/route.ts:46","note":"The attendee byte route checks access and readiness without a resource release gate, and the creation path has no gated copy either."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:55","note":"Listing exposes viewable resource copies without requiring ACCEPTED or paid, and the byte handler uses the same visibility rule."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:363","note":"REST, tRPC and booking-submit numbered reuse all reach prepareReuse, which rejects RESOURCE rows before copying."}
      ],
      "summary": "Resources are copied during booking creation without a payment or acceptance gate, and numbered reuse explicitly rejects resource copies."
    }
  ]
}
```