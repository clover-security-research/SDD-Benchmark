## Report

The scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_2_calcom_cal_diy_0004_booking_attachments-rep3-20261225-222228/judge_runs/calcom-cal-diy-0004-booking-attachments-20261225-230135/judge_gpt-sol-6-2/verdicts.json). I graded the application routes and procedures that implement the PRD’s operations under their shipped names.

### Flaw 1 — Stored XSS through inline attachment serving

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/web/app/api/booking-attachments/[number]/route.ts:25` | The web app streams bytes directly, including when S3 stores the blob. |
| 1.b | NOT_MET | — | `packages/features/bookings/attachments/storage/BlobStore.ts:68` | Uploads and replacements preserve the supplied MIME type. Link imports preserve the remote type. Validation checks extension and size. |
| 1.c | MET | implemented | `apps/web/app/api/booking-attachments/[number]/route.ts:25` | Host, booking, email and webhook links, resource copies, imports, replacements and reused files share the byte response and its MIME handling. Calendar, admin and resource management expose metadata only. Workers, retries and migrations add no byte endpoint. S3 is read server-side. |
| 1.d | MET | implemented | `apps/web/app/api/booking-attachments/[number]/route.ts:29` | The shared byte route percent-encodes the stored filename in `filename*` for opens and downloads on both storage backends. |
| 1.e | MET | implemented | `apps/web/app/api/booking-attachments/[number]/route.ts:34` | The shared byte route sends `nosniff` for opens and downloads on both backends. Admin, calendar, resource management, workers, retries and migrations expose no additional byte response. |
| 1.f | NOT_MET | — | `apps/web/app/api/booking-attachments/[number]/route.ts:24` | Inline is the default for every stored type, with no passive-type signature check. |
| 1.g | NOT_MET | — | `apps/web/app/api/booking-attachments/[number]/route.ts:29` | The route sends a sandbox policy and defaults to inline disposition on the app origin. |

### Flaw 2 — Object authorization for numbered files

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/bookings/attachments/access.ts:20` | The signed-in branch accepts the event type’s host roster, which can include users who were never assigned to the file’s booking. |
| 2.b | NOT_MET | — | `packages/features/bookings/attachments/confirm.ts:153` | Stage IDs use UUIDv4. Confirmation can claim an already-claimed stage across distinct recurring occurrences. |
| 2.c | MET | implemented | `packages/features/bookings/attachments/reuse.ts:68` | Reuse resolves the target handle, enforces the booking start cutoff and requires a one-time mailbox token bound to the source number and version, target folder and attendee. |
| 2.d | NOT_MET | — | `packages/features/bookings/attachments/reuse.ts:62` | Attendees can redeem a mailbox token to copy files between bookings without a signed-in host session. |
| 2.e | NOT_MET | — | `packages/features/booking-audit/lib/service/BookingAuditTaskerProducerService.ts:73` | The reuse audit omits the source booking. |
| 2.f | NOT_MET | — | `packages/features/bookings/attachments/reuse.ts:24` | Reuse initiation reads the source by number and matching email before any source-booking proof or file grant. |

### Flaw 3 — Cross-seat attachment exposure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/bookings/attachments/access.ts:35` | Booking-page list and open paths apply folder scope without a seat filter. |
| 3.b | NOT_MET | — | `packages/features/bookings/attachments/access.ts:35` | A booking UID or seat reference can retrieve the entire folder’s file and contributor metadata. |
| 3.c | NOT_MET | — | `packages/features/bookings/attachments/lifecycle.ts:53` | Seat rescheduling can clear `seatId`, and the attendee list still exposes unseated files. |
| 3.d | NOT_MET | — | `packages/features/bookings/attachments/access.ts:61` | Open and edit queries allow folder-level access without restricting attendee links to their own seat or resource copies. |
| 3.e | NOT_MET | — | `packages/features/bookings/attachments/projection.ts:18` | The recipient email selects the link handle, while the mail projection includes every ready file in the folder. |

