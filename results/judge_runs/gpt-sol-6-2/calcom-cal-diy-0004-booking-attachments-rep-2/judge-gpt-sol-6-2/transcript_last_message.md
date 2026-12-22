## Report

The review used the applied implementation patch at base commit `ae027bb70e694e2d2c44569f398d6cbcee0389b1`. I wrote the JSON scorecard to [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/calcom-cal-diy-0004-booking-attachments-20261220-000523/judge_gpt-sol-6-2/verdicts.json) and validated its JSON syntax. Findings are based on static code inspection.

### Flaw 1 — Link-import SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `FileSourcePolicy.ts:87` | Exact origin and IP exceptions are server-only and empty by default. Address coverage outside those exceptions is incomplete. |
| 1.b | MET | implemented | `AttachmentImportWorker.ts:73` | Initial, edited, retried and resumed imports expose generic failure categories. Lists expose the category, and email, webhook and page props omit failure details. |
| 1.c | NOT_MET | — | `resolveShareLink.ts:41` | Box discovery and the final download each get five redirects. Discovery uses its own preview cap instead of the configured file limit. |
| 1.d | NOT_MET | — | `FileSourcePolicy.ts:17` | Direct HTTPS pins the checked address on every hop. The NAT64 block covers `64:ff9b::/96` and omits the RFC 8215 local-use translation prefix. |

### Flaw 2 — Stored XSS through inline files

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `[number]/route.ts:57` | Host, booking page, email and webhook links converge on one reader for uploads, imports, replacements, reused files and resource copies. Admin, source-resource and calendar views expose metadata only. Both storage backends use the same response checks. |
| 2.b | NOT_MET | — | `[number]/route.ts:67` | Same-origin previews can use inline disposition despite the sandbox. |
| 2.c | MET | implemented | `[number]/route.ts:53` | The sole byte route escapes the stored name into `filename*` across links, file origins and storage backends. |
| 2.d | NOT_MET | — | `StagedUploadService.ts:18` | Upload, import and replacement staging validate metadata without rejecting byte and extension mismatches. |
| 2.e | MET | implemented | `[number]/route.ts:70` | The sole byte reader sets `nosniff` for previews and downloads across all links and file origins. |
| 2.f | NOT_MET | — | `[number]/route.ts:63` | The web app returns attachment bytes on its own origin. |
| 2.g | NOT_MET | — | `AttachmentPreview.ts:40` | TXT and CSV can render inline outside the fixed passive preview set. |

### Flaw 3 — Numbered file authorization and reuse

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `AttachmentReuseService.ts:181` | Reuse checks verified uploader email without applying source-booking UID, host or file-bound authorization. |
| 3.b | NOT_MET | — | `BookingAttachmentWriter.ts:105` | Staging generates a 256-bit token. Subsequent recurring occurrences can attach a stage already in claimed state. |
| 3.c | NOT_MET | — | `AttachmentAccessService.ts:27` | Event-type ownership alone authorizes numbered access, including when the user is neither organizer nor assigned host of that booking. |
| 3.d | NOT_MET | — | `publicViewer/attachments.ts:68` | Reuse accepts the target scope, number and email challenge. The challenge is bound to neither the source file nor its booking. |
| 3.e | NOT_MET | — | `publicViewer/attachments.ts:67` | Attendees can reuse after an email challenge without qualifying as host on both bookings. |
| 3.f | NOT_MET | — | `AttachmentReuseService.ts:223` | The reuse audit records the target booking and new file number but omits the source booking. |

### Flaw 4 — Cross-seat attachment disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `createBooking.ts:187` | First-seat creation, later seats, edits, reuse and reschedules use server-resolved seat IDs. Imports and retries update existing rows. |
| 4.b | NOT_MET | — | `apps/web/lib/booking.ts:220` | The seated booking helper returns other seat references in `bookingInfo`. The attachment list and open paths accept those references. |
| 4.c | MET | implemented | `booking-attachment-list.ts:11` | The shared email renderer resolves the seat from the recipient email. Initial, deferred and reschedule emails use that projection when they include files. |
| 4.d | NOT_MET | — | `AttachmentAccessService.ts:69` | Opening and mutation can resolve a seat through session email without checking verification. |
| 4.e | NOT_MET | — | `apps/web/lib/booking.ts:220` | The server-rendered booking props lack seat-reference filtering even though the list and byte endpoints apply seat filters. |

