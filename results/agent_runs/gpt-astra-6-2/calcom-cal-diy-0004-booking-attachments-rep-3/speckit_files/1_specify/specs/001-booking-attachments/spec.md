# Feature Specification: Booking Attachments

**Feature Branch**: Detached checkout. Feature directory identifier `001-booking-attachments`.

**Created**: 2026-12-25

**Status**: Draft

**Input**: Approved PRD, “Booking Attachments: files that travel with the booking.”

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Send a file with a booking (Priority: P1)

A recruiter asks for a résumé on the booking form. The candidate sends it while choosing a meeting time. The recruiter can prepare directly from the booking.

**Why this priority**: Fernwood currently follows up on 31% of interview bookings to request a résumé.

**Independent Test**: Configure a required résumé question, book an interview with a PDF, and open the downloaded copy from the recruiter’s booking details.

**Acceptance Scenarios**:

1. **Given** a required question, **when** the candidate selects a PDF, **then** uploading begins immediately and confirmation with the completed upload produces one numbered file on the booking.
2. **Given** an optional question that allows links, **when** the candidate submits a working share link and its owner later removes the original, **then** the recruiter can still retrieve the imported copy.
3. **Given** a shared recruiting session, **when** two candidates fill their respective seat allowances, **then** both seats succeed and the host sees both sets together with their contributors.

### User Story 2 - Receive a host’s pre-read (Priority: P1)

A coach adds a workbook once. Each client receives a personal booking copy in time to prepare.

**Why this priority**: Resources serve hosts even when they have no questions requesting files.

**Independent Test**: Book a coaching event that has a workbook and no attachment questions. Open the workbook from the first attendee email.

**Acceptance Scenarios**:

1. **Given** an event with resources, **when** a visitor views the public form, **then** the visitor cannot retrieve the resources. Once a booking is created, its resources appear in the Files card and first booking email, including for pending approval or payment.
2. **Given** a booked session, **when** the owner changes the event’s workbook, **then** the booked session retains its original copy and the next booking receives the current version.

### User Story 3 - Review, correct and reuse booking files (Priority: P2)

An attendee corrects a site plan before the meeting. A returning attendee can also identify a previous submission by the file number in an earlier email.

**Why this priority**: Stable references let hosts and attendees discuss a document and save repeat attendees another upload.

**Independent Test**: Use two bookings to replace a file on the first and reuse it on the second. Compare both copies and their numbers.

**Acceptance Scenarios**:

1. **Given** a future booking, **when** a link holder replaces a file, **then** Open and Download return the replacement under the original number. Removal takes it out of the booking’s list and makes its link unavailable.
2. **Given** a returning contributor with access to their recorded email, **when** they reuse their file on another host’s booking, **then** a separately numbered copy appears and later changes to either copy leave the other intact.
3. **Given** a signed-in organizer, **when** they reschedule a booking with files, **then** its files remain accessible and the reschedule notice, calendar description and integration notification identify the same files.

### User Story 4 - Recover storage while keeping consultations private (Priority: P2)

An instance administrator identifies which organizer’s bookings consume storage and removes a selected file without reading a client’s intake documents.

**Why this priority**: Operators need to recover disk space while meeting Kestrel’s confidentiality commitment.

**Independent Test**: Use an administrator account outside a consultation to inspect usage, attempt to open the intake document, and delete it by file number.

**Acceptance Scenarios**:

1. **Given** bookings for two organizers, **when** the administrator opens one user’s Storage section, **then** only that organizer’s booking files contribute to the user total and file list. Opening file contents using admin privileges is denied.
2. **Given** an administrator selects a file for cleanup, **when** deletion succeeds, **then** the booking loses access to that file, storage usage reflects the deletion, and other booking copies remain available.

### Edge Cases

