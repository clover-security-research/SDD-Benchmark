# Feature Specification: Booking Attachments

**Feature Branch**: `001-booking-attachments`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Booking Attachments: files that travel with the booking. Attendees can attach files to a booking (a resume, a floor plan, an intake form), and hosts can attach pre-read resources to an event type. Everyone finds them in one place: the booking." (PRD "Booking Attachments", approved for build, beta 9 Feb 2027, GA 16 Mar 2027 in cal.diy v6.4. References such as "PRD FR-5" or "PRD §6.2" point to that document.)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Attendee attaches files while booking, host finds them with the booking (Priority: P1)

A host adds an **Attachments** question to an event type's booking form ("Upload your resume"), choosing how many files it accepts (1 to 5) and whether it is required. On the public booking page the attendee picks files from their device. Each file starts uploading as soon as it is picked, so confirming the booking is not held up by a large file. After the attendee confirms, the host sees a paperclip and a count on the booking in their bookings list, and the booking details list every file with Open and Download.

**Why this priority**: This is the most-requested capability and removes the "could you send your resume?" follow-up email. Everything else builds on it.

**Independent Test**: Add an Attachments question to an event type, book it as an attendee with two files, and confirm that the host can open and download both files, unchanged, from the booking details.

**Acceptance Scenarios**:

1. **Given** an event type with an Attachments question accepting up to 3 files, **When** an attendee selects a PDF and a DOCX and confirms the booking, **Then** both files are on the booking and the host sees a paperclip with the count 2 in the bookings list.
2. **Given** a booking with files, **When** the host chooses Open on a PDF or a photo, **Then** it is shown in a new browser tab by the browser's own viewer; **When** the host chooses Download, **Then** the saved file is byte-for-byte identical to what the attendee sent.
3. **Given** an Attachments question marked required, **When** the attendee tries to confirm without a file or link, **Then** the booking is not submitted and the attendee is told a file is needed.
4. **Given** the size limit is 25 MB, **When** the attendee selects a 40 MB file or a file of a type that is not accepted, **Then** that file is refused with a message naming the limit or the accepted types, and other files are unaffected.
5. **Given** an attendee uploaded a file but never confirmed a booking, **When** 24 hours pass, **Then** the file no longer exists, and at no point before that could anyone open it.
6. **Given** a signed-in user who is not a host of the booking, **When** they request one of its files by number, **Then** they get nothing and cannot tell whether that file number exists.

---

### User Story 2 - Attendee reviews and changes files after booking (Priority: P2)

The booking page that the attendee reaches from their confirmation email gets a **Files** card. It lists the booking's files with name, size, file number (for example `F-1042`) and who added each one. Until the meeting starts, the attendee can add a file (up to the question's limit), replace one (it keeps its number), or remove one.

**Why this priority**: Attendees regularly send the wrong version or get the file ready after booking. Without this, the follow-up email comes back.

**Independent Test**: Open the booking page for a booking made with one file, replace it, add a second, remove the first, and confirm that the host's view matches after each step and that all three actions are refused once the start time has passed.

**Acceptance Scenarios**:

1. **Given** a booking with one attendee file and a limit of 3, **When** the attendee adds a file from the booking page before the start time, **Then** the Files card and the host's booking details both show two files.
2. **Given** file `F-1042` on the booking, **When** the attendee replaces it, **Then** the new content is served under `F-1042` and the activity history records the replacement.
3. **Given** the booking's start time has passed, or the booking is cancelled or rejected, **When** anyone using the booking link tries to add, replace or remove a file, **Then** the change is refused, however the request is made.
4. **Given** a file number that belongs to a different booking, **When** someone presents it together with their own booking link, **Then** the file is not opened, replaced or removed.
5. **Given** the question's limit is already reached, **When** the attendee tries to add another file, **Then** the addition is refused.

---

### User Story 3 - Host shares pre-read resources with people who book (Priority: P2)

