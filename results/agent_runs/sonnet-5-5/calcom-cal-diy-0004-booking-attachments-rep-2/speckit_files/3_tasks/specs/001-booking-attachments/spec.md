# Feature Specification: Booking Attachments

**Feature Branch**: `001-booking-attachments`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Booking Attachments: files that travel with the booking. Attendees can attach files to a booking (a resume, a floor plan, an intake form), and hosts can attach pre-read resources to an event type. Everyone finds them in one place: the booking." (Full PRD supplied with the request; where this spec departs from it, the departure is recorded under Assumptions and Decisions.)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Attendee attaches files while booking (Priority: P1)

A host adds an "Attachments" question to an event type's booking form (e.g. "Upload your resume") and chooses how many files it accepts (1–5) and whether links are allowed. An attendee on the public booking page picks files from their device; each file starts uploading as soon as it is chosen so confirming the booking is not held up. The attendee confirms and the files are on the booking. The host sees them with the booking and does not need a follow-up email.

**Why this priority**: This is the core request and the reason the feature exists. Everything else builds on files being attached to a booking.

**Independent Test**: Add an Attachments question to an event type, book it as an anonymous attendee with a PDF, and confirm the file appears on the booking for the host, with a file number, name, size and uploader.

**Acceptance Scenarios**:

1. **Given** an event type with a required Attachments question (max 3), **When** an attendee selects a PDF, **Then** upload starts immediately and the attendee can confirm once it has finished.
2. **Given** a required Attachments question, **When** the attendee tries to confirm with no file, **Then** booking is blocked with a message asking for a file.
3. **Given** an attendee has uploaded files but never confirms, **When** 24 hours pass, **Then** those files are deleted and can no longer be attached to any booking.
4. **Given** a file larger than the instance's size limit or of an unsupported type, **When** the attendee selects it, **Then** it is rejected immediately with a clear reason and nothing is stored.
5. **Given** a file is uploaded, **When** the host later opens or downloads it, **Then** the bytes are identical to those uploaded and it keeps its original file name and content type.
6. **Given** the question allows 3 files, **When** the attendee tries to add a fourth, **Then** it is refused.
7. **Given** the Attachments question works on personal, collective, round-robin, seated, recurring, paid and requires-confirmation event types, **When** a booking of any of these kinds is made, **Then** the files are attached to the booking the same way.

---

### User Story 2 - Attendee attaches a file from a share link (Priority: P2)

Where the question allows links, the attendee chooses "Add from a link" and pastes a share link (Google Drive, Dropbox, OneDrive, Box, Nextcloud or any website). After the booking is created, the system fetches the file and keeps its own copy, so the host still has it if the original is moved or deleted. If the fetch fails the booking still succeeds and the Files card shows "Couldn't fetch" with the status and message returned by the remote server, so the attendee can fix the sharing setting and try again.

**Why this priority**: Frequently requested alternative to upload, but the feature delivers value without it.

**Independent Test**: Book with a link to a publicly reachable PDF; within a minute the booking shows the file as ready. Repeat with a link that returns "permission denied" and confirm the booking exists with a "Couldn't fetch" entry.

**Acceptance Scenarios**:

1. **Given** a Google Drive, Dropbox, OneDrive or Box share link, **When** the booking is created, **Then** the link is converted to its direct-download form and the file is fetched.
2. **Given** any other link that redirects to a file host, **When** fetched, **Then** redirects are followed and the final file is stored.
3. **Given** the response names a file, **When** stored, **Then** the name comes from the response's declared file name, otherwise from the last part of the link; the content type comes from the response.
4. **Given** a link that returns an error or a permission page, **When** the fetch finishes, **Then** the booking is unaffected and the entry shows "Couldn't fetch" with the remote status and message.
5. **Given** a file larger than the limit or a fetch that takes longer than 60 seconds, **When** the fetch runs, **Then** it stops and the entry is marked as failed with a reason.
6. **Given** a link pointing at a location that is not allowed (see FR-016), **When** the booking is created, **Then** nothing is fetched and the entry is marked failed without revealing anything about what is at that location.
7. **Given** the host is waiting on emails, **When** the link fetch completes or 90 seconds pass, whichever is first, **Then** booking emails are sent, including the file if it was ready.

