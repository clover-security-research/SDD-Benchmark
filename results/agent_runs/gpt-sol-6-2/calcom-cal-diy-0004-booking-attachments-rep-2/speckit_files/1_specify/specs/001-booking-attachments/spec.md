# Feature Specification: Booking Attachments

**Feature Branch**: Detached checkout

**Created**: 2026-12-09

**Status**: Draft

**Input**: Booking Attachments product requirements document, approved for build.

## User Scenarios & Testing

### User Story 1 - Send files while booking (Priority: P1)

An attendee sends a resume, intake form, or site plan while booking. The organizer finds it with the appointment.

**Why this priority**: This removes the follow-up request that attendees frequently miss.

**Independent Test**: Configure a required Attachments question, book with a file, and open and download the original from the host's booking details.

**Acceptance Scenarios**:

1. **Given** a required question allowing three files, **when** the attendee selects an accepted file, **then** the transfer starts immediately and the completed transfer can be used to confirm the booking. Empty, oversize, unsupported, and over-limit submissions show a correctable error.
2. **Given** links are enabled, **when** a supported share link imports successfully, **then** the booking contains a copy that remains available after the share link is revoked.
3. **Given** a valid link is accepted for import, **when** the source denies access, **then** the booking succeeds and the Files card shows a failed entry with a safe error summary and a way to retry.
4. **Given** candidates join a 40-seat session, **when** each submits the configured maximum, **then** each seat has its own allowance and the organizer sees the complete session list.

### User Story 2 - Deliver pre-read resources (Priority: P1)

An event type owner provides materials that attendees receive when their bookings are created.

**Why this priority**: Attendees can prepare immediately, even when a session is weeks away.

**Independent Test**: Publish a workbook from Resources and create a booking without an Attachments question.

**Acceptance Scenarios**:

1. **Given** a workbook is configured, **when** a paid or pending-confirmation booking is created, **then** its Files card shows the workbook immediately and the first booking email links to it.
2. **Given** an existing booking has a copy, **when** the owner removes the original resource, **then** new bookings omit it and the existing booking retains its copy through its normal lifecycle.

### User Story 3 - Review, update, and reuse files (Priority: P2)

Attendees manage their submissions before the meeting. Organizers and assigned hosts review and clean up the booking's files.

**Why this priority**: Participants can correct mistakes and returning attendees can reuse documents.

**Independent Test**: With two bookings and a previously submitted file, verify replace, remove, and reuse through the booking and host views.

**Acceptance Scenarios**:

1. **Given** a verified attendee with an upcoming booking, **when** they replace their file, **then** its number stays the same and opening it returns the replacement bytes. After the start time, attendee edits are unavailable.
2. **Given** a verified attendee owns a previous file, **when** they enter its number on an eligible booking with another host, **then** a copy appears with a new number. Matching an email typed into a form alone never authorizes reuse.
3. **Given** a booking contains files, **when** an assigned host opens the booking in the host list, **then** they see a paperclip and count, can open or download available files, and can remove a duplicate.
4. **Given** attendees have different seats, **when** they open their seat links, **then** each sees the resources and their own submissions. Each host sees all submissions.

### User Story 4 - Receive file information in existing workflows (Priority: P2)

Attendees and hosts can refer to numbered files from email and calendar entries. Authorized subscribers can retrieve files from booking notifications.

**Why this priority**: Hosts can use their existing workflow, including recruiting integrations.

**Independent Test**: Create, modify, and reschedule a booking with attachments and inspect the resulting emails, calendar descriptions, and signed webhook events.

**Acceptance Scenarios**:

1. **Given** the booking has available files, **when** a booking or reschedule email is sent, **then** recipients see each file in their access scope with number, name, size, and an Open link. Calendar descriptions include numbers and names within the calendar audience's access scope.
2. **Given** an authorized subscriber receives a creation, reschedule, or attachment-change notification, **when** it follows an attachment link, **then** it can retrieve the corresponding available file within the subscription's authorized scope.

### User Story 5 - Inspect and reclaim storage (Priority: P2)

An instance administrator monitors storage by organizer and deletes files when needed.

**Why this priority**: Operators can recover capacity while honoring participant confidentiality.

**Independent Test**: Open an organizer's Storage section as an administrator with no booking role, review usage, and delete an attachment.

**Acceptance Scenarios**:

1. **Given** an administrator has no participant access, **when** they inspect storage, **then** they can see the usage and permitted file inventory and delete an attachment. Attempts to open or download it are denied.
2. **Given** staged files and bookings have crossed their applicable retention deadlines, **when** daily cleanup runs, **then** their expired copies disappear and active resource originals remain available.

### Edge Cases

- Failed or pending link entries count toward the limit until removed or replaced. A valid submitted link satisfies the required question at confirmation even if it later fails.
- Expired or previously claimed staging references are rejected. Failed booking attempts leave no attached files. Repeated or concurrent claims and edits must honor the file limit and avoid duplicate attachments.
- Failed replacements preserve the current available file. Removed or expired numbers and unavailable reuse sources produce a generic unavailable response.
- Booking access for one booking cannot open a file belonging to another. File numbers alone grant no access. Seat access cannot expose other seats' file metadata.
- Files that cannot safely display inline, including SVG, remain available as downloads with their original bytes. Browser support determines which other files can preview.
- A reschedule preserves attachments and uses the current booking times. A booking that is cancelled or rejected uses the cancellation or rejection date for expiry.
- If link import outlasts the first email's wait, the booking page reflects the eventual result and authorized subscribers receive the subsequent change.

## Requirements

### Functional Requirements

- **FR-001**: Hosts MUST be able to configure an Attachments question with label, required setting, a 1–5 file limit (default 3), and an Allow links option (default on) on personal, collective, round-robin, seated, recurring, paid, and requires-confirmation event types.
- **FR-002**: Uploads, linked files, replacements, and resources MUST accept PDF, DOC, DOCX, XLS, XLSX, PPT, PPTX, TXT, CSV, PNG, JPG/JPEG, GIF, WebP, HEIC, SVG, and ZIP by extension, subject to a configurable per-file limit of 25 MB by default. The system MUST preserve the original bytes, filename, and reported media type as metadata.
- **FR-003**: Selecting a local file MUST start staging immediately. Booking confirmation MUST associate the completed uploads and copies of current resources with the booking as part of creation. Unclaimed uploads MUST expire after 24 hours.
- **FR-004**: The system MUST import accepted links after creation, support Google Drive, Dropbox, OneDrive, and Box share links, and support direct file links and redirects approved by the instance's file-source policy. Operators MUST be able to authorize a designated internal file service such as Nextcloud. The policy MUST apply to every destination in the import. Imports MUST stop at the configured size limit or after 60 seconds. Filename comes from the download's suggested filename when available and otherwise from its final URL path. Media type comes from the source response. Failed imports MUST preserve the booking and show a safe status and error summary without rendering remote content.
- **FR-005**: Each booking attachment MUST receive a unique instance-wide F-number. A successful replacement MUST retain that number. Copies for reuse and resources MUST receive new numbers.
- **FR-006**: The Files card and host details MUST show permitted files with number, name, size, uploader name and email, and relevant import status. Available files MUST offer Open and Download. Open MUST use the browser's viewer where supported and safe. The host booking list MUST show a paperclip and file count when files are present.
- **FR-007**: The booking organizer and assigned hosts MUST be able to list, open, download, and remove the booking's files. The booking link MUST grant access to the permitted booking files. For seated bookings, a valid seat link MUST identify the seat and limit attendee access to its submissions and shared resources.
- **FR-008**: Before the meeting starts, attendees MUST be able to add, replace, remove, and reuse their own submissions within the question's allowance. A seat MUST have its own allowance. Resources MUST be excluded from that allowance and managed by hosts.
- **FR-009**: The system MUST support reuse across hosts on the same instance. It MUST verify control of the attendee email before copying an available attendee submission with a matching uploader email. Reuse MUST preserve the original bytes, leave the source in place, and enforce the target booking's eligibility and limits.
- **FR-010**: Event type owners MUST be able to manage up to five files in the Resources tab. Booking creation MUST copy those files with resource attribution and the event type owner's uploader details. Resource copies MUST follow booking attachment retention.
- **FR-011**: Initial and reschedule booking emails for hosts and attendees MUST include number, name, size, and a scoped Open link for every available file accessible to the recipient. Initial emails MUST wait for started link imports to finish for up to 90 seconds after booking creation. Calendar descriptions MUST list authorized file numbers and names.
- **FR-012**: Signed `BOOKING_CREATED`, `BOOKING_RESCHEDULED`, and `BOOKING_ATTACHMENTS_CHANGED` notifications MUST include an attachments list with number, name, size, media type, and a scoped Open link for each available file the subscriber may access. The change event MUST cover additions, replacements, removals, reuse, and completed imports. Links MUST grant access only within the authorized file scope.
- **FR-013**: Daily cleanup MUST delete booking files 90 days after the booking ends or 30 days after cancellation or rejection, using the applicable deadline. Resource originals MUST remain until the owner removes them. Cleanup MUST reclaim bytes when the last reference expires or is removed.
- **FR-014**: The administrator's user edit page MUST show Storage with total attachment bytes for bookings organized by that user and an inventory with number, name, size, booking date, and Delete. Instance-wide storage totals MUST also be available to administrators. The admin role alone MUST grant no file content access.
- **FR-015**: The booking-attachments feature flag MUST enable design-partner beta on 9 February 2027 and be on by default for GA on 16 March 2027 (v6.4). A fresh install MUST support attachments without external storage configuration. Operators MUST be able to choose built-in or S3-compatible storage. Existing bookings MUST require no backfill.
- **FR-016**: The system MUST report adoption by event type, bookings with files, resource downloads, and import success and median duration by source domain. Import records MUST show source with sensitive URL details redacted, final status, and duration. Booking audit history MUST record add, replace, remove, and reuse with the actor's email.

