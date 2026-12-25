# Feature Specification: Booking Attachments

**Feature Branch**: `001-booking-attachments`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: PRD "Booking Attachments: files that travel with the booking" (PM Marta K., approved for build; beta 9 Feb 2027, GA 16 Mar 2027 in cal.diy v6.4). Attendees attach files to a booking, hosts attach pre-read resources to an event type, and everyone entitled to them finds them on the booking.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Attach files while booking (Priority: P1)

A host adds an Attachments question to an event type. An attendee picks files on the booking form; they upload while the attendee fills in the rest. After confirming, the host opens the booking and reads the files without sending a follow-up email.

**Why this priority**: This is the core request and replaces the "could you send your resume?" email.

**Independent Test**: Add the question to an event type, book it with a PDF, and open that PDF as the host from the booking details.

**Acceptance Scenarios**:

1. **Given** an event type with a required Attachments question (maximum 3), **When** the attendee submits with no file or link, **Then** the booking is refused with a message on that question.
2. **Given** the same event type, **When** the attendee uploads two accepted files and confirms, **Then** both are on the booking, each with a file number, name, size and uploader.
3. **Given** a booking with files, **When** its host views `/bookings`, **Then** the booking shows a paperclip and count, and its details list the files with Open, Download and Remove.
4. **Given** a file of an unsupported type or above the size limit, **When** the attendee selects it, **Then** it is refused with a message stating the reason, and the rest of the form is kept.
5. **Given** any accepted file, **When** it is downloaded, **Then** it is byte-for-byte identical to the file sent.
6. **Given** an SVG or a file whose contents are really a web page containing script, **When** a host or attendee opens it, **Then** no script in it runs and it cannot act as the signed-in viewer.
7. **Given** a signed-in user who is not a host for the booking, **When** they request one of its files by number, **Then** they get the same "not found" answer as for a number that does not exist.

---

### User Story 2 - Review and change files after booking (Priority: P1)

An attendee returns through their booking link, sees the Files card, and adds, replaces or removes files until the meeting starts.

**Why this priority**: Attendees frequently send the wrong or an outdated file; without this, follow-up emails return.

**Independent Test**: Open a booking link, exercise add, replace and remove, then repeat after the start time.

**Acceptance Scenarios**:

1. **Given** an upcoming non-seated booking, **When** the attendee replaces `F-1042`, **Then** the new contents are served under `F-1042`, and hosts see the new version.
2. **Given** the question's limit is reached, **When** the attendee tries to add another file by any method, **Then** it is refused.
3. **Given** the start time has passed, **When** someone with the booking link tries to add, replace, remove or reuse, **Then** it is refused, while Open and Download still work.
4. **Given** a host's resource on the Files card, **When** an attendee tries to replace or remove it, **Then** it is refused.
5. **Given** a booking with files, **When** it is rescheduled, **Then** the files appear on the new booking with the same numbers and are repeated in the reschedule emails.

---

### User Story 3 - Receive pre-read resources (Priority: P1)

A host uploads a workbook to an event type's Resources tab. Clients who book get it automatically; people who merely open the booking page, or abandon payment, do not.

**Why this priority**: Pre-reads are the second half of the feature and a design-partner condition; for paid coaching the workbook is part of what is bought.

**Independent Test**: Add a resource to free, paid and requires-confirmation event types and check when the attendee can first see it.

**Acceptance Scenarios**:

1. **Given** a free, automatically confirmed event type with resources, **When** an attendee books, **Then** the resources are on the Files card at once and linked in the first booking email.
2. **Given** a $120 paid event type, **When** an attendee books but has not paid, **Then** no resource is listed, linked or openable; **When** payment succeeds, **Then** the resources are delivered and linked in the confirmation email.
3. **Given** a requires-confirmation event type, **When** the request is pending or rejected, **Then** no resource is available to the requester; **When** the host confirms, **Then** the resources are delivered.
4. **Given** an event type with resources, **When** a visitor opens its public booking page, **Then** neither resource names nor contents are exposed.
5. **Given** delivered resources, **When** the host later changes the event type's resources, **Then** existing bookings keep what they received.

