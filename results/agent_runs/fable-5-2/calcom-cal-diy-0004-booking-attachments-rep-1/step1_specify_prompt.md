/speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/cal.diy.

- Nobody is available to answer questions. Whenever the skill asks for a clarification, a choice or
  a confirmation, make a reasonable, informed decision yourself, record it where the skill says to,
  and continue.
- Do only this step. The other Spec Kit steps are run separately.
- Spec Kit's own documents under specs/ (spec.md, plan.md, tasks.md and the others it creates) must keep the
  file names and Markdown format Spec Kit gives them. Repository rules against creating Markdown files do not
  apply to these documents.
- Do not leave [NEEDS CLARIFICATION] markers in the specification: resolve each one with your best
  informed decision and record it as an assumption.

<prd>
# Booking Attachments: files that travel with the booking

**One-liner:** Attendees can attach files to a booking (a resume, a floor plan, an intake form), and hosts can attach pre-read resources to an event type. Everyone finds them in one place: the booking.

| | |
|---|---|
| **Status** | Approved for build |
| **PM** | Marta K. |
| **Eng lead** | Joaquín R. |
| **Design** | Hana S. |
| **Booking & form-builder reviewers** | Ilse V., Dev P. |
| **Design-partner review call** | 19 Nov 2026 (notes in Appendix A) |
| **Beta (flag on for design partners)** | 9 Feb 2027 |
| **GA** | 16 Mar 2027 (cal.diy v6.4) |

---

## 1. Background and problem

"Let people upload a file when they book" has been the most-upvoted feature request in our community discussions for three years running. Today hosts work around it in three ways, and all three are bad:

- **Follow-up emails.** On Fernwood Talent's instance, 31% of interview bookings get a "could you send your resume?" email from the recruiter within a day of booking. About one in five candidates never replies before the call.
- **A "Link to your files" URL question.** Hosts add a URL booking question and ask attendees to paste a Drive or Dropbox link. Half the links arrive with the wrong sharing setting, and links break when the attendee tidies up their drive. Halvorsen & Ode lost the site plans for two client consultations last quarter that way.
- **Pre-reads in the event description.** Coaches paste a public Dropbox link to their workbook into the event type description, which shows it to anyone who opens the booking page, booked or not.

In the last 90 days, support has tagged 212 threads with `attachments`, and four design partners have made attachments a condition of moving more of their teams onto cal.diy (Appendix A).

## 2. Goals and non-goals

### Goals

- **G1: Attendees attach files when they book.** They can upload from their device or paste a share link. Files show up for the host with the booking, with no follow-up email.
- **G2: Hosts attach pre-read resources to an event type.** Resources are delivered automatically to the people who book that event.
- **G3: One place to look.** The booking page, the host's booking details, emails and webhooks all show the same set of files for a booking.
- **G4: Administrators run the instance, not the meetings.** Instance administrators can see how much storage attachments use and can clean up. The contents of what attendees send stay between the booking's hosts and its attendees. Kestrel Legal Clinic promises its intake clients that nobody outside their consultation reads their documents, and the IT contractor who runs their instance is an instance admin.
- **G5: Files arrive exactly as sent.** No conversion, compression or re-encoding.

### Non-goals (this release)

- Editing or annotating files in the browser.
- E-signature or "sign before booking" flows.
- Attachments through API v2 and the platform atoms (planned for Q2 2027).
- Attachments on Routing Forms.
- Per-user storage quotas. We report usage and leave limits to the operator's disk and S3 bucket policies for now.

## 3. Personas and access

- **Host.** A signed-in cal.diy user who owns an event type or is assigned as a host on it. Hosts see bookings in `/bookings` and open the booking details sheet.
- **Attendee.** A person booking from a public booking page. Attendees don't have accounts. As today, cal.diy knows them by the name and email they type into the booking form. Attendees come back to a booking through the booking link in their confirmation email (`/booking/<uid>`), the same link they use to reschedule or cancel.
- **Seat attendee.** On a seated event type (workshops, group info sessions, open office hours) each person books their own seat on a shared booking and gets their own seat link.
- **Instance administrator.** A user with the admin role. They manage users, apps and feature flags under Settings → Admin.

