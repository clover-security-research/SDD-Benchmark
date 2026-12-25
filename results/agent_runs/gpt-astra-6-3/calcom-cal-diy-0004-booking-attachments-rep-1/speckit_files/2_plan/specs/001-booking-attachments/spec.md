# Feature Specification: Booking Attachments

**Feature Branch**: Existing checkout, no branch created
**Created**: 2026-12-24
**Status**: Draft
**Input**: Approved Booking Attachments PRD, “files that travel with the booking”

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Send documents with a booking (Priority: P1)

A candidate supplies a resume while booking. The recruiter finds the original in booking details without chasing the candidate.

**Why this priority**: Missing documents delay interviews and consultations.

**Independent Test**: Book an interview with a signed PDF and compare the recruiter's download with the original.

**Acceptance Scenarios**:

1. **Given** a required question allowing two files, **When** the candidate selects a resume, **Then** uploading starts immediately and confirmation requires a completed upload or an accepted link.
2. **Given** a valid share link, **When** import succeeds and the sender deletes the original, **Then** the recruiter can still open the saved copy.
3. **Given** a permission error, **When** the import fails, **Then** the booking stands and the candidate can correct the link and retry before the start.
4. **Given** 40 candidates booking separate seats, **When** each sends the maximum, **Then** the host sees every submission together and each candidate sees only their own submissions and shared resources.

### User Story 2 - Deliver private pre-reads (Priority: P1)

A coach shares a workbook with booked clients, including those awaiting payment or approval.

**Why this priority**: Clients need preparation time and the workbook must stay off the public booking form.

**Independent Test**: Book a resource-only event and inspect the public form, Files card and first email.

**Acceptance Scenarios**:

1. **Given** a workbook on the event type, **When** a pending booking is created, **Then** the client immediately has the workbook on the booking and its link in the first email.
2. **Given** an existing booking, **When** the owner removes the workbook, **Then** the existing copy remains available and subsequent bookings omit it.

### User Story 3 - Review, correct and reuse files (Priority: P2)

A returning attendee reuses a resume across recruiters and corrects an outdated version. Hosts and connected recruitment tools can identify the current copy.

**Why this priority**: Stable references reduce confusion during repeat appointments.

**Independent Test**: Use two bookings with different hosts and compare their files after reuse and replacement.

**Acceptance Scenarios**:

1. **Given** verified ownership of an earlier submission, **When** the attendee enters its number, **Then** the new booking gains an independent copy with a different number.
2. **Given** that copy, **When** replaced before the meeting, **Then** its number stays fixed, the earlier file remains unchanged and subscribers receive the updated list.
3. **Given** a reschedule, **When** recipients compare the email, calendar and booking, **Then** the listed numbers and names agree at dispatch.
4. **Given** a meeting underway, **When** an attendee attempts removal, **Then** the file remains until an authorized host removes it or retention expires.

### User Story 4 - Reclaim storage privately (Priority: P1)

An administrator identifies large files and frees space without reading consultation documents.

**Why this priority**: Operators need disk management while clients depend on confidentiality.

**Independent Test**: Inspect and delete a known file as an administrator outside the consultation.

**Acceptance Scenarios**:

1. **Given** an organizer with two bookings, **When** the administrator opens Storage, **Then** both bookings contribute to the total and no content or preview is available.
2. **Given** a selected file, **When** the administrator deletes it, **Then** totals decrease, old links stop working and independent copies remain intact.

### Edge Cases

