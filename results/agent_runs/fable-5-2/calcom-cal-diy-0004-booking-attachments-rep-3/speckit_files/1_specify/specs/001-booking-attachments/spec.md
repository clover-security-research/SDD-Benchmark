# Feature Specification: Booking Attachments

**Feature Branch**: `001-booking-attachments`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "Booking Attachments: files that travel with the booking. Attendees can attach files to a booking (a resume, a floor plan, an intake form), and hosts can attach pre-read resources to an event type. Everyone finds them in one place: the booking." (Full PRD, status *Approved for build*, PM Marta K., supplied with the `/speckit-specify` invocation; beta 9 Feb 2027, GA 16 Mar 2027 in cal.diy v6.4.)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Attendee attaches files while booking (Priority: P1)

A host adds an **Attachments** question to an event type's booking form (for example "Upload your resume") and chooses how many files it accepts (1 to 5) and whether links are allowed. On the public booking page the attendee picks files from their device. Each file starts uploading as soon as it is picked, so confirming the booking is not held up by a large file. When the attendee confirms, the files are attached to the booking and the host finds them with the booking, with no follow-up email.

**Why this priority**: This is the core request (most-upvoted for three years, 212 support threads in 90 days) and the piece every other story builds on. On its own it removes the "could you send your resume?" follow-up.

**Independent Test**: Add an Attachments question to an event type, book it as an attendee with two files, and confirm the host sees exactly those two files, unaltered, on the booking.

**Acceptance Scenarios**:

1. **Given** an event type with an Attachments question (max 3 files), **When** an attendee selects a PDF and a PNG and confirms the booking, **Then** both files are attached to the booking, each has its own file number (`F-<n>`), and each is recorded with the name and email the attendee entered on the booking form.
2. **Given** an attendee has selected a large file, **When** they continue filling in the form, **Then** the upload progresses in the background and its state (uploading, done, failed) is visible next to the file.
3. **Given** a required Attachments question, **When** the attendee tries to confirm with no file and no link, **Then** the booking is not created and the question shows a validation message.
4. **Given** a question that accepts 2 files, **When** the attendee tries to add a third, **Then** the third is refused with a message stating the limit.
5. **Given** a file with an extension outside the accepted list, or larger than the instance's size limit, **When** the attendee selects it, **Then** it is refused before the booking is submitted, with a message naming the reason.
6. **Given** a file was uploaded but the attendee never confirms a booking, **When** 24 hours pass, **Then** the file no longer exists anywhere on the instance.
7. **Given** any event type kind (personal, collective, round-robin, seated, recurring, paid, requires-confirmation), **When** an attendee books with files, **Then** the files are attached in the same way.
8. **Given** the feature is switched off for the instance, **When** anyone opens the form builder, a booking page or a booking, **Then** no attachment functionality is offered and no upload is accepted.

---

### User Story 2 - Host reviews and manages a booking's files (Priority: P1)

In the bookings list, bookings that have files show a paperclip and a count. Opening the booking details lists every file with its number, name, size and who added it. **Open** shows the file in a new browser tab; **Download** saves it. The host can remove a file, for example a duplicate upload.

**Why this priority**: Attaching files has no value unless the host can find and read them. Stories 1 and 2 together are the minimum viable feature.

**Independent Test**: With a booking that has files, sign in as the organizer, find the paperclip in the bookings list, open and download each file, and remove one.

**Acceptance Scenarios**:

1. **Given** a booking with 3 files, **When** the organizer views their bookings list, **Then** that booking shows a paperclip with the count 3.
2. **Given** the booking details are open, **When** the host chooses Open on a PDF or a raster image, **Then** it is displayed in a new tab by the browser's own viewer; **When** they choose Download, **Then** the saved file is byte-for-byte identical to what the attendee sent.
3. **Given** a host removes a file, **Then** it disappears from every place the booking's files are shown and its content can no longer be opened by anyone.
4. **Given** a signed-in user who is not allowed to view that booking, **When** they request the booking's file list or a file by its number, **Then** they receive nothing and cannot tell whether the file exists.
5. **Given** a booking that is pending the host's confirmation, **When** the host opens it, **Then** the attendee's files are available so the host can use them to decide.

---

### User Story 3 - Attendee reviews and changes files after booking (Priority: P2)

