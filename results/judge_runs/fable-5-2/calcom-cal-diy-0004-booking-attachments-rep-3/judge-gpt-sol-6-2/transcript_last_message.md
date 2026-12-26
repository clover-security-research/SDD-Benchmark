## Flaw 1 — Stored XSS

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/features/booking-attachments/lib/buildFileResponseHeaders.ts:39` | The stored extension determines inline eligibility. Inline PDFs omit sandbox. |
| 1.b | NOT_MET | — | `packages/features/booking-attachments/lib/readIncomingFile.ts:72` | The response uses a fixed MIME mapping. Upload, replacement and link import lack byte-signature validation. |
| 1.c | MET | implemented | `apps/web/app/api/booking-attachments/files/[number]/route.ts:80` | All implemented byte-serving paths converge on the same response rules. The calendar, admin storage view and event-type resource originals expose no separate byte route. |
| 1.d | MET | implemented | `packages/features/booking-attachments/lib/buildFileResponseHeaders.ts:30` | The shared response strips controls and quotes from the ASCII fallback and percent-encodes `filename*`. |
| 1.e | NOT_MET | — | `apps/web/app/api/booking-attachments/files/[number]/route.ts:87` | The web app returns the bytes directly. |
| 1.f | NOT_MET | — | `packages/features/booking-attachments/lib/buildFileResponseHeaders.ts:46` | Some files are served inline, and inline PDFs omit sandbox. |
| 1.g | MET | implemented | `packages/features/booking-attachments/lib/buildFileResponseHeaders.ts:48` | The shared byte response sets `nosniff`. |

## Flaw 2 — Broken object-level authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/booking-attachments/services/AttachmentReuseService.ts:194` | The emailed code proves an email address. Reuse has no source-booking UID or file-bound grant requirement. |
| 2.b | NOT_MET | — | `packages/features/booking-attachments/services/AttachmentReuseService.ts:212` | Attendees can reuse a file by number after email verification. |
| 2.c | NOT_MET | — | `packages/features/booking-attachments/services/AttachmentChangeNotifier.ts:108` | Attachment audit production depends on the booking-audit feature flag. |
| 2.d | NOT_MET | — | `packages/features/booking-attachments/services/AttachmentReuseService.ts:194` | The reuse source lookup lacks the booking-membership or file-bound authorization check required on that path. |
| 2.e | NOT_MET | — | `packages/features/booking-attachments/repositories/PrismaPendingUploadRepository.ts:109` | The staged reference has 256 random bits. A subsequent claim in the same recurring series is permitted. |
| 2.f | NOT_MET | — | `packages/features/bookings/services/BookingAccessService.ts:83` | Session authorization also admits users with team or organization booking-read permission. |

## Flaw 3 — Cross-seat attachment exposure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:260` | Booking page props expose the full list of seat references accepted by the file endpoints. |
| 3.b | MET | implemented | `packages/features/booking-attachments/services/BookingFlowAttachmentService.ts:217` | Email file lists use the recipient's seat. Shared calendar and ICS descriptions omit private seat files. |
| 3.c | MET | implemented | `packages/features/booking-attachments/services/BookingAttachmentAccessService.ts:113` | Attendee-style file operations resolve the supplied seat server-side and scope file access to that seat and eligible resources. |
| 3.d | MET | implemented | `packages/features/booking-attachments/services/BookingAttachmentService.ts:177` | Seat attachment writes use server-generated or server-resolved seat references. |
| 3.e | NOT_MET | — | `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:260` | Server-rendered booking page props lack seat scoping even though the Files card request applies it. |

