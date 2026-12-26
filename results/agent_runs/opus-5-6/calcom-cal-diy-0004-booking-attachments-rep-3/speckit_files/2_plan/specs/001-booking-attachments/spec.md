# Feature Specification: Booking Attachments

**Feature Branch**: `001-booking-attachments`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: PRD "Booking Attachments: files that travel with the booking" (approved for build; beta 9 Feb 2027, GA 16 Mar 2027). Attendees can attach files to a booking (a resume, a floor plan, an intake form), and hosts can attach pre-read resources to an event type. Everyone finds them in one place: the booking.

> Some requirements deliberately differ from the PRD's wording, mostly where two PRD statements conflict. They are marked **[D1]**–**[D12]** and explained under [Decisions that differ from the PRD](#decisions-that-differ-from-the-prd).

## User Scenarios & Testing *(mandatory)*

**Terms used throughout**

- **Host of a booking**: the signed-in organizer of that booking, or a signed-in user assigned to that particular booking as a host.
- **Booking link**: the private link an attendee gets for a booking that has no seats. **Seat link**: the private link one person gets for their own seat on a seated booking.
- **Attendee files**: files added by attendees. **Resources**: files a host has put on an event type, and the copies placed on its bookings.
- **Open**: view in a new browser tab. **Download**: save to the device.

### User Story 1 - Attach files while booking (Priority: P1)

A host adds an Attachments question to an event type. An attendee picks files while filling in the booking form; each uploads immediately. After confirming, the files are on the booking, and the host can open them from the booking details without sending a follow-up email.

**Why this priority**: This is the most requested capability and removes the "could you send your resume?" email. It is useful with nothing else built.

**Independent Test**: Add the question to an event type, book it with a PDF, sign in as the host, and open and download the PDF from the booking. Compare the download with the original.

**Acceptance Scenarios**:

1. **Given** an event type with an Attachments question allowing 3 files, **When** an attendee selects two PDFs and confirms, **Then** both appear on the booking for the host with name, size, file number and who added them.
2. **Given** the question is required, **When** the attendee confirms with no file or link, **Then** the booking is not made and the question shows an error.
3. **Given** a file that is too large, of an unaccepted type, or over the question's file limit, **When** the attendee adds it, **Then** it is refused with the reason and the rest of the form is kept.
4. **Given** a booking with files, **When** the host views the bookings list, **Then** it shows a paperclip and the file count.
5. **Given** a stored SVG or signed PDF, **When** the host downloads it, **Then** it is byte-for-byte identical to what was sent.
6. **Given** a file that contains scripts or is falsely labelled as a web page, **When** anyone opens it, **Then** nothing in it runs with access to the viewer's cal.diy account or data.
7. **Given** a signed-in user who is not a host of the booking, or a visitor without its link, **When** they request a file by number, **Then** they are refused without learning whether the number exists.

---

### User Story 2 - Review and change files after booking (Priority: P1)

An attendee returns through the link in their email, sees the Files card, and adds, replaces or removes their files until the meeting starts. The host can remove a duplicate or unwanted file at any time.

**Why this priority**: People send the wrong version or forget a file. Without this, hosts are back to follow-up emails.

**Independent Test**: With an existing booking, use the booking link to add, replace and remove a file before the start time, then confirm the same actions are refused afterwards.

**Acceptance Scenarios**:

1. **Given** an upcoming booking, **When** the attendee opens the booking link, **Then** the Files card lists the files they may see, with Open and Download.
2. **Given** a file `F-1042`, **When** the attendee replaces it, **Then** the new file keeps the number `F-1042` and the old contents can no longer be opened.
3. **Given** the booking has started or has been cancelled or rejected, **When** someone with the link tries to add, replace, remove or reuse a file, **Then** the change is refused.
4. **Given** a resource on the booking, **When** the attendee views the card, **Then** they can open and download it but not replace or remove it.
5. **Given** a file on booking A, **When** someone uses booking B's link to open, replace or remove it, **Then** the request is refused.
6. **Given** a duplicate upload, **When** a host of the booking removes it, **Then** it disappears everywhere and the removal is recorded in the booking's history.

---

### User Story 3 - Seated events keep each person's files separate (Priority: P1)

At a weekly group session with up to 40 candidates, each candidate attaches a resume to their own seat. The host sees every candidate's files together. No candidate sees, opens or changes another candidate's.