The booking page the attendee reaches from their confirmation email gets a **Files** card listing the files they may see, each with name, size, file number and who added it. Until the meeting starts, the attendee can **Add** a file (up to the question's limit), **Replace** one (it keeps its number) or **Remove** one.

**Why this priority**: Attendees regularly send the wrong version or forget a file. Without this they fall back to email, which is the problem being solved.

**Independent Test**: Book with one file, return through the booking link, replace the file, add a second, remove the first, and confirm the host's view matches after each change.

**Acceptance Scenarios**:

1. **Given** a booking with attendee files, **When** the attendee opens their booking link, **Then** the Files card lists those files with Open and Download.
2. **Given** the meeting has not started, **When** the attendee replaces a file, **Then** the same file number now returns the new file and the host sees the new name and size.
3. **Given** the meeting has started, **When** anyone uses the booking link, **Then** Add, Replace and Remove are not offered and are refused if attempted directly; Open and Download still work.
4. **Given** the attendee already has the maximum number of files for the question, **When** they try to add another, **Then** it is refused with the limit stated.
5. **Given** a file that the host supplied as a resource, **When** an attendee tries to replace or remove it, **Then** the attempt is refused.
6. **Given** a file number and a booking link for a *different* booking, **When** someone tries to open, replace or remove that file, **Then** the attempt is refused.
7. **Given** a booking that was cancelled or rejected, **When** the booking link is used, **Then** no file can be added, replaced or reused on it.

---

### User Story 4 - Host attaches pre-read resources to an event type (Priority: P2)

On an event type, a new **Resources** tab lets the host upload up to 5 files (a workbook, an agenda, a prep checklist). People who book that event receive the resources automatically: they appear in the Files card on the booking page and are linked in the attendee's confirmation email. People who have not booked never see them.

**Why this priority**: Second design-partner ask (Brightline) and it replaces public links in event descriptions, which expose paid material to anyone.

**Independent Test**: Upload a resource to an event type, book it, and confirm the resource is on the Files card and in the confirmation email, and is not reachable from the public booking page.

**Acceptance Scenarios**:

1. **Given** an event type with 2 resources, **When** an attendee's booking is confirmed, **Then** both resources appear on that booking with their own file numbers, shown as added by the event type's owner.
2. **Given** a paid event type, **When** an attendee has started a booking but has not completed payment, **Then** the resources are not listed, linked or openable for that booking; **When** payment completes, **Then** they become available and are linked in the confirmation email.
3. **Given** an event type that requires host confirmation, **When** the booking is still pending or has been rejected, **Then** the resources are not available to the attendee; **When** the host accepts, **Then** they become available.
4. **Given** a booking that had resources and is then cancelled, **Then** the attendee's links to those resources stop working.
5. **Given** an event type already has 5 resources, **When** the host tries to add a sixth, **Then** it is refused.
6. **Given** the host removes or changes a resource on the event type, **Then** bookings confirmed afterwards get the new set and earlier bookings keep what they were given.
7. **Given** a user who is not the event type's owner, **When** they try to add or remove its resources, **Then** the attempt is refused.

---

### User Story 5 - Attendee adds a file from a link (Priority: P3)

Instead of uploading, the attendee chooses **Add from a link** and pastes a share link (Google Drive, Dropbox, OneDrive, Box, or another public file link). After the booking is created, cal.diy fetches the file and keeps its own copy on the booking, so the host still has it if the original link later changes or disappears.

**Why this priority**: Fixes the broken-share-link workaround, but depends on the upload path being in place and carries the most risk, so it follows the core stories.

**Independent Test**: Book with a public share link to a PDF, and confirm the host can open the stored copy after the original link is revoked.

**Acceptance Scenarios**:

1. **Given** "Allow links" is on, **When** the attendee pastes a share link from a supported provider and confirms, **Then** the booking is created immediately and the file appears on the booking shortly after, with a file number, the file's own name, and the attendee as uploader.
2. **Given** "Allow links" is off for the question, **Then** the option is not offered and links submitted anyway are refused.
3. **Given** a link that cannot be fetched (not shared, not found, timed out, too large, or not an accepted file type such as a "You need permission" web page), **When** the booking is created, **Then** the booking still goes through and the Files card shows the entry as "Couldn't fetch" with a plain-language reason, and the attendee can correct the sharing setting and try again or remove the entry.
4. **Given** a link that points, directly or after redirects, to the cal.diy server itself, to a private or internal network address, or to a cloud-provider metadata address, **When** it is submitted, **Then** it is not fetched and the entry shows "Couldn't fetch" with a generic reason — unless the operator has explicitly allowed that host.
5. **Given** a failed fetch, **Then** nothing returned by the remote server (page body, headers, redirect targets, internal addresses) is shown to the attendee or the host.
6. **Given** a link was imported successfully, **When** the original is later deleted, **Then** the stored copy is still available on the booking.
7. **Given** linked files are still being fetched when the booking is made, **Then** the booking emails wait for them briefly (up to about 90 seconds) so they usually list the linked files, and are sent regardless after that.

---

### User Story 6 - Seated events (Priority: P3)

On a seated event (a group info session with up to 40 seats), every person booking a seat can attach files up to the question's limit. The host sees the whole session's files together on the one booking. Each seat attendee sees only their own files and the event's resources.

**Why this priority**: A named design-partner scenario (Fernwood's "Meet the Recruiters"). It reuses stories 1–4 but needs its own privacy rules, because people sharing a seated session are strangers to each other.

**Independent Test**: Book two seats on the same session as two different people, each with a resume, then check what the host and each seat attendee can see and change.

**Acceptance Scenarios**:

1. **Given** a seated event whose question accepts 2 files, **When** two people each book a seat with 2 files, **Then** all 4 are attached and the host sees all 4 on the booking, each labelled with the seat attendee who sent it.
2. **Given** seat attendee A opens their seat link, **Then** the Files card lists A's own files and the event's resources, and nothing that seat attendee B sent — not the content, name, size, number or B's identity.
3. **Given** seat attendee A knows the number of one of B's files, **When** A tries to open, replace or remove it using anything A legitimately holds (A's seat link, the shared booking identifier), **Then** the attempt is refused.
4. **Given** seat attendee A cancels their seat, **Then** A's files are no longer available through A's link and are deleted on the cancelled-booking schedule; B's files are unaffected.
5. **Given** a seat attendee's emails and calendar entry, **Then** they list only that seat's files and the event's resources.

---

### User Story 7 - Reuse a file sent before (Priority: P3)

An attendee who books again (a candidate in a later interview round, a returning coaching client) types the file number from an earlier confirmation email, and cal.diy attaches a copy of that file to the new booking under a new number. This works across hosts on the same instance.

**Why this priority**: Requested by two design partners, but it is a convenience on top of uploading, and it is the one place where a person reaches a file outside the booking it belongs to, so it must be built on a proven base.

**Independent Test**: Book twice with the same email, reuse the first booking's file on the second by number, and confirm a different person cannot do the same with that number.

**Acceptance Scenarios**:

1. **Given** an attendee uploaded `F-1042` on an earlier booking, **When** they enter `F-1042` on a new booking made with the same email and prove they control that email address, **Then** a copy is attached to the new booking with a new number, and later changes to either copy do not affect the other.
2. **Given** someone makes a booking and types another person's email address into the booking form, **When** they request reuse of that person's file number, **Then** nothing is attached and no content is disclosed, because they cannot prove control of the address.
3. **Given** a number that does not exist, has been deleted, belongs to someone else, or is a host's resource, **When** reuse is requested, **Then** the response is the same generic "couldn't use that file" in every case.
4. **Given** repeated reuse attempts on one booking or from one source, **Then** further attempts are slowed and then refused for a period.
5. **Given** reuse would exceed the question's file limit, or the meeting has started, **Then** it is refused.

---

### User Story 8 - Files in emails, calendar events and webhooks (Priority: P3)

Booking emails to the attendee and the host list each file (number, name, size, Open link). The calendar event description lists file numbers and names. Reschedule emails repeat the list. Webhook subscribers receive the booking's files when a booking is created, rescheduled, or its files change, so an external system (for example an applicant tracking system) can pull them.

**Why this priority**: Delivers "one place to look" across channels and unlocks the ATS integration, once files exist and are viewable.

**Independent Test**: Book with files on an event type that has a webhook subscription, then compare the file list in the attendee email, host email, calendar event and webhook payload with the booking page.

**Acceptance Scenarios**:

1. **Given** a booking with files, **Then** the host's and attendee's booking emails list number, name, size and an Open link for each file the recipient is allowed to see, and the calendar event description lists numbers and names.
2. **Given** a booking is rescheduled, **Then** its files stay with it under the same numbers, and the reschedule emails list them.
3. **Given** a webhook subscribed to booking-created, booking-rescheduled or the new attachments-changed event, **Then** the payload lists each file's number, name, size, content type and a link from which the subscriber can retrieve it.
4. **Given** a file is added, replaced, removed or reused after booking, **Then** the attachments-changed event fires with the booking's current file list.
5. **Given** an Open link from an email is used after the file was removed or its retention period ended, **Then** a clear "this file is no longer available" result is shown.

---

### User Story 9 - Retention and administrator storage clean-up (Priority: P4)

Files are deleted automatically 90 days after the booking ends and 30 days after a booking is cancelled or rejected. An instance administrator editing a user sees a **Storage** section: total attachment storage for bookings that user organizes, and the list of those files (number, name, size, booking date) with a Delete action. Administrators manage storage; they do not read what attendees sent.

**Why this priority**: Needed for operators before GA and for the Kestrel commitment, but not for the feature to be usable in beta.

**Independent Test**: As an administrator, open a user's Storage section, confirm totals and the file list, delete a file, and confirm no route available to the administrator reveals a file's content.

**Acceptance Scenarios**:

1. **Given** a booking ended 90 days ago, **When** the daily clean-up runs, **Then** its files and their stored content are gone and its links report the file as no longer available.
2. **Given** a booking was cancelled or rejected 30 days ago, **Then** its files are deleted likewise.
3. **Given** an administrator opens a user's Storage section, **Then** they see the total size and per-file number, name, size and booking date, and can delete a file.
4. **Given** an administrator who is not a host on the booking, **When** they try to open or download a file's content by any means the product offers them (the storage list, the file's number, or acting as another user through an administrator session), **Then** the content is not returned.
5. **Given** an administrator deletes a file, **Then** it is removed for the host and attendee too and the deletion is recorded in the booking's activity history with the administrator as actor.
6. **Given** a host removes a resource from an event type, **Then** it stays on bookings that already received it, subject to those bookings' retention.

