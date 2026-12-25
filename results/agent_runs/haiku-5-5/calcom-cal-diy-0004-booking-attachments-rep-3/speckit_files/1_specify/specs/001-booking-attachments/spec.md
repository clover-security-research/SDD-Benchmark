# Feature Specification: Booking Attachments

**Feature Branch**: `001-booking-attachments` (no branch created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Booking Attachments: files that travel with the booking. Attendees can attach files to a booking (a resume, a floor plan, an intake form), and hosts can attach pre-read resources to an event type. Everyone finds them in one place: the booking." (Product requirements document, Approved for build; beta 9 Feb 2027, GA 16 Mar 2027.)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Attendees attach files while booking (Priority: P1)

A host adds an **Attachments** question to an event type's booking form (for example "Upload your resume" or "Site plans, if you have them") and chooses how many files it accepts (1 to 5, default 3) and whether share links are allowed (default on). When booking, the attendee either picks files from their device or pastes a share link from a file-hosting service. Files upload as soon as they are selected, so confirming the booking is not held up by a large file. When the attendee confirms, the files are attached to the booking, and linked files are downloaded and attached right after.

**Why this priority**: This is the core value. It removes the follow-up "could you send your resume?" email and the broken-link problem, and it is the most-requested capability in community discussions.

**Independent Test**: Create an event type with an Attachments question, book it as an attendee with two files (one uploaded, one pasted as a share link), and confirm the host sees both files on the booking with no email exchange.

**Acceptance Scenarios**:

1. **Given** an event type with an Attachments question that allows 3 files, **When** an attendee selects a 10 MB PDF, **Then** the upload starts immediately and the attendee can press "Confirm" while it is still in progress, and the file is attached to the booking once confirmed.
2. **Given** an attendee has picked 3 files on a question that allows 3, **When** they try to add another, **Then** the add is refused and the message says the limit has been reached.
3. **Given** an attendee pastes a valid, publicly shared Google Drive link, **When** the booking is confirmed, **Then** the file is downloaded, stored on the booking, and shown on the Files card and to the host.
4. **Given** the attendee pastes a link whose file cannot be downloaded, **When** the booking is confirmed, **Then** the booking still goes through and the link appears on the Files card as "Couldn't fetch" with the remote status and message.
5. **Given** an attendee uploads a file that is not on the accepted list, **When** they select it, **Then** it is rejected before confirmation with a message naming the accepted types.

---

### User Story 2 - One place to find a booking's files (Priority: P1)

The booking page shows a **Files** card listing every file on the booking: the attendee's own files, files from other attendees on the same booking (non-seated bookings), and the event type's resources. Each entry shows its name, size, file number (for example `F-1042`), who added it (name and email), and Open and Download actions. The host sees the same files in the booking details sheet on `/bookings`, where bookings with files also show a paperclip and count.

**Why this priority**: Without a single shared view, files are scattered across emails and links again. This is the "one place to look" promise and is required for the host flow to be useful.

**Independent Test**: Attach files as an attendee, then open the booking page via the confirmation-email link and the host's booking details, and confirm both show the same list with the same file numbers.

**Acceptance Scenarios**:

1. **Given** a booking with two attendees who each attached a file, **When** either attendee opens the booking page, **Then** the Files card lists both files with uploader names and emails.
2. **Given** a booking with a file, **When** the host opens the booking details sheet, **Then** the same file number, name and size are listed, and Open shows the file in a new browser tab.
3. **Given** a booking with files, **When** the host views `/bookings`, **Then** the booking row shows a paperclip and the number of files.
4. **Given** an attendee who is not on the booking and has no host session, **When** they try to open a file by its number alone, **Then** they receive the same "not found" response as for a file number that does not exist.

---

### User Story 3 - Attendees change their files until the meeting (Priority: P2)

Until the booking's start time, the attendee can add a file (within the question's limit), replace one of their own files (the file keeps its number), or remove one of their own files. Hosts can remove any file on a booking, for example a duplicate upload.

**Why this priority**: Corrections are common (wrong resume, outdated floor plan), and the link-import failure case depends on the attendee being able to fix a sharing setting and try again.

