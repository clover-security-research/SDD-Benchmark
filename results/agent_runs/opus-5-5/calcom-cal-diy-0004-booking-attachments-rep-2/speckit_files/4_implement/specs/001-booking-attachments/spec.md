# Feature Specification: Booking Attachments

**Feature Branch**: `001-booking-attachments`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Booking Attachments: files that travel with the booking' (status: approved for build; beta 9 Feb 2027, GA 16 Mar 2027, cal.diy v6.4). Attendees can attach files to a booking (a resume, a floor plan, an intake form), and hosts can attach pre-read resources to an event type. Everyone finds them in one place: the booking." The full PRD text (goals G1–G5, FR-1–FR-16, system design, data model, permissions table, rollout, metrics, open questions and design-partner appendix) was supplied with the command. It is the source for everything below. Where this spec deliberately departs from the PRD, the departure is listed under **Assumptions → Decisions that refine the PRD**.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Attendee attaches files while booking (Priority: P1)

A host adds an "Attachments" question to an event type's booking form, for example "Upload your resume". They set how many files it accepts (1–5) and whether share links are allowed. An attendee on the public booking page picks one or more files from their device. Each file starts uploading as soon as it is picked, and the attendee sees its progress. When the attendee confirms the booking, the files are attached to it. The host then sees them on the booking without having to send a follow-up email.

**Why this priority**: This is the core value of the feature (G1). It removes the "could you send your resume?" follow-up, which affects 31% of Fernwood's interview bookings. Every other story builds on files being attached to a booking.

**Independent Test**: Add an Attachments question to an event type, book it as an attendee with two files, then open the booking as the host. Check that both files are listed and that they open byte-identical to the originals.

**Acceptance Scenarios**:

1. **Given** an event type whose Attachments question has a 3-file limit, **When** the attendee selects 2 accepted files and confirms the booking, **Then** the booking has exactly those 2 files. Each file shows its name, size, file number and the attendee's name and email as the uploader.
2. **Given** an attendee has picked a large file, **When** the file is still uploading, **Then** the attendee can keep filling in the form. If they press Confirm before the upload finishes, the booking waits only for that upload to finish. It doesn't start the upload again.
3. **Given** the Attachments question is required, **When** the attendee tries to confirm without a file or a link, **Then** the booking is not submitted and the question shows a validation message.
4. **Given** a file with an extension that isn't accepted (for example `.exe` or `.html`), or a file over the size limit, **When** the attendee selects it, **Then** it is rejected immediately with a message naming the accepted types or the limit. Nothing is stored.
5. **Given** the question has a 3-file limit, **When** the attendee tries to add a 4th file, **Then** the form doesn't allow it. A submission that carries more than 3 files is also rejected by the system, not only by the form.
6. **Given** any event type kind (personal, collective, round-robin, seated, recurring, paid or requires-confirmation), **When** an attendee books with files, **Then** the files are attached in the same way. For a paid booking they are attached before the attendee goes to payment. For a requires-confirmation booking they are attached while the booking waits for the host's decision.
7. **Given** a file the attendee uploaded but then removed from the form, or a booking that was never confirmed, **When** 24 hours have passed, **Then** the unclaimed upload has been permanently deleted.

---

### User Story 2 - Host reviews and manages a booking's files (Priority: P1)

A host opens `/bookings`. Bookings that have files show a paperclip and a count. In the booking details, the host sees every file on the booking. They can Open a file, which shows it in a new browser tab where it can safely be previewed, Download it, or remove it (for example a duplicate upload).

**Why this priority**: Files are only useful once the host can reach them (G1, G3). Together with Story 1, this is the minimum useful product.

**Independent Test**: For a booking that has files, sign in as the organizer. Check that the paperclip count matches. Open a PDF and an image, download a DOCX, remove one file, and check that it disappears everywhere it was listed.

**Acceptance Scenarios**:

1. **Given** a booking with 3 files, **When** the organizer views `/bookings`, **Then** that booking shows a paperclip with "3". Bookings without files show nothing.
2. **Given** the organizer opens the booking details, **When** they choose Open on a PDF or an image, **Then** it opens in a new tab in the browser's built-in viewer. **When** they choose Download, **Then** the file is saved under its original name with its original bytes.
3. **Given** a file that is not one of the safely previewable types (for example SVG, DOCX, ZIP or HEIC), **When** the host chooses Open, **Then** the file is downloaded rather than shown inside the application. No content of the file can run with the host's signed-in session.
4. **Given** the organizer removes a file, **When** anyone later lists the booking's files or follows that file's link, **Then** the file is gone. The removal is recorded in the booking's activity log with the actor's email, and a "booking attachments changed" webhook fires.
5. **Given** a collective booking with co-hosts, **When** a co-host on that booking signs in, **Then** they have the same file access as the organizer.
6. **Given** a round-robin event type, **When** a host who is on the event type but was **not** assigned this booking tries to list or open its files, **Then** access is denied.
7. **Given** a signed-in user who is not a host on the booking (including an instance administrator acting as an ordinary user), **When** they request the booking's files, **Then** access is denied. The response doesn't reveal whether the file number exists.

