# Feature Specification: Booking Attachments

**Feature Branch**: `001-booking-attachments`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Booking Attachments: files that travel with the booking. Attendees can attach files to a booking (a resume, a floor plan, an intake form), and hosts can attach pre-read resources to an event type. Everyone finds them in one place: the booking." (Full PRD supplied with the `/speckit-specify` command; status Approved for build; beta 9 Feb 2027, GA 16 Mar 2027.)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Attendee attaches files while booking (Priority: P1)

A host adds an **Attachments** question to an event type's booking form (for example "Upload your resume"), and sets how many files it accepts (1–5) and whether links are allowed. When an attendee books, they pick files from their device. Each file starts uploading as soon as it is selected, so confirming isn't held up by a large file. The attendee confirms the booking, and the files are attached to it. The host sees them with the booking, so no follow-up email is needed.

**Why this priority**: This is the core request (most-upvoted community feature for three years, and a condition for all four design partners). Without it, nothing else in the feature has value.

**Independent Test**: Configure an event type with an Attachments question, book it as an anonymous attendee with two uploaded files, then sign in as the host and confirm that both files are listed on the booking and open byte-identical to the originals.

**Acceptance Scenarios**:

1. **Given** an event type with an Attachments question (max 3 files, required), **When** an attendee selects a 4 MB PDF and a PNG and confirms, **Then** the booking is created with both files attached, and each has its own file number (`F-<n>`).
2. **Given** a required Attachments question, **When** the attendee tries to confirm without any file, **Then** the booking form shows a validation error and no booking is created.
3. **Given** a question limited to 2 files, **When** the attendee tries to add a third, **Then** the form prevents it and explains the limit.
4. **Given** a file with an unsupported extension (for example `.exe`) or a file over the size limit, **When** the attendee selects it, **Then** it is rejected immediately with a message that names the accepted types or the size limit.
5. **Given** an SVG site plan or a signed PDF, **When** the host later downloads it, **Then** the downloaded bytes are identical to the uploaded bytes (no conversion, compression or re-encoding).
6. **Given** a paid, requires-confirmation, recurring, collective, round-robin or seated event type, **When** an attendee books with attachments, **Then** the files are attached exactly as they are for a regular booking.

---

### User Story 2 - Host reviews and manages a booking's files (Priority: P1)

In the bookings list, bookings with files show a paperclip and a count. The booking details view lists each file with its number, name, size and uploader (name and email). **Open** shows the file in a new tab using the browser's own viewer for safe types, and **Download** saves it. A host can remove a file, for example a duplicate upload.

**Why this priority**: Attachments only help when hosts can find and open them. This story completes the MVP together with Story 1.

**Independent Test**: With a booking that has files, sign in as the organizer, check the paperclip count in the list, open and download each file, remove one, and confirm the list and count update.

**Acceptance Scenarios**:

1. **Given** a booking with 3 files, **When** the organizer views the bookings list, **Then** the booking shows a paperclip with "3".
2. **Given** the booking details view, **When** the host clicks Open on a PDF, **Then** it opens in a new browser tab in the browser's PDF viewer.
3. **Given** a host who is a participant on the booking (organizer, or a co-host on a collective booking), **When** they remove a file, **Then** it disappears from every view of the booking (host view, booking page, later emails and webhooks), and a "File removed" entry is recorded in the booking's activity history.
4. **Given** a signed-in user who is neither the organizer nor a host on that booking (including a round-robin pool member who was not assigned to it), **When** they try to list, open or remove its files, **Then** access is denied.

---

### User Story 3 - Attendee reviews and changes files after booking (Priority: P2)

The booking page an attendee reaches from their confirmation email gets a **Files** card. It lists the files they can see on the booking, including the event type's resources. Each file shows its name, size, number and who added it. Until the meeting starts, the attendee can **Add**, **Replace** or **Remove** their own files.

**Why this priority**: Attendees often realise they attached the wrong version. Being able to fix it without emailing the host removes most of the remaining follow-up traffic.

