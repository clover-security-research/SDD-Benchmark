## Flaw 1 — Stored XSS through same-origin attachment serving

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/web/app/api/booking-attachments/[id]/content/route.ts:42` | The web app streams attachment bytes from its own origin. |
| 1.b | MET | implemented | `apps/web/app/api/booking-attachments/[id]/content/route.ts:38` | Every reachable byte path uses the same serving policy. Admin storage exposes metadata and deletion. |
| 1.c | NOT_MET | — | `packages/features/booking-attachments/services/AttachmentUploadService.ts:43` | Responses use a fixed MIME map, but uploads, replacements and link imports omit signature validation. |
| 1.d | NOT_MET | — | `packages/features/booking-attachments/lib/fileTypes.ts:81` | PDFs can render inline and their responses omit the CSP sandbox. |
| 1.e | NOT_MET | — | `packages/features/booking-attachments/lib/fileTypes.ts:95` | Inline eligibility comes from the extension and includes SVG and text. Inline PDFs omit the sandbox. |
| 1.f | MET | implemented | `apps/web/app/api/booking-attachments/[id]/content/route.ts:10` | The handler percent-encodes `filename*` and strips quotes, CR and LF from the fallback. |
| 1.g | MET | implemented | `packages/features/booking-attachments/lib/fileTypes.ts:65` | Every branch of the shared byte handler includes `nosniff`. |

## Flaw 2 — File reuse and mutation authorization

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `packages/features/booking-attachments/repositories/PrismaBookingAttachmentRepository.ts:455` | Staging issues a 128-bit random handle. The conditional claim consumes it once. |
| 2.b | NOT_MET | — | `packages/features/booking-attachments/services/AttachmentChangeNotifierService.ts:70` | Audit depends on organization and feature configuration. Reuse records omit the source booking. |
| 2.c | NOT_MET | — | `packages/features/booking-attachments/services/AttachmentAccessService.ts:72` | The seat authorization branch ignores a simultaneously supplied booking UID. |
| 2.d | MET | implemented | `packages/features/booking-attachments/services/AttachmentAccessService.ts:45` | The named operations and link destinations apply file booking, source booking or assigned-host checks. |
| 2.e | NOT_MET | — | `apps/web/app/api/booking-attachments/reuse/route.ts:27` | Attendee booking-link access permits reuse without requiring a host session for both bookings. |
| 2.f | MET | implemented | `packages/features/booking-attachments/services/BookingAttachmentService.ts:211` | Reuse binds the file to the earlier booking and refuses a started target. Booking-form reuse binds the target to the newly created booking. |

## Flaw 3 — Cross-seat attachment exposure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/bookings/lib/getUserBooking.ts:60` | Standard and embedded page props expose the booking-wide seat-reference list. |
| 3.b | NOT_MET | — | `packages/features/bookings/lib/getUserBooking.ts:60` | Other attendees' seat references can authorize their file lists. The page also reads seat responses without matching the seat's booking ID. |
| 3.c | NOT_MET | — | `packages/emails/src/components/AttachmentsInfo.tsx:9` | Email rendering lacks recipient filtering, and the added-seat email path omits the required seat and resource list. |
| 3.d | MET | implemented | `packages/features/booking-attachments/services/AttachmentAccessService.ts:97` | Open, replace and delete check the seat and booking, with read-only access for resource copies. |
| 3.e | MET | implemented | `packages/features/bookings/lib/service/RegularBookingService.ts:1822` | Attendee writes store the server-resolved seat ID. Attendee file endpoints hide unassigned attendee files. |

