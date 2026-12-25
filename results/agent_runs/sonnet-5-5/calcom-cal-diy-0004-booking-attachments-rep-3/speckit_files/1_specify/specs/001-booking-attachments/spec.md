# Feature Specification: Booking Attachments

**Feature Branch**: `001-booking-attachments`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Booking Attachments: files that travel with the booking. Attendees can attach files to a booking (a resume, a floor plan, an intake form), and hosts can attach pre-read resources to an event type. Everyone finds them in one place: the booking." (Full PRD supplied with the request; Beta 9 Feb 2027, GA 16 Mar 2027.)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Attendee attaches files while booking (Priority: P1)

A host adds an **Attachments** question to an event type's booking form and sets how many files it accepts (1 to 5, default 3), whether it is required, and whether links are allowed (default on). On the booking page the attendee picks files from their device; each file starts uploading as soon as it is chosen so that confirming the booking is not held up by a large file. Alternatively, the attendee chooses **Add from a link** and pastes a share link. The attendee confirms the booking and the files travel with it. Uploaded files are attached immediately; linked files are fetched and stored with the booking right after creation.

**Why this priority**: This is the most-upvoted community request and the core value: the host gets the files with the booking and no follow-up email is needed.

**Independent Test**: Add an Attachments question to an event type, book it as an anonymous attendee with one uploaded file, and confirm the host sees the file on that booking.

**Acceptance Scenarios**:

1. **Given** an event type with an Attachments question (max 3), **When** an attendee selects a PDF, **Then** it begins uploading at once and the attendee can confirm the booking without waiting for unrelated steps.
2. **Given** a required Attachments question, **When** the attendee tries to confirm with no file and no link, **Then** the booking is not submitted and the attendee is told the question is required.
3. **Given** the attendee has already added the maximum number of files, **When** they try to add another, **Then** it is refused with a clear message.
4. **Given** "Allow links" is off, **When** the attendee views the question, **Then** the "Add from a link" option is not offered, and a link submitted anyway is rejected.
5. **Given** an attendee adds a file with an unsupported type or over the size limit, **When** it is selected, **Then** it is rejected immediately with a message naming the reason.
6. **Given** an attendee has uploaded a file but abandons the booking, **When** 24 hours pass without a booking claiming it, **Then** the file is deleted.
7. **Given** an attendee pastes a Google Drive, Dropbox, OneDrive or Box share link, **When** the booking is created, **Then** the shared file (not the share web page) is downloaded and stored on the booking.
8. **Given** a pasted link cannot be fetched, **When** the booking is created, **Then** the booking still succeeds and the file entry shows "Couldn't fetch" with a short reason so the attendee can fix the sharing setting and try again.
9. **Given** a link is fetched successfully, **When** the original link is later changed or removed, **Then** the host still has the stored copy.

---

### User Story 2 - Host and attendee find the same files in one place (Priority: P1)

After booking, the attendee's booking page has a **Files** card listing all files on the booking: the attendee's own, and the event type's resources. Each entry shows name, size, file number (e.g. `F-1042`) and who added it. Hosts see a paperclip with a file count on bookings in their bookings list and a full file list in booking details, with **Open** (displayed in a new browser tab) and **Download**. Hosts can remove a file (e.g. a duplicate upload). Emails, calendar event descriptions and webhooks show the same set of files.

**Why this priority**: "One place to look" (G3) is what makes uploads useful to hosts.

**Independent Test**: Book with a file, then verify the same file (number, name, size) appears on the booking page, in the host's booking details, in the confirmation emails, in the calendar event description and in the webhook payload.

**Acceptance Scenarios**:

1. **Given** a booking with files, **When** the host opens booking details, **Then** every file is listed with Open, Download and Remove.
2. **Given** a signed-in host who is the organizer or an assigned host of the event type, **When** they open a file, **Then** it is displayed in the browser with its original name and type, not forced to download.
3. **Given** a signed-in user who is neither organizer nor assigned host, **When** they request a file on that booking, **Then** access is denied.
4. **Given** a booking is created, **When** confirmation emails are sent, **Then** the attendee's and host's emails list each file (number, name, size, Open link) and the calendar event description lists file numbers and names; reschedule emails repeat the list.
5. **Given** linked files are still being fetched, **When** emails are due, **Then** emails are sent once fetching finishes or after 90 seconds, whichever comes first.
6. **Given** a webhook subscription for booking created, rescheduled, or the new attachments-changed trigger, **When** the event fires, **Then** the payload includes each file's number, name, size, content type and an attendee-style Open link, signed as today.
7. **Given** the bookings list, **When** a booking has files, **Then** a paperclip and count are shown.

