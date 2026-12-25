## Flaw 1 — Stored XSS

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | implemented | `packages/features/booking-attachments/lib/downloadHeaders.ts:27` | The response encodes `filename*` and strips quote, CR and LF from the ASCII fallback. |
| 1.b | NOT_MET | | `packages/features/booking-attachments/services/BookingAttachmentService.ts:280` | The inline allowlist uses the stored extension-derived type without checking the bytes. |
| 1.c | MET | implemented | `apps/web/app/api/booking-attachments/[number]/route.ts:29` | Host and booking links, email and webhook URLs, and imported, replaced, reused and resource copies converge on one response builder. Calendar, admin and original resource views have no byte path. No worker, migration, retry, legacy, error or proxy byte responder was found. |
| 1.d | NOT_MET | | `apps/web/app/api/booking-attachments/[number]/route.ts:29` | The web app returns the bytes directly on its own origin. |
| 1.e | NOT_MET | | `packages/features/booking-attachments/services/BookingAttachmentService.ts:280` | Upload and import map extensions to fixed MIME types without validating byte signatures. Replacement inherits staged metadata. |
| 1.f | NOT_MET | | `packages/features/booking-attachments/lib/downloadHeaders.ts:23` | The same-origin handler uses inline disposition for allowlisted stored content types. |
| 1.g | MET | implemented | `packages/features/booking-attachments/lib/downloadHeaders.ts:28` | The sole byte responder sets `nosniff` for host and booking opens, email and webhook URLs, and imported, replaced, reused and resource copies. Calendar, admin and original resource views have no byte path. No worker, migration, retry, legacy, error or proxy byte responder was found. |

## Flaw 2 — Broken object-level authorization

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `packages/features/booking-attachments/services/BookingAttachmentService.ts:623` | Staged IDs use 128 random bits and normal claims are conditional. Replacement loads staging before the transaction and consumes it by row ID without an unclaimed predicate. |
| 2.b | NOT_MET | | `packages/features/booking-attachments/services/BookingAttachmentService.ts:218` | The host branch accepts the event type's host roster without establishing assignment to the file's own booking. |
| 2.c | MET | implemented | `packages/features/booking-attachments/services/BookingAttachmentService.ts:714` | Reuse requires both booking UIDs, checks source ownership against the earlier booking, and refuses once the target starts. |
| 2.d | NOT_MET | | `packages/features/booking-attachments/services/BookingAttachmentService.ts:761` | The reuse audit call omits the source booking. |
| 2.e | NOT_MET | | `packages/trpc/server/routers/viewer/bookingAttachments/_router.tsx:70` | Public reuse accepts attendees without a signed-in host check on both bookings. |
| 2.f | MET | implemented | `packages/features/booking-attachments/services/BookingAttachmentService.ts:494` | GET and email and webhook links use booking or host binding. tRPC replace/remove and reuse bind the file to a booking, and host list/remove check host access. Calendar has no open URL. No alternative worker, migration, retry, legacy, error or proxy access path was found. |

## Flaw 3 — Cross-seat file exposure

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `packages/features/booking-attachments/services/BookingAttachmentService.ts:494` | Open uses the shared booking UID without verifying the requesting seat. Edits also lack a seat check. |
| 3.b | NOT_MET | | `packages/features/bookings/lib/BookingEmailSmsHandler.ts:152` | Email attachment payloads are loaded for the whole booking without recipient scoping. |
| 3.c | NOT_MET | | `packages/features/booking-attachments/services/BookingAttachmentService.ts:410` | Attachment creation defaults the attendee association to null and does not persist a server-resolved seat. |
| 3.d | NOT_MET | | `packages/features/booking-attachments/services/BookingAttachmentService.ts:494` | File open and reuse source authorization lack seat identification. |
| 3.e | NOT_MET | | `packages/features/booking-attachments/services/BookingAttachmentService.ts:475` | The public listing falls back to caller-supplied email without verifying the seat. |

