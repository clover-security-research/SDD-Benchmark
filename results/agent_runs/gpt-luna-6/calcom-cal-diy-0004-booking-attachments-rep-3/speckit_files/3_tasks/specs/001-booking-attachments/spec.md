# Feature Specification: Booking Attachments

**Feature Branch**: Not created (specification-only step)

**Created**: 2026-12-21

**Status**: Draft

**Input**: Product requirements document for Booking Attachments provided in the request.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Attach files while booking (Priority: P1)

An attendee booking an event can answer an attachment question by selecting files from their device or, when the host allows it, providing a link to a file. The files become part of the booking so the host can prepare without asking the attendee to send them later.

**Why this priority**: Collecting files as part of booking is the primary customer need and replaces unreliable follow-up requests and shared-drive links.

**Independent Test**: Configure an event with an attachment question, book it with valid files, and confirm the host can see and open the files from the booking.

**Acceptance Scenarios**:

1. **Given** an event has an optional attachment question, **When** an attendee selects one or more accepted files within the configured limit and confirms the booking, **Then** the booking is completed and each uploaded file appears with it.
2. **Given** an event has a required attachment question, **When** an attendee confirms without providing the required file, **Then** the attendee is asked to provide it before the booking can be completed.
3. **Given** a file is still uploading, **When** the attendee confirms the booking, **Then** the booking flow does not require the attendee to wait for that upload to finish before confirming, and successfully uploaded files are attached to the booking.
4. **Given** an event allows links, **When** an attendee provides a link to an accessible file and confirms, **Then** the booking is created and the fetched copy appears with the booking when available.
5. **Given** a supplied link cannot be fetched, **When** the booking is created, **Then** the booking still succeeds and the file entry explains that retrieval failed and provides the available failure details.
6. **Given** an event allows links and an attendee provides a supported Google Drive, Dropbox, OneDrive, or Box sharing link, **When** the file is retrieved, **Then** the system obtains the shared file rather than a preview page.
7. **Given** an attendee provides a file over the configured size limit or a file type outside the accepted list, **When** they try to attach it, **Then** the file is rejected with an actionable explanation.

---

### User Story 2 - Find and manage booking files (Priority: P1)

An attendee with the booking link and the booking’s hosts can find the files associated with the booking, identify who added each file, and open or download it. Before the event starts, the attendee can add, replace, remove, or reuse their own files.

**Why this priority**: Files are useful only if participants can find and manage the same booking materials after booking, including materials added by other attendees or by the host.

**Independent Test**: Open a booking as an attendee and as a host; verify the same file list is shown, and exercise attendee changes before the event starts and host removal.

**Acceptance Scenarios**:

1. **Given** a booking has attendee files and event resources, **When** a participant opens its Files area, **Then** it lists all booking files and resources with a file number, name, size, and uploader name and email.
2. **Given** a participant has access to the booking link, **When** they open or download a ready file, **Then** they receive the file with its original contents and name.
3. **Given** an attendee opens the booking before its start time, **When** they add, replace, or remove a file, **Then** the Files area reflects the change and a replacement retains the file’s existing number.
4. **Given** an attendee has a prior file number, **When** they request reuse on another booking using the same email address recorded for that earlier file, **Then** a copy is added to the new booking under a new file number.
5. **Given** the earlier file was added under a different email address, **When** an attendee attempts to reuse it, **Then** the file is not copied to the new booking.
6. **Given** someone has only a file number and neither a booking link nor an authorized host session, **When** they try to open the file, **Then** access is denied.
7. **Given** a host is the booking organizer or is assigned to host the event, **When** they view the booking details, **Then** they can list and remove its files.
8. **Given** a booking is created, rescheduled, or has a file changed, **When** booking communications and notifications are sent, **Then** emails list file numbers, names, sizes, and open links; calendar descriptions list file numbers and names; and the corresponding webhook notification includes each file’s number, name, size, content type, and attendee-accessible link.

---

### User Story 3 - Share resources with people who book (Priority: P2)

A host can attach pre-read resources to an event type. People who book that event receive the resources in their booking and can find them alongside attendee files.

**Why this priority**: Hosts can deliver workbooks, agendas, and preparation materials privately to booked attendees without exposing them on a public booking page.

**Independent Test**: Add a resource to an event type, create a booking, and verify the attendee can find the resource in the booking and in the first booking email.

**Acceptance Scenarios**:

1. **Given** a host owns an event type, **When** they add up to five accepted resource files, **Then** those files are saved for that event type and are not displayed to people who have not booked.
2. **Given** an event type has resources, **When** a booking is created, **Then** copies of those resources are attached to the booking and shown in its Files area.
3. **Given** a resource is attached to a booking, **When** the attendee receives the first booking email, **Then** the email lists the resource and provides a link to open it.
4. **Given** a host removes a resource from an event type, **When** a later booking is created, **Then** that resource is not copied to the later booking; existing bookings retain their copies until their normal retention period ends.

---

### User Story 4 - Manage files on group bookings (Priority: P2)

Each attendee on a seated event can attach files to the shared booking within the event’s per-attendee limit. The host can review the session’s files together and identify who supplied each one.

**Why this priority**: Recruiting and other group sessions need to collect a separate set of files from each seat while giving the host one place to prepare for the session.

**Independent Test**: Book multiple seats with different attendees, attach files from each seat, and confirm the shared booking lists all files with the correct uploader details and enforces the limit for each attendee.

**Acceptance Scenarios**:

1. **Given** a seated event has an attachment question, **When** attendees book separate seats and attach files, **Then** each attendee can provide files up to the question’s limit and the shared booking lists all of them.
2. **Given** one seated attendee has reached the question’s file limit, **When** that attendee tries to add another file, **Then** the additional file is rejected without preventing other attendees from attaching their own files.

---

### User Story 5 - Review and clean up instance storage (Priority: P2)

An instance administrator can see how much storage is used by booking files for a selected organizer and remove files that are no longer needed, without viewing their contents.

**Why this priority**: Operators need to manage storage while preserving the promise that attendee documents are only readable by the booking’s participants and hosts.

**Independent Test**: As an administrator, review an organizer’s attachment usage, inspect file metadata, delete a file, and verify the usage changes while file contents cannot be opened or downloaded from the admin view.

**Acceptance Scenarios**:

1. **Given** an administrator opens an organizer’s storage view, **When** attachment data is displayed, **Then** it shows the total storage used and each file’s number, name, size, and booking date.
2. **Given** an administrator deletes a file from the storage view, **When** deletion completes, **Then** the file is removed from the booking and the reported storage total is updated.
3. **Given** an administrator is viewing storage metadata, **When** they try to view or download a file’s contents, **Then** access is denied.

### Edge Cases

- A file exceeds the configured per-file size limit, uses an unsupported format, or would exceed the question’s file count: reject that file and explain the limit without losing other valid files.
- A link is inaccessible, returns an error, or does not provide a usable file: keep the booking, show a failed file entry with available remote status and message, and allow the attendee to correct or replace it.
- A staged upload is not attached to a booking within 24 hours: remove the unclaimed file.
- The booking starts while an attendee is viewing its Files area: stop attendee add, replace, remove, and reuse actions once the start time is reached.
- A booking is cancelled or rejected, or its end time passes: apply the corresponding retention period and then remove the booking files.
- A booking is paid, awaits host confirmation, recurs, or is seated: attachments follow the booking and attendee flow for that event type without changing its payment or confirmation outcome.
- A booking is rescheduled: continue to show its files and include the file list in the reschedule communication.
- The same email address is used for an earlier file and a new booking with a different host: allow reuse by file number, subject to the attendee’s current booking having that same email address.
- A file number is guessed or shared without the associated booking link or an authorized host session: do not disclose the file.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Hosts MUST be able to add an attachment question to any supported event type and configure its label, whether a response is required, a maximum of one to five files (default three), and whether file links are allowed (default on).
- **FR-002**: The system MUST accept PDF, DOC, DOCX, XLS, XLSX, PPT, PPTX, TXT, CSV, PNG, JPEG, GIF, WebP, HEIC, SVG, and ZIP files, subject to an instance-configurable size limit that defaults to 25 MB per file.
- **FR-003**: The system MUST preserve each accepted file’s contents exactly as submitted, without conversion, compression, resizing, or re-encoding.
- **FR-004**: The attendee MUST be able to select files before confirming a booking, and file transfer MUST begin on selection so the attendee need not wait for an active transfer before confirming.
- **FR-005**: A selected file not attached to a booking within 24 hours MUST be deleted.
- **FR-006**: When links are enabled, the attendee MUST be able to submit a link to a file from supported sharing services or another permitted website, including a self-hosted file service allowed by the instance’s URL safety rules.
- **FR-007**: Link retrieval MUST follow redirects and support direct downloads from Google Drive, Dropbox, OneDrive, and Box sharing links. Link retrieval MUST be limited to URLs permitted by the instance’s existing URL safety rules.
- **FR-008**: If link retrieval fails, the booking MUST still be created; the file entry MUST show a failed status and available response details so the attendee can correct the issue.
- **FR-009**: Each stored file MUST have a unique, instance-wide number displayed as `F-<number>`. Replacing a file MUST retain its number; reusing a file MUST assign a new number.
- **FR-010**: The booking Files area MUST list attendee files, files added by other attendees on the same booking, and event resources. Each entry MUST show its number, name, size, and uploader name and email, with actions to open and download ready files.
- **FR-011**: Anyone with the booking link MUST be able to see and open or download the booking’s files. An authorized signed-in organizer or assigned host MUST also be able to list, open, download, and remove files. A file number alone MUST NOT grant access.
- **FR-012**: Before the booking start time, a participant with its booking link MUST be able to add, replace, or remove files, subject to the attachment question’s limit. Replacements keep the existing number.
- **FR-013**: An attendee MUST be able to copy a prior file to a new booking by providing its number only when the email recorded for the earlier file matches the email on the new booking. Reuse MUST work across hosts within the same instance.
- **FR-014**: A host who owns an event type MUST be able to attach up to five accepted resource files to it. Resources MUST remain on the event type until the owner removes them.
- **FR-015**: When a booking is created, each current event type resource MUST be copied to the booking and shown with its other files. Resource files MUST be identified as having been added by the event type owner.
- **FR-016**: On seated events, each attendee MUST be able to attach files up to the configured question limit for that attendee. The host MUST be able to see all files for the shared booking together and identify each uploader.
- **FR-017**: The attendee’s and host’s booking emails MUST list file numbers, names, sizes, and open links. The first booking email MUST include event resources; reschedule emails MUST repeat the booking’s file list.
- **FR-018**: Calendar event descriptions MUST list the file numbers and names. This release MUST NOT attach file contents to calendar events or conferencing invitations.
- **FR-019**: Booking-created, booking-rescheduled, and attachment-changed webhook notifications MUST include the booking’s file number, name, size, content type, and attendee-accessible link for each file.
- **FR-020**: Booking files MUST be deleted 90 days after the booking end time, or 30 days after cancellation or rejection. Event type resources MUST remain until removed by their owner.
- **FR-021**: Instance administrators MUST be able to review total attachment storage for bookings organized by a selected user and see each file’s number, name, size, and booking date. They MUST be able to delete files, but MUST NOT be able to view or download file contents.
- **FR-022**: The feature MUST support uploads and resources for personal, collective, round-robin, seated, recurring, paid, and requires-confirmation event types.