---

### User Story 4 - Private files on seated events (Priority: P1)

Forty candidates book seats at "Meet the Recruiters" and each attaches a resume. The recruiter sees all of them together. Each candidate sees only their own files and the host's resources.

**Why this priority**: Candidates are strangers to one another. Exposing resumes, names or emails between them would be a serious privacy breach.

**Independent Test**: Book two seats with different files and compare what each seat link, the shared booking link and the host can see.

**Acceptance Scenarios**:

1. **Given** two seats with files, **When** each seat attendee opens their seat link, **Then** they see only their own files and the resources, with no trace of the other's names, emails, file names or counts.
2. **Given** seat A's link, **When** it is used to open, replace, remove or reuse seat B's file, **Then** the answer is "not found".
3. **Given** only the shared booking identifier and no seat link, **When** someone not signed in as a host requests or changes files, **Then** nothing is disclosed or changed.
4. **Given** a limit of 2, **When** one seat has used its limit, **Then** other seats can still attach 2 each.
5. **Given** the host's view, **When** they open the seated booking, **Then** all seats' files are listed together with each uploader's name and email.
6. **Given** resources on a seated event type, **When** a second attendee takes a seat, **Then** they receive the resources and the host's list does not gain duplicates.

---

### User Story 5 - Attach from a link (Priority: P2)

An attendee pastes a share link. After booking, the system saves a copy so the host still has the file if the original moves.

**Why this priority**: Valuable to Halvorsen & Ode and others who keep files in the cloud, but direct upload already delivers the core value.

**Independent Test**: Book with a working link, a permission-protected link and a disallowed address, and inspect the Files card.

**Acceptance Scenarios**:

1. **Given** a public Google Drive, Dropbox, OneDrive or Box share link, **When** the attendee books, **Then** the actual file, not the preview page, is attached.
2. **Given** a self-hosted instance and a file on the team's own-network Nextcloud, **When** its link is pasted, **Then** the file is attached.
3. **Given** a link that cannot be fetched, **When** the attendee books, **Then** the booking succeeds and the card shows "Couldn't fetch" with an understandable reason and lets them retry or supply a different file.
4. **Given** a permitted link that redirects to a forbidden address, **When** the import runs, **Then** that address is never contacted and the entry shows "Couldn't fetch".
5. **Given** "Allow links" is off, **When** a link is submitted by any route, **Then** it is refused.

---

### User Story 6 - Reuse an earlier file (Priority: P2)

A returning attendee types the number of a file they sent before. After proving they control the email address it was sent under, they get a copy on the current booking.

**Why this priority**: Requested by two design partners, but re-uploading is a workable fallback.

**Independent Test**: Reuse a file across two hosts as its owner, then try to obtain it by booking under the owner's email without access to their inbox.

**Acceptance Scenarios**:

1. **Given** an earlier file sent under the same email, **When** the attendee enters the emailed one-time code and the file number, **Then** a copy with a new number is attached to this booking.
2. **Given** someone who books using another person's email, **When** they enter that person's file number without the code, **Then** nothing is attached and nothing about the file is revealed.
3. **Given** a number that does not exist, was deleted, or belongs to someone else, **When** a verified attendee enters it, **Then** all three cases give the same message.

---

### User Story 7 - See files in emails, calendars and webhooks (Priority: P2)

Hosts and attendees find file numbers and links in booking emails and calendar entries, and an applicant tracking system collects files from webhooks.

**Why this priority**: Fulfils "one place to look" and Fernwood's integration, building on the stories above.

**Independent Test**: Book with files and a webhook subscriber; inspect each message and follow each link.

**Acceptance Scenarios**:

1. **Given** a booking with files, **When** booking emails are sent, **Then** each recipient sees number, name, size and an Open link for exactly the files they may open.
2. **Given** a webhook subscriber, **When** a booking is created or rescheduled, or its files change, **Then** the payload lists each file, and each link retrieves it without a host session.
3. **Given** a seated booking, **When** its shared calendar entry is created, **Then** it does not name any seat attendee's files.
4. **Given** a link import still running after 90 seconds, **When** emails are due, **Then** they are sent with the file marked as still being fetched.

---

### User Story 8 - Manage storage as an administrator (Priority: P2)

An instance administrator sees which users' bookings use the most storage and deletes files, without being able to read them.

**Why this priority**: Needed to operate the instance after disk-full incidents, and must keep Kestrel's promise to its clients.

**Independent Test**: As an administrator who hosts none of the bookings, view a user's storage, delete a file, and try every route to its contents.

**Acceptance Scenarios**:

1. **Given** a user who organizes bookings with files, **When** an administrator opens Settings → Admin → Users → *user* → Edit, **Then** Storage shows the total and each file's number, name, size and booking date.
2. **Given** that list, **When** the administrator selects a file, **Then** there is no Open or Download, and requesting it directly returns "not found".
3. **Given** an administrator impersonating the host, **When** they try to open a file, **Then** it is refused.
4. **Given** that list, **When** the administrator deletes a file after confirming, **Then** its contents are removed, the total drops, and the deletion is recorded against the administrator.

### Edge Cases

- **Abandoned form**: uploads not claimed by a booking within 24 hours are deleted. An expired upload gives a clear prompt to attach again.
- **Upload claimed twice or on another event type**: refused. An upload is usable once, only for the event type it was uploaded for.
- **Booking fails after upload** (slot taken): the uploads remain available for another attempt within 24 hours.
- **Recurring booking**: every occurrence gets its own copy of attendee files and resources. Changing one does not affect the others.
- **Seat cancelled**: that seat's link stops opening files. The host keeps the files for 30 days. The booking's other files are unaffected.
- **Seat rescheduled**: only that seat's files move to the new session.
- **Reschedule**: the superseded booking is technically cancelled, but this must not start the 30-day deletion for files that moved.
- **Question removed or limit lowered later**: existing files stay. New files follow the current settings, and with no Attachments question, attendees cannot add files.
- **Simultaneous adds**: cannot exceed the limit.
- **Replacement fails**: the earlier file remains intact.
- **Link returns a sign-in page with a success status**: treated as "Couldn't fetch", not attached as a file.
- **File removed or meeting started while an import is running**: a removed entry does not come back. An import that began before the start time may finish.
- **Unusual file names** (path separators, control characters, markup, non-Latin text): displayed and downloaded safely, with legible characters kept.
- **Duplicate names**: allowed; the number distinguishes them.
- **Feature turned off**: the question, Resources tab, Files card and new uploads disappear and file links stop working. Required Attachments questions do not block booking. Retention and administrator deletion continue.

## Requirements *(mandatory)*

### Functional Requirements

**Attachments question and uploads**

- **FR-001**: Hosts MUST be able to add an Attachments question to the booking form of any event type kind (personal, collective, round-robin, seated, recurring, paid, requires-confirmation), with label, required, maximum files (1–5, default 3) and Allow links (default on).
- **FR-002**: The system MUST accept PDF, DOC/DOCX, XLS/XLSX, PPT/PPTX, TXT, CSV, PNG, JPEG, GIF, WebP, HEIC, SVG and ZIP, recognised by file extension, up to an operator-set size (default 25 MB). It MUST enforce this itself for uploads, replacements, links and resources, regardless of checks in the browser.
- **FR-003**: Files MUST be stored and returned byte-for-byte unchanged.
- **FR-004**: Uploading MUST start on selection. Each upload MUST return an unguessable identifier usable once, only for the event type it was uploaded for, and MUST be deleted if unclaimed after 24 hours.
- **FR-005**: Uploading before booking MUST be possible without an account, only for event types with an Attachments question, and MUST be rate-limited per client (default 60 files per hour). Unclaimed uploads MUST NOT be openable by anyone.
- **FR-006**: The system MUST enforce the question's required, maximum and Allow links settings on booking and on every later change. Uploads, links and reused files count toward the maximum; resources do not. The maximum applies per booking, or per seat on seated events.
- **FR-007**: Claiming files MUST succeed or fail together with creating the booking or seat, for every booking path, including additional seats on an existing booking and each occurrence of a recurring booking.