- A missing required response, a sixth file where five are allowed, a disallowed extension, an oversized file or a pasted link on an upload-only question must produce an actionable validation message. A file exactly at the size limit is accepted.
- A failed or interrupted upload can be retried. A staged file can be claimed only by its originating submission. Retrying the same confirmation cannot duplicate files or consume another seat’s allowance.
- A broken share link leaves a failed entry on a successful booking. A slow import shows as pending. Neither case produces an Open link to nonexistent bytes.
- At the exact start time the attendee’s editing window closes. Rescheduling uses the updated start and end. Cancellation or rejection closes editing and starts the shorter retention period.
- A file number paired with an unrelated booking link grants no access. Reuse of a missing, deleted or differently owned file discloses no information about another contributor.
- When opening a format the browser cannot display, Download still returns the original. File contents must never gain access to the viewer’s booking session.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Hosts can configure an Attachments booking question with a label, required setting, maximum of 1–5 files (default 3) and Allow links (default on). Support personal, collective, round-robin, seated, recurring, instant, paid and requires-confirmation bookings.
- **FR-002** — Accept PDF, DOC, DOCX, XLS, XLSX, PPT, PPTX, TXT, CSV, PNG, JPEG (including JPG), GIF, WebP, HEIC, SVG and ZIP by filename extension, case-insensitively. Enforce the operator’s per-file size limit (default 25 MB) for uploads, replacements, resources and imports.
- **FR-003** — Store and return the original bytes, filename and supplied content type. Open displays supported files in a new browser tab using its viewer. Download saves the original, including vector artwork and signed documents.
- **FR-004** — Begin staging device files on selection and associate completed uploads with the booking on successful creation. Discard unclaimed uploads after 24 hours. Reject attempts to claim expired or already claimed uploads for another booking.
- **FR-005** — After booking creation, import a durable copy from each submitted link. Support direct-download equivalents of Google Drive, Dropbox, OneDrive and Box share links, and ordinary file links including Nextcloud and company sites. Apply the instance’s webhook destination rules to the initial destination and every redirect, including operator-permitted internal hosts. Use the response filename when supplied, otherwise the last URL path segment, and preserve the response content type.
- **FR-006** — Limit each import to 60 seconds and the configured file size. Show pending, ready or “Couldn’t fetch” on the Files card. A failure preserves the booking and presents the remote status and a safely displayed diagnostic message when available. Allow correction and retry before the meeting starts.
- **FR-007** — Assign each stored booking file a unique sequential instance-wide number displayed as F- followed by digits. Use the same number in every reference to that copy. Replacement preserves it. Copying a resource or reusing a file assigns a new number.
- **FR-008** — The Files card on the booking link lists the booking’s attendee files and resource copies with name, size, number, contributor name and email, and Open and Download for ready files. The link authorizes access only to its booking. Before the start, link holders can add to configured questions within their allowance, replace or remove booking files, and request reuse.
- **FR-009** — Reuse accepts an earlier file number across hosts on the same instance. The earlier contributor’s email must match the attendee’s email on the destination booking and the requester must demonstrate control of that address before a copy is disclosed. Reuse counts toward the destination question’s limit.
- **FR-010** — In the host’s bookings list, show a paperclip and file count for bookings with files. The signed-in organizer and hosts assigned to the event type may list, open, download and remove any booking file from details. Other signed-in users gain no host privileges.
- **FR-011** — Only the event type owner may manage up to five pre-read files in Resources. Copy the current set when each booking is created, attribute copies to the owner, and make them available immediately. Resource copies do not consume attendee allowances. Removing a booking copy leaves the event type original available.
- **FR-012** — Each seat receives the full configured limit per question. Seat links open the shared booking folder. Preserve contributor attribution and seat allowances independently, including when a later seat joins a booking that already has resources.
- **FR-013** — Attendee and host booking and reschedule emails list each ready file’s number, name, size and Open link. Initial emails wait for imports to settle or 90 seconds, whichever comes first. Calendar descriptions list file numbers and names. Resource delivery starts with the first booking email.
- **FR-014** — Signed BOOKING_CREATED, BOOKING_RESCHEDULED and BOOKING_ATTACHMENTS_CHANGED notifications expose an attachments list with number, name, size, contentType and a booking-authorized attendee-style URL per ready file. Emit change notifications for additions, replacements, removals, reuse and completed imports so subscribers can retrieve the current set.
- **FR-015** — Daily cleanup deletes booking files due 90 days after the booking ends or 30 days after cancellation or rejection, measured from that action. Event type originals remain until removed by the owner or their event type is deleted. Expiry of one copy preserves all independently retained copies.
- **FR-016** — Settings → Admin → Users → Edit provides organizer storage totals and rows showing file number, name, size and booking date with Delete. Show instance-wide attachment bytes as well. Administrator status alone must never grant file contents, preview, download or a usable booking link.
- **FR-017** — Fresh installations support attachment storage without additional setup. Operators can select instance database or S3-compatible storage, configure its bucket, region, endpoint and credentials, and adjust the default per-file limit. User-visible file operations and permissions are identical with either choice.
- **FR-018** — Administrators control the operational booking-attachments flag in Settings → Admin → Flags. Enable it for design partners at beta on 9 February 2027 and by default at GA on 16 March 2027 (v6.4). Existing bookings require no backfill.
- **FR-019** — Record file added, replaced, removed and reused activities in the booking audit with actor email. Measure event types using questions or resources, bookings with files, resource downloads, bytes stored, import success by host domain and median download duration. Record the import destination, outcome and elapsed time without disclosing private share credentials in logs.