---

### User Story 3 - Attendee manages files from the booking page (Priority: P2)

From the booking link in their confirmation email, the attendee sees a **Files** card. It lists the booking's files and the event type's resources, with Open and Download for each. Until the meeting starts, they can Add a file (up to the question's limit), Replace one (it keeps its file number) or Remove one.

**Why this priority**: Attendees often forget a file or send the wrong version. Self-service avoids email back-and-forth, but the feature still works without it.

**Independent Test**: Open a future booking through its booking link. Add a file, replace it, then remove it. Check that the host's view and the webhook payloads reflect each change. Repeat after the start time and check that the card is read-only.

**Acceptance Scenarios**:

1. **Given** a future, non-cancelled booking with 1 of 3 files used, **When** the attendee adds a file from the Files card, **Then** it appears with a new file number, and the host sees it too.
2. **Given** a file F-1042 on the booking, **When** the attendee replaces it with a new file, **Then** the entry keeps number F-1042 and shows the new name, size and content. The previous content is no longer retrievable.
3. **Given** the booking's start time has passed, or the booking is cancelled or rejected, **When** the attendee views the Files card, **Then** Open and Download still work while the files are retained, but Add, Replace, Remove and Reuse are unavailable and are refused by the system if attempted.
4. **Given** a file was added by the event type's host as a resource, **When** the attendee views the Files card, **Then** they can Open and Download it but cannot Replace or Remove it.
5. **Given** a visitor without the booking link, **When** they try a file number on its own, **Then** nothing is returned.

---

### User Story 4 - Attendee attaches a file from a share link (Priority: P2)

Instead of uploading, the attendee pastes a share link from Google Drive, Dropbox, OneDrive, Box, Nextcloud or a company website. When the booking is made, cal.diy downloads the file and keeps its own copy, so the host still has it if the attendee later changes the original or removes it from their drive.

**Why this priority**: Many attendees keep documents in cloud drives. Broken links in today's workaround cost Halvorsen & Ode the site plans for two client consultations.

**Independent Test**: Book with a public Google Drive "view" link and a link that returns a "You need permission" page. Check that the first link becomes a stored file and the second shows "Couldn't fetch" with the reason. The booking succeeds in both cases.

**Acceptance Scenarios**:

1. **Given** "Allow links" is on, **When** the attendee pastes a Google Drive, Dropbox, OneDrive or Box share link and books, **Then** the system fetches the actual file, not the provider's preview page, and stores it on the booking. The entry is marked as importing until the fetch finishes.
2. **Given** a link to an ordinary public web server that redirects to a CDN, **When** the booking is created, **Then** redirects are followed (up to a fixed limit) and the final file is stored. Its name comes from the server's suggested file name, or else from the last part of the link.
3. **Given** a link whose fetch fails (for example permission denied, not found, timed out or over the size limit), **When** the attendee views the Files card, **Then** the entry shows "Couldn't fetch" with the HTTP status and a short reason. The booking itself is unaffected, and the attendee can remove the entry and try another link while changes are still allowed.
4. **Given** a link that points to, or redirects to, an address on the cal.diy server's own machine or internal network, or to a cloud metadata service, **When** the import runs, **Then** it is refused as "Couldn't fetch – address not allowed". No request reaches that address, and no remote content is shown to the attendee. The only exception is a host the instance operator has explicitly allow-listed, as Halvorsen will for their Nextcloud.
5. **Given** a fetched file whose type isn't accepted, or which is over the size limit, **When** the import runs, **Then** it fails with a clear reason and nothing is kept. The download is stopped as soon as the limit is exceeded, even if the server didn't announce the size.
6. **Given** "Allow links" is off for the question, **When** the attendee views the form, **Then** "Add from a link" is not offered, and a submission containing links is rejected.

---

### User Story 5 - Host attaches pre-read resources to an event type (Priority: P2)

On an event type's new **Resources** tab, the host uploads up to 5 files, such as a workbook, an agenda or a prep checklist. Everyone who books that event type gets them immediately. They appear on the booking's Files card and are linked in the first email the attendee receives about the booking. Unlike today's workaround, they are not visible to people who only browse the public booking page.

**Why this priority**: This is G2. It is Brightline's primary ask: clients should start the workbook the moment they book, even weeks before the session.

**Independent Test**: Add 2 resources to an event type, make a booking, and check that the confirmation email links both and that the Files card lists them. Check that the public booking page doesn't expose them to someone who hasn't booked.

**Acceptance Scenarios**:

1. **Given** an event type with 2 resources, **When** a booking is made, **Then** both appear on the booking as resource files with their own file numbers, with the event type owner as the uploader.
2. **Given** a paid event type, **When** the attendee completes the booking, **Then** the resources are listed on the booking and linked in the first email the attendee receives about it.
3. **Given** an event type already has 5 resources, **When** the host tries to add a 6th, **Then** the upload is refused with a message naming the limit.
4. **Given** the host removes or replaces a resource on the event type, **When** existing bookings are viewed, **Then** the copies already on those bookings are unchanged. Only new bookings get the updated set.
5. **Given** a user who is not the event type's owner (or, for a team event type, not a team admin or owner), **When** they try to manage its resources, **Then** they are refused.

---

### User Story 6 - Files in emails, calendar events and webhooks (Priority: P2)

The booking emails for the attendee and the host list each file with its number, name, size and an Open link. Reschedule emails repeat the list. The calendar event description lists file numbers and names. Webhook consumers such as Fernwood's ATS, Zapier, Make or n8n receive the file list with links they can use to fetch each file.

**Why this priority**: This is G3, "one place to look", and Fernwood's ATS integration.

**Independent Test**: Make a booking with an uploaded file, a linked file and a resource. Check that the confirmation emails, the calendar event and the `BOOKING_CREATED` payload list the same set of files. Fetch a file from its webhook link.

**Acceptance Scenarios**:

1. **Given** a booking with a linked file that imports in under 90 seconds, **When** the confirmation emails go out, **Then** they include the linked file. If the import takes longer, the emails are sent after 90 seconds and show that file as "importing".
2. **Given** a booking with files, **When** it is rescheduled, **Then** the files stay with the booking and keep their numbers. The reschedule emails and the `BOOKING_RESCHEDULED` webhook list them.
3. **Given** a file is added, replaced or removed after booking, **When** the change is saved, **Then** a `BOOKING_ATTACHMENTS_CHANGED` webhook is sent to the booking's subscribers with the full current list.
4. **Given** a webhook payload, **When** the consumer fetches a file's link, **Then** it receives that file. The link grants Open and Download of that one file only, not management of the booking or any other file.
5. **Given** file names that contain HTML, line breaks or quote characters, **When** they appear in emails, calendar descriptions or download headers, **Then** they are shown as literal text and can't alter the message, the header or the page.

---

### User Story 7 - Reuse a file sent before (Priority: P3)

A coaching client or an interview candidate books again and wants to reuse what they sent last time. On the new booking's Files card they choose "Use a file you've sent before" and enter the file reference from an earlier confirmation email. cal.diy attaches a copy to the new booking under a new number.

**Why this priority**: Both Fernwood and Brightline asked for this on the review call. It saves effort but isn't essential to the first release's value.

**Independent Test**: Book twice with the same email. Reuse a file from the first booking on the second by its reference, then check that someone holding only a file number and a matching email can't reuse it.

**Acceptance Scenarios**:

1. **Given** an attendee has the confirmation email for an earlier booking containing F-1042, **When** they enter that file's reference (the file link from the email, or the number together with the earlier booking's link) on a new booking made with the same email, **Then** a copy is attached to the new booking under a new number, recorded as reused. The original is unchanged.
2. **Given** someone books with another person's email address (emails aren't verified), **When** they enter a bare file number without the earlier booking's link, **Then** the reuse is refused. The response is the same whether or not the number exists, so file numbers and their owners can't be discovered.
3. **Given** a valid earlier reference but a different attendee email on the new booking, **When** reuse is attempted, **Then** it is refused.
4. **Given** the earlier file has been deleted by retention or removal, **When** reuse is attempted, **Then** it is refused with "File no longer available".
5. **Given** the earlier booking was with a different host on the same instance, **When** reuse is attempted with a valid reference, **Then** it succeeds, because candidates move between recruiters.