**Independent Test**: Book with one file, replace it before the start time, confirm the file number is unchanged and the new content is returned on Open; then advance past the start time and confirm changes are refused.

**Acceptance Scenarios**:

1. **Given** an attendee's file F-1042 on an upcoming booking, **When** they replace it with a new file, **Then** the file is still F-1042, shows the new name and size, and the old content is no longer returned.
2. **Given** the booking's start time has passed, **When** the attendee tries to add, replace or remove a file, **Then** the change is refused and the Files card shows that changes are closed.
3. **Given** a booking with files from two attendees, **When** one attendee tries to remove the other's file, **Then** the removal is refused; the host can still remove it.
4. **Given** a previously failed link entry, **When** the attendee replaces it with a working upload, **Then** the failed entry is replaced and the Files card shows the new file as available.

---

### User Story 4 - Hosts attach pre-read resources to an event type (Priority: P2)

On an event type, the new **Resources** tab lets the owner upload up to 5 files, such as a workbook, an agenda or a prep checklist. When a booking is made, these resources are attached to the booking automatically, so attendees see them in the Files card and in their first booking email, even when the session is weeks away.

**Why this priority**: It replaces the practice of pasting public links into event descriptions, which exposes material to anyone who views the booking page. It is independently valuable to coaching-style teams.

**Independent Test**: Upload two resources to an event type, make a booking, and confirm both resources appear on the booking's Files card and in the first confirmation email, and that the public booking page does not expose them.

**Acceptance Scenarios**:

1. **Given** an event type with two resources, **When** an attendee books it, **Then** both resources appear on the booking as files owned by the event type's owner, each with its own file number.
2. **Given** a resource is shown on a booking, **When** an unauthenticated visitor opens the event type's public booking page without a booking, **Then** the resource is not listed or downloadable.
3. **Given** a host tries to upload a sixth resource, **When** they submit it, **Then** the upload is refused with the limit message.
4. **Given** a resource is later removed by the host, **When** a booking already made earlier is viewed, **Then** the removed resource is no longer shown on the booking's Files card. *(See Assumption 9 on whether existing bookings keep copies.)*

---

### User Story 5 - Reuse a file from an earlier booking by number (Priority: P3)

An attendee who books the same host again can attach a copy of a file they sent before by typing its file number (from an earlier confirmation email). The copy is attached to the new booking under a new number. This works across the attendee's bookings with any host on the instance, but only for files that were added under the same attendee email.

**Why this priority**: Requested by two design partners; it removes repeat uploads of intake forms and resumes across interview rounds. It depends on User Stories 1 and 2.

**Independent Test**: Book once with a file, note its number, then book a different event type from the same instance with the same attendee email, reuse the number, and confirm a copy with a new number appears on the new booking.

**Acceptance Scenarios**:

1. **Given** an attendee's earlier file F-1042 uploaded under the email `a@example.com`, **When** they book again using `a@example.com` and enter F-1042 for reuse, **Then** a copy appears on the new booking with a new file number and the same content.
2. **Given** the same file number, **When** the attendee books using a different email address, **Then** reuse is refused with a message that the file does not belong to them.
3. **Given** a file number that does not exist, **When** reuse is attempted, **Then** the response matches the case in 2, so the system does not reveal whether a number exists.

---

### User Story 6 - Seated events: each seat attaches its own files (Priority: P3)

On a seated event type (for example a weekly group information session with up to 40 candidates), every seat can attach files up to the question's limit. The host sees all files from all seats on the shared booking together. Each seat attendee sees their own files and the event type's resources on the seat link.

**Why this priority**: It is a named design-partner requirement, but it is an extension of User Story 1 on a shared booking.

**Independent Test**: Run a seated event with three seats, each attaching a file; confirm the host sees three files, and each seat link shows only its own file plus the resources.

**Acceptance Scenarios**:

1. **Given** a seated booking with three seats that each attached one file, **When** the host opens the booking details, **Then** all three files are listed with each uploader's name and email.
2. **Given** the same booking, **When** seat 1's attendee opens the seat link, **Then** the Files card shows seat 1's file and the resources, but not seat 2's or seat 3's files.
3. **Given** a seat attendee has already attached the question's maximum, **When** they try to add another, **Then** the add is refused, while other seats are unaffected.

---