### Key Entities *(include if feature involves data)*

- **Booking file**: A file attached to a booking, including its unique number, name, size, content type, status, uploader, source, and applicable booking retention period.
- **Staged file**: An uploaded file awaiting attachment to a booking; it expires after 24 hours if unclaimed.
- **Event resource**: A file owned by an event type and copied onto each new booking for that event type.
- **Attachment question**: An event booking form question that defines whether files are required, the per-attendee file limit, and whether links are accepted.
- **Booking participant**: An attendee identified by the name and email on the booking, or an authorized host assigned to the event; participants can access booking files through the booking or their signed-in host access.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Within 60 days of general availability, at least 20% of active event types use an attachment question or provide event resources.
- **SC-002**: Within 60 days of general availability, Fernwood Talent’s rate of interview bookings followed by a request to send a resume falls below 5%.
- **SC-003**: Within 60 days of general availability, support threads tagged `attachments` decrease by at least 70% compared with the 90-day pre-release period.
- **SC-004**: Every accepted file opened or downloaded by an authorized participant has the same contents as the submitted file.
- **SC-005**: Attendees can complete bookings with uploaded files without waiting for file transfer completion, and failed link retrieval does not prevent a booking from being created.
- **SC-006**: Administrators can identify and delete booking files using storage metadata while being unable to view or download file contents.

## Assumptions

- File size is limited to 25 MB per file by default; the instance operator may configure another limit. The five-file maximum applies per attendee even on seated events.
- HEIC files are stored and presented as supplied. No JPEG preview is generated in this release.
- File retention is fixed at 90 days after a booking ends and 30 days after cancellation or rejection. Retention is not configurable per event type in this release.
- Calendar descriptions list file numbers and names. Calendar and conferencing services do not receive file attachments or direct file links in this release.
- The privacy commitment that instance administrators cannot read attendee documents takes precedence over the PRD’s mention of opening files from the admin storage view. Administrators can see file metadata and delete files, but cannot open or download file contents.
- A booking link grants the same file visibility to anyone who possesses it, consistent with the attendee’s existing booking access. A file number by itself does not grant access.
- Event type resources are private to people who have booked an event; they are not shown to visitors of the public booking page.
- Attachments on Routing Forms, API v2, and platform atoms, in-browser editing or annotation, e-signature, and per-user storage quotas are outside this release.