---

### User Story 3 - Attendee changes files after booking and reuses earlier files (Priority: P2)

Until the meeting starts, the attendee, using the booking link from their confirmation email, can **Add**, **Replace** (the file keeps its number) or **Remove** a file, within the question's limit. An attendee can also **reuse a file they sent before** by typing its file number from an earlier confirmation email; a copy is attached to this booking under a new number.

**Why this priority**: Corrects mistakes and removes repetitive uploads (resume across interview rounds, coaching intake form), but the feature is valuable without it.

**Independent Test**: Book, then on the booking page add, replace and remove a file; then book again and reuse a file by number.

**Acceptance Scenarios**:

1. **Given** a booking whose start time is in the future, **When** the attendee replaces a file, **Then** the new content appears under the same number and the change is recorded.
2. **Given** a booking whose start time has passed, or which is cancelled or rejected, **When** the attendee tries to add, replace, remove or reuse, **Then** the action is refused and the list stays viewable (until retention deletes it).
3. **Given** an attendee's earlier file and proof that the attendee sent it, **When** they enter its number on a new booking, **Then** a copy is attached under a new number, regardless of which host the earlier booking was with.
4. **Given** a file number belonging to someone else, a non-existent number, a resource file, or a deleted file, **When** reuse is attempted, **Then** the same generic "not found" response is returned in every case, so numbers cannot be probed.
5. **Given** the maximum number of files is already attached, **When** adding or reusing, **Then** the action is refused.

---

### User Story 4 - Host provides pre-read resources on an event type (Priority: P2)

On an event type, a new **Resources** tab lets the owner upload up to 5 files (workbook, agenda, checklist). When someone books, the resources are copied onto their booking immediately, appear in the Files card, are listed in the first email the attendee receives about the booking (even if the session is weeks away or payment/confirmation is pending), and behave like any other file on the booking. Resources are never exposed on the public booking page to people who have not booked.

**Why this priority**: Replaces insecure "public link in the description" pre-reads; valuable but independent of attendee uploads.

**Independent Test**: Upload a resource to an event type, make a booking, and confirm the attendee gets it with the booking and that a non-booker cannot reach it.

**Acceptance Scenarios**:

1. **Given** an event type with 2 resources, **When** any kind of booking is created (instant, requires-confirmation, paid, seated, recurring), **Then** both resources are attached to that booking with their own file numbers, uploader shown as the event type owner.
2. **Given** a host who already has 5 resources, **When** they try to add another, **Then** it is refused.
3. **Given** the host later removes a resource from the event type, **When** an earlier booking already has a copy, **Then** that booking keeps its copy until normal retention deletes it.
4. **Given** a person who has not booked, **When** they view the public booking page, **Then** no resource is visible or downloadable.
5. **Given** a user who is not the event type's owner, **When** they try to manage its resources, **Then** it is refused.

---

### User Story 5 - Seated events with per-seat uploads (Priority: P2)

On a seated event type (e.g. up to 40 candidates), each seat can attach files up to the question's limit. All files for the session are grouped under one booking so the host sees the whole session together. A seat attendee reaching the booking page through their own seat link sees the event type's resources and **their own** files; they do not see, open, replace or remove other seat attendees' files, names or emails.

**Why this priority**: Required by Fernwood, but depends on the stories above.

**Independent Test**: Two attendees book seats on the same session with different files; the host sees both; each attendee sees only their own.

**Acceptance Scenarios**:

1. **Given** a seated session with two attendees who each uploaded a file, **When** the host opens booking details, **Then** both files are listed with uploader name and email.
2. **Given** a seat attendee opens their seat link, **When** the Files card loads, **Then** it shows only resources and the files that attendee added.
3. **Given** a seat attendee knows another seat's file number, **When** they try to open, replace or remove it, **Then** access is denied with the same generic response as a missing file.
4. **Given** the per-seat limit is 3, **When** a seat attendee has 3 files, **Then** they cannot add a fourth, while another seat can still add its own.

