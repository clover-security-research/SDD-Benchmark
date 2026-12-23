# Feature Specification: Booking Attachments

**Feature Branch**: _Not created (no branch hook configured)_

**Created**: 2026-12-21

**Status**: Draft

**Input**: User description: "Booking Attachments: files that travel with the booking (approved PRD)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Attach files when booking (Priority: P1)

An attendee adds requested documents while booking, either by selecting files from their device or by providing a share link. Files are associated with the booking so the host can review them without chasing the attendee by email.

**Why this priority**: This is the core attendee need and removes the follow-up work that motivated the feature.

**Independent Test**: Configure an event with an attachments question, make a booking with an uploaded file and another with a supported share link, then confirm that each booking shows its files and that a failed link import does not prevent the booking.

**Acceptance Scenarios**:

1. **Given** an event has an attachments question, **When** an attendee selects an allowed file and confirms the booking, **Then** the file appears on that booking with its name, size, `F-<number>`, and uploader identity.
2. **Given** the question allows links, **When** an attendee submits a supported share link, **Then** the booking is created and the linked file is attached when it can be retrieved.
3. **Given** a linked file cannot be retrieved, **When** the attendee views the booking, **Then** the file entry reports that retrieval failed and gives the available failure details, while the booking remains confirmed or pending as otherwise expected.
4. **Given** a file has an unsupported extension or exceeds the configured size limit, **When** the attendee tries to add it, **Then** it is rejected with a clear explanation and is not attached.
5. **Given** the attachment question is required, **When** an attendee tries to confirm without providing an allowed file, **Then** they are prompted to provide one before the booking can be submitted.
6. **Given** an attendee has selected a file but does not submit a booking, **When** 24 hours pass, **Then** the unclaimed file is deleted.
7. **Given** the instance has disabled the feature, **When** an attendee or host opens a booking or event type, **Then** attachment actions are unavailable; when the feature is enabled, the supported actions are available.
8. **Given** an attendee selects an allowed file, **When** they continue filling out the booking form, **Then** file transfer begins before they confirm the booking.

---

### User Story 2 - Review, update, and reuse booking files (Priority: P1)

An attendee returns to their booking to see all booking files and event resources, open or download them, and add, replace, remove, or reuse a file before the meeting starts.

**Why this priority**: Attendees need a dependable place to verify and correct what the host will receive, including documents they have already provided on another booking.

**Independent Test**: Open a booking using its attendee booking link, inspect its files and resources, make an allowed update before the start time, and verify that the updated list is visible; repeat after the start time and verify changes are unavailable.

**Acceptance Scenarios**:

1. **Given** a booking has attendee files and event resources, **When** a person with its booking link opens the Files area, **Then** they see the files with file number, name, size, uploader name and email, and can open or download ready files.
2. **Given** the meeting has not started and the attachment question has remaining capacity, **When** an attendee adds or replaces a file, **Then** the booking reflects the change and a replacement retains the file number.
3. **Given** the meeting has not started, **When** an attendee removes a file, **Then** it is no longer available through that booking.
4. **Given** an attendee supplies a file number from an earlier booking and the recorded uploader email matches the current attendee email, **When** they request reuse, **Then** a copy is added to the current booking with a new file number.
5. **Given** the meeting has started, **When** someone tries to add, replace, remove, or reuse a file, **Then** the booking's files cannot be changed by that action.
6. **Given** the supplied earlier file number does not exist or belongs to a different uploader email, **When** the attendee requests reuse, **Then** no copy is added.
7. **Given** a seated event has multiple attendees, **When** each attendee adds files, **Then** each is limited to the configured maximum for their seat and the booking shows files together with the correct uploader identities.

---

### User Story 3 - Review booking files as a host (Priority: P1)

A booking organizer or assigned host reviews the files alongside booking details, opens or downloads them, and removes an unwanted file.

**Why this priority**: Hosts need the documents to prepare for and conduct the meeting, which is the other half of the core attachment workflow.