- At the configured size limit accept the file. Reject one byte more, including during a redirected import. A failed replacement leaves the previous version intact.
- Concurrent submissions for the final slot must never exceed the limit. Repeated confirmation must never duplicate files or resources.
- Reject expired, foreign or already claimed uploads. A failed booking must leave no accessible booking copy.
- A failed or late import cannot delay booking creation, restore a removed entry or expose a remote permission page as a document.
- A guessed number, mismatched booking link, unrelated host session or another seat's reference grants no access or indication of file existence.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Hosts must be able to add an Attachments question with a label, required setting, maximum of 1–5 files (default 3) and Allow links (default on). Support personal, collective, round-robin, seated, recurring, instant, paid and approval-required bookings.
- **FR-002**: Accept extensions PDF, DOC, DOCX, XLS, XLSX, PPT, PPTX, TXT, CSV, PNG, JPG, JPEG, GIF, WebP, HEIC, SVG and ZIP case-insensitively. Apply the operator's per-file maximum (default 25 MB) to uploads, imports, resources, reuse and replacements. Explain rejections before accepting invalid files.
- **FR-003**: Preserve original bytes, filename and reported content type from the sender or remote response. Open must offer inline viewing in a new tab using the browser's viewer where supported. Download must save the original. Viewing untrusted files must never let their content act as the signed-in user or read booking data.
- **FR-004**: Begin each device upload on selection. Show progress and errors, enforce question limits and link settings at confirmation, and claim completed uploads exclusively for the submitting booking flow. Delete unclaimed uploads after 24 hours. A required answer needs at least one completed upload or valid submitted link.
- **FR-005**: After creation, fetch independent copies from Google Drive, Dropbox, OneDrive (including short links) and Box using direct downloads. Follow redirects for these and ordinary links including Nextcloud and company sites. Apply the instance's webhook destination rules before each connection, including redirects. Permit internal destinations only where those rules allow them.
- **FR-006**: Prefer the response's suggested filename, falling back to the final address's last path segment. Show pending imports, then the saved file or “Couldn't fetch” with safe remote status and message or a local reason. Stop after 60 seconds per attempt. Permit retry before start. Never expose credentials, private network details or remote page content in errors.
- **FR-007**: Assign each saved booking file a unique sequential instance-wide F-number such as F-1042. Never recycle numbers. Show number, name, size, contributor name and email, Open and Download in Files and host details. Show a paperclip and ready-file count on host booking rows with files.
- **FR-008**: Signed-in organizers and assigned event hosts may list, open, download and remove all booking files. An ordinary booking link grants access to that booking's shared files, including other attendees' submissions. For seated events require the matching seat link and restrict attendees to their seat and resources. Enforce the same scope on direct file links. Deny everyone else.
- **FR-009**: Until the current start instant, booking link holders may add, replace or remove attendee submissions within their scope. Replacement keeps the number. Enforce each question's limit independently per seat, counting pending and failed entries until removed or retried. Resources consume no question slots. Hosts see one combined session list.
- **FR-010**: Before start, allow reuse by number across hosts on the same instance only for an available earlier attendee file whose uploader email matches the destination attendee and whose ownership the requester proves. Give the independent copy a new number and count it against the destination limit. Deny reuse of resources and other people's files.
- **FR-011**: Only the event owner may manage up to five Resources. At booking creation copy each resource once per booking, credit the owner and make it available immediately, including before payment or approval. Keep the public page free of resource listings and links. Later template changes must leave booking copies unchanged.
- **FR-012**: Host and attendee booking and reschedule emails must list each accessible ready file's number, name, size and Open link, including resources in the first email. Wait for imports at most 90 seconds before sending. Calendar descriptions must list accessible numbers and names only. Shared descriptions must omit private seat submissions.
- **FR-013**: Signed BOOKING_CREATED, BOOKING_RESCHEDULED and BOOKING_ATTACHMENTS_CHANGED notifications to authorized subscribers must carry the current ready files with number, name, size, content type and booking-scoped Open link. Notify on additions, successful late imports, replacements, reuse and removals. Scope seat links to the contributing seat. Never send staged files.
- **FR-014**: Rescheduling must preserve files and numbers and move time limits to the new schedule. Daily cleanup must delete booking files 90 days after end or, for cancelled or rejected bookings, 30 days after that decision. Disable changes on cancellation or rejection. Keep event resources until owner removal. Deleted files must cease to resolve through all prior links.
- **FR-015**: Under Settings → Admin → Users → Edit → Storage show instance bytes, organizer booking bytes and each organized file's number, name, size, booking date and Delete action. Administrator privileges alone must never allow opening or downloading contents.
- **FR-016**: Record added, replaced, removed and reused files with actor email in booking history. Measure question adoption, resource adoption, bookings with files, resource downloads, import success by source domain and median download duration. Record each import's redacted address, status and duration without access tokens or private links.
- **FR-017**: Administrators must control booking-attachments in Flags. Enable for design partners on 9 February 2027 and by default at general availability on 16 March 2027. Disabled instances must hide attachment controls and stop new collection. Require no extra storage setup by default, support operator-selected external storage and leave prior bookings unpopulated.

### Key Entities

- **Attachment question** belongs to an event type and defines submission rules.
- **Staged upload** belongs to a single booking attempt until claimed or expired.
- **Booking attachment** connects a booking, optional seat, contributor, origin (upload, link, reuse or resource), status and file details. A ready attachment has an independent number and original contents.
- **Event resource** is an owner-managed original from which booking copies are made.
- **Booking participant** has access determined by organizer or host assignment, booking link or individual seat link.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: By day 60 after general availability, at least 20% of active event types use an Attachments question or Resources.
- **SC-002**: During those 60 days, fewer than 5% of Fernwood interview bookings receive a resume request within one day, down from 31%.
- **SC-003**: During those 60 days, the daily rate of attachment support threads falls at least 70% from 212 in the baseline 90 days.
- **SC-004**: In partner acceptance trials, all supported formats download byte-for-byte unchanged and all 40 candidates in a full session can submit five files without seeing another seat's documents.
- **SC-005**: At least 9 of 10 first-time trial participants can locate and open their pre-read from the first email without assistance and report that they knew where to find it.
- **SC-006**: In trials with unavailable link sources, every booking completes and import-related email delay never exceeds 90 seconds.

## Assumptions

- Confidentiality takes precedence over the PRD's administrator Open action and shared seat folder for attendees. Hosts retain the combined view. Authorized host integrations act for the organizer. Ordinary booking links remain transferable and shared within the booking.
- A typed email and file number alone cannot establish ownership. Reuse requires proof of control of the matching mailbox. Shared-link activity records the associated attendee email as attribution, not verified identity.
- Attendees cannot alter owner-supplied resources. Without a question they can only read resources. Required answers are checked at submission. Later removal is allowed. Each recurring occurrence receives independent copies.
- No HEIC conversion or JPEG previews. Keep the five-file ceiling per seat and fixed retention across event types. Zoom and Google Meet descriptions show file numbers only, without links.
- Disabling collection preserves existing authorized file access, cleanup and retention. Storage reporting depends on the operator's configured capacity. Link imports depend on accessible sharing settings and instance destination policy.
- Active event types have at least one booking during the measurement window. Partner trials and the first-email usability target supplement the PRD's business metrics.
- Out of scope are browser editing, annotation, signatures, API v2, platform atoms, Routing Forms, calendar file uploads and per-user quotas.