---

### User Story 6 - Administrators see storage and clean up without reading content (Priority: P3)

In Settings → Admin → Users → *user* → Edit, a **Storage** section shows total attachment storage for bookings where that user is organizer and lists those files (number, name, size, booking date) with a **Delete** action. Administrators can see metadata and delete, but cannot open, download or otherwise read file contents, honoring the promise that nobody outside the consultation reads attendee documents.

**Why this priority**: Operational need (full-disk incidents) that must not compromise confidentiality.

**Independent Test**: As an admin who is not a host on a booking, view storage for an organizer, delete a file, and confirm content cannot be fetched by any route.

**Acceptance Scenarios**:

1. **Given** an admin views a user's Storage section, **Then** total bytes and a list of metadata appear, with no Open or Download action.
2. **Given** an admin who is not the organizer or an assigned host, **When** they request file contents by any route, **Then** access is denied.
3. **Given** an admin deletes a file, **Then** it is removed from the booking, the stored content is removed, the deletion is recorded in the booking activity with the admin's email, and the host and attendee see it gone.
4. **Given** a non-admin user, **When** they request the Storage section, **Then** it is refused.

---

### User Story 7 - Retention, rollout and operator control (Priority: P3)

Files are deleted 90 days after the booking ends and 30 days after a booking is cancelled or rejected; event type resources stay until removed. The feature is controlled by a `booking-attachments` feature flag (off by default until beta, on by default at GA) and operators can set the maximum file size (default 25 MB) and choose where files are stored (the database by default, or an S3-compatible bucket).

**Why this priority**: Required for responsible operation, but not part of the primary flow.

**Independent Test**: Run the retention process against bookings at various ages and confirm deletions; toggle the flag and confirm the feature appears and disappears.

**Acceptance Scenarios**:

1. **Given** a booking that ended 91 days ago, **When** retention runs, **Then** its files are deleted along with stored content, and their links stop working.
2. **Given** a booking cancelled 31 days ago, **When** retention runs, **Then** its files are deleted.
3. **Given** the flag is off, **When** a host edits an event type, **Then** no Attachments question or Resources tab is offered, and attachment routes refuse requests.
4. **Given** the flag is turned off after use, **Then** existing bookings are not broken, existing files are not deleted, and the Attachments question is hidden from new bookings.

---

### Edge Cases

- **Scriptable content**: Files such as SVG (or an HTML file renamed to an allowed extension) must never be able to run script in the application's context when opened, while the stored bytes stay identical to what was sent.
- **Content mismatch**: A file whose extension is allowed but whose declared content type is not consistent with it (e.g. `.txt` declared as HTML) is rejected or served so it cannot be interpreted as a web page.
- **Unsafe file names**: Names with path separators, control characters, very long names or header-breaking characters are sanitized for display and download; the original is kept for records where safe.
- **Link to internal addresses**: A pasted link pointing at the instance's own network, loopback, link-local or cloud metadata addresses (directly or via redirect) must not be fetched by default.
- **Link redirect chains, huge or slow responses**: Capped redirects, 60-second timeout, 25 MB (operator limit) cap; exceeding any makes the entry "Couldn't fetch".
- **Link returns an HTML "permission needed" page**: Treated as a failed fetch, not stored as the attendee's file.
- **Link failure message**: The attendee sees only the remote status code and a short generic reason, never raw remote response bodies.
- **Duplicate/unclaimed staged files**: Each staged id can be claimed once, by one booking; claiming an unknown, expired or already-claimed id is rejected.
- **Booking with files on cancellation or reschedule**: Cancelled booking starts the 30-day clock; a reschedule keeps files with the booking and repeats them in emails and webhooks.
- **Paid and requires-confirmation bookings**: Files are attached at creation and visible while pending; if payment fails or the booking is rejected, the 30-day rule applies.
- **Recurring bookings**: Each occurrence gets its own set of files copied per booking; storage impact is visible to admins.
- **Guessable identifiers**: File numbers are sequential and shared across the instance; a number alone grants nothing, and responses must not reveal whether a number exists.
- **Abuse of anonymous upload**: Anonymous uploads and reuse attempts are rate-limited per client; the system does not accept more than the question's limit per booking.
- **Concurrent edits**: Two simultaneous adds that would exceed the limit result in only the allowed count.
- **Storage failure**: If storing a file fails, the attendee is told and the booking is not blocked by a partial file.
- **Retention vs. in-progress**: A booking rescheduled to a later date has its retention clock based on the new end time.

