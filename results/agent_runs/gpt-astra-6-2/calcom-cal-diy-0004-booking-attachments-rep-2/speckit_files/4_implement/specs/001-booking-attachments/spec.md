# Feature Specification: Booking Attachments

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved PRD, “Booking Attachments: files that travel with the booking”

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Send a document to the host (Priority: P1)

A candidate can submit a resume while booking. The recruiter can find it without asking the candidate to send it again.

**Why this priority**: Missing resumes currently prompt follow-up on 31% of Fernwood interview bookings.

**Independent Test**: Book once with a device file and once with a shared link. Compare each recruiter's download with the original.

**Acceptance Scenarios**

1. **Given** a required resume question, **when** a candidate selects a PDF, **then** uploading starts immediately and the completed booking shows the named and numbered resume to the recruiter.
2. **Given** an allowed Nextcloud link, **when** import completes and the source is removed, **then** the recruiter can still open the booking copy.
3. **Given** a link requiring permission, **when** import fails, **then** the booking stands and the candidate sees the failure and can correct the link.

### User Story 2 - Receive a pre-read (Priority: P1)

A coach adds a workbook once and clients receive their own booking copy.

**Why this priority**: Clients need the workbook in the first booking message to start preparing.

**Independent Test**: Add a workbook, book a session, follow the first email, then change the event type's workbook.

**Acceptance Scenarios**

1. **Given** a paid or approval-required session, **when** the booking is created, **then** its workbook is available even while payment or approval is pending.
2. **Given** an existing booking, **when** the owner changes the resource, **then** the existing copy remains readable and the next booking receives the updated workbook.

### User Story 3 - Review and maintain booking files (Priority: P1)

Participants use the Files card to review documents and correct submissions. A group-session host can review resumes together.

**Why this priority**: The booking must remain a dependable record through changes and reschedules.

**Independent Test**: Book two seats, replace one submission, inspect both seat links and the host view, then reschedule.

**Acceptance Scenarios**

1. **Given** a seat at its limit, **when** another candidate books, **then** the new seat has its full allowance, the host sees both seats' submissions, and each candidate sees only their seat's submissions and shared resources.
2. **Given** a file before the start, **when** its attendee replaces it, **then** the same number opens the replacement and the reschedule message reflects its current name and size.
3. **Given** a host removes a duplicate, **when** the booking is reopened, **then** its paperclip count and file list agree and the removed copy is inaccessible.

### User Story 4 - Reuse a previous submission (Priority: P2)

A returning candidate quotes the number from an earlier email to share a resume with another recruiter.

**Why this priority**: Reuse saves repeat uploads across interview rounds.

**Independent Test**: Reuse a resume with a different host on the same instance, then remove its original.

**Acceptance Scenarios**

1. **Given** a returning attendee with verified access to the original submission, **when** they enter its number, **then** the new booking receives an independent copy with a new number.
2. **Given** someone knows the candidate's number and email, **when** they type those details without proving access, **then** no copy or information about the original is disclosed.

### User Story 5 - Reclaim storage privately (Priority: P2)

An instance administrator can identify large files and free disk space while honoring consultation confidentiality.

**Why this priority**: Kestrel delegates disk maintenance to a contractor outside the consultation.

**Independent Test**: Open a user's Storage section as an administrator outside the booking and delete a selected file.

**Acceptance Scenarios**

1. **Given** an organizer with several bookings, **when** the administrator selects that organizer, **then** the file inventory and byte total cover only bookings they organize.
2. **Given** the administrator has no participant access, **when** they clean up a file, **then** storage usage falls and the administrator never receives the file contents.

### Edge Cases