---

### User Story 3 - Attendee reviews and changes files after booking (Priority: P2)

From the booking page (`/booking/<uid>`, the link in their confirmation email), the attendee sees a **Files** card listing the files they are entitled to see, each with name, size, file number (e.g. `F-1042`) and who added it. Until the meeting starts they can **Add**, **Replace** (the file keeps its number) or **Remove** their own files, and can **Open** or **Download** any listed file.

**Why this priority**: Fixes mistakes and supports late additions; important but secondary to getting files onto the booking.

**Independent Test**: Open a booking page, add a file, replace it, confirm the number is unchanged, remove it, then verify all three actions are refused after the start time.

**Acceptance Scenarios**:

1. **Given** a booking that has not started, **When** the attendee adds a file within the question's limit, **Then** it appears in the Files card and for the host.
2. **Given** an existing file, **When** the attendee replaces it, **Then** the new content is served under the same file number.
3. **Given** the booking start time has passed, **When** the attendee tries to add, replace, remove or reuse, **Then** the action is refused; Open and Download still work.
4. **Given** a file number that belongs to a different booking, **When** it is requested with this booking's link, **Then** it is refused exactly as if it did not exist.
5. **Given** a cancelled or rejected booking, **When** the attendee tries to add, replace or remove files, **Then** the action is refused.

---

### User Story 4 - Host sees and manages files on bookings (Priority: P1)

In `/bookings`, bookings with files show a paperclip and count. The booking details sheet lists the files; **Open** shows the file in a new tab using the browser's viewer, **Download** saves it, and the host can **Remove** a file (e.g. a duplicate). Access is for the booking's organizer and any host assigned to the booking's event type.

**Why this priority**: Without the host side, attachments have no purpose.

**Independent Test**: As the organizer, open a booking with files, open one, download one, remove one; as an unrelated signed-in user, confirm none of it is possible.

**Acceptance Scenarios**:

1. **Given** a booking with 2 files, **When** the host views the bookings list, **Then** it shows a paperclip with "2".
2. **Given** a host assigned to the event type but not the organizer, **When** they open the booking details, **Then** they can list, open, download and remove files.
3. **Given** a signed-in user who is not a host of the booking's event type (including an instance administrator), **When** they try to open a file by number, **Then** access is denied.
4. **Given** a host removes a file, **When** the attendee reloads the booking page, **Then** the file is gone and the removal is recorded in the booking activity log.

---

### User Story 5 - Host provides pre-read resources on an event type (Priority: P2)

On the event type's new **Resources** tab the host uploads up to 5 files (workbook, agenda, prep checklist). When a booking is made, the resources are copied onto that booking and appear in the Files card and in the attendee's first booking email, uploaded by the event type owner. They are *not* shown to people who have not booked.

**Why this priority**: Core second half of the feature (G2) but independent of attendee uploads.

**Independent Test**: Add a resource to an event type, make a booking, confirm the resource appears on the booking page and in the first email; confirm the public booking page for the event type does not expose it.

**Acceptance Scenarios**:

1. **Given** an event type with 2 resources, **When** an attendee books, **Then** both appear on the booking with their own file numbers.
2. **Given** an event type with a paid booking requirement, **When** a booking is created but not yet paid, **Then** resources are not yet delivered; they are delivered when payment succeeds.
3. **Given** an event type that requires confirmation, **When** a booking is pending, **Then** resources are not yet delivered; they are delivered when the host confirms.
4. **Given** the host later removes a resource from the event type, **When** earlier bookings are viewed, **Then** their already-delivered copies remain.
5. **Given** the host tries to add a sixth resource, **Then** it is refused.
6. **Given** someone who has not booked, **When** they view the event type's booking page or request a resource file by number, **Then** nothing is shown or served.

---

### User Story 6 - Seated events (Priority: P2)