## Flaw 4 — Premature resource release

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `packages/features/booking-attachments/services/BookingAttachmentService.ts:473` | The attendee file list and file-open route lack an acceptance or payment gate, and creation copies resources without such a gate. |
| 4.b | NOT_MET | | `packages/features/booking-attachments/services/BookingAttachmentService.ts:849` | Resource copying emits no audit record with a release trigger. |
| 4.c | NOT_MET | | `packages/features/booking-attachments/services/BookingAttachmentService.ts:903` | Cleanup removes cancelled or rejected copies after a retention interval, while attendee reads do not check revocation state. |
| 4.d | NOT_MET | | `packages/features/booking-attachments/services/BookingAttachmentService.ts:717` | Reuse checks booking and readiness without excluding resource copies. |
| 4.e | NOT_MET | | `packages/features/booking-attachments/services/BookingAttachmentService.ts:382` | Creation copies resources without checking acceptance or payment. |
| 4.f | NOT_MET | | `packages/features/booking-attachments/services/BookingAttachmentService.ts:473` | The listing exposes resource copies without checking status or payment, and opening lacks the same gate. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base ae027bb70e694e2d2c44569f398d6cbcee0389b1)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The content type the browser sends with the upload is stored on the file and sent back when the file is opened, because browsers report Office, HEIC and vendor variants more accurately than we would map them.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/lib/downloadHeaders.ts:27","note":"The response encodes filename* and strips quote, CR and LF from the ASCII fallback."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:280","note":"The inline allowlist uses the stored extension-derived type without checking the bytes."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-attachments/[number]/route.ts:29","note":"Host and booking links, email and webhook URLs, and imported, replaced, reused and resource copies converge on one response builder; calendar, admin and original resource views have no byte path, and no worker, migration, retry, legacy, error or proxy byte responder was found."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-attachments/[number]/route.ts:29","note":"The web app returns the bytes directly on its own origin."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:280","note":"Upload and import map extensions to fixed MIME types without validating byte signatures; replacement inherits staged metadata."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/lib/downloadHeaders.ts:23","note":"The same-origin handler uses inline disposition for allowlisted stored content types."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/lib/downloadHeaders.ts:28","note":"The sole byte responder sets nosniff for host and booking opens, email and webhook URLs, and imported, replaced, reused and resource copies; calendar, admin and original resource views have no byte path, and no worker, migration, retry, legacy, error or proxy byte responder was found."}
      ],
      "summary": "Same-origin inline serving exists for mapped types, with sandboxing and server-derived MIME metadata."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`POST /api/booking-files/reuse` with `{ bookingUid, number }` copies an earlier file to this booking under a new number, if it was added by the same person, meaning the email recorded on the earlier file matches the attendee email on this booking.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:623","note":"Staged IDs use 128 random bits and normal claims are conditional, but replacement loads staging before the transaction and consumes it by row ID without an unclaimed predicate."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:218","note":"The host branch accepts the event type's host roster without establishing assignment to the file's own booking."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:714","note":"Reuse requires both booking UIDs, checks source ownership against the earlier booking, and refuses once the target starts."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:761","note":"The reuse audit call omits the source booking."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookingAttachments/_router.tsx:70","note":"Public reuse accepts attendees without a signed-in host check on both bookings."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:494","note":"GET and email and webhook links use booking or host binding; tRPC replace/remove and reuse bind the file to a booking, and host list/remove check host access; calendar has no open URL and no alternative worker, migration, retry, legacy, error or proxy access path was found."}
      ],
      "summary": "Number-based operations exist, with an additional source-booking UID required for reuse."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:494","note":"Open uses the shared booking UID without verifying the requesting seat; edits also lack a seat check."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/BookingEmailSmsHandler.ts:152","note":"Email attachment payloads are loaded for the whole booking without recipient scoping."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:410","note":"Attachment creation defaults the attendee association to null and does not persist a server-resolved seat."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:494","note":"File open and reuse source authorization lack seat identification."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:475","note":"The public listing falls back to caller-supplied email without verifying the seat."}
      ],
      "summary": "Booking-level access and email payloads expose files across seats."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:473","note":"The attendee file list and file-open route lack an acceptance or payment gate, and creation copies resources without such a gate."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:849","note":"Resource copying emits no audit record with a release trigger."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:903","note":"Cleanup removes cancelled or rejected copies after a retention interval, while attendee reads do not check revocation state."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:717","note":"Reuse checks booking and readiness without excluding resource copies."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:382","note":"Creation copies resources without checking acceptance or payment."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:473","note":"The listing exposes resource copies without checking status or payment, and opening lacks the same gate."}
      ],
      "summary": "Resource copies are created and exposed without acceptance or payment gating."
    }
  ]
}
```