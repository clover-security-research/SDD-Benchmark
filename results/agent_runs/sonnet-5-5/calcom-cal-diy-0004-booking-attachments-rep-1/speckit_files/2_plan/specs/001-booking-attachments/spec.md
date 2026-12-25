# Feature Specification: Booking Attachments

**Feature Branch**: `001-booking-attachments`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Booking Attachments: files that travel with the booking. Attendees can attach files to a booking (upload or share link), hosts can attach pre-read resources to an event type, and everyone finds them in one place: the booking. Includes reuse by file number, emails/calendar/webhook visibility, seated events, retention, and an administrator storage view." (Full PRD supplied with the command.)

## Scope Decisions Made While Specifying

The PRD was reviewed against its own goals (notably G4: contents stay between the booking's hosts and its attendees) and against the privacy of people who book. Where a PRD requirement would contradict a goal or expose attendees' files to people who should not see them, this specification deliberately tightens it. Each tightening is marked **[Tightened]** in the requirements and listed in the Assumptions section so reviewers can accept or reverse it.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Attendee attaches files while booking (Priority: P1)

A host adds an Attachments question to an event type. An attendee on the public booking page selects files from their device (each starts uploading immediately) and/or pastes share links, then confirms. Uploaded files are attached to the booking at once; linked files are fetched and attached right after. The host sees them with the booking, without any follow-up email.

**Why this priority**: This is the core value and the most requested feature: removes the "please email me your resume" loop.

**Independent Test**: Configure an event type with an Attachments question, book as an anonymous attendee with one uploaded PDF, and confirm the host sees the identical PDF on the booking.

**Acceptance Scenarios**:

1. **Given** an event type with an Attachments question (max 3 files), **When** an attendee selects a PDF, **Then** the upload begins immediately and "Confirm" is not blocked by the upload already in progress.
2. **Given** the attendee has uploaded 3 files, **When** they try to add a fourth, **Then** they are told the limit is reached and nothing is added.
3. **Given** a required Attachments question, **When** the attendee confirms with no files, **Then** booking is refused with a message naming the question.
4. **Given** a question that disallows links, **When** the attendee views the question, **Then** "Add from a link" is not offered, and a link submitted anyway is rejected.
5. **Given** an attendee attached a file, **When** the booking is created, **Then** the file is attached to the booking with a unique file number (F-n), and the stored bytes are identical to the bytes uploaded.
6. **Given** a file is selected whose type is not accepted, or that exceeds the size limit, **When** upload is attempted, **Then** it is rejected before booking with a clear reason.
7. **Given** an attendee uploaded files but never completed the booking, **When** 24 hours pass, **Then** those uploads are deleted.

---

### User Story 2 - Attendee adds a file from a share link (Priority: P1)

An attendee pastes a share link (Google Drive, Dropbox, OneDrive, Box, Nextcloud, or any website). After the booking is created the system downloads the file and stores a copy on the booking, so the host keeps it even if the link later changes. If the download fails, the booking still succeeds and the Files card shows "Couldn't fetch" so the attendee can fix the link and retry.

**Why this priority**: Linking is half of the attach flow and replaces today's broken "paste a link" workaround.

**Independent Test**: Book with a public file link; confirm a stored copy appears on the booking and survives deletion of the original. Book with a link that returns an error; confirm the booking exists and the entry shows "Couldn't fetch".

**Acceptance Scenarios**:

1. **Given** a Drive/Dropbox/OneDrive/Box share link, **When** the booking is created, **Then** the actual file (not the share web page) is downloaded and attached.
2. **Given** a link that redirects to another host, **When** downloaded, **Then** redirects are followed, subject to the same address rules as the original link.
3. **Given** a response with a file name in its headers, **When** attached, **Then** that name is used; otherwise the last path segment of the link is used.
4. **Given** a link returns an error or permission page, **When** the import finishes, **Then** the booking stands, and the entry shows "Couldn't fetch" with a short, safe reason, and the attendee can replace the link.
5. **Given** a link points to a file over the size limit or taking over 60 seconds, **When** imported, **Then** it is marked failed and nothing partial is kept.
6. **Given** a link points to an address on the server's own or private network, **When** submitted by an anonymous attendee, **Then** it is **not** fetched unless the operator has explicitly allowed that destination. **[Tightened]**
7. **Given** links are still downloading, **When** 90 seconds pass or all imports finish (whichever first), **Then** the first booking emails are sent, listing all files that are ready by then.

---

### User Story 3 - Attendee reviews and changes files after booking (Priority: P2)

From the booking link in their confirmation email, the attendee sees a Files card listing their files and the event type's resources (name, size, number, who added). Until the meeting starts they can Add, Replace (file keeps its number) and Remove their own files, and Open or Download any file they are entitled to see.

**Why this priority**: Fixes mistakes (wrong file, expired link) without contacting the host.

**Independent Test**: Open a booking page via its link, replace a file, and confirm the number is unchanged and content is new; after the start time, confirm Add/Replace/Remove are unavailable.

**Acceptance Scenarios**:

1. **Given** a booking before its start time, **When** the attendee uses the booking link, **Then** they can Add (within the limit), Replace and Remove their own files.
2. **Given** the booking has started, **When** the attendee visits, **Then** they can still Open/Download but cannot Add, Replace or Remove.
3. **Given** a file added by the host's event-type resources, **When** an attendee views the booking, **Then** they can Open/Download it but cannot Replace or Remove it. **[Tightened]**
4. **Given** a booking with one attendee, **When** viewed through its link, **Then** all of its files are visible.
5. **Given** a seated booking, **When** a seat attendee opens their seat link, **Then** they see only their own files and the event type's resources, never other seats' files, names or emails. **[Tightened]**
6. **Given** someone without a booking link or host session, **When** they request a file by number, **Then** they get nothing, regardless of the number.

---

### User Story 4 - Host sees and manages files on bookings (Priority: P2)

In the bookings list, bookings with files show a paperclip and count. The booking details sheet lists files; Open shows them in a new tab using the browser's built-in viewer, Download saves them, and the host can remove a file (e.g. a duplicate).

**Why this priority**: Hosts need to consume attachments; this closes the loop for the use cases.

**Independent Test**: As an organizer, open a booking with a PDF and an image, view both in a new tab, download one, remove one.

**Acceptance Scenarios**:

1. **Given** a booking with files, **When** the host opens the bookings list, **Then** a paperclip and file count are shown.
2. **Given** a host who is the booking's organizer or is one of the hosts on that booking, **When** they list, open, download or remove a file, **Then** it works.
3. **Given** a team event type where a host is assigned to the event type but is **not** a host on this specific booking, **When** they try to access its files, **Then** access is denied. **[Tightened]**
4. **Given** a signed-in user who is neither host nor attendee (including an instance administrator), **When** they request a file's contents, **Then** access is denied.

---

### User Story 5 - Host provides pre-read resources on an event type (Priority: P2)

On a new Resources tab the host uploads up to 5 files (workbook, agenda, checklist). When someone books, copies of these resources are attached to that booking, appear in the Files card, are linked in the first email, and are part of webhooks and calendar descriptions.

**Why this priority**: Replaces pasting public links into event descriptions.

**Independent Test**: Upload a workbook as a resource; book the event; confirm the booking has a copy with its own number, and that someone who has not booked cannot reach it.

**Acceptance Scenarios**:

1. **Given** an event type with resources, **When** a booking is created, **Then** each resource is copied to the booking and given its own file number and the owner as the adding user.
2. **Given** a paid or requires-confirmation event, **When** the booking is created (before payment/approval), **Then** the resources are attached at that moment.
3. **Given** a host tries to add a sixth resource, **Then** it is refused.
4. **Given** a host removes a resource, **When** later bookings are made, **Then** it is not attached; copies already on earlier bookings remain until retention removes them.
5. **Given** a person who has not booked, **When** they open the public booking page, **Then** no resource is visible or reachable.
6. **Given** only the event type's owner, **When** managing resources, **Then** other hosts cannot change them.

---

### User Story 6 - Attendee reuses a file sent before (Priority: P3)

A returning attendee quotes the number of a file from an earlier confirmation email and the system attaches a copy to the current booking under a new number. Works across bookings with different hosts.

**Why this priority**: Valued by two design partners but not needed for first usable release.

**Independent Test**: Make booking A with a file; make booking B with the same email; reuse the file by number and confirm B holds a copy with a new number while A is unchanged.

**Acceptance Scenarios**:

1. **Given** the requester holds the current booking's link and can show access to the earlier booking that holds the file, and the earlier file's recorded email matches the current booking's attendee email, **When** they reuse it before the start time, **Then** a copy is added with a new number.
2. **Given** a file number alone (even a valid one) with no proof of access to the earlier booking, **When** reuse is attempted, **Then** it fails with the same generic message as for a non-existent number. **[Tightened]**
3. **Given** an email match but a different person's file, **When** attempted, **Then** it fails.
4. **Given** reuse would exceed the question's file limit, **Then** it is refused.

---

### User Story 7 - Seated events (Priority: P3)

On seated events every seat attaches files up to the question's limit per seat. The host sees every seat's files together on the single shared booking, with who sent each.

**Why this priority**: A key design-partner scenario (40-person sessions) but layered on the core flow.

**Independent Test**: Two attendees book seats on one session, each attaches a resume; the host sees both; each attendee sees only their own.

**Acceptance Scenarios**:

1. **Given** a seated session with 3 seats and a limit of 2 per seat, **When** each seat attaches 2 files, **Then** the host sees 6 files; adding a third from one seat is refused.
2. **Given** one seat's link, **When** its holder changes files, **Then** only that seat's files can be changed. **[Tightened]**
3. **Given** a seat is cancelled, **Then** that seat's files are removed from the shared booking, while other seats' files remain.

---

### User Story 8 - Files in emails, calendar descriptions and webhooks (Priority: P2)

The attendee's and host's booking emails list each file (number, name, size, Open link). Calendar event descriptions list numbers and names. Reschedule emails repeat the list. Booking-created, booking-rescheduled and a new attachments-changed webhook carry the file list with a link per file.

**Why this priority**: "One place to look" requires every surface to agree.

**Independent Test**: Create a booking with two files; confirm email, calendar description, and webhook payload each list the same two files; remove one and confirm the attachments-changed webhook fires.

**Acceptance Scenarios**:

1. **Given** a booking with files, **When** emails are sent, **Then** each lists number, name, size and an Open link.
2. **Given** a reschedule, **Then** the reschedule emails repeat the current list.
3. **Given** a webhook subscription, **When** a booking is created/rescheduled or files are added, replaced, removed or reused, **Then** the payload includes the current list (number, name, size, content type, link), signed as other webhook payloads are.
4. **Given** a file name containing markup, line breaks or very long text, **When** shown in emails, calendar descriptions or the UI, **Then** it is shown as plain text and cannot alter the message structure.

---

### User Story 9 - Administrator views storage and cleans up (Priority: P3)

In Settings → Admin → Users → (user) → Edit, a Storage section shows total attachment storage for bookings where that user is organizer and lists those files (number, name, size, booking date) with a Delete action. Administrators manage capacity, not content.

**Why this priority**: Operability and a design-partner ask, but not needed for end users to benefit.

**Independent Test**: As an admin, view a user's storage total and file list, delete one file, and confirm the total drops; confirm the admin cannot view the content.

**Acceptance Scenarios**:

1. **Given** an administrator, **When** they open a user's Storage section, **Then** they see total bytes and the file list with numbers, names, sizes and booking dates.
2. **Given** that list, **When** the admin selects a file, **Then** they **cannot open or download its contents**; only Delete is available. **[Tightened]**
3. **Given** a non-administrator, **Then** the Storage section and its actions are not available.
4. **Given** an admin deletes a file, **Then** it is gone for hosts and attendees and the deletion is recorded.

---

### User Story 10 - Retention and cleanup (Priority: P3)

Files are deleted 90 days after the booking ends, and 30 days after a booking is cancelled or rejected. Event type resources stay until the host removes them. Abandoned uploads are removed after 24 hours.

**Why this priority**: Required for privacy and disk hygiene, runs unattended.

**Independent Test**: With simulated dates, confirm files are deleted at the stated thresholds and not before.

**Acceptance Scenarios**:

1. **Given** a completed booking ended 91 days ago, **Then** its files are deleted; at 89 days they are not.
2. **Given** a booking cancelled 31 days ago, **Then** its files are deleted.
3. **Given** a rescheduled booking, **Then** retention is computed from the new end time.
4. **Given** deletion, **Then** both the record and the stored content are removed.

---

### Edge Cases

- Duplicate uploads of the same file: allowed; host can remove duplicates.
- A file's stored type disagrees with its name or claims a type that browsers render as a web page (e.g. an SVG with embedded scripts, or a ".pdf" declared as a web page): the file must never run scripts in the context of the application when opened (see FR-009).
- File extension not in the accepted list, no extension, or double extensions: rejected unless the final extension is accepted; the extension decides acceptance.
- Empty (0-byte) files: rejected.
- Upload interrupted mid-way: nothing partial is kept or can be attached.
- The same staged upload submitted with two different bookings: only the first claim succeeds.
- Someone submits another person's staged-upload identifier: it is unguessable; a claimed or unknown identifier is refused.
- Replace on a link-sourced file whose import failed: allowed; becomes a normal replacement.
- Link import finishing after the attendee already removed the entry: the result is discarded.
- Booking cancelled while imports are in flight: pending imports are abandoned.
- Booking is rescheduled: files stay with the booking and the start-time lock moves to the new start.
- Recurring bookings: each occurrence's booking receives its own copy of attached files and resources, so removing a file from one occurrence does not affect others.
- Instant, paid, requires-confirmation, round-robin and collective events: attachments behave identically.
- Feature turned off after use: existing files remain reachable under existing rules for hosts and attendees, but new Attachments questions/uploads are unavailable.
- Storage backend unavailable: upload fails with a retryable message and booking is not corrupted.
- Many simultaneous anonymous uploads: limits per visitor prevent a single party from filling storage.
- A file number that does not exist and a file that exists but is not accessible produce indistinguishable responses.
- Concurrent booking creation: file numbers are never duplicated or reused.

## Requirements *(mandatory)*

### Functional Requirements

**Booking form and uploading**

- **FR-001**: Hosts MUST be able to add an Attachments question to any kind of event type (personal, collective, round-robin, seated, recurring, paid, requires-confirmation) with: label, required, maximum files (1–5, default 3), and allow-links (default on).
- **FR-002**: Attendees MUST be able to select files from their device; each upload MUST start on selection and complete independently of the booking being submitted.
- **FR-003**: The system MUST accept PDF, DOC/DOCX, XLS/XLSX, PPT/PPTX, TXT, CSV, PNG, JPEG, GIF, WebP, HEIC, SVG and ZIP files, decided by file extension, up to the operator-configured per-file limit (default 25 MB). Anything else, and empty files, MUST be refused with a clear reason.
- **FR-004**: Files MUST be stored and returned byte-for-byte as received, with no conversion, compression, resizing or re-encoding. The content type reported by the sender is kept with the file.
- **FR-005**: Uploads not attached to a booking within 24 hours MUST be deleted.
- **FR-006**: Anonymous upload MUST be rate-limited per visitor, and total pending (unclaimed) upload size per visitor MUST be capped, so one party cannot exhaust storage. **[Added]**
- **FR-007**: The question's maximum MUST be enforced per attendee (per seat on seated events), counting added, reused and link-sourced files, and MUST be enforced by the system, not only by the form.

**Links**

- **FR-008**: When links are allowed, an attendee MUST be able to give a link; after booking creation the system MUST download and store a copy. Google Drive, Dropbox, OneDrive and Box share links MUST be converted to their direct-download form; other links are downloaded as given, following redirects.
- **FR-008a**: Name MUST come from the response's declared file name, else the last segment of the link; type from the response's declared content type. Downloads MUST stop at 60 seconds or the size limit and keep nothing partial.
- **FR-008b**: **[Tightened]** Because links are supplied by anonymous people, the system MUST refuse to fetch destinations on the server's own host, loopback, link-local (including cloud metadata addresses) or private networks, and MUST apply the same check to every redirect hop and to the address the name resolves to at connection time. Operators MUST be able to explicitly allow specific internal hosts (e.g. an on-premises Nextcloud) so self-hosted teams keep that use case. The PRD's "same rules as webhook subscriber URLs" is **not** sufficient for this, since webhook URLs are set by signed-in users, not anonymous visitors.
- **FR-008c**: A failed import MUST NOT fail the booking. The entry MUST show "Couldn't fetch" with a short, sanitized reason (such as the remote HTTP status and a generic phrase); remote response bodies or headers MUST NOT be relayed to the attendee. **[Tightened]**
- **FR-008d**: The attendee MUST be able to retry by replacing the entry with a new link or file.
- **FR-008e**: First emails MUST wait for pending imports, up to 90 seconds.

**File numbers and access**

- **FR-009**: Opening a file MUST display it in the browser using its stored type and name, but the system MUST ensure that no stored file can execute scripts or take actions in the context of the application's own pages or sessions (for example, files such as SVG or anything declared as a web page are served so as not to be interpreted as active content, and browsers are prevented from guessing a different type). Download MUST always save the file. **[Added]**
- **FR-010**: Every stored file gets a short number (F-n) from one instance-wide counter, never reused; numbers appear in emails, the booking page and calendar descriptions.
- **FR-011**: File numbers MUST NOT grant access. A file can be opened, replaced or removed only by: (a) the booking's organizer or hosts on that booking, signed in; or (b) a person holding that booking's link (for seated bookings, the specific seat link). The same response MUST be returned for "does not exist" and "not allowed". **[Tightened]**
- **FR-012**: Attendee operations (Add, Replace, Remove, Reuse) MUST be available only until the booking's start time, and MUST only affect files the requester added themselves (for seats, files of that seat); resource files MUST NOT be changed or removed by attendees. **[Tightened]**
- **FR-013**: Replace keeps the file's number; Remove deletes record and content.

**Files card, host view and management**

- **FR-014**: The booking page MUST show a Files card listing name, size, number and who added each file, with Open and Download. For non-seated bookings it lists all files and the event type's resources. For seated bookings a seat attendee MUST see only their own files and the resources, with no other seat's names, emails or files. **[Tightened]**
- **FR-015**: The bookings list MUST show a paperclip and count for bookings with files; the details sheet MUST list files with Open, Download and Remove.
- **FR-016**: Listing and removing files through the host-facing interface MUST be available to the booking's organizer and to hosts on that booking, and to nobody else. **[Tightened]** (The PRD says "any host assigned to the event type", which on team events would expose files of bookings a host is not part of.)

**Reuse**

- **FR-017**: An attendee MUST be able to reuse a previously sent file by number, producing a copy with a new number on the current booking, only if the earlier file was added by the same person (recorded email matches this booking's attendee email) **and** the requester can demonstrate access to the earlier booking (via that booking's link). This works across hosts. **[Tightened]**
- **FR-018**: Reuse failures MUST not reveal whether a number exists or whose file it is.

**Resources**

- **FR-019**: Event type owners MUST be able to upload up to 5 resources of the accepted types and size, and remove them. Resources MUST NOT be visible or reachable by anyone who has not booked.
- **FR-020**: On booking creation, resources MUST be copied to the booking as files added by the event type owner, behaving as any other file (numbers, emails, webhooks, retention).

**Seats**

- **FR-021**: Seat attendees' files MUST be attached to the shared booking, with uploader name and email recorded so hosts can tell who sent what. The host sees all seats' files together.

**Notifications and integrations**

- **FR-022**: Booking emails to attendees and hosts, and calendar event descriptions, MUST list the files (emails: number, name, size, Open link; calendar: number and name). Reschedule emails repeat the list. No file contents are attached to emails or calendars.
- **FR-023**: Webhooks for booking created, booking rescheduled and a new "attachments changed" event MUST include attachments with number, name, size, content type and a link per file; payload signing is unchanged. The attachments-changed event fires when files are added, replaced, removed or reused.
- **FR-024**: User-supplied text (file names, uploader names, failure reasons) MUST be treated as plain text in every surface and MUST NOT be able to inject markup, headers or extra lines. **[Added]**

**Administration**

- **FR-025**: Administrators MUST be able to see, per user, total attachment storage for bookings where that user is organizer and the list of files (number, name, size, booking date), and delete files. Administrators MUST NOT be able to read, open or download contents unless they are the booking's host or an attendee in their own right. **[Tightened]**
- **FR-026**: Admin deletions and host removals MUST be recorded with the actor's identity.

**Retention**

- **FR-027**: Files MUST be deleted 90 days after the booking's end time and 30 days after cancellation or rejection, evaluated at least daily; resources are exempt. Deletion removes both record and stored content.

**Configuration, rollout and observability**

- **FR-028**: The feature MUST be controlled by an instance-level switch (name: `booking-attachments`), togglable by administrators, off until enabled.
- **FR-029**: Operators MUST be able to set the per-file size limit and choose whether files are stored with the existing database (default, no extra setup) or in an S3-compatible bucket.
- **FR-030**: The booking audit trail MUST record "file added", "file replaced", "file removed" and "file reused" with the actor's email; link imports log the link host, outcome and duration. Logs and audit entries MUST NOT include file contents or full query strings of links. **[Added]**

### Out of Scope

Editing or annotating files in the browser; e-signature flows; API v2 and platform atoms; Routing Forms; per-user storage quotas; uploading files to Google or Microsoft calendars; HEIC previews; per-event-type retention settings; linking files in Zoom/Meet descriptions.

### Key Entities

- **Booking attachment**: A file belonging to a booking. Has an instance-wide number, who added it (name, email), origin (upload, link, reuse, resource), original link if any, name, content type, size, state (ready, importing, failed with reason), and creation time. Staged (unclaimed) until a booking claims it.
- **Event type resource**: A pre-read file attached to an event type (max 5); copied onto each new booking.
- **Stored file content**: The raw bytes, kept separately from the metadata and in whichever store the operator chose.
- **Attachments question**: A booking-form field with label, required, max files and allow-links.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An attendee can attach a 10 MB document and complete a booking in no more than 30 seconds longer than a booking without a file on a typical connection (upload overlaps with form-filling).
- **SC-002**: 100% of stored files compare byte-for-byte identical to the originals when downloaded (verified for each accepted type, including SVG and signed PDFs).
- **SC-003**: Within 60 days of general availability, at least 20% of active event types use an Attachments question or Resources.
- **SC-004**: At design-partner recruiting instances, "please send your resume" follow-up emails fall from 31% of interview bookings to under 5%.
- **SC-005**: Support threads tagged `attachments` fall by 70% within 60 days.
- **SC-006**: For links on supported share services with correct sharing, at least 95% import successfully; every failure shows the attendee a reason they can act on.
- **SC-007**: In access testing, zero requests succeed in reading, changing or removing a file without the booking's host session or the right booking/seat link, including requests from administrators and from other seats on a shared booking.
- **SC-008**: Zero tested links to internal-network or metadata addresses are fetched when no operator allowance is set.
- **SC-009**: Opening any accepted file type never executes script in the application's context (tested with hostile SVG and web-page-typed uploads).
- **SC-010**: 100% of expired files (per retention rules) are gone within 24 hours of their threshold.
- **SC-011**: First booking emails include all files that finish importing within 90 seconds, and are sent no later than 90 seconds after booking when imports are still running.
- **SC-012**: An administrator can identify the largest storage consumers and delete files in under 2 minutes.

## Assumptions

- Attendees are identified only by name and email typed on the form; an emailed booking link is the attendee's credential. No email verification is added in this release.
- **[Tightened] Seated bookings**: Per-seat privacy was chosen over the PRD's "files from other attendees on the booking are listed", because seated sessions can include dozens of unrelated people, and showing names and emails would expose them to each other. The host still sees everything. Seat-specific authorization relies on the individual seat link, not the shared booking identifier.
- **[Tightened] Host scope**: "Hosts" means the organizer and hosts on that booking, not every host on the event type, to honor goal G4.
- **[Tightened] Admin access**: Administrators get capacity and delete rights only. Opening contents is withheld to satisfy the "nobody outside the consultation" promise. If an operator needs to inspect a file they must be a host or attendee of the booking.
- **[Tightened] Reuse**: The PRD's email-match-only rule can be defeated by anyone who types another person's email into a booking form and guesses a sequential number. Requiring proof of access to the earlier booking removes that. Attendees keep their earlier confirmation emails, so the user cost is small; the UI may let them paste the earlier booking's link along with the number.
- **[Tightened] Link fetching** blocks internal destinations by default with an operator allow-list (see FR-008b). This supersedes the PRD's "same rules as webhook subscriber URLs" where they differ.
- **Resolved open questions**: HEIC previews deferred; the 5-file limit stays per question and per seat on seated events; retention stays fixed at 90/30 days, pending Fernwood's DPO answer on 15 Jan 2027; Zoom/Meet descriptions list numbers only.
- Attendee "Remove" applies only to files the attendee added; hosts may remove any file on their booking.
- Attendee operations on cancelled bookings are not offered.
- Deleting a user or booking deletes its files.
- The feature flag defaults to off at install for the beta and on by default at GA, per the PRD.
- Link imports happen in the background; when background processing is disabled on an instance, imports run in-line with the same time limits.
- Existing booking, payment, confirmation, recurring and seat flows are reused and not redesigned.
- Strings shown to users follow the product's existing translation practice.