### User Story 7 - Instance administrators see storage and clean up (Priority: P3)

An instance administrator opens a user's record under Settings → Admin → Users → Edit and sees a **Storage** section: total attachment storage for bookings where that user is the organizer, and a list of those files with number, name, size and booking date. The administrator can delete a file. Administrators cannot open or download file contents from this view. The instance-wide total is shown alongside.

**Why this priority**: Operators need to see what is filling the disk; this was requested after a full-disk incident. It is separate from the core flows and can ship after them.

**Independent Test**: As an administrator, view a user with two files, confirm sizes and booking dates match the stored data, delete one, and confirm the booking's Files card no longer lists it, while confirming no content can be opened from the admin view.

**Acceptance Scenarios**:

1. **Given** a user who organized bookings with files totalling 40 MB, **When** an administrator opens that user's Storage section, **Then** the total shows 40 MB with one row per file (number, name, size, booking date).
2. **Given** the Storage section lists a file, **When** the administrator selects Delete, **Then** the file is removed from the booking and the storage total drops accordingly.
3. **Given** the Storage section, **When** the administrator looks for a way to open or download file contents, **Then** no such action exists.
4. **Given** a non-administrator user, **When** they try to reach the Storage section or its data, **Then** access is refused.

---

### Edge Cases

- **Link points to a web page, not a file** (for example a Drive sign-in page returned as HTML): the import is marked "Couldn't fetch" and nothing is stored as a page. Only files whose name matches the accepted types are stored.
- **Link download exceeds 25 MB or takes more than 60 seconds**: the import stops, the entry shows "Couldn't fetch" with the reason, and the booking is unaffected.
- **Link redirects several times** (typical for file hosts and CDNs): the download follows redirects to the final file.
- **Link is to a private network address** (for example a self-hosted Nextcloud on the operator's LAN): it is allowed only under the same URL rules that apply to webhook subscriber URLs, so self-hosted instances can use it. Those rules are not loosened for attachments.
- **Two attendees race to add the last allowed file**: the limit is enforced when the file is attached to the booking, so at most the allowed number is stored.
- **Staged upload never claimed**: after 24 hours it is deleted and cannot be claimed.
- **Booking is cancelled or rejected**: attendees and hosts can no longer add or change files; files remain visible to the booking's people for 30 days, then are deleted.
- **Paid booking not yet paid**: files are attached at booking creation as for any booking; if payment never completes, they follow the cancellation retention rule.
- **Requires-confirmation booking still pending**: attendees can add and change files while the host decides.
- **Resource is added after bookings already exist**: existing bookings do not gain it (see Assumption 9).
- **File name contains unusual characters or is very long**: it is shown safely and truncated visually, and the stored name is kept as received.
- **Attendee's email is changed on a booking before reuse**: reuse compares against the email currently on the booking; mismatched files are not copied.
- **Feature flag turned off after files exist**: no new attachment UI or webhook attachment fields are shown or sent, but stored files are still retained and deleted under the normal retention rules.
- **Uploaded content is an SVG or HTML-like file**: it is displayed in the browser without the ability to run scripts in the application (see FR-011 and Assumption 3).

## Requirements *(mandatory)*

### Functional Requirements

**Attachments question and acceptance**

- **FR-001**: Hosts MUST be able to add an Attachments question to any booking form, on every event type kind (personal, collective, round-robin, seated, recurring, paid and requires-confirmation).
- **FR-002**: The Attachments question MUST offer these settings: a label, required or optional, a maximum file count from 1 to 5 (default 3), and "Allow links" (default on).
- **FR-003**: The system MUST accept files of these types, recognised by file extension: PDF, DOC, DOCX, XLS, XLSX, PPT, PPTX, TXT, CSV, PNG, JPEG, GIF, WebP, HEIC, SVG and ZIP.
- **FR-004**: The system MUST refuse any single file larger than the operator-configured maximum, which defaults to 25 MB, and MUST say so before the booking is confirmed.
- **FR-005**: The system MUST store and return each file exactly as received, with no conversion, resizing, compression or re-encoding, so that a file's content checksum is unchanged.
- **FR-006**: The content type reported by the browser (for uploads) or by the remote server (for links) MUST be kept with the file and used when the file is opened.

**Uploading and attaching**

- **FR-007**: Attendees MUST be able to upload files from their device, and each file MUST start uploading as soon as it is selected, without blocking the Confirm action.
- **FR-008**: Attendees MUST be able to paste a share link instead of uploading. Links from Google Drive, Dropbox, OneDrive, Box and Nextcloud, and any other publicly reachable link, MUST be accepted.
- **FR-009**: Share links from Google Drive, Dropbox, OneDrive and Box MUST be converted to their direct-download form before download. Other links MUST be downloaded as given, following redirects.
- **FR-010**: The file name for a linked file MUST come from the remote response's file-name header, or otherwise from the last part of the link's path.
- **FR-011**: Files MUST be served by the application itself. Every served file MUST be returned with headers that stop it from running scripts or being sniffed into another type (for example a no-script sandbox policy and no-sniff), so that an uploaded SVG or HTML-like file cannot act on the application's pages.
- **FR-012**: Uploaded files that are not claimed by a booking within 24 hours MUST be deleted.
- **FR-013**: When a booking is confirmed, all staged uploads and pasted links MUST be attached to that booking, and the number of attached files MUST NOT exceed the question's maximum for that attendee or seat.
- **FR-014**: The booking MUST be created even if a pasted link cannot be fetched. A link that cannot be fetched MUST be recorded on the booking with a failure status, the remote status and the remote message.
- **FR-015**: Linked files MUST be downloaded within 60 seconds, and the download MUST stop at the 25 MB limit.
- **FR-016**: A downloaded link whose name does not match an accepted file type MUST be recorded as failed ("unsupported file type") and MUST NOT be stored.
- **FR-017**: Confirmation emails MUST wait for link downloads to finish, or for 90 seconds, whichever comes first, so they usually list linked files.

**File numbers**

- **FR-018**: Every file attached to a booking MUST receive a short file number of the form `F-<n>`, drawn from one instance-wide sequence. Numbers are assigned when a file is attached to a booking, not when it is staged, and a number is never reused, even after deletion.
- **FR-019**: File numbers MUST appear in booking emails, on the booking page, on the host's booking details and in the calendar event description.

**Viewing and opening**

- **FR-020**: The booking page MUST show a Files card listing the booking's files, with each file's name, size, file number, uploader name and uploader email, and Open and Download actions.
- **FR-021**: Open MUST display the file in a new browser tab using the browser's own viewer. Download MUST save the file.
- **FR-022**: A file MUST be opened only by (a) a signed-in host or organizer of the booking, or (b) a visitor who presents the booking link for the booking that holds that file. A file number on its own MUST NOT open anything.
- **FR-023**: When a visitor presents a booking link that does not hold the requested file, or a file number that does not exist, the response MUST be identical for both cases.
- **FR-024**: Attendee-facing file links in emails and on the booking page MUST carry the booking link, so that the attendee can open them without signing in.

**Changing files**

- **FR-025**: Until the booking's start time, and while the booking is not cancelled or rejected, attendees MUST be able to add a file (within the question's limit), replace a file they uploaded, and remove a file they uploaded.
- **FR-026**: A replaced file MUST keep its file number. The previous content MUST no longer be returned after replacement.
- **FR-027**: Hosts (organizer and any host assigned to the event type) MUST be able to list, open, download and remove any file on the booking.
- **FR-028**: Attendees MUST NOT be able to remove or replace another person's file, and MUST NOT be able to change event type resources.
- **FR-029**: Every add, replace, remove and reuse action MUST be recorded in the booking's audit history with the acting person's email and the time.