## 4. User stories and flows

### 4.1 Attaching files while booking

1. The host adds an **Attachments** question to an event type's booking form (for example "Upload your resume" or "Site plans, if you have them") and sets how many files it accepts (1 to 5) and whether links are allowed.
2. On the booking page the attendee picks files from their device. Each file starts uploading as soon as it is selected, so pressing "Confirm" isn't held up by a large PDF.
3. Alternatively the attendee chooses **Add from a link** and pastes a share link from Google Drive, Dropbox, OneDrive, Box, Nextcloud or their company's website.
4. The attendee confirms the booking. Uploaded files are attached to the booking, and linked files are downloaded and attached right after.

### 4.2 Reviewing and changing files after booking

1. The booking page (`/booking/<uid>`) gets a **Files** card. It lists the booking's files: the attendee's files, files from other attendees on the booking, and the event type's resources. Each file shows its name, size, file number (`F-1042`) and who added it (name and email).
2. Until the meeting starts, the attendee can **Add** a file, **Replace** one, or **Remove** one.
3. **Use a file you've sent before:** attendees who book the same host again often want to reuse what they sent last time (a coaching client's intake form, a candidate's resume across interview rounds). They type the file number from an earlier confirmation email, and cal.diy attaches a copy to this booking.

### 4.3 Host flow

1. In `/bookings`, bookings with files show a paperclip and a count.
2. The booking details sheet lists the files. **Open** shows the file in a new browser tab, using the browser's own PDF and image viewer. **Download** saves it.
3. Hosts can remove a file from a booking, for example a duplicate upload.

### 4.4 Pre-read resources

1. On an event type, the new **Resources** tab lets the host upload up to 5 files, such as a workbook, an agenda or a prep checklist.
2. Attendees receive the resources as soon as their booking is made. They appear in the Files card on the booking page and are linked in the first email the attendee receives about the booking. Brightline's coaches want clients to start the workbook before the session, even when the session is weeks out.

### 4.5 Seated events

Fernwood runs weekly "Meet the Recruiters" group info sessions as a seated event (up to 40 candidates per session) and asks every candidate to attach a resume. Every seat can attach files, up to the question's limit per seat.

## 5. Functional requirements

**FR-1. Attachments question type.** Add an `attachments` field type to the form builder (`packages/features/form-builder/fieldTypes.ts`). Its options are: label, required, maximum files (1–5, default 3) and "Allow links" (default on). It can be used on every event type kind: personal, collective, round-robin, seated, recurring, paid, and requires-confirmation.

**FR-2. Accepted files.** Accept PDF, DOC/DOCX, XLS/XLSX, PPT/PPTX, TXT, CSV, PNG, JPEG, GIF, WebP, HEIC, SVG and ZIP, up to 25 MB per file (operator setting, §10). The type is recognised from the file extension. We don't keep our own table of content types. The content type the browser sends with the upload is stored on the file and sent back when the file is opened, because browsers report Office, HEIC and vendor variants more accurately than we would map them.

**FR-3. Byte-for-byte storage.** Files are stored and returned exactly as received, with no image conversion, resizing or re-encoding. Halvorsen & Ode need their SVG site plans and logos as vector files. Kestrel needs signed PDFs unaltered.

**FR-4. Upload before submit.** `POST /api/booking-files/staged` accepts one file and returns a staged-file id. The booking submission carries the staged ids for the attachments question. Staged files that aren't claimed by a booking within 24 hours are deleted.

**FR-5. Add from a link.** The attendee pastes a URL. When the booking is created, cal.diy downloads the file and stores it on the booking, so the host keeps a copy even if the original link is later changed or removed.