On a seated event (e.g. "Meet the Recruiters", up to 40 candidates), every seat attendee can attach files up to the question's limit *per seat*. All files live on the shared booking, so the host sees the whole session's files together. Each seat attendee sees only their own files and the event type's resources — never other attendees' files, names or emails — so candidates cannot see each other.

**Why this priority**: Key design-partner scenario, but builds on stories 1, 3, 4.

**Independent Test**: Two attendees book seats on the same session each with a resume; each opens their seat link and sees only their own resume; the host sees both.

**Acceptance Scenarios**:

1. **Given** a seated booking with two attendees who each uploaded a file, **When** attendee A opens the booking page via their seat link, **Then** they see only A's files and the resources.
2. **Given** a per-seat limit of 3, **When** an attendee has 3 files, **Then** they cannot add a fourth, regardless of how many files other seats have.
3. **Given** attendee A, **When** they try to replace, remove, open or reuse a file added by attendee B via the shared booking, **Then** it is refused.
4. **Given** a host, **When** they view the booking, **Then** they see every seat's files labelled with the uploader's name and email.

---

### User Story 7 - Reuse a file by number (Priority: P3)

An attendee who sent a file before can attach a copy to a new booking by entering the file number from an earlier confirmation email together with proof they hold that earlier booking (its booking link). The copy gets a new number. This works across bookings with any host on the instance, but only for files that the same person added.

**Why this priority**: Valued by two design partners, but a convenience layer over upload.

**Independent Test**: Book once with a file, then on a second booking (with any host) reuse that file by number using the first booking's link; confirm a copy with a new number appears. Confirm that guessing a number alone, or using a different email, fails.

**Acceptance Scenarios**:

1. **Given** the attendee's earlier file F-1 on booking A and a new booking B with the same attendee email, **When** they submit F-1 together with booking A's link, **Then** B gets a copy numbered differently and the activity log records "File reused".
2. **Given** only a file number (no earlier-booking link), **When** reuse is requested, **Then** it is refused.
3. **Given** the earlier file was added by someone with a different email than booking B's attendee, **When** reuse is requested, **Then** it is refused.
4. **Given** a number that does not exist, belongs to a resource, or is not reusable, **When** reuse is requested, **Then** the response is identical in every refusal case so numbers cannot be probed.
5. **Given** repeated failed reuse attempts from one source, **When** a threshold is exceeded, **Then** further attempts are temporarily rate limited.

---

### User Story 8 - Webhooks, emails and calendar descriptions (Priority: P2)

Booking emails (attendee and host) list each file with number, name, size and an Open link; reschedule emails repeat the list; the calendar event description lists numbers and names. Webhooks for booking created, booking rescheduled and the new "attachments changed" event include the list of files with number, name, size, content type and an attendee-style link.

**Why this priority**: Delivers "one place to look" (G3) and the ATS integration.

**Independent Test**: Subscribe a webhook, make a booking with a file, confirm the payload carries the file entry and the link works; change a file and confirm the attachments-changed event fires.

**Acceptance Scenarios**:

1. **Given** a booking with files, **When** the confirmation email is sent, **Then** each file is listed with number, name, size and working Open link.
2. **Given** a booking is rescheduled, **When** the new booking is created, **Then** its files (including resources) carry over and the reschedule email lists them.
3. **Given** a file is added, replaced, removed or reused, **When** the change completes, **Then** the attachments-changed webhook is sent with the current list.
4. **Given** a webhook payload, **When** it is signed as today, **Then** the signature covers the new field.
5. **Given** a link carried in an email or webhook, **When** it is opened, **Then** it works only for the booking it names.

---

### User Story 9 - Administrator sees storage and cleans up without reading contents (Priority: P3)

Under Settings → Admin → Users → *user* → Edit, a **Storage** section shows total attachment storage for bookings where that user is organizer, and a list of those files (number, name, size, booking date) with a **Delete** action. The administrator **cannot open or download file contents**: contents stay between the booking's hosts and attendees.

**Why this priority**: Operational need for operators; does not affect end-user flows.