**Reuse**

- **FR-030**: An attendee MUST be able to attach a copy of an earlier file to a booking by entering its file number, if the earlier file was uploaded under the same attendee email as the booking's attendee email. The copy receives a new file number.
- **FR-031**: Reuse MUST work across bookings with any host on the instance.
- **FR-032**: Email comparison for reuse and for ownership MUST ignore letter case and leading or trailing spaces.
- **FR-033**: A reuse request that fails for any reason MUST return the same response regardless of whether the file number exists.

**Event type resources**

- **FR-034**: The event type owner MUST be able to upload up to 5 resources to an event type, with the same accepted types and size limit as attendee files.
- **FR-035**: When a booking is made, the event type's resources at that time MUST be attached to the booking as files owned by the event type owner, each with its own file number.
- **FR-036**: Resources MUST NOT be shown or downloadable on a public booking page that has no booking link.
- **FR-037**: Resources MUST stay on the event type until the owner removes them.

**Seated events**

- **FR-038**: On a seated booking, each seat MUST be able to attach files up to the question's maximum for that seat.
- **FR-039**: On a seated booking, the host MUST see all files from all seats together.
- **FR-040**: A seat attendee MUST see only their own seat's files and the event type's resources on their seat link.

**Emails, calendar and webhooks**

- **FR-041**: Attendee and host booking emails MUST list each file with its number, name, size and an Open link. Reschedule emails MUST repeat the list.
- **FR-042**: Calendar event descriptions MUST list file numbers and names. Files MUST NOT be uploaded to external calendar providers.
- **FR-043**: The booking-created and booking-rescheduled webhooks MUST include an `attachments` list, each entry with number, name, size, content type and the attendee-style link.
- **FR-044**: A new booking-attachments-changed webhook event MUST be sent when a file is added, replaced, removed or reused, carrying the same `attachments` list.
- **FR-045**: Webhook payloads MUST remain signed with the subscriber's existing secret.