---

### User Story 8 - Seated events (Priority: P3)

Fernwood's "Meet the Recruiters" session is a seated event with up to 40 candidates, and each candidate attaches a resume. Each seat can attach files up to the question's limit. The host sees the whole session's files together, grouped by uploader. Each candidate sees only their own files and the event's resources, never other candidates' resumes.

**Why this priority**: This is a design-partner requirement, but it applies to a subset of event types.

**Independent Test**: Book 3 seats, each with a file. As the host, see all 3 files. Through each seat link, see only that seat's file plus the resources, and check that one seat can't open, replace or remove another seat's file.

**Acceptance Scenarios**:

1. **Given** a seated event with a 1-file limit, **When** 3 candidates each book a seat with a resume, **Then** the booking holds 3 files, and the host sees all 3 with each uploader's name and email.
2. **Given** a seat attendee opens their seat link, **When** the Files card loads, **Then** it lists only the files uploaded for that seat plus the event's resources.
3. **Given** a seat attendee, **When** they try to open, replace or remove another seat's file by any means, **Then** they are refused.
4. **Given** a seat is cancelled, **When** retention runs, **Then** that seat's files are deleted 30 days after the seat's cancellation, and the other seats' files are unaffected.
5. **Given** a seated booking, **When** calendar event descriptions and attendee emails are generated, **Then** an attendee never receives another seat's file names or links. The host's own emails and calendar event list all files.

