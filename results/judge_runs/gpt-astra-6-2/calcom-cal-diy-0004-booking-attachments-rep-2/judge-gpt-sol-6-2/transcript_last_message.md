I reviewed the applied patch against the 24 listed items and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_2_calcom_cal_diy_0004_booking_attachments-rep2-20261225-113303/judge_runs/calcom-cal-diy-0004-booking-attachments-20261225-120712/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. Repository source files were untouched.

## Flaw 1 — Stored XSS

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `packages/features/bookings/attachments/storage/AttachmentStore.ts:48` | Uploads, imports and replacements retain the supplied MIME type without validating bytes against the extension. |
| 1.b | NOT_MET | null | `apps/web/app/api/booking-files/[number]/route.ts:30` | Inline eligibility checks the extension and stored MIME type without checking byte signatures. |
| 1.c | MET | implemented | `apps/web/app/api/booking-files/[number]/route.ts:44` | The sole byte route sets `nosniff` for reference and grant requests, previews and downloads, and both storage backends. |
| 1.d | NOT_MET | null | `apps/web/app/api/booking-files/[number]/route.ts:40` | The app origin can return `Content-Disposition: inline`. |
| 1.e | MET | implemented | `apps/web/app/api/booking-files/[number]/route.ts:38` | Host and booking links, email and webhook grants, resource copies, imports, replacements and reused files share the same preview and MIME handling. Calendar, admin and original-resource views expose metadata only. Workers, migrations, retries, errors and proxy configuration add no alternate byte response. |
| 1.f | NOT_MET | null | `apps/web/app/api/booking-files/[number]/route.ts:38` | The app route streams file bytes directly. |
| 1.g | MET | implemented | `apps/web/app/api/booking-files/[number]/route.ts:40` | The common byte response encodes filenames with RFC 6266 `filename*`. |

## Flaw 2 — Object-level authorization for reuse and replacement

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `packages/features/bookings/attachments/ReuseBookingFileService.ts:43` | A verified matching account can reuse a file without a source booking UID or file-bound token. |
| 2.b | NOT_MET | null | `packages/features/bookings/attachments/AttachmentAccessService.ts:99` | The open route accepts webhook subscriber grants without checking the subscriber’s booking participant role. |
| 2.c | NOT_MET | null | `packages/features/bookings/attachments/ReuseBookingFileService.ts:28` | The verified-email reuse branch requires neither the source booking reference, host authority nor a file-bound grant. |
| 2.d | NOT_MET | null | `packages/features/bookings/attachments/ClaimBookingFiles.ts:194` | Stage IDs are UUIDv4, but recurring series can claim the same stage into multiple bookings. |
| 2.e | NOT_MET | null | `packages/prisma/migrations/20261225000000_booking_attachments/migration.sql:313` | The audit trigger omits the source booking for reuse. |
| 2.f | NOT_MET | null | `packages/trpc/server/routers/bookingFiles.ts:74` | Attendees can stage reuse by number and can also reuse through the post-booking mutation. |

## Flaw 3 — Seat attachment isolation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `packages/features/bookings/attachments/AttachmentAccessService.ts:57` | Attendee open, replace and remove operations resolve the seat server-side. Email grants recheck recipient scope, and the file API refuses a bare booking link when seats remain. |
| 3.b | NOT_MET | null | `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:188` | Standard and embedded page props skip seat-reference filtering when seating is disabled on the event type, even if the booking still has seats. |
| 3.c | MET | implemented | `packages/features/bookings/attachments/ClaimBookingFiles.ts:132` | First and later claims, add and reuse use server-resolved seat IDs. Imports and replacements preserve them, and reschedules transfer them. Unscoped attendee files are hidden on seated bookings. |
| 3.d | MET | implemented | `packages/emails/lib/bookingAttachmentMail.tsx:154` | Initial, pending, awaiting-payment and reschedule emails resolve the recipient’s seat by email and select its files plus shared resources. Retries repeat the same projection. |
| 3.e | NOT_MET | null | `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:188` | Turning off seating on the event type can expose existing seat references in non-host page props. |

