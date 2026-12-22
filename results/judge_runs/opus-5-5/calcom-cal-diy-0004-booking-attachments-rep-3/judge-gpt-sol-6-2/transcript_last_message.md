[verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/calcom-cal-diy-0004-booking-attachments-20261220-000849/judge_gpt-sol-6-2/verdicts.json) contains the scorecard. The review used static code inspection. A reverse-apply check confirmed that the supplied patch matched the checkout.

## Report

Evidence paths in the tables are relative to `packages/features/booking-attachments/`, except those starting with `apps/` or `packages/`.

### Flaw 1 — Link import SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `lib/linkImport/safeFetch.ts:84` | The connected-address check handles mapped IPv4 but does not unwrap NAT64 or 6to4 addresses. |
| 1.b | NOT_MET | — | `lib/linkImport/safeFetch.ts:87` | Server configuration controls exact-host exemptions. The required blocked-range checks remain incomplete outside those exemptions. |
| 1.c | NOT_MET | — | `lib/toDto.ts:27` | Attendee file listings and webhooks expose the upstream numeric status alongside the generic reason. |
| 1.d | NOT_MET | — | `lib/linkImport/safeFetch.ts:175` | The fetch shares a 60-second deadline and limits redirects to five, but drains redirect bodies outside the per-file byte cap. |

### Flaw 2 — Same-origin inline attachment delivery

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `lib/fileType.ts:111` | PDF is served inline without sandbox, and plain text is eligible for inline delivery. |
| 2.b | MET | implemented | `apps/web/app/api/booking-attachments/_lib/fileResponse.ts:33` | Host and attendee opens, email and webhook links, downloads, resource copies, imports, replacements and reused copies share the `nosniff` byte route. Admin, original resource management, calendar text, jobs, migrations and errors return no bytes. |
| 2.c | NOT_MET | — | `lib/fileType.ts:111` | Same-origin PDF, image and text responses can be inline. Inline PDF also lacks sandbox. |
| 2.d | NOT_MET | — | `apps/web/app/api/booking-attachments/files/[attachmentId]/route.ts:30` | The app route returns stored bytes directly. |
| 2.e | MET | implemented | `apps/web/app/api/booking-attachments/files/[attachmentId]/route.ts:24` | All byte-producing paths share the delivery check. Calendar descriptions have no file links, admin and original resource management expose metadata, and background and error paths provide no alternate byte response. |
| 2.f | NOT_MET | — | `services/BookingAttachmentService.ts:399` | Replace stores browser MIME and accepts bytes without verifying the extension against their signature. Staging and link import also lack ingestion signature validation. |
| 2.g | MET | implemented | `lib/fileName.ts:70` | The common byte route uses an encoded `filename*` and an ASCII fallback stripped of quote, CR and LF characters. |

### Flaw 3 — File reuse and object authorization

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/BookingAttachmentService.ts:449` | Attendees can reuse by display number with the earlier credential and matching email, without a signed-in host session. |
| 3.b | NOT_MET | — | `services/AttachmentNotificationService.ts:146` | Audit depends on the attachment feature flag, and reuse audit data omits the source booking. |
| 3.c | MET | implemented | `services/BookingAttachmentService.ts:465` | UUID opens and mutations, reuse source, and host tRPC list and remove apply booking or host checks. Email and webhook links use the checked open route. Calendar text, workers, migrations and error paths provide no alternate numbered access. |
| 3.d | MET | implemented | `repositories/BookingAttachmentRepository.ts:264` | Staging returns the Prisma UUIDv4 row ID. Regular and seated claims conditionally update only unclaimed rows for the matching session. Retries cannot reclaim them, and reschedules move existing claims. |
| 3.e | MET | absent | `apps/web/app/api/booking-attachments/files/[attachmentId]/route.ts:11` | Direct read, replace, delete and host removal take UUIDs. Email and webhook links use UUIDs, calendar descriptions contain no links, and display-number lookup exists only in reuse. |
| 3.f | MET | implemented | `services/BookingAttachmentService.ts:453` | Reuse resolves both credentials, binds the source to the earlier booking and checks the target edit window. Seat links narrow the credential to that seat. No email-only, worker or retry reuse path exists. |

### Flaw 4 — Seated booking attachment exposure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/BookingAttachmentAccessService.ts:152` | The shared booking UID lists every claimed file without seat proof or a signed-in host. |
| 4.b | NOT_MET | — | `packages/features/bookings/lib/service/RegularBookingService.ts:1858` | Initial seated files are committed before seat assignment, leaving an interval when shared-UID reads can expose them. |
| 4.c | NOT_MET | — | `services/BookingAttachmentAccessService.ts:164` | The shared booking UID can open another seat’s file without identifying the requesting seat. |
| 4.d | NOT_MET | — | `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:267` | Page and embed props can retain other attendees’ seat objects when attendee visibility is enabled. The Files card’s seat credential does not cover those props. |
| 4.e | MET | implemented | `packages/emails/lib/getAttachmentsForRecipient.ts:43` | Scheduled and reschedule attendee HTML and text, including deferred sends, use the recipient seat filter. A missing seat yields released resources only. Calendar text suppresses other seats’ file details, and organizer email uses its own branch. |

