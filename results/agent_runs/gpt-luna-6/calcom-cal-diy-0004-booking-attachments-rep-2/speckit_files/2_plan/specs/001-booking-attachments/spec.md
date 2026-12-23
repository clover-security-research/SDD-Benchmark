# Feature Specification: Booking Attachments

**Feature Branch**: `not created`

**Created**: 2026-12-21

**Status**: Draft

**Input**: User description: "Booking Attachments: files that travel with the booking"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Attach files while booking (Priority: P1)

An attendee adds requested documents to a booking by uploading files or providing links. They can complete the booking without waiting for a file-hosting follow-up, and the booking's hosts can find the submitted files with the booking.

**Why this priority**: Collecting attendee files during booking addresses the primary user need and replaces unreliable follow-up emails and shared-drive links.

**Independent Test**: Configure an event to request attachments, book it as an attendee with a supported file and a share link, then verify that the booking is created and its host can find and open the available files.

**Acceptance Scenarios**:

1. **Given** an event requests attachments, **When** an attendee selects supported files within the configured count and size limits, **Then** the files upload before booking confirmation and are associated with the resulting booking.
2. **Given** links are allowed for the attachment question, **When** an attendee provides a supported share link, **Then** the booking succeeds whether or not the remote file can be retrieved, and the booking shows the file or a useful retrieval failure.
3. **Given** the event disallows links, **When** an attendee attempts to provide a link, **Then** the attendee is told that links are not accepted and can continue with file uploads.
4. **Given** an attendee books a paid event or an event requiring host confirmation, **When** the booking is created, **Then** its attachments remain associated with it through payment or confirmation.
5. **Given** an attendee uploads a supported file or a linked file is successfully retrieved, **When** an authorized participant opens or downloads it, **Then** its file contents are exactly as provided, without conversion or alteration.

---

### User Story 2 - Find and manage booking files (Priority: P1)

An attendee returning through their booking link and a signed-in host reviewing booking details can see files associated with the booking, identify who provided each file, and open or download files. Before the meeting starts, an attendee can add, replace, remove, or reuse their files; a host can remove files from the booking.

**Why this priority**: Files need to remain useful after the initial booking and accessible in the same place to the people preparing for the meeting.

**Independent Test**: Open a booking as its attendee and as an assigned host, verify that both can identify and open its files, then exercise the permitted add, replace, and remove actions before the start time.

**Acceptance Scenarios**:

1. **Given** a booking has attendee files or event resources, **When** an attendee opens the booking link, **Then** a Files list shows each file's number, name, size, and contributor, with actions to open or download it.
2. **Given** a signed-in booking organizer or assigned host opens booking details, **When** files exist, **Then** they can list, open, download, and remove the booking's files.
3. **Given** the meeting has not started, **When** an attendee adds, replaces, or removes a file within the question's limit, **Then** the Files list reflects the change and a replacement retains its file number.
4. **Given** a file was previously submitted by an attendee, **When** that attendee reuses its number on another booking and the recorded email matches, **Then** a copy is added to the new booking with a new file number.
5. **Given** a file number is known but the requester has neither an eligible booking link nor an authorized host session, **When** they try to access it, **Then** the file is not disclosed.

---

### User Story 3 - Provide event resources (Priority: P2)

An event type owner adds pre-read resources to an event. People who book that event receive copies on their booking and can find them alongside attendee-submitted files, including in the first booking email.

**Why this priority**: Resources help attendees prepare without exposing materials to people who have not booked.

**Independent Test**: Add resources to an event type, make a booking, and verify that the booking and initial attendee email list the resources while an unbooked visitor cannot access them through a booking.

**Acceptance Scenarios**:

1. **Given** an event type owner adds up to five supported resources, **When** an attendee books that event, **Then** copies of those resources appear in the booking's Files list with file numbers and the owner's identity.
2. **Given** a booking has event resources, **When** the attendee receives the first booking email, **Then** it lists the resources with links to open them.
3. **Given** a user is not the event type owner, **When** they try to manage that event type's resources, **Then** they cannot change them.

---

### User Story 4 - Manage group booking files and instance storage (Priority: P2)

Each attendee on a seated event can submit files within the event's per-attendee limit, and hosts can review the files together with the shared session booking. Instance administrators can understand attachment storage use and clean it up while respecting the privacy of booking contents.

**Why this priority**: Group events are an explicit recruiting use case, while storage visibility helps operators keep instances running without giving them access to private documents.

**Independent Test**: Book multiple seats with different attendee files, verify that a host can identify each contributor, and verify that an administrator can see organizer storage totals and file metadata and delete a file without opening its contents.