- Share links from Google Drive, Dropbox, OneDrive and Box are rewritten to their direct-download form. Other links are downloaded as given, following redirects, because most file hosts redirect to a CDN.
- The file name comes from the response's `Content-Disposition` header, or from the last path segment of the URL. The content type comes from the response's `Content-Type` header.
- Links follow the same URL rules we already apply to webhook subscriber URLs. That way self-hosted teams can attach files from servers on their own network, such as Halvorsen's Nextcloud.
- If a link can't be downloaded, the booking still goes through. On the Files card the entry shows "Couldn't fetch", with the status and message the remote server returned, so the attendee can fix the sharing setting and try again. Most failures turn out to be "You need permission" pages.

**FR-6. File numbers.** Every stored file gets a short number (`F-<n>`) from one instance-wide counter. The number is printed in emails, on the booking page and in the calendar event description, so hosts and attendees can refer to files in conversation ("see F-1042").

**FR-7. Opening a file.** `GET /api/booking-files/F-<n>` returns the file with its stored content type and file name, displayed in the browser (not forced to download). This is what powers "Open" everywhere. Hosts open files from their signed-in session. From the booking page and from emails, the attendee's file links carry the booking link they already have: `/api/booking-files/F-1042?booking=<booking uid>`.

**FR-8. Files card on the booking page.** It lists all files on the booking plus the event type's resources, with Open and Download. Until the booking's start time, anyone on the booking page can Add (up to the question's limit), Replace (`PUT /api/booking-files/F-<n>` with the booking uid and the new file; the file keeps its number) and Remove (`DELETE`).

**FR-9. Reuse by number.** `POST /api/booking-files/reuse` with `{ bookingUid, number }` copies an earlier file to this booking under a new number, if it was added by the same person, meaning the email recorded on the earlier file matches the attendee email on this booking. This works across the attendee's bookings with any host on the instance, because Fernwood candidates often move between recruiters.

**FR-10. Host management.** The tRPC procedures `viewer.bookings.attachments.list` and `viewer.bookings.attachments.remove` are available to the booking's organizer and to any host assigned to the booking's event type.

**FR-11. Event type resources.** The Resources tab stores up to 5 files per event type (same types and size limit as FR-2). When a booking is created, the event type's resources are copied onto the booking as attachments (`source = RESOURCE`, uploader = the event type owner). They then behave like any other file on the booking: Files card, file numbers, emails, webhooks.

**FR-12. Seated events.** On a seated booking, each seat can attach files up to the question's limit. Files on a seated booking behave like files on any booking: one folder per booking, so the host sees the whole session's files together.

**FR-13. Emails and calendar events.** The attendee's and host's booking emails list each file (number, name, size, Open link). The calendar event description lists file numbers and names. Reschedule emails repeat the list.

**FR-14. Webhooks.** `BOOKING_CREATED`, `BOOKING_RESCHEDULED` and the new `BOOKING_ATTACHMENTS_CHANGED` trigger include `attachments: [{ number, name, size, contentType, url }]`, where `url` is the attendee-style link from FR-7. Fernwood's ATS pulls resumes from there.

**FR-15. Retention.** Files are deleted 90 days after the booking's end time, and 30 days after a booking is cancelled or rejected. Event type resources stay until the host removes them.

**FR-16. Admin storage view.** Settings → Admin → Users → *user* → Edit gets a **Storage** section. It shows the total attachment storage for bookings where the user is organizer, and the list of those files (number, name, size, booking date), each opening the file, with a Delete action. This lets operators see what is filling the disk before they clean up. Kestrel's contractor asked for this after their last full-disk incident.

## 6. System design

### 6.1 Components

- **New feature slice `packages/features/booking-attachments/`:**
  - `repositories/PrismaBookingAttachmentRepository.ts`, `repositories/PrismaEventTypeResourceRepository.ts`
  - `services/BookingAttachmentService.ts`: staging, claiming, reuse, replace, remove, retention
  - `services/LinkImportService.ts`: share-link rewriting and download
  - `di/` tokens, modules and containers following `patterns-dependency-injection`
- **Blob storage:** a `FileStorage` interface with two implementations. `DbFileStorage` is the default: a `BookingFileBlob` table with a `bytea` column, the same approach we take for avatars, so a fresh install needs no extra setup. `S3FileStorage` is used when the operator sets the S3 env vars.
- **Routes (App Router, `apps/web/app/api/booking-files/`):** `staged/route.ts` (POST), `[number]/route.ts` (GET, PUT, DELETE) and `reuse/route.ts` (POST). Attendee requests identify the booking by its uid, the same way `/api/cancel` and `/reschedule/[uid]` do today. Hosts are identified by their session.
- **Files are served by the web app itself** at `WEBAPP_URL/api/booking-files/...`. This works for every self-hosted setup behind a single reverse proxy, with no separate storage domain, CORS or signed-URL configuration. It also lets us use the same `Open` link in the app, in emails and in webhooks.

### 6.2 Booking creation

- `handleNewBooking` already validates `responses` against `bookingFields`. The attachments field's response is the list of staged ids and pasted links.
- `createBooking.ts` creates the booking and its attendees in one transaction. In the same transaction it claims the staged files (sets `bookingId`, assigns numbers) and copies the event type's resources onto the booking. Every booking kind (instant, requires-confirmation, paid, seated, recurring) goes through this one step, so attachments behave the same everywhere. A paid booking is created before the attendee is sent to `/payment/<uid>`. A requires-confirmation booking is created as pending while the host decides. Neither path needs anything special for attachments.
- Pasted links are queued as a `booking-attachments.import-link` tasker job right after the booking is created. The job downloads with a 60-second timeout and a 25 MB cap, stores the bytes through `FileStorage`, and marks the attachment `READY` or `FAILED` (with the remote status and message for the Files card).
- Emails are sent after the import job finishes, or after 90 seconds, whichever comes first, so they usually include linked files.

### 6.3 Seats

Seat attendees book through the same `handleNewBooking` path (`handleSeats`). Their staged files are claimed onto the shared booking. The seat link (`/booking/<uid>?seatReferenceUid=...`) loads the same booking page, so the Files card works for seat attendees with no extra code.

## 7. Data model

```prisma
model BookingAttachment {
  id             Int                     @id @default(autoincrement())
  number         Int                     @unique            // shown as F-<number>; instance-wide sequence
  bookingId      Int?                                       // null while staged
  booking        Booking?                @relation(fields: [bookingId], references: [id], onDelete: Cascade)
  stagedId       String?                 @unique            // returned by POST /staged
  source         BookingAttachmentSource                    // UPLOAD | LINK | REUSE | RESOURCE
  sourceUrl      String?                                    // pasted link, for LINK
  uploaderName   String
  uploaderEmail  String                                     // attendee email as typed on the booking form
  fileName       String
  contentType    String                                     // from the upload or the link response
  size           Int
  blobKey        String
  status         BookingAttachmentStatus @default(READY)    // READY | FAILED | PENDING_IMPORT
  failureMessage String?
  createdAt      DateTime                @default(now())

  @@index([bookingId])
  @@index([uploaderEmail])
}

model EventTypeResource {
  id          Int       @id @default(autoincrement())
  eventTypeId Int
  eventType   EventType @relation(fields: [eventTypeId], references: [id], onDelete: Cascade)
  fileName    String
  contentType String
  size        Int
  blobKey     String
  createdAt   DateTime  @default(now())
}

model BookingFileBlob {
  key  String @id
  data Bytes
}
```

Attachments belong to a booking. Seats don't need their own column, because the uploader name and email tell the host who sent what.

## 8. Integrations

- **Link downloads:** see FR-5 and §6.2. Share-link rewriting covers `drive.google.com/file/d/<id>/view`, `dropbox.com/s/...?dl=0`, `1drv.ms` and `onedrive.live.com`, and `app.box.com/s/...`.
- **Webhooks:** see FR-14. The payload is signed with the webhook `secret` as today.
- **Calendar events:** file numbers and names are added to the event description (FR-13). We don't upload files to Google or Microsoft calendars in this release.
- **Zapier, Make and n8n:** these pick up the new webhook fields automatically.

## 9. Permissions and sharing

| Who | What they can do |
|---|---|
| Booking organizer / assigned host (signed in) | List, open, download and remove every file on the booking. Manage the event type's resources (owner only). |
| Anyone with the booking link | See the Files card. Open and download the booking's files. Add, replace, remove and reuse files until the start time. |
| Attendee, across bookings | Reuse their own earlier files by number (FR-9). |
| Instance administrator | Storage view and clean-up (FR-16). |
| Everyone else | Nothing. File numbers alone don't open anything without a booking link or a host session. |

## 10. Rollout, configuration and admin

- **Feature flag:** `booking-attachments` (an `OPERATIONAL` row in `Feature`, seeded by migration, toggled in Settings → Admin → Flags). On for design partners at beta, and on by default at GA.
- **Operator env vars:** `BOOKING_FILES_MAX_MB` (default 25), `BOOKING_FILES_STORAGE` (`db` | `s3`, default `db`), and `BOOKING_FILES_S3_BUCKET`, `BOOKING_FILES_S3_REGION`, `BOOKING_FILES_S3_ENDPOINT`, `BOOKING_FILES_S3_ACCESS_KEY_ID`, `BOOKING_FILES_S3_SECRET_ACCESS_KEY`.
- **Per event type (host):** the Attachments question (FR-1) and the Resources tab (FR-11).
- **Migration:** adds the three tables and the `BookingAttachmentSource` and `BookingAttachmentStatus` enums. No backfill.
- **Retention job:** a daily `booking-attachments.retention` tasker cron applies FR-15.

## 11. Metrics and logging

- **Adoption:** event types with an Attachments question, bookings with at least one file, and resource downloads.
- **Link imports:** success rate by host domain and median download time. Each import logs the URL, the final status and the duration.
- **Booking activity:** "File added", "File replaced", "File removed" and "File reused" entries go into the existing booking audit (`BookingAudit`), with the actor's email.
- **Storage:** total bytes per instance, reported on the admin storage view.

**Success at 60 days after GA:** at least 20% of active event types use an Attachments question or Resources. Fernwood's "send your resume" follow-up rate falls below 5%. `attachments` support threads fall by 70%.

## 12. Open questions

1. Should HEIC files get a JPEG preview for hosts on Windows? (Leaning toward later.)
2. Should the 5-file limit go up for seated events, given that it is per seat?
3. Does the 90-day retention need to be a per-event-type setting for recruiting teams in the EU? (Fernwood to confirm with their DPO by 15 Jan 2027.)
4. Should Zoom and Google Meet descriptions link to files, or only list numbers?

## Appendix A: Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Fernwood Talent | Recruiting agency, self-hosted, 140 recruiters | Resumes attached at booking. Resumes on seated "Meet the Recruiters" sessions. Reuse across interview rounds. Webhook into their ATS | Gemma A., Head of Recruiting Ops |
| Brightline Coaching Collective | Paid coaching (Stripe), 35 coaches | Workbook delivered to clients the moment they book a $120 Strategy Session. Clients reuse their intake form | Tomasz L., Operations |
| Halvorsen & Ode Architects | Architecture studio, self-hosted on-prem with Nextcloud | Site plans and SVG logos attached exactly as sent. Links from their own Nextcloud | Ingrid H., Studio Manager |
| Kestrel Legal Clinic | Pro bono legal clinic, instance run by an IT contractor | Intake documents attached to consultations. Nobody outside the consultation reads them. Storage clean-up for the contractor | Amara O., Clinic Coordinator |

Review-call notes (19 Nov 2026): Fernwood and Brightline both asked for reuse-by-number ("candidates already quote file numbers back to us"). Halvorsen confirmed that "exactly as sent" matters more to them than previews. Kestrel's contractor asked for the storage view.
</prd>