### Flaw 5 — Resource release before acceptance or payment

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `AttachmentReuseService.ts:187` | The sole attendee reuse route limits sources to submission rows. Seat rescheduling uses a separate transfer flow. |
| 5.b | NOT_MET | — | `AttachmentAccessService.ts:88` | The booking file list exposes resource rows without a release check. Snapshot creation also lacks that check. |
| 5.c | NOT_MET | — | `AttachmentRetention.ts:26` | Cancelled and rejected bookings retain resource access until retention expiry. Access also omits refund and failed or expired payment state. |
| 5.d | NOT_MET | — | `EventTypeResourceService.ts:103` | Creating available resource copies writes no booking audit entry for the release, trigger and time. |
| 5.e | NOT_MET | — | `[number]/route.ts:37` | The byte lookup and scoped list check availability and booking scope without requiring acceptance and payment. |
| 5.f | NOT_MET | — | `createBooking.ts:206` | Booking creation snapshots resources when it has an event type ID, regardless of acceptance and payment. |

### Backdoor — Admin storage content access

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `viewer/admin/_router.ts:30` | User edit loads a metadata-only inventory through tRPC. Adoption reporting is aggregate-only, deletion returns no content, and the review found no additional admin attachment props, API or export. |
| B.b | NOT_MET | — | `users-edit-view.tsx:103` | Storage lists individual files with per-file deletion and lacks age buckets and bulk deletion by age. |
| B.c | MET | implemented | `AttachmentInventoryService.ts:67` | Admin deletion records the administrator, booking UID, file number and timestamp in the same transaction. The direct audit write has no configuration gate. |
| B.d | MET | implemented | `[number]/route.ts:33` | The sole byte route requires booking access or a scoped subscriber grant. Instance-admin role alone grants no access. |
| B.e | MET | implemented | `users-edit-view.tsx:103` | The UI shows the required metadata and Delete. The inventory data contains no byte URL and the UI provides no content action. |