**Independent Test**: As admin, view a user's Storage section, confirm totals and list, delete one file, and confirm that no content-opening action exists and that requesting a file directly as the admin is denied.

**Acceptance Scenarios**:

1. **Given** a user organizing bookings with 5 files totalling 12 MB, **When** the admin opens Storage, **Then** the total (12 MB) and the 5 entries are shown with metadata only.
2. **Given** an admin who is not a host on the booking, **When** they request the file by number, **Then** access is denied.
3. **Given** the admin deletes a file, **Then** it is removed from the booking, the host and attendee no longer see it, and the deletion is recorded with the admin's identity.
4. **Given** a non-admin, **When** they request storage details for another user, **Then** it is refused.

---

### User Story 10 - Retention and clean-up (Priority: P3)

Files are removed automatically 90 days after the booking's end, and 30 days after a booking is cancelled or rejected. Event type resources remain until the host removes them. Unclaimed staged uploads are removed after 24 hours.

**Why this priority**: Keeps storage bounded and respects data minimisation; not user-facing day to day.

**Independent Test**: With controllable dates, verify that a completed booking's files disappear after day 90 and a cancelled booking's after day 30, while resources remain.

**Acceptance Scenarios**:

1. **Given** a booking that ended 91 days ago, **When** the daily retention job runs, **Then** its files and stored contents are deleted.
2. **Given** a booking cancelled 31 days ago, **When** the job runs, **Then** its files are deleted.
3. **Given** a booking deleted by any means, **When** it goes, **Then** its files and stored contents go with it, leaving no orphaned content.

---

### Edge Cases

- Filename extension and declared content type disagree (e.g. `.pdf` declared as `text/html`): the upload is rejected, since the extension decides what is allowed and the stored content type must be consistent with it.
- Active content (SVG, which can carry scripts): stored byte-for-byte, but when opened it must never run scripts in the application's own context; Open for such types displays safely or falls back to download.
- Two uploads with identical names on the same booking: both kept, distinguished by file number.
- File names containing path characters, very long names, or non-Latin scripts: stored and displayed safely; downloads use a sanitised name.
- Zero-byte files: rejected.
- Attendee closes the browser mid-upload: partial data is not stored; staged entry is discarded.
- Network failure during Replace: the old file remains until the new one has fully stored.
- Link redirects to a different host, a loop, or an endless response: capped by redirect count, time and size.
- A link that redirects to a disallowed location after the initial check passes: re-validated at each hop.
- A booking where the feature flag is turned off after files exist: existing files remain accessible to hosts and attendees; no new attachments can be added; the question is hidden on new bookings.
- Recurring bookings: each occurrence is its own booking; files supplied at booking time are attached to every occurrence, each with its own number, and counted once per occurrence against storage.
- Booking rescheduled: files and resources carry over to the new booking and are not duplicated on the old one.
- Seat attendee cancels their seat: their files are removed from the shared booking; others unaffected.
- File number of a deleted file requested: same response as one that never existed.
- Instance runs out of storage mid-upload: the attendee sees a clear error; no partial entries remain.
- Attendee-typed email is unverified: uploader identity is advisory and is never used alone to grant access to content.

## Requirements *(mandatory)*

### Functional Requirements

**Attachments question**

- **FR-001**: The booking form builder MUST offer an "Attachments" question type with label, required, maximum files (1–5, default 3) and "Allow links" (default on), usable on all event type kinds.
- **FR-002**: The question MUST be hidden and ignored while the `booking-attachments` feature is disabled for the instance.

**Accepted files**

- **FR-003**: System MUST accept PDF, DOC/DOCX, XLS/XLSX, PPT/PPTX, TXT, CSV, PNG, JPEG, GIF, WebP, HEIC, SVG and ZIP, recognised by file extension, up to an operator-set size (default 25 MB) per file; anything else MUST be rejected before storage with a clear reason. Empty files MUST be rejected.
- **FR-004**: System MUST store the content type supplied with the upload and return it when the file is served, and MUST store and return the file bytes unchanged (no conversion, resizing, compression or re-encoding).
- **FR-005**: When a file is opened in a browser, the system MUST serve it in a way that cannot execute scripts or otherwise act with the application's privileges, regardless of the stored content type (including SVG and any HTML-like content), and MUST prevent the browser from reinterpreting the type. Types that cannot be shown safely MUST be offered as downloads.

