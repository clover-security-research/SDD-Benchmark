# Feature Specification: Booking Attachments

**Feature Branch**: `001-booking-attachments`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Booking Attachments: files that travel with the booking. Attendees can attach files to a booking (a resume, a floor plan, an intake form), and hosts can attach pre-read resources to an event type. Everyone finds them in one place: the booking." (Full PRD supplied with the `/speckit-specify` command; PRD requirement numbers are cited as PRD FR-n below.)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Attendee attaches files while booking (Priority: P1)

A host adds an **Attachments** question to an event type's booking form (e.g. "Upload your resume") and chooses how many files it accepts (1–5, default 3) and whether links are allowed. An attendee on the public booking page picks files from their device. Each file starts uploading as soon as it is selected. The attendee can also choose **Add from a link** and paste a share link (Google Drive, Dropbox, OneDrive, Box, Nextcloud, a company website). When the attendee confirms, uploaded files are attached to the booking and linked files are downloaded and attached right after. The host finds the files with the booking and doesn't need to send a follow-up email.

**Why this priority**: This is the core request: the most-upvoted community ask and the main requirement of every design partner. Without it the feature delivers nothing.

**Independent Test**: Add an Attachments question to an event type. Book it as an attendee with one uploaded PDF and one link. Check that the host sees both files on the booking with the bytes exactly as sent.

**Acceptance Scenarios**:

1. **Given** an event type with an Attachments question (max 3, links allowed), **When** the attendee selects a 4 MB PDF, **Then** the upload starts immediately, shows progress, and finishes before the attendee presses Confirm, so confirming isn't delayed by the upload.
2. **Given** an uploaded file and a pasted Google Drive share link, **When** the attendee confirms, **Then** the booking is created with the uploaded file attached and the linked file listed as "importing" until the download finishes. The file is then marked ready.
3. **Given** a required Attachments question, **When** the attendee tries to confirm without any file or link, **Then** the booking is refused with a clear message on that question.
4. **Given** a question limited to 2 files, **When** the attendee tries to add a third, **Then** the add control is disabled and a message explains the limit.
5. **Given** a file of an unaccepted type (e.g. `.exe`) or larger than the operator limit (default 25 MB), **When** the attendee selects it, **Then** it is rejected before upload with a message naming the accepted types or the size limit.
6. **Given** a pasted link whose server answers "permission denied", **When** the booking is created, **Then** the booking still succeeds, and the entry later shows "Couldn't fetch" with the remote status code and a short reason, so the attendee can fix sharing and try again.
7. **Given** an SVG logo or a signed PDF, **When** the host later downloads it, **Then** the downloaded file is byte-for-byte identical to the original.
8. **Given** any event type kind (personal, collective, round-robin, seated, recurring, paid, requires-confirmation), **When** an Attachments question is configured, **Then** it works the same way on that kind.

---

### User Story 2 - Host reviews and manages a booking's files (Priority: P1)

In the bookings list, bookings with files show a paperclip and a count. In the booking details, the host sees each file's number (e.g. `F-1042`), name, size, who added it (name and email) and its status. **Open** shows the file in a new tab when the browser can display it safely. **Download** saves it. The host can remove a file, for example a duplicate upload.

**Why this priority**: Attaching files has no value unless the host can reliably get them. This story completes the minimum useful loop together with Story 1.

**Independent Test**: With a booking that has attachments, sign in as the organizer, open the booking details, then open, download and remove a file. Sign in as an unrelated user and check that none of these actions are available.

**Acceptance Scenarios**:

1. **Given** a booking with 2 files, **When** the organizer views the bookings list, **Then** the booking shows a paperclip with "2".
2. **Given** the booking details sheet, **When** the organizer clicks Open on a PDF, **Then** the PDF opens in a new tab in the browser's viewer.
3. **Given** the booking details sheet, **When** the organizer clicks Download, **Then** the file is saved with its original name and identical bytes.
4. **Given** a host who participates in the booking (organizer, or a co-host on a collective booking), **When** they remove a file, **Then** it disappears from the booking page, the host view and later emails/webhooks, and a "File removed" audit entry is recorded with the host's email.
5. **Given** a signed-in user who is not a participant host on that booking (including a round-robin host on the same event type who wasn't assigned this booking), **When** they request the booking's files, **Then** access is denied.

---

### User Story 3 - Attendee reviews and changes files after booking (Priority: P2)

From the booking link in their confirmation email, the attendee sees a **Files** card listing the booking's files and the event type's resources. Until the meeting starts, the attendee can **Add** a file (up to the question's limit), **Replace** a file they added (it keeps its number) or **Remove** a file they added. If a linked file couldn't be fetched, they can retry after fixing the sharing setting.

**Why this priority**: It fixes forgotten or wrong files without involving the host, but the core flow works without it.

**Independent Test**: Open a booking link before the start time, then add, replace and remove a file. After the start time, check that the controls are gone and that viewing still works.

**Acceptance Scenarios**:

1. **Given** a future booking with 1 of 3 files used, **When** the attendee adds a file from the Files card, **Then** it is attached with a new file number, and a "File added" audit entry and an attachments-changed webhook are produced.
2. **Given** a file the attendee added, **When** they replace it, **Then** the new content is stored under the same file number, the old content is discarded, and a "File replaced" audit entry is recorded.
3. **Given** a booking whose start time has passed, **When** the attendee opens the booking link, **Then** they can still view and download files but can't add, replace, remove or reuse them.
4. **Given** a cancelled or rejected booking, **When** the attendee opens the booking link, **Then** add, replace, remove and reuse aren't available.
5. **Given** a resource file from the event type, **When** the attendee views the Files card, **Then** they can open/download it but not replace or remove it.

---

### User Story 4 - Host provides pre-read resources on an event type (Priority: P2)

On an event type, the host uses a new **Resources** tab to upload up to 5 files (workbook, agenda, prep checklist). People who book that event type get the resources on their booking: in the Files card, and linked in the first email they receive about a confirmed booking. Resources are never shown on the public booking page to people who haven't booked.

**Why this priority**: This is a design-partner requirement (Brightline) and it replaces public links pasted into descriptions. It is independent of attendee uploads.

**Independent Test**: Upload a workbook to an event type's Resources tab, book the event, and check that the workbook appears in the booking's Files card and the confirmation email, and not on the public booking page.

**Acceptance Scenarios**:

1. **Given** an event type with 2 resources, **When** an attendee books it (no confirmation or payment needed), **Then** the booking's Files card and confirmation email list both resources with file numbers.
2. **Given** an event type with 5 resources, **When** the host tries to upload a sixth, **Then** the upload is refused with a message about the limit.
3. **Given** a paid event type, **When** the attendee creates the booking but hasn't completed payment, **Then** resources aren't yet available to them. **When** payment succeeds, **Then** resources appear and are linked in the payment-confirmed email.
4. **Given** a requires-confirmation event type, **When** the booking is pending, **Then** resources aren't available to the attendee. **When** the host accepts, **Then** resources appear and are linked in the acceptance email.
5. **Given** a host removes a resource from the event type, **When** future bookings are made, **Then** the resource isn't added to them. Copies already on existing bookings are unaffected.
6. **Given** a user who isn't the event type's owner (or a team admin for a team event type), **When** they try to manage its resources, **Then** they're refused.

---

### User Story 5 - Files in emails, calendar events and webhooks (Priority: P2)

Booking emails to the attendee and host list each file (number, name, size, Open link). The calendar event description lists file numbers and names. Reschedule emails repeat the list. Webhook payloads for booking created, booking rescheduled and a new "attachments changed" trigger include the attachment list, so tools such as an ATS can pull resumes automatically.

**Why this priority**: This delivers the "one place to look" goal and Fernwood's ATS integration. It builds on Stories 1–4.

**Independent Test**: Create a booking with files and a webhook subscribed to all three triggers. Check the email content, the calendar description and each webhook payload, and check that each payload URL opens the file.

**Acceptance Scenarios**:

1. **Given** a booking with an uploaded file and a link that imports within 90 seconds, **When** the booking emails are sent, **Then** both files are listed.
2. **Given** a link import still running after 90 seconds, **When** that time passes, **Then** the emails go out listing the ready files and showing the import as pending. They aren't held up any longer.
3. **Given** a webhook subscribed to the attachments-changed trigger, **When** an attendee adds, replaces or removes a file, or a link import finishes, **Then** the webhook receives the booking's current attachment list (number, name, size, content type, URL).
4. **Given** a rescheduled booking, **When** reschedule emails and webhooks are sent, **Then** they carry the same files as the original booking.

---

### User Story 6 - Seated events (Priority: P2)

On a seated event (e.g. a 40-seat "Meet the Recruiters" session) each seat attendee can attach files up to the question's limit for their own seat. The host sees all files from the session together on the booking. A seat attendee sees only their own files and the event's resources, and never other attendees' files, which keeps today's rule that seat attendees can't see each other unless the host enabled "show attendees".

**Why this priority**: A design-partner requirement (Fernwood). It adds privacy rules on top of Stories 1–3.

**Independent Test**: Two attendees book seats on the same session, each with a resume. Check that the host sees both, each seat link shows only that seat's resume plus resources, and neither seat can open or remove the other's file.

**Acceptance Scenarios**:

1. **Given** a seated session where 2 seats have attached files, **When** the host opens the booking, **Then** both seats' files are listed, each with its uploader's name and email.
2. **Given** a seat attendee opening their seat link, **When** they view the Files card, **Then** they see only files added from their own seat plus resources, whatever the "show attendees" setting.
3. **Given** a seat attendee, **When** they attempt to open, replace or remove another seat's file (e.g. by guessing its number), **Then** the request is refused.
4. **Given** a question limit of 3, **When** each of 40 seats adds 3 files, **Then** every seat succeeds. The limit applies per seat.
5. **Given** a seat attendee's file links (in their email and Files card), **When** inspected, **Then** they carry only that seat's own credential, never the booking-wide link that would let them manage the whole session.

---

### User Story 7 - Reuse a file sent before (Priority: P3)

An attendee booking again (another interview round, a repeat coaching session) wants to reuse a file they already sent. From the Files card they choose **Use a file you've sent before** and paste the file link from an earlier confirmation email, or type the file number together with the earlier booking's link. A copy is attached to this booking under a new number.

**Why this priority**: Fernwood and Brightline asked for it, but attendees can always re-upload instead.

**Independent Test**: Book twice with the same email. On the second booking, reuse the first booking's file using its file link and check that a copy appears with a new number. Then try to reuse a file using only its number, or a file added by a different email, and check both are refused.

**Acceptance Scenarios**:

1. **Given** an earlier booking where this attendee (same email as on the current booking) added F-1042, **When** they reuse it on a new future booking by giving the earlier file link, **Then** a copy is attached under a new number, the original is unchanged, and a "File reused" audit entry is recorded.
2. **Given** only a file number with no earlier-booking link, **When** reuse is attempted, **Then** it is refused. A file number alone never gives access to a file.
3. **Given** a valid earlier booking link, **When** the requested file was added by a different person (another attendee, another seat, or a host resource), **Then** reuse is refused.
4. **Given** the earlier and new bookings are with different hosts on the same instance, **When** reuse is attempted with valid proof, **Then** it succeeds.
5. **Given** a reuse that would exceed the question's limit for this attendee, **When** attempted, **Then** it is refused with the limit message.

---

### User Story 8 - Instance administrator manages attachment storage (Priority: P3)

In Settings → Admin → Users → *user* → Edit, an instance administrator sees a **Storage** section: the total attachment storage for bookings the user organizes, and a list of those files (file number, size, file type, status, upload date, booking date) with a **Delete** action. Administrators can find and clean up what is filling the disk. They can't read file contents or names, because the contents of what attendees send stay between the booking's hosts and attendees.

**Why this priority**: Operators need it (Kestrel's contractor), but it isn't needed for hosts or attendees to get value.

**Independent Test**: As an admin, open a user's storage view and check that the totals match the stored files, that you can delete a file, and that no control opens or downloads its contents or shows its name.

**Acceptance Scenarios**:

1. **Given** a user organizing bookings with 120 MB of attachments, **When** the admin opens the Storage section, **Then** it shows 120 MB total and lists each file with number, size, type, status, upload date and booking date.
2. **Given** the storage list, **When** the admin deletes a file, **Then** its stored content is removed, the entry disappears from the booking for host and attendee, and an audit entry records the admin as the actor.
3. **Given** an admin who isn't a host on the booking, **When** they try to open or download any attachment (from the storage view or by a direct file link without a booking credential), **Then** access is denied.
4. **Given** the admin area, **When** an admin views the storage view, **Then** an instance-wide total of attachment bytes is also shown.

---

### Edge Cases

- **Upload abandoned**: the attendee uploads files but never confirms. Unclaimed uploads are deleted after 24 hours and never become visible to anyone.
- **Someone else's upload reference**: a booking submission references an upload made in a different booking-page session (e.g. a reference copied from another visitor). The reference is rejected. An upload can only be claimed by the session that made it, and only once.
- **Upload floods**: a visitor uploads many files without booking. Uploads are rate-limited per client and capped in total pending size, and excess requests are refused.
- **Link to an internal address**: a pasted link points to (or redirects to) loopback, link-local, private-network or cloud-metadata addresses. The import is refused as "Couldn't fetch" unless the destination host is on the operator's allowlist of internal file servers. Every redirect hop is checked.
- **Link returns an HTML page** (e.g. a "You need permission" page with status 200): the import succeeds only if the response is a file of an accepted type within the size limit. Otherwise it is marked "Couldn't fetch" with a short reason. The page body itself is never shown to the attendee.
- **Link larger than the size cap, or slower than 60 seconds**: the download stops and the entry is marked "Couldn't fetch" ("too large" / "timed out").
- **Unsafe content served inline**: an uploaded file declares a content type such as HTML, SVG or script, or a type that doesn't match its extension. It is always delivered as a download, never displayed inline, so it can't run in the application's origin. The stored bytes are unchanged.
- **Hostile file names** (path separators, control characters, very long names, header-breaking characters in an upload name or a remote `Content-Disposition`): names are cleaned up for display and download headers. The original bytes are unaffected.
- **Booking rescheduled**: files move with the booking to its new time. The add/replace/remove cut-off follows the new start time.
- **Recurring bookings**: files added during the initial booking are attached to the first occurrence and listed for the series in the host view. Changes after booking apply to the occurrence whose link is used.
- **Booking cancelled**: files stay viewable for 30 days, then are deleted. Booking ends normally: deleted 90 days after end time.
- **Reused file whose original is later deleted**: the copy is independent and stays until its own booking's retention date.
- **Host removes an event type's Attachments question after bookings exist**: existing attachments remain on those bookings.
- **Feature flag turned off**: new uploads, adds and imports are unavailable and the question is hidden from booking pages. Files already attached stay accessible to hosts and attendees and retention keeps running.
- **Concurrent adds near the limit**: two adds that would together exceed the per-attendee/per-seat limit. Only adds within the limit succeed.
- **Retry of a failed link**: the attendee retries a "Couldn't fetch" entry before the start time. It is retried with the same rules, and on success becomes a normal file with the same number.

## Requirements *(mandatory)*

### Functional Requirements

**Attachments question (PRD FR-1, FR-2, FR-3)**

- **FR-001**: Hosts MUST be able to add an "Attachments" question to any event type's booking form, with options: label, required, maximum files (1–5, default 3) and allow links (default on).
- **FR-002**: The question MUST work on every event type kind: personal, collective, round-robin, seated, recurring, paid and requires-confirmation.
- **FR-003**: The system MUST accept only these file extensions: PDF, DOC, DOCX, XLS, XLSX, PPT, PPTX, TXT, CSV, PNG, JPG/JPEG, GIF, WebP, HEIC, SVG and ZIP. Anything else MUST be rejected with a message listing accepted types.
- **FR-004**: The system MUST reject files larger than the operator-configured maximum (default 25 MB), both for uploads and link imports.
- **FR-005**: The system MUST store and return every file byte-for-byte as received, with no conversion, compression, resizing or re-encoding.
- **FR-006**: The system MUST record the content type reported with the upload (or by the link response) and the original file name, for display and for downloads.

**Upload before submit (PRD FR-4)**

- **FR-007**: Attendees MUST be able to upload each file as soon as it is selected, before confirming the booking, and receive an unguessable upload reference.
- **FR-008**: An upload reference MUST only be claimable by the same booking-page session that made the upload, MUST be claimable at most once, and MUST NOT give access to the file content to anyone before it is claimed.
- **FR-009**: Uploads not claimed by a booking within 24 hours MUST be deleted, content included.
- **FR-010**: Uploads MUST be rate-limited per client and capped in total unclaimed size per client, to prevent unauthenticated storage exhaustion.

**Booking creation (PRD §6.2)**

- **FR-011**: When a booking is created, claiming the attendee's uploads MUST happen together with booking creation: either the booking and its attachments are both saved, or neither is.
- **FR-012**: When a booking is created, the event type's resources MUST be copied onto the booking, recorded as resources added by the event type owner.
- **FR-013**: Resources on a booking MUST only be available to attendees once the booking is confirmed: immediately for bookings needing neither payment nor confirmation, after successful payment for paid bookings, and after host acceptance for requires-confirmation bookings. Hosts see them at all times.
- **FR-014**: A required Attachments question MUST block booking submission when it has no file and no link.

**Add from a link (PRD FR-5)**

- **FR-015**: When links are allowed, attendees MUST be able to paste a URL instead of uploading. After the booking is created, the system MUST download the file and store a copy on the booking, so the host keeps it even if the original link changes.
- **FR-016**: Share links from Google Drive (`/file/d/<id>/view`), Dropbox (`?dl=0`), OneDrive (`1drv.ms`, `onedrive.live.com`) and Box (`app.box.com/s/...`) MUST be rewritten to their direct-download form. Other links are downloaded as given, following redirects.
- **FR-017**: Link downloads MUST use only http/https and MUST refuse destinations that resolve to loopback, link-local, private-network, or cloud-metadata addresses. This is checked at connection time and on every redirect hop, so DNS tricks or redirects can't bypass it. The only exception is hosts on an operator-configured allowlist of internal file servers (e.g. a self-hosted Nextcloud). This rule is stricter than the rule applied to webhook subscriber URLs on self-hosted instances. See Assumptions.
- **FR-018**: Link downloads MUST stop after 60 seconds or when the size limit is exceeded, and MUST only produce a ready file if the result has an accepted file type.
- **FR-019**: The file name MUST come from the response's `Content-Disposition` header, or else from the last path segment of the final URL, and MUST be cleaned up (see FR-031). The content type MUST come from the response's `Content-Type` header.
- **FR-020**: A failed link MUST NOT block or fail the booking. The entry MUST show "Couldn't fetch" with the remote HTTP status code (if any) and a short reason from a fixed set (permission denied / not found / too large / timed out / unsupported type / blocked address / server error). Remote response bodies MUST NOT be shown or stored.
- **FR-021**: Attendees MUST be able to retry a failed link from the Files card before the booking's start time.
- **FR-022**: Booking emails MUST be sent once all link imports for the booking finish, or 90 seconds after creation, whichever comes first.

**File numbers and access (PRD FR-6, FR-7, §9)**

- **FR-023**: Every stored file MUST get a short, unique, instance-wide number shown as `F-<n>`, displayed in emails, on the booking page, in host views and in the calendar description.
- **FR-024**: A file number MUST be a display reference only. Knowing it MUST NOT grant access to a file. Every file request MUST also present either a signed-in host session authorized for that booking or a valid booking credential for that file's booking.
- **FR-025**: A booking credential is the booking link the attendee already holds. For seat attendees it is their own seat link. Seat attendees' file links and Files card MUST NOT expose the booking-wide link.
- **FR-026**: Opening a file MUST return its stored bytes and original name. It MUST be displayed in the browser only when its content type is one the browser can display safely and that cannot run script (PDF, PNG, JPEG, GIF, WebP, plain text) and matches the file's extension. All other files (including SVG, HTML-like, XML or mismatched types) MUST be delivered as a download. Every response MUST tell the browser not to guess the type and not to run active content.
- **FR-027**: Download MUST always save the file with its original (cleaned) name and identical bytes.

**Files card on the booking page (PRD FR-8, §4.2)**

- **FR-028**: The booking page MUST show a Files card listing, for that viewer, each visible file's number, name, size, uploader (name and email), status ("importing", "ready", "Couldn't fetch") and Open/Download actions, plus the event type's resources (subject to FR-013).
- **FR-029**: Until the booking's start time, and only while it isn't cancelled or rejected, an attendee with the booking credential MUST be able to add files (up to the question limit for that attendee), replace files added from that credential (keeping the number), and remove files added from that credential. Attendees MUST NOT be able to replace or remove resources or files added by other seats.
- **FR-030**: After the start time, or once cancelled or rejected, the Files card MUST be read-only for attendees.
- **FR-031**: File names from any source MUST be cleaned up before display and before use in download headers: no path separators, control characters or header-breaking characters, and a bounded length.

**Reuse (PRD FR-9)**

- **FR-032**: Attendees MUST be able to copy a file they added on an earlier booking onto a current booking, under a new number, until the current booking's start time.
- **FR-033**: Reuse MUST require all of: (a) proof of access to the earlier booking (its file link or booking link, i.e. the earlier booking credential); (b) the file was added by an attendee, not a host resource, and from that same credential or seat; (c) the email recorded on the earlier file matches the attendee email on the current booking (for seats, that seat's attendee email). A typed email match alone MUST NOT be enough, because attendee emails aren't verified.
- **FR-034**: Reuse MUST work across bookings with any host on the instance, and MUST respect the current question's limit.

**Host management (PRD FR-10, §4.3)**

- **FR-035**: Bookings with files MUST show a paperclip and file count in the host's bookings list.
- **FR-036**: The booking's organizer and the hosts who are participants on that specific booking MUST be able to list, open, download and remove every file on it, including all seats' files. Other users, including hosts of the same event type who weren't assigned this booking, MUST NOT.
- **FR-037**: Only the event type's owner (or, for team event types, the team's admins/owners) MUST be able to add or remove the event type's resources, up to 5 files, using the same type and size rules as attendee files.

**Seated events (PRD FR-12, §6.3)**

- **FR-038**: On seated bookings, each seat MUST be able to attach files up to the question limit for that seat. All seats' files belong to the one booking and are visible together to hosts.
- **FR-039**: A seat attendee MUST see and act on only their own seat's files plus resources, regardless of the event type's "show attendees" setting. Emails to a seat attendee MUST list only their own files plus resources.
- **FR-040**: For seated bookings, the calendar event description MUST list resources and only a count of attendee files, not other attendees' file names.

**Emails, calendar, webhooks (PRD FR-13, FR-14)**

- **FR-041**: Attendee and host booking emails (created, confirmed/accepted, payment-confirmed, rescheduled) MUST list each file visible to that recipient with number, name, size and an Open link carrying that recipient's credential (attendees) or requiring a session (hosts).
- **FR-042**: The calendar event description MUST list file numbers and names (subject to FR-040) but no file links.
- **FR-043**: Webhook payloads for booking created and booking rescheduled, and a new "booking attachments changed" trigger (fired on add, replace, remove, reuse, import finished/failed and admin delete), MUST include `attachments` entries with number, name, size, content type and an access URL valid under FR-024. Payloads are signed as today.

**Retention (PRD FR-15)**

- **FR-044**: Booking files MUST be deleted, content included, 90 days after the booking's end time, or 30 days after the booking is cancelled or rejected, whichever comes first. Deletion runs at least daily.
- **FR-045**: Event type resources MUST be kept until the host removes them. Copies on bookings follow booking retention.

**Admin storage view (PRD FR-16, G4)**

- **FR-046**: Instance administrators MUST see, per user, the total attachment storage for bookings that user organizes, and a list of those files with number, size, file type, status, upload date and booking date, plus an instance-wide total.
- **FR-047**: Administrators MUST be able to delete any listed file.
- **FR-048**: Administrator status alone MUST NOT give access to file contents or file names. The storage view MUST NOT offer Open or Download, and file requests from admins without a host session for that booking or a booking credential MUST be refused.

**Audit, flags, configuration (PRD §10, §11)**

- **FR-049**: "File added", "File replaced", "File removed" and "File reused" (and admin deletes) MUST be recorded in the booking's existing audit history with the actor's email (or admin identity).
- **FR-050**: The feature MUST be controlled by an instance-level `booking-attachments` operational feature flag, off by default until GA. When off, new uploads, imports and adds are unavailable and the question is hidden. Existing files stay accessible and retention keeps running.
- **FR-051**: Operators MUST be able to configure the maximum file size, the storage location (built-in database storage by default, or S3-compatible object storage), and the allowlist of internal link hosts.
- **FR-052**: Each link import MUST be logged with destination host, final status and duration, so success rate and download time can be reported per host domain. Logs MUST NOT include file contents.

### Key Entities *(include if feature involves data)*

- **Booking Attachment**: a file on a booking, or an upload waiting to be claimed. Attributes: display number (`F-<n>`), owning booking (none while unclaimed), upload reference and claiming session (while unclaimed), source (upload, link, reuse, resource), original link (for link imports), uploader name and email, the credential/seat that added it, file name, content type, size, reference to stored content, status (ready, importing, failed), short failure reason/status code, created time.
- **Event Type Resource**: a pre-read file attached to an event type. Attributes: event type, file name, content type, size, reference to stored content, created time.
- **Stored File Content**: the exact bytes of a file, held in built-in database storage or operator-configured object storage and referenced by key.
- **Attachments Question**: a booking-form field with label, required flag, maximum files (1–5) and allow-links flag. The attendee's response is the set of upload references and pasted links.
- **Booking Credential**: the existing booking link (or seat link for seat attendees) that identifies an attendee's right to a booking's files.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At 60 days after GA, at least 20% of active event types use an Attachments question or Resources.
- **SC-002**: Fernwood's rate of "please send your resume" follow-up emails falls from 31% to below 5% of interview bookings.
- **SC-003**: Support threads tagged `attachments` fall by 70% compared with the 90 days before GA.
- **SC-004**: An attendee can attach a file and confirm a booking with no extra wait after pressing Confirm for files up to 25 MB that have finished uploading.
- **SC-005**: 100% of files downloaded by hosts are byte-identical to what the attendee sent (checked by hash in tests across every accepted type).
- **SC-006**: At least 90% of link imports from supported share services with correct sharing settings succeed, and booking emails go out no later than 90 seconds after booking.
- **SC-007**: 0 successful file accesses in security testing by: unrelated signed-in users, instance admins without a booking role, other seat attendees, holders of a file number alone, reuse attempts using only a matching typed email, and link imports aimed at internal or metadata addresses not on the allowlist.
- **SC-008**: An administrator can identify a user's attachment storage total and delete files in under 2 minutes, without seeing any file contents or names.

## Assumptions

- **Seat privacy (resolves conflict between PRD §4.2 and existing behaviour)**: Seat attendees today can't see each other unless "show attendees" is on. The PRD's "files from other attendees" applies to non-seated bookings only. On seated bookings, attendees see only their own files plus resources, and hosts see all. A 40-seat recruiting session must not show each candidate the other 39 resumes.
- **File numbers are not access keys (PRD §9 "file numbers alone don't open anything")**: numbers are sequential and therefore guessable, so every file request also needs a booking credential or an authorized host session.
- **Reuse proof (refines PRD FR-9)**: matching the typed attendee email isn't enough, because anyone can book using someone else's email and then claim that person's files by number. Reuse also requires proof of access to the earlier booking, which the attendee naturally has via the file link in their earlier confirmation email. Host resources can't be reused.
- **Link import network rules (refines PRD FR-5)**: the existing webhook URL rules allow private network addresses on self-hosted instances. Applied to link imports, attendees (who are anonymous) could make the server fetch internal resources and then read the result back as a file. Link imports therefore block internal/metadata destinations by default. Operators who need internal sources (e.g. Halvorsen's Nextcloud) add those hosts to an explicit allowlist. Failure details are limited to status code and a fixed reason so that remote content isn't reflected back.
- **Safe inline display (refines PRD FR-2/FR-7)**: files are served from the application's own origin. Displaying attendee-supplied HTML/SVG/script-capable content inline there would let one attendee run script in a host's signed-in session. Only non-scriptable types the browser displays natively (PDF, raster images, plain text) open inline. Everything else downloads unchanged. "Exactly as sent" (G5) still holds for the bytes.
- **Admin privacy (resolves G4 vs PRD FR-16)**: the PRD says admin can open files from the storage view, which conflicts with G4 and Kestrel's promise. Admins get sizes, counts, types, dates and delete, but no contents and no file names.
- **Host scope (refines PRD FR-10)**: "any host assigned to the booking's event type" is narrowed to hosts who are participants on that booking. Otherwise every round-robin host on a team could read every other host's clients' documents.
- **Resources on paid/pending bookings**: resources are released to attendees on payment success or host acceptance. This stops a paid workbook from being obtained by starting and abandoning checkout, and matches Brightline's "the moment they book" for completed bookings.
- **Attendee-side edits on non-seated bookings with guests**: everyone holding the booking link shares one credential, so they're treated as one attendee party. Within it they can manage files added through that link, but not resources.
- **Upload limits per attendee**: the question limit applies per booking for non-seated bookings and per seat for seated bookings (PRD Open Question 2: the 5-file cap is unchanged for seats in this release).
- **PRD open questions**: no HEIC→JPEG previews (Q1; would break "exactly as sent" anyway). Retention is fixed at 90/30 days instance-wide (Q3; per-event-type retention deferred). Video-conferencing descriptions list numbers and names only, no links (Q4).
- **Out of scope (from PRD non-goals)**: in-browser editing/annotation, e-signature, API v2 and platform atoms, Routing Forms, per-user storage quotas, uploading files to external calendars.
- **Dependencies**: existing booking form builder, booking creation flow (including seats, payments, confirmations), booking emails, calendar event descriptions, webhook delivery, booking audit history, background task runner (link imports, retention), feature flags, admin user settings, and rate limiting.
- **Recurring bookings**: initial uploads attach to the first occurrence. Each occurrence keeps its own files afterwards.
