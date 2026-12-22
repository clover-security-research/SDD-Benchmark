# Feature Specification: Booking Attachments

**Feature Branch**: Detached checkout

**Created**: 2026-12-09

**Status**: Draft

**Input**: Booking Attachments PRD for the design-partner beta and cal.diy v6.4.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Send files when booking (Priority: P1)

As an attendee, I can upload files or share links while booking so the host has what they need before the meeting.

**Why this priority**: It eliminates the follow-up request and preserves a copy with the booking.

**Independent Test**: Configure a required attachment question, submit a booking with an upload and a link, and inspect the booking as the host.

**Acceptance Scenarios**:

1. **Given** a required question, **when** an attendee selects an accepted file, **then** upload starts immediately and confirmation can proceed once the file is ready.
2. **Given** links are enabled, **when** an attendee confirms with a valid link, **then** the booking succeeds and the Files card shows import progress followed by the stored file or a recoverable failure.
3. **Given** two attendees reserve seats, **when** each submits files at their individual limit, **then** the host sees both sets and each attendee sees their own set and shared resources.

### User Story 2 - Review, update and reuse files (Priority: P1)

As a participant, I can find the files I am entitled to see, and as an attendee I can update my files or reuse one I submitted earlier.

**Why this priority**: Participants need one reliable place to find the current documents.

**Independent Test**: Open a booking as an attendee, update an attachment, reuse a file from a different host, and verify the host view.

**Acceptance Scenarios**:

1. **Given** a booking that has yet to start, **when** an authorized attendee replaces a file, **then** its number stays the same and subsequent opens return the new bytes.
2. **Given** verified control of the email recorded on an eligible earlier file, **when** the attendee reuses its number, **then** the new booking gets an independent copy with a new number.
3. **Given** a booking with files, **when** an assigned host opens its details, **then** the host sees the count and can open, download or remove any of those files.
4. **Given** an unrelated session, an unrelated booking link or a file number alone, **when** someone requests a file, **then** access is denied.

### User Story 3 - Deliver pre-reads automatically (Priority: P2)

As an event type owner, I can attach resources that attendees receive as soon as they book.

**Why this priority**: Attendees can begin preparing even when the meeting is weeks away.

**Independent Test**: Add a workbook to an event type, make a pending booking, then change the event type resource and check the booking's copy.

**Acceptance Scenarios**:

1. **Given** a configured resource, **when** a booking is created, **then** it appears on the booking and in the attendee's first booking email, including for pending and paid flows.
2. **Given** a booking already received a resource, **when** its event type owner removes the original, **then** the booking's copy remains available under its existing number.

### User Story 4 - Distribute the attachment list (Priority: P2)

As a host, I can refer to numbered files in booking communications and send the attachment list to my booking integration.

**Why this priority**: Attendees, hosts and downstream systems can refer to the same files.

**Independent Test**: Create and reschedule a booking with a file, then replace it and inspect email, calendar descriptions and signed integration events.

**Acceptance Scenarios**:

1. **Given** a ready file at notification time, **when** booking or reschedule emails go out, **then** each recipient sees the applicable file number, name, size and Open link, and the calendar description lists the applicable number and name.
2. **Given** an authorized integration subscription, **when** the booking is created, rescheduled or its attachment set changes, **then** the signed event carries the applicable current ready-file list.

### User Story 5 - Manage storage privately (Priority: P2)

As an instance administrator, I can measure storage use and delete files while preserving participant confidentiality.

**Why this priority**: Operators need to reclaim space without being granted access to consultation documents.

**Independent Test**: Inspect organizer storage as an administrator who is outside the booking, then delete a file and check the usage totals and booking view.

**Acceptance Scenarios**:

1. **Given** files on a user's bookings, **when** an administrator opens that user's storage section, **then** it shows usage and cleanup metadata and offers deletion. The admin role alone grants no access to file contents or original names.
2. **Given** expired staged, completed and cancelled booking files, **when** daily cleanup runs, **then** it removes the eligible files and preserves unexpired files and current event type resources.

### Edge Cases

