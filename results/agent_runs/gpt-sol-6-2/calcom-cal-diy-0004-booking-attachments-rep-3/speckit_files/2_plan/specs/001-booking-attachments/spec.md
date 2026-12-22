# Feature Specification: Booking Attachments

**Feature Branch**: Detached checkout

**Created**: 2026-12-09

**Status**: Draft

**Input**: Booking Attachments PRD covering attendee files, event resources, delivery, and storage oversight.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Send files when booking (Priority: P1)

An event owner adds an Attachments question so attendees can send documents during booking and hosts can find them before the meeting.

**Why this priority**: Collecting files at booking eliminates the follow-up email.

**Independent Test**: Configure a required question and book with a local file and a share link. Review the resulting booking as its host.

**Acceptance Scenarios**:

1. **Given** a required question that accepts three files and links, **when** an attendee selects a PDF and enters a supported share link, **then** the upload starts immediately, confirmation claims it once, and a successful link import becomes a stored copy.
2. **Given** a link that returns a permission error, **when** the attendee confirms, **then** the booking succeeds and the Files card shows “Couldn't fetch” with an actionable error.
3. **Given** a missing required response, unsupported extension, oversized file, or excess file, **when** submitted, **then** the attendee sees what to correct and invalid files are excluded.
4. **Given** a 40-seat session, **when** each attendee submits the allowed number of files, **then** the host sees the entire session's files and each seat link exposes only its own submissions and shared resources.

### User Story 2 - Deliver event resources (Priority: P1)

An event owner publishes pre-reads so each attendee receives them as soon as their booking is made.

**Why this priority**: Attendees need preparation time, including for paid and pending bookings.

**Independent Test**: Publish five resources, make a booking, then update the event's resources and make another booking.

**Acceptance Scenarios**:

1. **Given** an event with five resources, **when** an attendee books, **then** the Files card and first booking email expose five individually numbered copies to that attendee without making them visible on the public booking form.
2. **Given** an existing booking, **when** the event owner removes or replaces a resource, **then** its earlier booking copy remains available and subsequent bookings receive the updated resource set.

### User Story 3 - Find and manage booking files (Priority: P2)

Attendees manage their submissions before the meeting. Hosts find and remove files from their booking details.

**Why this priority**: Participants can correct uploads and retrieve documents from the booking itself.

**Independent Test**: Open a booking as its attendee, assigned host, and an unrelated user. Exercise file changes and access before and after the start.

**Acceptance Scenarios**:

1. **Given** a valid attendee booking link and an upcoming meeting, **when** the attendee adds, replaces, or removes their own file, **then** the applicable limit is enforced, replacement keeps its file number, and the booking reflects the change.
2. **Given** a prior file from the same verified attendee, **when** the attendee proves access to that identity and requests reuse by number on another host's booking, **then** a copy gets a new number. A number and a matching typed email alone grant no access.
3. **Given** files on a booking, **when** the organizer or an assigned host opens booking details, **then** the list shows a paperclip count and details offer Open, Download, and Remove.
4. **Given** a file number alone, an unrelated booking link, or an unrelated host session, **when** someone tries to view or change the file, **then** access is denied without revealing its details.

### User Story 4 - Keep booking communications consistent (Priority: P2)

Participants and authorized integrations can locate the files from booking communications.

**Why this priority**: Attendees, hosts, and downstream systems use different channels to prepare for the same booking.

**Independent Test**: Create and reschedule a booking with files, then change an attachment and compare the booking, emails, calendar description, and webhook deliveries.

**Acceptance Scenarios**:

1. **Given** ready files when communications are generated, **when** a booking is created or rescheduled, **then** each recipient's email lists the permitted files with working Open links and the calendar description lists the permitted names and numbers.
2. **Given** an authorized subscriber, **when** a booking is created, rescheduled, or its ready file set changes, **then** the signed delivery contains the current attachment list within its authorized scope.

### User Story 5 - Manage storage without reading files (Priority: P3)

An instance administrator can see how much storage bookings consume and reclaim it without reading participants' documents.