**Acceptance Scenarios**:

1. **Given** a seated event requests attachments, **When** multiple attendees book seats and submit files, **Then** every seat can submit up to the question's limit and the host can distinguish contributors in the shared booking's Files list.
2. **Given** an instance administrator views a user's storage details, **When** files exist on bookings organized by that user, **Then** the administrator sees total size and file metadata and can delete a file, but cannot open or download its contents unless independently authorized as a booking host or participant.
3. **Given** a booking is rescheduled or cancelled, **When** the relevant booking emails or event notifications are sent, **Then** the file list or retention timing remains consistent with the booking's status and schedule.
4. **Given** a booking has ended, **When** 90 days have elapsed, **Then** its files are deleted; files for cancelled or rejected bookings are deleted after 30 days.

---

### User Story 5 - Refer to files in booking communications (Priority: P2)

Attendees, hosts, and connected services can identify the same files across booking pages, email, calendar descriptions, and booking change notifications.

**Why this priority**: Consistent references let people prepare and coordinate without guessing which copy or document is being discussed.

**Independent Test**: Create, change, and reschedule a booking with files, then compare its booking page, attendee and host emails, calendar description, and outgoing booking notifications.

**Acceptance Scenarios**:

1. **Given** a booking contains files, **When** booking emails are sent to attendees and hosts, **Then** each lists the file number, name, size, and an appropriate open link.
2. **Given** a booking contains files, **When** a calendar event description or reschedule email is generated, **Then** it includes the file numbers and names.
3. **Given** a booking is created, rescheduled, or has files changed, **When** the associated outgoing notification is delivered, **Then** it includes the current files' numbers, names, sizes, content types, and booking-scoped links.

### Edge Cases

- A selected file has an unsupported extension, is empty, exceeds the configured maximum size, or exceeds the attachment question's file count; the attendee receives a clear explanation and can correct the selection.
- An upload is interrupted before booking confirmation; incomplete or unclaimed uploads do not become visible as booking files and are cleaned up within 24 hours.
- A linked file requires permission, returns an error, redirects, or cannot be downloaded; the booking still succeeds and the Files list reports that retrieval failed with enough information for the attendee to correct the link.
- A remote server responds slowly or exceeds the allowed download size; retrieval is marked failed and the rest of booking completion continues.
- A replacement, addition, removal, or reuse is attempted at or after the booking start time; attendees cannot change files after that cutoff.
- A reuse request names a nonexistent file or a file associated with a different attendee email; no copy is made and private file details are not disclosed.
- A booking has multiple attendees or seats; each file identifies its contributor while hosts see the complete set for the shared booking.
- A booking is cancelled or rejected; its files follow the shorter cancellation retention period, while files for a completed booking follow the post-meeting retention period.
- A resource is removed from an event type after bookings were made; copies already attached to existing bookings remain available until their normal booking retention period ends.
- An administrator is not also a host or participant; storage administration exposes metadata and deletion only, not file contents.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Hosts MUST be able to add an Attachments question to any event type, set whether an answer is required, choose a maximum of 1 to 5 files (default 3), and allow or disallow links (default allowed).
- **FR-002**: Attendees MUST be able to upload files with extensions PDF, DOC, DOCX, XLS, XLSX, PPT, PPTX, TXT, CSV, PNG, JPG, JPEG, GIF, WebP, HEIC, SVG, or ZIP. The default maximum file size MUST be 25 MB and MUST be configurable by the instance operator.
- **FR-003**: The service MUST preserve uploaded and retrieved file bytes exactly as provided, without conversion, compression, resizing, or re-encoding. It MUST retain the content type supplied with the file or reported by its source.
- **FR-004**: Attendees MUST be able to select files before confirming a booking. Unclaimed staged uploads MUST be removed within 24 hours.
- **FR-005**: When links are allowed, attendees MUST be able to submit links from Google Drive, Dropbox, OneDrive, Box, Nextcloud, and other reachable file hosts. The service MUST follow redirects and attempt to retrieve a copy for the booking. If retrieval fails, booking completion MUST continue and the attendee MUST see the remote status and message when available.
- **FR-006**: Every stored file MUST receive a unique, instance-wide reference in the form `F-<number>`. The reference MUST remain unchanged when a file is replaced and MUST be new when a file is reused as a copy.
- **FR-007**: A file MUST be accessible only to a booking participant through that booking's link or a signed-in organizer or assigned host. A file number by itself MUST NOT grant access.
- **FR-008**: The booking page MUST display attendee files, files contributed by other attendees on the same booking, and event type resources, with file number, name, size, contributor name and email, and open and download actions.
- **FR-009**: Until a booking's start time, an attendee using its booking link MUST be able to add, replace, or remove files within applicable limits. Replacement MUST retain the replaced file's number.
- **FR-010**: An attendee MUST be able to reuse a file by its number on another booking only when the email recorded for the earlier file matches the attendee email on the new booking. Reuse MUST work across event hosts in the same instance and MUST create a new copy with a new number.
- **FR-011**: The booking organizer and any assigned host MUST be able to list, open, download, and remove all files on the booking.
- **FR-012**: Event type owners MUST be able to attach up to five resources using the accepted file types and size limit. When a booking is created, those resources MUST be copied to the booking, attributed to the event type owner, and retained with the booking.
- **FR-013**: Seated event attendees MUST each be able to submit files up to the attachment question's limit. Hosts MUST see the files for the shared booking together and be able to identify who submitted each file.
- **FR-014**: Booking emails to attendees and hosts MUST list each file's number, name, size, and open link. Calendar event descriptions MUST list file numbers and names. Reschedule emails MUST repeat the file list.
- **FR-015**: Booking-created, booking-rescheduled, and attachment-changed notifications MUST include the current files' number, name, size, content type, and booking-scoped link.
- **FR-016**: Files for completed bookings MUST be deleted 90 days after the booking ends. Files for cancelled or rejected bookings MUST be deleted 30 days after cancellation or rejection. Event type resources MUST remain until their owner removes them.
- **FR-017**: Instance administrators MUST be able to see total attachment storage for bookings organized by a selected user, and each file's number, name, size, and booking date, and delete files. Administrators MUST NOT be able to open or download file contents solely by virtue of the administrator role.
- **FR-018**: The feature MUST be controlled by an instance feature flag, enabled for designated beta partners and enabled by default at general availability.
- **FR-019**: File additions, replacements, removals, and reuse MUST be recorded with the actor's email. Link retrieval activity MUST record the source URL, final status, and duration.