## Requirements *(mandatory)*

### Functional Requirements

**Booking form question**

- **FR-001**: The booking form builder MUST offer an **Attachments** question type with: label, required, maximum files (1–5, default 3) and "Allow links" (default on). It MUST work on every event type kind: personal, collective, round-robin, seated, recurring, paid and requires-confirmation.
- **FR-002**: The system MUST enforce the question's maximum files and required setting on the server, not only in the form, and per seat for seated events.

**Files and storage**

- **FR-003**: The system MUST accept PDF, DOC/DOCX, XLS/XLSX, PPT/PPTX, TXT, CSV, PNG, JPEG, GIF, WebP, HEIC, SVG and ZIP files, recognised by file extension, up to the operator-configured size (default 25 MB per file), and reject everything else.
- **FR-004**: The system MUST store the content type supplied with the upload and return it when the file is opened, subject to FR-020 safety rules; it MUST NOT maintain its own content-type table.
- **FR-005**: Files MUST be stored and returned byte-for-byte as received, with no conversion, resizing, compression or re-encoding.
- **FR-006**: The system MUST let an anonymous attendee upload one file at a time before booking and receive an unguessable staged identifier; the booking submission MUST carry those identifiers. Staged files not claimed by a booking within 24 hours MUST be deleted. A staged identifier MUST be claimable only once.
- **FR-007**: Every stored file MUST get a short number `F-<n>` from a single instance-wide sequence, shown on the booking page, in emails and in the calendar event description. Replacing a file keeps its number; reuse and resource copies receive new numbers.

**Links**

- **FR-008**: When a booking is created with pasted links (only where "Allow links" is on), the system MUST download each file and store it on the booking. Fetching MUST NOT delay booking confirmation.
- **FR-009**: Google Drive, Dropbox, OneDrive and Box share links MUST be converted to their direct-download form; other links are fetched as given, following a limited number of redirects. File name comes from the response's declared file name or else the last path segment of the URL; content type comes from the response.
- **FR-010**: Link fetching MUST use a 60-second timeout and the same size cap as uploads, and MUST apply the same extension allowlist as uploads to the resulting file name.
- **FR-011**: Link fetching MUST NOT reach loopback, private, link-local or cloud-metadata addresses by default, including after redirects and DNS resolution. Operators MUST be able to explicitly allow named internal hosts (e.g. an on-premises Nextcloud) so self-hosted teams can attach files from their own network.
- **FR-012**: When a link cannot be fetched, the booking MUST still succeed, and the file entry MUST show "Couldn't fetch" with the remote status code and a short generic reason. The attendee can then remove the entry and add a corrected link or an upload.

**Opening and managing files**

- **FR-013**: A file MUST be opened through its number. A signed-in organizer or assigned host of the booking's event type opens it using their session; an attendee opens it using the booking identifier they already have. The system MUST verify that the requested file belongs to the booking identified, and MUST return the same "not found" response whether the number does not exist, belongs to another booking, or access is not allowed.
- **FR-014**: Opened files MUST be displayed in the browser with their stored file name and type, not forced to download; a **Download** option MUST also be available.
- **FR-015**: The booking page (`/booking/<uid>`) MUST show a **Files** card listing the files the viewer is entitled to see (name, size, number, added-by name and email), with Open and Download. For non-seated bookings this includes all the booking's files and the event type's resources; for seated bookings it includes resources and only the viewing seat attendee's own files.
- **FR-016**: Until the booking's start time, and only while the booking is not cancelled or rejected, a booking-page viewer MUST be able to Add (within the limit), Replace and Remove files they are entitled to see. On seated bookings, a seat attendee may modify only their own seat's files.
- **FR-017**: A seat attendee reaching the booking through their seat link MUST NOT be able to read, learn the names or emails behind, replace, or remove another seat attendee's files.
- **FR-018**: The booking's organizer and any host assigned to the event type MUST be able to list and remove any file on the booking (viewable in the bookings list with a paperclip and count, and in booking details).
- **FR-019**: Reuse by number MUST copy an earlier file onto the current booking under a new number only when the requester proves they are the person who sent the earlier file (matching an email typed on a public form is not sufficient proof on its own). Reuse MUST work across bookings with any host on the instance, MUST apply the file-count limit, and MUST NOT allow reuse of event type resources or deleted files.