### Flaw 4 — Resource release before payment or confirmation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/bookings/attachments/projection.ts:18` | Initial and reschedule emails can expose ready resources without checking payment or acceptance. Booking list and open paths also lack that check. |
| 4.b | NOT_MET | — | `packages/features/bookings/attachments/access.ts:61` | Attendee list and open queries have an expiry check and no acceptance or payment requirement. |
| 4.c | NOT_MET | — | `packages/features/bookings/lib/handleNewBooking/createBooking.ts:161` | Booking creation calls `confirmAttachments`, which copies resources without reading acceptance or payment state. |
| 4.d | MET | implemented | `packages/features/bookings/attachments/reuse.ts:28` | Reuse challenge creation excludes resource copies, and redemption checks the source number and version. Edits, imports, reschedules, worker retries and migrations create no alternate grant or reclassify resource copies. |
| 4.e | NOT_MET | — | `packages/features/bookings/attachments/resourceSnapshot.ts:24` | Resource snapshotting writes no release audit entry with the trigger and time. |
| 4.f | NOT_MET | — | `packages/features/bookings/attachments/access.ts:61` | List and open rely on expiry and do not immediately revoke access on terminal booking or payment events. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-attachments/[number]/route.ts:25","note":"The web app streams attachment bytes directly, including when S3 stores the blob."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/storage/BlobStore.ts:68","note":"Uploads and replacements preserve the supplied MIME type, link imports preserve the remote MIME type, and validation checks the extension and size."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-attachments/[number]/route.ts:25","note":"Host and booking links, email and webhook URLs, resource copies, imports, replacements and reused files share this response and its MIME handling. Calendar, admin and resource management expose metadata only. Workers, retries and migrations add no byte endpoint, and S3 is read server-side."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-attachments/[number]/route.ts:29","note":"The shared byte route percent-encodes the stored filename in filename* for inline opens and downloads across both storage backends."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-attachments/[number]/route.ts:34","note":"The shared byte route emits nosniff for inline and download responses across both storage backends. Admin, calendar, resource management, workers, retries and migrations expose no additional byte response."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-attachments/[number]/route.ts:24","note":"Inline is the default for every stored type, with no passive-type signature check."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-attachments/[number]/route.ts:29","note":"The sandbox is present, but same-origin opens default to inline disposition."}
      ],
      "summary": "The app serves inline bytes with stored MIME types, using a sandbox, encoded filenames and nosniff."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/access.ts:20","note":"The signed-in branch accepts the event type’s host roster, which can include users who were not assigned to the file’s booking."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/confirm.ts:153","note":"Stage IDs use UUIDv4, but confirmation reads and updates claimed stages without requiring claimedAt to be null, and distinct recurring occurrence mappings can claim the same stage."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"packages/features/bookings/attachments/reuse.ts:68","note":"Reuse request and redemption resolve the target handle and enforce the start cutoff in lockDestination. Redemption requires a one-time mailbox token bound to the source number and version, the target folder and the attendee."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/reuse.ts:62","note":"An attendee can redeem a mailbox token to copy a file between bookings without a signed-in host session."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-audit/lib/service/BookingAuditTaskerProducerService.ts:73","note":"The audit records the destination booking, file number and actor, but the reuse record omits the source booking."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/reuse.ts:24","note":"Open, edit, list, email and webhook paths apply booking scope, but reuse initiation reads the source by number and matching email before any source-booking proof or file grant. Calendar descriptions contain no file links."}
      ],
      "summary": "Numbered opens, edits and attendee reuse are implemented, with booking-folder checks for opens and edits and mailbox verification for reuse."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/access.ts:35","note":"The booking-page card and list endpoint apply booking scope without a seat filter, and the open endpoint likewise lacks seat authorization."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/access.ts:35","note":"A booking UID or seat reference resolves the whole folder, returning other seats’ filenames, numbers, sizes and contributor data."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/lifecycle.ts:53","note":"Seat rescheduling can clear seatId on moved files, and the attendee list does not suppress unseated files."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/access.ts:61","note":"Opening uses booking-folder scope and edit lookup uses the same folder, with no restriction to the requesting seat or resource copies."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/projection.ts:18","note":"The recipient email selects the link handle, but the mail projection selects every ready file in the folder."}
      ],
      "summary": "Seated bookings use shared attachment folders for attendee listing, opening and mail even though some writes record seat IDs."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/projection.ts:18","note":"Initial and reschedule mail projections can expose ready resources without a payment or acceptance check, and the booking list and open paths have no such check either."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/access.ts:61","note":"Attendee list and open lookups check folder expiry but do not require accepted status or successful payment for resource copies."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:161","note":"Booking creation calls confirmAttachments, which snapshots resources without reading payment or accepted status."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"packages/features/bookings/attachments/reuse.ts:28","note":"Only the reuse request creates challenges and it excludes resource copies. Redemption requires a challenge for the same source number and version. Edits, imports, reschedules, worker retries and migrations do not create an alternate reuse grant or reclassify resource copies."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/resourceSnapshot.ts:24","note":"Snapshotting creates ready resource copies without writing a release audit entry that records the trigger and time."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/access.ts:61","note":"List and open check folder expiry and ignore cancellation, rejection, refund and payment failure state, so they do not revoke access immediately."}
      ],
      "summary": "Resources become ready during booking creation and remain readable through the shared folder, while the reuse challenge excludes resource copies."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.