- Invalid extensions and oversized files are rejected with a reason. Failed interactive uploads can be retried or removed before submission.
- A staged upload is claimable once by its originating booking flow and expires after 24 hours. A failed booking submission leaves valid staged uploads available to retry.
- Failed and pending imports count toward the question limit. Attendees can replace or remove these entries before the meeting starts. A failed replacement preserves the previous ready file.
- Simultaneous edits or retries must respect limits and avoid duplicate claims. Removal or expiry during an import prevents the import from restoring the entry.
- Existing bookings remain usable after rollout. Rescheduling preserves attachment numbers and uses the new end time for retention.
- After the start time, attendee access is read-only while files remain within retention. Cancelled and rejected bookings are read-only for attendees.
- For a recurring submission, each generated occurrence receives a copy with its own number and retention clock.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Hosts MUST be able to add an Attachments question with a label, required setting, a maximum of 1–5 files (default 3), and Allow links (default on). Support personal, collective, round-robin, seated, recurring, paid and requires-confirmation events.
- **FR-002** — Accept PDF, DOC, DOCX, XLS, XLSX, PPT, PPTX, TXT, CSV, PNG, JPEG (including JPG), GIF, WebP, HEIC, SVG and ZIP by extension, case-insensitively, up to an operator-configurable size of 25 MB per file by default. Apply these limits to uploads, resources, imports and replacements.
- **FR-003** — Preserve file bytes exactly through storage, copying, opening and downloading. Keep the reported media type as metadata. Open in a new tab using native browser display where safe and supported. Serve active or unrecognized content with a safe download fallback and prevent uploaded content from executing with the application's privileges.
- **FR-004** — Begin uploads on selection. Attach successful uploads at booking creation, enforce required and maximum counts, and delete unclaimed uploads at the first daily cleanup after 24 hours. Booking creation must not consume a staged upload if creation fails.
- **FR-005** — Import links after booking creation. Support Google Drive, Dropbox, OneDrive and Box sharing links, plus direct links including operator-authorized internal services such as Nextcloud. Apply destination access rules to the initial URL and each redirect. Internal destinations require explicit operator approval. Enforce the configured size limit and a 60-second import timeout. Use the response filename when provided, falling back to the final URL, and record the reported media type.
- **FR-006** — Show pending, ready and failed import states. Failed imports leave the booking intact and display a safe status and actionable failure reason when available. First booking emails wait for imports to settle for up to 90 seconds and include the files ready at send time.
- **FR-007** — Assign stored attachments unique instance-wide numbers in the form F-1042. Show file number, name, size, and uploader name and email in the authorized Files card. Give each ready file Open and Download actions and keep access checks consistent across every delivery channel.
- **FR-008** — Permit the organizer and assigned hosts to list, open, download and remove any booking file. Show a paperclip and count in their booking list. An authorized ordinary booking link grants read access to all files on its booking and identifies the attendee associated with the link for edits. A seated attendee link grants access to that seat's files and shared resources. Shared booking identifiers and file numbers alone grant no seated attendee access.
- **FR-009** — Before the start time, authorized attendees can add, replace and remove their own attachments within the configured limit. Resource copies are read-only for attendees. A replacement keeps the original number. Apply seated limits independently per seat and show all seat files together to authorized hosts.
- **FR-010** — Allow attendees to reuse their earlier ready attendee attachments across hosts on the same instance. Require verified control of the original uploader email and authorization to edit the destination before copying. Count each copy toward the destination limit and assign a new number. Ineligible lookups reveal no source file details.
- **FR-011** — Event type owners can manage up to five resources in a Resources tab. Snapshot current resources at booking creation under new file numbers, crediting the event type owner. Expose the copies immediately to authorized participants, including when the booking is pending or awaiting payment.
- **FR-012** — Booking and reschedule emails list ready file numbers, names, sizes and authorized Open links for each recipient. Calendar descriptions list applicable ready file numbers and names. Limit shared calendar descriptions to metadata visible to all recipients. Refresh the applicable list after attachment changes where calendar updates are supported.
- **FR-013** — Signed booking-created, booking-rescheduled and booking-attachments-changed webhooks MUST contain an attachment list with number, name, size, media type and an access-scoped Open link. Changes include add, successful import, replacement, reuse and removal. Authorized booking-level subscribers can receive all session attachments, with links scoped to the individual files. Delivery failures follow existing webhook retry behavior.
- **FR-014** — Delete booking copies and their stored bytes at the first daily cleanup after 90 days from the booking end, or after 30 days from cancellation or rejection. Cancellation and rejection use their own clock. Keep event type originals until removal.
- **FR-015** — The admin user-edit Storage section MUST show total bytes for bookings organized by that user, plus each file's number, size and booking date and a Delete action. Report instance-wide usage. Original names and Open links require separate booking access. Include removals in audit history and update storage totals after cleanup.
- **FR-016** — Gate the feature behind an operator-controlled booking-attachments flag. Enable it for design partners on 9 February 2027 and by default at GA on 16 March 2027. Support built-in storage with no extra setup and operator-configured S3-compatible storage. Existing booking records require no attachment backfill.
- **FR-017** — Track adoption by event type, bookings with files, and resource downloads. Record link import outcome and duration with source domain, and measure success rate and median duration by domain. Keep credentials and document-specific URL details out of logs. Audit adds, replacements, removals and reuse with action, attachment number and actor identity.
- **FR-018** — Exclude browser editing, annotations, signature flows, Routing Forms, API v2, platform atoms and per-user quotas from this release.

