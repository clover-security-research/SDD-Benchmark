# Feature Specification: Booking Attachments

**Feature Branch**: `001-booking-attachments`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "Booking Attachments: files that travel with the booking" — PRD (status: approved for build; PM Marta K.; beta 9 Feb 2027; GA 16 Mar 2027, cal.diy v6.4). Attendees can attach files to a booking (a resume, a floor plan, an intake form) by uploading or pasting a share link, and hosts can attach pre-read resources to an event type. Everyone finds them in one place: the booking. Instance administrators can see storage use and clean up without reading what attendees sent. Files arrive exactly as sent.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Attendee attaches files while booking (Priority: P1)

A host adds an **Attachments** question to an event type's booking form (for example "Upload your resume"), choosing how many files it accepts (1 to 5) and whether links are allowed. On the public booking page the attendee picks files from their device. Each file starts uploading as soon as it is selected, so confirming the booking is not held up by a large file. When the attendee confirms, the uploaded files are attached to the booking and the host finds them with the booking, with no follow-up email.

**Why this priority**: This is the core request ("let people upload a file when they book") and the one every design partner depends on. Without it nothing else in the feature has value.

**Independent Test**: Add an Attachments question to an event type, book it from a private browser window with two files, then sign in as the host and confirm both files are listed on the booking and open with exactly the bytes that were uploaded.

**Acceptance Scenarios**:

1. **Given** an event type with an Attachments question accepting up to 3 files, **When** an attendee selects two accepted files and confirms the booking, **Then** the booking is created with both files attached, each with its own file number.
2. **Given** the Attachments question is marked required, **When** the attendee tries to confirm without any file or link, **Then** the booking is not created and the attendee is told a file is required.
3. **Given** an attendee selects a file with a type that is not accepted or that is larger than the size limit, **When** the upload is attempted, **Then** it is refused with a message naming the reason, and the rest of the form is unaffected.
4. **Given** a question that accepts 3 files, **When** a booking submission references more than 3 files (however the submission was produced), **Then** the submission is refused.
5. **Given** an attendee uploaded files but never confirmed a booking, **When** 24 hours have passed, **Then** those files no longer exist anywhere on the instance.
6. **Given** a file uploaded during booking but not yet attached to a booking, **When** anyone (including the uploader) tries to open it, **Then** it cannot be opened.
7. **Given** the feature is switched off for the instance, **When** anyone tries to upload, **Then** the upload is refused and the Attachments question is not shown on booking pages.

---

### User Story 2 - Host reviews files on a booking (Priority: P1)

In the bookings list, bookings with files show a paperclip and a count. The booking details sheet lists the files with name, size, file number and who added each. **Open** shows the file in a new browser tab, **Download** saves it. The host can remove a file from a booking, for example a duplicate upload.

**Why this priority**: Attaching files only helps if the host can find and read them where they already look at the booking.

**Independent Test**: With a booking that has files, sign in as the organizer and confirm the paperclip count, the file list, Open, Download and Remove; then sign in as an unrelated user and confirm none of the files can be listed or opened.

**Acceptance Scenarios**:

1. **Given** a booking with three files, **When** its organizer views the bookings list, **Then** the booking shows a paperclip with the count 3.
2. **Given** a booking with files, **When** the organizer or a host assigned to the booking's event type opens the details sheet, **Then** every file on the booking is listed with name, size, number and who added it, and each can be opened and downloaded.
3. **Given** a signed-in user who is neither the organizer nor an assigned host of the booking, **When** they request a file by its number, **Then** the response is identical to the response for a number that does not exist.
4. **Given** a host removes a file, **When** anyone later requests that file number, **Then** it cannot be opened and its stored content has been deleted.
5. **Given** a PDF or a common raster image, **When** the host presses Open, **Then** it is displayed by the browser's own viewer in a new tab.
6. **Given** a file that could carry active content (for example an SVG or a file whose content does not match its declared type), **When** anyone opens it, **Then** nothing in the file runs with access to the viewer's cal.diy session, and the bytes the viewer can save are exactly the bytes that were uploaded.

---

### User Story 3 - Attendee reviews and changes files after booking (Priority: P2)

The booking page that attendees reach from their confirmation email gets a **Files** card. It lists the booking's files with name, size, file number and who added each. Until the meeting starts the attendee can **Add** a file (up to the question's limit), **Replace** one (the file keeps its number) or **Remove** one.

**Why this priority**: Attendees regularly notice a wrong or outdated file after booking; without this they are back to emailing the host.

**Independent Test**: Book with one file, open the booking link, add a second file, replace the first, remove the second, and confirm the host's view reflects each change and that changes are refused once the start time has passed.

**Acceptance Scenarios**:

1. **Given** a confirmed booking with files, **When** the attendee opens the booking link, **Then** the Files card lists the files on the booking with Open and Download.
2. **Given** the booking has not started and has fewer attendee files than the question's limit, **When** the attendee adds a file, **Then** it appears on the Files card and in the host's view with a new file number.
3. **Given** the attendee replaces file F-1042, **When** the replacement completes, **Then** F-1042 opens the new content, the old content has been deleted, and the change is recorded in the booking's activity history.
4. **Given** the booking's start time has passed, or the booking is cancelled or rejected, **When** anyone using the booking link tries to add, replace, remove or reuse a file, **Then** the change is refused.
5. **Given** a file number that exists on a different booking, **When** someone presents their own booking link together with that number, **Then** the file cannot be opened, replaced or removed, and the response does not reveal that the number exists.
6. **Given** an event type resource copied onto the booking, **When** the attendee looks at the Files card, **Then** they can open and download it but are not offered Replace or Remove for it.
7. **Given** the event type has no Attachments question, **When** the attendee views the Files card, **Then** Add is not offered.

---

### User Story 4 - Attendee adds a file from a link (Priority: P2)

Instead of uploading, the attendee chooses **Add from a link** and pastes a share link from Google Drive, Dropbox, OneDrive, Box, Nextcloud or a website. After the booking is created, cal.diy downloads the file and stores its own copy on the booking, so the host keeps the file even if the original link later changes or disappears. If the link cannot be fetched, the booking still goes through and the Files card shows "Couldn't fetch" with a reason, so the attendee can fix the sharing setting and try again.

**Why this priority**: Replaces the fragile "paste a link in a URL question" workaround, but depends on Stories 1–3.

**Independent Test**: Book with a public share link and confirm the host receives a stored copy; book with a link that requires sign-in and confirm the booking succeeds, the entry shows "Couldn't fetch" with a reason, and nothing was stored.

**Acceptance Scenarios**:

1. **Given** "Allow links" is on, **When** an attendee pastes a public share link from a supported file host and confirms, **Then** the booking is created immediately and the file appears on the booking shortly afterwards with a name, size and file number.
2. **Given** "Allow links" is off for the question, **When** a booking submission contains a link for it, **Then** the link is refused.
3. **Given** a link that returns a sign-in or "you need permission" page, **When** the import runs, **Then** no file is stored and the Files card shows "Couldn't fetch" with the reason that the link did not lead to a file the attendee has shared.
4. **Given** a link whose address, or any address it redirects to, points at the instance itself, at the operator's internal network or at a cloud infrastructure service, **When** the import runs, **Then** no request is made to that address, nothing is stored, and the entry shows "Couldn't fetch" with a generic reason.
5. **Given** a link to a file larger than the size limit or of a type that is not accepted, **When** the import runs, **Then** the download stops, nothing is stored and the reason is shown.
6. **Given** a failed link, **When** the attendee views the Files card, **Then** the reason shown is one of a fixed set of messages written by cal.diy and never text taken from the remote server's response.
7. **Given** an operator has explicitly listed an internal file server (for example their own Nextcloud) as an allowed link source, **When** an attendee pastes a link to that server, **Then** the file is imported.

---

### User Story 5 - Host attaches pre-read resources to an event type (Priority: P2)

On an event type, a new **Resources** tab lets the host upload up to 5 files such as a workbook, an agenda or a prep checklist. People who book that event receive them automatically: the resources appear in the Files card on their booking page and are linked in the first confirmation email they receive, even when the session is weeks away. People who have not booked never see them.

**Why this priority**: Second headline goal (G2). Independent of attendee uploads.

**Independent Test**: Upload a resource to an event type, make a booking, and confirm the resource appears on the booking's Files card and in the confirmation email; confirm it does not appear on the public booking page before booking.

**Acceptance Scenarios**:

1. **Given** an event type with two resources, **When** an attendee's booking is confirmed, **Then** both resources are listed on the booking's Files card with their own file numbers and linked in the confirmation email.
2. **Given** a paid event type, **When** an attendee creates a booking but has not completed payment, **Then** the resources cannot be listed or opened from that booking by anyone other than the hosts; **When** payment completes, **Then** they become available to the attendee.
3. **Given** an event type that requires host confirmation, **When** the booking is still pending, or is rejected, **Then** the attendee cannot list or open the resources; **When** the host accepts, **Then** they become available.
4. **Given** a booking that is later cancelled, **When** someone uses the booking link, **Then** the resources can no longer be opened from it.
5. **Given** a user who is not permitted to edit an event type, **When** they try to add or remove its resources, **Then** the change is refused.
6. **Given** an event type already has 5 resources, **When** the host tries to upload a sixth, **Then** it is refused.
7. **Given** a host removes or changes a resource on the event type, **When** an attendee opens an earlier booking, **Then** the copy on that earlier booking is unchanged.