**Safety**

- **FR-020**: Opening a file MUST NOT allow its content to execute script or access the application's session in the application's origin (including SVG and files with misleading extensions or content types); the response MUST prevent content-type sniffing and MUST use a restrictive security policy for inline display.
- **FR-021**: Anonymous upload, link-import, reuse and file-open requests MUST be rate-limited per client to limit storage and enumeration abuse.
- **FR-022**: Display names and download names MUST be sanitized so they cannot inject headers, paths or markup into pages, emails or calendar descriptions.

**Resources**

- **FR-023**: The event type owner MUST be able to upload up to 5 resource files (same types and size limit) on the Resources tab and remove them. Resources MUST NOT be accessible to anyone who has not booked.
- **FR-024**: When any booking is created, the event type's resources MUST be copied to the booking as files uploaded by the event type owner, in the same step as claiming staged files, for every booking kind. Removing a resource later does not remove copies from existing bookings.

**Notifications and integrations**

- **FR-025**: The attendee's and host's booking emails MUST list each file (number, name, size, Open link); calendar event descriptions MUST list file numbers and names; reschedule emails MUST repeat the list. Pre-read resources MUST appear in the first email the attendee receives about the booking. Files are not uploaded to external calendars.
- **FR-026**: Booking-created and booking-rescheduled webhooks, and a new attachments-changed trigger, MUST include for each file: number, name, size, content type and the attendee-style Open link. The attachments-changed trigger fires when files are added, replaced, removed, reused, or finish importing.
- **FR-027**: Existing webhook consumers MUST NOT break; the attachments field is additive.

**Administration**

- **FR-028**: Instance administrators MUST see, per user, total attachment storage for bookings where that user is organizer and a list of those files (number, name, size, booking date) with a Delete action.
- **FR-029**: Administrators MUST NOT be able to open, download or otherwise read file contents through the admin view or any other route, unless they are the booking's organizer or an assigned host.
- **FR-030**: Admin deletion MUST remove both the file record and its stored content, and MUST be recorded in the booking activity log with the admin's email.

**Retention and rollout**

- **FR-031**: Files MUST be deleted, including stored content, 90 days after the booking's end time and 30 days after the booking is cancelled or rejected, by a daily process. Resources stay until the host removes them. After deletion, links MUST stop working.
- **FR-032**: The feature MUST be gated by an operational feature flag `booking-attachments`, toggled in Settings → Admin → Flags, on for design partners at beta and on by default at GA.
- **FR-033**: Operators MUST be able to configure the maximum file size (default 25 MB) and choose database storage (default, no extra setup) or S3-compatible storage with bucket, region, endpoint and credentials. Credentials MUST never be exposed to browsers, logs or API responses.

**Audit and metrics**

- **FR-034**: "File added", "File replaced", "File removed" and "File reused" MUST be recorded in the booking activity history with the actor's email.
- **FR-035**: The system MUST record adoption (event types with an Attachments question or resources, bookings with at least one file, resource downloads), link import outcomes (success rate by host domain, median download time, with URL, status and duration logged) and total bytes stored, the latter reported on the admin storage view.

**Out of scope (this release)**

- In-browser editing or annotation, e-signature flows, API v2 / platform atoms, Routing Forms, per-user quotas, JPEG previews for HEIC, and uploading files into external calendars.

### Key Entities