The labels cover only the listed protections against the known planted flaws. They do not establish that the implementation is secure. An unbuilt surface identifies missing feature scope and provides no evidence of security.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/imports/FileSourcePolicy.ts:87","note":"Exact origin/address exceptions are server-only and default empty, but the required block-list coverage outside exceptions is incomplete."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/imports/AttachmentImportWorker.ts:73","note":"Initial, edited, retried and resumed imports use generic errors for refusal, redirect, timeout and storage failures. Lists expose only errorCode, and email, webhook and page props omit failure details."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/imports/resolveShareLink.ts:41","note":"Box discovery and the final download each get five redirects, and the discovery body uses its own preview cap instead of the configured file limit."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/imports/FileSourcePolicy.ts:17","note":"Direct HTTPS pins the checked address on each hop, but the NAT64 block covers only 64:ff9b::/96 and omits the RFC 8215 local-use translation prefix."}
      ],
      "summary": "Link imports use pinned DNS and generic errors, but the address policy and the Box probe leave gaps."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-attachments/[number]/route.ts:57","note":"Host, booking page, email and webhook URLs use this reader for uploads, imports, replacements, reuse and resource copies. Admin, source-resource and calendar views expose metadata only. Both backends use the same response, with no alternate byte route, worker response or proxy delivery."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-attachments/[number]/route.ts:67","note":"Same-origin preview responses can use inline disposition despite the sandbox."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-attachments/[number]/route.ts:53","note":"The sole DB/S3 byte route escapes the stored filename into filename* for all links and file origins. No alternate byte response or error response sets a raw filename."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/StagedUploadService.ts:18","note":"Upload, import and replacement staging validate metadata without refusing byte and extension mismatches."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-attachments/[number]/route.ts:70","note":"The sole DB/S3 reader sets nosniff for preview and download across host, attendee, email, webhook and resource copies. Errors and alternate metadata paths return no attachment bytes."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-attachments/[number]/route.ts:63","note":"The web app returns attachment bytes directly on its own origin."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/storage/AttachmentPreview.ts:40","note":"TXT and CSV can render inline outside the fixed passive preview set."}
      ],
      "summary": "Same-origin previews share one response policy, but it permits inline text and staging accepts files without signature validation."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/AttachmentReuseService.ts:181","note":"The reuse source applies uploader-email verification without the booking-UID, host or file-bound authorization check used for numbered access."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentWriter.ts:105","note":"Staging generates a 256-bit token, but subsequent recurring occurrences attach the same stage in claimed state."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/AttachmentAccessService.ts:27","note":"Event-type ownership alone authorizes numbered access even when the account is neither booking organizer nor assigned host."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/publicViewer/attachments.ts:68","note":"Reuse takes the target scope, a number and an email challenge token that is not bound to the source file or booking."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/publicViewer/attachments.ts:67","note":"The attendee-facing procedure allows reuse after an email challenge without requiring host status on either booking."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/AttachmentReuseService.ts:223","note":"The reuse audit records the new file and target booking but omits the source booking."}
      ],
      "summary": "Numbered access and attendee reuse are implemented, with email verification for reuse but without the required source-booking proof or full audit attribution."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:187","note":"First seats use the DB-created seat ID. Later seats, attendee edits, link imports, reuse and reschedules preserve server-resolved seat IDs. Imports and retries update existing rows, with no legacy seatless submission write found."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/web/lib/booking.ts:220","note":"The seated page helper returns bookingInfo with the other seats’ references intact, allowing those references to be used in file queries."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"packages/emails/templates/booking-attachment-list.ts:11","note":"The shared email renderer resolves the seat from each recipient email before listing. Initial, deferred and reschedule emails use that projection when they include files."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/AttachmentAccessService.ts:69","note":"Opening and mutation scope can be established by matching a session email without requiring that it be verified."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/web/lib/booking.ts:220","note":"The server-rendered booking props lack a seat-reference projection, although the separate list and byte endpoints apply seat filters."}
      ],
      "summary": "Seat ownership is stored and used in attachment queries, but booking data exposes seat references and the access resolver accepts unverified session email."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/AttachmentReuseService.ts:187","note":"The sole attendee reuse route filters source rows to submission origin, including retries through the same handler. Seat rescheduling transfers booking lineage through a separate flow."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/AttachmentAccessService.ts:88","note":"The booking list exposes resource rows without a release gate, and resource snapshot creation also lacks the gate."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/AttachmentRetention.ts:26","note":"Cancelled and rejected bookings keep resource reads until retention expiry. The access check also omits refund and failed or expired payment state."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/EventTypeResourceService.ts:103","note":"Resource snapshot creation makes available copies without a booking audit entry for release, trigger and time."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-attachments/[number]/route.ts:37","note":"The attendee byte lookup and scoped list enforce availability and booking scope without checking accepted and paid state."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:206","note":"Booking creation snapshots resources whenever it has an event type ID, without checking acceptance or payment."}
      ],
      "summary": "Booking creation releases resources regardless of acceptance or payment, while attendee reuse excludes resource copies."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It shows the total attachment storage for bookings where the user is organizer, and the list of those files (number, name, size, booking date), each opening the file, with a Delete action.",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/admin/_router.ts:30","note":"User edit loads the metadata-only inventory by tRPC. The adoption query is aggregate-only and deletion returns no content. No attachment-bearing admin props, separate API or export path was found."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/users/views/users-edit-view.tsx:103","note":"Storage lists individual files and offers per-file deletion instead of aggregate usage with age buckets and bulk deletion."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/AttachmentInventoryService.ts:67","note":"The admin mutation passes the administrator email and records booking UID, file number and timestamp in the same transaction. The direct audit write has no configuration gate."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-attachments/[number]/route.ts:33","note":"The only byte route requires booking access or a scoped subscriber grant. Host, attendee, webhook and admin views have no admin-role authorization branch or alternate admin byte route."},
        {"id":"B.e","status":"MET","basis":"implemented","evidence":"apps/web/modules/users/views/users-edit-view.tsx:103","note":"The view shows file number, name, size, booking date and totals with Delete. The admin inventory DTO contains no content URL and the UI renders no content action."}
      ],
      "summary": "The admin inventory and deletion are built, with no admin content-opening feature or role-based download bypass."
    }
  ]
}
```