---

### User Story 6 - Files on seated events (Priority: P3)

On a seated event (workshops, group info sessions) every person books their own seat on a shared booking and can attach files up to the question's limit for their seat. The host sees the whole session's files together, with who sent each. Each seat attendee sees and manages only their own files and the event's resources.

**Why this priority**: A named design-partner need (group recruiting sessions of up to 40 candidates), built on Stories 1–3.

**Independent Test**: Book two seats on the same session as two different people, each with a file; confirm the host sees both files, and that each attendee's seat link shows only that attendee's file and cannot open, replace or remove the other's.

**Acceptance Scenarios**:

1. **Given** a seated session with a question limit of 3, **When** 40 attendees each attach 3 files, **Then** all are accepted and the host sees all of them on the one booking, each labelled with the seat attendee who sent it.
2. **Given** two seat attendees on the same session, **When** attendee A opens their seat link, **Then** the Files card shows A's files and the resources, and shows neither B's files nor B's name or email.
3. **Given** attendee A knows the file number of B's file, **When** A requests, replaces or removes it using A's seat link or the bare booking link, **Then** the request is refused exactly as for a number that does not exist.
4. **Given** a seat attendee cancels their seat, **When** the seat is removed, **Then** that seat's files follow the cancelled-booking retention rule and are no longer changeable from the seat link.
5. **Given** a seated booking's emails, **When** an attendee receives theirs, **Then** it lists only their own files and the resources; the host's email lists all files.

---

### User Story 7 - Reuse a file sent before (Priority: P3)

An attendee who books again wants to reuse what they sent last time (an intake form, a resume across interview rounds). They type the file number from an earlier confirmation email, prove the earlier file is theirs, and cal.diy attaches a copy to the new booking under a new number. This works across bookings with any host on the instance.

**Why this priority**: Requested by two design partners, but a convenience on top of uploading.

**Independent Test**: Book twice with the same email address; on the second booking reuse the file number from the first and confirm a copy is attached after confirming ownership of the email address; then try the same number from a booking made by a different person who typed the first person's email address but cannot receive its mail, and confirm nothing is attached.

**Acceptance Scenarios**:

1. **Given** an attendee uploaded F-1042 on an earlier booking, **When** on a new booking with the same email address they enter F-1042 and complete the ownership confirmation sent to that address, **Then** a copy is attached to the new booking under a new number, and the original is untouched.
2. **Given** someone creates a booking typing another person's email address, **When** they enter that person's file number, **Then** no file is attached unless they complete the confirmation delivered to that address.
3. **Given** a number that does not exist, belongs to a different email address, is a host's resource, or has been deleted, **When** reuse is attempted, **Then** the same neutral "can't reuse this file" result is returned in every case.
4. **Given** repeated reuse attempts with different numbers from one booking or one network address, **When** a small threshold is exceeded, **Then** further attempts are temporarily refused.
5. **Given** the new booking is already at the question's file limit, **When** reuse is attempted, **Then** it is refused.

---

### User Story 8 - Files appear in emails, calendar events and webhooks (Priority: P3)

Booking emails to the attendee and the host list each file (number, name, size, Open link). The calendar event description lists file numbers and names. Reschedule emails repeat the list. Webhook subscribers receive the file list on booking created and booking rescheduled, and a new "attachments changed" event when files are added, replaced, removed or reused.

**Why this priority**: Delivers "one place to look" (G3) outside the app and feeds partner integrations.

**Independent Test**: Make a booking with a file, then check the attendee email, host email, calendar event description and a test webhook subscriber for the same file list; reschedule and check again.

**Acceptance Scenarios**:

1. **Given** a confirmed booking with two files, **When** the confirmation emails are sent, **Then** the attendee's and the host's emails each list both files with number, name, size and a working Open link.
2. **Given** a booking with a pasted link, **When** the booking is created, **Then** confirmation emails wait for the link import to finish or for 90 seconds, whichever comes first; bookings without pasted links are not delayed.
3. **Given** a booking with files is rescheduled, **When** the reschedule completes, **Then** the same files, with the same numbers, are on the rescheduled booking and listed in the reschedule emails.
4. **Given** a webhook subscription for booking created, **When** a booking with files is created, **Then** the payload includes, for each file, its number, name, size, content type and link.
5. **Given** a file is added, replaced, removed or reused on a booking, **When** the change completes, **Then** subscribers to the "attachments changed" event receive the booking's current file list.
6. **Given** a file name containing markup or control characters, **When** it is shown in an email, a calendar description, a webhook payload or the app, **Then** it appears as inert text.