**Independent Test**: Sign in as the organizer and as an assigned host, open a booking with files, and verify that each can list, open, download, and remove its files; verify an unrelated user cannot access them.

**Acceptance Scenarios**:

1. **Given** a booking has files, **When** its organizer or an assigned host views the booking list, **Then** the booking is marked with an attachment indicator and a file count.
2. **Given** an organizer or assigned host opens booking details, **When** they choose Open or Download for a ready file, **Then** the original file is displayed in a browser tab or saved to their device, respectively.
3. **Given** a user is neither an attendee with the booking link nor an authorized host, **When** they try to access a file, **Then** access is denied even if they know its file number.

---

### User Story 4 - Provide event resources to every attendee (Priority: P2)

An event owner adds up to five pre-read resources to an event type. Each booking receives those resources, which are visible with the booking's other files and included in the attendee's first booking communication.

**Why this priority**: Resources help attendees prepare before the meeting and remove the need to expose pre-reads publicly on the booking page.

**Independent Test**: Add a resource to an event type, create a booking, and verify that the attendee sees the resource on the booking page and in their first booking email, while a person who has not booked cannot access it.

**Acceptance Scenarios**:

1. **Given** an event owner adds up to five allowed resources, **When** an attendee books that event, **Then** each resource is attached to that booking and identified as added by the event owner.
2. **Given** a person has not booked the event, **When** they view the public booking page, **Then** they cannot access the event's resources.
3. **Given** a host removes a resource from an event type, **When** a later booking is made, **Then** the removed resource is not included in that booking, while copies already attached to earlier bookings remain with those bookings.
4. **Given** another host is assigned to the event but does not own it, **When** they try to change its resources, **Then** the change is unavailable to them.

---

### User Story 5 - Find files in booking communications (Priority: P2)

Attendees and hosts can refer to the same booking files in booking emails, calendar descriptions, and configured booking notifications.

**Why this priority**: Consistent file references help people prepare and let teams connect booking files to their existing workflows.

**Independent Test**: Make a booking with files, inspect attendee and host emails and the calendar description, then inspect booking-created and attachment-changed notifications for the same file references.

**Acceptance Scenarios**:

1. **Given** a booking has ready files, **When** attendee and host booking emails are sent, **Then** each lists the file number, name, size, and open link.
2. **Given** a booking is rescheduled, **When** reschedule emails are sent, **Then** they include the current file list.
3. **Given** a calendar event is created for a booking with files, **When** a participant views its description, **Then** it lists the file numbers and names.
4. **Given** a booking is created, rescheduled, or has its attachments changed, **When** the corresponding configured notification is sent, **Then** it includes each file's number, name, size, format information, and attendee-accessible link.
5. **Given** a file is added, replaced, removed, or reused, **When** the booking history is reviewed, **Then** it records the action and the acting person's email.

---

### User Story 6 - Track and clean up attachment storage (Priority: P2)

An instance administrator sees attachment storage totals and booking-file metadata for an organizer, then deletes files that should be cleaned up, without opening or downloading their contents.

**Why this priority**: Operators need to understand storage use and clean up files while preserving the privacy promised to attendees.

**Independent Test**: As an administrator, inspect the storage view for a user with booking files, verify totals and metadata, delete a file, and verify that its content is no longer available; verify that the administrator cannot open or download the file content.

**Acceptance Scenarios**:

1. **Given** an administrator views a user's storage, **When** the view loads, **Then** it shows the total attachment storage for bookings organized by that user and the file number, name, size, and booking date for each file.
2. **Given** an administrator selects a listed booking file for deletion, **When** they confirm deletion, **Then** it is removed from the booking and its stored content is deleted.
3. **Given** an administrator is not also an attendee or authorized host for a booking, **When** they try to open or download a listed file, **Then** access to the content is denied.
4. **Given** a booking ends, is cancelled, or is rejected, **When** its applicable retention period passes, **Then** its booking files are deleted after 90 days from the end time or 30 days from cancellation or rejection, respectively.
5. **Given** an operator reviews attachment reporting, **When** the report is updated, **Then** it includes instance storage use, event type and booking adoption, and link retrieval outcomes.