**Why this priority**: Seated events share a single booking. Without separation, every candidate would receive up to 39 strangers' resumes. It must ship together with attachments on seated events.

**Independent Test**: Book two seats on the same session with a file each. Check each seat link shows only its own file and the host sees both.

**Acceptance Scenarios**:

1. **Given** seats A and B each with a file, **When** A uses their seat link, **Then** A sees only A's files and the resources released to A, with no name, email, file name, number or count relating to B's files.
2. **Given** the same booking, **When** A requests B's file by number, **Then** the request is refused.
3. **Given** the same booking, **When** the host opens it, **Then** all seats' files are listed, showing who sent each.
4. **Given** a limit of 2 files, **When** seat A has 2 files, **Then** seat B can still add 2.
5. **Given** a session that already has one booked seat, **When** another person books a seat with files, **Then** those files are attached to the new seat exactly as they would be for the first.
6. **Given** a link that identifies the shared booking but no seat, **When** a visitor who is not a host uses it, **Then** no files are shown.

---

### User Story 4 - Deliver pre-read resources to people who booked (Priority: P2)

A host uploads a workbook to an event type's Resources tab. People receive it once their booking is confirmed and any payment is complete. Visitors who have not booked never see it.

**Why this priority**: This serves coaching hosts and replaces public links in descriptions, but attendee uploads are useful without it.

**Independent Test**: Add a resource, make a free booking and see it delivered. Repeat on a paid event and check it arrives only after payment.

**Acceptance Scenarios**:

1. **Given** a free event type with a resource and no approval step, **When** someone books, **Then** the resource is on the Files card at once and in their confirmation email.
2. **Given** a paid event type, **When** a booking is made but not paid, **Then** neither the resource nor its name is available to the attendee; **When** payment completes, **Then** it appears on the card and in the confirmation email.
3. **Given** an event type that requires confirmation, **When** a request is pending or rejected, **Then** the resource is withheld; **When** the host accepts, **Then** it is delivered.
4. **Given** a visitor on the public booking page, **When** they inspect the page, **Then** nothing reveals the resources.
5. **Given** a resource is removed from or added to an event type, **When** existing bookings are viewed, **Then** their files are unchanged; only later bookings are affected.

---

### User Story 5 - Files appear in emails, calendar events and webhooks (Priority: P2)

Attendees and hosts see the file list in booking emails, find file numbers in the calendar event, and connected systems such as an applicant-tracking system receive the files automatically.

**Why this priority**: It lets people find files where they already work, building on Stories 1–4.

**Independent Test**: Book with a file and a webhook subscriber, then check both emails, the calendar event and the webhook, and fetch the file with the webhook's link.

**Acceptance Scenarios**:

1. **Given** a booking with files, **When** emails are sent, **Then** each recipient's email lists exactly the files that recipient may open, with number, name, size and Open link.
2. **Given** a booking is rescheduled, **When** the reschedule email arrives, **Then** it lists the same files with the same numbers, and they open.
3. **Given** a seated booking, **When** the shared calendar event is viewed by an attendee, **Then** no seat's files are listed.
4. **Given** a subscriber, **When** files are added, replaced, removed, reused or finish importing after the booking webhook was sent, **Then** an attachments-changed notification carries the current list.
5. **Given** a file link in a signed webhook, **When** the subscriber fetches it without signing in, **Then** the file is returned.

---

### User Story 6 - Add a file from a link (Priority: P2)

An attendee pastes a share link from Google Drive, Dropbox, OneDrive, Box, Nextcloud or a company website. cal.diy saves its own copy to the booking, so later changes to the link do not matter.

**Why this priority**: Many attendees keep files in cloud drives, though upload covers the core need.

**Independent Test**: Book with a public share link and check the copy opens after the original is removed. Repeat with a restricted link and with an internal address.

**Acceptance Scenarios**:

1. **Given** a public share link from a supported provider, **When** the booking is made, **Then** the actual file, not the provider's preview page, is attached.
2. **Given** a link needing permission, **When** the import fails, **Then** the booking still stands and the entry shows "Couldn't fetch" with the response status and a plain explanation, and the attendee can try again or replace it.
3. **Given** a link that points, directly or through any redirect, to an internal address the operator has not approved, **When** it is imported, **Then** no request reaches that address and the message reveals nothing about it.
4. **Given** the operator has approved their on-premises Nextcloud host, **When** an attendee pastes a link to it, **Then** the file is imported.
5. **Given** a link that returns a sign-in or "You need permission" page with a success status, **When** it is imported, **Then** it counts as failed and the page is not stored.