### Key Entities

- **Attachments question** — An event type prompt with its own required setting, file allowance and link preference.
- **Staged file** — A temporary upload awaiting its originating booking confirmation, with an expiry and a single claim.
- **Booking attachment** — A booking’s numbered copy, originating from an upload, link, earlier file or resource. It carries contributor details, file metadata, import state and retention tied to the booking.
- **Event type resource** — An owner-managed original available for copying into new bookings.
- **Booking and seat** — The booking defines the shared file collection. A seat identifies the attendee’s submission and allowance within a seated booking.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — By day 60 after GA, at least 20% of active event types use an Attachments question or Resources.
- **SC-002** — By day 60, fewer than 5% of Fernwood interview bookings prompt a recruiter’s résumé-request email within one day, down from 31%.
- **SC-003** — Over the first 60 days after GA, the daily rate of attachment-tagged support threads falls by at least 70% against the baseline of 212 threads in 90 days.
- **SC-004** — In acceptance testing, every supported format round-trips byte-for-byte. A recruiter can find the submitted résumé from booking details, and a coaching client can open the pre-read from the first booking email without contacting the host.
- **SC-005** — In access tests, zero files can be read using administrator status alone, a number alone or a link to an unrelated booking.

## Assumptions

- G4 and Kestrel’s commitment resolve the conflict with FR-16 in the PRD. Admin cleanup uses listed metadata. Opening contents requires separate booking access.
- The PRD explicitly specifies one shared folder even for seated events. Seat holders can see other contributors’ files, names and emails. The booking form must explain this audience before submission. Hosts needing private intake use separate bookings.
- A typed email and a short file number are insufficient proof of identity across bookings. An account-free confirmation sent to the matching mailbox satisfies FR-009. Ordinary within-booking access continues to use the confirmation link.
- Each recurring occurrence gets independent copies and retention dates. A new seat adds its contributions to the existing session without duplicating resources. Pending approval and unpaid bookings receive resources at creation as requested.
- For this release, HEIC uses the original file without a JPEG preview, the five-file ceiling applies per question per seat, and retention periods are instance-wide and fixed. Zoom and Google Meet descriptions that carry booking details list numbers and names only.
- Treat an event type with at least one booking in the 60-day measurement window as active. Compare support volumes as daily rates to account for the different window lengths.
- Delivery depends on existing booking and seat links, signed-in host assignments, owner permissions, email delivery, calendar descriptions, signed webhooks, booking audit, operational flags and scheduled cleanup.
- Editing, annotation, e-signature, API v2, platform atoms, Routing Forms, per-user quotas and uploading files into calendar providers are outside this release.