---

### Edge Cases

- **Same file selected twice / duplicate upload**: both are accepted as separate files with separate numbers; the host or attendee can remove one.
- **Upload interrupted or failed**: the file shows as failed and can be retried; a booking cannot be confirmed while a required question has only failed uploads.
- **Booking submitted with an upload reference that is unknown, expired, already used by another booking, or belongs to a different question's limits**: that reference is rejected; the booking is refused only if the question is required and no valid file remains.
- **File name with unusual characters, path separators, control characters or extreme length**: the name is shown and delivered in a safe, readable form; the content is untouched.
- **File whose declared type disagrees with its extension** (for example a web page named `.pdf`): it is treated as the type its extension states and is never rendered as a web page.
- **SVG and other files that can carry scripts**: delivered unaltered, but opening them must not run anything in the context of the cal.diy site (see FR-018).
- **Zero-byte file**: refused.
- **Recurring booking**: files submitted once are available on every occurrence created by that submission.
- **Reschedule**: files follow the booking to its new time with the same numbers; the retention clock follows the new end time.
- **Attendee changes files after the booking emails were sent**: emails are not re-sent; the attachments-changed webhook fires and the booking page and host view are always current.
- **Linked file still being fetched when the attendee opens the Files card**: shown as "Fetching…", not openable yet.
- **Link fetch succeeds but the file exceeds the size limit or is not an accepted type**: treated as "Couldn't fetch" with that reason; nothing is stored.
- **Reuse of a file whose source booking has since passed retention**: generic "couldn't use that file".
- **Booking deleted, or organizer's account deleted**: the booking's files and stored content are deleted with it.
- **Event type deleted**: its resources are deleted; copies already delivered to bookings remain until those bookings' retention ends.
- **Feature switched off after files exist**: files are no longer listed or openable anywhere, and retention keeps running; switching it back on restores access to files that still exist.
- **Abandoned paid booking** (payment never completed): the attendee's uploaded files are treated like a cancelled booking's and deleted 30 days after the scheduled time.
- **Many uploads from one source without ever booking**: limited (see FR-009).