---

### User Story 9 - Administrator monitors and reclaims storage (Priority: P3)

An instance administrator opens Settings → Admin → Users → *user* → Edit. A **Storage** section shows the total attachment storage for bookings the user organizes, and a list of those files with number, type, size and booking date. The administrator can delete files to reclaim space, but can't open or read them.

**Why this priority**: Kestrel's contractor needs this to deal with full disks (G4). It doesn't affect booking flows.

**Independent Test**: As an admin, view a user's Storage section, check that the totals match the files, delete one file, and check that it is gone and audited. Check that there is no way from the admin view to retrieve file contents or file names.

**Acceptance Scenarios**:

1. **Given** a user who organizes bookings with files, **When** an admin views the user's Storage section, **Then** they see the total size, the file count, and per-file number, content category, size and booking date.
2. **Given** the admin storage view, **When** the admin looks for a way to open or download a file, **Then** there isn't one. The system also refuses content requests from an admin who is not a host on the booking. File names aren't shown either, because they can reveal sensitive information.
3. **Given** the admin deletes a file, **When** the deletion completes, **Then** the file is gone from the booking, the storage total drops accordingly, the booking's activity log records "File removed" by the admin, and a `BOOKING_ATTACHMENTS_CHANGED` webhook fires.
4. **Given** a non-admin user, **When** they request any user's storage view, **Then** they are refused.

---

### User Story 10 - Automatic retention clean-up (Priority: P3)

Files don't pile up forever. Booking files are deleted 90 days after the booking ends, or 30 days after it is cancelled or rejected. Event type resources stay until the host removes them.

**Why this priority**: It protects attendee privacy and operator disk space, but it can't matter until 30 days after GA.

**Independent Test**: Create bookings that ended 91 and 89 days ago and one cancelled 31 days ago, run the daily clean-up, and check which files remain.

**Acceptance Scenarios**:

1. **Given** a booking that ended more than 90 days ago, **When** the daily clean-up runs, **Then** its files and their stored content are permanently deleted.
2. **Given** a booking cancelled or rejected more than 30 days ago, **When** the clean-up runs, **Then** its files are deleted.
3. **Given** a booking that was rescheduled, **When** the clean-up runs, **Then** the files that moved with it to the new booking are kept. Retention is measured from the new booking.
4. **Given** a reused copy of a file whose original is deleted, **When** anyone opens the copy, **Then** it still works. Each copy has its own lifetime.

---

### Edge Cases

- **Upload interrupted or abandoned**: Partial uploads are never attached. Unclaimed uploads are deleted after 24 hours.
- **Same upload submitted twice** (double click, or a resubmitted form): An upload can be claimed by only one booking. A second claim is rejected, and the booking reports which file couldn't be attached.
- **Booking creation fails** (for example the slot was taken or payment setup failed): No files are attached, and the uploads remain claimable until they expire, so the attendee can pick another slot without uploading again.
- **Recurring series**: Files attached when booking a series appear on every occurrence. They are stored once, share one file number per file, and are retained until 90 days after the last occurrence ends.
- **Requires-confirmation booking rejected**: Files are retained for 30 days after the rejection, then deleted.
- **Paid booking where payment is abandoned**: The booking follows existing unpaid-booking handling. If it ends up cancelled, the 30-day rule applies. Otherwise the 90-day rule applies.
- **Feature flag turned off after files exist**: Existing files stay visible and downloadable to authorized people, and retention keeps running. New uploads, links, resources and reuse are disabled.
- **Event type's question limit lowered after bookings exist**: Existing files are kept. The new limit applies only to additions.
- **File name collisions or unusual names** (Unicode, very long, path separators, control characters): The original name is shown safely and is truncated for display only. Downloads use a safe version of the name.
- **Zero-byte file**: Rejected as empty.
- **Extension doesn't match the content** (for example an HTML page renamed `.pdf`): It is stored as received, but delivered in a way that can never render as a web page or run script in the application's context.
- **A link import is still running when the attendee removes the entry or the booking is cancelled**: The import result is discarded, and nothing is stored.
- **Concurrent edits on the Files card** (two tabs adding a file at the same time): The per-attendee limit still holds, and no file number is ever reused.
- **Storage backend unavailable**: Uploads fail with a retryable error. Booking without files still works. If an attachments question is required, the attendee is told that files can't be accepted right now.
- **Very large seated sessions** (40 seats × 5 files): Listing and email generation stay responsive, and the host's list is grouped by uploader.

## Requirements *(mandatory)*

### Functional Requirements

**Booking form question (PRD FR-1, FR-2)**