### Key Entities *(include if feature involves data)*

- **Booking file**: A file uploaded, linked, reused, or copied from an event resource and associated with a booking. It has a unique reference, name, size, content type, status, contributor, and retention period.
- **Event resource**: A file an event type owner provides for people who book that event. Each resource is copied to a booking when it is created.
- **Attachment question**: An event booking form question that defines whether files are required, the per-answer file limit, and whether links are accepted.
- **Booking participant**: An attendee associated with a booking, including an attendee occupying a seat on a seated event. Participants can access the booking's files through its booking link.
- **Instance administrator**: An operator who can review attachment storage metadata and delete files, without gaining access to file contents through the administrator role alone.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Within 60 days of general availability, at least 20% of active event types use an Attachments question or provide event resources.
- **SC-002**: Within 60 days of general availability, Fernwood Talent's follow-up requests for resumes fall below 5% of interview bookings.
- **SC-003**: Within 60 days of general availability, support threads tagged as attachment-related decrease by at least 70% from the 90-day pre-release baseline.
- **SC-004**: In usability evaluation, at least 90% of attendees can submit a supported file during booking and later find and open it from their booking page without assistance.
- **SC-005**: In usability evaluation, at least 90% of hosts can find and open an attendee's file from booking details without assistance.
- **SC-006**: In access-control evaluation, no user lacking a booking link or authorized host session can open a file using its number alone, and administrators who are not booking participants or hosts cannot access file contents through storage administration.

## Assumptions

- The file size default is 25 MB per file and the operator may configure a different maximum; the accepted extensions and maximum of five files per question are fixed for this release.
- HEIC files are preserved as provided; no JPEG preview is generated in this release.
- The maximum of five files applies per attendee/seat on seated events, not to the total number of files across the shared booking.
- Retention is fixed at 90 days after a booking ends and 30 days after cancellation or rejection; event-type-specific retention is not provided in this release.
- Calendar event descriptions list file numbers and names but do not add file links to Zoom or Google Meet descriptions.
- Link downloads follow the instance's existing safe destination policies while allowing self-hosted teams to use internal file hosts where permitted.
- Booking participants can see files submitted by other participants on their shared booking, consistent with the Files card's shared-booking behavior.
- To honor the stated privacy promise, administrator storage cleanup is limited to metadata and deletion. An administrator who is independently a booking host or participant receives access only through that separate role.
- Linked files are given up to 60 seconds and are limited by the configured maximum file size. Booking emails wait for successful or failed link retrieval, but are sent no later than 90 seconds after booking creation.
- Booking file links are available through the same booking and host experiences as other booking details; support for public APIs and routing forms is outside this release.
