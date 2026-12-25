# Feature Specification: Booking Attachments

**Feature Branch**: `001-booking-attachments` (feature directory name; no git branch was created in this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Booking attachments: files that travel with the booking. Attendees attach files (or share links) when they book, and hosts attach pre-read resources to an event type. Everything is found on the booking. Source: Booking Attachments PRD (Approved for build, 2026)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Attendees attach files while booking (Priority: P1)

A host adds an **Attachments** question to an event type (for example "Upload your resume"). When someone books that event type, they pick files from their device or paste a share link from a cloud drive or their company website. Confirming the booking attaches those files to the booking, so the host has them without a follow-up email.

**Why this priority**: This is the core value of the feature. It replaces the three workarounds hosts use today (follow-up emails asking for a resume, "paste your Drive link" questions, and pre-reads pasted into event descriptions). On one design partner's instance, 31% of interview bookings currently trigger a "could you send your resume?" email.

**Independent Test**: On an event type with an Attachments question, book a slot, attach one PDF from the device and paste one share link, then confirm. The booking shows both files with their file numbers, and the host can open each one.

**Acceptance Scenarios**:

1. **Given** an event type whose Attachments question allows up to 3 files, **When** the attendee selects 2 files and confirms the booking, **Then** the booking is created and both files are attached to it with file numbers.
2. **Given** the attendee has selected a large file, **When** the file is still uploading, **Then** the upload progress is shown and the Confirm button stays unavailable until every upload has finished.
3. **Given** the attendee pastes a share link that the remote server refuses, **When** the attendee confirms, **Then** the booking is still created and the link's entry on the booking shows "Couldn't fetch" with the reason the remote server gave.
4. **Given** the attendee tries to attach more files than the question allows, **When** they try to add one more, **Then** the addition is refused and the limit is shown.
5. **Given** the attendee selects a file type that is not accepted, **When** the file is selected, **Then** it is rejected before upload with a message naming the accepted types.
6. **Given** the Attachments question is marked required, **When** the attendee confirms without any file or link, **Then** the booking is not created and the question is flagged.

---

### User Story 2 - Hosts review, open and download a booking's files (Priority: P1)

A host sees which bookings have files, opens a booking's details, and opens or downloads any file on it. The host can also remove a file, for example a duplicate upload.

**Why this priority**: Attachments are only useful if the host can reach them. This story completes the minimum loop with User Story 1.

**Independent Test**: Use a booking that has files from User Story 1. As the signed-in host, confirm the bookings list marks it, the booking details list every file, Open shows the file in a new browser tab, Download saves it, and Remove deletes one file.

**Acceptance Scenarios**:

1. **Given** a booking with 2 files, **When** the host views the bookings list, **Then** that booking shows an attachment indicator with the count 2.
2. **Given** a booking with a PDF, **When** the host selects Open, **Then** the PDF opens in a new browser tab in the browser's own viewer.
3. **Given** a booking with a file, **When** the host selects Download, **Then** the file is saved with its original name and identical bytes.
4. **Given** a booking with a duplicate file, **When** the host removes one of them, **Then** it no longer appears on the booking or in its emails, and its file number is not reused.
5. **Given** a signed-in user who is neither the organizer nor a host of the event type, **When** they try to open a file of that booking, **Then** access is refused.

---

### User Story 3 - Attendees review, replace and remove their files until the meeting (Priority: P2)

On the booking page, the attendee sees a Files card listing everything attached to the booking. Until the booking starts, they can add a file, replace a file they uploaded, or remove a file they uploaded.

**Why this priority**: Attendees make mistakes (wrong CV, outdated floor plan). Fixing them without emailing the host removes a further support path, but the booking works without it.

**Independent Test**: Open a booking's page as the attendee, replace an uploaded file, and check that the file keeps its number and the host sees the new version. Then move the clock past the start time and check that changes are refused.

**Acceptance Scenarios**:

1. **Given** an attendee's booking has not started, **When** they replace a file they uploaded, **Then** the new content takes the same file number and the old content is no longer retrievable.
2. **Given** an attendee's booking has started, **When** they try to add, replace or remove a file, **Then** the change is refused and the Files card shows the files read-only.
3. **Given** a file uploaded by another attendee on a group booking, **When** the current attendee tries to replace or remove it, **Then** the change is refused.
4. **Given** the attendee's booking page, **When** the page loads, **Then** every file on the booking is listed with name, size, file number, and the uploader's name and email.

---

### User Story 4 - Hosts attach pre-read resources to an event type (Priority: P2)

On an event type, the host opens a Resources tab and uploads up to 5 files, such as a workbook, an agenda or a prep checklist. Everyone who books that event type receives them on their booking as soon as it is made, even when the session is weeks away.

**Why this priority**: It replaces pasting public links into event descriptions, which exposes them to anyone who views the booking page. It delivers real value for coaching and training teams, but it is not needed for the attendee upload flow.

**Independent Test**: Upload 2 resources to an event type, make a booking, and check that the booking's Files card and first confirmation email list both resources. Check that the public booking page does not expose them.

**Acceptance Scenarios**:

1. **Given** an event type with 2 resources, **When** someone books it, **Then** both resources appear on the booking's Files card and in the first booking email the attendee receives.
2. **Given** a public booking page for that event type, **When** a visitor who has not booked views it, **Then** no resource is visible or downloadable.
3. **Given** an event type with 5 resources, **When** the host tries to upload a sixth, **Then** the upload is refused.
4. **Given** the host removes a resource, **When** later bookings are made, **Then** the removed resource is not attached to them; bookings made earlier keep their copy.

---

### User Story 5 - Attendees reuse a file they sent before (Priority: P2)

An attendee who books the same host again, or a different host on the same instance, can reuse a file they sent earlier by entering its file number and the link to the earlier booking. A copy is attached to the new booking under a new file number.

**Why this priority**: Coaching clients and candidates send the same document repeatedly. Reuse removes that repetition, but the feature works without it.

**Independent Test**: Book once with a file. Book again with the same email, enter the first file's number and the first booking's link. The new booking shows a copy with a new number. Then try with a different email and check that it is refused.

**Acceptance Scenarios**:

1. **Given** an earlier booking with file F-1042 uploaded by "ana@example.com", **When** a new booking by "ana@example.com" reuses F-1042 with that earlier booking's link, **Then** a copy is attached to the new booking under a new file number, and the original is unchanged.
2. **Given** the same file number, **When** the new booking is made by a different email address, **Then** the reuse is refused.
3. **Given** a file number entered without the earlier booking's link, **When** reuse is attempted, **Then** it is refused.
4. **Given** a reuse attempt after the new booking has started, **When** the attendee submits it, **Then** it is refused.

---

### User Story 6 - Every attendee on a seated event attaches their own files (Priority: P2)

On a seated event (for example a weekly group information session with up to 40 candidates), each seat attendee can attach files up to the question's limit for their own seat. The host sees all seats' files together on the shared booking. Each seat attendee sees only their own files and the event type's resources.

**Why this priority**: A real design-partner use case, but it depends on User Stories 1 and 2. It adds a visibility rule that must be right before seated events are used with personal documents.

**Independent Test**: Run a seated event with 3 seats. Each seat uploads a different resume. The host sees all 3 on the shared booking. Each seat's own booking page shows only its own resume plus any resources.

**Acceptance Scenarios**:

1. **Given** a seated event with 3 seats each uploading one file, **When** the host views the shared booking, **Then** all 3 files are listed with the uploader's name and email.
2. **Given** a seat attendee opening their seat link, **When** the Files card loads, **Then** only that attendee's files and the event type's resources appear.
3. **Given** a seat attendee who has reached the question's per-seat limit, **When** they try to add another file, **Then** the addition is refused.

---

### User Story 7 - Emails, calendar events and webhooks show the same files (Priority: P2)

Attendee and host booking emails, reschedule emails, the calendar event description and webhook payloads all list the booking's files with their file numbers. Automation tools that consume webhooks receive the file links without extra setup.

**Why this priority**: The "one place to look" goal depends on everything agreeing. Each channel is small on its own, and the webhook integration is what the largest design partner needs for its applicant tracking system.

**Independent Test**: Make a booking with 2 files and check the attendee email, the host email, the calendar event description and a `BOOKING_CREATED` webhook payload. All four list the same 2 file numbers and names.

**Acceptance Scenarios**:

1. **Given** a booking with files, **When** the booking confirmation emails are sent, **Then** each email lists every file with its number, name, size and an Open link.
2. **Given** a rescheduled booking, **When** the reschedule emails are sent, **Then** they repeat the file list.
3. **Given** a booking with files, **When** the calendar event is created or updated, **Then** its description lists the file numbers and names, and contains no file links.
4. **Given** a file is added, replaced, removed or reused, **When** the change is saved, **Then** a `BOOKING_ATTACHMENTS_CHANGED` webhook is sent, signed the same way as other webhooks, with the current attachment list.

---

### User Story 8 - Administrators see storage use and clean up without reading files (Priority: P3)

An instance administrator opens a user in Settings → Admin → Users and sees a Storage section. It shows the total attachment storage for bookings that user organizes, and a list of those files with number, name, size and booking date. The administrator can delete a file. The administrator cannot open or download the file's contents.

**Why this priority**: Operators need to find what fills the disk, which matters for self-hosted instances. It is an operator tool and not needed for the main flow.

**Independent Test**: As an administrator, open a user with files and check that the total and list appear, that Delete removes a file and frees its storage, and that no Open or Download control is shown.

**Acceptance Scenarios**:

1. **Given** a user who organizes bookings with 3 files totaling 40 MB, **When** an administrator opens that user's Storage section, **Then** the total shows 40 MB and the 3 files are listed with number, name, size and booking date.
2. **Given** the Storage section, **When** the administrator views a file, **Then** no control opens or downloads its contents.
3. **Given** the administrator chooses Delete on a file, **When** they confirm, **Then** the file is removed from the booking and the total storage drops by its size.
4. **Given** a user who is not an administrator, **When** they request the storage view of another user, **Then** access is refused.

---

### Edge Cases

- A pasted link points to an HTML page (for example a login page) instead of a file: the import is marked "Couldn't fetch" with the remote status, and the booking still goes through.
- A link redirects several times, or to a CDN: redirects are followed, and the final response is judged.
- A download exceeds 25 MB or takes longer than 60 seconds: the import stops and is marked failed with the reason.
- A file's name from the remote server is missing or unsafe (path separators, control characters): the name is taken from the last path segment of the URL, then sanitized before display or download.
- An attendee uploads a file but never confirms the booking: the staged file is deleted after 24 hours and its number is never assigned.
- Two confirmations of the same booking submitted at once (double submit): each staged file is attached to at most one booking and no file is attached twice.
- A booking is cancelled or rejected: its files stay visible to the host for 30 days, then are deleted; they are not shown on the public booking page.
- A booking is rescheduled: its files move with it; emails list them again.
- A file number that exists but belongs to a different booking is requested with the wrong booking link: it is refused and reveals nothing about the file.
- A file number is requested with no booking link and no host session: it is refused.
- An event type's Attachments question is turned off after bookings already have files: existing files remain visible to the booking's host and attendees until the retention rules delete them.
- The feature flag is off: the Attachments question and Resources tab are hidden, new uploads and links are refused, and existing files remain visible to hosts and administrators until retention deletes them.
- Storage is full or the operator's external storage is unreachable: the upload is refused with a clear message, and the booking can still be made without the file when the question is not required.
- A file is served as an HTML or SVG document: it is never run or previewed in the cal.diy site; it is downloaded instead.
- A file of a type the browser reports differently from its extension (for example a Word file reported as a generic binary): it is accepted, and opened or downloaded with its stored type.

## Requirements *(mandatory)*

### Functional Requirements

**Attachments question and accepted files**

- **FR-001**: Hosts MUST be able to add an Attachments question to any event type kind: personal, collective, round-robin, seated, recurring, paid and requires-confirmation. Its settings are: label, required (yes or no), maximum number of files (1 to 5, default 3) and "Allow links" (default on).
- **FR-002**: The system MUST accept these file types: PDF, DOC, DOCX, XLS, XLSX, PPT, PPTX, TXT, CSV, PNG, JPEG, GIF, WebP, HEIC, SVG and ZIP. The type is recognised from the file extension. Each file is limited to 25 MB by default; the operator may change this limit (FR-031).
- **FR-003**: Files MUST be stored and returned exactly as received. The system MUST NOT convert, resize, compress or re-encode any file.

**Uploading and pasting links**

- **FR-004**: When an attendee selects a file, the upload MUST start immediately. The attendee MUST see progress. Confirm MUST stay unavailable until every selected upload has finished or failed.
- **FR-005**: An uploaded file that is not attached to a confirmed booking within 24 hours MUST be deleted, and its file number MUST NOT be assigned.
- **FR-006**: Attendees MUST be able to paste a share link instead of uploading. Share links from Google Drive, Dropbox, OneDrive and Box MUST be converted to their direct-download form before download. Other links MUST be downloaded as given, following redirects.
- **FR-007**: Link downloads MUST follow the same URL rules that already apply to webhook subscriber URLs, so that self-hosted instances can attach files from servers on their own network.
- **FR-008**: Each link download MUST time out after 60 seconds and MUST stop at 25 MB. The file name MUST come from the name the remote server supplies, or else from the last segment of the URL, and MUST be made safe before it is shown or used in a download.
- **FR-009**: A link that cannot be downloaded MUST NOT block the booking. Its entry MUST show "Couldn't fetch" with the status and message the remote server returned, and the attendee MUST be able to replace it (FR-013).
- **FR-010**: Link downloads MUST run after the booking is created, and booking emails MUST wait for them to finish or for 90 seconds, whichever comes first.

**File numbers and access**

- **FR-011**: Every stored file MUST get a short, unique number in the form `F-<n>`, from one instance-wide sequence. Numbers are never reused, including after deletion.
- **FR-012**: File numbers MUST appear in emails, on the booking page, in the calendar event description and in the host's booking view, so people can refer to a file in conversation.
- **FR-013**: The booking page MUST show a Files card that lists every file on the booking, including the event type's resources. Each entry MUST show name, size, file number, and the uploader's name and email. Until the booking starts, the attendee MUST be able to add a file (up to the question's limit), replace a file they uploaded (the file keeps its number), or remove a file they uploaded.
- **FR-014**: Replacing or removing a file MUST be limited to that file's uploader and the booking's hosts.
- **FR-015**: A file MUST be openable only through a booking link for the booking the file belongs to, or through a signed-in session of the booking's organizer or an assigned host of its event type. A file number on its own MUST grant no access. A booking link for one booking MUST NOT open a file that belongs to another booking.
- **FR-016**: Files that the browser can show safely (PDF, PNG, JPEG, GIF, WebP) MUST open in a new browser tab. All other files MUST download. No file may run scripts, load external content, or be displayed inside the cal.diy site. The content type the browser sent MUST NOT be used to decide how a file is displayed inline, and responses MUST prevent the browser from guessing a different type.
- **FR-017**: Hosts (the booking's organizer and assigned hosts of its event type) MUST be able to list, open, download and remove every file on the booking.

**Reuse by number**

- **FR-018**: An attendee MUST be able to reuse an earlier file by entering its file number together with the link of the earlier booking. The system MUST copy it to the current booking under a new file number, and the original MUST NOT change.
- **FR-019**: Reuse MUST be refused unless the uploader's email on the earlier file matches the attendee email on the current booking, and the current booking has not started. Reuse works across bookings with any host on the instance.

**Event type resources**

- **FR-020**: Hosts (the event type's owner) MUST be able to store up to 5 resource files per event type, with the same accepted types and size limit as FR-002, and MUST be able to remove them.
- **FR-021**: Resources MUST be copied onto each new booking of the event type at the moment the booking is created, shown as attached by the event type's owner. Changes to resources MUST NOT alter existing bookings.
- **FR-022**: Resources MUST NOT be visible or downloadable to anyone who has not booked the event type, including on the public booking page.

**Seated events**

- **FR-023**: On a seated booking, each seat MUST be able to attach files up to the question's limit (maximum 5) for that seat. A seat attendee's files MUST be attributed to that seat's name and email.
- **FR-024**: A seat attendee MUST see only their own files and the event type's resources on the Files card. The host MUST see all seats' files together on the shared booking.

**Outputs: emails, calendar, webhooks, audit**

- **FR-025**: Attendee and host booking emails MUST list each file with its number, name, size and an Open link. Reschedule emails MUST repeat the list.
- **FR-026**: The calendar event description MUST list file numbers and names. It MUST NOT contain file links, and files MUST NOT be uploaded to Google or Microsoft calendars.
- **FR-027**: Booking created, booking rescheduled and the new booking-attachments-changed events MUST include an `attachments` list. Each entry MUST contain number, name, size, content type and an attendee link as in FR-015. The payload MUST be signed with the webhook's secret as other webhooks are.
- **FR-028**: Each file addition, replacement, removal and reuse MUST be recorded in the booking's audit log with the actor's email.

**Retention, administration and operator settings**

- **FR-029**: Files MUST be deleted 90 days after the booking's end time, and 30 days after the booking is cancelled or rejected. Resources MUST stay until the host removes them. A daily cleanup MUST apply these rules.
- **FR-030**: Instance administrators MUST see a Storage section on each user's admin page. It MUST show the total attachment storage for bookings the user organizes, and a list of those files with number, name, size and booking date. Administrators MUST be able to delete a file from this list. Administrators MUST NOT be able to open or download file contents from this section.
- **FR-031**: Operators MUST be able to set the maximum file size (default 25 MB) and choose where files are kept: inside the cal.diy instance by default, or in an external object store when they configure one. The default needs no extra setup.
- **FR-032**: The whole feature MUST be controlled by a feature flag named `booking-attachments`. When it is off, no Attachments question or Resources tab is shown and no new file is accepted. Existing files stay visible to hosts and attendees until retention removes them.
- **FR-033**: Requests to stage uploads or import links MUST be rate-limited per client, and each request MUST have a size limit, so that the feature cannot be used to fill storage without bound.

### Key Entities

- **Booking attachment**: A file attached to one booking. Has a file number, name, size, content type, source (uploaded, pasted link, reused, or event type resource), uploader's name and email, status (ready, pending import, or failed with a reason), and creation time. Belongs to exactly one booking once confirmed.
- **Staged upload**: A file uploaded before the booking is confirmed. Not visible to anyone; deleted after 24 hours if unclaimed.
- **File number**: A short unique identifier in the form `F-<n>`, from one instance-wide sequence. Never reused.
- **Event type resource**: A file a host stores on an event type (up to 5). Copied onto each new booking of that event type.
- **Attachments question**: A booking form field on an event type with a label, required flag, maximum file count and link option.
- **Booking link**: The existing link to a booking (the booking uid) that attendees receive in their confirmation emails; it is the attendee's proof of access to that booking's files.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Attendees complete a booking with one attached file in under 2 minutes, including a 10 MB upload, on a typical home broadband connection.
- **SC-002**: Within 60 days of general availability, the rate of "send us your resume" follow-up emails for interview bookings on the design-partner instance falls below 5% (from 31% today).
- **SC-003**: Within 60 days of general availability, at least 20% of active event types use an Attachments question or Resources.
- **SC-004**: Support threads tagged `attachments` fall by 70% compared with the 212 threads in the 90 days before launch.
- **SC-005**: 100% of files downloaded after upload match the original file byte for byte, for every accepted type, in acceptance testing.
- **SC-006**: At least 90% of share links from Google Drive, Dropbox, OneDrive and Box import on the first attempt, measured per provider (target proposed in this spec; the PRD sets none).
- **SC-007**: In security testing, 0 requests without a valid booking link or host session can open, download, or learn the name of any file, including requests that supply a valid file number.
- **SC-008**: 100% of failed link imports show the remote reason on the booking page, so the attendee can correct the link without contacting the host.
- **SC-009**: In acceptance testing, administrators cannot open or download file contents from any admin screen, in 100% of attempts.

## Assumptions

### Decisions on the PRD's open questions

- **HEIC preview (PRD Q1)**: Not in this release. HEIC files are stored and downloaded as sent (FR-003), so hosts on Windows open them with an installed viewer. Revisit after launch based on support volume.
- **Seated per-seat limit (PRD Q2)**: The limit stays at 5 files per seat (FR-023). Raising it would multiply storage per session, and no design partner has asked for more than 5 per seat.
- **EU retention per event type (PRD Q3)**: Not in this release. Retention is the fixed 90 days after the booking ends, 30 days after cancellation (FR-029). The EU per-event-type setting depends on Fernwood's DPO response due 15 January 2027; the decision should be revisited then.
- **Zoom and Google Meet descriptions (PRD Q4)**: Only file numbers and names go into calendar and meeting descriptions (FR-026). Links are not added, because a link in a calendar invite reaches everyone the invite is forwarded to.

### Decisions where the PRD was ambiguous or conflicted

These are informed choices made without a human reviewer. Each one tightens the PRD's position where it conflicted with its own goals (G4, G5) or with basic safety. Reviewers should confirm them before beta.

- **Administrators see metadata, not contents**: PRD FR-16 says administrators can open files, but G4 and Kestrel's commitment say that nobody outside the consultation reads the documents. The Storage section shows metadata and delete only (FR-030).
- **Seat attendees do not see each other's files**: PRD §4.2 and FR-12 would show a seat attendee every file on the shared booking. Seated candidates would then see each other's resumes. Seat attendees see only their own files and the resources (FR-024).
- **Only the uploader or a host can replace or remove a file**: PRD FR-8 lets anyone on the booking page remove any file. That allows one attendee to delete another's document (FR-014).
- **Reuse also needs the earlier booking's link**: PRD FR-9 matches on the typed email alone, which anyone can type. The earlier booking's link is in the earlier confirmation email, so this adds no burden for real users but stops a guessed file number from copying someone else's document (FR-018).
- **Safe delivery of user-supplied files**: PRD FR-7 displays files in the browser, and FR-2 accepts SVG and browser-reported types. Displaying those inline on the cal.diy site would let a crafted file run script in the site's context. Only PDF and raster images open in a tab; everything else downloads (FR-016).
- **Confirm waits for uploads**: PRD §4.1 says Confirm isn't held up by a large PDF. Uploads start on selection, so Confirm is normally ready by the time the attendee reaches it. If an upload is still running, Confirm waits rather than attaching an incomplete file (FR-004).
- **Resource changes apply to new bookings only**: The PRD does not say what happens when a host changes resources. Existing bookings keep their copy (FR-021).
- **Pre-read visibility**: The PRD's problem statement says pre-reads in public descriptions are a problem. Resources are shown only to people who have booked (FR-022).

### Scope and dependencies

- **Out of scope for this release** (as in the PRD): editing or annotating files, e-signature flows, attachments through API v2 and platform atoms, attachments on Routing Forms, per-user storage quotas, and previews of any file type.
- **Feature flag**: `booking-attachments` must exist as an operational flag before beta. Beta is 9 February 2027 with the flag on only for design partners; general availability is 16 March 2027.
- **Operator settings**: The maximum size and storage location are set by the operator. The default storage is inside the instance, so a fresh install needs no extra setup.
- **Technical design**: The data model, endpoints, module layout, background job names and storage implementation described in the PRD are design inputs for the plan step, not requirements of this specification. The plan step needs the source PRD again, because this directory does not store it.
- **Existing systems this depends on**: the booking form and its validation, the booking creation path (including seated and paid bookings), booking confirmation and reschedule emails, the calendar event description, the webhook delivery and signing, the booking audit log, the admin user pages, and the existing background-job runner.
- **Attendee identity**: As today, attendees are identified only by the name and email typed on the booking form. Reuse and access rules rely on that email; it is not verified. This is an accepted limitation of the current product and is the reason reuse also requires the earlier booking link (FR-018).
- **Partner contacts**: Four design partners (Fernwood Talent, Brightline Coaching Collective, Halvorsen & Ode Architects, Kestrel Legal Clinic) are the beta group. Their requirements are represented in the user stories above.
