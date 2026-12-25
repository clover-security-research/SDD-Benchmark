# Feature Specification: Booking Attachments

**Feature Branch**: Existing checkout, no feature branch created  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved PRD “Booking Attachments: files that travel with the booking”

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Send documents with a booking (Priority: P1)

A candidate sends a resume while booking. The recruiter can prepare directly from booking details.

**Why this priority**: Missing documents lead to follow-up emails and missed preparation.

**Independent Test**: Book an interview with a local PDF and a shared portfolio, then compare both recruiter downloads with the originals.

**Acceptance Scenarios**:

1. **Given** a required two-file question, **When** the candidate selects a PDF, **Then** upload starts immediately and confirmation waits for successful upload without sending the file again.
2. **Given** a second file supplied by link, **When** import succeeds and the original disappears, **Then** the recruiter still opens the saved copy from a booking marked with a paperclip and count of two.
3. **Given** a restricted link, **When** import fails, **Then** the booking stands and the candidate sees the failure reason and can retry after changing sharing permissions.

### User Story 2 - Deliver pre-reads automatically (Priority: P1)

A coach shares a workbook with booked clients without publishing it to visitors.

**Why this priority**: Clients need preparation time even while payment or approval is pending.

**Independent Test**: Book a paid session with one resource and no upload question. Check the booking and first email before paying.

**Acceptance Scenarios**:

1. **Given** an owner has uploaded a workbook, **When** a visitor creates a booking, **Then** the workbook first becomes available at creation and the first email links to it.
2. **Given** an existing booking, **When** the owner removes the original, **Then** its booked copy remains available and later bookings omit it.

### User Story 3 - Manage a shared folder (Priority: P1)

Participants review the same documents and correct mistakes before the meeting. Hosts manage the entire session.

**Why this priority**: Shared sessions need predictable visibility and independent submission limits.

**Independent Test**: Book two seats with a one-file limit and check both seat links, an assigned host and an unrelated user.

**Acceptance Scenarios**:

1. **Given** the first seat has submitted one file, **When** the second submits another, **Then** both seats and the host see both files with contributor details and neither seat can add a second.
2. **Given** a valid booking link, **When** a participant replaces a file before start, **Then** everyone sees the new version under the same number. At start, participant edits stop and the host can still remove it.
3. **Given** only a file number or a different booking link, **When** someone requests the file, **Then** no contents or details are disclosed.

### User Story 4 - Reuse documents and keep recipients informed (Priority: P2)

A returning candidate quotes an earlier file number to a different recruiter’s booking. The recruiting system receives the current list.

**Why this priority**: Repeat submissions and stale records create extra work across interview rounds.

**Independent Test**: Copy a previous resume, remove the source, reschedule and compare the booking, notifications and recruiting record.

**Acceptance Scenarios**:

1. **Given** a matching attendee email and available source, **When** reuse succeeds, **Then** the independent copy has a new number and survives source removal.
2. **Given** another contributor’s number, **When** reuse is attempted with a different email, **Then** no copy is made and the response reveals no source details.
3. **Given** a changed folder, **When** the booking moves, **Then** the new date retains the files and reschedule messages reflect the current list.

### User Story 5 - Manage storage privately (Priority: P1)

An instance administrator identifies large files and frees space without reading client submissions.

**Why this priority**: Confidentiality and disk capacity both affect whether clinics can enable attachments.

**Independent Test**: Inspect two organizers’ usage as an administrator outside their meetings and delete one item.

**Acceptance Scenarios**:

1. **Given** admin rights alone, **When** inspecting storage, **Then** the administrator sees usage and cleanup details without file contents or participant access links.
2. **Given** a deleted file, **When** participants revisit its link, **Then** it is unavailable and storage totals reflect removal.

### Edge Cases

