# Feature Specification: Booking Attachments

**Feature Branch**: Detached checkout, feature directory `001-booking-attachments`  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved “Booking Attachments: files that travel with the booking” PRD and design-partner notes from 19 November 2026.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Send documents at booking time (Priority: P1)

A recruiter asks for a résumé. A candidate without an account supplies a file or share link and the recruiter finds a durable copy in booking details.

**Why this priority**: Missing documents cause follow-up emails and unprepared interviews.

**Independent Test**: Book an interview with one local PDF and one linked document, remove the original share and compare both host downloads with the originals.

**Acceptance Scenarios**:

1. **Given** a required question with two slots, **When** a candidate selects a file, **Then** upload starts immediately, confirmation waits for completion and a third submission is refused when both slots are occupied.
2. **Given** a valid booking with an inaccessible link, **When** import fails, **Then** the booking stands and the candidate sees the failure and can retry before start.
3. **Given** two candidates in one session, **When** both fill their allowance, **Then** the recruiter sees both sets with attribution and each candidate sees only their own submissions and shared resources.

### User Story 2 - Deliver private pre-reads (Priority: P1)

A coach distributes a workbook to everyone who books without publishing it on the event listing.

**Why this priority**: Clients need preparation time even while payment or approval is outstanding.

**Independent Test**: Book an event with resources and no upload question, then change the workbook and book again.

**Acceptance Scenarios**:

1. **Given** a visitor without a booking, **When** they view the event, **Then** they cannot access the workbook. **When** a booking is created, **Then** its Files card and first attendee email provide access.
2. **Given** an existing booking, **When** the owner replaces the workbook, **Then** only subsequent bookings receive the new version.

### User Story 3 - Manage files and reuse earlier work (Priority: P2)

A returning client copies a prior intake form by number, corrects it and checks what the host will receive.

**Why this priority**: Reuse saves repeat uploads while preserving earlier records.

**Independent Test**: Reuse a file with a different host, replace the copy and compare both bookings after rescheduling.

**Acceptance Scenarios**:

1. **Given** verified ownership, **When** reuse succeeds, **Then** the copy has a fresh number and replacement preserves that number and leaves the original unchanged.
2. **Given** an unrelated file number, **When** a visitor tries to open or reuse it, **Then** no file or identifying details are disclosed.
3. **Given** a rescheduled booking, **When** the new start arrives, **Then** attendee changes stop, authorized reads continue and the host can still remove duplicates.

### User Story 4 - Keep booking communications consistent (Priority: P2)

A recruiter checks the booking list, calendar and recruiting system for the same document numbers.

**Why this priority**: Consistent references avoid confusion between interview rounds.

**Independent Test**: Collect creation, change and reschedule notices for a booking with a delayed import.

**Acceptance Scenarios**:

1. **Given** a late import, **When** it succeeds after the initial email, **Then** the host count and change notice include the new file and the reschedule email lists it.
2. **Given** a removed file, **When** a recipient follows an older link, **Then** the file is unavailable and subsequent lists omit it.

### User Story 5 - Manage storage confidentially (Priority: P1)

An instance administrator identifies large bookings and frees space without reading client documents.

**Why this priority**: Confidentiality and disk capacity determine whether clinics can participate.

**Independent Test**: Compare a nonparticipant administrator's storage view with the organizer's view before and after cleanup.

**Acceptance Scenarios**:

1. **Given** a clinic booking, **When** an administrator inspects usage, **Then** they can identify and delete a large file but cannot preview or download it through their role.
2. **Given** expired and unexpired bookings sharing a workbook, **When** cleanup runs, **Then** only expired copies disappear and usage reflects remaining storage.

### Edge Cases