**Why this priority**: Operators need to recover disk space while preserving booking confidentiality.

**Independent Test**: Sign in as an administrator who is unaffiliated with a booking and inspect user storage, attempt to open a file, and delete the stored file.

**Acceptance Scenarios**:

1. **Given** an organizer with stored booking files, **when** the administrator opens the user's Storage section, **then** they see total bytes and cleanup entries with number, size, and booking date. The admin role grants no file content, file names, or Open links.
2. **Given** an expired or administratively deleted attachment, **when** a participant opens its old link after cleanup, **then** the file is unavailable and storage reporting reflects the deletion.

### Edge Cases

- A staging reference expires after 24 hours, is bound to its originating booking attempt, and can be claimed once. A failed booking can retry an unclaimed upload within the staging window.
- Retries and simultaneous changes must preserve limits, avoid duplicate files, and leave the prior file intact if replacement fails.
- Pending and failed imports reserve a file slot until removed or replaced. Oversized, timed-out, or disallowed responses become failed imports. Error details must be safe to display.
- At the exact meeting start, attendee mutation ends. Rescheduling updates the effective start and end used for access and retention.
- Removal or expiry of an original leaves previously authorized copies intact. Late import completion after deletion cannot restore a removed file.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Event owners MUST be able to configure a labeled optional or required Attachments question with a limit of one to five files (default three) and links enabled by default. The question MUST work on personal, collective, round-robin, seated, recurring, paid and requires-confirmation events.
- **FR-002** — The system MUST accept PDF, DOC, DOCX, XLS, XLSX, PPT, PPTX, TXT, CSV, PNG, JPG/JPEG, GIF, WebP, HEIC, SVG and ZIP by extension, up to the operator's per-file cap (25 MB by default). It MUST preserve original bytes and supplied media type. Open MUST use the original filename and browser viewing when supported, with uploaded active content isolated from the booking application's origin. Download MUST save the original file.
- **FR-003** — Device uploads MUST begin on selection. Successful booking confirmation MUST claim each completed upload once. Unclaimed uploads MUST expire at 24 hours and be removed by daily cleanup.
- **FR-004** — The system MUST import enabled share links after booking creation. It MUST support direct downloads from Google Drive, Dropbox, OneDrive and Box share links, and ordinary URLs including operator-authorized private hosts such as Nextcloud. It MUST apply the existing webhook destination policy as a baseline and check destination authorization throughout redirects. Each fetch MUST honor the file-size cap and a 60-second timeout. Use the remote filename, falling back to the final URL's last path segment, and preserve the remote media type. Failure MUST leave the booking intact and display “Couldn't fetch” with remote status and a safe error summary when available. Booking emails awaiting imports MUST be released when imports finish or after 90 seconds, whichever occurs first.
- **FR-005** — Every stored attachment MUST have an instance-wide unique F-number. The Files card MUST show the permitted entries with name, size, number, uploader name and email, import status when applicable, and Open and Download for ready files.
- **FR-006** — Signed-in organizers and assigned event hosts MUST be able to list, open, download and remove any file on their booking. An attendee link MUST authorize access only within its booking and attendee or seat scope. A file number alone MUST grant no access.
- **FR-007** — Before the meeting starts, an authorized attendee MUST be able to add, replace, remove and reuse files within their own question allowance. Replacement MUST preserve the file number. Each seat MUST have independent limits, and hosts MUST see all seat files together. Event resources MUST be excluded from attendee limits and changes.
- **FR-008** — Reuse MUST require verified control of the destination attendee identity and a match with the original attendee uploader's email. Eligible ready files MUST be copied under a new number across bookings on the same instance, including across hosts.
- **FR-009** — The event owner MUST be able to manage up to five resources from the Resources tab using the same acceptance rules as uploads. Each booking MUST receive its own numbered resource copies at creation, attributed to the event owner. Paid and pending bookings MUST receive copies at creation.
- **FR-010** — Initial and reschedule emails MUST list ready authorized files with number, name, size and Open link. Calendar descriptions MUST list authorized file numbers and names. Shared calendar descriptions MUST exclude seat-private and other attendee-private file metadata.
- **FR-011** — Authorized signed booking-created, booking-rescheduled and booking-attachments-changed webhooks MUST include the current ready attachment list with number, name, size, media type and a scoped Open link. Adds, removals, replacements, reuse, and completed imports that change the ready set MUST trigger the change notice.
- **FR-012** — Daily cleanup MUST delete booking files 90 days after booking end or, for cancelled or rejected bookings, 30 days after that status change. Event resource originals MUST remain until removed by the event owner or the event type is deleted.
- **FR-013** — Admin user Storage MUST show bytes attributable to bookings organized by the user and entries with file number, size and booking date, with a Delete action. Admin storage reporting MUST also show instance-wide bytes. Administrative privileges MUST confer cleanup and accounting access only.
- **FR-014** — Operators MUST be able to toggle Booking Attachments. Rollout MUST support design-partner beta on 9 February 2027 and default enablement at GA on 16 March 2027 (v6.4). Operators MUST be able to select built-in storage by default or configure S3-compatible storage, and set the upload cap. Existing bookings start without backfilled attachments.
- **FR-015** — Reporting MUST count event types with the question, bookings with files, and resource downloads. Import monitoring MUST record the destination domain, outcome and duration to measure success by domain and median duration. Booking audit MUST record file added, replaced, removed and reused actions with the acting identity's email.