### Edge Cases

- A booking has reached the attachment question's file limit; additional files cannot be added, and replacing an existing file does not consume an extra slot.
- An attendee abandons a booking after selecting files; files not claimed by a booking are deleted within 24 hours.
- A link requires permission, returns an error, redirects, or points to a file larger than the configured limit; the booking still proceeds and the attendee can see the retrieval failure.
- A booking is cancelled or rejected; its files are removed after 30 days. Files for a completed booking are removed 90 days after its end time.
- A booking is rescheduled; its files remain associated with it and are shown in the reschedule communication.
- A seated event has several attendees; each seat is limited by the attachment question's configured maximum, and the booking's files remain visible together with uploader identity distinguishing who added each file.
- An attendee reuses a number that does not exist or belongs to a file uploaded by someone with a different email; no file is copied.
- A resource or attachment cannot be opened because it has been removed or expired; it is not presented as an available file.
- The meeting start time passes while an attendee is viewing the Files area; subsequent changes are rejected.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Event owners MUST be able to add an Attachments question to personal, collective, round-robin, seated, recurring, paid, and requires-confirmation event types.
- **FR-002**: An Attachments question MUST allow the host to set whether an answer is required, a maximum of 1 to 5 files, and whether links are allowed. The default maximum MUST be 3 and links MUST be allowed by default.
- **FR-003**: Attendees MUST be able to select files from their device while booking, with file transfer beginning before the booking is submitted.
- **FR-004**: The feature MUST accept PDF, DOC, DOCX, XLS, XLSX, PPT, PPTX, TXT, CSV, PNG, JPEG (.jpg and .jpeg), GIF, WebP, HEIC, SVG, and ZIP files. Each file MUST be limited to 25 MB by default, with the maximum configurable by the instance operator.
- **FR-005**: Stored files MUST retain the exact bytes provided by the attendee or source; files MUST NOT be converted, compressed, resized, or re-encoded.
- **FR-006**: Attendees MUST be able to provide a link instead of uploading a file when links are enabled. Google Drive, Dropbox, OneDrive, and Box share links MUST be retrieved as files, and other links allowed by the instance's link security policy MUST be followed through redirects. This MUST support permitted links to self-hosted file services. Retrieval MUST be limited by the same maximum file size as uploads.
- **FR-007**: A booking MUST be created even if a provided link cannot be retrieved. The booking's Files area MUST identify the failed item and show the response status and available failure message so the attendee can correct the link.
- **FR-008**: Each stored file MUST receive a unique, instance-wide number displayed in the form `F-<number>`. The number MUST remain the same when the file is replaced and MUST be new when a file is copied for reuse or attached as a new file.
- **FR-009**: Until the booking start time, a person with the attendee booking link MUST be able to add, replace, remove, and reuse files, subject to the question's file limit. These actions MUST be unavailable after the start time.
- **FR-010**: Reuse MUST create a copy of an earlier file only when its recorded uploader email matches the attendee email on the current booking. Reuse MUST work across bookings with any host on the same instance.
- **FR-011**: The booking Files area MUST show attendee files and event resources with file number, name, size, and uploader name and email. It MUST provide open and download actions for available files.
- **FR-012**: Attendee file links MUST require the booking link associated with that file. A file number by itself MUST NOT grant access.
- **FR-013**: The booking organizer and hosts assigned to its event type MUST be able to see all booking files, open and download them, and remove them.
- **FR-014**: A booking with files MUST be visibly marked in the host booking list with a paperclip indicator and file count.
- **FR-015**: Only the event owner MUST be able to add or remove up to five resources on an event type. Resources MUST use the same allowed file types and size limit as attendee files, remain available until removed by the owner, and be copied to each new booking as files attributed to the event owner. Copies already attached to bookings MUST remain with those bookings when an event resource is removed.
- **FR-016**: For seated events, each seat attendee MUST be able to attach up to the configured question limit. Hosts MUST see the files for the shared booking together, with each file attributed to its uploader.
- **FR-017**: Attendee and host booking emails MUST list each file's number, name, size, and open link. Reschedule emails MUST repeat the file list. The first attendee booking email MUST link to event resources.
- **FR-018**: Calendar event descriptions MUST list the file numbers and names associated with the booking.
- **FR-019**: Booking-created, booking-rescheduled, and attachment-changed notifications sent to configured webhook subscribers MUST include each file's number, name, size, content type, and attendee-accessible link.
- **FR-020**: Booking files MUST be removed 90 days after the booking end time, or 30 days after cancellation or rejection. Event type resources MUST remain until removed by their owner.
- **FR-021**: Files selected before booking submission MUST be deleted if they are not claimed by a submitted booking within 24 hours.
- **FR-022**: Instance administrators MUST be able to view total attachment storage for the instance and, for an organizer, the total and metadata list for that organizer's booking files. Administrators MUST be able to delete listed files but MUST NOT be able to open or download file contents solely by virtue of their administrator role.
- **FR-023**: The feature MUST be controllable through an instance-level feature flag, with an operator setting for the maximum file size. It MUST be enabled by default for general availability.
- **FR-024**: The feature MUST record file additions, replacements, removals, and reuse with the acting person's email for booking history and report attachment adoption, link retrieval success, and storage use to operators.
- **FR-025**: The first release MUST exclude browser-based editing or annotation, electronic signatures, Routing Forms, programmatic integrations, and embedded booking components.