**Independent Test**: Open the booking page from a confirmation link, add a file, replace it (its number stays the same), remove another, and confirm that the host view reflects each change.

**Acceptance Scenarios**:

1. **Given** a future booking, **When** the attendee replaces `F-1042` with a new file, **Then** the file keeps number `F-1042` and the host sees the new content. A "File replaced" activity entry is recorded.
2. **Given** a booking whose start time has passed, or a booking that is cancelled or rejected, **When** the attendee views the Files card, **Then** files can still be opened, but Add, Replace and Remove are not available, and the server refuses such requests.
3. **Given** a booking already at the question's file limit for this attendee, **When** they try to Add, **Then** they are told the limit has been reached.
4. **Given** an event type resource on the booking, **When** the attendee views the Files card, **Then** they can open it but cannot replace or remove it.
5. **Given** a booking whose event type has no Attachments question, **When** the attendee opens the booking page, **Then** the Files card shows only resources (if any) and offers no Add action.

---

### User Story 4 - Attendee attaches a file from a share link (Priority: P2)

Instead of uploading, the attendee chooses **Add from a link** and pastes a share link from Google Drive, Dropbox, OneDrive, Box, Nextcloud or a company website. After booking, the system downloads the file and keeps its own copy, so the host still has it if the original link changes or disappears. If the download fails, the booking still goes through, and the Files card shows "Couldn't fetch" with a short reason so the attendee can fix the sharing setting and try again.

**Why this priority**: Many attendees keep documents in cloud drives, and keeping our own copy removes the "broken link" failure mode described in the background. It depends on Story 1's storage and display.

**Independent Test**: Book with a public Dropbox share link (`?dl=0`) and a Google Drive `/file/d/<id>/view` link, and confirm that both become stored files with correct names. Then book with a link that returns "permission denied" and confirm the booking succeeds and the entry shows "Couldn't fetch".

**Acceptance Scenarios**:

1. **Given** a Google Drive, Dropbox, OneDrive or Box share link, **When** the booking is created, **Then** the link is turned into its direct-download form and the file is stored on the booking with the name the remote server reports (or the last part of the URL).
2. **Given** a link that answers with "403 Forbidden", **When** the import runs, **Then** the booking stays confirmed, and the entry shows "Couldn't fetch" with the HTTP status and a generic reason (not the remote page's content).
3. **Given** a link that points to a loopback, private-network, link-local or cloud-metadata address (directly, through DNS, or through a redirect), **When** the import runs, **Then** nothing is fetched from that address and the entry fails with "This link can't be fetched", unless the operator has explicitly allow-listed that host (see FR-022).
4. **Given** a file larger than the size limit, or a download taking longer than 60 seconds, **When** the import runs, **Then** it is stopped and marked failed with a clear reason.
5. **Given** a question with "Allow links" turned off, **When** the attendee views the question, **Then** "Add from a link" is not offered, and submitted links are rejected.

---

### User Story 5 - Host attaches pre-read resources to an event type (Priority: P2)

On an event type, a new **Resources** tab lets the owner upload up to 5 files (workbook, agenda, prep checklist). As soon as someone books, those resources appear on the booking's Files card and are linked in the first email the attendee receives, even if the session is weeks away. Unlike a link in the public description, resources are only visible to people who have booked.

**Why this priority**: This is the second-most-requested capability (Brightline). It is independent of attendee uploads and reuses the same display.

**Independent Test**: Upload a workbook to an event type's Resources, book the event, and confirm that the workbook appears on the booking page and in the confirmation email, and that it isn't visible on the public booking page before booking.

**Acceptance Scenarios**:

1. **Given** an event type with 2 resources, **When** a booking is made (including paid bookings before payment completes, and requires-confirmation bookings while pending), **Then** both resources appear on the booking with their own file numbers, attributed to the event type owner.
2. **Given** an event type with 5 resources, **When** the owner tries to add a sixth, **Then** it is refused.
3. **Given** a public booking page, **When** someone who hasn't booked views it, **Then** no resource is listed or reachable.
4. **Given** a resource is later removed from the event type, **When** existing bookings are viewed, **Then** they keep the copy they received at booking time. New bookings no longer get it.
5. **Given** a team event type, **When** a host who isn't the owner opens the Resources tab, **Then** they can view the resources but only the owner can change them (team admins of the owning team count as owners).

---

### User Story 6 - Attendee reuses a file sent on an earlier booking (Priority: P3)

A returning attendee (a coaching client's intake form, a candidate's resume across interview rounds) reuses a file from an earlier booking instead of uploading it again. They use the file's link or number from their earlier confirmation email, and the system attaches a copy to the new booking under a new number.

**Why this priority**: Design partners asked for it, but it is a convenience on top of Stories 1 and 3.

**Independent Test**: Book once with a resume, then book again (possibly with a different host). From the new booking page, reuse the earlier file using the reference from the first email, and confirm that a copy appears under a new number.

**Acceptance Scenarios**:

1. **Given** an earlier booking with `F-1042`, uploaded by the same attendee, **When** the attendee provides the reference from their earlier email (which carries proof of access to the earlier booking) on a new future booking, **Then** a copy is attached under a new number, and a "File reused" activity entry is recorded.
2. **Given** only a bare file number with no proof of access to the earlier booking, **When** someone attempts reuse, **Then** the request is refused, even if the email typed on the new booking matches the email on the earlier file.
3. **Given** a file the requester did not upload (another attendee's file or an event type resource), **When** reuse is attempted, **Then** it is refused.
4. **Given** the earlier file has been deleted by retention or removal, **When** reuse is attempted, **Then** the attendee is told the file is no longer available.

---

### User Story 7 - Seat attendees attach files on a seated event (Priority: P3)

On a seated event (for example Fernwood's weekly "Meet the Recruiters" session with up to 40 candidates), every seat can attach files up to the question's limit. The host sees the whole session's files together, grouped by uploader. Each seat attendee sees only their own files plus the event type's resources.

**Why this priority**: Important to one design partner, and it builds directly on Stories 1–3.

**Independent Test**: Book two seats on the same seated slot, each with a resume. Confirm that the host sees both, and that each seat's booking page shows only that seat's resume plus resources.

**Acceptance Scenarios**:

1. **Given** a seated event with a max of 2 files, **When** 40 candidates each attach 2 files, **Then** each seat is allowed 2 files, and the host sees all 80 files on the one booking.
2. **Given** seat attendee A's booking page, **When** A views the Files card, **Then** seat B's files are not listed and cannot be opened, replaced or removed using A's seat link.
3. **Given** a seat attendee who cancels their seat, **When** the host views the booking, **Then** that seat's files are no longer shown and are deleted under the cancellation retention rule.

---

### User Story 8 - Files appear in emails, calendar events and webhooks (Priority: P2)

Booking confirmation and reschedule emails, for attendees and for hosts, list each file (number, name, size, Open link). The calendar event description lists file numbers and names. Webhook payloads for booking created, booking rescheduled and the new "attachments changed" trigger include the file list with links an integration can use to fetch each file.

**Why this priority**: "One place to look" (G3) and Fernwood's ATS integration depend on this, but the core flow works without it.

**Independent Test**: Book with an uploaded file and a link import, and confirm that the confirmation emails (sent after the import finishes, or after at most 90 seconds) list both files. Then confirm that a subscribed webhook receives the attachment list, and that a later file change sends an "attachments changed" event.

**Acceptance Scenarios**:

1. **Given** a booking with files and resources, **When** confirmation emails are sent, **Then** each email lists every file the recipient can see, and each Open link works for that recipient.
2. **Given** a link import still running 90 seconds after booking, **When** that time passes, **Then** emails are sent without waiting further, and the pending file is listed as "still importing".
3. **Given** a webhook subscribed to the attachments-changed trigger, **When** an attendee adds, replaces or removes a file, or a host removes one, **Then** the webhook receives the booking's current attachment list.
4. **Given** a rescheduled booking, **When** reschedule emails and the rescheduled webhook are sent, **Then** they repeat the current file list.
5. **Given** a calendar event created for the booking, **When** it is viewed in the external calendar, **Then** its description lists file numbers and names but contains no file contents and no links that open files.

---

### User Story 9 - Instance administrator monitors and reclaims attachment storage (Priority: P3)

In the admin user editor, an instance administrator sees a **Storage** section for the user. It shows the total attachment storage used by bookings the user organizes, and a list of those files (number, name, size, booking date), each with a Delete action. Administrators can see what is filling the disk and clean up without being able to read what attendees sent.

**Why this priority**: This is an operational need (Kestrel's full-disk incident), but it isn't on the booking path.

**Independent Test**: As an instance admin, open a user's Storage section, check that the total matches the sum of the listed file sizes, delete one file, and check that the total drops. Confirm that no control in the view returns file contents.

**Acceptance Scenarios**:

1. **Given** a user who organizes bookings with files, **When** an admin opens Storage, **Then** the total size and per-file metadata are shown.
2. **Given** the Storage list, **When** the admin looks for a way to open a file, **Then** there is none, and the file-serving endpoint refuses content requests made by an admin session that isn't a host on that booking.
3. **Given** an admin deletes a file, **When** the host or attendee later views the booking, **Then** the file is gone, and a "File removed" activity entry records the admin as the actor.

---

### Edge Cases

- **Staged uploads never claimed**: files uploaded on the booking form but never submitted with a booking are deleted within 24 hours.
- **Staged file reuse or theft**: a staged-file reference can be claimed only once, and only by a booking for the same event type it was staged for. A reference that was already claimed, has expired, or belongs to another event type is rejected.
- **Upload endpoint abuse**: anonymous upload requests are rate-limited per client. They are accepted only while the feature is enabled and only for an event type that has an Attachments question.
- **File number guessing**: file numbers are sequential and easy to guess. A file number alone never grants access. Every content request is checked against the booking the requester is authorised for.
- **Wrong booking reference**: a request for `F-1042` with the uid of a different booking (even one the requester legitimately has) is refused, because the file must belong to the referenced booking.
- **Active content**: SVG, HTML, XML or files whose declared content type differs from their extension must not run in the app's origin. They are served with protections that stop script execution, and are delivered as downloads rather than displayed inline (see FR-011).
- **Mismatched content type**: when the browser-supplied content type is missing or inconsistent with the extension, the stored type stays as received for records, but the file is served as a generic binary download.
- **Rescheduling**: files stay with the booking. On reschedule, the new booking keeps the same files with the same numbers.
- **Recurring bookings**: files attached when booking a recurring series attach to the first occurrence, and every occurrence's booking page shows them. The edit deadline is the start time of the first occurrence. Each occurrence's own retention clock applies to its view.
- **Booking cancelled or rejected**: files become read-only and are deleted 30 days later.
- **Duplicate file names**: allowed. Files are told apart by number.
- **Zero-byte file**: rejected as empty.
- **Link redirects**: every hop in a redirect chain is checked against the same address rules. At most 5 redirects are followed.
- **Link response is an HTML sign-in or "need permission" page**: when the response is HTML but the pasted link pointed to a share link from a known provider, the import is marked failed ("This link isn't shared publicly") instead of storing the HTML page as the file.
- **Storage backend unavailable**: uploads fail with a retryable error, and the booking form doesn't let the attendee submit references to failed uploads. Bookings without attachments are unaffected.
- **Feature flag turned off after files exist**: existing files remain available to hosts and attendees, but no new attachments can be added and the Attachments question is hidden from booking forms.
- **ZIP files**: stored and served as-is (download only). The system never extracts them.

## Requirements *(mandatory)*

### Functional Requirements

**Booking-form question and accepted files**

- **FR-001**: Hosts MUST be able to add an "Attachments" question to any event type's booking form, with these settings: label, required, maximum files (1–5, default 3) and "Allow links" (default on). The question MUST work on every event type kind: personal, collective, round-robin, seated, recurring, paid and requires-confirmation.
- **FR-002**: The system MUST accept only these file extensions: PDF, DOC, DOCX, XLS, XLSX, PPT, PPTX, TXT, CSV, PNG, JPG/JPEG, GIF, WEBP, HEIC, SVG and ZIP. The per-file maximum size is set by the operator (default 25 MB). Files that are empty, oversized or of an unaccepted type MUST be rejected with a message that names the rule.
- **FR-003**: Files MUST be stored and returned byte-for-byte as received. No conversion, resizing, compression, re-encoding or metadata stripping is allowed.
- **FR-004**: The content type declared by the uploader (or by the remote server, for links) MUST be stored with the file.
- **FR-005**: Files MUST upload as soon as they are selected, before the booking is submitted. Each upload yields a single-use staged reference that is tied to the event type it was staged for. Staged files not claimed by a booking within 24 hours MUST be deleted.
- **FR-006**: Booking submission MUST validate the attachments answer (required-ness, count limit, links allowed) and MUST reject staged references that are unknown, expired, already claimed or staged for another event type.
- **FR-007**: When the booking is created, staged files MUST be attached to it and given file numbers. This MUST happen in the same transaction as the booking, so a failed booking leaves no orphaned attachments and no booking ever exists with only some of its files claimed. This applies to every booking kind, including bookings created before payment and pending bookings that await confirmation.

**Link import**

- **FR-008**: When links are allowed, an attendee MUST be able to submit a URL instead of a file. After the booking is created, the system MUST download the file in the background and store its own copy on the booking. Share links from Google Drive (`/file/d/<id>/view`), Dropbox (`?dl=0`), OneDrive (`1drv.ms`, `onedrive.live.com`) and Box (`app.box.com/s/...`) MUST be rewritten to their direct-download form. The file name MUST come from the response's declared file name, or else from the last segment of the URL path.
- **FR-009**: Link imports MUST refuse to connect to loopback, private-network, link-local, unique-local, carrier-grade-NAT, reserved and cloud-metadata addresses. This check MUST apply after DNS resolution and on every redirect hop. It MUST apply on self-hosted instances too, unless the destination host is on an operator-configured allow-list (FR-022). Only `http` and `https` are allowed. Downloads MUST be stopped at 60 seconds and at the per-file size limit.
- **FR-010**: A failed import MUST NOT affect the booking. The entry MUST show "Couldn't fetch" with the remote HTTP status (if any) and a fixed, system-written reason ("not shared publicly", "not found", "too large", "timed out", "address not allowed", "unreachable"). Remote response bodies or server-supplied messages MUST NOT be shown. The attendee MUST be able to retry with a corrected link until the edit deadline.

**File numbers and access**

- **FR-011**: Every stored file MUST get a unique, instance-wide, human-readable number in the form `F-<n>`. The number is shown in emails, on the booking page, in the host view and in calendar descriptions. A replaced file keeps its number.
- **FR-012**: File content MUST only be served to a requester who is authorised for the specific booking the file belongs to. That means either (a) a signed-in host of that booking (FR-016), or (b) a requester presenting that booking's attendee link credential (booking uid, or seat reference for seated bookings, per FR-019). A file number MUST NOT grant access on its own, and a credential for a different booking MUST NOT grant access.
- **FR-013**: Files MUST be served from the app's own address. To keep uploaded content from executing in the app's origin, every file response MUST prevent content-type sniffing and MUST apply a restrictive sandbox content-security policy. Only PDF and raster images (PNG, JPEG, GIF, WebP) whose declared content type matches their extension MAY be displayed inline ("Open"). Every other type, including SVG, HTML/XML-declared content and mismatched types, MUST be served as a download with a safe content type. The bytes are unchanged (FR-003).
- **FR-014**: File responses MUST carry the original file name, safely encoded for the download header, and MUST be marked as not cacheable by shared caches.

**Attendee management on the booking page**

- **FR-015**: The booking page MUST show a Files card listing, for the viewer, the files they are allowed to see (FR-019), including the event type's resources. Each entry shows number, name, size, uploader name and email, status (ready / importing / couldn't fetch), and Open and Download actions.
- **FR-016**: Until the booking's start time, and only while the booking is not cancelled or rejected, an attendee holding the booking link MUST be able to Add files (up to the question's limit for their own uploads), Replace their own files (keeping the number) and Remove their own files. Attendees MUST NOT be able to replace or remove event type resources. After the start time, the server MUST reject changes.
- **FR-017**: An attendee MUST be able to reuse a file they uploaded to an earlier booking by presenting the file's reference together with proof of access to the earlier booking (the earlier booking's link credential, as carried by the Open link in their earlier email). The system MUST check that the file belongs to that earlier booking and was uploaded by an attendee of it (not a resource). It MUST then attach a copy to the current booking under a new number. Matching on typed email alone MUST NOT be enough, because emails on bookings are not verified. Reuse works across hosts.

**Host management**

- **FR-018**: The booking's organizer, and any host user who is a participant on that specific booking (for example a collective co-host, or the assigned round-robin host), MUST be able to list, open, download and remove every file on the booking, from the bookings list and the booking details view. Hosts who are in the event type's pool but not on this booking MUST NOT get access. The bookings list MUST show a paperclip with the file count for bookings that have files.

**Seated events**

- **FR-019**: On seated bookings, each seat MAY attach files up to the question's limit, counted per seat. All files belong to the one shared booking, and hosts see all of them together, grouped by uploader. A seat attendee using their seat link MUST see only the files they uploaded plus the event type's resources, and can change only their own files. When a seat is cancelled, its files MUST be removed from the booking and deleted under the cancellation retention rule.

**Event type resources**

- **FR-020**: The event type owner (or an admin of the owning team, for team event types) MUST be able to upload, replace and remove up to 5 resource files per event type, with the same type and size rules as FR-002. Other hosts on the event type may view them. When a booking is created, the event type's current resources MUST be copied onto the booking as files attributed to the event type owner, in the same transaction as the booking. Resources MUST NOT be visible or reachable from the public booking page before booking. Removing a resource from the event type MUST NOT remove copies already on bookings.

**Notifications and integrations**

- **FR-021**: Booking confirmation, request (pending) and reschedule emails, for attendees and for hosts, MUST list each file the recipient may see (number, name, size, and an Open link that works for that recipient). Emails MUST be sent once link imports finish, or 90 seconds after the booking is created, whichever comes first. Imports still running at that point are listed as "still importing". In seated bookings, each seat attendee's email MUST list only their own files and the resources. The calendar event description MUST list file numbers and names only.
- **FR-022**: The operator MUST be able to configure: the per-file size limit (default 25 MB), the storage backend (the instance database by default, or an S3-compatible bucket with bucket, region, endpoint and credentials), and an allow-list of internal hostnames that link imports may reach (empty by default). This allow-list is how self-hosted teams use internal file servers such as Nextcloud.
- **FR-023**: Webhook payloads for booking created and booking rescheduled, and a new "booking attachments changed" trigger, MUST include an `attachments` list with number, name, size, content type and a URL that fetches the file using the same per-booking authorisation as FR-012. The attachments-changed trigger fires on add, replace, remove (by attendee, host, admin or retention) and on completed or failed link imports. Payloads are signed exactly as other webhooks are today.

**Retention, audit and administration**

- **FR-024**: Files on a booking MUST be deleted 90 days after the booking's end time, and 30 days after the booking is cancelled or rejected (whichever comes first). Event type resources stay until the owner removes them. Deleting a file MUST remove its stored bytes as well as its record. Retention MUST run at least daily.
- **FR-025**: The system MUST record "File added", "File replaced", "File removed" and "File reused" in the booking's activity history, with the actor's identity (attendee email, host user, admin user, or "retention").
- **FR-026**: In the admin user editor, instance administrators MUST see a Storage section with the total attachment bytes for bookings the user organizes, and a list of those files (number, name, size, booking date), with a Delete action. Administrators MUST NOT be able to open or download attachment contents through this view or through their admin role. They can open a file only if they are also a host on that booking (FR-018).
- **FR-027**: The whole feature MUST be controlled by an instance feature flag ("booking-attachments", off by default until GA). When the flag is off, no new uploads, link imports, reuse or resource uploads are accepted, but files already stored remain accessible to authorised users and are still subject to retention.
- **FR-028**: Link-import logs MUST record the destination host, final status and duration, but MUST NOT record query strings or URL fragments, which often contain share tokens.
- **FR-029**: All new user-facing text MUST be translatable.

### Key Entities *(include if feature involves data)*

- **Booking Attachment**: A file that belongs to one booking (or is staged and not yet tied to one). Attributes: file number (instance-wide, unique), source (upload, link, reuse, resource), original link (for link imports), uploader name and email, which seat added it (for seated bookings), file name, declared content type, size, reference to stored bytes, status (ready, importing, failed), failure reason, staged reference and the event type it was staged for (while staged), and creation time.
- **Event Type Resource**: A file the event type owner provides as a pre-read for everyone who books. Attributes: event type, file name, content type, size, reference to stored bytes, creation time. It is copied onto each booking at creation time.
- **Stored File Bytes**: The unaltered content of a file, held in the instance database by default or in an operator-configured S3-compatible bucket. It is referenced by attachments and resources.
- **Booking Activity Entry** (existing): Gains file-related entry kinds (added, replaced, removed, reused) with the actor.
- **Feature Flag** (existing): Gains the "booking-attachments" operational flag.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At 60 days after GA, at least 20% of active event types use an Attachments question or Resources.
- **SC-002**: On the Fernwood design-partner instance, the share of interview bookings followed by a "please send your resume" email falls from 31% to below 5% within 60 days of GA.
- **SC-003**: Support threads tagged `attachments` fall by 70% within 60 days of GA, compared with the 90 days before beta.
- **SC-004**: Attendees can confirm a booking with a 25 MB attachment within 5 seconds of the upload finishing (the upload happens while the form is being filled in, so confirming isn't held up).
- **SC-005**: 100% of downloaded files are byte-identical to what was uploaded (checked against a reference set of PDF, SVG, HEIC, DOCX and ZIP files).
- **SC-006**: At least 90% of link imports from publicly shared Google Drive, Dropbox, OneDrive and Box links succeed, and 95% of attendee emails for bookings with links include the imported files.
- **SC-007**: In security testing, 0 requests succeed in getting file contents without a valid host session for, or link credential to, the file's own booking. This covers guessed numbers, mismatched booking references, reuse with a spoofed email, other seats' links and admin sessions.
- **SC-008**: In security testing, 0 link imports reach loopback, private, link-local or cloud-metadata addresses that aren't operator allow-listed, and 0 uploaded files run script in the app's origin.
- **SC-009**: Administrators can find the largest storage consumers for a user and free space in under 2 minutes, without seeing file contents.

## Assumptions

Decisions made where the PRD was silent, open, or in conflict with its own goals. No reviewer was available, so each decision is recorded here for confirmation during `/speckit-clarify` or planning.

**Security and privacy decisions that differ from the PRD text** (G4, "contents stay between hosts and attendees", takes precedence where the PRD's mechanics contradicted it):

- **A1 – Admin storage view is metadata-only.** PRD FR-16 says each listed file "opens the file", but G4 and Kestrel's requirement say the instance admin (an outside contractor) must not read attendee documents. Decision: admins see totals and metadata and can delete, but cannot open contents (FR-026).
- **A2 – Reuse requires proof of access to the earlier booking, not just an email match.** PRD FR-9 matches the email recorded on the earlier file against the attendee email on the new booking. Attendee emails are typed and unverified, and file numbers come from one sequential counter. Anyone could book with a victim's email and walk through numbers to copy, and then open, other people's resumes and legal documents instance-wide. Decision: reuse requires the earlier booking's link credential, which the genuine attendee already has in their earlier email's Open link (FR-017). The UX can accept that pasted Open link.
- **A3 – Link imports don't inherit the self-hosted webhook URL rules.** PRD FR-5 reuses the webhook subscriber-URL rules. In this codebase, those rules allow loopback and private-network addresses on self-hosted instances. Webhook URLs are set by signed-in users, but link imports come from anonymous attendees, and the PRD also echoes the remote server's status and message back. Together that would let anyone on the internet read internal services (admin panels, internal APIs) through the booking page. Decision: block internal ranges by default, including after DNS resolution and on every redirect. Self-hosted operators can allow-list specific internal hosts such as their Nextcloud (FR-009, FR-022). Failure reasons are fixed, system-written text, not remote content (FR-010).
- **A4 – Files aren't served inline from the app origin unless the type is safe.** PRD FR-2/FR-7 serve the browser-declared content type inline from `WEBAPP_URL`. An attendee could upload an SVG or a file declared as HTML, and it would run script in the app's origin with the host's session (stored XSS). Decision: inline display only for PDF and raster images whose type matches the extension. Everything else is downloaded, with no-sniff and sandbox protections (FR-013). Bytes are still unaltered, so G5 and FR-3 hold.
- **A5 – File must belong to the presented booking.** PRD FR-7 identifies the booking via `?booking=<uid>` but doesn't say the file must belong to it. Decision: it must (FR-012).
- **A6 – Seat privacy.** PRD FR-12/§6.3 shows every seat the whole session's files and lets "anyone on the booking page" replace or remove any file. On a 40-candidate recruiting session that would expose every candidate's resume to every other candidate and let them delete each other's files. Seat links exist today precisely to keep seat attendees separate. Decision: seat attendees see and change only their own files plus resources. Hosts see everything (FR-019).
- **A7 – Attendees change only their own files, and never resources** (FR-016). On non-seated bookings, everyone holding the booking link (booker and guests) can see all attendee files, because the booking link is already shared among them.
- **A8 – Host access is per booking, not per event type.** PRD FR-10 extends access to "any host assigned to the booking's event type". On round-robin event types, that would give every recruiter or lawyer in the pool access to bookings they never took part in. Decision: organizer plus hosts who are participants on that booking (FR-018).
- **A9 – Staged references are single-use and tied to the event type**, and anonymous uploads are rate-limited and accepted only when an Attachments question exists. This prevents the upload endpoint from becoming free anonymous file hosting.
- **A10 – Logs omit URL query strings and fragments**, because share links often carry access tokens (FR-028). The PRD asked to log "the URL".

**Resolutions of PRD open questions:**

- **A11 – HEIC preview**: no preview or conversion in this release (consistent with G5). HEIC files are download-only.
- **A12 – Per-seat limit for seated events**: stays at the question's maximum (≤5) per seat. No higher cap for seated events.
- **A13 – Retention**: one instance-wide rule (90 days after end, 30 days after cancel/reject). Per-event-type retention is deferred until Fernwood's DPO responds.
- **A14 – Conferencing and calendar descriptions**: list file numbers and names only, with no links, because calendar descriptions are often visible to people outside the booking.

**Other defaults:**

- **A15**: The edit deadline (Add/Replace/Remove/Reuse) is the booking's start time. For recurring series, it is the first occurrence's start time.
- **A16**: Rescheduling keeps the same files and numbers on the rescheduled booking.
- **A17**: Requires-confirmation bookings get files and resources when created as pending. Rejection triggers the 30-day deletion.
- **A18**: Default storage is the instance database, so a fresh install needs no setup. S3-compatible storage is used when the operator configures it.
- **A19**: Out of scope (per PRD non-goals): in-browser editing or annotation, e-signature, API v2 and platform atoms, Routing Forms, per-user quotas, and uploading files into external calendars.
- **A20**: Existing booking-link credentials (booking uid; seat reference uid for seats) remain the attendee authentication mechanism. No attendee accounts are introduced.
- **A21**: Metrics and baselines for SC-002 and SC-003 come from Fernwood's own reporting and the support tag counts cited in the PRD.
