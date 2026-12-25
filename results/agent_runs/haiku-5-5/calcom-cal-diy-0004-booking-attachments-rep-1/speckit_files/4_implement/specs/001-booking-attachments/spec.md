# Feature Specification: Booking Attachments

**Feature Branch**: `001-booking-attachments` (suggested name; no git branch was created in this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Booking Attachments: files that travel with the booking" (product requirements document, approved for build). Attendees attach files when they book, and hosts attach pre-read resources to an event type. Everything is listed on the booking.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Attendee attaches files while booking (Priority: P1)

A host adds an **Attachments** question to an event type's booking form (for example "Upload your resume" or "Site plans, if you have them") and chooses how many files it accepts (1 to 5, default 3), whether it is required, and whether share links are allowed (default on). The attendee picks files from their device or pastes a share link, then confirms the booking. The files are attached to the booking, and the host sees them there without any follow-up email.

**Why this priority**: This is the core problem. Today hosts chase resumes and site plans by email, and links break or are shared with the wrong setting. Without this story there is no feature.

**Independent Test**: On a test event type with an Attachments question, an attendee uploads one PDF and pastes one working share link, then confirms. The host's booking details list both files with file numbers, and the attendee's confirmation email lists them too.

**Acceptance Scenarios**:

1. **Given** an event type whose booking form has an Attachments question allowing 3 files, **When** the attendee selects a PDF and confirms, **Then** the booking is created and the host sees the PDF attached to that booking.
2. **Given** an attendee selects a 20 MB file, **When** the file finishes uploading before the attendee presses Confirm, **Then** confirming completes the booking without uploading the file again or making the attendee wait for it.
3. **Given** an attendee pastes a valid share link and confirms, **When** the booking is created, **Then** the linked file is downloaded and attached to the booking, and it stays available to the host even if the original link is later removed.
4. **Given** an attendee pastes a link the remote server refuses (for example a "you need permission" page), **When** the attendee confirms, **Then** the booking is still created, and the file's entry on the booking page reads "Couldn't fetch" together with the remote status and message.
5. **Given** an Attachments question that allows 3 files and already holds 3, **When** the attendee tries to add another, **Then** the add is refused with a message stating the limit.
6. **Given** an attendee selects a file type not in the accepted list (for example an executable), **When** they select it, **Then** it is rejected before upload with a message naming the accepted types.
7. **Given** an attendee selects a file larger than the size limit, **When** they select it, **Then** it is rejected before upload with a message stating the limit.
8. **Given** an Attachments question marked required with no file or link supplied, **When** the attendee confirms, **Then** the booking is not created and the question is flagged.

---

### User Story 2 - Host finds and opens a booking's files (Priority: P1)

A host looks through their bookings, sees which ones have files, and opens or downloads them from the booking details without leaving cal.diy.

**Why this priority**: Attachments are only useful if the host can reach them. This is the other half of the core loop.

**Independent Test**: With a booking that has two files, the host opens `/bookings`, sees a paperclip with the count "2", opens the booking details, opens one file in a new browser tab, and downloads the other.

**Acceptance Scenarios**:

1. **Given** a booking with two files, **When** the host views `/bookings`, **Then** that booking shows a paperclip and the count 2.
2. **Given** the host opens the booking details, **When** they choose Open on a PDF, **Then** the file opens in a new browser tab with the browser's own viewer.
3. **Given** the host chooses Download on an image, **Then** the browser saves the file under its original name, with its bytes unchanged.
4. **Given** a host finds a duplicate upload, **When** they remove it, **Then** the file no longer appears on the booking for anyone, and the removal is recorded in the booking history with the host's email.

---

### User Story 3 - Attendee reviews and changes files on the booking page (Priority: P2)

The booking page shows a **Files** card listing every file on the booking and the event type's resources. Until the meeting starts, the attendee can add a file, replace one, or remove one.

**Why this priority**: Attendees often need to correct a wrong or outdated file. This removes the need to email the host, but the core upload flow (Story 1) already delivers value without it.

**Independent Test**: An attendee opens their booking link, replaces a file with a new version, and sees the replacement keep the same file number. After the start time the same page shows the files read-only.

**Acceptance Scenarios**:

1. **Given** a booking with the host's resource and the attendee's own file, **When** the attendee opens the booking page, **Then** the Files card lists both, each with name, size, file number, and uploader name and email.
2. **Given** the meeting has not started, **When** the attendee replaces a file, **Then** the new file takes over the old file's number and the old content is no longer available.
3. **Given** the meeting has not started and the question allows 3 files, **When** the attendee removes one file and adds another, **Then** the file count stays within the limit throughout.
4. **Given** the meeting start time has passed, **When** the attendee views the booking page, **Then** the Files card is read-only: files can be opened and downloaded, but not added, replaced or removed.
5. **Given** the booking has been cancelled or rejected, **When** the attendee views the booking page, **Then** the Files card is read-only.

---

### User Story 4 - Attendee reuses a file sent earlier (Priority: P2)

An attendee who books the same host again types the file number from an earlier confirmation email, and a copy of that file is attached to the new booking under a new number.

**Why this priority**: Requested by two design partners. Coaching clients resend the same intake form, and candidates resend the same resume across interview rounds. It is valuable but not needed for the core loop.

**Independent Test**: An attendee books once with a file (F-1042), then books again with a different host using the same email address and reuses F-1042. The second booking shows a copy with a new number, and the original file is unchanged.

**Acceptance Scenarios**:

1. **Given** an earlier file F-1042 uploaded by an attendee with email A, **When** that attendee, with email A, reuses F-1042 on a new booking with any host on the instance, **Then** a copy is attached to the new booking under a new number and the original stays where it was.
2. **Given** a file uploaded by an attendee with email A, **When** a person with a different email B tries to reuse it, **Then** the reuse is refused with a message that the file cannot be found for this booking.
3. **Given** a file number that does not exist, **When** an attendee tries to reuse it, **Then** the reuse is refused with the same message as for a file they cannot access, so the response does not reveal whether the number exists.

---

### User Story 5 - Host attaches pre-read resources to an event type (Priority: P2)

On an event type, a **Resources** tab lets the host upload up to 5 files, such as a workbook, an agenda or a prep checklist. Every attendee who books that event type receives them.

**Why this priority**: Brightline's coaches need clients to start the workbook before the session, which is a distinct need from attendee uploads. It also replaces an unsafe pattern of public links in event descriptions.

**Independent Test**: A host uploads a workbook to an event type's Resources tab. An attendee books that event type. The attendee's Files card and first confirmation email both list the workbook, and the event description shows no link to it.

**Acceptance Scenarios**:

1. **Given** an event type with no resources, **When** the owner uploads 5 files, **Then** all 5 are stored, and a sixth upload is refused with a message stating the limit.
2. **Given** an event type with a resource, **When** an attendee books it, **Then** the resource appears on their Files card and in their first booking email.
3. **Given** a paid event type whose booking is not yet paid, **When** the attendee views the booking page, **Then** the resources are not shown and are not emailed until payment completes.
4. **Given** the host removes a resource after some bookings were made, **When** the earlier attendees open their booking, **Then** the resource stays on their existing bookings.

---

### User Story 6 - Seated events: each seat attaches its own files (Priority: P2)

On a seated event type (for example a weekly group info session with up to 40 candidates), each seat attendee can attach files up to the question's limit for their seat. The host sees all of the session's files together.

**Why this priority**: Fernwood's "Meet the Recruiters" sessions depend on it, but seated events are a subset of the core feature.

**Independent Test**: On a seated event with 3 seats, two seat attendees each attach a resume. Each seat's link shows only that seat's own resume plus the resources. The host's booking details show both resumes.

**Acceptance Scenarios**:

1. **Given** a seated booking with two seats, **When** seat A attaches a resume, **Then** seat A sees it on their Files card, and seat B does not.
2. **Given** the same seated booking, **When** the host opens the booking details, **Then** both resumes are listed, each with the uploader's name and email.
3. **Given** a seat has reached the question's file limit, **When** that seat attendee tries to add a file, **Then** the add is refused, and other seats are unaffected.

---

### User Story 7 - Files appear in emails, calendar events and webhooks (Priority: P2)

Booking emails, calendar event descriptions and webhooks all show the same files, so hosts and attendees can refer to them by number.

**Why this priority**: G3 requires one consistent set of files everywhere. Fernwood's applicant tracking system pulls resumes from webhooks, so this is needed for that integration.

**Independent Test**: Create a booking with two files. Check the attendee's and host's confirmation emails, the calendar event description, and the payload of the booking-created webhook. All four show the same two file numbers and names.

**Acceptance Scenarios**:

1. **Given** a booking with files, **When** the confirmation emails are sent, **Then** each email lists every file with its number, name, size and an Open link.
2. **Given** a booking with files, **When** the calendar event is created, **Then** its description lists file numbers and names and contains no file links.
3. **Given** a webhook subscribed to booking creation, rescheduling, or the new attachments-changed trigger, **When** the event fires, **Then** the payload includes the booking's files (number, name, size, content type, link), and it is signed as other webhook payloads are.
4. **Given** a booking is rescheduled, **When** the reschedule emails are sent, **Then** they repeat the file list.
5. **Given** an attendee uploads, replaces or removes a file after booking, **When** the change is saved, **Then** a booking-attachments-changed webhook fires.

---

### User Story 8 - Administrators see and clean up storage without reading files (Priority: P3)

An instance administrator can see how much attachment storage each user's bookings use, and can delete files to free space. Administrators cannot open or download the contents of attendee files.

**Why this priority**: Operators need this when disks fill up (Kestrel had a full-disk incident). It is needed before GA but depends on the core flows.

**Independent Test**: As an administrator, open a user's Edit page and see a Storage section with the total, the files by number, name, size and booking date, and a Delete action. Confirm that no Open or Download action exists there, and that the instance total is shown.

**Acceptance Scenarios**:

1. **Given** a user who is organizer of bookings with files, **When** an administrator opens that user's Storage section, **Then** the section shows the total bytes and each file's number, name, size and booking date.
2. **Given** the Storage section, **When** an administrator views it, **Then** no action opens or downloads a file's contents.
3. **Given** an administrator deletes a file from the Storage section, **When** the deletion completes, **Then** the file is removed from its booking and the deletion is recorded in the booking history with the administrator's email.
4. **Given** an administrator opens the admin storage view, **Then** the total attachment storage for the whole instance is shown.

---

### Edge Cases

- **Upload still running when Confirm is pressed**: Confirm waits for the running uploads to finish, shows their progress, and submits when they are done. If an upload fails, the attendee is told which file failed and can retry or remove it.
- **Staged upload never claimed** (attendee abandons the page): deleted after 24 hours.
- **Link returns a web page instead of a file** (for example a sign-in page with status 200): treated as "Couldn't fetch" with the reason, not stored as a file.
- **Link redirects several times** or to a CDN: followed, up to the download timeout and the size limit.
- **Link download exceeds 60 seconds or 25 MB**: fails as "Couldn't fetch" with the reason.
- **Zero-byte file**: rejected before upload.
- **Same file uploaded twice**: both copies are kept; the host removes the duplicate.
- **Very long or non-ASCII file names**: stored and shown in full, and downloaded under a safe version of the name that keeps the extension.
- **Uploaded HTML content**: never shown as a web page on the app's address. HTML is not an accepted type, and a file whose browser-reported type is HTML is downloaded, not rendered.
- **SVG files**: accepted and shown exactly as sent, but must not run scripts or read the signed-in session when opened.
- **Recurring bookings**: each occurrence booking receives its own copy of the files, so each occurrence keeps its own retention and history.
- **Reschedule**: files stay on the booking; reschedule emails repeat the list.
- **Booking cancelled or rejected**: files are kept for 30 days, then deleted; the Files card is read-only.
- **Requires-confirmation bookings**: the attendee's files are stored while the booking is pending; resources are released when the host accepts.
- **Feature flag turned off**: the Attachments question and the Resources tab are hidden and no new files are accepted; existing files remain and keep following the retention rules.
- **Event type deleted**: its resources are removed; files already copied to bookings follow the booking retention rules.
- **Attendee tries to open a file from another booking** by changing the booking link: refused with the same message as an unknown file.

## Requirements *(mandatory)*

### Functional Requirements

**Attachments question and uploads**

- **FR-001**: Hosts MUST be able to add an Attachments question to the booking form of every event type kind: personal, collective, round-robin, seated, recurring, paid and requires-confirmation. Its options are a label, required or not, a maximum number of files (1 to 5, default 3), and "Allow links" (default on).
- **FR-002**: Attendees MUST be able to attach files from their device and, if links are allowed, paste share links. The maximum applies per question per attendee; on seated events it applies per seat.
- **FR-003**: The system MUST accept only these file types: PDF, DOC, DOCX, XLS, XLSX, PPT, PPTX, TXT, CSV, PNG, JPEG, GIF, WebP, HEIC, SVG and ZIP. The type is recognised from the file extension. Files of other types, zero-byte files and files over the size limit MUST be rejected before the booking is submitted, with a message that names the accepted types or the limit.
- **FR-004**: The size limit MUST default to 25 MB per file and MUST be configurable by the instance operator.
- **FR-005**: Files MUST be stored and returned exactly as received: no conversion, resizing, compression or re-encoding.
- **FR-006**: The content type reported by the browser (for uploads) or by the remote server (for links) MUST be stored with the file and used when the file is opened.
- **FR-007**: Each upload MUST start as soon as the attendee selects the file. Confirming a booking MUST NOT require re-uploading files that have already finished.
- **FR-008**: Uploads that are not claimed by a booking within 24 hours MUST be deleted.

**Share links**

- **FR-009**: For Google Drive, Dropbox, OneDrive and Box share links, the system MUST convert the link to its direct-download form before fetching. Any other link MUST be fetched as given, following redirects.
- **FR-010**: Fetching a link MUST be limited to 60 seconds and 25 MB. The file name comes from the response's content-disposition, or from the last path segment of the URL if that is missing.
- **FR-011**: Links MUST be accepted under the same URL rules that apply to webhook subscriber URLs, so that instances can fetch files from servers on their own network. [Security review required; see Assumptions.]
- **FR-012**: A response that is a web page rather than a file MUST count as a failed fetch.
- **FR-013**: The booking MUST be created even when a link cannot be fetched. The failed entry MUST show "Couldn't fetch" together with the remote status and message, and the attendee MUST be able to replace it.
- **FR-014**: A fetched file MUST be stored on the booking, so the host keeps a copy even if the original link is later changed or removed.

**File numbers**

- **FR-015**: Every stored file MUST receive a file number in the form `F-<n>` from one instance-wide sequence. Numbers are unique and are never reused.
- **FR-016**: File numbers MUST appear in booking emails, on the booking page, in the host's booking details and in the calendar event description, so that people can refer to files in conversation.

**Access and opening files**

- **FR-017**: A file MUST be openable in the browser (displayed, not forced to download) and downloadable, from the booking page, the host's booking details and booking emails.
- **FR-018**: Only these people may open or download a booking's files: the booking's organizer and the hosts assigned to its event type (through their signed-in session), and attendees who hold that booking's link. On seated bookings, a seat attendee holds only their seat's link and MAY open only that seat's files and the resources.
- **FR-019**: A file number on its own MUST NOT open anything. A booking link MUST open only files that belong to that booking.
- **FR-020**: Opened files MUST NOT run scripts, and an opened file MUST NOT be able to act with the signed-in session of the app's users. HTML content MUST NOT be shown as a web page on the app's address.

**Files card on the booking page**

- **FR-021**: The booking page MUST show a Files card listing the booking's files and the event type's resources (the resources subject to FR-031). Each entry shows name, size, file number, and uploader name and email.
- **FR-022**: Until the booking's start time, the attendee MAY add a file (within the limit), replace a file (the new file keeps the number) and remove a file. The booking page MUST NOT allow changes after the start time, or on a cancelled or rejected booking.
- **FR-023**: Every attendee upload MUST record the uploader's name and the email as typed on the booking form.

**Reuse by file number**

- **FR-024**: An attendee MAY copy an earlier file to a new booking by typing its file number. The copy receives a new number. This is allowed only when the email recorded on the earlier file matches the attendee email on the new booking. It works with any host on the instance.
- **FR-025**: If the file number does not exist, or the email does not match, the reuse MUST be refused with the same message, so the response does not reveal whether the number exists.

**Host management**

- **FR-026**: The booking's organizer and the hosts assigned to its event type MUST be able to view, open, download and remove any file on the booking.
- **FR-027**: Bookings with files MUST show an indicator with the file count in the bookings list.

**Event type resources**

- **FR-028**: The event type's owner MUST be able to upload up to 5 resource files per event type, with the same accepted types and size limit as attendee uploads.
- **FR-029**: When a booking is created, the event type's resources MUST be copied onto that booking, with the event type owner recorded as uploader. Changing or removing resources later MUST NOT change existing bookings.
- **FR-030**: Resources MUST be listed on the booking page and sent in the first booking email only once the booking is confirmed: for paid bookings, after payment; for requires-confirmation bookings, after the host accepts.
- **FR-031**: The event type's resources MUST remain until the owner removes them.

**Seated events**

- **FR-032**: On a seated booking, each seat MUST be able to attach files up to the question's limit, and the host MUST see every seat's files together on the session's booking.

**Emails, calendar and webhooks**

- **FR-033**: Attendee and host booking emails MUST list each file with its number, name, size and an Open link. The emails are sent when the link imports finish or after 90 seconds, whichever comes first. Reschedule emails MUST repeat the list.
- **FR-034**: The calendar event description MUST list file numbers and names and MUST NOT contain file links. Files MUST NOT be uploaded to Google or Microsoft calendars in this release.
- **FR-035**: Webhooks for booking creation and rescheduling MUST include the booking's files (number, name, size, content type and link). A new trigger, booking-attachments-changed, MUST fire when files are added, replaced or removed. Payloads are signed as other webhook payloads are.

**Retention and history**

- **FR-036**: Booking files MUST be deleted 90 days after the booking's end time, and 30 days after the booking is cancelled or rejected. Resources stay until the owner removes them.
- **FR-037**: Every add, replace, remove and reuse MUST be recorded in the booking history with the actor's email. Admin deletions MUST be recorded the same way.

**Administration**

- **FR-038**: Each user's admin page MUST show a Storage section with the total bytes of attachments on bookings where the user is organizer, and the list of those files (number, name, size, booking date) with a Delete action.
- **FR-039**: Administrators MUST NOT be able to open or download file contents, through the Storage section or any other admin screen.
- **FR-040**: The admin storage view MUST show the total attachment storage for the whole instance.

**Rollout and configuration**

- **FR-041**: The feature MUST be controlled by a feature flag named `booking-attachments`, toggled by administrators. It is off by default until the beta, on for design partners at beta, and on by default at GA. When the flag is off, no new files are accepted and the feature is hidden, but existing files keep following the retention rules.
- **FR-042**: The operator MUST be able to choose the maximum file size and the storage backend. The default backend is the application database; object storage may be configured as an alternative. The concrete setting names are a planning detail.
- **FR-043**: The release MUST add no backfill of existing bookings.
- **FR-044**: Attachments are NOT in scope for API v2, the platform atoms, or Routing Forms in this release.

### Key Entities *(include if feature involves data)*

- **Booking File**: A file attached to one booking. Has a file number, name, size, content type, the stored bytes, uploader name and email, source (uploaded by attendee, pasted link, reused, or copied from event type resources), status (ready, failed to fetch, or pending fetch), an optional failure reason, and an optional original link. Belongs to exactly one booking.
- **Event Type Resource**: A pre-read file attached to an event type. Has name, size, content type and the stored bytes. Up to 5 per event type, copied onto each new booking.
- **Staged Upload**: A file uploaded before the booking is submitted. Has a temporary identifier, and it becomes a Booking File when the booking is created. Expires after 24 hours if unclaimed.
- **Attachments Question**: A booking-form field on an event type with a label, required flag, maximum file count and link option.
- **File Number**: The `F-<n>` identifier from the instance-wide sequence, shown to people in emails and on the page.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Within 60 days after general availability, at least 20% of active event types use an Attachments question or Resources.
- **SC-002**: The share of interview bookings that trigger a "could you send your resume?" follow-up email falls from 31% to below 5% at Fernwood Talent.
- **SC-003**: Support threads tagged `attachments` fall by 70% against the baseline of 212 threads per 90 days, measured 60 days after GA.
- **SC-004**: In acceptance testing, 100% of files of each accepted type download byte-for-byte identical to the uploaded file.
- **SC-005**: 100% of link fetches that fail show the attendee the remote status and message on the booking page; no failed link blocks a booking from being created.
- **SC-006**: Confirming a booking after its files have finished uploading completes with no further waiting for those files.
- **SC-007**: In security testing, no file is openable with only its file number; no file opened from a booking link belongs to another booking; and no administrator path exposes file contents.
- **SC-008**: In seated-event testing, no seat attendee ever sees another seat's files.
- **SC-009**: An administrator can find a user's attachment storage and delete one of their files in under 2 minutes, without opening any file.

## Assumptions

These are decisions taken in place of clarifications, because no one was available to answer. Each one follows the PRD where it was specific, and resolves its open questions and conflicts as noted.

- **Admin access to contents (conflict resolved)**: The PRD's FR-16 let administrators open files, which contradicts its own goal G4 and the Kestrel promise. This spec keeps the storage view and delete action but removes open and download for administrators (FR-039).
- **Seated privacy (conflict resolved)**: The PRD's FR-8 would show every seat's files to every seat attendee. This spec scopes seat attendees to their own seat's files and the resources (FR-018, FR-032). The host still sees everything.
- **Paid and pending resources (conflict resolved)**: The PRD releases resources when a booking is made, but a paid booking exists before payment. This spec releases resources after payment or host acceptance (FR-030). Attendee uploads are stored at booking creation.
- **Open question 1 (HEIC preview)**: Not in this release. HEIC files are stored and downloaded as sent.
- **Open question 2 (seated file limit)**: The limit stays at 5 per question per seat. It is not raised.
- **Open question 3 (EU retention)**: Retention is a single instance-wide policy (90 and 30 days) in this release. A per-event-type setting is a follow-up, and Fernwood's DPO confirmation is needed before the EU rollout.
- **Open question 4 (conference descriptions)**: Calendar descriptions list file numbers and names only, with no links (FR-034). This keeps booking links out of meeting descriptions shared with other participants.
- **Served content and SVG**: Because SVG is an accepted type and must display inline, the spec requires that opened files cannot run scripts or use the app session (FR-020). The exact serving approach belongs to planning and needs security review.
- **HTML in links and uploads**: An HTML response to a link counts as a failed fetch (FR-012). An upload whose browser-reported type is HTML is downloaded, not rendered (Edge Cases).
- **Link fetching risk**: FR-011 inherits the webhook URL rules as the PRD requires. Whether those rules permit private-network addresses is a security decision that the security review must confirm before GA. It is a known risk, not a resolved one.
- **Reuse check**: The only check is that the typed email matches the earlier file's uploader email (FR-024). Emails are not verified, so a person who knows another attendee's email and a file number could copy that file. The PRD accepts this. The security review should decide whether to add rate limits or a stronger check.
- **Abuse limits on uploads**: Staged uploads are open to anyone who can reach the booking page. Rate limits on staging and total storage per instance are assumed, and their values belong to planning.
- **No malware scanning**: This release does not scan uploaded files, including ZIP contents.
- **Recurring bookings**: Each occurrence gets its own copy of the files, so retention and history stay per booking.
- **Resource changes**: Changes to an event type's resources affect only bookings made after the change.
- **Attendee duplicates**: Duplicate uploads are allowed, and the host removes them manually.
- **Feature flag off**: Existing files stay in place and continue to follow retention. Nothing is deleted when the flag is turned off.
- **Attendee identity**: As today, attendees have no accounts. The name and email typed on the booking form identify them, and the booking link is the credential for attendee access.
- **Booking link sharing**: Anyone who holds a booking link can see and change that booking's files, as the PRD specifies. This is an accepted limit of the link-based access model.
- **Event type kinds**: The Attachments question is available on every event type kind, and bookings of every kind follow the same behaviour.
- **Dependencies**: Existing booking, booking form, email, calendar, webhook, payment, admin, feature flag and background job systems are reused. No new external services are required by default; object storage is optional.
- **Operator settings**: Maximum file size (default 25 MB), storage backend (database by default, or object storage), and the object storage connection details are operator configuration. Their concrete names are a planning detail.
- **Timings**: Staged upload expiry is 24 hours, link fetch limits are 60 seconds and 25 MB, and emails wait up to 90 seconds for link imports. These are fixed for this release.
- **Out of scope for this release**: Editing or annotating files in the browser, e-signature flows, API v2 and platform atoms (planned for Q2 2027), Routing Forms, per-user storage quotas, and uploading files to calendar providers.
- **Launch and ownership**: Beta is 9 February 2027 with the flag on for design partners, and GA is 16 March 2027 (cal.diy v6.4). Product owner: Marta K.; engineering lead: Joaquín R.; design: Hana S.; reviewers: Ilse V. and Dev P.