- An interrupted upload can be retried. A failed booking leaves no accessible partial booking files. Expired or already claimed uploads cannot be claimed again.
- Simultaneous submissions for the last slot admit at most one. Removing a pending import prevents late completion from restoring it.
- An unsupported extension, missing filename or oversized transfer fails even after redirection. A failed replacement leaves the previous file intact.
- Cancellation or rejection freezes attendee edits immediately. A reschedule preserves files and numbers and moves the start and retention deadlines.
- A forwarded ordinary booking link grants its holder the same booking access. A shared session identifier alone grants no seat access.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Hosts can add an Attachments question with a custom label, required switch, maximum of 1–5 files (default 3) and Allow links enabled by default. Support personal, collective, round-robin, seated, recurring, paid and approval-required events.
- **FR-002** Enforce each question's limit across uploads, links and reused copies per booking or per seat. Reject links when disabled. Required questions need at least one completed upload or accepted link at submission. Pending links reserve slots. Failed links allow retry or replacement in their slot. Resources consume no question slots.
- **FR-003** Accept PDF, DOC, DOCX, XLS, XLSX, PPT, PPTX, TXT, CSV, PNG, JPG/JPEG, GIF, WebP, HEIC, SVG and ZIP by case-insensitive extension for every source. Accept files up to and including the operator limit (default 25 MB). Preserve original bytes, filename and reported content type without conversion.
- **FR-004** Start each selected upload immediately. Only the originating booking flow may claim its temporary files once on successful creation. Delete unclaimed uploads at 24 hours. Attach local files and resource copies at creation, including before payment or host approval.
- **FR-005** After creation, retrieve independent copies from Google Drive, Dropbox, OneDrive (including short links), Box, Nextcloud and direct website links. Resolve the first four providers' share links to downloads. Apply the instance's webhook destination rules to every destination and redirect, including explicitly permitted internal servers. Prefer the supplied download filename, otherwise use the final address's last path segment. Preserve the response content type.
- **FR-006** Show pending imports, then ready files or “Couldn't fetch” with safe remote status and message when available. Give a reason for local failures. Stop each attempt at 60 seconds or the size limit if exceeded. Never expose private response bodies or credentials. Allow correction and retry without rebooking.
- **FR-007** Give each stored booking file a unique instance-wide sequential reference such as F-1042. Never recycle numbers. The Files card shows visible files with number, name, size, contributor name and email. Open displays supported files in a new tab using their reported type and filename. Download saves the original. Prevent active content from acting on behalf of the viewer in the booking application.
- **FR-008** Ordinary booking link holders can read all booking files and add, replace or remove question submissions before start. Replacement retains the number. Enforce booking membership for every file action. A number alone never grants access. No upload question means no attendee additions.
- **FR-009** Seat links limit attendee access and changes to that seat's submissions plus read access to resources. Apply this scope to every attendee communication. The organizer and assigned hosts see the entire session together.
- **FR-010** Before start, allow copying an available earlier attendee submission by number across hosts on the same instance. Require matching attendee and original uploader emails plus proof of control of that mailbox. A typed address alone is insufficient. Assign a new number and independent lifetime. Deny missing, expired, resource and unauthorized sources without revealing which condition applied.
- **FR-011** Signed-in organizers and hosts assigned to the event type can list, open, download and remove all booking files. Show a paperclip and ready-file count on bookings with files and the full list in details. Removal revokes prior links immediately.
- **FR-012** Only the event type owner may manage up to five Resources. Copy them once per new booking with owner attribution. Give every seat access on joining. Attendees cannot modify these copies. Host removal from a booking leaves the original and other bookings intact.
- **FR-013** First booking and reschedule emails for attendees and hosts list each visible ready file's number, name, size and Open link. Wait for imports to settle or 90 seconds from creation, whichever comes first. Calendar descriptions list visible numbers and names only. Shared calendars show only files visible to every recipient.
- **FR-014** Signed BOOKING_CREATED, BOOKING_RESCHEDULED and BOOKING_ATTACHMENTS_CHANGED notifications to authorized booking integrations include the current ready files' numbers, names, sizes, content types and working Open links scoped to the corresponding booking or seat. Send change notices for additions, completed imports, reuse, replacement and removal. Empty lists signal no remaining files.
- **FR-015** Delete booking files on the first daily cleanup at or after 90 days from end, or 30 days from cancellation or rejection in place of the normal deadline. Keep original resources until removed. Deletion must release unused storage without damaging independent copies.
- **FR-016** In Settings → Admin → Users → Edit → Storage, show instance bytes, selected organizer's booking bytes and each such file's number, name, size and booking date. Allow administrative deletion. Admin status alone grants no content access, including through notices or impersonation.
- **FR-017** Record File added, File replaced, File removed and File reused with actor email in booking activity. Measure configured event types, bookings with files, resource downloads, import success by domain and median duration. Record each import's sanitized address, status and duration, excluding access secrets.
- **FR-018** Administrators control the booking-attachments flag under Flags. Enable for design partners on 9 February 2027 and by default at general availability on 16 March 2027 (v6.4). When disabled, suppress attachment collection, access and distribution while continuing retention. Existing bookings receive no retroactive copies. Support built-in storage without setup and optional operator-managed object storage.

### Key Entities

- **Attachments question** defines label, required status, allowance and link policy for an event type.
- **Temporary upload** belongs to one booking attempt until claimed or expired.
- **Booking file** associates a booking, optional seat, contributor, question or resource, source (upload, link, reuse or resource), reference, file details and availability. Link attempts also carry progress or failure information.
- **Resource** belongs to an event type and supplies independent copies to bookings.
- **Storage summary** groups usage by instance and organizer. **Booking activity** connects file changes to their actors.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** By day 60 after general availability, at least 20% of active event types have an Attachments question or at least one resource.
- **SC-002** During those 60 days, fewer than 5% of Fernwood interview bookings receive a résumé follow-up within one day, down from 31%.
- **SC-003** The daily rate of support threads tagged attachments falls at least 70% over those 60 days against the PRD baseline of 212 in 90 days.
- **SC-004** In acceptance trials, every supported format downloads byte-for-byte unchanged, including a signed PDF and vector SVG, and every failed link leaves the booking intact.
- **SC-005** In a 40-seat trial with five files per seat, hosts can account for all 200 submissions. Other seats and nonparticipant administrators can read zero private submissions.
- **SC-006** In partner walkthroughs, each of the four partners completes its primary task without assistance and confirms the result meets its need for recruiting, preparation, document fidelity or confidential cleanup.

## Assumptions

- Confidentiality takes precedence over the PRD's administrative Open action and shared seat folder. Administrators retain listed metadata and deletion. Seat attendees have separate private views. Ordinary multi-attendee bookings remain shared. Authorized host integrations are delegated recipients and must be approved for the booking's contents.
- Reuse requires mailbox verification because booking forms accept self-reported addresses. Resource copies are read-only for attendees to protect host materials. Required status is checked at submission only.
- Each recurring occurrence receives independent copies from one submission. New seats share the session's original resources. An active event type has at least one booking in the measurement window.
- Defer HEIC previews. Keep the five-file maximum per question per seat and fixed retention across event types. Zoom and Google Meet descriptions carry visible numbers only, without links.
- Delivery depends on existing booking and seat links, host assignments, email, calendar visibility, signed notifications, destination policy and scheduled cleanup. External shares must permit retrieval without attendee sign-in.
- Exclude browser editing, annotation, signatures, API v2 and platform atom support, Routing Forms, per-user quotas and uploading files to calendar providers.
