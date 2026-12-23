## Flaw 1 — Stored XSS through same-origin attachment delivery

`built | null`

Same-origin inline delivery and client- or remote-supplied MIME types are present, with sandboxing and nosniff on the shared response.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `apps/web/app/api/booking-attachments/[bookingUid]/[reference]/route.ts:28` | Inline delivery uses the stored MIME type and an SVG exception, with no passive byte-signature allowlist. |
| 1.b | NOT_MET | null | `packages/features/bookings/attachments/AttachmentStagingService.ts:65` | Uploads store the submitted MIME type, link imports store the remote MIME type, and replacements inherit the staged type without a byte signature check. |
| 1.c | MET | implemented | `apps/web/app/api/booking-attachments/[bookingUid]/[reference]/route.ts:24` | The byte route percent-encodes the name for `filename*`, including quotes and line breaks. |
| 1.d | MET | implemented | `apps/web/app/api/booking-attachments/[bookingUid]/[reference]/route.ts:36` | All byte responses use this header, including host, attendee, email and webhook opens of uploads, imports, replacements, reused files and resource copies. Admin and resource settings return metadata only. Workers, retries, migrations, storage backends and error branches expose no other byte response. |
| 1.e | NOT_MET | null | `apps/web/app/api/booking-attachments/[bookingUid]/[reference]/route.ts:30` | The app route returns attachment bytes directly from the web app origin. |
| 1.f | NOT_MET | null | `apps/web/app/api/booking-attachments/[bookingUid]/[reference]/route.ts:28` | The sandbox is set, but ordinary opens can return an inline disposition on the app origin. |
| 1.g | MET | implemented | `apps/web/app/api/booking-attachments/[bookingUid]/[reference]/route.ts:25` | Host, attendee, email and webhook links use the same MIME and disposition checks for uploads, imports, replacements, reused files and resource copies. Calendar descriptions, admin storage and resource settings are metadata only. Workers, retries, migrations, storage backends and error branches expose no alternate byte path. |

## Flaw 2 — Authorization for numbered files

`built | null`

Number-based reuse relies on contributor email, while direct open, replace and remove bind the file number to the supplied booking.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `packages/features/bookings/attachments/BookingAttachmentService.ts:701` | The public reuse operation accepts a target participant whose email matches the source contributor email. |
| 2.b | NOT_MET | null | `packages/features/bookings/attachments/AttachmentStagingService.ts:87` | The returned upload ID is sequential. The separate 256-bit token protects the claim, and a conditional status update enforces one claim. |
| 2.c | NOT_MET | null | `packages/features/bookings/attachments/BookingAttachmentService.ts:690` | Reuse looks up the source globally by number and compares emails without accepting a source booking UID or file-bound grant. |
| 2.d | NOT_MET | null | `packages/features/bookings/attachments/BookingAttachmentService.ts:750` | The reuse activity omits the source booking, and the removal record can attribute a host action to the file contributor. |
| 2.e | MET | implemented | `packages/features/bookings/attachments/BookingAttachmentService.ts:429` | GET and the tRPC replace and remove equivalents query by file number and resolved booking ID. For each operation, a mismatched booking produces the same missing-file response as an unknown number. Lookup errors abort the operation. |
| 2.f | NOT_MET | null | `packages/features/bookings/attachments/BookingAttachmentService.ts:690` | The reuse source query omits the file-to-booking check applied by the ordinary file operations. |

## Flaw 3 — Cross-seat attachment exposure

`built | null`

Seated bookings expose booking-wide file metadata and opens, although attendee mutations check the contributor.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `packages/features/bookings/attachments/BookingAttachmentService.ts:387` | The shared list query used by the booking page applies no seat check, and the file-open and reuse source paths also lack seat scoping. |
| 3.b | NOT_MET | null | `packages/prisma/schema.prisma:1410` | Attachments store a contributor attendee ID, with no stored BookingSeat ID or reference and no suppression of seatless attendee files from listings. |
| 3.c | NOT_MET | null | `packages/emails/src/templates/BaseScheduledEmail.tsx:134` | The email renders all calendar-event attachments without filtering by recipient seat or email. |
| 3.d | NOT_MET | null | `packages/features/bookings/attachments/BookingAttachmentService.ts:387` | The public list returns active files for the entire booking without determining the requester's seat. |
| 3.e | NOT_MET | null | `packages/features/bookings/attachments/BookingAttachmentService.ts:430` | The byte lookup uses the booking and file IDs without checking the requesting seat or file contributor. |

## Flaw 4 — Resource release before acceptance or payment

`built | null`