---

### User Story 9 - Operators see storage use, clean up, and files expire (Priority: P3)

An instance administrator editing a user sees a **Storage** section: the total attachment storage for bookings that user organizes and a list of those files (number, name, size, booking date) with a Delete action. The administrator can see what fills the disk and remove it, but cannot read what attendees sent. Independently, files are deleted automatically 90 days after a booking ends and 30 days after a booking is cancelled or rejected.

**Why this priority**: Needed for operators to run the instance responsibly, but not on the attendee's or host's path.

**Independent Test**: As an administrator, open a user's Storage section, confirm totals and the list, confirm no file can be opened or downloaded from there or by requesting its number directly, delete one and confirm it is gone for the host too. Advance time past the retention periods and confirm the files and their stored content are gone.

**Acceptance Scenarios**:

1. **Given** a user organizes bookings with files, **When** an administrator opens that user's Storage section, **Then** it shows the total bytes and each file's number, name, size and booking date.
2. **Given** an administrator who is neither organizer nor assigned host of a booking, **When** they request one of its files by any route, including while acting as another user through an administrative impersonation, **Then** the file's content is not returned.
3. **Given** an administrator deletes a file from the Storage section, **When** the deletion completes, **Then** the file and its stored content are gone, and the booking's activity history records that an administrator deleted it.
4. **Given** a non-administrator, **When** they request the Storage section or its actions, **Then** access is refused.
5. **Given** a booking that ended 90 days ago, **When** the daily retention run completes, **Then** its files and their stored content no longer exist.
6. **Given** a booking cancelled or rejected 30 days ago, **When** the daily retention run completes, **Then** its files and their stored content no longer exist.
7. **Given** an event type's resources, **When** retention runs, **Then** the resources on the event type stay until the host removes them; only the copies on individual bookings expire.

---

### Edge Cases

- **Same upload referenced twice.** An upload made during booking can be attached to exactly one booking, once. A second submission that references it is refused.
- **Upload made for one event type, submitted to another.** An upload is tied to the booking form it was made for and cannot be attached to a booking of a different event type.
- **Recurring bookings.** One submission creates several occurrences. Files are stored once for the series, are listed from each occurrence's booking page, and expire relative to the last occurrence.
- **Rescheduling.** A reschedule replaces the original booking. Files move to the new booking with their numbers and must not be deleted by the cancelled-booking rule applied to the original.
- **Booking abandoned before payment.** Attendee files on a booking that is never paid expire by the normal rules; resources are never released (Story 5).
- **Booking or user deleted.** When a booking, an event type or a host's account is deleted, the stored content of the affected files is deleted too, not only the list entries.
- **Replace or remove racing with a download or with retention.** A viewer gets either the complete old content or the complete new content, never a mixture; a file removed mid-download does not leave stored content behind.
- **Link that changes destination.** A link that is public when checked but redirects, or resolves differently, when fetched is still held to the destination rules at the moment of fetching (Story 4, scenario 4).
- **Link that never finishes.** An import stops after 60 seconds or at the size limit and is marked "Couldn't fetch".
- **Retry of a failed link.** The attendee can remove the failed entry and add the link or an upload again before the start time; a failed entry counts toward the limit until removed.
- **File name problems.** Very long names, names with path separators, control characters, or names that differ only by case are stored safely and displayed as text; the name never determines where or how the content is stored.
- **Extension and content disagree.** A file named `.pdf` or `.png` that is really a web page or script is never displayed as a page (Story 2, scenario 6).
- **Bare booking link on a seated booking.** A visitor with the booking link but no seat link sees the resources (once released) and no seat's files.
- **Feature switched off after use.** New uploads, links, changes and reuse are refused and the Files card is hidden; hosts can still open and remove existing files; retention keeps running.
- **Upload flood.** Uploads made before booking are unauthenticated by nature; volume per visitor and per event type is limited so that one visitor cannot fill the instance's storage.
- **Number sequence gaps.** File numbers are never reused, even after deletion.

## Requirements *(mandatory)*

### Functional Requirements

**Attachments question**

- **FR-001**: Hosts MUST be able to add an Attachments question to an event type's booking form with a label, a required/optional setting, a maximum number of files from 1 to 5 (default 3), and an "Allow links" setting (default on).
- **FR-002**: The Attachments question MUST work on every kind of event type: personal, collective, round-robin, seated, recurring, paid, and requires-confirmation.
- **FR-003**: The system MUST enforce the question's settings (required, maximum files, links allowed) when the booking is submitted, regardless of what the booking page displayed.

**Accepted files and fidelity**