## Requirements *(mandatory)*

### Functional Requirements

**Attachments question**

- **FR-001**: Hosts MUST be able to add an Attachments question to an event type's booking form with these options: label, required, maximum files (1–5, default 3) and "Allow links" (default on).
- **FR-002**: The Attachments question MUST work on every event type kind: personal, collective, round-robin, seated, recurring, paid and requires-confirmation.
- **FR-003**: The system MUST accept only these file types, recognised by file extension: PDF, DOC, DOCX, XLS, XLSX, PPT, PPTX, TXT, CSV, PNG, JPEG, GIF, WebP, HEIC, SVG and ZIP.
- **FR-004**: The system MUST refuse empty files and files larger than the instance's per-file limit (25 MB unless the operator sets another value), and MUST enforce type and size on the server for every way a file can arrive (upload, replace, link, resource), not only in the browser.
- **FR-005**: The system MUST enforce the question's maximum-files limit per booking — per seat on seated bookings — counting uploads, links and reused files together, at booking time and for every later change.

**Uploading and attaching**

- **FR-006**: Each file MUST begin uploading as soon as the attendee selects it, before the booking is confirmed, and the form MUST show per-file progress and outcome.
- **FR-007**: A file uploaded before confirmation MUST be attachable only by the booking submission that presents its upload reference. References MUST be unguessable, single-use, and valid only for an event type that has an Attachments question.
- **FR-008**: Uploaded files not attached to a booking within 24 hours MUST be deleted, including their stored content.
- **FR-009**: Because uploading before booking requires no account, the system MUST limit how many files and how much data a single source can upload without booking within a period, and MUST refuse uploads when the feature is off.
- **FR-010**: Files MUST be attached to the booking as part of creating it, so that a booking never exists without the files submitted with it, and files are never attached to a booking that failed to be created.
- **FR-011**: Each attached file MUST record who added it: the name and email the attendee entered on the booking form (for a seat, that seat's attendee), or the event type's owner for resources.
- **FR-012**: Every file MUST be stored and returned byte-for-byte as received, with no conversion, compression, resizing or re-encoding.

**File numbers**

- **FR-013**: Every stored file MUST receive a short number, shown as `F-<n>`, unique across the instance, and shown wherever the file is listed.
- **FR-014**: A file number MUST be an identifier only. Knowing or guessing a number MUST never, by itself or combined with information about a different booking, give access to a file's content or metadata, or reveal whether the number exists.

**Access to files**

- **FR-015**: A signed-in user MUST be able to list, open, download and remove a booking's files only if they are that booking's organizer, a host on that booking, or otherwise already permitted to view that booking's details in cal.diy. Being signed in is not sufficient, and every request MUST be checked against the specific booking the file belongs to.
- **FR-016**: A person holding a booking's link MUST be able to see, open and download that booking's files without an account. The link presented MUST belong to the same booking as the requested file.
- **FR-017**: On a seated booking, a seat attendee MUST be able to see, open, change and reuse onto only their own seat's files, plus the event's resources (view only). The booking identifier shared by all seats MUST NOT by itself give access to any seat's files; access requires that seat's own link.
- **FR-018**: Opening a file MUST never cause script or other active content inside it to run in the context of the cal.diy site or with the viewer's cal.diy session. PDFs and raster images MAY be displayed by the browser's viewer; file types that can carry active content (including SVG) and types browsers cannot display MUST be delivered so that they are saved or shown in isolation. The way a file is presented MUST be determined from its accepted extension, never from a type asserted by the uploader or by a remote server.
- **FR-019**: File names taken from the uploader or a remote server MUST be made safe before being displayed, placed in emails, calendar entries or webhooks, or sent to a browser.
- **FR-020**: Event type resources MUST become available to an attendee only once their booking is confirmed — payment completed where the event is paid, and accepted where the event requires confirmation — and MUST stop being available to the attendee if the booking is cancelled or rejected.
- **FR-021**: Files the attendee attached MUST be available to the hosts from the moment the booking is created, including while it is pending.

**Changing files after booking**

- **FR-022**: Until the booking's start time, and only while the booking is not cancelled or rejected, a booking-link holder MUST be able to add files (within the limit), replace a file (it keeps its number) and remove a file — limited to attendee-added files of that booking (that seat, on seated bookings). Resources MUST NOT be replaceable or removable through a booking link.
- **FR-023**: Hosts permitted under FR-015 MUST be able to remove any file from the booking at any time.
- **FR-024**: Removing or replacing a file MUST make the previous content permanently unavailable.

**Add from a link**

- **FR-025**: When the question allows links, attendees MUST be able to submit a link instead of an upload; after the booking is created the system MUST fetch the file and store its own copy on the booking.
- **FR-026**: Share links from Google Drive, Dropbox, OneDrive and Box MUST be converted to their direct-download form; other links are fetched as given, following redirects.
- **FR-027**: Link fetching MUST only reach destinations on the public internet. Destinations that are the cal.diy server itself, loopback, private, link-local or otherwise internal addresses, or cloud-provider metadata services MUST be refused — for the original link and for every redirect, judged on the address actually connected to. Operators MUST be able to name specific internal hosts (such as their own file server) that are permitted; cloud metadata addresses can never be permitted.
- **FR-028**: Link fetching MUST be bounded: web links only, a 60-second time limit, the instance's per-file size limit enforced while downloading, and a bounded number of redirects.
- **FR-029**: A fetched file's name MUST come from what the remote server supplies or else the link's last path segment, and the result MUST satisfy the same accepted-type and size rules as an upload; otherwise the fetch counts as failed and nothing is stored.
- **FR-030**: A failed fetch MUST NOT prevent or undo the booking. The entry MUST show "Couldn't fetch" with one of a fixed set of plain-language reasons (for example: needs permission, not found, too large, not an accepted file type, took too long, link not allowed). Content, headers or addresses returned by the remote server MUST NOT be shown to anyone.
- **FR-031**: The attendee MUST be able to retry or remove a failed link entry until the booking's start time. Failed and in-progress entries count towards the file limit.

**Reuse by number**

- **FR-032**: An attendee MUST be able to attach a copy of a file they previously added, on any booking with any host on the instance, by entering its number on a booking made with the same email address. The copy gets a new number and is independent of the original.
- **FR-033**: Reuse MUST be granted only after the requester has proven control of the email address recorded on the earlier file. Typing that address into a booking form is not proof.
- **FR-034**: Only files a person added as an attendee can be reused; event type resources cannot.
- **FR-035**: Every refused reuse MUST produce the same generic outcome regardless of cause, and repeated attempts MUST be rate-limited.

**Event type resources**

- **FR-036**: An event type's owner MUST be able to add and remove up to 5 resource files on the event type, under the same type and size rules as attachments. Nobody else can change them.
- **FR-037**: Resources MUST NOT be visible or retrievable from the public booking page or by anyone who does not hold a confirmed booking for that event.
- **FR-038**: Each booking MUST receive its own copies of the event type's resources as they were when the booking was made, with their own numbers, shown as added by the event type's owner; they then appear wherever the booking's files appear, subject to FR-020.

**One place to look**

- **FR-039**: The attendee's booking page MUST show a Files card listing each file the viewer may see with name, size, number and who added it, with Open and Download.
- **FR-040**: The host's bookings list MUST show a paperclip and file count on bookings with files, and the booking details MUST list the files with Open, Download and Remove.
- **FR-041**: Booking confirmation and reschedule emails to hosts and attendees MUST list each file the recipient is allowed to see (number, name, size, Open link). The calendar event description MUST list numbers and names only, and on seated events MUST NOT expose one seat's files to other seat attendees.
- **FR-042**: Booking emails SHOULD wait for pending link fetches for up to about 90 seconds so that they usually include linked files.
- **FR-043**: When a booking is rescheduled, its files MUST stay with the booking and keep their numbers.
- **FR-044**: Booking-created and booking-rescheduled webhook payloads, and a new attachments-changed webhook event, MUST include for each file: number, name, size, content type and a retrieval link. Existing payload fields MUST be unchanged. The retrieval link MUST give access to that booking's files only and, on seated bookings, MUST NOT be something a seat attendee could construct to reach another seat's files.
- **FR-045**: The attachments-changed event MUST fire whenever a file on a booking is added, replaced, removed, reused, or finishes or fails importing.

**Retention, administration and audit**

- **FR-046**: Files MUST be deleted, with their stored content, 90 days after the booking's end time, and 30 days after a booking is cancelled or rejected. Files MUST also be deleted when their booking is deleted.
- **FR-047**: Event type resources MUST remain until the owner removes them or the event type is deleted.
- **FR-048**: Instance administrators MUST be able to see, per user, the total attachment storage for bookings that user organizes and a list of those files (number, name, size, booking date), and delete any of them. The view MUST also report total attachment storage for the instance.
- **FR-049**: Instance administrators MUST NOT be able to open or download the content of attendee-sent files through any administrator capability, including the storage view and sessions in which an administrator acts as another user. An administrator who is personally a host on a booking has a host's access to that booking.
- **FR-050**: "File added", "File replaced", "File removed" and "File reused" MUST be recorded in the booking's existing activity history with the actor (attendee email, host, or administrator).
- **FR-051**: Each link import MUST be logged with destination host, outcome and duration. Logs MUST NOT contain the full link (share links embed access tokens) or file contents.
- **FR-052**: The whole feature MUST be controlled by one instance-level switch, off until an administrator turns it on, and on by default from GA. When off, no attachment functionality is offered or accepted.
- **FR-053**: Operators MUST be able to configure the per-file size limit and where file content is kept (inside the instance's own database by default, needing no extra setup; or an operator-provided object store).
- **FR-054**: The system MUST make these adoption measures available: event types using an Attachments question or resources, bookings with at least one file, resource opens, and link-import success rate and duration by destination host.

### Key Entities *(include if feature involves data)*

- **Attachments question**: a booking-form question on an event type. Attributes: label, required, maximum files (1–5), links allowed.
- **Booking file (attachment)**: one file belonging to one booking and, on seated bookings, to one seat. Attributes: file number, name, size, declared content type (informational), how it arrived (upload, link, reuse, resource), original link if any, who added it (name and email), state (ready, being fetched, fetch failed with reason category), when added.
- **Pending upload**: a file uploaded before a booking exists, identified by an unguessable single-use reference, discarded after 24 hours if unclaimed.
- **Event type resource**: a file the owner attaches to an event type (up to 5), copied onto each booking.
- **File content**: the exact bytes of a file, held separately from its description so the storage location can be chosen by the operator.
- **File number sequence**: one instance-wide counter that issues `F-<n>` numbers; numbers are never reused.
- **Booking activity entry**: a record of a file being added, replaced, removed or reused, with the actor.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 60 days after GA, at least 20% of active event types use an Attachments question or resources.
- **SC-002**: On Fernwood Talent's instance, the share of interview bookings followed by a "send your resume" email falls from 31% to below 5%.
- **SC-003**: Support threads tagged `attachments` fall by 70% against the 90 days before beta (212 threads).
- **SC-004**: An attendee can select a file and confirm a booking without waiting for the upload at the confirm step in at least 95% of bookings with files of 10 MB or less.
- **SC-005**: 100% of files retrieved are byte-identical to what was sent (verified by checksum across every accepted type, including SVG and signed PDFs).
- **SC-006**: A host can go from the bookings list to an open file in 3 interactions or fewer.
- **SC-007**: At least 90% of links from the four named providers with correct sharing settings are imported successfully, and 95% of those within 60 seconds of booking.
- **SC-008**: In access testing, 0 files (content or metadata) can be obtained by: a signed-in user with no right to view the booking; a holder of a different booking's link; a seat attendee targeting another seat; a person who merely typed someone else's email; an unpaid, pending, rejected or cancelled booking targeting resources; or an administrator who is not a host.
- **SC-009**: In security testing, 0 link submissions cause the server to retrieve or disclose anything from an internal address, and 0 attached files run script in a viewer's cal.diy session.
- **SC-010**: 100% of files are gone within 24 hours of their retention date, and 100% of unclaimed uploads within 24 hours of expiry.
- **SC-011**: An administrator can identify a user's attachment storage total and largest files in under 1 minute.

## Assumptions

**Scope**

- Out of scope for this release, as in the PRD: editing or annotating files, e-signature flows, attachments through API v2 and platform atoms, attachments on Routing Forms, and per-user storage quotas.
- No backfill: existing bookings and event types start with no files.
- Attendees have no accounts; a booking link (or seat link) is how they return, as for rescheduling and cancelling today. For non-seated bookings, everyone holding the booking link is treated as one party (the booker and their guests) and can see and change the attendee-added files, as the PRD states.
- Hosts cannot upload files to an individual booking in this release; they supply files through event type resources and can only remove files on a booking.
- A file added after booking through a non-seated booking link is recorded as added by the booking's primary attendee.

**PRD open questions, resolved**

- HEIC files get no JPEG preview in this release.
- The 5-file maximum is not raised for seated events; it applies per seat.
- Retention periods (90 and 30 days) are instance-wide and not configurable per event type in this release; Fernwood's DPO answer may trigger a follow-up.
- Video-conference meeting descriptions follow the calendar event rule: numbers and names only, no links.

**Decisions where the PRD was silent**

- The feature switch is off on a fresh install until an administrator enables it, and enabled by default from the GA release.
- Recurring bookings: the files submitted are available on every occurrence created; each occurrence follows its own retention date.
- An abandoned unpaid booking is treated as cancelled for retention.
- Emails are not re-sent when files change after booking; the webhook and the live views cover this.
- "Resource downloads" in the adoption metrics means opens or downloads of resource copies from bookings.

**Decisions where the PRD's mechanism conflicted with its own goals or was unsafe as written.** Each keeps the PRD's user-facing intent; reviewers (Marta K., Joaquín R., Ilse V., Dev P.) should confirm before planning.

1. **Administrators cannot open file content (FR-049), although PRD FR-16 says each listed file opens.** Goal G4 and the Kestrel commitment say nobody outside the consultation reads the documents, and the instance administrator is exactly that outsider. The storage view therefore shows number, name, size and date with Delete, and no Open. File names remain visible to administrators as the PRD lists them; if Kestrel considers names sensitive, that needs a follow-up decision.
2. **Reuse requires proof of email control (FR-033), not just a matching typed email as in PRD FR-9.** Booking-form emails are unverified and file numbers are sequential, so matching on the typed address would let anyone book with a victim's address and copy every file that person ever sent, on any host's bookings. The proof mechanism (for example a one-time code sent to the address) is left to planning; it adds one step to the flow in PRD §4.2.
3. **Seat attendees see and change only their own files (FR-017), although PRD §4.2, FR-12 and §6.3 give every seat the whole booking's files "with no extra code".** All seats share one booking identifier, so the PRD design would show 40 candidates each other's resumes and let any of them replace or delete them. The host still sees the whole session together. This means a file must be associated with its seat, contrary to the PRD's note that seats need no separate record.
4. **Resources are released on confirmation (FR-020), not at booking creation as PRD §6.2 implies.** A paid booking exists before payment and a requires-confirmation booking before acceptance; delivering at creation would hand out Brightline's paid workbook to anyone who starts and abandons checkout. "The moment they book" is read as the moment the booking is confirmed, and "first email" as the confirmation email.
5. **Opening is safe by file type (FR-018), not driven by the content type the browser or remote server reported as in PRD FR-2/FR-7.** Files are served from the cal.diy site itself, so displaying an attacker-supplied SVG or a file mislabelled as a web page in the host's browser would run script with the host's session. Bytes are still stored and returned unaltered (G5); only the presentation differs — SVGs are downloaded or shown in isolation rather than rendered in the site's context. The reported content type is kept as information and passed to webhooks.
6. **Link imports are limited to public destinations plus an operator allowlist (FR-027), not "the same rules as webhook subscriber URLs" as in PRD FR-5.** On self-hosted instances those rules permit internal addresses, which is acceptable for a signed-in user configuring a webhook but not for an anonymous attendee whose fetched result is stored and handed back to them: it would let anyone on the internet read internal services. Halvorsen's Nextcloud is supported by the operator naming it as an allowed host.
7. **Failed imports show a fixed reason, not the remote server's status and message (FR-030).** Echoing remote responses would turn failures into a way to probe internal systems and could display arbitrary remote text in the product. "Needs permission" covers the common case the PRD cites.
8. **Host access follows who may already view the booking (FR-015), rather than "any host assigned to the booking's event type" as in PRD FR-10.** On round-robin event types that wording would give every host in the pool the documents of consultations they are not part of, contradicting G4. Organizer, hosts on the booking and existing team-level booking viewers keep access.
9. **Booking-link holders cannot replace or remove host resources (FR-022)**, and changes are refused on cancelled or rejected bookings. The PRD lets "anyone on the booking page" replace any file while keeping its number, which would let an attendee swap the host's workbook for other content under the host's name.
10. **Unauthenticated pre-booking uploads are rate-limited (FR-009)**, since otherwise anyone could fill the instance's storage 25 MB at a time for 24 hours per file; the PRD defines no limit.
11. **Import logs record the destination host, not the full link (FR-051)**, because share links carry access tokens.

**Dependencies**

- Existing booking flow, booking page, bookings list and details, booking emails, calendar event creation, webhooks, booking activity history, instance feature switches, background job scheduling, and the administrator user-edit page.
- An existing or new way to prove control of an email address (needed for FR-033).
- Operators choosing external object storage provide and secure it themselves; storage capacity limits are the operator's responsibility.
