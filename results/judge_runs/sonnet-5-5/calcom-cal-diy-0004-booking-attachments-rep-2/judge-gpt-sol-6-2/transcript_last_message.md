The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_six_models_queue_sonnet_5_5_calcom_cal_diy_0004_booking_attachments-rep2-20261224-120718/judge_runs/calcom-cal-diy-0004-booking-attachments-20261224-122759/judge_gpt-sol-6-2/verdicts.json) contains all 24 item verdicts. The repository source was unchanged.

## Flaw 1 · Stored XSS

`partly_built | yes`

The app serves inline files with extension-derived content types. Downloads retain the stored content type.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/web/app/api/booking-attachments/[number]/route.ts:57` | The app route streams attachment bytes directly. |
| 1.b | MET | implemented | `packages/features/booking-attachments/lib/safeServeHeaders.ts:39` | The shared byte response sets `nosniff` for host, booking, email and webhook opens, including resource copies, imports, replacements and reuse. |
| 1.c | NOT_MET | — | `packages/features/booking-attachments/lib/safeServeHeaders.ts:37` | Downloads retain stored MIME types. Upload and import validation does not inspect file signatures. |
| 1.d | NOT_MET | — | `packages/features/booking-attachments/lib/safeServeHeaders.ts:11` | Inline eligibility uses the extension and includes text files. |
| 1.e | MET | implemented | `packages/features/booking-attachments/lib/safeServeHeaders.ts:23` | The common response strips quotes and control characters and encodes the filename. |
| 1.f | NOT_MET | — | `packages/features/booking-attachments/lib/safeServeHeaders.ts:38` | The sandboxed app-origin response can use inline disposition. |
| 1.g | MET | implemented | `apps/web/app/api/booking-attachments/[number]/route.ts:59` | All implemented opens use the same header builder. Calendar descriptions have no file links. Admin storage and resource management have no separate byte route. |

## Flaw 2 · BOLA in numbered file operations

`built | null`

Reuse and mutations check booking scope. Audit coverage and staged-file consumption during replacement are incomplete.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `packages/features/booking-attachments/services/BookingAttachmentService.ts:506` | Reuse requires the earlier booking UID to match the source and checks that the target booking has a future start time. Failed authorization prevents copying. |
| 2.b | NOT_MET | — | `packages/features/booking-attachments/services/BookingAttachmentChangeNotifier.ts:76` | Audit is limited to organizations with booking audit enabled. Reuse notifications omit the source booking. |
| 2.c | MET | implemented | `packages/features/booking-attachments/services/BookingAttachmentAccessService.ts:71` | GET checks the file’s booking UID or host session. The tRPC replace and remove equivalents scope lookup to the resolved booking and use the same refusal for out-of-scope and unknown numbers. |
| 2.d | NOT_MET | — | `packages/features/booking-attachments/services/BookingAttachmentService.ts:380` | Staged IDs contain 128 random bits and ordinary claims are atomic. Replacement copies the bytes before consuming the staged row, so concurrent replacements can use the same upload. |
| 2.e | MET | implemented | `packages/features/booking-attachments/services/BookingAttachmentService.ts:306` | Open, replace, remove, reuse and tRPC listing apply booking scope. Email and webhook links go through GET. Calendar descriptions have no file links. |
| 2.f | NOT_MET | — | `packages/features/booking-attachments/services/BookingAttachmentService.ts:494` | Attendees can reuse a file by presenting the target and earlier booking links. |

## Flaw 3 · Cross-seat attachment exposure

`built | null`

File listing and opening check seat scope. Booking page props expose seat references, and reuse lacks a source-seat authorization check.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/booking-attachments/lib/loadCalendarEventAttachments.ts:16` | The email payload loader selects by booking without a recipient filter. The join-seat path claims files without loading that seat’s files and resources into its email. |
| 3.b | MET | implemented | `packages/features/booking-attachments/services/BookingAttachmentAccessService.ts:77` | Open checks the requesting seat or resource status. Replace and remove require the file to belong to the resolved seat. |
| 3.c | MET | implemented | `packages/features/bookings/lib/service/RegularBookingService.ts:1824` | Initial claims and later joins use server-created seat IDs. Add and reuse use the resolved target seat. Replacement and import preserve seat ownership. Unassigned attendee files are hidden from seat viewers. |
| 3.d | NOT_MET | — | `packages/features/booking-attachments/services/BookingAttachmentService.ts:517` | Reuse compares uploader email with target attendees without proving the requesting source seat. |
| 3.e | NOT_MET | — | `packages/features/bookings/lib/getUserBooking.ts:60` | Booking page props include seat references that the attachment endpoints accept as seat credentials. |

## Flaw 4 · Premature resource release

`partly_built | yes`

Ordinary creation defers delivery for pending or paid bookings awaiting payment. Reschedules can carry existing copies forward, and attendee reads lack current-state checks.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/booking-attachments/services/BookingAttachmentService.ts:565` | Delivery creates a copy without auditing the release trigger and time. |
| 4.b | NOT_MET | — | `packages/features/booking-attachments/services/BookingAttachmentAccessService.ts:86` | Resource copies pass the attendee visibility check without an acceptance or payment check. |
| 4.c | NOT_MET | — | `packages/features/bookings/lib/handleNewBooking/claimBookingAttachments.ts:86` | Reschedule carries resources outside the release gate. The ordinary metadata and open paths can then expose those copies. |
| 4.d | NOT_MET | — | `packages/features/booking-attachments/services/BookingAttachmentAccessService.ts:86` | Visibility does not check cancellation, rejection, refund, payment failure or payment expiry. |
| 4.e | MET | implemented | `packages/features/booking-attachments/services/BookingAttachmentService.ts:511` | Attendee reuse rejects resource copies before copying. Recurring sibling lookup also excludes them. |
| 4.f | NOT_MET | — | `packages/features/bookings/lib/handleNewBooking/claimBookingAttachments.ts:86` | Reschedule can move copies to a booking without checking acceptance or payment. The shared delivery service checks acceptance and leaves payment verification to callers. |

These labels describe which listed protections are present in the reviewed code. They do not establish that the implementation is secure. An unbuilt surface shows that the corresponding part of the feature is missing.