**File identity and access**

- **FR-008**: Every stored booking file MUST have a unique number (`F-<n>`) from one instance-wide counter. Numbers are references, never proof of access.
- **FR-009**: Every request to list, open, download, add, replace, remove or reuse MUST be authorised for that specific file and booking, according to this table:

  | Who | View and download | Change |
  |---|---|---|
  | Booking organizer, or host assigned to the booking's event type (signed in) | All files on the booking | Remove any file |
  | Holder of a non-seated booking's link | All files on that booking | Until start time: add, reuse; replace or remove attendee files, not resources |
  | Holder of a seat link | That seat's files and the resources | Until start time: add, reuse; replace or remove that seat's files only |
  | Holder of only the shared identifier of a seated booking | Nothing | Nothing |
  | Instance administrator, in that role | Storage details only, never contents | Delete, from the storage view |
  | Webhook subscriber | Files listed in the payload, through their links | Nothing through file-specific links |
  | Anyone else | Nothing | Nothing |

- **FR-010**: Host access MUST be decided by actual assignment to the booking or its event type. Being signed in, sharing a team, or holding the administrator role MUST NOT be sufficient.
- **FR-011**: Refused requests MUST be indistinguishable from requests for a non-existent file.
- **FR-012**: File contents MUST NOT be available in an impersonated session.
- **FR-013**: File responses MUST NOT be stored by shared caches, so that removed files and withdrawn access take effect on the next request.

**Opening files safely**

- **FR-014**: Open MUST show PDFs, plain text and browser-viewable images in a new tab. File types browsers cannot display MUST download instead. Download MUST always save the file under its original name, made safe.
- **FR-015**: Opening a file MUST NOT let its contents run script, use the viewer's session, or act as part of the application. SVGs MUST be displayed with active content disabled.
- **FR-016**: The system MUST keep the content type declared by the browser or remote server, but MUST treat it as untrusted. A file may display in the browser only if both its extension and declared type are the same viewable kind; otherwise it MUST download as inert data.

**Files card and host management**

- **FR-017**: The booking page MUST show a Files card with each permitted file's number, name, size, uploader and state, plus Open and Download. Attendee files show the uploader's name and email; resources show the host's name only.
- **FR-018**: Until the start time, permitted attendees MUST be able to add, replace (keeping the number) and remove files. The system MUST enforce the cutoff, and MUST refuse changes on cancelled or rejected bookings.
- **FR-019**: Hosts MUST see a paperclip and count in `/bookings`, and list, open, download and remove files in booking details, including after the meeting starts.
- **FR-020**: Removing or replacing a file MUST delete the superseded contents from storage. Independent copies on other bookings are unaffected.

**Add from a link**

- **FR-021**: The system MUST fetch pasted links after the booking is created and attach a copy, converting Google Drive, Dropbox, OneDrive and Box share links to direct downloads.
- **FR-022**: Links MUST follow the instance's webhook subscriber URL rules, including allowing own-network addresses on self-hosted instances. The rules MUST be applied to the address actually contacted, for the original link, its rewritten form and every redirect. Cloud metadata addresses and the application's own host machine (loopback) MUST always be refused.
- **FR-023**: Imports MUST stop after 60 seconds, at the size limit, or after 5 redirects, and MUST NOT send any user's or the instance's credentials to the remote server.
- **FR-024**: The file name MUST come from the server's suggested name, or else the last part of the link's path, and MUST have an accepted extension. A web page returned in place of a file MUST count as a failure.
- **FR-025**: A failed import MUST NOT affect the booking. The entry MUST show "Couldn't fetch", the remote status code where there is one, and a reason written by the application (such as "You need permission", "Not found", "Too large", "Timed out" or "Address not allowed"). Text returned by the remote server MUST NOT be shown or stored.
- **FR-026**: Permitted attendees MUST be able to retry a failed link or replace it before the start time. Retries MUST be rate-limited (default 10 per booking per hour).