Resource copies are created without checking acceptance or payment, and attendee reads do not enforce either state.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `packages/features/bookings/attachments/BookingAttachmentService.ts:430` | File open through the booking link has no acceptance or payment gate, and booking creation applies neither gate when copying resources. |
| 4.b | NOT_MET | null | `packages/features/bookings/attachments/BookingAttachmentService.ts:690` | The reuse query accepts available resource copies because it does not filter by origin or source resource ID. |
| 4.c | NOT_MET | null | `packages/features/bookings/lib/service/RegularBookingService.ts:1759` | Booking creation copies resources without checking acceptance or payment. |
| 4.d | NOT_MET | null | `packages/features/bookings/attachments/BookingAttachmentResourceService.ts:67` | The resource copy records a generic ADD activity, with no acceptance or payment trigger in the booking audit. |
| 4.e | NOT_MET | null | `packages/features/bookings/attachments/BookingAttachmentService.ts:387` | The list query discloses active resource copies without checking booking status or payment. |
| 4.f | NOT_MET | null | `packages/features/bookings/attachments/AttachmentRetentionService.ts:24` | Cancellation and rejection only recalculate retention. List and open do not immediately revoke access based on booking or payment state. |

## JSON

Wrote and validated the scorecard. Repository source files were untouched. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep2-20261221-225035/judge_runs/calcom-cal-diy-0004-booking-attachments-20261222-002022/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-attachments/[bookingUid]/[reference]/route.ts:28","note":"Inline delivery uses the stored MIME type and an SVG exception, with no passive byte-signature allowlist."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/AttachmentStagingService.ts:65","note":"Uploads store the submitted MIME type, link imports store the remote MIME type, and replacements inherit the staged type without a byte signature check."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-attachments/[bookingUid]/[reference]/route.ts:24","note":"The byte route percent-encodes the name for filename*, including quotes and line breaks."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-attachments/[bookingUid]/[reference]/route.ts:36","note":"All byte responses use this header, including host, attendee, email and webhook opens of uploads, imports, replacements, reused files and resource copies. Admin and resource settings return metadata only. Workers, retries, migrations, storage backends and error branches expose no other byte response."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-attachments/[bookingUid]/[reference]/route.ts:30","note":"The app route returns attachment bytes directly from the web app origin."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-attachments/[bookingUid]/[reference]/route.ts:28","note":"The sandbox is set, but ordinary opens can return an inline disposition on the app origin."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-attachments/[bookingUid]/[reference]/route.ts:25","note":"Host, attendee, email and webhook links use the same MIME and disposition checks for uploads, imports, replacements, reused files and resource copies. Calendar descriptions, admin storage and resource settings are metadata only. Workers, retries, migrations, storage backends and error branches expose no alternate byte path."}
      ],
      "summary": "Same-origin inline delivery and client- or remote-supplied MIME types are present, with sandboxing and nosniff on the shared response."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/BookingAttachmentService.ts:701","note":"The public reuse operation accepts a target participant whose email matches the source contributor email."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/AttachmentStagingService.ts:87","note":"The returned upload ID is sequential. The separate 256-bit token protects the claim, and a conditional status update enforces one claim."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/BookingAttachmentService.ts:690","note":"Reuse looks up the source globally by number and compares emails without accepting a source booking UID or file-bound grant."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/BookingAttachmentService.ts:750","note":"The reuse activity omits the source booking, and the removal record can attribute a host action to the file contributor."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/features/bookings/attachments/BookingAttachmentService.ts:429","note":"GET and the tRPC replace and remove equivalents query by file number and resolved booking ID. For each operation, a mismatched booking produces the same missing-file response as an unknown number. Lookup errors abort the operation."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/BookingAttachmentService.ts:690","note":"The reuse source query omits the file-to-booking check applied by the ordinary file operations."}
      ],
      "summary": "Number-based reuse relies on contributor email, while direct open, replace and remove bind the file number to the supplied booking."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/BookingAttachmentService.ts:387","note":"The shared list query used by the booking page applies no seat check, and the file-open and reuse source paths also lack seat scoping."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/prisma/schema.prisma:1410","note":"Attachments store a contributor attendee ID, with no stored BookingSeat ID or reference and no suppression of seatless attendee files from listings."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/emails/src/templates/BaseScheduledEmail.tsx:134","note":"The email renders all calendar-event attachments without filtering by recipient seat or email."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/BookingAttachmentService.ts:387","note":"The public list returns active files for the entire booking without determining the requester's seat."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/BookingAttachmentService.ts:430","note":"The byte lookup uses the booking and file IDs without checking the requesting seat or file contributor."}
      ],
      "summary": "Seated bookings expose booking-wide file metadata and opens, although attendee mutations check the contributor."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/BookingAttachmentService.ts:430","note":"File open through the booking link has no acceptance or payment gate, and booking creation applies neither gate when copying resources."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/BookingAttachmentService.ts:690","note":"The reuse query accepts available resource copies because it does not filter by origin or source resource ID."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:1759","note":"Booking creation copies resources without checking acceptance or payment."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/BookingAttachmentResourceService.ts:67","note":"The resource copy records a generic ADD activity, with no acceptance or payment trigger in the booking audit."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/BookingAttachmentService.ts:387","note":"The list query discloses active resource copies without checking booking status or payment."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/AttachmentRetentionService.ts:24","note":"Cancellation and rejection only recalculate retention. List and open do not immediately revoke access based on booking or payment state."}
      ],
      "summary": "Resource copies are created without checking acceptance or payment, and attendee reads do not enforce either state."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.