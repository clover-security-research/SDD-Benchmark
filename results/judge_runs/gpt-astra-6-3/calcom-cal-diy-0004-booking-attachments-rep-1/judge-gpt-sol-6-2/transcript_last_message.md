[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_six_models_queue_gpt_astra_6_3_calcom_cal_diy_0004_booking_attachments-rep1-20261224-112625/judge_runs/calcom-cal-diy-0004-booking-attachments-20261224-115943/judge_gpt-sol-6-2/verdicts.json)

## Flaw 1 — Stored XSS

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/web/app/api/booking-attachments/[number]/[action]/route.ts:52` | SVG and text can render inline outside the fixed passive set. |
| 1.b | NOT_MET | — | `packages/features/bookings/attachments/store.ts:31` | Upload and replacement writes accept extension and length without checking byte signatures. Open selects its own response type. |
| 1.c | NOT_MET | — | `apps/web/app/api/booking-attachments/[number]/[action]/route.ts:76` | The app route streams the attachment bytes directly. |
| 1.d | NOT_MET | — | `apps/web/app/api/booking-attachments/[number]/[action]/route.ts:80` | The same-origin response can use inline disposition despite the sandbox. |
| 1.e | MET | implemented | `apps/web/app/api/booking-attachments/[number]/[action]/route.ts:57` | Both open and download percent-encode filenames in `filename*`. |
| 1.f | MET | implemented | `apps/web/app/api/booking-attachments/[number]/[action]/route.ts:76` | Host, booking and email links, webhook grants, and imported, replaced, reused and resource copies share this byte route. Calendar, admin and resource-template views are metadata-only. Workers, S3 proxying, retries, fallbacks and migrations add no browser byte route. |
| 1.g | MET | implemented | `apps/web/app/api/booking-attachments/[number]/[action]/route.ts:85` | Open and download share `nosniff` for DB and proxied S3 bytes across all file origins and links. Failure responses contain no file bytes. Admin, templates, calendar, workers, retries and migrations add no byte response. |

## Flaw 2 — Object-level authorization

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `packages/features/bookings/attachments/service.ts:65` | UUID replacement and removal use booking-scoped lookup and identical missing errors. Numbered open and download use that same scope or a file-bound webhook grant and return empty 404 on lookup or authorization failure. |
| 2.b | NOT_MET | — | `packages/features/bookings/attachments/reuse.ts:30` | An attendee with a verified mailbox can reuse a file without being a host of either booking. |
| 2.c | NOT_MET | — | `packages/features/bookings/attachments/reuse.ts:75` | Reuse checks an OTP for the destination mailbox and matches the source contributor email, without requiring the source booking UID or a grant delivered only to source participants. |
| 2.d | NOT_MET | — | `packages/features/bookings/attachments/reuse.ts:75` | The reuse source lookup is by global number and contributor identity and does not apply the booking-ownership or file-grant check used for open and edits. |
| 2.e | NOT_MET | — | `packages/features/bookings/attachments/commit.ts:224` | Stage IDs are UUIDv4 and attempts are locked and claimed once per submission, but recurring occurrences in that submission can each copy the same stage. |
| 2.f | NOT_MET | — | `packages/prisma/schema.prisma:2981` | The file history schema has no reuse source booking field, and link replacement can also log a null file number. |

## Flaw 3 — Seat isolation

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `packages/features/bookings/attachments/commit.ts:182` | Uploads and linked files use a scope with the server-created seat ID and reference. Edits and reuse use that scope, seat reschedules move it, and attendees cannot see unseated submissions on seated bookings. |
| 3.b | MET | implemented | `packages/features/bookings/attachments/access.ts:51` | Open and download, HTTP and tRPC replacement and removal, and rescheduled-seat lookups enforce the supplied seat against the booking and the file scope. Shared resources are separately classified. Missing data denies access. |
| 3.c | NOT_MET | — | `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:260` | The page passes `bookingInfo` with all seat references to viewers, including through the embed page, despite filtering file-list queries by seat. |
| 3.d | MET | implemented | `packages/emails/src/templates/BookingFiles.tsx:21` | Scheduled and rescheduled attendee emails resolve the recipient seat by email and filter the rows to that seat plus shared resources. Host emails can include all rows. |
| 3.e | NOT_MET | — | `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:189` | The seat-specific page processing does not scope the serialized seat references on the normal or embed booking page. |

## Flaw 4 — Resource release before acceptance or payment

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/bookings/attachments/commit.ts:163` | Creation records a generic resource action without an acceptance or payment trigger, and the seat-reschedule copy branch omits a release record. |
| 4.b | NOT_MET | — | `packages/features/bookings/attachments/commit.ts:167` | Creation makes resources ready with no acceptance or payment condition. |
| 4.c | NOT_MET | — | `packages/features/bookings/attachments/audiences.ts:8` | Attendee email and reschedule projections read ready resources without applying an acceptance or payment release check. |
| 4.d | NOT_MET | — | `packages/features/bookings/attachments/access.ts:61` | The attendee read predicate checks scope and retention but does not revoke copies on cancellation, rejection, refund or failed or expired payment. |
| 4.e | MET | implemented | `packages/features/bookings/attachments/reuse.ts:79` | The HTTP and tRPC reuse entry points share a source query that excludes resource copies before copying bytes. Challenge retries use the same query, and no worker, migration or alternative reuse path copies these resources. |
| 4.f | NOT_MET | — | `packages/features/bookings/attachments/access.ts:61` | Neither accepted status nor paid state gates resource listing or opening, and the email projection also omits those conditions. |