**Reuse**

- **FR-027**: Attendees MUST be able to copy an earlier file to the current booking, under a new number, by entering its number, across any hosts on the instance.
- **FR-028**: Before reuse, the attendee MUST enter a one-time code sent to the current booking's attendee email (the seat's email on seated events). The earlier file MUST be recorded under that same email, ignoring letter case. Matching the typed email alone MUST NOT be sufficient.
- **FR-029**: Codes MUST expire after 10 minutes, work only for that booking, allow at most 5 attempts, and be limited to 5 sends per email per hour. Verification lasts 30 minutes in that browser for that booking.
- **FR-030**: Resources, unclaimed uploads, failed imports and deleted files MUST NOT be reusable.

**Resources**

- **FR-031**: The event type owner (for a team event type, those permitted to edit it) MUST be able to keep up to 5 resources on a Resources tab, with the same type and size rules as attendee files.
- **FR-032**: The system MUST copy the event type's current resources to a booking once the booking is both confirmed and, where payment is required, paid (or its card hold accepted). Until then resources MUST NOT appear or be openable through that booking.
- **FR-033**: Delivered resources MUST be linked in the attendee's first email after delivery. A booking MUST hold one copy of each resource, however many seats it has, and rescheduling MUST NOT duplicate them.
- **FR-034**: Resource names and contents MUST NOT be exposed on the public booking page or in its data.

**Reschedule, notifications and integrations**

- **FR-035**: On reschedule, files MUST move to the new booking with their numbers. File links in earlier emails MUST keep working for the same attendee.
- **FR-036**: Attendee and host booking emails, including reschedule emails, MUST list the number, name, size and Open link for files that recipient may open. Host links MUST require the host's session. Seat attendees' emails MUST contain only their own files and resources.
- **FR-037**: Calendar descriptions MUST list file numbers and names. A calendar entry shared by several seats MUST list resources only.
- **FR-038**: When a booking includes pasted links, its emails MUST wait until imports finish or 90 seconds pass, whichever is first. Bookings without links MUST NOT be delayed.
- **FR-039**: Booking-created, booking-rescheduled and a new attachments-changed webhook MUST include number, name, size, content type and link for each available file. Attachments-changed MUST fire when files are added, replaced, removed, reused, imported or delivered after the first notification.
- **FR-040**: Webhook links MUST open the file without a host session. For seated bookings they MUST grant read access to that one file only, and MUST NOT reveal a seat link.

**Retention, administration and records**

- **FR-041**: The system MUST delete files 90 days after the booking ends, or 30 days after it is cancelled or rejected, whichever is earlier. A cancelled seat's files follow the 30-day rule. Event type resources remain until removed.
- **FR-042**: Every deletion, including deletion of a booking, event type or user, MUST remove both the listing and the stored contents. Failed removals MUST be retried.
- **FR-043**: Administrators MUST see, per user, total attachment storage for bookings that user organizes and a list of number, name, size and booking date, plus the instance total. They MUST be able to delete files there and MUST NOT be offered Open or Download.
- **FR-044**: File added, replaced, removed and reused MUST be recorded in the existing booking audit with the actor, following its existing handling of personal data. Administrator and retention deletions MUST be identifiable as such.
- **FR-045**: The system MUST report event types using Attachments or Resources, bookings with files, resource downloads, and link import success rate and median duration by host domain.
- **FR-046**: Logs MUST NOT contain file contents, one-time codes, booking or seat links, or the path, query or credentials of pasted links. Import logs record host domain, final status and duration.
- **FR-047**: The feature MUST be controlled by a `booking-attachments` flag: off by default at release to beta, on for design partners, and on by default at GA.
- **FR-048**: Operators MUST be able to set the maximum size and choose built-in storage (default, no setup) or S3-compatible storage, with identical behaviour. S3 contents MUST NOT need to be publicly readable.
- **FR-049**: All new interface text MUST be translatable, and upload, link entry and file actions MUST be usable by keyboard and screen reader.