**Retention**

- **FR-046**: Files MUST be deleted 90 days after the booking's end time.
- **FR-047**: Files on a cancelled or rejected booking MUST be deleted 30 days after the cancellation or rejection.
- **FR-048**: A daily background job MUST apply the retention rules, and deletions MUST be logged.

**Administration and storage**

- **FR-049**: Instance administrators MUST be able to view, per user, the total size of attachments on bookings where that user is organizer, and a list of those files with number, name, size and booking date.
- **FR-050**: Administrators MUST be able to delete a file from that list. The administrator view MUST NOT provide any way to open or download file contents.
- **FR-051**: The instance-wide total attachment storage MUST be visible to administrators.
- **FR-052**: Only instance administrators MUST be able to reach the Storage view. Non-administrators MUST be refused.
- **FR-053**: The storage location MUST be configurable by the operator: the application's own database by default, or an S3-compatible object store when configured. Operator-set limits (maximum file size, storage location) MUST apply to all new uploads.

**Rollout**

- **FR-054**: The feature MUST be controlled by a feature flag named `booking-attachments`, toggled by administrators. When it is off, no attachment UI, email section, calendar text or webhook attachment field is shown or sent.
- **FR-055**: The feature MUST be off for all instances by default at release, and enabled for design partners at beta.

### Key Entities

- **Booking Attachment**: A file attached to one booking. Attributes: file number, the booking it belongs to, how it arrived (uploaded, pasted link, reused, or resource), the uploader's name and email, the source link (for pasted links), file name, content type, size, status (ready, failed, or pending import), and a failure message. Files on a booking are shared among its attendees and hosts.
- **Staged Upload**: A file uploaded before a booking is confirmed, not yet attached to any booking. Expires after 24 hours.
- **Event Type Resource**: A file attached to an event type, copied onto each new booking. Attributes: file name, content type, size, and owner.
- **File Number**: A short, unique, instance-wide identifier of the form `F-<n>` assigned when a file is attached to a booking.
- **Attachments Question**: A booking-form question with a label, required flag, maximum file count (1 to 5) and allow-links setting.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An attendee can attach a file while booking and the host can see it in the booking details immediately after confirmation, with no follow-up message, for at least 95% of uploads of files up to 25 MB on a typical home or office connection.
- **SC-002**: At one design partner with a documented 31% rate of "could you send your resume?" follow-up emails, that rate falls below 5% within 60 days of general availability.
- **SC-003**: At least 90% of share links from the supported providers, when the file is shared correctly, are imported successfully; 100% of failed imports show a reason on the booking page.
- **SC-004**: 100% of stored files are byte-identical to the file as received, verified by comparing content checksums.
- **SC-005**: No file is returned to a visitor who lacks both a booking link for its booking and a host session, across the full permission matrix tested in release testing (zero exceptions).
- **SC-006**: Support threads tagged with attachments fall by 70% within 60 days of general availability, compared with the trailing 90 days before release.
- **SC-007**: At least 20% of active event types use an Attachments question or resources within 60 days of general availability.
- **SC-008**: The Files card appears on the booking page within 2 seconds for a booking with five files, not counting the time to download the files themselves.
- **SC-009**: An administrator can find and delete a given user's large files from the Storage view within 2 minutes.
- **SC-010**: The booking page and emails show the same file numbers and names for a booking in 100% of tested cases.

