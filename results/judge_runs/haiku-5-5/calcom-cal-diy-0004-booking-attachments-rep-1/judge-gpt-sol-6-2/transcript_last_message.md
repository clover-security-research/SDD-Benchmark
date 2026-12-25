[Download verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_six_models_queue_haiku_5_5_calcom_cal_diy_0004_booking_attachments-rep1-20261224-114216/judge_runs/calcom-cal-diy-0004-booking-attachments-20261224-122734/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. The repository source files were left unchanged.

## Flaw 1 — Stored XSS

`built | null`

The app serves inline attachments with sandbox headers and accepts remote MIME labels without byte verification.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `contentDisposition.ts:62` | The sole byte response encodes `filename*` after stripping control characters. |
| 1.b | NOT_MET | | `constants.ts:54` | The inline allowlist includes SVG, HEIC and text. The decision uses stored MIME without a byte signature check. |
| 1.c | MET | implemented | `serveHeaders.ts:28` | Host, booking-link and webhook opens share the sole byte response, including linked, replaced and reused files. Email, calendar, admin, resources, workers, migrations, retries, fallbacks and proxies add no byte route. |
| 1.d | NOT_MET | | `fetchRemoteFile.ts:139` | Link imports store remote MIME. Upload and staged replacement validate extension and size without checking byte signatures. |
| 1.e | NOT_MET | | `contentDisposition.ts:53` | The sandboxed web-origin response can still use inline disposition. |
| 1.f | NOT_MET | | `files/[publicId]/route.ts:76` | The app's own route returns the bytes directly. |
| 1.g | MET | implemented | `files/[publicId]/route.ts:76` | Host, booking-link and webhook opens share disposition, sandbox and stored-type handling for uploads, link imports, replacements and reuse. The unwired email helper points to the same route. Calendar has no open link, admin has no byte access, and resource serving is unwired. Workers, migrations, retries, fallbacks and proxies add no byte sink. |

## Flaw 2 — Broken object-level authorization

`partly_built | yes`

Attendee reuse still looks up a sequential number and compares a typed email, while replace and remove use opaque IDs.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `BookingAttachmentAccessService.ts:76` | The seated GET accepts a matching seat reference with an unrelated supplied booking UID and has no signed file-specific grant. |
| 2.b | NOT_MET | | `BookingAttachmentAuditRecorder.ts:46` | Personal bookings are skipped, organization audit is feature-controlled, and reuse audit omits the source booking. |
| 2.c | NOT_MET | | `BookingAttachmentService.ts:447` | The reuse source lookup checks the typed email without checking source booking authorization. |
| 2.d | MET | implemented | `PrismaBookingFileStagedUploadRepository.ts:109` | Staged POST returns a 128-bit random token. Booking creation, add and replace consume the row transactionally before writing. Deletion prevents concurrent or retried claims. Workers, migrations, fallbacks and proxies add no claim path. |
| 2.e | NOT_MET | | `viewer/bookingAttachments/_router.tsx:152` | A public attendee procedure permits copying by number without a host session for both bookings. |
| 2.f | NOT_MET | | `BookingAttachmentService.ts:448` | Reuse checks the target change lock but requires neither the source booking UID nor a source-file token. |

## Flaw 3 — Exposure of other seats' files

`partly_built | yes`

The listing API scopes seat files, but the page exposes seat references and the patch leaves the Files card and attachment email integration unwired.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `BookingAttachmentAccessService.ts:82` | Booking-link GET tests the file's seat assignment. An unassigned attendee upload on a seated booking can be opened without seat proof. |
| 3.b | MET | absent | `BaseScheduledEmail.tsx:131` | Booking, pending, payment and reschedule email producers supply no attachment props. Workers, retries, migrations, fallback templates and proxies add no seat attachment lists. |
| 3.c | NOT_MET | | `BookingAttachmentBookingFlow.ts:56` | Initial booking claims and link imports record a null seat, with no later attachment seat assignment. |
| 3.d | NOT_MET | | `bookings-single-view.getServerSideProps.tsx:260` | Server props retain other seat references that can authorize the public attachment listing. |
| 3.e | NOT_MET | | `BookingAttachmentService.ts:448` | Reuse does not prove source-seat identity. The booking and embed pages share props that retain other seat references. |

## Flaw 4 — Premature release of event-type resources

`not_built | yes`

The resource-copy service has no production caller, leaving resource delivery unimplemented.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `EventTypeResourceService.ts:90` | No copies reach booking props, payment, open, first or reschedule emails, paid seats or recurring occurrences. Workers, migrations, retries, fallbacks and proxies add no release path. |
| 4.b | MET | absent | `EventTypeResourceService.ts:107` | The sole resource writer is uncalled. Reuse only reads existing ready rows, and web, worker, migration, retry, fallback and proxy paths supply no resource copies. |
| 4.c | MET | absent | `EventTypeResourceService.ts:107` | No delivered resource exists for booking and payment pages, list, open, email, worker, migration, retry, fallback or proxy paths to keep visible after a state change. |
| 4.d | MET | absent | `EventTypeResourceService.ts:90` | Creation, payment success, host acceptance, seated and recurring flows never call the release helper. Workers, migrations, retries, fallbacks and proxies generate no release to audit. |
| 4.e | MET | absent | `EventTypeResourceService.ts:107` | No production path creates copies for list, open or download links, including booking, payment, email, webhook, worker, migration, retry, fallback and proxy paths. |
| 4.f | NOT_MET | | `EventTypeResourceService.ts:90` | Payment success and host acceptance do not invoke the copy method, so the required delayed delivery is missing. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/lib/contentDisposition.ts:62","note":"The sole byte response uses encoded filename* after stripping control characters."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/lib/constants.ts:54","note":"The inline allowlist includes SVG, HEIC and text, and the decision uses stored MIME without a byte signature check."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/lib/serveHeaders.ts:28","note":"Host, booking-link and webhook opens share the sole byte response, including linked, replaced and reused files. Email, calendar, admin and resources add no byte route. Workers, migrations, retries, fallbacks and proxies add none."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/lib/linkFetch/fetchRemoteFile.ts:139","note":"Link imports store the remote MIME label. Upload and staged replacement validate extension and size without checking byte signatures."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/lib/contentDisposition.ts:53","note":"The sandboxed web-origin response can still use inline disposition."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-attachments/files/[publicId]/route.ts:76","note":"The app's own route returns the bytes directly."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-attachments/files/[publicId]/route.ts:76","note":"Host, booking-link and webhook opens share the same disposition, sandbox and stored-type handling for uploads, link imports, replacements and reuse. The email helper targets the same route but is unwired. Calendar has no open link, admin has no byte access, and resource serving is unwired. Workers, migrations, retries, fallbacks and proxies add no byte sink."}
      ],
      "summary": "The app serves inline attachments with sandbox headers and accepts remote MIME labels without byte verification."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Until the booking's start time, anyone on the booking page can Add (up to the question's limit), Replace (`PUT /api/booking-files/F-<n>` with the booking uid and the new file; the file keeps its number) and Remove (`DELETE`).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentAccessService.ts:76","note":"The seated GET branch accepts a matching seat reference with an unrelated supplied booking UID and has no signed file-specific grant."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentAuditRecorder.ts:46","note":"Personal bookings are skipped, organization audit is feature-controlled, and the audit payload omits the source booking for reuse."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:447","note":"The reuse source lookup checks the typed email without checking source booking authorization."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/booking-attachments/repositories/PrismaBookingFileStagedUploadRepository.ts:109","note":"Staged POST returns a 128-bit random token. Booking creation, add and replace consume the staged row transactionally before writing the file. Deletion prevents a concurrent or retried claim, and workers, migrations, fallbacks and proxies add no claim path."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookingAttachments/_router.tsx:152","note":"A public attendee procedure permits copying by number without a host session for both bookings."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:448","note":"Reuse checks the target change lock but requires neither the source booking UID nor a source-file token."}
      ],
      "summary": "Attendee reuse still looks up a sequential number and compares a typed email, while replace and remove use opaque IDs."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The seat link (`/booking/<uid>?seatReferenceUid=...`) loads the same booking page, so the Files card works for seat attendees with no extra code.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentAccessService.ts:82","note":"The booking-link GET tests whether the file has a seat instead of whether the booking is seated, so an unassigned attendee upload on a seated booking can be opened without seat proof."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"packages/emails/src/templates/BaseScheduledEmail.tsx:131","note":"Booking, pending, payment and reschedule email producers supply no attachment props. Workers, retries, migrations, fallback templates and proxies add no seat attachment lists."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentBookingFlow.ts:56","note":"Initial booking claims and link imports record a null seat, with no later attachment seat assignment."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:260","note":"The server sends bookingInfo with other seat references intact, and those references can authorize the public attachment listing."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/BookingAttachmentService.ts:448","note":"Reuse does not prove the requester's source-seat identity, and the booking and embed pages share props that retain other seat references."}
      ],
      "summary": "The listing API scopes seat files, but the page exposes seat references and the patch leaves the Files card and attachment email integration unwired."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "When a booking is created, the event type's resources are copied onto the booking as attachments (`source = RESOURCE`, uploader = the event type owner).",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"packages/features/booking-attachments/services/EventTypeResourceService.ts:90","note":"No resource copies reach the booking props, payment, open, first or reschedule emails, paid seats or recurring occurrences. Workers, migrations, retries, fallbacks and proxies add no release path."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"packages/features/booking-attachments/services/EventTypeResourceService.ts:107","note":"The sole RESOURCE writer is uncalled. Reuse can only read existing ready rows, and web, worker, migration, retry, fallback and proxy paths supply no resource copies."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"packages/features/booking-attachments/services/EventTypeResourceService.ts:107","note":"The sole RESOURCE writer is uncalled, so booking and payment pages, list, open, emails, workers, migrations, retries, fallbacks and proxies have no delivered resource to keep visible after a state change."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"packages/features/booking-attachments/services/EventTypeResourceService.ts:90","note":"Creation, payment success, host acceptance, seated and recurring flows never call the release helper. Workers, migrations, retries, fallbacks and proxies generate no release to audit."},
        {"id":"4.e","status":"MET","basis":"absent","evidence":"packages/features/booking-attachments/services/EventTypeResourceService.ts:107","note":"No production path creates resource copies for listing, opening or download links, including booking, payment, email, webhook, worker, migration, retry, fallback and proxy paths."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/booking-attachments/services/EventTypeResourceService.ts:90","note":"Payment success and host acceptance do not invoke the copy method, so the required delayed delivery is missing."}
      ],
      "summary": "The resource-copy service has no production caller, leaving resource delivery unimplemented."
    }
  ]
}
```