- At the exact file-size limit an allowed file succeeds. One byte over, an unsupported extension, a sixth resource, or an attachment beyond the question limit produces an actionable validation error.
- An abandoned upload expires after 24 hours. Another booking attempt cannot claim it, and retrying a successful confirmation cannot duplicate its files.
- Pending and failed links occupy one question slot each. Correcting a failed link uses that slot. A required question needs at least one completed upload or accepted link before confirmation.
- At the scheduled start, attendee changes close. Rescheduling moves this cutoff and retention to the revised times. Cancellation or rejection closes attendee changes immediately.
- Simultaneous seat submissions each respect their own allowance. Copies retained by another booking survive deletion or expiry of the source.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Event owners can configure an Attachments question with a label, required setting, maximum of 1–5 files (default 3), and Allow links (default on). Apply it to personal, collective, round-robin, seated, recurring, instant, paid and approval-required bookings.
- **FR-002** Accept PDF, DOC, DOCX, XLS, XLSX, PPT, PPTX, TXT, CSV, PNG, JPEG (including JPG), GIF, WebP, HEIC, SVG and ZIP by extension, case-insensitively. Apply the operator's per-file limit (default 25 MB) to uploads, imports and resources. Preserve original bytes, filename and supplied content type on retrieval.
- **FR-003** Start each device upload upon selection. Associate completed uploads with the submitting booking attempt and question, claim them when the booking is created, and discard unclaimed uploads at 24 hours. A completed upload requires no second transfer at confirmation.
- **FR-004** When links are enabled, accept Google Drive, Dropbox, OneDrive and Box share links for direct download, plus direct file links including Nextcloud and company websites. Apply the instance's webhook destination policy throughout, including rewritten addresses and redirects. Permit internal destinations only as allowed by that policy.
- **FR-005** Import a durable copy after booking creation. Use the response filename when supplied, otherwise the final URL path segment, and retain the response content type. Stop at the size limit or 60 seconds. Show pending imports, then the file or “Couldn't fetch” with the remote status and safe explanatory text when available. Allow correction and retry before start. Import failures never cancel the booking.
- **FR-006** Assign every booking file a unique, instance-wide sequential number displayed as F-<n>. Keep it on replacement and issue a fresh number for each resource or reused copy. A number alone grants no access.
- **FR-007** The Files card groups all files visible to the viewer and shows number, name, size, uploader name and email for each ready file. Open displays the file in a new tab where the browser supports its format. Download saves its original bytes. Opening untrusted files must not allow them to act as the signed-in user.
- **FR-008** The booking link grants access within its booking. Participants on an ordinary booking can see the shared files and add, replace or remove submissions until start, within the applicable question limits. A seat link confines attendee access and changes to that seat, plus read access to the booking's resources. A shared booking identifier alone cannot confer access to individual seat submissions.
- **FR-009** Before start, an attendee can reuse their own retained submission by number across hosts on the instance. Require matching attendee email and evidence of control of that email or the original attendee link. Reuse counts toward the destination question's limit and leaves the original unchanged.
- **FR-010** In Bookings, show a paperclip and file count for bookings with files. The signed-in organizer and assigned event-type hosts can list, open, download and remove files across the booking, including all seats, in booking details. Deny unrelated users these actions.
- **FR-011** Only the event-type owner manages up to five pre-reads in Resources. At booking creation, copy the current resources, attributed to the owner, independently of any attachment question or its limit. Keep originals until owner removal. Deliver copies in the Files card and first attendee message, including pending-payment and pending-approval bookings.
- **FR-012** Initial host and attendee emails and reschedule emails list every ready file visible to the recipient with number, name, size and Open link. Wait for imports to finish or 90 seconds, whichever comes first, before sending the initial email. Calendar descriptions show numbers and names visible to everyone receiving that description.
- **FR-013** Signed BOOKING_CREATED, BOOKING_RESCHEDULED and BOOKING_ATTACHMENTS_CHANGED notifications to the booking's configured subscribers carry an attachments list with number, name, size, contentType and a booking-scoped retrieval url for each ready file. Add, successful import, replace, remove and reuse update subscribers with the current list so an ATS can retrieve the correct resume.
- **FR-014** Daily cleanup deletes booking copies due 90 days after booking end or 30 days after cancellation or rejection, using the latter rule for cancelled or rejected bookings. Removed files cease to open through previously issued links.
- **FR-015** In Settings → Admin → Users → Edit → Storage, show instance bytes, total attachment bytes for that user's organized bookings, and files by number, name, size and booking date. Administrators can delete individual files. Opening requires an independent right to read the booking file.
- **FR-016** Operators can toggle booking-attachments under Admin → Flags. Enable for design partners at beta (9 Feb 2027) and by default at GA (16 Mar 2027, v6.4). Offer built-in storage without setup and operator-configured S3-compatible storage with bucket, region, endpoint and credentials. Existing bookings require no backfill.
- **FR-017** Measure event types with attachment questions or resources, bookings containing files, resource downloads, instance bytes, and import success rate by host domain and median duration. Record import destination, status and duration without disclosing private share credentials. Record file added, replaced, removed and reused with the actor's email in booking activity.

### Key Entities

- **Attachments question** belongs to an event type and determines what an attendee may submit per booking or seat.
- **Staged upload** is a temporary file reserved for a booking attempt until claimed or expired.
- **Booking attachment** belongs to a booking and, for seat submissions, a particular seat. It records source (upload, link, reuse or resource), uploader, file number, filename, size, content type, bytes and import state.
- **Event-type resource** is an owner-managed original whose booking copies have independent lifetimes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** By day 60 after GA, at least 20% of active event types use an Attachments question or Resources.
- **SC-002** In that period, fewer than 5% of Fernwood interview bookings prompt a resume-request email within one day, down from 31%.
- **SC-003** The daily rate of attachment-tagged support threads over those 60 days falls by at least 70% from the baseline of 212 threads in 90 days.
- **SC-004** In acceptance testing, the host can retrieve a byte-identical copy for every supported format and the client can find the workbook from the first email for each supported booking kind.
- **SC-005** In a 40-seat session, the host can identify every submitted resume, and no candidate can view another seat's resume. An administrator outside the meeting can identify and delete a file without reading it.

## Assumptions

- Consultation privacy (G4) governs the conflict with FR-16's admin Open action. For independently booked seats, each seat is a distinct participant group. Regular multi-attendee bookings retain their shared folder. Signed subscribers configured by the host act for that host. Shared calendar and conference descriptions list only mutually visible names and numbers, with no file links.
- An email typed into a public form identifies a submission but does not prove ownership for cross-booking reuse. Reuse requires evidence of access as well as the PRD's email match.
- Attendees may change submissions in their authorized scope. Resource copies are attendee read-only so an attendee cannot replace an owner's pre-read for others. Each occurrence of a recurring booking receives independent copies.
- Keep original HEIC files without JPEG previews, the five-file ceiling per seat, and fixed instance-wide retention for this release. For measuring adoption, an active event type has at least one booking in the observation period.
- Dependencies are existing booking and seat links, host assignments, mail, calendars, signed webhook subscriptions, booking activity, feature flags and scheduled cleanup. Logging the import destination means retaining the domain and a redacted URL, without credentials or private share tokens.
- Browser editing, annotation, e-signature, platform atoms, API v2 attachment support, Routing Forms and per-user quotas are outside this release.