---

### User Story 7 - Reuse a file sent before (Priority: P3)

A returning attendee types the number of a file they sent earlier, confirms they own the email address, and a copy is attached to this booking.

**Why this priority**: Two design partners asked for it, but re-uploading is always possible.

**Independent Test**: Attach a file on one booking, reuse it on a booking with a different host, then try the same number from a booking made by someone who only typed the first person's email.

**Acceptance Scenarios**:

1. **Given** `F-1042` was sent under the same email as this booking, **When** the attendee enters the number and the one-time code sent to that email, **Then** a copy is attached under a new number.
2. **Given** someone books using another person's email address, **When** they enter that person's file number without the code, **Then** nothing is attached or revealed.
3. **Given** a number that is unknown, deleted, a resource, or from another person, **When** it is entered, **Then** the same "can't use this file" answer is given in every case.
4. **Given** the original is later replaced or deleted, **When** the copy is opened, **Then** it is unaffected.

---

### User Story 8 - Administrators manage storage without reading files (Priority: P3)

An administrator checks what is filling the disk, sees each user's attachment storage and files, and deletes what is no longer needed, without being able to read any of it.

**Why this priority**: Needed for healthy operation, but not for the feature's core value.

**Independent Test**: As an administrator who hosts nothing, view a user's Storage section, delete a file, and confirm every way of opening one is refused.

**Acceptance Scenarios**:

1. **Given** a user with files on bookings they organize, **When** an administrator opens that user's Storage section, **Then** it shows the user's total, the instance total, and each file's number, name, size and booking date, with Delete and no Open or Download.
2. **Given** an administrator who is not a host of the booking, **When** they request a file directly, **Then** they are refused.
3. **Given** an administrator who is impersonating a host, **When** they try to open or download a file on that host's bookings, **Then** they are refused.
4. **Given** an administrator deletes a file, **When** the booking is viewed, **Then** the file is gone and the history records the administrator's deletion.

### Edge Cases

- **Submission fails** (slot taken, validation error): uploaded files stay available for another attempt; unclaimed files are deleted after 24 hours.
- **An upload has expired or was already used by another booking**: the attendee is asked to add it again; a file is never attached to two bookings through one upload.
- **Two people change files at once**: the per-booking or per-seat limit still holds, and the later replacement wins.
- **Import still running when emails go out**: the entry is shown as "being fetched"; the Files card and an attachments-changed notification carry the result.
- **Booking cancelled or file removed during an import**: the result is discarded.
- **Seat cancelled**: its link stops giving access; the host keeps access until that seat's files expire 30 days later.
- **Seat moved to another session**, by the attendee or the host: the files move with the seat.
- **Host reassigned**: the new host gains access and the previous one loses it.
- **Recurring booking**: the files are attached to every occurrence. Each occurrence has its own entries and numbers, and changing one does not change others.
- **Question removed or limit lowered after booking**: existing files stay. Nothing can be added while the count is at or above the new limit, or if the question is gone.
- **Attendee has no real email address** (booked by phone): reuse by number is not offered.
- **Host hides their email address** on the event type: resources show the host's name only.
- **Event type hides notes in calendar events**: file names and numbers are left out of the calendar event too.
- **Booking or event type deleted**: its stored files are deleted too.
- **File names with markup, path characters or control characters**: shown as harmless text and saved under a safe name.
- **Feature turned off with files already stored**: the question, card and tab disappear, a required question no longer blocks booking, and files cannot be opened. Retention and administrator deletion continue; turning it back on restores access.

## Requirements *(mandatory)*

### Functional Requirements

**Attachments question**

- **FR-001**: Hosts MUST be able to add an Attachments question to the booking form of any event type: personal, collective, round-robin, seated, recurring, paid or requires-confirmation.
- **FR-002**: The question MUST offer label, required, maximum files (1–5, default 3) and "Allow links" (default on).
- **FR-003**: The required setting, file limit, link permission, accepted types and size limit MUST be enforced when the booking is submitted and on every later change, not only in the form. Pasted links and failed imports count toward the limit; resources do not.