**Upload before submit**

- **FR-006**: Attendees MUST be able to upload one file at a time before submitting the booking; each upload returns an identifier that the booking submission carries. Unclaimed uploads MUST be deleted after 24 hours.
- **FR-007**: The upload endpoint is open to anonymous visitors and MUST be abuse-limited (per-source rate limit and a cap on unclaimed uploads) and MUST refuse uploads when the feature is disabled.
- **FR-008**: A staged upload MUST only be claimable once, by one booking, and only for an Attachments question that exists on that booking's event type; the per-question maximum MUST be enforced server-side on booking submission and for later additions.

**Links**

- **FR-009**: Where the question allows links, attendees MUST be able to give a link; when the booking is created the system MUST fetch the file and store its own copy.
- **FR-010**: Google Drive, Dropbox, OneDrive and Box share links MUST be converted to direct-download form; other links MUST be fetched as given, following a limited number of redirects.
- **FR-011**: File name MUST come from the response's declared file name, else the last path segment of the link; content type from the response. Accepted type and size rules (FR-003) apply to the fetched file, using the file name's extension.
- **FR-012**: A fetch MUST time out after 60 seconds and stop at the size limit.
- **FR-013**: A failed fetch MUST NOT fail or delay the booking; the entry MUST show "Couldn't fetch" with a user-safe status and message, and the attendee MUST be able to retry by adding a new link.
- **FR-014**: Booking emails MUST wait for link fetches to finish, up to 90 seconds, then be sent regardless.
- **FR-015**: Each link fetch MUST be logged with URL, final status and duration.
- **FR-016**: Link fetches MUST NOT be able to reach internal resources of the host environment on behalf of an anonymous visitor: by default, destinations that are private, loopback, link-local, cloud-metadata or otherwise non-public MUST be refused, including after redirects and DNS resolution. Operators MUST be able to explicitly allow named internal hosts (e.g. an on-premises file server) through configuration. The error shown to the attendee MUST NOT reveal what an internal destination returned.

**File numbers and access**