### Key Entities *(include if feature involves data)*

- **Booking file**: An uploaded, imported, or reused file associated with a booking, including its file number, name, size, content type, status, source, uploader identity, and retention timing.
- **Event resource**: A file maintained by an event owner and copied to bookings made for that event type.
- **Attachments question**: An event booking question defining whether an attachment is required, how many files may be attached, and whether links are accepted.
- **Booking**: The meeting reservation whose attendees and hosts share a collection of files and resources.
- **Attendee**: A person identified for a booking by the name and email they provide, including an individual seat attendee on a seated event.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Within 60 days after general availability, at least 20% of active event types use an Attachments question or provide event resources.
- **SC-002**: Within 60 days after general availability, Fernwood Talent's follow-up requests for resumes fall below 5% of interview bookings.
- **SC-003**: Within 60 days after general availability, support threads tagged as attachment-related fall by at least 70% compared with the preceding 90-day period.
- **SC-004**: At least 95% of attendees who attempt to attach an allowed file complete booking without needing a separate file-sharing follow-up.
- **SC-005**: In usability checks, at least 90% of attendees can locate and open a booking file from their booking link without host assistance.
- **SC-006**: All files opened by an authorized host or attendee match the originally supplied bytes exactly.

## Assumptions

- A booking link is a bearer credential: anyone who has it can view and manage booking files until the booking starts, as described in the PRD. Attendees are responsible for sharing that link only with intended participants.
- To uphold the stated privacy goal, instance administrators can see file metadata and delete files for storage cleanup but cannot read or download file contents unless they separately have host or attendee access. This resolves the conflict between the PRD's privacy goal and its request for an admin file-open action.
- Files are identified as acceptable using their filename extension. The browser or remote file source supplies the content type used when the file is opened.
- HEIC files are preserved as supplied and are not given a generated JPEG preview in this release.
- The five-file maximum remains in effect per seat for seated events. Event type resources also remain capped at five.
- Retention periods are fixed at 90 days after booking end and 30 days after cancellation or rejection; no event-specific retention override is included in this release.
- Calendar event descriptions list file numbers and names. Files are not uploaded to calendar providers, and conferencing descriptions receive no separate file links.
- The feature is limited to browser booking and host workflows in this release; programmatic integrations, embedded booking components, and Routing Forms are out of scope.
- The additional 95% booking completion and 90% unaided file-finding targets are provisional usability targets because the PRD defines adoption and support outcomes but no task-completion benchmarks.