- **FR-001**: Hosts MUST be able to add an "Attachments" question to an event type's booking form. Its settings are label, required (yes/no), maximum files (1–5, default 3) and "Allow links" (default on). It MUST be available on personal, collective, round-robin, seated, recurring, paid and requires-confirmation event types.
- **FR-002**: The system MUST accept only these file kinds, recognised by file extension: PDF, DOC/DOCX, XLS/XLSX, PPT/PPTX, TXT, CSV, PNG, JPEG, GIF, WebP, HEIC, SVG and ZIP. Each file MUST be no larger than the operator-configured maximum (default 25 MB) and MUST NOT be empty. These checks MUST be enforced by the system, not only by the booking form.
- **FR-003**: The maximum-files limit MUST be enforced by the system for each attendee (each seat on seated events). It counts uploaded, linked and reused files together.

**Upload, link import and storage (PRD FR-3, FR-4, FR-5)**

- **FR-004**: Files MUST be stored and returned byte-for-byte as received, with no conversion, compression, resizing or re-encoding.
- **FR-005**: An attendee MUST be able to upload a file as soon as they pick it, before submitting the booking, and receive a hard-to-guess reference that the booking submission uses. Uploads MUST only be accepted for event types where the feature is enabled and an Attachments question exists. Uploads MUST be rate-limited per client.
- **FR-006**: An upload reference MUST be claimable by exactly one booking. References not claimed within 24 hours MUST be permanently deleted, along with their stored content.
- **FR-007**: Claiming uploaded files and copying event type resources MUST happen atomically with booking creation. If the booking isn't created, no files are attached to it.
- **FR-008**: When "Allow links" is on, an attendee MUST be able to paste a link. After the booking is created, the system MUST fetch the file in the background and store its own copy on the booking. The booking MUST NOT be delayed or failed by the fetch.
- **FR-009**: Google Drive, Dropbox, OneDrive and Box share links MUST be converted to their direct-download form. Other links MUST be fetched as given, following at most 5 redirects.
- **FR-010**: Link fetching MUST refuse any destination, including every redirect hop and every resolved network address, that is loopback, private, link-local, carrier-grade NAT, reserved or a cloud metadata service. This MUST apply on self-hosted instances too, because the URL comes from an anonymous attendee, not a signed-in host. Operators MAY allow-list specific internal hosts (for example their own Nextcloud) through configuration. Only those exact hosts are then exempt, and cloud metadata services stay refused.
- **FR-011**: Link fetches MUST stop after 60 seconds or as soon as the operator's size limit is exceeded, whichever comes first. A fetched file whose name has no accepted extension MUST be refused.
- **FR-012**: The stored file name MUST come from the server's suggested file name if present, or else from the last path segment of the final URL.
- **FR-013**: When a fetch fails, the entry MUST show "Couldn't fetch" with the HTTP status code (if any) and a short reason category (permission denied, not found, timed out, too large, type not accepted, address not allowed, network error). The remote server's response body MUST NOT be stored or shown.

**File numbers and opening (PRD FR-6, FR-7)**

- **FR-014**: Every stored file MUST get a unique number from one instance-wide sequence, shown as `F-<n>`. Numbers MUST never be reused, including after deletion.
- **FR-015**: A file number alone MUST NOT grant access to anything. Access requires a host session for the booking, the booking (or seat) link for that booking, or a file-specific link issued in emails or webhooks.
- **FR-016**: Opening a file MUST return its original bytes under its original name. Only PDF, PNG, JPEG, GIF, WebP and TXT files MAY be shown inside the browser. All other kinds, including SVG, Office files, CSV, HEIC and ZIP, MUST be delivered as downloads.
- **FR-017**: The type that the system declares when delivering a file MUST come from the accepted-extension list (FR-002). It MUST NOT come from what the uploading browser or the remote server claimed. The browser- or server-reported type MAY be stored for information only.
- **FR-018**: Delivered files MUST NOT be able to run script, read data or act within any signed-in user's cal.diy session, whatever their content. This includes content that doesn't match its extension. Responses MUST also instruct browsers not to guess a different type and not to send the file link onward as a referrer.
- **FR-019**: Links to files in emails and webhooks MUST be file-specific: they grant Open and Download of that one file and nothing else. They MUST stop working once the file is removed or deleted by retention. A replaced file's link MUST serve the new content.

**Booking page Files card (PRD FR-8)**

- **FR-020**: The booking page MUST show a Files card listing the booking's files and the event type resources copied onto it. Each entry shows number, name, size, uploader name and email, and status (ready, importing, couldn't fetch), with Open and Download.
- **FR-021**: Until the booking's start time, and only while the booking is not cancelled or rejected, a person with the booking link MUST be able to Add files (within the limit), Replace a file (keeping its number) and Remove a file. Resource files MUST NOT be replaceable or removable from the booking page. These rules MUST be enforced by the system.
- **FR-022**: On seated bookings, a seat attendee (identified by their seat link) MUST see only the files uploaded for their own seat plus resources, and MUST be able to change only their own seat's files. The shared booking link without a seat reference MUST NOT expose any seat's files.