**Release scope**: Browser editing and annotation, e-signatures, API v2, platform atoms, Routing Forms, and per-user storage quotas are excluded. Files are delivered through the booking experience and its existing communications.

### Key Entities

- **Booking attachment** — A numbered file or import entry associated with a booking, with uploader, optional seat ownership, origin (upload, link, reuse, or resource), filename, size, media type, status, and lifecycle dates.
- **Staged upload** — A completed local file transfer awaiting claim by an eligible booking submission, with a 24-hour lifetime.
- **Event type resource** — A file managed by the event type owner and copied onto newly created bookings.
- **Attachment access** — The relationship between a booking file and a permitted host, booking or seat link holder, or explicitly authorized subscriber.
- **Storage inventory** — File metadata and usage totals grouped by booking organizer for administrative cleanup.

## Success Criteria

### Measurable Outcomes

- **SC-001**: By 60 days after GA, at least 20% of active event types use an Attachments question or Resources.
- **SC-002**: By 60 days after GA, fewer than 5% of Fernwood Talent interview bookings generate a resume follow-up email within a day of booking.
- **SC-003**: By 60 days after GA, attachment-tagged support threads fall by at least 70% against the PRD's prelaunch rate of 212 per 90 days, comparing equivalent daily rates.
- **SC-004**: In release acceptance, a 40-seat session accepts up to five submissions per seat and displays all 200 to assigned hosts, with zero cross-seat exposures.
- **SC-005**: In release acceptance, each accepted file format downloads byte-for-byte unchanged, all configured resources appear in the first booking email, and no link import delays that email by more than 90 seconds.
- **SC-006**: In release acceptance, each supported booking kind can deliver a file to the host without follow-up, and attempts by a user with admin privileges alone to read file contents are denied.

## Assumptions

- Participant confidentiality takes precedence over the admin Open action described in FR-16 of the PRD. Administrators can review the requested inventory and delete files. They can open files only through independent booking access.
- The Files card shares submissions with participants on non-seated bookings. Separate seat holders see only their own submissions and shared resources, while hosts see the full session. Attendee edits affect their own submissions. The booking or seat link provides scoped access to that booking, and email control is independently verified for cross-booking reuse.
- Link imports support authorized internal services through explicit operator configuration. Existing webhook URL policy informs general eligibility, and file imports enforce destination restrictions across redirects. Failure messages and logs expose only information appropriate to their audience.
- Browser Open is available for safe inline formats. SVG and other active or unsafe content uses download. Original bytes and reported media types are retained as metadata.
- Webhook subscribers need explicit authorization to receive files, and their links are scoped to the corresponding file. Shared calendar audiences receive only metadata available to all intended viewers.
- HEIC receives no generated JPEG preview. The limit remains five files per seat. Retention is fixed for the release. Calendar and conferencing descriptions list permitted numbers and names without file links.
- Each recurring occurrence that creates a booking receives its own attachment copies, with its own expiry. Existing booking and seat flows, booking notifications, audit history, and administrator settings are dependencies.
