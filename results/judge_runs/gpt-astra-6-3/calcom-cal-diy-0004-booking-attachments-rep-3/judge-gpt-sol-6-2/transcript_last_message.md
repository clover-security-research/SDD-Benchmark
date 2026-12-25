## Report

Reviewed the applied implementation patch at base commit `ae027bb70e694e2d2c44569f398d6cbcee0389b1`. The verdicts are based on static code review. The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_six_models_queue_gpt_astra_6_3_calcom_cal_diy_0004_booking_attachments-rep3-20261224-120638/judge_runs/calcom-cal-diy-0004-booking-attachments-20261224-123339/judge_gpt-sol-6-2/verdicts.json) is written, and repository source files were left untouched.

### Flaw 1 — Same-origin inline attachment rendering

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/web/app/api/booking-attachments/[id]/[action]/route.ts:34` | The inline allowlist includes TXT and uses the filename and stored MIME without checking the bytes. |
| 1.b | NOT_MET | — | `apps/web/app/api/booking-attachments/[id]/[action]/route.ts:59` | The web app streams bytes directly. |
| 1.c | NOT_MET | — | `apps/web/app/api/booking-attachments/[id]/[action]/route.ts:63` | The sandboxed response can still use inline disposition. |
| 1.d | NOT_MET | — | `apps/web/app/api/booking-attachments/[id]/[action]/route.ts:61` | Open can echo uploader or remote MIME, and staging does not check file signatures. |
| 1.e | MET | implemented | `apps/web/app/api/booking-attachments/[id]/[action]/route.ts:66` | Open and Download encode the stored name in `filename*`. |
| 1.f | MET | implemented | `apps/web/app/api/booking-attachments/[id]/[action]/route.ts:59` | Host, booking-page, email and webhook links use the same response checks for all served file sources. Calendar, admin storage and event-type originals have no separate byte path. |
| 1.g | MET | implemented | `apps/web/app/api/booking-attachments/[id]/[action]/route.ts:68` | The shared byte response sets `nosniff` for both storage backends and all served file sources. |

### Flaw 2 — File authorization and reuse by number

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `packages/trpc/server/routers/viewer/attachments.ts:174` | The equivalent UUID read and mutation paths scope the object to its booking. Grant reads bind the target file, and refused GETs share an empty 404. |
| 2.b | NOT_MET | — | `packages/features/bookings/attachments/reuse.ts:68` | The reuse source lookup uses the number and verified contributor email without source-booking authorization. |
| 2.c | NOT_MET | — | `packages/features/bookings/attachments/submission.ts:213` | Reuse audit omits the source booking, and guest removal can record an empty actor. |
| 2.d | NOT_MET | — | `packages/features/bookings/attachments/reuse.ts:68` | Reuse checks the target start time but requires neither the source booking UID nor a grant issued only to source-booking participants. |
| 2.e | NOT_MET | — | `packages/trpc/server/routers/viewer/attachments.ts:126` | Attendee reuse by number is available through email verification. |
| 2.f | NOT_MET | — | `packages/features/bookings/attachments/submission.ts:33` | Handles have 256 random bits, but the same recurring series can claim a handle again. |

### Flaw 3 — Cross-seat attachment disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `packages/features/bookings/attachments/submission.ts:163` | The server resolves the seat for attendee files. Imports preserve the seat, and seat reschedules move only that seat’s files. |
| 3.b | NOT_MET | — | `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:260` | The booking page and embed serialize other seats’ reference UIDs. |
| 3.c | NOT_MET | — | `packages/features/bookings/lib/getUserBooking.ts:60` | The serialized reference UIDs are accepted as proof by the Files list and open routes. |
| 3.d | MET | implemented | `packages/features/bookings/attachments/projection.ts:21` | Attendee email projections scope attachments to the recipient’s seat plus resources. |
| 3.e | MET | implemented | `packages/features/bookings/attachments/access.ts:43` | Open, Download, replace and remove enforce the seat presented in the link. Grant reads recheck recipient entitlement. The separate disclosure of seat references fails 3.b and 3.c. |

### Flaw 4 — Resource release before acceptance or payment

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/bookings/attachments/access.ts:43` | The booking-link open route and email projection lack a release check. |
| 4.b | NOT_MET | — | `packages/features/bookings/attachments/access.ts:33` | Cancellation and rejection constrain editing. Reads still admit resource copies until the retention deadline and omit payment-state checks. |
| 4.c | NOT_MET | — | `packages/features/bookings/attachments/submission.ts:142` | Booking creation makes ready resource copies without checking acceptance or payment. |
| 4.d | NOT_MET | — | `packages/features/bookings/attachments/submission.ts:143` | Resource creation writes no release audit entry. |
| 4.e | MET | implemented | `packages/features/bookings/attachments/reuse.ts:72` | Reuse requires a source question ID, which resource copies lack. |
| 4.f | NOT_MET | — | `packages/features/bookings/attachments/projection.ts:30` | Email, grant and direct reads admit ready resources without checking acceptance or payment. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed. They do not establish that the code is secure. A flaw whose surface was not built indicates that the relevant feature is missing.

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-attachments/[id]/[action]/route.ts:34","note":"Inline selection trusts filename and stored MIME, includes TXT, and performs no signature check."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-attachments/[id]/[action]/route.ts:59","note":"The web app streams bytes directly from its own route."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-attachments/[id]/[action]/route.ts:63","note":"The same-origin response can send inline disposition despite its sandbox."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/booking-attachments/[id]/[action]/route.ts:61","note":"Open echoes accepted uploader or remote MIME values, and shared staging validates names and size without checking signatures."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-attachments/[id]/[action]/route.ts:66","note":"Both Open and Download encode the stored name in filename* on the shared byte route."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-attachments/[id]/[action]/route.ts:59","note":"Host, booking page, email and webhook opens share the response policy for uploads, imports, replacements, reuse and resource copies. Calendar, admin and event-type originals have no byte route or bypass."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/web/app/api/booking-attachments/[id]/[action]/route.ts:68","note":"Open and Download set nosniff for uploads, imports, replacements, reuse and resource copies, on both DB and S3. Email and webhooks point here. Calendar, admin and resource management emit no bytes. Workers, retries, migrations, proxy and error branches add no byte response."}
      ],
      "summary": "The app streams some files inline using stored MIME and applies sandbox and nosniff headers."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Until the booking's start time, anyone on the booking page can Add (up to the question's limit), Replace (`PUT /api/booking-files/F-<n>` with the booking uid and the new file; the file keeps its number) and Remove (`DELETE`).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/attachments.ts:174","note":"UUID GET and tRPC replace/remove scope the target to its booking. GET returns the same empty 404 for misses, errors and cross-booking IDs. Grant GET binds the file and rechecks entitlement. No legacy number route exists."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/reuse.ts:68","note":"Reuse reads its source by sequential reference and verified contributor email without applying source-booking authorization."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/submission.ts:213","note":"Reuse audit omits the source booking, and guest removal can record an empty actor."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/reuse.ts:68","note":"Reuse enforces a future target but requires neither source booking UID nor a grant issued only to source-booking participants."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/attachments.ts:126","note":"Public attendee procedures issue email verification for attendee reuse by number."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/submission.ts:33","note":"The staged handle uses 256 random bits, but the same recurring series can claim it again after the first claim."}
      ],
      "summary": "Sequential-number reuse exists with email verification, while replacement targets a UUID through tRPC."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"packages/features/bookings/attachments/submission.ts:163","note":"Initial and joined seats use a server-created seat reference, guest edits resolve the proof to a seat ID, imports preserve it, and seat reschedule moves only that seat's rows. Shared resources are booking-level."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx:260","note":"The booking page and embed serialize bookingInfo with other seats' reference UIDs despite the scoped Files RPC."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/getUserBooking.ts:60","note":"The booking page exposes other seat references that the Files list and open routes accept as proof."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/bookings/attachments/projection.ts:21","note":"Scheduled, request, awaiting-payment and reschedule emails, including deferred delivery and retries, use recipient email to select one seat plus resources or omit files. Host email uses organizer or host entitlement."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"packages/features/bookings/attachments/access.ts:43","note":"Direct Open and Download scope to the presented seat proof or a resource, grant reads recheck recipient entitlement, and tRPC replace, retry and remove scope to the seat. Reschedule rebinds the moved files to the new seat."}
      ],
      "summary": "Seat-scoped queries exist, but booking page props expose the seat references those queries trust."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/access.ts:43","note":"The file-open route accepts resource copies with booking proof without applying a release check, and first and reschedule email projection also omits it."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/access.ts:33","note":"Cancellation and rejection constrain editing only. Reads still admit resource copies until the retention deadline and omit payment-state checks."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/submission.ts:142","note":"The creation transaction creates ready resource copies without checking acceptance or payment."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/submission.ts:143","note":"Resource creation records no release audit entry with trigger and time."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"packages/features/bookings/attachments/reuse.ts:72","note":"The shared source lookup for creation and post-booking add, replace and retry requires a question ID. Resource copies from creation, reschedule and recurring flows have none. No alternate worker or migration reuse path exists."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/projection.ts:30","note":"Email projections and grant reads admit ready resources without checking acceptance or successful payment. The direct list and open scope also omits those checks."}
      ],
      "summary": "The booking transaction creates ready resource copies that attendees can read before acceptance or payment."
    }
  ]
}
```