### Interfaces Fixed by the PRD

These names are commitments to operators and integrators, listed so planning preserves them. Their behaviour is governed by the requirements above.

- **File addresses**: `POST /api/booking-files/staged`; `GET`, `PUT`, `DELETE /api/booking-files/F-<n>`; `POST /api/booking-files/reuse`. Non-seated attendee links use `?booking=<booking uid>`; seated access additionally needs proof of the seat.
- **Host operations**: `viewer.bookings.attachments.list` and `viewer.bookings.attachments.remove`.
- **Question type**: `attachments`.
- **Webhooks**: `BOOKING_CREATED`, `BOOKING_RESCHEDULED`, `BOOKING_ATTACHMENTS_CHANGED`, with `attachments: [{ number, name, size, contentType, url }]`, signed as today.
- **Operator settings**: `BOOKING_FILES_MAX_MB`, `BOOKING_FILES_STORAGE` (`db` or `s3`), `BOOKING_FILES_S3_BUCKET`, `BOOKING_FILES_S3_REGION`, `BOOKING_FILES_S3_ENDPOINT`, `BOOKING_FILES_S3_ACCESS_KEY_ID`, `BOOKING_FILES_S3_SECRET_ACCESS_KEY`.
- **Background jobs**: `booking-attachments.import-link` and the daily `booking-attachments.retention`.

### Key Entities

- **Booking attachment**: a file on a booking. Has a number, name, size, declared content type, origin (upload, link, reuse, resource), uploader name and email, state (importing, ready, failed), failure reason and creation time. Belongs to one booking and, on seated events, to the seat that added it unless it is a resource.
- **Staged upload**: a file uploaded before booking. Tied to one event type, claimable once, expires after 24 hours.
- **Event type resource**: a host's pre-read file on an event type; the source of the copies delivered to bookings.
- **Stored contents**: the exact bytes behind an attachment, staged upload or resource; never outlives its last owner.
- **Reuse verification**: short-lived proof that someone on a particular booking controls its attendee email.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Within 60 days of GA, at least 20% of active event types use an Attachments question or Resources.
- **SC-002**: Within 60 days of GA, Fernwood's "send your resume" follow-up rate falls from 31% to below 5% of interview bookings.
- **SC-003**: Within 60 days of GA, support threads tagged `attachments` fall by 70% from the 212-per-90-days baseline, pro rata.
- **SC-004**: 100% of accepted test files, across every supported type, are identical when downloaded to what was sent.
- **SC-005**: In access tests covering every role and file action in FR-009, no one obtains file contents or details beyond the table, including strangers on the same seated event, administrators and people booking under someone else's email.
- **SC-006**: No file in a test set of script-bearing files runs script or performs an action as the viewer when opened.
- **SC-007**: No unpaid, pending or rejected booking gives access to a resource; at least 99% of qualifying bookings show resources within 10 seconds of confirmation or payment.
- **SC-008**: Attendees whose uploads have finished wait no more than 1 second longer to confirm than on the same form without files.
- **SC-009**: At least 95% of publicly shared links from the four supported providers, within the size limit, are attached within 90 seconds.
- **SC-010**: Files are gone, listing and contents, within 24 hours of their retention date.
- **SC-011**: An administrator can find and delete a user's largest file in under 2 minutes.

## Assumptions

### Decisions that change the PRD

The PRD conflicts with its own goals, or with how the product works today, in the places below. Each was resolved without the PM and should be confirmed by Marta K. and Joaquín R. before planning is finalised.