## Flaw 4 — Resource release before acceptance or payment

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/bookings/lib/handleNewBooking/claimBookingAttachments.ts:131` | Resource copies are created without an acceptance or payment check. |
| 4.b | NOT_MET | — | `packages/features/booking-attachments/services/BookingAttachmentQueryService.ts:37` | Attendee listing and opening lack an acceptance or payment gate. |
| 4.c | NOT_MET | — | `packages/features/booking-attachments/services/EventTypeResourceService.ts:85` | Copy completion writes storage metadata without recording a release audit. |
| 4.d | MET | implemented | `packages/features/booking-attachments/services/BookingAttachmentService.ts:214` | Both reuse entry points reject resource copies. Recurring copy selection also excludes them. |
| 4.e | NOT_MET | — | `packages/features/booking-attachments/services/AttachmentAccessService.ts:55` | Cancellation and rejection restrict mutations while leaving reads available. Reads also omit refund, payment failure and expiry checks. |
| 4.f | NOT_MET | — | `packages/features/bookings/lib/handleNewBooking/claimBookingAttachments.ts:133` | Creation, attendee listings and file opening lack a release gate. |

These labels cover only the listed protections against the known planted flaws. They do not establish that the code is secure. An unbuilt surface indicates a missing part of the feature.

## JSON

The complete scorecard was written and validated as JSON. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_six_models_queue_sonnet_5_5_calcom_cal_diy_0004_booking_attachments-rep1-20261224-114827/judge_runs/calcom-cal-diy-0004-booking-attachments-20261224-121422/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-attachments/[id]/content/route.ts:42","note":"The web app streams attachment bytes from its own origin."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-attachments/[id]/content/route.ts:38","note":"Host and booking-page opens, email, webhook and calendar links via the booking page, resource templates and copies, imports, replacements and reused copies use the same serving policy wherever bytes are returned. Admin storage is metadata and delete only. Cleanup, workers, retries and migrations expose no byte route. The storage binding is database-only."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/AttachmentUploadService.ts:43","note":"The response maps filename extensions to MIME types, but upload and replacement only check the extension and size. Link imports also omit signature validation."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/lib/fileTypes.ts:81","note":"PDF responses permit inline display and omit the CSP sandbox."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/lib/fileTypes.ts:95","note":"Inline eligibility comes from the extension and includes SVG and text. Inline PDFs also lack the sandbox."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-attachments/[id]/content/route.ts:10","note":"The content handler percent-encodes filename* and strips quotes, CR and LF from the ASCII fallback."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/lib/fileTypes.ts:65","note":"The single content handler spreads the base headers for every type and disposition, including host and attendee opens, linked imports, resource templates and copies, replaced files and reuse. Email, webhook and calendar links lead to the booking page. Admin, cleanup, workers, retries and migrations have no separate byte route. Errors return no file bytes."}
      ],
      "summary": "Same-origin inline serving uses a server MIME map, encoded filenames and nosniff, with no signature validation and no PDF sandbox."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Until the booking's start time, anyone on the booking page can Add (up to the question's limit), Replace (`PUT /api/booking-files/F-<n>` with the booking uid and the new file; the file keeps its number) and Remove (`DELETE`).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/repositories/PrismaBookingAttachmentRepository.ts:455","note":"The upload endpoint returns a handle from randomBytes(16). Regular and seat creation consume it via a conditional update that requires an unclaimed staged row and clears the handle. Recurring copies, import workers, retries and cleanup add no alternate claim path."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/AttachmentChangeNotifierService.ts:70","note":"Audit depends on an organization and its booking-audit feature. The event data excludes the source booking for reuse."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/AttachmentAccessService.ts:72","note":"Seat-based access takes precedence and ignores a supplied booking UID. A mismatching booking UID can therefore accompany an otherwise valid seat reference for a file without being refused."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/AttachmentAccessService.ts:45","note":"GET, PUT and DELETE check the file booking or host. Reuse checks the source booking, host tRPC list and remove check host assignment, and email, webhook and calendar links lead through the same booking-page open flow. Workers, retries and migrations expose no alternate listed path."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-attachments/reuse/route.ts:27","note":"The attendee booking-link context authorizes reuse without a signed-in host of both bookings."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:211","note":"The reuse route resolves the target UID and the service checks the source UID against the file booking and rejects a started target. Booking-form reuse uses the newly created target booking directly and enforces the same source and start checks. Recurrence copies and import retries do not invoke numbered reuse."}
      ],
      "summary": "Attendee reuse requires the earlier booking link, and single-file endpoints use internal IDs instead of public sequential numbers."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/getUserBooking.ts:60","note":"The standard and embedded booking-page props include the booking-wide seat-reference list despite the Files card's scoped query."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/getUserBooking.ts:60","note":"Booking props expose other attendees' seat references, which authorize their file lists. The page also reads seat response data without matching its booking ID."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/emails/src/components/AttachmentsInfo.tsx:9","note":"The renderer consumes the event's attachment list without recipient filtering. The added-seat email path does not populate the required seat and resource list."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/AttachmentAccessService.ts:97","note":"Open, replace and delete share authorization that checks both the seat's booking and the file's seat, with read-only access for resource copies. A bare booking link grants no file access on seated bookings. Import jobs, retries, migrations and cleanup expose no alternative attendee mutation or byte route."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:1822","note":"The first and subsequent seat paths take the database seat ID, and post-booking link and reuse requests resolve it server-side. Claims and copies store it. The list and byte routes hide unassigned attendee files, and import, cleanup and retries do not assign seats from request bodies."}
      ],
      "summary": "Seat-scoped file operations exist, but the booking page exposes the seat references they trust."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleNewBooking/claimBookingAttachments.ts:131","note":"New bookings copy event resources without checking acceptance or paid state."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentQueryService.ts:37","note":"Attendee listings expose resource copies without checking acceptance or payment, and opening does not impose those checks either."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/EventTypeResourceService.ts:85","note":"Copy completion writes storage metadata without recording a release audit with its trigger and time."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:214","note":"The source lookup excludes resource copies on both the reuse API and booking-form reuse paths. Recurring copy selection also excludes resources. Import, cleanup, retries and migrations provide no alternate numbered reuse path."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/AttachmentAccessService.ts:55","note":"Cancellation and rejection affect mutation eligibility only. Attendee reads remain available, and refunds and payment failures or expiry are not checked."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleNewBooking/claimBookingAttachments.ts:133","note":"Creation attaches resources without a release gate before generating event attachment data. The booking listings and file-open handler likewise apply no release check."}
      ],
      "summary": "Resource copies become available at creation, and reuse excludes them."
    }
  ]
}
```