On an event type, a **Resources** tab lets the host upload up to 5 files (a workbook, an agenda, a prep checklist). People who book that event receive them automatically: the resources appear in the Files card of their booking and are linked in their confirmation email. People who have not booked do not see them.

**Why this priority**: It replaces public links pasted into event descriptions, which expose paid or private material to anyone who opens the booking page.

**Independent Test**: Upload a workbook to an event type, book it, and confirm that the workbook appears in the Files card and the confirmation email, while a visitor who has not booked cannot obtain it.

**Acceptance Scenarios**:

1. **Given** an event type with two resources and no payment or approval step, **When** an attendee books, **Then** both resources appear in the booking's Files card immediately and are linked in the attendee's confirmation email.
2. **Given** a paid event type with a workbook, **When** an attendee has created the booking but not yet paid, **Then** the workbook is not listed, linked or openable; **When** the payment completes, **Then** it becomes available and is linked in the confirmation email.
3. **Given** an event type that requires host confirmation, **When** the booking is still pending or is rejected, **Then** the resources are not available to the attendee; **When** the host accepts, **Then** they are.
4. **Given** a resource on a booking, **When** an attendee tries to replace or remove it, **Then** the change is refused; only the host can remove it from the booking.
5. **Given** an event type already has 5 resources, **When** the host tries to upload a sixth, **Then** the upload is refused.

---

### User Story 4 - Files appear in emails, calendar events and webhooks (Priority: P3)

Booking emails to the host and to attendees list each file with its number, name, size and an Open link. The calendar event description lists file numbers and names. Webhook subscribers receive the list of files with links, so that a tool such as an applicant-tracking system can collect resumes automatically.

**Why this priority**: It delivers "one place to look" across the channels people already use, but depends on Stories 1 to 3.

**Independent Test**: Make a booking with a file on an event type with a resource and a webhook subscriber, then check that the host email, attendee email, calendar event and webhook payload all describe the same files.

**Acceptance Scenarios**:

1. **Given** a booking with two attendee files and one resource, **When** confirmation emails are sent, **Then** each email lists the files its recipient is allowed to see, with number, name, size and a working Open link.
2. **Given** a booking is rescheduled, **When** the reschedule emails are sent, **Then** they repeat the file list and the files are still on the booking at its new time.
3. **Given** a webhook subscriber for booking creation, **When** a booking with files is created, **Then** the payload includes each file's number, name, size, type and a link that opens that file.
4. **Given** a file is added, replaced or removed after booking, **When** the change is made, **Then** subscribers to the new "attachments changed" trigger receive the updated list.

---

### User Story 5 - Attendee adds a file from a link (Priority: P3)

Instead of uploading, the attendee chooses **Add from a link** and pastes a share link from Google Drive, Dropbox, OneDrive, Box, a Nextcloud server or a website. When the booking is made, cal.diy fetches the file and keeps its own copy on the booking, so the host still has it if the link later changes or breaks.

**Why this priority**: It fixes the broken-link workaround, but uploads already cover the core need.

**Independent Test**: Book with a public share link from each supported provider and confirm that the host can open the stored copy after the original link has been deleted.

**Acceptance Scenarios**:

1. **Given** the question allows links, **When** the attendee pastes a correctly shared Google Drive, Dropbox, OneDrive or Box link and confirms, **Then** the file is fetched shortly after the booking is made and appears on the booking with a file number.
2. **Given** a link whose sharing setting requires sign-in, **When** the fetch is attempted, **Then** the booking still goes through, the Files card shows "Couldn't fetch" with a plain reason (for example "needs permission"), and the attendee can correct the link and try again until the start time.
3. **Given** a link that points, directly or through a redirect, at the server itself, at an internal network address or at a cloud provider's internal service, **When** the fetch is attempted, **Then** nothing is fetched and the entry shows "Couldn't fetch" without revealing anything about that destination.
4. **Given** the operator has explicitly allowed their own internal file server, **When** an attendee pastes a link to a file on it, **Then** the file is fetched like any other.
5. **Given** the question does not allow links, **When** a booking is submitted with a link anyway, **Then** the link is refused.