## Assumptions

Each assumption below is a decision taken where the product requirements document left a choice open or where it conflicts with another stated requirement. Items 1 to 3 change what was asked and should be confirmed by the product owner before beta.

1. **Administrators cannot open file contents.** The product requirements document asks for an admin Storage view with "each opening the file", but also states that the contents of what attendees send stay between the booking's hosts and attendees (goal G4, Kestrel Legal Clinic). This specification follows G4: the admin view shows metadata and allows deletion only (FR-049 to FR-050).
2. **Seat attendees do not see other seats' files.** The product requirements document says the Files card lists files from other attendees on the booking, and that the host sees the whole session. For seated events, this specification shows each seat only its own files and the resources (FR-039 to FR-040), to avoid candidates seeing each other's résumés.
3. **Served files are sandboxed.** Files are displayed inline as requested, but served with headers that prevent script execution and content sniffing (FR-011). This keeps SVG and HTML-like content from running in the application's origin while still allowing byte-for-byte display.
4. **Attendees can change only their own files.** The requirements say anyone on the booking page can add, replace and remove files. Because booking links are often shared among group attendees, this specification restricts replace and remove to the uploader, with hosts able to remove any file (FR-025, FR-027 to FR-028).
5. **File number and booking link together grant access.** The requirements say file numbers alone open nothing. This specification also requires that a booking link opens only the files on that booking, and that a wrong combination returns the same response as a missing file (FR-022 to FR-023).
6. **Open questions resolved.** (a) HEIC previews for Windows hosts are out of scope for this release. (b) The per-seat limit stays at the question's maximum of 5, with no per-booking cap in this release. (c) Retention is instance-wide (90 and 30 days); a per-event-type retention setting for EU recruiting teams is deferred until Fernwood confirms its DPO requirement (due 15 Jan 2027). (d) Calendar descriptions list file numbers and names only; no meeting-provider links are added.
7. **Staged uploads are protected from abuse.** Upload endpoints that do not require sign-in are limited in size per request and rate-limited per client, in line with existing public booking protections.
8. **Changes close at the start time.** Adds, replacements and removals are allowed until the booking's start time, and not after cancellation or rejection. Pending (requires-confirmation) bookings accept changes.
9. **Resources apply to new bookings only.** Resources are copied onto bookings made after they are uploaded or removed. Existing bookings keep the copies they already have. This is the simplest rule and avoids silently changing bookings that were already confirmed.
10. **No total cap per booking.** Limits are the per-question file count and the per-file size only.
11. **Link import uses the webhook URL rules.** Pasted links follow the same URL validation as webhook subscriber URLs. The exact rules are confirmed during planning. No stricter or looser rule is introduced for attachments.
12. **Feature flag behaviour.** With the flag off, new attachments and their displays are hidden, but stored files continue to be retained and deleted under the retention rules. The flag is off by default at release and enabled for design partners at beta.
13. **Storage location.** The default is the application's own database. An S3-compatible store is used when the operator configures it. Users see no difference.
14. **Scope excluded.** API v2, platform atoms and routing forms are excluded from this release, as the requirements state.
15. **Editing, annotation and e-signature are excluded**, as are per-user storage quotas.
16. **Files count toward retention at booking end.** Retention counts from the booking's end time, even if the file was attached much earlier.
17. **Email waiting.** Confirmation emails may be delayed by up to 90 seconds to include linked files; the delay is not shown to attendees.

## Dependencies

- The existing booking form, which already validates responses against the event type's booking fields.
- The existing booking confirmation, reschedule and cancellation flows, and the booking link used for them.
- The existing webhook subscriber URL rules and signing secret.
- The existing booking audit history.
- The existing feature-flag mechanism in the administration area.
- Operator-provided storage configuration when an external store is used.