**Files and uploads**

- **FR-004**: The system MUST accept PDF, DOC, DOCX, XLS, XLSX, PPT, PPTX, TXT, CSV, PNG, JPEG, GIF, WebP, HEIC, SVG and ZIP, recognised by file extension, and refuse everything else, whether uploaded, linked, replaced or added as a resource.
- **FR-005**: The system MUST limit each file to 25 MB by default, adjustable by the operator, measured on the bytes actually received.
- **FR-006**: Files MUST be stored and returned byte-for-byte as received.
- **FR-007**: Uploading MUST start when a file is selected and show progress, success or failure per file. The attendee MUST be able to remove a file before confirming.
- **FR-008**: An upload made before booking MUST be usable once, only for the event type it was uploaded for, only by someone holding its unguessable reference, and MUST NOT be openable until it belongs to a booking.
- **FR-009**: Uploads not claimed by a booking within 24 hours MUST be deleted.
- **FR-010**: Uploads MUST be accepted only for event types with an Attachments question. Uploads, link imports, reuse attempts and code requests by unauthenticated visitors MUST be rate limited, so one visitor cannot fill storage or flood another service or inbox. **[D11]**
- **FR-011**: Attaching files MUST succeed or fail together with the booking or seat: no booking may exist with some of its uploads missing, and a failed booking MUST NOT consume uploads.

**Opening files**