- Empty required answers, disabled links, unsupported extensions, oversized files and incomplete uploads block submission with field-specific guidance. A valid submitted link satisfies requiredness even if fetching later fails.
- A file exactly at the limit passes. Oversized imports stop even when size was initially unknown. Failed replacements leave the original intact.
- Concurrent additions cannot exceed a limit. Expired, already claimed or another visitor’s staged uploads cannot be claimed. Failed booking creation leaves no published files.
- Pending and failed entries reserve slots until removed or retried. Retry uses the same slot. Late completion cannot restore removed files or duplicate submissions.
- A reschedule moves the edit cutoff and retention deadline. Cancellation or rejection ends participant edits immediately.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-01** Hosts MUST be able to add an Attachments question with a custom label, required setting, maximum of 1–5 files (default 3) and Allow links (default on) for personal, collective, round-robin, seated, recurring, paid and approval-required events.
- **FR-02** All file sources MUST respect the operator’s per-file maximum (default 25 MB) and accept only extensions for PDF, DOC/DOCX, XLS/XLSX, PPT/PPTX, TXT, CSV, PNG, JPEG (JPG or JPEG), GIF, WebP, HEIC, SVG and ZIP, ignoring case.
- **FR-03** Downloads MUST reproduce every byte unchanged. Open MUST request display in a new tab using the supplied filename and browser- or origin-reported content type. Download MUST save the original. Viewing untrusted content MUST prevent it from acting with the viewer’s booking or account privileges.
- **FR-04** Each selection MUST upload immediately and privately. Successful creation MUST claim the submitted uploads and copy resources together, including before payment or approval. Unclaimed uploads MUST expire and be deleted after 24 hours.
- **FR-05** After creation, imports MUST resolve Google Drive, Dropbox, OneDrive (including short links) and Box shares to downloads, follow redirects and accept other direct links including Nextcloud and company sites. Apply the instance’s webhook destination rules to every destination, including redirects, supporting permitted internal hosts.
- **FR-06** Imports MUST show pending, ready or “Couldn't fetch” within 60 seconds of starting. Use the response filename when supplied, otherwise the last URL path segment. Failures MUST preserve the booking, display safe plain-text remote status and message when available or a local reason, and allow correction and retry before start.
- **FR-07** Each saved booking file MUST receive a unique instance-wide sequential reference such as F-1042. A reference alone grants no access. The Files card MUST show all ready files with number, name, size, contributor name and email, Open and Download, plus outstanding import states.
- **FR-08** Anyone holding the corresponding booking or seat link MUST be able to read the shared folder without an account and, strictly before start, add or reuse within configured questions and replace or remove any booking copy, including resources. Replacement MUST keep its number and slot. Each seat has its own question allowance. Resources consume no question slots.
- **FR-09** Reuse MUST copy a ready, retained attendee file by number across hosts on the same instance only when its recorded contributor email matches the destination attendee. Assign a fresh number and independent lifetime. Deny unavailable and mismatched sources identically.
- **FR-10** The organizer and signed-in hosts assigned to the event type MUST see a paperclip and ready count for nonempty bookings, list all entries in booking details and open, download or remove any ready file through retention. Unrelated sessions confer no access.
- **FR-11** Only the event type owner MUST be able to manage up to five originals in Resources. Each new booking MUST receive independently numbered copies credited to the owner, once per shared session. Originals remain until removed and are inaccessible to public visitors.
- **FR-12** First and reschedule emails to hosts and attendees MUST list each ready file’s number, name, size and Open link. Attendee links convey the corresponding booking access. Host links require host access. Initial email waits for imports to finish or 90 seconds from creation, whichever comes first. Calendar descriptions MUST list numbers and names only, without uploading files.
- **FR-13** Signed booking-created, booking-rescheduled and new booking-attachments-changed webhooks MUST include the current ready list, even when empty, with number, name, size, content type and attendee-style Open link. Add, reuse, replace, removal and late import success MUST update live lists and calendar entries and notify change subscribers. Previously sent messages remain snapshots.
- **FR-14** Daily cleanup MUST delete booking copies 90 days after meeting end or, for cancelled or rejected bookings, 30 days after that decision. Removed or expired files MUST cease to open or qualify for reuse immediately. Independent copies and resource originals retain their own lifetimes.
- **FR-15** Administrators MUST see instance bytes and, under Admin → Users → Edit → Storage, totals for that organizer’s bookings and rows with number, filename, size, booking date and Delete. Open requires independent booking access. Cleanup MUST affect only the selected copy.
- **FR-16** Operators MUST be able to enable booking attachments in Admin → Flags, use built-in storage without setup or configure S3-compatible storage, and change the size cap. Enable for design partners on 9 February 2027 and by default at general availability on 16 March 2027. No historical backfill.
- **FR-17** Booking activity MUST record added, replaced, removed and reused files with actor email. Report question and resource adoption, bookings with files, resource downloads, import success by domain, median download time and storage bytes. Record each import’s redacted URL, outcome and duration without exposing sharing credentials.

### Key Entities *(include if feature involves data)*

- **Attachments question** belongs to an event type and governs submissions per booking or seat.
- **Staged upload** belongs to a booking attempt until claimed or expired.
- **Booking attachment** belongs to one booking and records its number, contributor, origin (upload, link, reuse or resource), question and seat allowance where applicable, file details, import outcome and lifetime.
- **Event resource** is an owner-managed original from which future booking copies are made.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** By day 60 after general availability, at least 20% of active event types use an Attachments question or Resources.
- **SC-02** During those 60 days, fewer than 5% of Fernwood interview bookings prompt a resume request within one day, down from 31%.
- **SC-03** Attachment-related support threads per day fall by at least 70% over those 60 days against the PRD baseline of 212 in 90 days.
- **SC-04** In acceptance trials, every supported format downloads byte-for-byte unchanged and every booked workbook appears in the first email, including pending and unpaid cases.
- **SC-05** In a 40-seat trial each candidate can submit five files and the host can locate all 200 by contributor. No unrelated user or administrator relying solely on their role can read any.
- **SC-06** In partner walkthroughs, at least nine of ten host-attendee pairs can send and locate a document without assistance and describe who can see it correctly.

## Assumptions

- Confidentiality goal G4 and Kestrel’s commitment take precedence over unconditional admin Open in PRD FR-16. Admin metadata includes filenames, which can themselves be sensitive.
- The PRD explicitly treats a booking link as transferable access and seats as one folder. Warn contributors before submission that other holders can see their email and change files. Subscribed integrations receive equivalent access. Private submissions require separate bookings.
- Reuse follows the PRD’s typed email comparison after trimming and ignoring case. This does not prove identity. A person who knows a number and supplies the matching email could obtain a copy. Shared link activity records the represented attendee, without claiming verified authorship. Replacement credits the new contributor.
- Keep five files per question per seat and fixed retention across event types. Defer HEIC previews. Zoom and Google Meet descriptions use numbers only, without links.
- Recurring occurrences receive independent copies. Existing bookings retain their question settings. Disabling the flag stops new submissions and configuration while preserving existing reads, cleanup and retention.
- Instance usage includes staged files, originals and booking copies. Organizer totals count only booking copies. Import logs omit credentials and sensitive link components. Active event types have at least one booking in the measurement window. The walkthrough target is an assumed usability benchmark.
- Delivery depends on existing booking and seat links, host assignments, email, calendar, webhook and audit facilities, operator storage capacity and remote sharing permissions.
- Excluded from this release are editing, annotation, signatures, API v2 and platform atoms, Routing Forms, per-user quotas and calendar file uploads.