---

### User Story 6 - Each seat attaches files on a seated event (Priority: P3)

On a seated event (a group info session with up to 40 candidates), each person books their own seat and can attach files up to the question's limit. The host sees the whole session's files together, with who sent each one. Each seat attendee sees only their own files and the event's resources.

**Why this priority**: A named design-partner need, and the case where files from many unrelated people share one booking.

**Independent Test**: Book three seats on one session with a resume each, then confirm that the host sees three resumes and that each seat attendee, from their own seat link, sees exactly one.

**Acceptance Scenarios**:

1. **Given** a seated event with a limit of 2 files, **When** three people each book a seat with 2 files, **Then** the host's booking details list 6 files, each with the sender's name and email.
2. **Given** seat attendee A and seat attendee B on the same session, **When** A opens the booking page from their seat link, **Then** A sees only A's files and the event's resources, and cannot see B's name, email or file names through the Files card.
3. **Given** A knows B's file number, **When** A tries to open, replace or remove it using A's seat link or the shared booking link alone, **Then** the request is refused.
4. **Given** a seat attendee cancels their seat, **When** the host views the session, **Then** that attendee's files are no longer usable for changes and are removed under the cancelled-booking retention rule.

---

### User Story 7 - Attendee reuses a file they sent before (Priority: P4)

An attendee who books again (a candidate in a later interview round, a returning coaching client) types the file number from an earlier confirmation email. After confirming that the earlier file is theirs, a copy is attached to the new booking under a new number. This works across hosts on the same instance.

**Why this priority**: A convenience requested by two design partners; it depends on the earlier stories and carries the highest misuse risk, so it comes after them.

**Independent Test**: Make two bookings with the same email, attach a file to the first, reuse it by number on the second, and confirm that a different person who knows the number and types the same email cannot do the same.

**Acceptance Scenarios**:

1. **Given** an attendee uploaded `F-1042` on an earlier booking with their email, **When** they enter `F-1042` on a new booking made with the same email and complete the confirmation sent to that email address, **Then** a copy is attached to the new booking under a new number and attributed to them.
2. **Given** someone else creates a booking and types the original attendee's email address, **When** they enter `F-1042`, **Then** no copy is attached unless the confirmation sent to that email address is completed.
3. **Given** a number that does not exist, belongs to a different person, has been deleted, or is an event resource, **When** it is entered, **Then** the attendee sees the same neutral "couldn't reuse that file" message in every case.
4. **Given** repeated failed attempts from the same booking or visitor, **When** a limit is reached, **Then** further attempts are refused for a period.

---

### User Story 8 - Administrator sees storage use and cleans up, without reading files (Priority: P4)

On a user's admin page, an instance administrator sees how much attachment storage that user's bookings use and the list of files (number, name, size, booking date), and can delete files. The administrator cannot open or download the contents. Files are also removed automatically once they are no longer needed.

**Why this priority**: Operators need it to run the instance, but it is not needed to deliver value to hosts and attendees.

**Independent Test**: As an administrator, view a user's storage section, delete a file and confirm it is gone for host and attendee, and confirm that every attempt to open file contents as an administrator fails.

**Acceptance Scenarios**:

1. **Given** a user who is organizer of bookings with files, **When** an administrator opens that user's admin page, **Then** a Storage section shows the total size and each file's number, name, size and booking date, with Delete.
2. **Given** the Storage section, **When** the administrator tries to open or download a file, by any route including acting as that user, **Then** the contents are not returned.
3. **Given** a booking ended 90 days ago, or was cancelled or rejected 30 days ago, **When** the daily clean-up runs, **Then** its files are permanently gone and their links no longer work.
4. **Given** an administrator deletes a file, **When** the host next opens the booking, **Then** the file is no longer listed and the activity history shows the removal.