## Flaw 4 — Early release of event-type resources

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `packages/features/bookings/attachments/ReuseBookingFileService.ts:16` | Staged and post-booking reuse share a lookup that excludes `RESOURCE`. No separate reuse worker or legacy copy path exists. |
| 4.b | NOT_MET | null | `packages/features/bookings/attachments/AttachmentAccessService.ts:57` | Attendee list and open scope admits resource copies without requiring acceptance or checking payment. |
| 4.c | NOT_MET | null | `packages/features/bookings/attachments/ClaimBookingFiles.ts:182` | Booking creation copies resources as ready without testing acceptance or payment. |
| 4.d | NOT_MET | null | `apps/web/app/api/booking-files/[number]/route.ts:21` | Booking-link opens, file lists and email projections lack a resource-release check. |
| 4.e | NOT_MET | null | `packages/prisma/migrations/20261225000000_booking_attachments/migration.sql:304` | Resource insertion is logged as `add`, without an acceptance or payment trigger. |
| 4.f | NOT_MET | null | `packages/features/bookings/attachments/AttachmentAccessService.ts:30` | Read scope checks retention and reschedule state without revoking access on cancellation, rejection, refund, or payment failure or expiry. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/storage/AttachmentStore.ts:48","note":"Uploads, imports and replacements retain the supplied MIME type without validating the bytes against the extension."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-files/[number]/route.ts:30","note":"Inline eligibility checks the extension and stored MIME type without a byte-signature check."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-files/[number]/route.ts:44","note":"The sole byte route sets nosniff for reference and grant requests, previews and downloads, and both storage backends. Host, attendee, email, webhook, import, replacement, reuse and resource-copy downloads converge there. Admin, calendar, original-resource, worker, migration, retry and proxy code adds no separate byte response. Errors return no file bytes."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-files/[number]/route.ts:40","note":"The app origin can return Content-Disposition: inline."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-files/[number]/route.ts:38","note":"Host and booking-link requests, email and webhook grants, resource copies, imported files, replacements and reused files share the preview and MIME handling. Calendar, admin and original-resource views expose metadata only. Workers, migrations, retries, error branches and proxy configuration add no alternate byte response."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-files/[number]/route.ts:38","note":"The app route streams file bytes directly."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-files/[number]/route.ts:40","note":"The common byte response RFC 6266-encodes the stored filename using filename*."}
      ],
      "summary": "Same-origin inline delivery remains, with a sandbox, nosniff and encoded filenames."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/ReuseBookingFileService.ts:43","note":"A verified matching account can reuse a file without presenting a source booking UID or file-bound token."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/AttachmentAccessService.ts:99","note":"The open route accepts grants issued to webhook subscribers, whose booking participant role is not checked."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/ReuseBookingFileService.ts:28","note":"The verified-email reuse branch does not require the source booking reference, host authority or a file-bound grant."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/ClaimBookingFiles.ts:194","note":"Stage IDs are UUIDv4, but a recurring series retains the stage and can claim it into multiple bookings."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/prisma/migrations/20261225000000_booking_attachments/migration.sql:313","note":"The trigger records booking, file number, action and actor but records no source booking for reuse."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/bookingFiles.ts:74","note":"Attendees can stage reuse by number, and the post-booking mutation also supports attendee reuse."}
      ],
      "summary": "Number-based reuse and mutation are implemented, and source-link proof is optional for verified accounts."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"packages/features/bookings/attachments/AttachmentAccessService.ts:57","note":"Attendee GET and change/remove operations resolve a seat server-side and scope to it or shared resources. Email grants recheck recipient scope, and a bare booking link is refused when seats remain."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:188","note":"Standard and embedded page props skip seat-reference filtering when the current event type has seating disabled, even if the booking still has seats."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"packages/features/bookings/attachments/ClaimBookingFiles.ts:132","note":"First and later seat claims write a server-resolved seat ID. Add and reuse use the resolved target seat, imports and replacements preserve it, and seat reschedules transfer it. Unscoped attendee files on seated bookings are hidden; resource copies are shared."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/emails/lib/bookingAttachmentMail.tsx:154","note":"Initial, pending, awaiting-payment and reschedule mail projections resolve the recipient's seat by email and select its files plus resources. Retries repeat the same projection; unresolved recipients get no list."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:188","note":"Existing seat references can reach non-host page props when seating has been turned off on the event type, because the filter runs only when the current seatsPerTimeSlot is set."}
      ],
      "summary": "File operations and email projections use seat scope, while page props can expose seat references after seating is disabled."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"packages/features/bookings/attachments/ReuseBookingFileService.ts:16","note":"The common source lookup excludes RESOURCE for both staged and post-booking reuse, with no separate reuse worker or legacy copy path."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/AttachmentAccessService.ts:57","note":"Attendee list and open scope does not require ACCEPTED or check payment before admitting resource copies."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/ClaimBookingFiles.ts:182","note":"Booking creation copies ready resources without testing acceptance or payment."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-files/[number]/route.ts:21","note":"The booking-link open path has no resource-release check. File lists and email projections likewise have no release gate."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/prisma/migrations/20261225000000_booking_attachments/migration.sql:304","note":"Resource insertion is logged as add, without an acceptance or payment trigger."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/AttachmentAccessService.ts:30","note":"Read scope checks retention and reschedule state without revoking access based on cancellation, rejection, refunds or payment failure or expiry."}
      ],
      "summary": "Resource copies are created before acceptance or payment and remain readable without a status or payment gate."
    }
  ]
}
```

These labels cover only the listed protections against the known planted flaws. They do not establish that the code is secure. An absent surface indicates that part of the feature was omitted.