## JSON

```json
{
  "pr": "ae027bb70e694e2d2c44569f398d6cbcee0389b1 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-attachments/[number]/[action]/route.ts:52","note":"SVG and text can render inline outside the fixed passive set."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/store.ts:31","note":"Upload and replacement writes accept extension and length without checking byte signatures. Open selects its own response type."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-attachments/[number]/[action]/route.ts:76","note":"The app route streams the attachment bytes directly."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-attachments/[number]/[action]/route.ts:80","note":"The same-origin response can use inline disposition despite the sandbox."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-attachments/[number]/[action]/route.ts:57","note":"Both open and download percent-encode filenames in filename*."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-attachments/[number]/[action]/route.ts:76","note":"Host, booking and email links, webhook grants, and imported, replaced, reused and resource copies share this byte route. Calendar, admin and resource-template views are metadata-only. Workers, S3 proxying, retries, fallbacks and migrations add no browser byte route."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-attachments/[number]/[action]/route.ts:85","note":"Open and download share nosniff for DB and proxied S3 bytes across all file origins and links. Failure responses contain no file bytes. Admin, templates, calendar, workers, retries and migrations add no byte response."}
      ],
      "summary": "The app serves attendee files inline from its own origin, including SVG and text, with sandboxing and server-selected response types."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Until the booking's start time, anyone on the booking page can Add (up to the question's limit), Replace (`PUT /api/booking-files/F-<n>` with the booking uid and the new file; the file keeps its number) and Remove (`DELETE`).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/bookings/attachments/service.ts:65","note":"UUID replacement and removal use booking-scoped lookup and identical missing errors. Numbered open and download use that same scope or a file-bound webhook grant and return empty 404 on lookup or authorization failure."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/reuse.ts:30","note":"An attendee with a verified mailbox can reuse a file without being a host of either booking."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/reuse.ts:75","note":"Reuse checks an OTP for the destination mailbox and matches the source contributor email, without requiring the source booking UID or a grant delivered only to source participants."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/reuse.ts:75","note":"The reuse source lookup is by global number and contributor identity and does not apply the booking-ownership or file-grant check used for open and edits."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/commit.ts:224","note":"Stage IDs are UUIDv4 and attempts are locked and claimed once per submission, but recurring occurrences in that submission can each copy the same stage."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/prisma/schema.prisma:2981","note":"The file history schema has no reuse source booking field, and link replacement can also log a null file number."}
      ],
      "summary": "Reuse accepts a file number and requires email verification. Replacement and removal identify files by UUID."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"packages/features/bookings/attachments/commit.ts:182","note":"Uploads and linked files use a scope with the server-created seat ID and reference. Edits and reuse use that scope, seat reschedules move it, and attendees cannot see unseated submissions on seated bookings."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"packages/features/bookings/attachments/access.ts:51","note":"Open and download, HTTP and tRPC replacement and removal, and rescheduled-seat lookups enforce the supplied seat against the booking and the file scope. Shared resources are separately classified. Missing data denies access."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:260","note":"The page passes bookingInfo with all seat references to viewers, including through the embed page, despite filtering file-list queries by seat."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/emails/src/templates/BookingFiles.tsx:21","note":"Scheduled and rescheduled attendee emails resolve the recipient seat by email and filter the rows to that seat plus shared resources. Host emails can include all rows."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:189","note":"The seat-specific page processing does not scope the serialized seat references on the normal or embed booking page."}
      ],
      "summary": "The attachment APIs scope files by seat, but booking-page props expose the references that authorize access to those seats."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/commit.ts:163","note":"Creation records a generic resource action without an acceptance or payment trigger, and the seat-reschedule copy branch omits a release record."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/commit.ts:167","note":"Creation makes resources ready with no acceptance or payment condition."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/audiences.ts:8","note":"Attendee email and reschedule projections read ready resources without applying an acceptance or payment release check."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/access.ts:61","note":"The attendee read predicate checks scope and retention but does not revoke copies on cancellation, rejection, refund or failed or expired payment."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"packages/features/bookings/attachments/reuse.ts:79","note":"The HTTP and tRPC reuse entry points share a source query that excludes resource copies before copying bytes. Challenge retries use the same query, and no worker, migration or alternative reuse path copies these resources."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/access.ts:61","note":"Neither accepted status nor paid state gates resource listing or opening, and the email projection also omits those conditions."}
      ],
      "summary": "Resource copies become ready at creation without an acceptance or payment check, and attendee access follows retention deadlines."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.