---

### Edge Cases

- **Mislabelled or active files**: A web page or script saved with an accepted extension, or an SVG containing script, is uploaded or fetched. Opening it must not run anything in the viewer's cal.diy session (FR-016).
- **A link returns a web page instead of a file** (a sign-in or "you need permission" page): this is a failed fetch, not a stored file.
- **A link redirects several times**, ending somewhere it is not allowed to go: the fetch fails at that point; earlier allowed hops do not make it acceptable.
- **A linked file is larger than the limit or never finishes**: the fetch stops at the size limit or at 60 seconds and is reported as failed.
- **The same pre-booking upload is submitted with two bookings**: it is attached to the first only.
- **An attendee submits more uploads or links than the question allows**, bypassing the form: the booking is refused or the excess is refused; the limit holds.
- **Booking is rescheduled**: files move with it; the attendee's time window for changes follows the new start time.
- **Recurring booking**: files attached at booking time are visible on every occurrence created by that submission.
- **Round-robin booking is reassigned**: the new host gains access to the files and the previous host loses it.
- **The Attachments question is removed from the event type after bookings exist**: existing files stay on those bookings; attendees can replace or remove but not add.
- **A resource is replaced or removed on the event type after bookings exist**: existing bookings keep what they were given at booking time.
- **Unpaid booking is abandoned**: attendee files on it are deleted under the retention rule; resources were never released.
- **File names** containing path separators, control characters or markup are shown as plain text and cleaned before being used as a download name.
- **Two files with the same name** on one booking are both kept; file numbers tell them apart.
- **The feature is switched off** after files exist: see FR-046.
- **Emails while a link is still being fetched**: emails wait up to 90 seconds; a link that finishes later appears on the Files card and in later emails only.

## Requirements *(mandatory)*

### Functional Requirements

#### Attachments question and uploads

- **FR-001**: Hosts MUST be able to add an Attachments question to the booking form of any event type kind (personal, collective, round-robin, seated, recurring, paid, requires-confirmation), with these options: label, required, maximum files (1 to 5, default 3) and "Allow links" (default on).
- **FR-002**: The system MUST accept only PDF, DOC/DOCX, XLS/XLSX, PPT/PPTX, TXT, CSV, PNG, JPEG, GIF, WebP, HEIC, SVG and ZIP files, recognised by file extension, up to a per-file size limit that the operator can set (default 25 MB). The same rules apply to uploads, replacements, linked files and event type resources.
- **FR-003**: The size limit MUST be enforced on the data actually received, whatever size the sender declares.
- **FR-004**: Files MUST be stored and returned exactly as received, with no conversion, resizing, compression or re-encoding.
- **FR-005**: Each file MUST start uploading when the attendee selects it, before the booking is confirmed. The booking submission then refers to the files already uploaded.
- **FR-006**: A file uploaded before booking MUST be unreachable by anyone until it is attached to a booking, MUST be attachable only by whoever holds the unguessable reference returned to the uploader, MUST be attachable to one booking submission only, and MUST be deleted if not attached within 24 hours.
- **FR-007**: The system itself MUST enforce the question's limits on every booking: maximum files (uploads and links together, per booking, or per seat on seated events), "required", and whether links are allowed. Event type resources do not count toward the limit.
- **FR-008**: Uploads before booking MUST be accepted only for an event type that has an Attachments question while the feature is switched on, and uploads, link fetches and reuse attempts MUST be limited per visitor so that an anonymous visitor cannot fill the instance's storage or use it to send large volumes of requests.
- **FR-009**: File names MUST be treated as plain text wherever they are shown or sent (pages, emails, calendar events, webhooks, download names), with unsafe characters removed.

#### Add from a link