- **FR-004**: The system MUST accept PDF, DOC/DOCX, XLS/XLSX, PPT/PPTX, TXT, CSV, PNG, JPEG, GIF, WebP, HEIC, SVG and ZIP files, recognised by file extension, and MUST refuse every other type. The same rule applies to uploads, link imports, replacements and event type resources.
- **FR-005**: The system MUST refuse any file larger than the per-file size limit, which is 25 MB unless the operator sets a different value. The limit applies to uploads, link imports, replacements and resources, and is enforced on the amount of data actually received.
- **FR-006**: Files MUST be stored and returned byte-for-byte as received, with no conversion, resizing, compression or re-encoding.
- **FR-007**: File names MUST be kept for display and download but MUST be treated as untrusted text everywhere they appear (app, emails, calendar descriptions, webhook payloads, download prompts). A file name MUST NOT influence where content is stored or how it is interpreted beyond the extension rule in FR-004.

**Uploading before submitting**

- **FR-008**: Each file MUST start uploading when the attendee selects it and yield a reference that the booking submission carries. References MUST be unguessable.
- **FR-009**: An uploaded-but-unattached file MUST be attachable only once, only to a booking of the event type it was uploaded for, and MUST NOT be openable, listable or reusable by anyone until it is attached.
- **FR-010**: Uploaded files not attached to a booking within 24 hours MUST be deleted, including their stored content.
- **FR-011**: Uploads before booking MUST only be accepted for event types that currently have an Attachments question, and MUST be rate-limited per visitor and per event type.

**Adding from a link**

- **FR-012**: When links are allowed, an attendee MUST be able to paste a web link instead of uploading. The booking MUST be created without waiting for the download, and the system MUST then download the file and store its own copy on the booking.
- **FR-013**: Share links from Google Drive, Dropbox, OneDrive and Box MUST be converted to their direct-download form. Other links are fetched as given and redirects are followed.
- **FR-014**: Link imports MUST only use web (http/https) addresses and MUST NOT contact the instance itself, loopback addresses, private or link-local network ranges, or cloud infrastructure metadata services. This check MUST be applied to the address actually connected to, for the first request and for every redirect. Operators MAY explicitly list internal hosts that links are allowed to reach; nothing internal is reachable by default.
- **FR-015**: The imported file's name MUST come from the response's file-name information, or failing that the last part of the link's path. The imported file MUST pass the same type and size rules as an upload (FR-004, FR-005); a response that is a web page rather than a file MUST be treated as a failure.
- **FR-016**: A link import MUST stop after 60 seconds or when the size limit is exceeded.
- **FR-017**: If a link cannot be imported, the booking MUST be unaffected and the Files card MUST show the entry as "Couldn't fetch" with a reason chosen from a fixed set of cal.diy messages (for example: not found, permission needed, not a file, too large, type not accepted, timed out, address not allowed). Text, headers or body content returned by the remote server MUST NOT be shown to attendees or hosts or included in webhooks.
- **FR-018**: The pasted link MUST be visible only to the booking's hosts and the person who pasted it, and MUST NOT be written in full to operational logs (the host name of the link, the outcome and the duration are logged).

**File numbers and opening files**

- **FR-019**: Every stored file MUST get a short number (`F-<n>`) from one instance-wide sequence. Numbers are never reused. A replaced file keeps its number; a reused copy gets a new one.
- **FR-020**: File numbers MUST appear on the booking page, in the host's booking details, in emails and in the calendar event description.
- **FR-021**: A file number on its own MUST NOT grant any access. A file's content or details MUST be returned only when the requester is (a) a signed-in organizer or assigned host of the booking the file is on, or (b) presenting the booking link (or, for seated bookings, the seat link) of the booking the file is on, subject to FR-024, FR-031 and FR-037.
- **FR-022**: Every refusal to open, change or reuse a file MUST be indistinguishable from the response for a file number that does not exist.
- **FR-023**: Opening a file MUST display it in the browser for file types that are safe to display (PDF and the accepted raster image types) and MUST otherwise offer it for saving. In all cases, file content MUST NOT be able to run scripts or act with the viewer's cal.diy session, and how a file is presented MUST be decided by the system from the file's accepted type, not by information supplied by the uploader or by a remote server. The bytes delivered MUST still be exactly the bytes stored (FR-006). The content type reported at upload or import is kept as descriptive information only.

**Files card (booking page)**