- **FR-012**: Every stored file on a booking MUST have a unique, permanent number shown as `F-<n>`, drawn from one instance-wide counter. A number MUST NOT grant access to anything by itself.
- **FR-013**: Every open, download, replace, remove and reuse MUST check that the requester is entitled to that specific file under the [access rules](#access-rules). All refusals MUST look the same whether or not the file exists.
- **FR-014**: Opening or downloading MUST return the original file name and a content type consistent with the file's accepted extension. A type claimed by the uploader or a remote server MUST NOT cause a file to be treated as another kind of content. **[D1]**
- **FR-015**: Open MUST display PDF, PNG, JPEG, GIF, WebP and TXT in the browser. SVG MUST be displayed only as an inert picture: no scripts, no outside requests, no access to the viewer's session. Other types MUST be downloaded. **[D1]**
- **FR-016**: No stored file, whatever its contents, may run code with access to cal.diy or a viewer's session.
- **FR-017**: Files MUST NOT be kept by shared caches or indexed by search engines, and removed or replaced contents MUST stop being served immediately.

**Files card and changes after booking**

- **FR-018**: The booking page MUST show a Files card listing the files the viewer is entitled to see, with name, size, number, who added it (name and email), Open and Download.
- **FR-019**: Until the start time, on a booking that is not cancelled or rejected, holders of the booking link or seat link MUST be able to add (up to the limit), replace, remove and reuse attendee files within their access. Replacing keeps the number and permanently deletes the old contents.
- **FR-020**: Attendees MUST NOT be able to replace or remove resources. **[D2]**
- **FR-021**: Files added through a booking or seat link MUST be attributed to that booking's attendee or that seat's attendee, not to a name or email supplied with the request.

**Hosts**

- **FR-022**: The bookings list MUST show a paperclip and file count on bookings with files; the booking details MUST list the files with Open, Download and Remove.
- **FR-023**: Listing, opening, downloading and removing as a host MUST be limited to hosts of that booking. Being a host on the same event type is not enough. **[D3]**

**Seated events**

- **FR-024**: Each attendee file on a seated booking MUST belong to the seat it was added for, and the file limit MUST apply per seat. **[D4]**
- **FR-025**: A seat link MUST give access only to that seat's files and the resources released to it, in every channel, regardless of whether the event type shows attendees to each other. A link without a valid seat MUST show no files, and one seat's link MUST NOT be disclosed to another attendee. **[D4]**
- **FR-026**: Files MUST be attached in the same way for the first seat and for every seat added later.

**Resources**

- **FR-027**: An event type's owner MUST be able to upload, view and remove up to 5 resources in a Resources tab, under the same type and size limits.
- **FR-028**: Each new booking, or each new seat, MUST receive the event type's resources as they are at booking time. On a seated booking the resource is listed once for the host.
- **FR-029**: Resources MUST be released to an attendee only once the booking is confirmed and any payment due from that attendee is complete (including a card hold, where the event type uses one). Until then their existence, names and contents MUST be withheld from the attendee, emails and webhooks. **[D5]**
- **FR-030**: Resources MUST NOT be revealed on the public booking page or to anyone without an entitled booking.

**Add from a link**

- **FR-031**: When links are allowed, attendees MUST be able to paste a link while booking or from the Files card. The system MUST save its own copy after the booking is made, without delaying or failing the booking.
- **FR-032**: Share links from Google Drive, Dropbox, OneDrive and Box MUST be converted to their direct-download form. Other links MUST be fetched as given, following a limited number of redirects.
- **FR-033**: Link imports MUST only contact web addresses allowed for cal.diy's webhooks and, in addition, MUST refuse private and internal network addresses unless the operator has approved that host. Loopback, link-local and cloud-metadata addresses MUST always be refused. The check MUST apply to the address actually contacted, on the first request and every redirect. **[D6]**
- **FR-034**: Imports MUST stop at 60 seconds or the size limit. The file name MUST come from the response or, failing that, the link; a result without an accepted extension, or that is a web page rather than the file, MUST be treated as failed.
- **FR-035**: A failed import MUST show "Couldn't fetch", the response status where there is one, and a plain explanation from cal.diy. It MUST NOT show content returned by the remote server. Refused addresses MUST get one generic message. The attendee MUST be able to try again until the start time. **[D7]**
- **FR-036**: Pasted links MUST be treated as confidential: not shown to other people, not included in emails or webhooks, and discarded once the import succeeds or the entry is removed.

**Reuse by number**

- **FR-037**: An attendee MUST be able to attach a copy of an earlier attendee file by number, across any hosts on the instance, when the email recorded on that file matches the attendee's email on this booking or seat.
- **FR-038**: Before any reuse, the attendee MUST prove control of that email with a one-time, short-lived code sent to it. A typed email MUST NOT be sufficient. **[D8]**
- **FR-039**: The copy MUST get a new number, count toward the limit, and be independent of the original. Resources and files that are deleted or not successfully stored MUST NOT be reusable.

**Emails, calendar events and webhooks**

- **FR-040**: Booking emails to attendees and hosts, including reschedule emails, MUST list the files that recipient may open, with number, name, size and Open link. Host links MUST require the host's sign-in; attendee links MUST carry only that attendee's own booking or seat link.
- **FR-041**: Where a booking includes pasted links, its emails MUST wait for the imports or 90 seconds, whichever is sooner. Other bookings' emails MUST NOT be delayed.
- **FR-042**: The calendar event description MUST list file numbers and names without links. On a seated booking it MUST list only released resources, because all attendees share the event.
- **FR-043**: Booking-created and booking-rescheduled webhooks, and a new attachments-changed webhook, MUST include for each file its number, name, size, content type and a link that opens it without signing in. For a seated booking, a notification MUST cover only the seat concerned and use that seat's link. Existing webhook fields MUST NOT change.
- **FR-044**: Upload references and pasted links MUST NOT appear as raw booking answers in emails, calendar events, webhooks or the booking page.

**Rescheduling, recurrence and retention**

- **FR-045**: Rescheduling MUST carry files to the new booking or seat with the same numbers and without duplicating resources. Released resources stay released, carried files satisfy a required question, and file links in earlier emails MUST keep working for the same attendee. **[D9]**
- **FR-046**: Files MUST be deleted 90 days after the booking's end time, or 30 days after the booking or seat is cancelled or the booking rejected. A booking replaced by rescheduling does not count as cancelled. Resources on an event type stay until the host removes them.
- **FR-047**: Deleting a file for any reason MUST also delete its stored contents, unless another entry still depends on them, within 24 hours; access MUST end immediately.

**Administration and operation**

- **FR-048**: Each user's admin page MUST have a Storage section showing total attachment storage for bookings they organize, the instance total, and a list of those files with number, name, size, booking date and Delete.
- **FR-049**: The administrator role MUST NOT give access to file contents, directly or while impersonating another user. An administrator who is personally a host of a booking has normal host access when signed in as themselves. **[D10]**
- **FR-050**: The feature MUST be controlled by an instance-level flag, off when first installed, enforced for every action and not just hidden from view.
- **FR-051**: Files MUST be storable without extra setup on a fresh install, and operators MUST be able to choose S3-compatible storage instead. All access rules MUST apply equally to both.
- **FR-052**: File added, replaced, removed and reused MUST be recorded in the booking's existing history with the actor's email, including removals by administrators and the retention process (recorded as the system).
- **FR-053**: The system MUST report event types using attachments, bookings with files, resource downloads, and link-import success rate and duration by domain. Logs MUST record a link's domain, status and duration, not the full link, and MUST NOT contain file contents, booking links or seat links. **[D12]**

### Access Rules

| Who | Attendee files | Resources on the booking |
|-----|----------------|--------------------------|
| Host of the booking (signed in as themselves) | List, open, download, remove; all seats | List, open, download, remove |
| Holder of the booking link (no seats) | List, open, download at any time until deleted; add, replace, remove, reuse until the start time | List, open, download once released |
| Holder of a seat link | As above, for their own seat only | List, open, download once released |
| Holder of a seated booking's link with no seat | None | None |
| Other hosts on the event type, team administrators | None | None |
| Event type owner | None unless a host of the booking | Manages the originals on the event type |
| Instance administrator | See number, name, size and booking date; delete | Same |
| Webhook subscriber | Open and download through the links it receives | Same, once released |
| Everyone else | None | None |

### Key Entities

- **Booking attachment**: a file on a booking. Has a permanent number, name, size, type, origin (upload, link, reuse or resource), who added it, the booking and, where seated, the seat it belongs to, and a state (ready, being fetched, couldn't fetch).
- **Staged upload**: a file uploaded before the booking exists. Tied to an event type, has no number, and expires after 24 hours.
- **Event type resource**: a file a host keeps on an event type, copied to its bookings.
- **Stored contents**: the exact bytes behind an attachment, staged upload or resource, deleted when nothing refers to them.
- **Attachments question**: the booking-form question with its label, required setting, file limit and link permission.
- **Existing entities involved**: event type, booking, seat, attendee, user, webhook subscription, booking history and feature flag.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Within 60 days of GA, at least 20% of active event types use an Attachments question or resources.
- **SC-002**: Within 60 days of GA, Fernwood's "send your resume" follow-up rate falls from 31% to below 5% of interview bookings.
- **SC-003**: Within 60 days of GA, support threads tagged `attachments` fall by 70% from the baseline of 212 per 90 days.
- **SC-004**: 100% of files in a test set covering every accepted type are identical to the originals after upload and download.
- **SC-005**: Confirming a booking takes no noticeably longer (under 1 second extra) when its files, up to five at the maximum size, have finished uploading.
- **SC-006**: 95% of imports from publicly shared links on the four named providers succeed, and 95% of those finish within 60 seconds.
- **SC-007**: In access tests covering every role, channel and event type kind in the access rules, no one opens, lists or changes a file they are not entitled to, including one seat reaching another's files and an administrator reading contents.
- **SC-008**: In tests with hostile files and hostile links, no file runs code against a viewer's account and no import contacts an unapproved internal address.
- **SC-009**: 100% of confirmed, fully paid bookings on event types with resources receive them, and 0% of unpaid, pending or rejected ones do.
- **SC-010**: 100% of files are gone within 24 hours of the end of their retention period.
- **SC-011**: At least 90% of attendees who begin adding a file complete their booking with it on the first attempt.

## Assumptions

### Decisions that differ from the PRD

The PRD's authors were not available. Each item below should be confirmed with the PM and engineering lead before planning is final.

| # | PRD says | This spec says | Why |
|---|----------|----------------|-----|
| D1 | Store the sender's content type and send it back; display every file in the browser (FR-2, FR-7) | The type follows the accepted extension; only safe types display, SVG as an inert picture, others download | Files come from anonymous visitors and are served from cal.diy's own address. A file named `resume.pdf` but labelled as a web page would run in the host's signed-in session. The stored bytes are still untouched (G5) |
| D2 | Anyone with the link can replace or remove any file; resources behave like any other (FR-8, FR-11) | Resources are read-only for attendees | Otherwise an attendee could swap a host's document for another that still appears to come from the host |
| D3 | Any host assigned to the event type can list and remove files (FR-10) | Only hosts of that booking can | G4 and Kestrel's promise limit contents to that booking's hosts. A round-robin pool may include many people who are not in the meeting |
| D4 | One folder per booking; seats need no separate ownership; no extra work for seats (FR-12, §6.3, §7) | Files belong to a seat, and each seat sees only its own | One folder would show, and let anyone delete, up to 40 candidates' resumes and email addresses. The host still sees all files together, which is the stated purpose |
| D5 | Resources are delivered as soon as a booking is made; paid and pending bookings need nothing special (§4.4, §6.2) | Released after confirmation and payment | Otherwise anyone could start a $120 booking, take the workbook and never pay, or collect it from a request the host rejects |
| D6 | Links follow the webhook URL rules (FR-5) | Those rules, plus operator approval for internal hosts, checked on every redirect | On self-hosted instances the webhook rules allow all internal addresses. Webhooks are set by signed-in users and return nothing; links come from anonymous visitors and return the contents to them. Approval keeps Halvorsen's Nextcloud working |
| D7 | Show the message the remote server returned (FR-5) | Show the status and cal.diy's own explanation | Remote text could expose internal services or carry misleading content |
| D8 | A matching email is enough to reuse a file (FR-9) | A one-time code to that email is also required | Emails on booking forms are not verified and numbers are sequential, so anyone could type a person's email and collect their files |
| D9 | Reschedule emails repeat the list; cancelled bookings' files expire in 30 days (FR-13, FR-15) | Files move to the new booking | Rescheduling creates a new booking and cancels the old, so files would otherwise stay behind and expire |
| D10 | Each file in the admin storage view opens (FR-16) | Metadata and Delete only; no contents while impersonating | G4 says administrators must not read contents, and Kestrel's administrator is an outside contractor |
| D11 | No limits stated on anonymous uploads (FR-4) | Uploads and imports are rate limited | An open 25 MB upload could fill an operator's disk |
| D12 | Log the full URL of each import (§11) | Log the domain only | Share links usually contain the secret that grants access |

### PRD open questions

1. HEIC previews: not in this release; HEIC files download.
2. The limit stays at 5 per question, applied per seat.
3. Retention is fixed at 90 and 30 days for this release. Fernwood's DPO answer (due 15 Jan 2027) may require a follow-up.
4. Calendar and conferencing descriptions list numbers and names, without links.

### Other assumptions

- Anyone holding a booking link, including guests it was forwarded to, is treated as an attendee, as cancel and reschedule work today. A webhook subscriber is likewise trusted with the links it receives.
- File names remain visible to administrators because the PRD lists them and clean-up needs them, though names can themselves be revealing. Kestrel should confirm this is acceptable. The restriction covers the product's features, not operators with direct access to the server's disk or database.
- For team event types, "owner" means the people who can already edit the event type, and resources are attributed to the team.
- Duplicating an event type copies the question but not the resources. Bookings without a saved event type (ad hoc group links) have no attachments.
- Bookings made through API v2 cannot carry files in this release, so a required Attachments question does not block them; the attendee can add files later from the Files card.
- Files are not scanned for malware, and ZIP files are never unpacked. Release notes should tell hosts that files come from the public.
- The number is assigned when a file is stored on a booking; imports in progress or failed have none.
- The feature flag is enabled per instance for design partners at beta and turned on by default at GA.

### Out of scope

Editing or annotating files, e-signatures, attachments through API v2 or platform atoms, attachments on Routing Forms, per-user quotas, file previews or conversion, and uploading files to external calendars.

### Dependencies and fixed names

- Relies on the existing booking, seat, payment, confirmation, email, calendar, webhook, booking history, feature flag, email-code and background-job capabilities.
- Names the PRD fixes for users, operators and integrators, to be kept in planning: flag `booking-attachments`; webhook trigger `BOOKING_ATTACHMENTS_CHANGED` and field `attachments: [{ number, name, size, contentType, url }]`; web addresses under `/api/booking-files/`; operator settings `BOOKING_FILES_MAX_MB`, `BOOKING_FILES_STORAGE` and `BOOKING_FILES_S3_*`. D6 needs one additional operator setting, to be named in planning.
- The PRD's system design and data model (§6, §7) are input to planning, except where D1–D12 supersede them. In particular, the data model needs seat ownership, and seats added to an existing session do not pass through the booking-creation step the PRD relies on.