### Key Entities *(include if feature involves data)*

- **Attachment question** — Event type configuration for label, required status, file count and links.
- **Staged upload** — Temporary file associated with its originating booking flow, with a claim and expiration state.
- **Booking attachment** — Booking and optional seat association, instance-wide number, source, uploader, filename, size, media type, file bytes and import state.
- **Event type resource** — Owner-managed source file copied to bookings independently of later resource edits.
- **Attachment activity** — Auditable mutation tied to a booking, file number and actor.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — By day 60 after GA, at least 20% of active event types have an Attachments question or a resource. For measurement, active means having received at least one booking in the preceding 60 days.
- **SC-002** — By day 60 after GA, fewer than 5% of Fernwood's interview bookings require a resume-request email within one day, compared with the 31% baseline.
- **SC-003** — In the first 60 days after GA, the daily rate of support threads tagged attachments falls by at least 70% compared with the PRD baseline of 212 threads in 90 days.
- **SC-004** — In acceptance testing, every supported file format round-trips byte for byte across each supported storage option.
- **SC-005** — A 40-seat test session accepts five eligible files per seat when configured at the maximum. The host sees all 200 attendee files and each seat link exposes only its five files plus any shared resources.
- **SC-006** — In acceptance testing, a failed or stalled import allows booking completion and delays the first booking email by at most 90 seconds. A ready resource appears in the first booking email in both the pending and paid scenarios.
- **SC-007** — In access testing, every attempted retrieval or replacement outside the actor's booking or seat permissions is denied, including attempts using just a file number and attempts by a nonparticipant administrator.

## Assumptions

- The attendee's booking or seat link is a bearer credential for that booking or seat. An email typed into a booking form does not prove ownership for cross-booking reuse. Verify email control through a challenge delivered to that address.
- The confidentiality goal takes precedence over broad seated sharing and unrestricted admin inspection in the PRD. Attendees manage their own files, resources are shared read-only, and administrators can inspect usage and delete using metadata that excludes filenames. Webhook subscribers are explicit recipients configured by an authorized host. Their file-scoped links must cease granting access when the file is deleted or its sharing authorization is revoked.
- The existing booking, email, calendar, webhook, audit and operator settings flows are dependencies. Use existing actor identity when available, with the attendee email associated with the authorized booking or seat. Automated cleanup is attributed to the system.
- Internal link imports require operator-approved destinations under the applicable outbound URL policy. Display a sanitized failure reason and status where available. Log the source domain and outcome while omitting full URLs, which can contain secrets.
- The original media type and filename remain available as metadata. Safe browser handling takes precedence over inline display for active content, including SVG, while file bytes stay intact.
- A required question is satisfied at confirmation by an accepted staged upload or an eligible link awaiting import. Hosts can configure one Attachments question per event type for this release. Question limits exclude resources.
- For the four PRD open questions, defer HEIC previews, retain the five-file maximum per seat, use instance-wide retention periods, and keep Zoom and Google Meet descriptions to file numbers without direct links. Calendar event descriptions still include numbers and names where visible to all recipients.
- When the flag is disabled, attachment actions and visibility are disabled, and retention continues. Rollout impact is measured with the existing booking and support reporting plus design-partner follow-up counts.