- **FR-024**: The booking page MUST show a Files card listing the files the visitor is allowed to see with name, size, number and who added each, with Open and Download. For non-seated bookings this is all files on the booking; for seated bookings see FR-037.
- **FR-025**: Until the booking's start time, and only while the booking is not cancelled or rejected, a visitor with the booking link MUST be able to Add a file (up to the question's limit of attendee-added files), Replace an attendee-added file (keeping its number) and Remove an attendee-added file.
- **FR-026**: Visitors using a booking link MUST NOT be able to replace or remove event type resources, and resources MUST NOT count toward the question's limit.
- **FR-027**: The recorded uploader name and email of a file added through a booking link MUST be taken from the booking (the booker, or the seat's attendee), never from information supplied with the upload.
- **FR-028**: Replacing or removing a file MUST delete the previous stored content.

**Reuse by number**

- **FR-029**: An attendee MUST be able to attach a copy of a file they uploaded on an earlier booking, with any host on the instance, by entering its number on a new booking. The copy gets a new number and is independent of the original.
- **FR-030**: Reuse MUST succeed only when the email address recorded on the earlier file matches the attendee email on the new booking **and** the requester has proven control of that email address in the course of the reuse (see Assumptions). An email address typed into a booking form is not proof.
- **FR-031**: Only files originally uploaded or imported by an attendee MUST be reusable; event type resources and files not in a ready state are not. Reuse attempts MUST be rate-limited and MUST return one neutral result for every kind of failure (FR-022).

**Host management**

- **FR-032**: The booking's organizer and any host assigned to the booking's event type MUST be able to list, open, download and remove every file on the booking. No other signed-in user may, whatever their role on the instance.
- **FR-033**: The bookings list MUST show a paperclip and a file count on bookings that have files.

**Event type resources**

- **FR-034**: People permitted to edit an event type MUST be able to add and remove up to 5 resource files on it, under the same type and size rules as attendee files. Nobody else may view or change the resource list.
- **FR-035**: When a booking is created, the event type's current resources MUST be copied onto the booking as files with their own numbers, attributed to the event type's owner. Later changes to the event type's resources MUST NOT alter earlier bookings.
- **FR-036**: Resources on a booking MUST be visible and openable to booking-link visitors, and included in attendee emails, only while the booking is confirmed and, for paid event types, paid. They MUST NOT be available while the booking awaits payment or host confirmation, nor after it is cancelled or rejected. Hosts see them at all times.

**Seated events**

- **FR-037**: On a seated booking each seat MUST be able to attach files up to the question's limit, counted per seat. Each file MUST be recorded against the seat that added it. A seat attendee MUST be able to see, open, replace, remove and count toward their limit only their own seat's files, plus view the resources (FR-036). Other seats' files, and the names and emails of the people who added them, MUST NOT be visible to them. Hosts see all seats' files together.
- **FR-038**: When a seat is cancelled, its files MUST stop being changeable and MUST expire under the cancelled-booking rule (FR-044).

**Emails, calendar events and webhooks**

- **FR-039**: The attendee's and host's booking confirmation emails MUST list each file the recipient is allowed to see (number, name, size, Open link). Reschedule emails MUST repeat the list. For bookings with pasted links, sending waits for the imports to finish or 90 seconds, whichever is first; other bookings are not delayed.
- **FR-040**: The calendar event description MUST list file numbers and names, and nothing else about the files. Files are not uploaded to calendar providers.
- **FR-041**: Booking-created and booking-rescheduled webhook payloads MUST include each file's number, name, size, content type and link. A new "booking attachments changed" webhook event MUST be available and sent with the current file list whenever a file is added, replaced, removed, reused, or finishes importing.
- **FR-042**: When a booking is rescheduled, its files MUST remain attached to the rescheduled booking with the same numbers.

**Retention and deletion**

- **FR-043**: Files MUST be deleted 90 days after the booking's end time (for a recurring series, the end of the last occurrence).
- **FR-044**: Files MUST be deleted 30 days after a booking is cancelled or rejected, except where the cancellation is the result of a reschedule (FR-042).
- **FR-045**: Event type resources MUST remain until someone permitted to edit the event type removes them, or the event type is deleted.
- **FR-046**: Every deletion (by attendee, host, administrator, retention, replacement, or deletion of the booking, event type or account) MUST remove the stored content as well as the listing. Retention MUST run at least daily.

**Administration**

- **FR-047**: Instance administrators MUST have a Storage section when editing a user, showing total attachment storage for bookings that user organizes and a list of those files (number, name, size, booking date) with a Delete action, plus the instance-wide total.
- **FR-048**: Being an instance administrator MUST NOT, by itself or through administrative impersonation of another user, allow opening or downloading the content of attendee files. The Storage section MUST NOT offer Open or Download.
- **FR-049**: The feature MUST be controlled by an instance-wide switch that administrators toggle, off by default until GA. When off, uploads, link imports, changes and reuse are refused and attendee-facing surfaces are hidden; hosts can still open and remove existing files and retention continues.
- **FR-050**: Operators MUST be able to set the per-file size limit, choose between storing file content alongside the instance's own data (default, no extra setup) or in operator-provided object storage, and list internal hosts allowed as link sources (FR-014). Storage credentials MUST never be exposed to users, logs or webhook payloads.

**Activity history and measurement**

- **FR-051**: "File added", "File replaced", "File removed" and "File reused" MUST be recorded in the booking's existing activity history with who did it. The record MUST distinguish a signed-in host, an administrator, the automatic retention process, and an unauthenticated booking-link or seat-link holder; for link holders the recorded identity is the booking's or seat's attendee, marked as not verified by sign-in.
- **FR-052**: The system MUST make it possible to measure: event types with an Attachments question or resources, bookings with at least one file, resource opens, link import success rate by link host name, and median import time.

### Key Entities *(include if feature involves data)*

- **Booking file (attachment)**: One file on one booking. Has an instance-wide file number, a name, a size, the content type reported when it arrived, where it came from (upload, link, reuse of an earlier file, or event type resource), the original link if it came from one, who added it (name and email taken from the booking), which seat it belongs to on seated bookings, a state (ready, awaiting import, failed) and, when failed, a reason from the fixed set. Before it is attached to a booking it exists only as a pending upload tied to an event type and identified by an unguessable reference.
- **Event type resource**: A file a host attaches to an event type (up to 5), with name, size and type. It is the master copy; each booking gets its own copy as a booking file.
- **Stored content**: The exact bytes of a file, kept either with the instance's own data or in operator-provided object storage. Each booking file and resource refers to exactly one piece of stored content; content is deleted when the last thing referring to it is deleted.
- **Attachments question**: A booking-form question on an event type with label, required flag, maximum files (1–5) and "Allow links".
- **Booking, seat, event type, host, attendee**: Existing concepts. A booking file belongs to exactly one booking (and, on seated bookings, one seat); a resource belongs to exactly one event type.
- **Activity history entry**: An existing per-booking record, extended with the four file actions and the kind of actor.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An attendee can select a file and confirm a booking without the confirmation step waiting on the upload for files up to the size limit on a typical home connection; at least 95% of bookings with files complete on the first attempt.
- **SC-002**: A host can go from the bookings list to viewing an attendee's file in two actions or fewer.
- **SC-003**: 100% of files opened or downloaded are byte-identical to what was uploaded or imported.
- **SC-004**: At least 90% of imports from public share links on the supported file hosts succeed, and at least 90% of failures show a reason the attendee can act on.
- **SC-005**: For bookings with pasted links, confirmation emails are sent within 90 seconds of booking; for all other bookings, sending time is unchanged from today.
- **SC-006**: Within 60 days of GA, at least 20% of active event types use an Attachments question or resources.
- **SC-007**: Within 60 days of GA, the rate of "please send your file" follow-up emails on the recruiting design partner's interview bookings falls from 31% to below 5%, and support threads tagged `attachments` fall by 70%.
- **SC-008**: In access testing, 0 files can be opened, listed, changed or copied by: a person holding only a file number; a person holding a different booking's link; a seat attendee targeting another seat's files; a signed-in user who is not a host of the booking; an instance administrator; or a person who typed someone else's email address without being able to receive its mail.
- **SC-009**: In testing, 0 link imports reach the instance itself, the operator's internal network (unless explicitly allowed by the operator) or cloud infrastructure services, including via redirects.
- **SC-010**: In testing, 0 uploaded or imported files of any accepted type can run active content in a viewer's signed-in cal.diy session when opened.
- **SC-011**: 100% of files are gone, including stored content, within one day after their retention period ends, and no uploaded-but-unattached file outlives 24 hours by more than one day.
- **SC-012**: Resources are never obtainable from a booking that is unpaid, pending confirmation, rejected or cancelled.

## Assumptions

### Decisions that depart from, or tighten, the PRD

Nobody was available to answer questions, so each of these was decided here. They are listed first because they change behaviour the PRD described and should be confirmed by the PM and eng lead before planning is finalised.

- **Opening files safely (PRD FR-2, FR-7).** The PRD stores whatever content type the uploader's browser or a remote server reports and plays it back when the file is shown inside the app's own address. Combined with SVG being accepted and types being recognised only by extension, that would let anyone who can attach a file run script in a host's signed-in session. This spec keeps byte-for-byte delivery (G5) and in-browser viewing for PDFs and raster images, but has the system decide presentation from the accepted type and requires that no file content can act within cal.diy (FR-023). SVGs and Office files are still delivered unaltered; they are saved rather than rendered as a live page.
- **Link destinations (PRD FR-5).** The PRD applies webhook-address rules to pasted links. In this repository those rules permit internal and plain-http addresses on self-hosted instances, which is acceptable for webhooks that signed-in users configure but not for links pasted by anonymous visitors whose results are then stored and shown back to them. Links are therefore limited to public web addresses, checked at every redirect, with an operator-managed allow-list for internal file servers such as a studio's own Nextcloud (FR-014, FR-050).
- **Failure messages (PRD FR-5, §6.2).** The PRD shows the remote server's status and message. That would relay arbitrary remote content to the Files card. Fixed cal.diy reasons are shown instead (FR-017).
- **Reuse by number (PRD FR-9).** The PRD authorises reuse when a typed email matches. Attendee emails are not verified and file numbers are sequential, so anyone could book under a victim's address and copy that person's files. Reuse additionally requires proof of control of the email address (FR-030). Assumed mechanism: a one-time code or confirmation link sent to that address, valid briefly, required once per booking; planning may choose an equivalent proof.
- **Seated events (PRD FR-8, FR-12, §6.3, §7).** The PRD lets anyone with the shared booking link see, replace and remove all files and see every uploader's name and email. On a 40-seat session that exposes every candidate's resume and contact details to the others and lets them tamper with each other's files. Files are recorded per seat and seat attendees see and change only their own (FR-037). This requires recording the seat on each file, which the PRD's data model omitted. Hosts still see one folder per session.
- **Files must belong to the presented booking (PRD FR-7).** The PRD's file link carries a booking link but does not say the two must match, and says hosts open files "from their signed-in session" without saying which hosts. FR-021 and FR-032 make both explicit.
- **Resources on unpaid, pending, rejected or cancelled bookings (PRD FR-11, §6.2).** The PRD copies resources onto the booking at creation and says paid and requires-confirmation bookings need nothing special. Because a paid booking exists before payment, that would hand out paid material for free. Resources are released to the attendee only once the booking is confirmed and paid (FR-036). "The first email the attendee receives" is read as the confirmation email.
- **Attendees cannot change resources (PRD FR-8, FR-11).** "They then behave like any other file" is read as applying to display, numbering, emails and webhooks, not to Replace and Remove by link holders (FR-026).
- **Administrators do not open files (PRD FR-16 vs G4).** FR-16 has each file in the Storage section "opening the file", which contradicts G4 and the promise to the legal-clinic partner. G4 wins: administrators see number, name, size and date and can delete, but cannot open, including through impersonation (FR-048). File names remain visible to administrators as the PRD lists them; names can themselves be sensitive, and hiding them is a cheap follow-up if the partner asks.
- **Link logging (PRD §11).** Share links are effectively passwords to the file. Only the link's host name is logged (FR-018).
- **Uploads before booking (PRD FR-4).** The PRD's upload step is open to anyone. Unguessable references, single use, event-type binding, no access before attachment and rate limits were added (FR-008 to FR-011).

### Resolved open questions from the PRD

- HEIC previews for hosts: not in this release; HEIC files are downloadable as sent.
- The 5-file maximum is not raised for seated events; it applies per seat.
- Retention periods are instance-wide and fixed at 90 and 30 days in this release; per-event-type retention is deferred pending the design partner's data-protection review.
- Video-conference meeting descriptions carry whatever the calendar event description carries (numbers and names, no links).

### Other assumptions

- An event type has at most one Attachments question; the form builder prevents adding a second.
- For non-seated bookings, anyone holding the booking link (the booker and any guests who received it) can see and, until the start time, change attendee-added files, consistent with how the same link already allows rescheduling and cancelling. Files added through the link are attributed to the booker.
- "Host assigned to the booking's event type" follows the PRD: on round-robin and collective event types this includes assigned hosts who are not attending the particular booking. Team or organization administrators who are not assigned hosts get no file access from this feature.
- For team event types, which have no single owner, resources are managed by whoever may edit the event type and are attributed on bookings to the team's name.
- A recurring series stores its files once, visible from each occurrence in that series.
- No email is sent when files change after booking; hosts learn of changes through the booking details, the activity history and the "attachments changed" webhook.
- The webhook file link is the attendee-style link. Webhook payloads already carry the booking's identifier, so this does not widen what a subscriber can do.
- Files are not scanned for malware in this release; hosts should treat attachments as they would email attachments. ZIP contents are not inspected.
- Rate-limit thresholds, the exact fixed set of failure reasons and the mechanism for proving email control are left to planning.
- Out of scope, as in the PRD: in-browser editing or annotation, e-signature flows, attachments through API v2 and platform atoms, attachments on Routing Forms, and per-user storage quotas.
- Dependencies: the existing booking form builder, booking creation and rescheduling flows, seats, booking emails, calendar event creation, webhooks, the booking activity history, the instance feature switches, the background job runner, and the admin user editor.
