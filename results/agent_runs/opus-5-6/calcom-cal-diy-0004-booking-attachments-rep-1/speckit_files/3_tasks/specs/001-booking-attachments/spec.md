# Feature Specification: Booking Attachments

**Feature Branch**: `001-booking-attachments`

**Created**: 2026-12-24

**Status**: Draft

**Input**: Product requirements document "Booking Attachments: files that travel with the booking" (PM Marta K., approved for build). Attendees can attach files to a booking, hosts can attach pre-read resources to an event type, and everyone finds them in one place: the booking. Beta 9 Feb 2027, GA 16 Mar 2027 (v6.4).

> Where this specification intentionally differs from the PRD, the difference and its reason are listed under [Decisions that change the PRD](#decisions-that-change-the-prd). The PM and eng lead should review that list before planning.

## Terms

- **Host of a booking**: the booking's organizer, or a signed-in user who takes part in that particular booking as one of its hosts. Being assigned to the event type is not enough.
- **Booking link holder**: anyone who opens a non-seated booking through its booking link. No account is needed.
- **Seat holder**: anyone who opens a seated booking through one seat's own link.
- **Attendee file**: a file added by upload, link or reuse. **Resource**: a copy of an event type's pre-read file on a booking.
- **Confirmed**: any host approval the booking needs has been given, and any payment step required at booking has been completed. On seated events this is judged per seat.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Attach files from a device while booking (Priority: P1)

A host adds an Attachments question to an event type. An attendee picks files on the booking page, confirms, and the files are on the booking for the host to open.

**Why this priority**: This is the core request (G1). It removes the "could you send your resume?" follow-up on its own.

**Independent Test**: Add the question to an event type, book with two files as an anonymous attendee, then open both as the host and compare them with the originals.

**Acceptance Scenarios**:

1. **Given** an event type with an Attachments question (maximum 3), **When** the attendee selects a PDF, **Then** upload starts immediately, progress is shown, and the file can be removed before confirming.
2. **Given** two finished uploads, **When** the attendee confirms, **Then** both files are on the booking, each with its own file number.
3. **Given** a required question with no file or link, **When** the attendee confirms, **Then** the booking is refused with a message on that question.
4. **Given** a file over the size limit or of an unaccepted type, **When** it is selected, **Then** it is refused with a message naming the limit or accepted types, and other files are unaffected.
5. **Given** a submission with more files than allowed, a link where links are off, or a staged file from another event type or booking, **When** it reaches the server, **Then** it is refused even if the booking page was bypassed.
6. **Given** an upload never used in a booking, **When** 24 hours have passed, **Then** it can no longer be claimed and is deleted.

---

### User Story 2 - Host reviews a booking's files (Priority: P1)

A host sees which bookings have files, opens or downloads them, and removes ones that don't belong.

**Why this priority**: Attached files have no value until the host can read them safely.

**Independent Test**: With files on a booking, sign in as organizer, participating co-host, non-participating host and unrelated user, and check what each can do.

**Acceptance Scenarios**:

1. **Given** a booking with files, **When** its host views the bookings list, **Then** it shows a paperclip and a count.
2. **Given** the booking details sheet, **When** the host chooses Open on a PDF or image, **Then** it displays in a new tab; **When** they choose Download, **Then** the saved file is identical to the one sent.
3. **Given** a user assigned to the event type but not taking part in this booking, **When** they request its files, **Then** they get the same "not found" response as for a file that does not exist.
4. **Given** an uploaded file containing scripts, or whose declared type is a web page, **When** anyone opens it, **Then** nothing in it runs with access to cal.diy or the viewer's session.
5. **Given** a duplicate, **When** the host removes it, **Then** it disappears everywhere, its bytes are deleted, and the removal is recorded in booking activity.

---

### User Story 3 - Review and change files after booking (Priority: P1)

An attendee returns through the booking link, sees the Files card, and adds, replaces or removes files until the meeting starts.

**Why this priority**: Attendees often send the wrong version or remember a file later.

**Independent Test**: Open a booking link signed out, add, replace and remove a file, then repeat after the start time.

**Acceptance Scenarios**:

1. **Given** a non-seated booking, **When** its link is opened, **Then** the Files card lists each available file's name, size, number and who added it, with Open and Download.
2. **Given** a booking before its start time, **When** an attendee file is replaced, **Then** it keeps its number and the old content is gone.
3. **Given** the booking has started or is cancelled or rejected, **When** a link holder tries to change files, **Then** the change is refused by the server and the card is read-only.
4. **Given** a resource on the booking, **When** a link holder tries to replace or remove it, **Then** the attempt is refused.
5. **Given** a file number without a valid booking link, seat link or host session, **When** it is requested, **Then** nothing is revealed, including whether it exists.

---

### User Story 4 - Private files on seated events (Priority: P1)

Each person on a shared session attaches files to their own seat. Hosts see the whole session's files together; seat holders never see each other's.

**Why this priority**: Fernwood collects up to 40 candidates' resumes per session. Showing one candidate's resume, name or email to the others would be a serious privacy failure.

**Independent Test**: Book two seats with files, then try to reach seat B's file from seat A's link, from the bare booking link, and as the host.

**Acceptance Scenarios**:

1. **Given** two seats with files, **When** seat A's link is opened, **Then** only seat A's files and the resources are shown, with no trace of seat B's.
2. **Given** seat A's link, **When** seat B's file is opened, replaced, removed or downloaded by number, **Then** it is refused as "not found".
3. **Given** the shared booking link with no seat link or host session, **When** it is opened, **Then** no seat's files are listed or openable.
4. **Given** a session that already has attendees, **When** another person books a seat with files, **Then** the files attach just as for the first seat, up to the question's limit per seat.
5. **Given** the host opens the session, **When** the files are listed, **Then** all seats' files appear with who sent each.

---

### User Story 5 - Deliver pre-read resources (Priority: P2)

A host uploads up to five resources to an event type, and everyone with a confirmed booking receives them automatically.

**Why this priority**: This is G2 and Brightline's primary ask, and works without the Attachments question.

**Independent Test**: Add a workbook to a paid event type, book, check before and after payment, and confirm the workbook appears only after payment.

**Acceptance Scenarios**:

1. **Given** an event type with resources and no approval or payment step, **When** someone books, **Then** resources are on the Files card at once and linked in the first booking email.
2. **Given** a paid event type, **When** the attendee books but has not completed payment, **Then** no resource is available; **When** payment completes, **Then** resources appear and are linked in the confirmation email.
3. **Given** an event type requiring confirmation, **When** the booking is pending, **Then** resources are withheld, the attendee's own files are visible to the host, and resources are released on approval.
4. **Given** someone viewing the public booking page, **When** they have not booked, **Then** neither resource contents nor names are available to them.
5. **Given** the host changes the event type's resources, **When** existing bookings are viewed, **Then** their copies are unchanged; new bookings get the new set.

---

### User Story 6 - Attach a file from a link (Priority: P2)

An attendee pastes a share link and cal.diy stores its own copy of the file on the booking.

**Why this priority**: It replaces the fragile URL question, but device upload already delivers the core value.

**Independent Test**: Book with one public and one restricted share link. The first becomes a stored file; the second shows a clear failure without blocking the booking.

**Acceptance Scenarios**:

1. **Given** a public Google Drive, Dropbox, OneDrive or Box share link, **When** the booking is made, **Then** the file is stored and remains available after the original is deleted.
2. **Given** a link that needs permission, **When** the import runs, **Then** the booking stands and the entry shows "Couldn't fetch" with a plain reason and a way to retry or remove it.
3. **Given** a link that points, directly or through any redirect, to a private, local or cloud-metadata address the operator has not allowed, **When** it is processed, **Then** no request is sent to that address and the entry fails with a generic reason.
4. **Given** the operator has allowed their internal Nextcloud host, **When** an attendee pastes a link to it, **Then** the file is imported.
5. **Given** a file larger than the limit or slower than 60 seconds, **When** it is downloading, **Then** the download stops, no partial file is kept, and the entry fails.

---

### User Story 7 - Reuse a file sent before (Priority: P2)

A returning attendee proves they own their email address, types an earlier file number, and gets a copy on the current booking.

**Why this priority**: Fernwood and Brightline both asked for it; attendees can upload again in the meantime.

**Independent Test**: Attach a file on one booking, book another host with the same email, verify the address, and reuse the number. Repeat without access to the mailbox.

**Acceptance Scenarios**:

1. **Given** an attendee who has entered the one-time code sent to their booking email, **When** they enter the number of a file they sent earlier, **Then** a copy is attached under a new number.
2. **Given** someone who booked with another person's email address, **When** they try to reuse that person's file without the code, **Then** nothing is copied or revealed.
3. **Given** a verified attendee, **When** they enter a number that belongs to someone else, does not exist or has expired, **Then** all cases return the same message.
4. **Given** the earlier file is later replaced or deleted, **When** the copy is opened, **Then** it is unchanged.

---

### User Story 8 - Files in emails, calendars and webhooks (Priority: P2)

People and connected systems receive the same files that are on the booking, limited to what each recipient may see.

**Why this priority**: It completes G3 and feeds Fernwood's ATS.

**Independent Test**: Make and reschedule a booking with files, then check every email, the calendar event and the webhook deliveries.

**Acceptance Scenarios**:

1. **Given** a booking with files, **When** booking or reschedule emails are sent, **Then** each lists number, name, size and an Open link for the files its recipient may see.
2. **Given** a seated booking, **When** emails and the shared calendar event are produced, **Then** no attendee learns of another seat's files.
3. **Given** a subscribed host webhook, **When** a booking is created or rescheduled or its files change, **Then** the payload lists the files with working links.
4. **Given** a slow link import, **When** 90 seconds have passed, **Then** the email is sent anyway and marks that file as still being fetched.
5. **Given** a booking is rescheduled, **When** the new booking is opened, **Then** its files are there under the same numbers.

---

### User Story 9 - Administrator manages storage without reading files (Priority: P3)

An instance administrator sees how much storage a user's bookings consume and deletes files to free space, without being able to open them.

**Why this priority**: Operators need it to run the feature, but it doesn't block attendees or hosts.

**Independent Test**: As an administrator who is not on a booking, view a user's storage, delete a file, and try every route to its contents.

**Acceptance Scenarios**:

1. **Given** a user with files on bookings they organize, **When** the administrator opens that user's Storage section, **Then** they see the instance total, the user's total, and each file's number, name, size and booking date.
2. **Given** that list, **When** the administrator looks for a way to open or download a file, **Then** there is none, and requesting the file directly is refused.
3. **Given** an administrator impersonating a host, **When** they try to open an attachment, **Then** it is refused.
4. **Given** a file is deleted here, **When** the booking is viewed, **Then** the file is gone, the storage is freed, and the deletion is recorded against the administrator.

### Edge Cases

- **Recurring bookings**: each occurrence gets its own copy of the submitted files and resources. Later changes affect only that occurrence.
- **Upload still running at Confirm**: submission waits, with visible progress, or the attendee removes the file.
- **Same staged file submitted twice**: only one booking, or one recurring series, can claim it.
- **Booking creation fails**: no files are attached and staged files stay claimable until they expire.
- **Simultaneous adds**: the file limit holds.
- **File replaced or removed while an import runs**: a late import result never restores a removed entry.
- **Link returns a sign-in web page with a success status**: treated as "permission needed", not stored as a file.
- **Seat rescheduled to another session**: only that seat's files move. **Seat cancelled**: that link loses access; hosts keep the files for 30 days.
- **Booking, user or event type deleted**: associated stored bytes are deleted too, not only the listing.
- **Guests on a non-seated booking**: they hold the same booking link and can see its files.
- **Organizer's email is hidden on the event type**: the Files card, emails and links don't reveal it as the uploader of resources.
- **Hostile file names** (paths, control characters, very long): made safe for display and download without changing the bytes.
- **ZIP files**: stored as sent, never unpacked.
- **Feature turned off**: the question is hidden and not enforced, no files can be added or opened, and retention and administrator deletion keep working.
- **Bookings from channels that can't upload** (API v2, platform atoms): a required Attachments question doesn't block them.

## Requirements *(mandatory)*

### Functional Requirements

**Attachments question**

- **FR-001**: Hosts MUST be able to add an Attachments question to an event type's booking form, with label, required, maximum files (1–5, default 3) and "Allow links" (default on). It MUST NOT be offered on Routing Forms.
- **FR-002**: The question MUST work on personal, collective, round-robin, seated, recurring, paid and requires-confirmation event types, including when someone joins an existing seated session.
- **FR-003**: All limits (required, file count, links allowed, type, size) MUST be enforced by the server at booking time and on every later change. Uploads and links share the maximum, which applies per booking, or per seat on seated events. Resources don't count toward it.

**Accepting and storing files**

- **FR-004**: The system MUST accept PDF, DOC/DOCX, XLS/XLSX, PPT/PPTX, TXT, CSV, PNG, JPEG, GIF, WebP, HEIC, SVG and ZIP, recognised by file extension, up to an operator-set size (default 25 MB). The size limit MUST be enforced while receiving, without relying on a declared size.
- **FR-005**: Files MUST be stored and returned byte-for-byte as received.
- **FR-006**: Selected files MUST upload before the form is submitted. Each upload MUST return an unguessable reference, tied to the event type it was made for and usable once.
- **FR-007**: Uploads MUST be accepted only for event types that have an Attachments question while the feature is on. Unclaimed uploads MUST be deleted 24 hours after upload.
- **FR-008**: Anonymous uploads, link imports, reuse attempts and code requests MUST be rate limited on every installation, including self-hosted ones with no external rate-limiting service. Default: 50 uploads or links per 10 minutes per source, and 10 reuse attempts per 10 minutes per booking.
- **FR-009**: Claiming uploads MUST succeed or fail together with creating the booking or seat.

**File numbers**

- **FR-010**: Every file on a booking MUST have a unique number shown as `F-<n>`, from one instance-wide counter. A number MUST never be reassigned to a different file entry; replacing a file keeps its number.
- **FR-011**: A file number MUST never grant access by itself. Requests without access and requests for nonexistent files MUST be indistinguishable.

**Access**

- **FR-012**: Access MUST be checked on the server on every list, open, download, add, replace, remove, retry and reuse, according to this table:

| Who | See, open, download | Add, replace, remove, retry, reuse |
|---|---|---|
| Host of the booking (signed in) | All files on the booking | Remove any file, at any time |
| Booking link holder (non-seated) | All attendee files; resources once confirmed | Attendee files only, until the start time |
| Seat holder | Own seat's files; resources once that seat is confirmed | Own seat's files only, until the start time |
| Shared booking link on a seated event, without a seat link | None | None |
| Instance administrator who is not a host of the booking | None; storage details only (FR-040) | Delete only |
| Everyone else, including non-participating hosts of the event type | None | None |

- **FR-013**: Seat holders MUST NOT see another seat's files, file names, numbers, counts or uploader details on any surface. This applies even when the event type is set to show attendees to each other.
- **FR-014**: A session in which an administrator is impersonating another user MUST NOT be able to open or download attachments.
- **FR-015**: Link holders MUST NOT be able to change files once the booking has started or has been cancelled or rejected.

**Opening files**

- **FR-016**: "Open" MUST display PDFs, PNG, JPEG, GIF, WebP, SVG and plain text in a new browser tab. Other types MUST be downloaded. "Download" MUST be available for every type.
- **FR-017**: Content in an attachment MUST NOT be able to run scripts, act as the viewer, or read cal.diy data. The type declared by the uploader or remote server MUST NOT cause a file to be treated as a web page or other active content. If the declared type and extension disagree, the file MUST only be downloaded.
- **FR-018**: SVG files MUST display as images with scripts and external loading disabled, and MUST download unmodified.
- **FR-019**: File responses MUST NOT be stored by shared caches, and opening a file MUST NOT disclose the booking or seat link to other sites.

**Files card and host views**

- **FR-020**: The booking page MUST show a Files card listing the files the viewer may see, each with name, size, number, who added it (name and email, respecting the event type's hidden-organizer-email setting) and status.
- **FR-021**: Before the start time, the card MUST let permitted viewers add (by upload, or by link where allowed), replace, remove, retry a failed link and reuse an earlier file.
- **FR-022**: Files added from the booking page MUST be attributed to the seat's attendee, or to the booker on non-seated bookings.
- **FR-023**: The host's bookings list MUST show a paperclip and count on bookings with files, and the details sheet MUST list them with Open, Download and Remove.

**Links**

- **FR-024**: The system MUST download pasted links after the booking is created and keep its own copy. Known share links from Google Drive, Dropbox, OneDrive and Box MUST be converted to their direct-download form; other links are used as given.
- **FR-025**: Only web links may be fetched. Before every request, including each redirect, the destination and the network address actually connected to MUST be checked. Private, local, link-local and cloud-metadata addresses MUST be blocked on every installation, including self-hosted.
- **FR-026**: Operators MUST be able to allow named internal hosts, such as an on-premises Nextcloud. The allowance applies only to those hosts and MUST never open cloud-metadata addresses. The default is none.
- **FR-027**: Imports MUST stop after 60 seconds or on exceeding the size limit, MUST limit the number of redirects, and MUST apply the same type rules as uploads. The name comes from the response, or otherwise from the link.
- **FR-028**: A failed import MUST NOT affect the booking. The entry MUST show "Couldn't fetch" and one of a fixed set of reasons (permission needed, not found, too large, type not accepted, timed out, address not allowed, could not be reached). Text returned by the remote server MUST NOT be shown or stored. For publicly reachable hosts, the numeric status MAY be shown.
- **FR-029**: Pasted links can themselves grant access, so full links MUST NOT appear in logs, metrics, emails, calendar events, webhooks or to other viewers. Logs record host, outcome, status and duration only.

**Reuse**

- **FR-030**: Before reuse, the attendee MUST prove control of the current booking's (or seat's) attendee email by entering a short-lived, single-use code sent to it. The proof applies to that booking or seat and browser session only.
- **FR-031**: After verification, the system MUST attach an independent copy under a new number if the earlier file is an available attendee file whose recorded email matches, ignoring letter case. This works across hosts on the instance. Resources MUST NOT be reusable, and every unsuccessful lookup MUST return the same message.

**Resources**

- **FR-032**: Users permitted to edit an event type MUST be able to add and remove up to 5 resources in a Resources tab, under the same type and size rules. No one else can list or open them there.
- **FR-033**: Resources MUST be copied to each booking once, and shared by all seats of a session, attributed to the event type's owner, or to the team for a team event type.
- **FR-034**: Resources MUST NOT be available, listed or linked to an attendee until their booking or seat is confirmed. They MUST be linked in the first email sent on or after confirmation.

**Notifications and integrations**

- **FR-035**: Booking and reschedule emails MUST list number, name, size and an Open link for the files the recipient may see. Attendee links carry that attendee's booking or seat link; host links rely on the host's sign-in.
- **FR-036**: Calendar event descriptions MUST list file numbers and names without links. On seated events they MUST list resources only, and only on events where resources are released to every guest shown.
- **FR-037**: `BOOKING_CREATED`, `BOOKING_RESCHEDULED` and the new `BOOKING_ATTACHMENTS_CHANGED` webhooks MUST include `attachments` with `number`, `name`, `size`, `contentType` and `url` for each available file. The new trigger fires when files are added, replaced, removed or reused, or a link import finishes. On seated events each `url` MUST open only what that file's seat may see. Instance-wide webhooks set up by administrators MUST NOT include attachments.
- **FR-038**: Emails MUST wait for pending link imports for at most 90 seconds, without delaying the attendee's on-screen confirmation. Internal upload references MUST never appear as the question's answer in emails, calendars, webhooks or workflows.

**Lifecycle, administration and records**

- **FR-039**: On reschedule, files MUST move to the new booking with their numbers, without duplicating resources, and links in earlier emails MUST keep working for the people entitled to them. On seated events only the files of rescheduled seats move.
- **FR-040**: The admin user edit page MUST show a Storage section with the instance total, the total for bookings the user organizes, and those files' number, name, size and booking date, with a confirmed Delete action. It MUST NOT offer or allow opening, downloading, or obtaining booking links.
- **FR-041**: Files MUST be deleted 90 days after the booking's end time, or 30 days after it (or the seat) is cancelled or rejected. Event type resources stay until removed.
- **FR-042**: Whenever a file is removed, replaced or expires, or its booking, event type or owner is deleted, its stored bytes MUST be deleted too.
- **FR-043**: Adding, replacing, removing and reusing files, including administrator deletions, MUST be recorded in the booking's audit history with the actor. Link holders are recorded as such, with the attendee email marked as unverified unless it was verified for reuse.
- **FR-044**: The system MUST report event types using the question or resources, bookings with files, resource downloads, import success rate by host and median import time, without file contents or full links.
- **FR-045**: The feature MUST be controlled by the `booking-attachments` flag: off by default, able to be enabled for design partners at beta, and on by default at GA.
- **FR-046**: All new interface text MUST be translatable.

### Key Entities

- **Attachment**: a file entry on one booking and, for seated events, one seat. Has a number, origin (upload, link, reuse, resource), uploader name and email, file name, declared type, size, status (pending, ready, failed), failure reason and time added.
- **Staged upload**: a file received before booking, tied to one event type, with an unguessable reference and a 24-hour life. It has no file number until claimed.
- **Event type resource**: a pre-read file kept on an event type and copied to its bookings.
- **Stored content**: the exact bytes of a file, held in the instance's database by default or in the operator's object storage.
- **Booking / Seat**: existing entities that determine who may access an attachment and when it expires.

### Fixed External Names

These names come from the PRD and are visible to operators or integrators, so planning should keep them.

- **File addresses**: `/api/booking-files/staged`, `/api/booking-files/F-<n>` and `/api/booking-files/reuse`, served by the web app itself. Attendee links add `?booking=<booking uid>`; seated links must also identify the seat.
- **Host operations**: `viewer.bookings.attachments.list` and `viewer.bookings.attachments.remove`.
- **Operator settings**: `BOOKING_FILES_MAX_MB`, `BOOKING_FILES_STORAGE` (`db` or `s3`), `BOOKING_FILES_S3_BUCKET`, `BOOKING_FILES_S3_REGION`, `BOOKING_FILES_S3_ENDPOINT`, `BOOKING_FILES_S3_ACCESS_KEY_ID`, `BOOKING_FILES_S3_SECRET_ACCESS_KEY`. The allowed internal hosts setting (FR-026) is new; planning names it.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At 60 days after GA, at least 20% of active event types use an Attachments question or resources.
- **SC-002**: At 60 days after GA, Fernwood's "send your resume" follow-up rate is below 5% of interview bookings (from 31%).
- **SC-003**: At 60 days after GA, support threads tagged `attachments` are down 70% from the 212 per 90 days baseline.
- **SC-004**: 100% of files in the accepted-type test set are identical to the originals when downloaded.
- **SC-005**: Attendees whose uploads have finished see their booking confirmed as quickly as on the same event type without attachments, within one second.
- **SC-006**: Access tests covering every row of FR-012 on every surface find no case where someone reaches a file, or learns of one, outside their row.
- **SC-007**: No file in a hostile-file test set runs active content in a viewer's cal.diy session, and no link in a hostile-link test set causes a request to a blocked address.
- **SC-008**: At least 95% of publicly accessible share links from the four supported providers import successfully.
- **SC-009**: 95% of confirmation emails for bookings with pasted links are sent within 2 minutes of booking.
- **SC-010**: Files past their retention date are gone, including their stored bytes, within 24 hours.

## Assumptions

### Decisions that change the PRD

Nobody was available to confirm these. Each departs from the PRD's wording because following it would break another PRD goal or expose people's files.

| PRD | Decision here | Why |
|---|---|---|
| FR-8, FR-12, §6.3, §7: all files visible to anyone on a seated booking; seats need no column | Files belong to a seat; seat holders see only their own files and resources (FR-012, FR-013) | Otherwise 40 candidates could read, replace or delete each other's resumes |
| FR-9: reuse if the typed email matches | A one-time emailed code is required (FR-030) | Booking emails are unverified and file numbers are easy to guess, so anyone could collect another person's documents |
| FR-16: admin list opens each file | Details and deletion only; also blocked through impersonation and instance-wide webhooks (FR-014, FR-037, FR-040) | G4 and Kestrel's promise that nobody outside the consultation reads the documents |
| FR-10, §9: any host assigned to the event type | Only the organizer and hosts taking part in the booking | G4 limits contents to the booking's hosts; on a round-robin team, everyone could otherwise read every resume |
| FR-2, FR-7: return the uploader's declared type and display everything | The type is stored but not trusted; only listed types display, with active content disabled (FR-016 to FR-018) | Files are served from the app's own address, so a disguised web page or scripted SVG could take over a host's session |
| FR-5: webhook URL rules | Stricter checks on every redirect; internal hosts need operator approval (FR-025, FR-026) | Webhook rules let self-hosted instances reach internal addresses. That is acceptable for signed-in hosts, not for anonymous attendees. Halvorsen's operator must add their Nextcloud host |
| FR-5: show the remote server's message | Fixed reasons only (FR-028) | Remote text could expose internal services or carry misleading content |
| §11: log each import URL | Log the host only (FR-029) | Share links often grant access to the file |
| FR-11, §4.4, §6.2: resources available as soon as the booking is made | Released on confirmation or payment (FR-034) | Otherwise anyone could take Brightline's paid workbook by starting a booking and never paying |
| FR-8, FR-11: resources behave like any other file | Link holders can't change them (FR-012) | An attendee could swap a host's workbook for a harmful file under the host's name |
| FR-14: attendee-style link in every payload | Seated links are limited to that file's seat (FR-037) | The bare booking link no longer opens seat files |
| §9: resources managed by the owner only | Anyone allowed to edit the event type (FR-032) | Team event types may have no individual owner |

### Repository facts that affect planning

- Joining an existing seated session does not go through the step that creates a booking, so §6.2's claim that one step covers every booking kind is incorrect. Seat payments are also separate from the session's status.
- Rescheduling creates a new booking and cancels the old one, so without FR-039 files would be left behind and deleted after 30 days.
- A recurring series creates several bookings from one submission, so single-use uploads need explicit handling.
- The existing rate limiter does nothing unless an external service key is configured, which most self-hosted instances won't have.

### Other defaults

- **PRD open questions**: no HEIC preview in this release; the limit stays at 5 per seat; retention is fixed for the instance, pending Fernwood's DPO answer due 15 Jan 2027; Zoom and Google Meet descriptions list numbers and names, without links.
- The booking link remains the attendee's credential, as it is for cancelling and rescheduling. Anyone it is forwarded to gains the same access.
- Administrators can see file names in the storage view, as the PRD asks. A file name may itself be sensitive, so Kestrel should confirm this is acceptable.
- FR-014 and FR-040 cover access through the product. Someone with direct database, storage or server access could still read files; encryption against the operator is out of scope, and Kestrel should be told so.
- Files are not virus-scanned in this release.
- Files on existing bookings are not backfilled.

### Out of scope

- Editing or annotating files, e-signature, API v2 and platform atoms, Routing Forms, per-user quotas, and uploading files into Google or Microsoft calendars.

### Dependencies

- Existing form builder, booking, seat, payment, email, calendar, webhook, audit, background-job and feature-flag capabilities.
- The PRD's component layout and data model (§6–§7) are input to planning, corrected by the decisions above. Schema changes need approval under the repository's contribution rules, and delivery should be split into small pull requests.