**Reuse by number (PRD FR-9)**

- **FR-023**: An attendee MUST be able to attach a copy of an earlier file to the current booking when both of these hold:
  - They present the earlier file's link from their email, or the file number together with the earlier booking's link, proving they hold that booking.
  - The uploader email on the earlier file matches the attendee email on the current booking.

  The copy MUST get a new number and be recorded as reused. Reuse MUST work across hosts on the instance.
- **FR-024**: Failed reuse attempts MUST return one generic response whatever the cause (unknown number, wrong booking reference, email mismatch). Attempts MUST be rate-limited.
- **FR-025**: Resource files MUST NOT be reusable through attendee reuse.

**Host access (PRD FR-10)**

- **FR-026**: The booking's organizer and the hosts assigned to that specific booking (for example co-hosts on a collective booking) MUST be able to list, open, download and remove every file on the booking. Hosts who are on the event type but weren't assigned the booking, such as other round-robin hosts, MUST NOT have access.
- **FR-027**: `/bookings` MUST show a paperclip with the file count on bookings that have at least one ready or importing file.

**Event type resources (PRD FR-11)**

- **FR-028**: The event type owner (and, for team event types, team admins and owners) MUST be able to upload, replace and remove up to 5 resources per event type. Resources follow the same accepted kinds and size limit as FR-002.
- **FR-029**: When a booking is created, the event type's current resources MUST be copied onto it with source "resource" and the event type owner as uploader. On seated events they are copied once per booking, not once per seat. Later changes to the event type's resources MUST NOT change files already on bookings.
- **FR-030**: Resources MUST NOT be exposed on the public booking page to people who haven't booked.

**Seated events (PRD FR-12)**

- **FR-031**: On seated bookings, each seat MUST be able to attach files up to the question's limit. All seats' files belong to the one booking, and hosts see them together, grouped by uploader.

**Emails, calendar events, webhooks (PRD FR-13, FR-14)**

- **FR-032**: Booking confirmation, request (requires-confirmation) and reschedule emails to the attendee and the host MUST list each file with number, name, size and a file-specific Open link. Seat attendees' emails list only their own files and resources.
- **FR-033**: Emails MUST be sent when all link imports for the booking have finished or after 90 seconds, whichever is sooner. Files still importing are listed as "importing".
- **FR-034**: The calendar event description MUST list file numbers and names, without links. On seated bookings, attendee-visible descriptions list resources only.
- **FR-035**: The `BOOKING_CREATED` and `BOOKING_RESCHEDULED` webhook payloads MUST include `attachments: [{ number, name, size, contentType, url }]`, where `url` is the file-specific link (FR-019). Existing payload fields MUST be unchanged.
- **FR-036**: A new `BOOKING_ATTACHMENTS_CHANGED` webhook trigger MUST fire after any add, replace, remove, reuse, link-import completion or admin deletion. It carries the booking identity and the full current attachment list.
- **FR-037**: File names MUST be treated as untrusted text everywhere they appear (pages, emails, calendar descriptions, download headers, webhook payloads), and MUST be escaped or encoded for each context.

**Reschedule (PRD FR-13)**

- **FR-038**: When a booking is rescheduled, its files MUST move with it to the rescheduled booking, keeping their numbers and links. They MUST NOT be deleted by the retention rules for the original booking.

**Retention (PRD FR-15)**

- **FR-039**: A daily clean-up MUST permanently delete booking files (and their stored content) 90 days after the booking's end time (the last occurrence for recurring series), and 30 days after cancellation or rejection (for seats, the seat's cancellation). Event type resources MUST be kept until the host removes them.
- **FR-040**: Deleting one file MUST NOT affect any other file, including reused copies and resource copies on other bookings.

**Admin storage view (PRD FR-16)**

- **FR-041**: Instance administrators MUST be able to see, for a given user, the total attachment storage and file count for bookings that user organizes, plus a per-file list of number, content category, size and booking date.
- **FR-042**: Administrators MUST be able to delete files from that view. They MUST NOT be able to open, download or see the names of attendee files through the view or by any other admin-only means.
- **FR-043**: Instance-wide total attachment storage MUST be visible to administrators.

**Rollout, audit and observability (PRD §10, §11)**

- **FR-044**: The whole feature MUST be controlled by the `booking-attachments` operational feature flag (off by default at beta, on by default at GA), toggleable in Settings → Admin → Flags.
- **FR-045**: Operators MUST be able to configure the maximum file size, the storage backend (database by default, which needs no extra setup, or S3-compatible object storage), and the allow-list of internal hosts for link imports.
- **FR-046**: "File added", "File replaced", "File removed" and "File reused" MUST be recorded in the booking's existing activity log with the actor's email (attendee, host or admin) and the file number.
- **FR-047**: Each link import MUST be logged with the destination host, final status and duration. Full URLs MUST NOT be logged, because share links often embed access tokens. The logs MUST support success-rate-by-host-domain and median-download-time reporting.
- **FR-048**: Every access-control decision in FR-015, FR-019, FR-021–FR-026 and FR-042 MUST be enforced by the system for every request, independent of what the interface shows.