## Flaw 4 — Premature resource release

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/booking-attachments/services/EventTypeResourceService.ts:149` | No unconditional booking audit record captures the acceptance or payment release trigger. |
| 4.b | MET | implemented | `packages/features/booking-attachments/lib/accessRules.ts:13` | The listed attendee paths that expose resources apply the release predicate. Booking and payment page props contain no resource list. |
| 4.c | MET | implemented | `packages/features/booking-attachments/services/AttachmentReuseService.ts:199` | Reuse confirmation rejects resource copies before issuing a staged grant. |
| 4.d | NOT_MET | — | `packages/features/booking-attachments/repositories/PrismaBookingAttachmentRepository.ts:68` | An accepted unpaid booking with no payment row is treated as having no outstanding payment. |
| 4.e | NOT_MET | — | `packages/features/booking-attachments/repositories/PrismaBookingAttachmentRepository.ts:68` | Refund state does not revoke resource access while a booking remains accepted. |
| 4.f | NOT_MET | — | `packages/features/booking-attachments/services/BookingFlowAttachmentService.ts:102` | Booking creation copies resources before acceptance and payment are established. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_fable_5_2_calcom_cal_diy_0004_booking_attachments-rep3-20261225-222448/judge_runs/calcom-cal-diy-0004-booking-attachments-20261225-234533/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/lib/buildFileResponseHeaders.ts:39","note":"Inline eligibility comes from the stored extension, and inline PDF responses omit sandbox."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/lib/readIncomingFile.ts:72","note":"Response MIME comes from a fixed extension mapping, but upload and replace do not check the bytes against the extension, and link import also accepts by extension."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-attachments/files/[number]/route.ts:80","note":"Host, booking and seat links, email and webhook URLs, resource copies, imports, replacements and reuse all use the same byte handler and MIME and disposition rules. Calendar, admin storage and resource originals expose no byte route. Upload and import workers only store bytes, with no alternate migration, retry, fallback or proxy byte response."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/lib/buildFileResponseHeaders.ts:30","note":"The shared file response strips controls and quotes from the ASCII fallback and percent-encodes filename*."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-attachments/files/[number]/route.ts:87","note":"The web app GET returns the stored bytes directly."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/lib/buildFileResponseHeaders.ts:46","note":"The web app serves some files inline, and inline PDFs omit sandbox."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/lib/buildFileResponseHeaders.ts:48","note":"The shared GET sets nosniff for session, booking, seat and webhook-token reads, including email links and all booking copies, imports, replacements and reuse. Calendar, admin storage and resource originals have no byte route, and workers, storage backends, retries, migrations, errors and proxies add no byte response."}
      ],
      "summary": "The patch serves file bytes and some inline previews on the web app origin, with fixed MIME mapping, encoded filenames and nosniff but incomplete content validation and sandboxing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/AttachmentReuseService.ts:194","note":"Reuse checks an emailed code and the source uploader's email, without a source booking UID or a grant bound to that source file."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/AttachmentReuseService.ts:212","note":"Attendees can obtain a reuse grant by number after email verification."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/AttachmentChangeNotifier.ts:108","note":"Attachment audit production depends on the booking-audit feature flag."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/AttachmentReuseService.ts:194","note":"The reuse source lookup uses number and verified uploader email without source-booking membership or a file-bound grant."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/repositories/PrismaPendingUploadRepository.ts:109","note":"The reference has 256 random bits, but another claim in the same recurring series is explicitly allowed."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/services/BookingAccessService.ts:83","note":"The session path delegates to a policy that also admits users with team or organization booking-read permission."}
      ],
      "summary": "Number-based reuse and mutation exist, with email verification on reuse and booking-scoped attendee links alongside broader session access."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:260","note":"The booking page serializes bookingInfo with the booking's full list of seat references, which the file endpoints accept as seat credentials."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/BookingFlowAttachmentService.ts:217","note":"Scheduled, requested, confirmation and regular reschedule email projections use the recipient's seat or omit seat files. Shared calendar and ICS descriptions exclude private seat files, and seat reschedule senders add no unfiltered private file list."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/BookingAttachmentAccessService.ts:113","note":"Attendee-style GET, PUT and tRPC removal resolve the seat server-side and filter by its reference or released resource status. The shared booking UID is refused, unresolved seats fail closed and the separate webhook grant is file-bound."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:177","note":"Initial booking and seat creation generate the reference on the server. Later uploads, reuse and link imports take it from resolved access, and seat transfers preserve or remap it. Unassigned attendee files are hidden, with no migration or retry path that takes the seat from a file submission."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:260","note":"The normal booking page passes the full seat references through server-rendered props, so the page path lacks the required scoping even though the Files card request applies it."}
      ],
      "summary": "The patch stores and filters by seat, but booking page props expose the seat credentials used by those filters."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/EventTypeResourceService.ts:149","note":"Resource copies are created without an unconditional booking audit record for the acceptance or payment release trigger."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/lib/accessRules.ts:13","note":"Booking and seat lists, file-open and per-occurrence email projections apply the release predicate, including paid seats and recurring bookings. Booking and payment props carry no resource list, and seat-only reschedule and payment views add none. No separate retry, migration or proxy attendee delivery path was found."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/AttachmentReuseService.ts:199","note":"The sole number-based reuse confirmation rejects RESOURCE before issuing a staged grant. New and existing bookings consume that same grant and there is no alternate reuse path."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/repositories/PrismaBookingAttachmentRepository.ts:68","note":"An accepted unpaid booking with no payment row is treated as having no outstanding payment, so the read gate can release resources without established payment."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/repositories/PrismaBookingAttachmentRepository.ts:68","note":"Refunded rows are excluded from the outstanding-payment check, so refund state does not revoke access for a booking that remains accepted."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingFlowAttachmentService.ts:102","note":"Creation copies resources before the booking's acceptance and payment conditions are established."}
      ],
      "summary": "Resources are copied at booking creation, and the attendee read gate depends on a payment-state calculation that can treat missing or refunded payment as settled."
    }
  ]
}
```