### Key Entities

- **Booking attachment** — Numbered record for an upload, link import, reuse copy or resource copy, with booking, uploader, access scope, original file metadata and import status.
- **Staged upload** — Temporary, single-use upload associated with a booking attempt and an expiration time.
- **Event resource** — Owner-managed source file on an event type that is copied onto bookings.
- **Booking participant** — Organizer, assigned host, attendee or seat holder whose access governs file visibility and actions.
- **Stored file** — Original bytes associated with an attachment or resource and counted toward storage usage.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Within 60 days of GA, at least 20% of active event types use the question or Resources.
- **SC-002** — Within 60 days of GA, fewer than 5% of Fernwood interview bookings require a resume follow-up.
- **SC-003** — The rate of attachment-tagged support threads falls at least 70% in the first 60 days after GA versus the pre-launch 90-day daily average.
- **SC-004** — In release acceptance, all 40 attendees in a seated session can submit the configured maximum. Each seat holder can retrieve their own files and every shared resource, and the host can retrieve all files.
- **SC-005** — Every accepted file in the supported-format acceptance set can be downloaded byte-for-byte, and every first booking email in the resource delivery tests includes the permitted pre-reads.

## Assumptions

- HEIC uses native browser support or download. JPEG previews, browser editing, annotation, e-signature, API v2 and platform atoms support, Routing Forms attachments and per-user quotas are outside this release.
- The five-file ceiling applies per question response or seat. Retention is instance-wide with the fixed periods above. Zoom and Google Meet descriptions follow the calendar rule and contain eligible file numbers and names only.
- Booking links are bearer credentials scoped to their recipient. For seated events a seat reference is required for attendee file access. Attendees see and manage their own submissions and can open shared resources. Host access covers the whole booking. This resolves the conflict between booking-wide sharing and the privacy goal.
- Verified email control is required for reuse because booking form email is self-entered. Reuse is limited to prior attendee submissions, including previous reuse copies.
- Admin cleanup excludes filenames and content even though the PRD's storage story requests both. An administrator who is also a booking participant receives the access associated with that participant role.
- Import logging omits full share URLs because they can contain access credentials. Private network destinations require operator authorization and redirects are subject to the same checks as the original destination.
- A submitted link counts toward a required response while its import runs. Late successful imports appear on the booking and change webhook after initial email delivery. Existing booking identity, audit, calendar and subscription services provide the corresponding integration points. Attachment webhook delivery requires explicit authorization for the recipient to receive the included files, including private seat files.
- Booking emails and calendar events are snapshots at creation or reschedule. Live views and change webhooks reflect subsequent changes. Recurring bookings apply attachment rules to each occurrence.