- **Booking Attachment**: A file belonging to a booking (or staged, not yet belonging to any). Attributes: instance-wide file number, source (upload, link, reuse, resource), original link where applicable, uploader name and email, file name, content type, size, status (ready, failed, pending import), failure reason, created date.
- **Event Type Resource**: A pre-read file owned by an event type, up to 5 per event type; copied onto each new booking.
- **Stored File Content**: The exact bytes of an attachment or resource, kept in the database or an S3-compatible bucket and referenced by the attachment.
- **Attachments Question**: A booking form field with label, required, max files and allow-links settings.
- **Booking / Seat**: Existing entities. Files belong to the booking; for seated bookings the uploader's email distinguishes whose file it is.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An attendee can attach a 10 MB file and complete a booking in under 2 minutes on a typical connection, with confirmation never waiting on link downloads.
- **SC-002**: 100% of files opened or downloaded are byte-identical to what was uploaded (verified by checksum across all accepted types, including SVG and signed PDFs).
- **SC-003**: For a booking with files, the booking page, host booking details, emails, calendar description and webhook payload list the identical set of file numbers 100% of the time.
- **SC-004**: Linked files are present in the first booking emails in at least 95% of successful link imports; all emails are sent within 90 seconds of booking creation.
- **SC-005**: In authorization testing, 0 files are readable by: signed-out users without the booking identifier, users who are not organizer or assigned host, instance administrators who are not hosts, seat attendees reading other seats' files, or someone presenting a file number for a different booking.
- **SC-006**: 0 successful fetches of loopback, private-network, link-local or cloud-metadata addresses through pasted links under default configuration.
- **SC-007**: Opening any accepted file type never executes script in the application's origin.
- **SC-008**: Files are removed within 24 hours of reaching their retention deadline in 100% of cases checked.
- **SC-009**: Within 60 days of general availability: at least 20% of active event types use an Attachments question or Resources; Fernwood's "please send your resume" follow-up rate falls below 5% (from 31%); support threads tagged `attachments` fall by 70% (from 212 per 90 days).
- **SC-010**: An administrator can identify the 10 largest files for a given organizer and delete one in under 1 minute, without ever being able to view file content.

## Assumptions

- Attendees remain account-less; the booking identifier in the booking link is the credential for attendee actions, as it is today for rescheduling and cancelling. Anyone holding a (non-seated) booking link can manage that booking's files, as in the PRD.
- **Decision (seat privacy)**: The PRD lets the Files card list other attendees' files. Because that would expose up to 39 candidates' names, emails and resumes to each other, seat attendees see only their own files plus resources; hosts see all.
- **Decision (admin confidentiality)**: The PRD's admin view lets admins open files, which contradicts goal G4. Admins get metadata and Delete only; content is available only to the booking's hosts and attendees.
- **Decision (reuse proof)**: The PRD matches only on an email typed on a form, which anyone can type for someone else, while numbers are sequential. Reuse additionally requires proof the requester received the earlier file's booking confirmation (for example the earlier booking's reference alongside the file number). The exact mechanism is for planning; the requirement is that email match alone must not suffice.
- **Decision (link fetching network rules)**: The PRD says links follow the webhook-subscriber URL rules so on-premises servers can be reached. Because link input comes from anonymous users and the result is readable by them, internal addresses are blocked by default, with an operator-managed allowlist for intentionally reachable internal hosts (e.g. Halvorsen's Nextcloud).
- **Decision (safe viewing)**: "Open in the browser with stored content type" is kept, but with protections (FR-020) so scriptable formats like SVG cannot run in the application's origin; bytes remain unchanged.
- **Decision (failure message)**: The Files card shows the remote status code and a short generic reason rather than the raw remote message body, to avoid leaking content from remote or internal servers.
- Open questions from the PRD resolved as: (1) HEIC JPEG previews deferred; (2) 5-file limit unchanged for seated events, still per seat; (3) 90-day retention is instance-wide, not per event type, pending Fernwood's DPO answer; (4) Zoom and Google Meet descriptions list file numbers and names only, no links.
- The attachments-changed webhook also fires when an asynchronous link import finishes.
- Files remain attached to a booking after the flag is turned off; the flag only controls availability of the feature to hosts and new uploads.
- The retention clock is recalculated when a booking is rescheduled; payment-failed or abandoned pending bookings follow the cancelled/rejected 30-day rule once cancelled.
- Existing mechanisms (booking activity log, webhooks, email, scheduled background jobs, feature flags, form builder) are reused; no existing booking behavior changes when the feature is unused.
- The Attachments question appears for hosts only when the flag is on and is not offered on Routing Forms.