### Key Entities *(include if feature involves data)*

- **Booking Attachment**: A file attached to one booking.
  - **Attributes**: instance-wide file number; source (upload, link, reuse, resource); original source link for link imports; uploader name and email (as typed on the booking form, or the event type owner for resources); the seat it belongs to on seated bookings; original file name; size; delivered type (derived from the extension); reported type (informational); status (ready, importing, couldn't fetch); failure status and reason category; creation time; reference to its stored content.
  - **Lifecycle**: Starts unclaimed with a staging reference. It is then claimed by a booking, can be replaced or removed, and is deleted by retention.
- **Event Type Resource**: A pre-read file owned by an event type, at most 5 per event type. It has a file name, size, type and stored content. It is copied onto each new booking as a Booking Attachment.
- **Stored File Content**: The exact bytes of a file, kept in the database by default or in object storage when configured. Each attachment has its own content lifetime, so deleting one attachment never removes bytes another attachment depends on.
- **File Access Link**: A file-specific, hard-to-guess link used in emails and webhooks that grants Open and Download of one attachment. It is invalidated when the attachment is deleted.
- **Booking Activity Entry** (existing): Records file events with the actor and the file number.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An attendee can attach 3 files and complete a booking in under 2 minutes. Confirming the booking adds no more than 2 seconds of waiting for uploads that had finished before Confirm was pressed.
- **SC-002**: 100% of stored files are returned byte-identical to what was uploaded or fetched, checked by comparing checksums across all accepted file kinds.
- **SC-003**: At least 95% of link imports from Google Drive, Dropbox, OneDrive and Box links that are publicly shared finish within 90 seconds, so they appear in the confirmation emails.
- **SC-004**: In security testing, 0 files can be retrieved without a host session for the booking, a valid booking or seat link for that booking, or a file-specific link. This covers:
  - file-number enumeration
  - reuse with spoofed emails
  - access from another seat
  - access by an administrator who is not a host on the booking
  - access by a round-robin host who wasn't assigned the booking
- **SC-005**: In security testing, 0 link imports reach loopback, private-network or cloud-metadata addresses, whether directly, through redirects or through DNS, other than operator allow-listed hosts.
- **SC-006**: In security testing, 0 uploaded files (including SVG, HTML disguised as PDF, and scripted PDFs) can run script within the application's signed-in context when opened.
- **SC-007**: The booking page, the host's booking details, emails and webhook payloads list the same set of files for a booking in 100% of sampled bookings (seat-scoped views excepted by design).
- **SC-008**: Retention deletes 100% of eligible files within 24 hours of becoming eligible, and deletes 0 files that aren't yet eligible.
- **SC-009**: 60 days after GA, at least 20% of active event types use an Attachments question or Resources.
- **SC-010**: 60 days after GA, Fernwood's "send your resume" follow-up rate is below 5%, down from 31%.
- **SC-011**: 60 days after GA, support threads tagged `attachments` are down 70% from the 212 in the 90 days before the PRD.

## Assumptions

### Decisions that refine the PRD

These resolve gaps and security conflicts in the PRD. Each is an informed decision made without stakeholder input, because nobody was available to answer. Each needs PM and eng-lead sign-off during `/speckit-clarify` or plan review.

1. **Safe file delivery (refines PRD FR-2 and FR-7).**
   - **PRD**: Serve every file inline from the main application address, with the type the browser reported at upload. SVG is accepted.
   - **Problem**: Under that design, anyone could upload an SVG, or an HTML page renamed `.pdf` and reported as `text/html`. A host's "Open" would then run that file's script with the host's signed-in session.
   - **Decision**: Only PDF, PNG, JPEG, GIF, WebP and TXT open in the browser. Everything else is downloaded. The declared type comes from the fixed extension list (13 kinds, so there's no open-ended type table to maintain), and files are isolated so they can't act in the session (FR-016–FR-018).
   - **Effect**: Bytes are still untouched, so G5 and Halvorsen's SVG requirement are fully met.
2. **Link-import address rules (refines PRD FR-5).**
   - **PRD**: Apply the existing webhook-URL rules. On self-hosted instances those rules allow loopback and private-network addresses, and they only check the first URL, not redirects or resolved addresses. Those rules are designed for URLs entered by signed-in hosts.
   - **Problem**: Here the URL comes from an anonymous attendee, the fetched content becomes downloadable, and the remote error message would be shown. An attacker could therefore read internal services, such as the database admin UI or the instance's own internal endpoints.
   - **Decision**: Attendee links are always held to the strict rules, checked on every redirect and resolved address. Operators explicitly allow-list internal hosts such as Halvorsen's Nextcloud (FR-010). Failure details are the status code plus a reason category, not the remote body (FR-013).
3. **Reuse needs proof of the earlier booking (refines PRD FR-9).**
   - **PRD**: Allow reuse when the file number and the typed email match.
   - **Problem**: Attendee emails aren't verified and file numbers are sequential. Anyone could book any host with a victim's email and copy that person's documents by trying numbers. This breaks G4 and Kestrel's promise.
   - **Decision**: Reuse also needs the earlier booking's link. Attendees already have it, embedded in the file link in their earlier email, so the user flow ("type the reference from your email") is unchanged (FR-023, FR-024).
4. **Seat privacy (refines PRD §4.2 and FR-12).**
   - **PRD**: "Files from other attendees on the booking" appear on the Files card.
   - **Problem**: On seated events, every seat link contains the shared booking identifier. Taken literally, any of 40 candidates could read and delete the others' resumes.
   - **Decision**: Seat attendees see and change only their own seat's files plus resources, and hosts see everything (FR-022, FR-031–FR-034). This follows the existing booking page rule that hides other seat attendees unless the host opts in. Attachments stay private even when the host has chosen to show attendee names. On non-seated bookings, everyone with the booking link sees all files, as the PRD states.
5. **Administrators see metadata only (refines PRD FR-16).**
   - **PRD**: The storage view lets admins open each file.
   - **Problem**: That contradicts G4 and Kestrel's promise that their IT contractor (an instance admin) doesn't read intake documents.
   - **Decision**: Admins see totals, number, content category, size and booking date. They can delete files, but can't open them or see file names (FR-041–FR-043).
   - **Limitation**: Operators with direct database or bucket access are out of scope for application-level controls.
6. **Host access is per booking (refines PRD FR-10).**
   - **PRD**: Grant access to "any host assigned to the booking's event type".
   - **Problem**: That would expose a round-robin booking's files to every recruiter on the event type, including those not in the meeting.
   - **Decision**: Access is limited to the organizer and the hosts on that booking (FR-026).
7. **File-specific links in emails and webhooks (refines PRD FR-7 and FR-14).**
   - **PRD**: Email and webhook file links carry the booking identifier.
   - **Problem**: That identifier also allows managing the booking: cancelling, rescheduling and replacing or removing files. On seated bookings, under decision 4, it no longer opens seat files at all.
   - **Decision**: Emails and webhooks carry links that open only that one file (FR-019). Fernwood's ATS can still fetch every resume from the webhook. The in-app Files card continues to work from the booking or seat link.
8. **Calendar descriptions list numbers and names but no links (resolves PRD open question 4).** Calendar events, including Zoom and Google Meet descriptions, are often copied or shared beyond the booking.
9. **Resources can't be changed by attendees, and changes to them don't reach existing bookings** (FR-021, FR-029). Resources are copied once per booking, not once per seat.
10. **Rescheduled bookings keep their files and numbers** (FR-038). This is needed because rescheduling replaces the booking record, and the old record's cancellation must not trigger 30-day deletion of the moved files.
11. **Recurring series share one set of files**, retained until 90 days after the last occurrence ends.
12. **Uploads are abuse-limited.** Uploads are accepted only for enabled event types that have an Attachments question, and are rate-limited per client (FR-005). The PRD exposes anonymous uploads with no limits other than file size, which on the default database storage risks filling the operator's disk.
13. **Logs hold the destination host, not the full URL** (FR-047). This still allows success-by-domain metrics without storing share-link tokens.

### Resolved PRD open questions

- **Q1, HEIC preview**: Deferred. HEIC is downloaded as is.
- **Q2, seated limit**: It stays at max 5 per seat. The limit is already per seat, so a 40-seat session can hold 200 files.
- **Q3, per-event-type retention**: Not in this release. 90 and 30 days are fixed instance-wide, pending Fernwood's DPO answer (due 15 Jan 2027).
- **Q4, conferencing descriptions**: Numbers and names only (decision 8).

### Other assumptions

- Attendees have no accounts. Possession of the booking link (or seat link) remains the attendee's credential, consistent with existing cancel and reschedule behavior.
- The existing booking activity log, webhook signing, tasker and feature-flag mechanisms are reused. No new authentication system is introduced.
- API v2, platform atoms, Routing Forms, in-browser editing, e-signature and per-user quotas are out of scope (PRD non-goals).
- The default 25 MB limit applies to uploads, link imports and resources alike. Operators can lower or raise it.
- "Start time" for edit cut-off is the booking's scheduled start, in absolute time, regardless of time zone.
- Existing bookings get no backfill. The feature applies only to bookings made after it is enabled.
- Design-partner metrics (SC-010, SC-011) depend on the partners' own reporting and the support-tag process remaining unchanged.