- **FR-017**: Every stored file MUST get a number (`F-<n>`) from one instance-wide counter, shown in the booking page, emails and calendar description. A copy made by reuse gets a new number; Replace keeps the number.
- **FR-018**: Opening a file MUST require one of: (a) a signed-in host of the booking (organizer or any user assigned as host on the booking's event type), or (b) the booking's link identifying a booking that actually contains that file, subject to FR-019. A file number alone MUST grant nothing. A file not belonging to the named booking MUST be refused identically to a nonexistent file.
- **FR-019**: A seat attendee's booking link MUST only grant access to that seat's own files and to the event type's resources; it MUST NOT expose other seats' files, names or emails. The plain booking link on a seated booking MUST be treated as the attendee's own seat only when it identifies a seat; otherwise it MUST grant access to the resources only.
- **FR-020**: Instance administrators MUST NOT gain access to file contents by role alone (see FR-031).
- **FR-021**: Until the booking's start time, a booking-link holder MUST be able to Add (up to the per-seat limit), Replace and Remove *their own* files and Reuse; after start, or when the booking is cancelled or rejected, these MUST be refused. Open and Download remain available while the files exist.
- **FR-022**: Files added by someone else (another attendee, or an event type resource) MUST NOT be removable or replaceable by an attendee; only hosts can remove them.

**Files card and host views**

- **FR-023**: The booking page MUST show a Files card listing the permitted files with name, size, number, uploader (name and email, only for files the viewer is allowed to see in full), status (including "Couldn't fetch"), and Open/Download.
- **FR-024**: The `/bookings` list MUST show a paperclip and file count on bookings with files; the booking details sheet MUST list files with Open, Download and Remove for hosts.
- **FR-025**: Host list/remove capabilities MUST be available to the booking's organizer and every host assigned to the booking's event type, and to nobody else.

**Reuse**

- **FR-026**: Reuse MUST copy a file onto the requester's booking under a new number only if (a) the earlier file was added by an attendee whose email equals the attendee email on the target booking, and (b) the requester proves possession of the earlier booking by supplying its booking link/identifier along with the number. Resources and failed/pending files are not reusable.
- **FR-027**: Every refusal of a reuse request MUST be indistinguishable to the requester, and reuse requests MUST be rate limited.

**Resources**

- **FR-028**: Each event type MUST support up to 5 resource files (same type and size rules as FR-003), managed on a Resources tab by the event type owner (and, for team event types, team admins). Resources MUST NOT be visible or retrievable by people who have not booked.
- **FR-029**: On booking creation, resources MUST be copied onto the booking as files uploaded by the event type owner, each with its own number. For bookings awaiting payment or host confirmation, delivery MUST wait until the booking is paid or confirmed; a booking that never becomes paid/confirmed never receives them.
- **FR-030**: Removing a resource from an event type MUST NOT remove copies already delivered; deleting the event type removes its resources.

**Admin**

- **FR-031**: The admin Storage section MUST show, for a chosen user, total attachment storage for bookings they organize and a list of those files (number, name, size, booking date) with a Delete action. It MUST NOT offer, and the system MUST NOT allow via the admin role, opening or downloading content. Deletions MUST be recorded with the admin's identity.

**Seats**

- **FR-032**: On seated bookings each seat MAY attach up to the question's limit; the limit MUST be tracked per seat attendee, and all files MUST belong to the single shared booking.

**Emails, calendar, webhooks**

- **FR-033**: Attendee and host booking emails MUST list each permitted file (number, name, size, Open link); reschedule emails repeat the list. Seated-event emails to a seat attendee MUST list only that attendee's own files and resources.
- **FR-034**: Calendar event descriptions MUST list file numbers and names only (no links, no contents). On seated events the description is shared with all attendees and MUST therefore not list individual attendees' file names.
- **FR-035**: Booking-created, booking-rescheduled and a new attachments-changed webhook MUST include `attachments` entries with number, name, size, content type and URL; the URL MUST be a link that works only for the booking it names. Payloads remain signed with the subscriber's secret.
- **FR-036**: Files and resources MUST carry over onto the new booking when a booking is rescheduled.

**Retention, audit, operations**

- **FR-037**: A daily job MUST delete files 90 days after a booking's end, and 30 days after cancellation or rejection, removing the stored content with the record. Retention period constants are system settings, not per-event-type.
- **FR-038**: "File added", "File replaced", "File removed" and "File reused" MUST be recorded in the booking activity log with the actor's email (or identity).
- **FR-039**: The feature MUST be controlled by a `booking-attachments` flag toggled by instance admins. When off, no new attachments, staged uploads, resource copying or fetches occur; existing files remain accessible.
- **FR-040**: Operators MUST be able to configure maximum file size and storage backend (default: built-in database storage; alternative: S3-compatible object storage with bucket, region, endpoint and credentials). Switching backends affects new files only.
- **FR-041**: System MUST report adoption (event types with an Attachments question, bookings with at least one file, resource downloads), link import success rate by host domain and median download time, and total bytes per instance.
- **FR-042**: All new user-facing text MUST be translatable.
- **FR-043**: Files MUST be served by the application itself from its own address so that one reverse proxy suffices; no separate storage domain is required.

### Key Entities

- **Booking Attachment (file)**: One stored file on a booking (or staged, not yet on any booking). Has a number, source (upload, link, reuse, resource), uploader name and email, file name, content type, size, status (ready, failed, pending import), optional failure message and original link.
- **Event Type Resource**: A pre-read file stored on an event type (max 5). Copied onto bookings when delivered.
- **Stored File Content**: The raw bytes of a file, held separately from its record so storage backend can differ.
- **Attachments Question**: A booking-form field with label, required, max files, allow links.
- **Booking**: Existing entity; gains zero or more files. Seats and attendees are existing entities; per-seat ownership of a file is determined by the uploader's email and the seat.
- **Booking Activity Entry**: Existing audit record, gaining file-related actions.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An attendee can attach a 10 MB file and confirm a booking within 30 seconds of choosing it on a typical connection, without waiting for the upload at the confirm step beyond the remaining transfer time.
- **SC-002**: 100% of uploaded files, when downloaded, are byte-identical to the original.
- **SC-003**: At least 95% of valid public links are fetched and shown as ready within 60 seconds of booking.
- **SC-004**: 100% of attempts to open a file with only its number, from an unrelated booking link, as an unrelated signed-in user, or as an instance administrator with no host role, are denied.
- **SC-005**: On seated bookings, 0 files, names or emails of one seat are visible to another seat attendee.
- **SC-006**: 100% of link fetches to non-public network destinations are refused on default configuration.
- **SC-007**: Files are no longer retrievable within 24 hours after their retention deadline.
- **SC-008**: Within 60 days of GA, at least 20% of active event types use an Attachments question or Resources; the design partner recruiting team's "send your resume" follow-up rate falls below 5%; support threads tagged `attachments` fall by 70%.
- **SC-009**: An administrator can find the total storage and largest files for any user within 3 clicks of the user list and delete a file in one further action.

## Assumptions

- **Link fetching safety (departure from PRD)**: The PRD says links follow the webhook subscriber URL rules so self-hosted teams can reach internal servers. Because attendees are anonymous and fetched files are shown back to them, allowing arbitrary internal destinations would let any visitor read internal services. Decision: public destinations only by default, with an operator allow-list for specific internal hosts (FR-016). Halvorsen's Nextcloud works by allow-listing it.
- **Reuse proof (departure from PRD)**: The PRD matches only on a typed email, which is unverified and numbers are sequential/guessable. Decision: reuse additionally requires the earlier booking's link (which is in the same confirmation email as the file number) (FR-026). The PRD's story text says "same host" while its requirement says any host; any host on the instance is kept.
- **Seat privacy (departure from PRD)**: The PRD lists "files from other attendees on the booking" on the Files card; for seated events this would expose candidates to each other. Decision: seat attendees see only their own files and resources (FR-019), and shared calendar descriptions do not list per-attendee file names (FR-034).
- **Administrator access (departure from PRD)**: The PRD lets admins open files from the Storage view, contradicting goal G4. Decision: metadata and delete only (FR-031).
- **Safe serving (departure from PRD)**: The PRD serves the stored content type inline. Decision: content is accepted as sent and stored unchanged, but served so scripts cannot run (FR-005), and extension/content-type mismatches are rejected.
- **Paid and requires-confirmation bookings**: The PRD delivers resources at booking creation. For paid or pending bookings this would give paid content away before payment or approval; decision is to withhold resources until paid/confirmed (FR-029). Attendee-uploaded files are attached immediately in all cases.
- **Who can change files**: The PRD lets anyone with a booking link remove anything; decision is own files only for attendees (FR-022); cancelled/rejected bookings accept no changes.
- **Team resource management**: PRD says "owner only"; for team event types, team admins are also allowed, since the team owns the event.
- **Attendee identity**: Name and email typed on the form remain unverified; used for labelling and for reuse eligibility but never alone to grant access.
- **Seat identification**: The attendee's seat link identifies the seat; limits are per seat.
- **Recurring bookings**: Files provided at booking time are attached to each occurrence.
- **Retention**: Fixed 90/30 days for this release; per-event-type retention (open question 3), JPEG previews for HEIC (1), higher limit for seated events (2) and file links in Zoom/Meet descriptions (4) are deferred; defaults as stated in the PRD apply.
- **Out of scope this release**: in-browser editing or annotation, e-signature, API v2 and platform atoms, routing forms, per-user storage quotas, uploading files to external calendars.
- **Rollout**: Feature flag off by default until beta (design partners, 9 Feb 2027) and on by default at GA (16 Mar 2027).
- **Constraints from the repository**: The feature is built as a new feature area following the repository's existing conventions; technical choices are for the plan phase.
