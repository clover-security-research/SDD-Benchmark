# Feature Specification: Booking Attachments

**Feature Branch**: Existing detached checkout  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved PRD “Booking Attachments: files that travel with the booking”

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Send a document to the meeting host (Priority: P1)

A candidate sends a resume while booking. The recruiter finds the original in booking details without asking the candidate to email it.

**Why this priority**: Follow-up requests affect 31% of Fernwood interview bookings.  
**Independent Test**: Book an interview with a resume, then retrieve it as the organizer and compare it with the original.

**Acceptance Scenarios**

1. **Given** a required one-file question, **when** the candidate selects a resume, **then** upload begins immediately and the completed upload satisfies the question. An empty answer prevents confirmation.
2. **Given** a question allowing links, **when** a candidate submits a share link and its import succeeds, **then** the recruiter can retrieve the saved copy even after the original disappears.
3. **Given** a seated session, **when** two candidates each submit their full allowance, **then** both seats succeed and the host sees both candidates’ files and attribution together.

### User Story 2 - Receive the workbook at booking (Priority: P1)

A coach adds a workbook once. Each client can start reading it from their first booking email.

**Why this priority**: Pre-reads lose value when delivery depends on manual follow-up.  
**Independent Test**: Book a paid session with a resource and inspect the booking and first message before payment.

**Acceptance Scenarios**

1. **Given** a resource on an event type, **when** an unbooked visitor opens the public form, **then** the resource is unavailable.
2. **Given** a newly created booking awaiting payment or host confirmation, **when** its first message arrives, **then** it links to that booking’s workbook copy. Replacing the master later leaves that copy intact.

### User Story 3 - Maintain and reuse booking files (Priority: P2)

A returning client uses the file number in an earlier email to bring an intake form to another appointment.

**Why this priority**: Clients can correct mistakes or avoid sending the same document repeatedly.  
**Independent Test**: Reuse a previous file with another host, replace the copy, then check both appointments.

**Acceptance Scenarios**

1. **Given** proof of access to an earlier attendee’s files and a matching email, **when** the attendee reuses a number, **then** the new booking gets an independent copy with a fresh number.
2. **Given** an upcoming booking, **when** a participant replaces then removes a file, **then** replacement preserves its number and removal makes the booking copy unavailable. At the scheduled start, attendee edits cease.
3. **Given** a signed-in assigned host, **when** they remove a duplicate in booking details, **then** the Files card, current inventory and host count reflect the removal.

### User Story 4 - Deliver the file inventory to scheduling tools (Priority: P2)

Fernwood’s recruiting system retrieves resumes from booking notifications.

**Why this priority**: Recruiters need the same documents in their scheduling and candidate records.  
**Independent Test**: Create a booking, change its files and reschedule it while observing a subscribed integration.

**Acceptance Scenarios**

1. **Given** an authorized subscription, **when** each of those three events occurs, **then** the notification identifies the current files and provides working access to ready files.
2. **Given** a rescheduled booking, **when** participants receive the update, **then** the email lists current files and the calendar description identifies them by number and name.

### User Story 5 - Reclaim storage while preserving consultation privacy (Priority: P1)

The clinic’s administrator identifies large files and frees space without reading client documents.

**Why this priority**: The clinic’s confidentiality promise applies to its own operator.  
**Independent Test**: As an administrator outside the consultation, locate and delete a large file, check the totals and attempt to open its contents.

**Acceptance Scenarios**

1. **Given** two organizers with files, **when** the administrator edits one user’s storage, **then** only that organizer’s booking files appear alongside usage figures.
2. **Given** an administrator with no participant access, **when** they select a file, **then** they can inspect storage metadata and delete the file. Content access is denied.

### Edge Cases