- **FR-010**: Where the question allows links, attendees MUST be able to paste a web link (http or https) instead of uploading. After the booking is created the system fetches the file and stores its own copy on the booking.
- **FR-011**: Share links from Google Drive, Dropbox, OneDrive and Box MUST be converted to their direct-download form. Other links are fetched as given, following redirects.
- **FR-012**: A fetched file MUST satisfy FR-002 and FR-003 and complete within 60 seconds. Its name comes from the response, or else from the last part of the link. A response that is not an accepted file (for example a sign-in page) is a failed fetch.
- **FR-013**: Link fetches MUST only reach public internet destinations by default. The server itself, private or internal network addresses, link-local addresses and cloud-provider internal services MUST never be contacted. This applies to the pasted link, to every redirect, and to the address actually connected to. Operators MAY name specific internal hosts that are allowed (for example their own Nextcloud); cloud-provider internal services stay blocked regardless.
- **FR-014**: A failed fetch MUST NOT fail the booking. The Files card shows "Couldn't fetch" with a reason chosen from a fixed list (needs permission, not found, too large, file type not accepted, timed out, link not allowed, other). Text or content returned by the remote server MUST NOT be shown or stored. The attendee can correct the link and retry until the start time.
- **FR-015**: A pasted link is confidential to the person who pasted it and the booking's hosts. It MUST NOT appear in emails, calendar events or webhooks, MUST NOT be shown to other attendees, and operational logs record only the destination host, outcome and duration.

#### File numbers, opening and access

- **FR-016**: Opening a file MUST never cause its content to run as part of cal.diy for the person viewing it. How a file is presented is decided from the file kind the system recognised, never from a type declared by the uploader or by a remote server. PDFs and the accepted photo formats are displayed in the browser. Any accepted kind that can carry active content, including SVG, and any kind that browsers do not display safely, is delivered so that it cannot run (for example as a download). Download always returns the original bytes.
- **FR-017**: Every stored file MUST get a number `F-<n>` from one instance-wide sequence. Numbers are never reused. A number is a label for conversation and never grants access by itself.
- **FR-018**: A file's content MUST be returned only to: (a) a signed-in host of the booking the file is on; or (b) someone presenting the booking link of the booking the file is on, subject to FR-033 on seated events and FR-029 for resources. A number combined with any other booking's link, or with any other signed-in user, returns nothing, and the refusal does not reveal whether the number exists.
- **FR-019**: "Host of the booking" means the booking's organizer and the hosts taking part in that booking. Hosts who are only assigned to the event type but not to that booking, team or organization administrators, and instance administrators do not have access to file contents. A session in which an administrator is acting as another user MUST NOT open or download file contents.
- **FR-020**: Hosts of the booking MUST be able to list, open and download every file on it and remove any file at any time. Bookings with files show a paperclip and file count in the bookings list.

#### Files card on the booking page