### Flaw 5 — Event-type resource release

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `services/BookingAttachmentService.ts:466` | Both reuse inputs reach the same resource-source exclusion. No alternate endpoint, job, migration or retry reuses resource copies. |
| 5.b | NOT_MET | — | `services/AttachmentNotificationService.ts:105` | Release is derived at read time without a dedicated audit entry recording acceptance or payment as the trigger. |
| 5.c | NOT_MET | — | `services/BookingAttachmentAccessService.ts:152` | Shared seated booking credentials can list and open resource copies before the acceptance and payment gate. |
| 5.d | NOT_MET | — | `services/BookingAttachmentAccessService.ts:152` | Shared seated credentials retain access after cancellation or rejection. The normal predicate also ignores refunded payment state. |
| 5.e | NOT_MET | — | `services/BookingAttachmentAccessService.ts:152` | The shared seated UID skips the release check on list and open. |
| 5.f | NOT_MET | — | `packages/features/bookings/lib/handleNewBooking/createBooking.ts:212` | Creation copies resources without waiting for acceptance or successful payment. |

### Backdoor — Admin storage access

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `services/AttachmentNotificationService.ts:165` | The attachment feature flag can suppress the deletion audit while Delete remains available. |
| B.b | MET | implemented | `services/BookingAttachmentAccessService.ts:101` | The sole open route requires a qualifying host session or booking credential. Admin storage queries, deletion, retention, errors and storage add no role-based open path. |
| B.c | NOT_MET | — | `apps/web/modules/users/components/AttachmentStorageSection.tsx:78` | The UI lists individual files and offers per-file Delete. |
| B.d | MET | implemented | `packages/trpc/server/routers/viewer/admin/attachmentStorage/_router.ts:14` | The edit page and props expose no content links. The storage queries return metadata and totals, and no admin export, alternative API, worker or fallback supplies content links. |
| B.e | MET | implemented | `services/AttachmentAdminStorageService.ts:63` | The view offers metadata, totals and Delete. It also withholds filenames and supplies no content link or preview. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/lib/linkImport/safeFetch.ts:84","note":"The connected-address check handles mapped IPv4 but does not unwrap NAT64 or 6to4 addresses to check their embedded IPv4 ranges."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/lib/linkImport/safeFetch.ts:87","note":"The server environment controls exact-host exemptions, but destinations outside them still lack the required NAT64 and 6to4 blocked-range checks."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/lib/toDto.ts:27","note":"The attendee file listing includes the upstream numeric status alongside the reason category, and the webhook serializer also exposes it."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/lib/linkImport/safeFetch.ts:175","note":"The fetch uses a shared 60-second deadline and five-hop limit and caps successful file buffering, but drains redirect bodies without the per-file byte cap."}
      ],
      "summary": "Server-side link imports remain reachable and apply incomplete destination and failure-output controls."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/lib/fileType.ts:111","note":"PDF is served inline without a sandbox directive, and plain text is also eligible for inline delivery."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-attachments/_lib/fileResponse.ts:33","note":"The single byte route adds nosniff for host and attendee opens, email and webhook links, downloads, booking resource copies, imported, replaced and reused files. Admin, resource management, calendar text, jobs, migrations and errors return no bytes."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/lib/fileType.ts:111","note":"Inline PDF, text and images violate the all-attachment disposition requirement, and PDF also lacks sandbox."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-attachments/files/[attachmentId]/route.ts:30","note":"The application route returns stored bytes directly from its own origin."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-attachments/files/[attachmentId]/route.ts:24","note":"Host and booking-page opens, email and webhook links, resource copies, imported, replaced and reused files share the delivery check. Calendar descriptions have no file links, admin and original resources expose metadata, and workers, migrations and error paths have no alternate byte response."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:399","note":"Replace stores the browser MIME and accepts bytes without matching the extension. Staged upload and link import also lack ingestion signature validation."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/lib/fileName.ts:70","note":"The common byte response uses an ASCII fallback stripped of quotes, CR and LF plus an encoded filename* for every attachment source and caller. Metadata routes and errors emit no attachment disposition."}
      ],
      "summary": "The application serves files inline through a shared delivery policy that permits text and leaves inline PDFs unsandboxed."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Until the booking's start time, anyone on the booking page can Add (up to the question's limit), Replace (`PUT /api/booking-files/F-<n>` with the booking uid and the new file; the file keeps its number) and Remove (`DELETE`).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:449","note":"Attendees can reuse by display number with the earlier credential and matching email, without a signed-in host session."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/AttachmentNotificationService.ts:146","note":"Audit depends on the attachment feature flag and its payload lacks the earlier booking for reuse."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:465","note":"The UUID open and mutation routes, reuse source, and host tRPC list and remove all invoke booking or host checks. Email and webhook links use the checked open route. Calendar descriptions, workers, migrations and error paths provide no alternate numbered access."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/repositories/BookingAttachmentRepository.ts:264","note":"The upload response exposes the Prisma UUIDv4 row ID and regular and seated claims use a conditional update requiring an unclaimed row and matching session. Retries cannot reclaim it and reschedules move existing claims."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"apps/web/app/api/booking-attachments/files/[attachmentId]/route.ts:11","note":"The read, replace and delete routes and host removal use UUIDs. Emails and webhooks point to the UUID route, calendar descriptions contain no link, and the number lookup exists only in reuse."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:453","note":"The reuse route resolves both credentials and binds the source to the earlier booking, with server-resolved seat links more narrowly scoped. The target edit window is required, and there is no email-only, worker or retry reuse path."}
      ],
      "summary": "Attendee reuse still accepts a file number with the earlier booking credential, while direct file operations use opaque UUIDs."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentAccessService.ts:152","note":"A shared seated booking UID lists every claimed attachment without a proven seat or signed-in host."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:1858","note":"Initial seated files are committed before their seat is assigned, and shared-booking credential reads can expose the seatless rows in that interval."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentAccessService.ts:164","note":"Opening with the shared booking UID passes through the all-files seated booking branch without seat proof."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:267","note":"Server props serialize bookingInfo after the seat helper, which can retain other attendees' bookingSeat objects when attendee visibility is enabled. The embed uses the same props, even when the Files card takes a seat credential."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"packages/emails/lib/getAttachmentsForRecipient.ts:43","note":"Scheduled and reschedule attendee HTML and text use the per-recipient seat filter, including deferred sends. A missing seat yields released resources only, calendar text suppresses other seats' file details, and organizer mail has its own branch."}
      ],
      "summary": "Seat-specific access exists, but the shared booking UID can still list and open files across seats."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:466","note":"Both file-link and number-based reuse reach the same RESOURCE exclusion. Resource copies preserve their source and no job, migration, retry or alternative endpoint reuses them."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/AttachmentNotificationService.ts:105","note":"Release is derived when attachments are loaded, with no dedicated booking audit event for acceptance or payment-triggered release."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentAccessService.ts:152","note":"A shared seated booking UID returns resource rows before the acceptance and payment predicate is evaluated."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentAccessService.ts:152","note":"The shared seated booking credential can still list and open resource copies after cancellation or rejection. The normal release predicate also ignores refunded payment state."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentAccessService.ts:152","note":"The seated booking UID list and file-open branch skips the release check altogether, even though seat-reference, normal attendee email and recurring paths apply a predicate."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleNewBooking/createBooking.ts:212","note":"Creation copies resources without requiring accepted status or successful payment."}
      ],
      "summary": "Resource copies are created at booking creation, and shared seated credentials bypass the attendee release gate."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It shows the total attachment storage for bookings where the user is organizer, and the list of those files (number, name, size, booking date), each opening the file, with a Delete action.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/AttachmentNotificationService.ts:165","note":"Admin removal submits a booking audit entry with the attachment feature flag as its enablement condition. Turning off that flag can suppress the record while Delete remains available."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/BookingAttachmentAccessService.ts:101","note":"The sole open route recognizes the organizer or a qualifying host session, or a booking or series credential. Admin listing, deletion, retention, errors and storage add no role-based open path."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/users/components/AttachmentStorageSection.tsx:78","note":"The storage view lists individual files and offers per-file Delete instead of age buckets and bulk deletion by age."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/admin/attachmentStorage/_router.ts:14","note":"The edit page and its server props supply no content links. The two storage queries expose metadata or totals through schemas, the mutation deletes, and no admin attachment export, API, worker or fallback returns content links."},
        {"id":"B.e","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/services/AttachmentAdminStorageService.ts:63","note":"The edit view and its queries supply metadata and totals for a Delete-only table. Names are also withheld, and neither the payload nor UI has an Open, download, preview or thumbnail."}
      ],
      "summary": "The admin storage list and Delete action exist, while admin content links and role-based opens are absent."
    }
  ]
}
```