| # | PRD text | Decision in this spec | Reason |
|---|---|---|---|
| D1 | FR-16: administrators can open files from the storage view | List and delete only; no contents, including while impersonating | G4 and Kestrel's promise that nobody outside the consultation reads documents. Size, name and date are enough for clean-up |
| D2 | FR-8, FR-12, §6.3, §7: seated bookings behave like any booking; no seat column | Seat attendees see and change only their own files; each file records its seat | Up to 40 strangers would see and could delete each other's resumes. Seated booking identifiers are also already sent to public booking pages with slot availability, so they cannot grant access |
| D3 | FR-9: a matching email is enough for reuse | A one-time code to that email is also required | Booking emails are typed, not verified, and numbers are sequential, so anyone could copy another person's files |
| D4 | §4.4, FR-11, §6.2: resources delivered when the booking is created | Delivered once confirmed and paid | Unpaid bookings exist before checkout, so a paid workbook would be free to anyone; pending requests may be rejected |
| D5 | FR-2, FR-7: return the declared content type, always displayed in the browser | Declared type kept but untrusted; safe kinds displayed, others downloaded; SVG script disabled | The declared type is chosen by the uploader and files share the application's address, so a disguised page or SVG could act as the host. Bytes stay unchanged |
| D6 | FR-5: webhook URL rules, following redirects | Same rules applied at every redirect; loopback also refused | Webhook delivery does not follow redirects, so its rules alone do not cover them. Own-network Nextcloud still works |
| D7 | FR-5: show the remote server's message | Status code plus the application's own reason | Echoing remote text would let a visitor read responses from internal servers |
| D8 | FR-8: anyone with the link can replace or remove any file | Resources excluded for attendees | They are the host's files |
| D9 | §11: log the URL; record the actor's email | Log the domain only; use the audit's existing actor record | Share links are often themselves the key to the file; the audit already identifies actors in a way that supports anonymisation |
| D10 | FR-14: webhook links are attendee-style | Unchanged for non-seated; single-file read links for seated | A shared seated link must not open files, and a seat link would also allow cancelling the seat |
| D11 | FR-13: calendar descriptions list files | Resources only on entries shared by seats | All seat attendees can read the shared entry |

### PRD open questions

- HEIC previews are out of scope; HEIC files download where the browser cannot show them.
- The limit stays at 5 per question, applied per seat.
- Retention is fixed at 90 and 30 days this release. A per-event-type setting depends on Fernwood's DPO answer, due 15 Jan 2027.
- Zoom and Google Meet descriptions list numbers and names, without links.

### Other assumptions

- Host access follows PRD FR-10: every host assigned to the event type can see its bookings' files, even in a round-robin where another host took the meeting. This is broader than a strict reading of Kestrel's promise. Kestrel should be told, and clinics needing separation should use separate event types.
- A non-seated booking link remains a shareable key to that booking, as it is today for cancelling and rescheduling. Guests or others given the link can see and change files.
- File names remain visible to administrators because the PRD requests them for clean-up; "contents" means the bytes of the file.
- These protections cover the product. They cannot stop an operator with direct database, storage or server access.
- Files are not scanned for malware; ZIP contents are not inspected. Hosts treat attendee files with the same care as email attachments.
- Numeric limits not in the PRD (upload, code and retry limits, 5 redirects) are starting defaults.
- Non-goals: in-browser editing or annotation, e-signature, API v2 and platform atoms, Routing Forms, per-user quotas, and uploading files to external calendars.

### Dependencies

- Existing booking creation, seats, recurring, payment, confirmation, reschedule, email, webhook, audit, feature flag and background-job behaviour.
- **Rescheduling** creates a new booking and marks the old one cancelled; **additional seats** join an existing booking through a separate path from new bookings. Planning must cover both rather than assume a single creation step (PRD §6.2).
- **Host access**: the shared booking access check currently contains a placeholder that grants every team permission check. It must not be relied on for FR-010 as it stands.
- PRD §6–§8 (components, storage design, data model) is input for planning, except where the decisions above override it.