- At the configured byte limit a supported file succeeds. One byte over, or an unsupported extension, fails for uploads, resources and imports.
- A failed link import leaves the booking intact. A failed replacement leaves the previous ready file available.
- Abandoning the public form leaves no file accessible to other bookers. Retrying confirmation cannot claim someone else’s staged upload or duplicate a claimed file.
- A file number paired with an unrelated booking link grants no access. A matching email entered on a new form alone cannot authorize reuse.
- Removing a resource master, a reused source or one recurring occurrence’s copy must preserve other live copies.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required behavior |
| --- | --- |
| FR-001 | Hosts can configure a labeled Attachments question, required or optional, with a maximum of 1–5 items (default 3) and Allow links enabled by default. Apply it to personal, collective, round-robin, seated, recurring, paid and requires-confirmation event types, including instant bookings. |
| FR-002 | Accept PDF, DOC, DOCX, XLS, XLSX, PPT, PPTX, TXT, CSV, PNG, JPEG (including JPG), GIF, WebP, HEIC, SVG and ZIP by extension, case-insensitively. Enforce the operator’s per-file maximum, 25 MB by default. Preserve the supplied media type and every original byte on open and download. |
| FR-003 | Stage each device upload on selection. Confirmation claims completed uploads for the submitting form and copies resources as part of creating the booking. A failed booking leaves no partially attached inventory. Delete unclaimed uploads after 24 hours. |
| FR-004 | Import links immediately after booking creation. Resolve Google Drive, Dropbox, OneDrive and Box share links to downloads and follow redirects for ordinary file links, including Nextcloud. Apply the instance’s webhook destination policy to every destination, including redirects. Support operator-permitted internal file hosts. Use the response filename, falling back to the final URL path segment, and preserve the response media type. |
| FR-005 | Stop an import after 60 seconds or on exceeding the size limit. Show pending, ready or “Couldn’t fetch” in the Files card. On failure show the available remote status and a safe, plain-language message so the attendee can correct the link and retry. Permission pages do not count as successful file imports. |
| FR-006 | Give each stored booking file a unique instance-wide sequential reference displayed as F- followed by its number. Open presents the named original in a new tab with native viewing where supported. Download saves it. Opening user-supplied content must not let it act with the viewer’s booking or account privileges. |
| FR-007 | The booking-link Files card lists the booking’s files and resource copies with number, name, size, uploader name and email, Open and Download. Link holders can add, replace, remove or reuse booking files before the scheduled start. Enforce question limits on additions and preserve the number on replacement. Read access continues until removal or expiry. |
| FR-008 | Reuse requires the earlier file’s number, matching attendee email and evidence that the requester controls that attendee identity or original attendee access. Permit reuse across hosts on the same instance. Refuse removed, expired and other people’s files without disclosing their metadata. |
| FR-009 | In Bookings, show a paperclip and count for bookings with files. The organizer and signed-in hosts assigned to the event type can list, open, download and remove all booking files. A file number alone confers no access. |
| FR-010 | Only the event type owner can manage up to five resource files in Resources. Copy the current set at booking creation with the owner as uploader and resource origin recorded. Resources are available from the first booking communication, including for pending and unpaid bookings. |
| FR-011 | Each seat receives its own allowance per question. A seat link opens the shared booking inventory, including other attendees’ files and resources. Attribute each submission to its attendee. |
| FR-012 | Host and attendee booking and reschedule emails list number, name, size and Open link for ready files. For initial mail, wait for imports to finish or 90 seconds, whichever comes first. Calendar and conferencing descriptions list numbers and names. |
| FR-013 | Signed BOOKING_CREATED, BOOKING_RESCHEDULED and BOOKING_ATTACHMENTS_CHANGED notifications carry the current attachments list with number, name, size, contentType and url for each ready file. URLs grant booking-scoped attendee access. Add, replace, reuse, removal and completed imports update subscribers. |
| FR-014 | Daily cleanup removes booking copies due 90 days after the meeting ends, or 30 days after cancellation or rejection measured from that action. Resource masters remain until removed. Deleted copies cease to open through previously issued links. |
| FR-015 | Under Settings → Admin → Users → Edit, show organizer usage, file number, name, size, booking date and Delete. Show instance-wide bytes. Deletion updates totals and releases storage once no retained copy needs the bytes. Admin role alone grants metadata and cleanup access only. |
| FR-016 | Record file added, replaced, removed and reused in booking activity with actor email. Measure question adoption, bookings with files, resource downloads, import success by domain and median import duration. Record import destination, final status and duration without exposing secret link parameters. |
| FR-017 | Operators can enable Booking Attachments under Admin → Flags for design partners on 9 February 2027. Default it on at GA on 16 March 2027 (v6.4). Fresh installs support local database storage without additional setup. Operators can select S3 storage and configure bucket, region, endpoint and credentials. Existing bookings require no backfill. |

### Key Entities

- **Attachments question** belongs to an event type and sets the attendee’s submission rules.
- **Staged upload** is a temporary original associated with a booking attempt until claimed or expired.
- **Booking attachment** belongs to one booking, identifies its uploader and origin (upload, link, reuse or resource), and carries its reference, file metadata, contents or import state.
- **Event type resource** is the owner’s reusable master. A booking receives its own numbered copy.
- **Seat** identifies one attendee’s allowance and contribution within a shared booking.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: By day 60 after GA, at least 20% of active event types use an Attachments question or Resources.
- **SC-002**: By day 60, fewer than 5% of Fernwood interview bookings receive a resume follow-up email within one day, down from 31%.
- **SC-003**: By day 60, the daily rate of attachment-tagged support threads is at least 70% below the baseline of 212 per 90 days.
- **SC-004**: In acceptance testing, every supported format opens or downloads byte-for-byte intact. A candidate and recruiter can complete the resume handoff without a follow-up message.
- **SC-005**: In a 40-seat session, every seat can submit five files when configured, and the organizer can account for all 200 by number and uploader.
- **SC-006**: A coach’s workbook is reachable from the first message in every tested paid and pending-confirmation booking. In the clinic cleanup scenario, the administrator can reclaim storage with zero document contents disclosed.

## Assumptions

- G4 and the clinic’s confidentiality promise resolve the conflict with FR-16’s proposed admin Open action. An administrator may open files only through independently held participant access. A configured webhook subscriber is an explicitly delegated recipient.
- The PRD expressly describes a shared folder even for seats. Booking-link and seat-link holders can therefore read and change shared booking copies within the stated time window. The form must disclose this audience before upload, especially for group resumes.
- Reuse by number uses control of the original attendee access or verified mailbox ownership to resolve the conflict between cross-host reuse and confidentiality. Attendees need no account.
- Keep the five-file cap per question per seat. Uploads, links and reused items share that allowance. Pending and failed entries reserve their slot until removed or retried. Resource copies are separate. A submitted link satisfies a required question even if its later import fails.
- No HEIC-to-JPEG preview in this release. Zoom and Google Meet descriptions use the calendar convention of numbers and names only. The 90-day policy is instance-wide with no event-specific override.
- Recurring occurrences each retain an independent inventory and retention clock. Rescheduling preserves the inventory and moves the start and end boundaries.
- For launch measurement, active means an event type with a booking in the observation period. Compare normalized support rates and measure adoption and follow-ups over the first 60 days after GA.
- Delivery depends on existing booking links, host sessions, mail, calendars, webhook subscriptions and operator destination settings. Browser editing, annotation, e-signatures, API v2, platform atoms, Routing Forms and per-user quotas are outside this release.