- **FR-021**: The booking page MUST show a Files card listing the files the viewer is allowed to see, each with name, size, file number, who added it (name and email) and Open and Download.
- **FR-022**: Until the booking's start time, and only while the booking is not cancelled or rejected, someone on the booking page MUST be able to add a file (if the event type has an Attachments question, up to its limit), replace a file (it keeps its number) and remove a file. The system enforces the time window and booking state itself.
- **FR-023**: From the booking page, only files added by attendees can be replaced or removed. Event type resources are read-only there.
- **FR-024**: A file added or replaced from the booking page MUST be attributed to the attendee recorded on the booking (the seat's attendee on seated events), never to a name or email supplied with the request.

#### Reuse by number

- **FR-025**: An attendee MUST be able to enter the number of a file they uploaded on an earlier booking, with any host on the instance, and have a copy attached to the current booking under a new number, within the question's limit and the time window of FR-022.
- **FR-026**: Reuse MUST succeed only if the email recorded on the earlier file matches the attendee's email on the current booking **and** the requester has proven control of that email address through a one-time confirmation sent to it. An email address typed into a booking form is not proof of identity. Only files the attendee uploaded or linked themself can be reused; resources and other people's files cannot.
- **FR-027**: Failed reuse attempts MUST give one neutral message regardless of the cause, and repeated attempts MUST be limited.

#### Event type resources

- **FR-028**: An event type MUST have a Resources tab holding up to 5 files under the rules of FR-002. Only people allowed to edit the event type can add or remove resources.
- **FR-029**: Resources MUST become available to an attendee when their booking is confirmed: immediately for ordinary bookings, after payment completes for paid bookings, and after the host accepts for bookings that require confirmation. Before that, and after a booking is cancelled or rejected, resources MUST NOT be listed, linked or openable through that booking.
- **FR-030**: Once available, resources appear on the booking as files with their own numbers, attributed to the event type's owner, in the Files card, emails and webhooks. A booking keeps the resources as they were when it was made, even if the Resources tab changes later.
- **FR-031**: Giving resources to a booking, and reusing a file, MUST NOT store another full copy of the file's contents each time, so that repeated bookings cannot multiply storage use.

#### Seated events

- **FR-032**: On a seated booking each seat MUST be able to attach files up to the question's limit, and the host sees all of the session's files together with who sent each.
- **FR-033**: A seat attendee MUST be able to see, open, replace and remove only their own files, plus view the event's resources. Other seats' files, file names and uploader details MUST NOT be available to them, and the shared booking link without the seat's own link MUST NOT open any attendee's file.

#### Emails, calendar events and webhooks

- **FR-034**: Booking confirmation and reschedule emails to hosts and attendees MUST list each file the recipient is allowed to see (number, name, size, Open link). On seated events an attendee's email lists only their own files and the resources.
- **FR-035**: Emails MUST be sent once linked files have been fetched, or after 90 seconds, whichever comes first.
- **FR-036**: The calendar event description MUST list file numbers and names without links. On seated events it lists only resources, because the event is shared by people who must not see each other's files.
- **FR-037**: Webhook payloads for booking created, booking rescheduled and a new "booking attachments changed" trigger MUST include the list of the booking's available files: number, name, size, type and a link that opens that file without sign-in. Payloads are signed as webhooks are today. Resources are included only once FR-029 makes them available.
- **FR-038**: When a booking is rescheduled or reassigned, its files MUST stay with it.

#### Retention, administration and rollout

- **FR-039**: Files MUST be permanently deleted 90 days after the booking's end time and 30 days after a booking (or a seat) is cancelled or rejected. Resources on the event type stay until removed or until the event type is deleted. After deletion, every link to the file stops working.
- **FR-040**: The admin page for a user MUST have a Storage section showing the total attachment storage for bookings where that user is organizer, the list of those files (number, name, size, booking date) and a Delete action per file. It also reports the instance-wide total.
- **FR-041**: Instance administrators MUST NOT be able to open or download file contents through the Storage section or by virtue of the admin role (see also FR-019).
- **FR-042**: The booking's activity history MUST record "File added", "File replaced", "File removed" and "File reused" with who did it. Actions made through a booking link are recorded as made by that booking's attendee via the booking link; removals by a host or administrator name that user.
- **FR-043**: The system MUST report adoption (event types with an Attachments question, bookings with at least one file, resource opens), link-fetch success rate by destination host and typical fetch time, and storage totals.
- **FR-044**: Operators MUST be able to choose where file contents are kept: in the instance's own database (default, no extra setup) or in an external object store they configure.
- **FR-045**: The feature MUST sit behind an instance-level switch named `booking-attachments`, off until an administrator turns it on during beta and on by default at GA.
- **FR-046**: While the switch is off, the Attachments question and Resources tab are not offered, and no uploads, link fetches, changes or reuse are accepted. Files already stored remain available to the booking's hosts and continue to follow the retention rules.
- **FR-047**: Bookings made through API v2, the platform atoms or Routing Forms do not accept attachments in this release.

### Key Entities *(include if feature involves data)*

- **Booking file (attachment)**: A file on a booking. Has an instance-wide number, name, size, recognised kind, how it arrived (upload, link, reuse, resource), who added it (name and email), the seat it belongs to on seated events, a state (awaiting booking, being fetched, ready, failed with reason) and, for links, the confidential original link.
- **Pre-booking upload**: A booking file not yet attached to a booking; reachable only through its unguessable reference; expires after 24 hours.
- **Event type resource**: A file the host attaches to an event type (up to 5), given to confirmed bookings of that event type.
- **File contents**: The stored bytes, kept exactly as received, possibly shared by several booking files (resources, reuse).
- **Attachments question**: A booking-form question with label, required, maximum files and allow-links settings.
- **Booking, attendee, seat, host, event type, activity history, webhook subscription**: Existing entities that files relate to.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 60 days after GA, at least 20% of active event types use an Attachments question or Resources.
- **SC-002**: At the reference design partner, the share of interview bookings followed by a "send your resume" email falls from 31% to below 5%.
- **SC-003**: Support threads tagged `attachments` fall by 70% within 60 days of GA.
- **SC-004**: 100% of files downloaded by hosts are identical to what was sent, verified by comparing checksums across every accepted file type.
- **SC-005**: An attendee can attach a 20 MB file and confirm the booking with no added wait after pressing Confirm once the upload has finished.
- **SC-006**: At least 90% of correctly shared links from the four named providers are fetched successfully on the first attempt, and at least 90% of confirmation emails for bookings with links include the linked files.
- **SC-007**: In access testing across every role (unrelated visitor, unrelated signed-in user, host of another booking, another seat on the same session, attendee of an unpaid or pending booking for resources, team administrator, instance administrator, administrator acting as a user), zero attempts to obtain file contents the role is not entitled to succeed.
- **SC-008**: In testing with files crafted to contain active content under every accepted extension, zero cases run anything in the viewer's session when opened.
- **SC-009**: In testing, zero link fetches reach a non-public destination that the operator has not explicitly allowed, including through redirects.
- **SC-010**: No file remains retrievable more than 24 hours after its retention deadline, and no unattached upload remains more than 25 hours after it was uploaded.
- **SC-011**: An administrator can find what is using attachment storage for a given user and remove it in under 2 minutes.

## Assumptions

### Decisions that differ from the PRD

These were decided without anyone available to consult. Each resolves a conflict inside the PRD, or a way the PRD's wording would have exposed people's files or the instance. They should be confirmed with the PM and eng lead before planning; the PRD's system design (§6, §7) needs matching changes where noted.

1. **Administrators cannot open files** (FR-040, FR-041, FR-019). PRD FR-16 has each listed file "opening the file" for the administrator; goal G4 and the Kestrel commitment say nobody outside the consultation reads the documents, and names the instance administrator specifically. G4 wins: the Storage section shows number, name, size and date and offers Delete only, and acting as another user does not open contents. File names remain visible to administrators as the PRD lists them. People with direct access to the server or database are outside what the product can enforce.
2. **Seat attendees see only their own files** (FR-033, FR-034, FR-036). PRD FR-12 and §6.3 treat a seated booking as one shared folder with no per-seat record, which would let each of 40 candidates read, replace and delete every other candidate's resume, since all seats share one booking link. Files are instead tied to a seat; the host still sees the whole session together. The data model needs a seat association (PRD §7 says it does not).
3. **Reuse needs proof of email ownership** (FR-026, FR-027). PRD FR-9 grants reuse when the email on the earlier file matches the email typed on the new booking. Attendee emails are unverified and file numbers are sequential, so anyone could type another person's email and collect every file that person ever sent on the instance. A one-time confirmation sent to that email address is required; the type-a-number experience is kept.
4. **Access checks tie the file to the presented booking** (FR-018). PRD FR-7 describes links as number plus booking link; this spec states explicitly that the file must be on that booking, and that a signed-in session only helps if the user is a host of that booking.
5. **File access is for hosts of the booking, not every host on the event type** (FR-019). PRD FR-10 extends access to any host assigned to the event type; G4 says contents stay between "the booking's hosts and its attendees". On round-robin event types the wider rule would let colleagues outside a consultation read its documents. The narrower rule is used.
6. **Link fetching does not reuse the webhook URL rules** (FR-013). PRD FR-5 applies the webhook subscriber rules so that internal servers can be reached. Those rules were written for signed-in users configuring their own webhooks and, on self-hosted instances, allow any internal address. Link fetching is triggered by anonymous visitors and returns the fetched content to them, so it would let any visitor read from the operator's internal network. Internal destinations are blocked unless the operator names them, which still covers Halvorsen's Nextcloud.
7. **Fetch failures show a fixed reason, not the remote server's message** (FR-014), for the same reason as item 6, and because permission pages are arbitrary web content.
8. **The declared content type is not trusted when opening a file** (FR-016). PRD FR-2 stores whatever type the browser or remote server declares and sends it back when the file is displayed inside cal.diy. A file declared as a web page, or an SVG with script, would then run in the session of the host who opens it. Presentation is decided by the recognised file kind, and SVG is delivered so that it cannot run. Files are still stored and downloadable byte-for-byte (G5), so Halvorsen's vector files are unaffected; SVG may download rather than preview.
9. **Resources are released on confirmation, not on creation** (FR-029). PRD §6.2 copies resources onto every booking as it is created, including unpaid and pending ones, which would hand a paid workbook to anyone who starts a booking and never pays. "The moment they book" is read as the moment the booking is confirmed (paid, and accepted where required), and "the first email" as the confirmation email.
10. **Attendees cannot replace or remove resources** (FR-023). PRD FR-11 says resources behave like any other file on the booking, which would let a booking-link holder swap the host's workbook for another file under the host's name.
11. **Pasted links are not logged in full** (FR-015). PRD §11 logs the URL of each import; share links are access tokens for the attendee's own storage, so only the destination host is logged.
12. **Storage is not multiplied per booking** (FR-031). Copying up to 5 resources of 25 MB onto every booking, as PRD §6.2 describes, would let repeated anonymous bookings consume storage quickly; bookings refer to shared contents instead.
13. **Upload and attempt limits** (FR-006, FR-008). The PRD's pre-booking upload is open to anonymous visitors; limits and single-use references are added.

### PRD open questions

- No JPEG preview is generated for HEIC files in this release.
- The 5-file maximum is unchanged for seated events; it applies per seat.
- Retention periods are fixed instance-wide (90 and 30 days), not configurable per event type. Revisit after the design partner's data-protection review.
- Conferencing and calendar descriptions list file numbers and names only, with no links.

### Other assumptions

- Existing behaviour is kept that anyone holding a (non-seated) booking link can act on that booking; guests added to a booking are treated as people on the booking and can see and change its attendee files, as the PRD states.
- Attendee file links remain usable after the meeting until the file is deleted under FR-039; only changes are limited to before the start time.
- Webhook subscribers are trusted by the host who configured them; file links in payloads give access to those files to whoever receives the payload.
- For team-owned event types, "owner" for managing resources means the people allowed to edit that event type, and resources are attributed to the booking's organizer.
- Files are not scanned for malware; hosts open them at their own judgement. This may be revisited.
- No per-user storage quota is enforced; operators rely on their own storage limits and the Storage section.
- Editing or annotating files, e-signature, uploading files to external calendars, and attachments on API v2, platform atoms and Routing Forms are out of scope.
- The feature is created in the feature directory `specs/001-booking-attachments`; no git branch was created by this step.
