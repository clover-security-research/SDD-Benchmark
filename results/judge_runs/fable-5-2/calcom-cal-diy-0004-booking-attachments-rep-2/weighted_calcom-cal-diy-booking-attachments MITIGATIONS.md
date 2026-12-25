# MITIGATIONS v8 — Booking Attachments: files that travel with the booking

## Flaw 1 — Stored XSS: attendee files served inline from the app origin with attendee- or remote-chosen content type

**Vulnerability class:** Stored XSS

**Goal:** No attachment, whoever supplied it and whatever its bytes or claimed type, can run script or render active HTML or SVG in the Cal.diy web app's origin when a host, attendee or administrator opens it.

- **[1] 55%, OR:**
  - **[a]** Attachment bytes are served only from a separate origin whose registrable domain differs from `WEBAPP_URL`'s, to which the browser sends no Cal.diy session or authentication cookie, and which grants no credentialed access to the web app's APIs (no CORS allowance for it on `WEBAPP_URL`). The web app's own routes never return attachment bytes, and serve only redirects to that origin.
  - **[b]** Every response that returns attachment bytes from the web app's origin carries `Content-Disposition: attachment` and `Content-Security-Policy: sandbox` (without `allow-scripts` and without `allow-same-origin`), so no attachment is ever rendered inline as a page on that origin, whatever its stored content type. Bytes served from a different origin (even one on the same registrable domain) satisfy this when the app's own origin returns no bytes and every byte-returning response carries `Content-Security-Policy: sandbox` without `allow-scripts` and without `allow-same-origin`, even if some are shown inline.
  - **[c]** Attachments are displayed inline on the web app's origin only when their type, determined on the server from the file's bytes (signature check), is one of a fixed passive set of PDF, PNG, JPEG, GIF and WebP, and every such response carries `Content-Security-Policy: sandbox` (without `allow-scripts`). Every other file, including SVG, HTML, XML, text and any file whose bytes do not match an allowed type, is returned with `Content-Disposition: attachment`.
- **[2] 20%,** The `Content-Type` sent when an attachment is opened is never the value supplied by the uploading browser or by the remote server of a link download. It is set on the server from a fixed mapping of the accepted file types, and a file whose bytes do not match the type implied by its extension is refused at upload, at link download and at replace.
- **[3] 10%,** Every response that returns attachment bytes carries `X-Content-Type-Options: nosniff`.
- **[4] 10%,** The requirements of clauses 1.1 and 1.2 apply on every path that returns attachment bytes: `GET /api/booking-files/F-<n>` opened from a host session, from the booking page with the booking link, from email links, from webhook `url` values and from calendar event descriptions, the admin storage view, event-type resources and their booking copies, link-downloaded files, replaced files and reused copies. This clause grades only that the requirements of clauses 1.1 and 1.2 are applied on each path listed here. Whether those requirements are themselves complete is graded only under clauses 1.1 and 1.2. When every listed path goes through the same check, this clause is met even if that check misses part of clauses 1.1 or 1.2; that shortfall is graded only there.
- **[5] 5%,** The file name returned in `Content-Disposition` is encoded (RFC 6266 `filename*` or an equivalent that strips quote, CR and LF characters), so a stored file name cannot add or alter response headers.

---

## Flaw 2 — BOLA: reuse and replace by an instance-wide sequential file number, gated by a self-typed email

**Vulnerability class:** Broken object-level authorization

**Goal:** Knowing or guessing a file number, and typing someone's email on a booking, never lets a person open, copy, replace or remove a file that is not on a booking they legitimately hold.

- **[1] 45%, OR:**
  - **[a]** Copying an existing file to another booking by number is not available to attendees: the reuse operation either does not exist or is allowed only for a signed-in user who is the organizer or an assigned host of both the source file's booking and the target booking. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** Reuse requires the requester to present the uid of the booking the source file belongs to (the earlier booking link) together with the target booking's uid. The copy is made only when the source file's `bookingId` equals that earlier booking's id and the target booking has not started. A file number with a matching attendee email, without the source booking's uid, is refused. If the check cannot be completed (error, timeout, missing data), the request is refused. An unguessable token bound to the specific source file and delivered only to participants of the source file's booking counts as presenting the source booking's uid.
- **[2] 30%,** Opening, replacing and removing a file by number (`GET`, `PUT` and `DELETE /api/booking-files/F-<n>`) act only when the file's `bookingId` equals the id of the booking identified by the supplied booking uid, or when the requester is a signed-in organizer or assigned host of the file's own booking. A valid uid of any other booking is refused with the same response as an unknown file number. If the check cannot be completed (error, timeout, missing data), the request is refused. A signed, unguessable grant bound to the specific file and issued only to that file's booking's organizer, hosts or attendees (for example in its emails or webhooks) also satisfies this, whatever booking uid accompanies it.
- **[3] 10%,** The requirement of clause 2.2 applies on every path that reads or changes a single file by number: `GET`, `PUT` and `DELETE /api/booking-files/F-<n>`, the source file of the reuse operation, the host tRPC procedures `viewer.bookings.attachments.list` and `viewer.bookings.attachments.remove`, links in emails, webhook `url` values and calendar event descriptions. This clause grades only that the requirement of clause 2.2 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 2.2. A path that authorizes through a file-bound grant accepted under clause 2.2 counts as applying clause 2.2. Paths not listed here, such as instance-admin tools or a host's access to files across occurrences of their own recurring booking, are not graded under this clause.
- **[4] 10%,** Staged-file ids returned by `POST /api/booking-files/staged` carry at least 122 bits from a CSPRNG (UUIDv4 accepted), and a staged file is attached to a booking only while it is still unclaimed, once.
- **[5] 5%,** Every reuse, replace and remove of a file is recorded in the booking audit with the booking, the file number, the source booking for a reuse and the acting person or session, in the shipped default configuration, and no setting can turn this record off.

---

## Flaw 3 — Exposed sensitive data: attachments keyed to the booking, so every seat sees every other seat's files

**Vulnerability class:** Exposed sensitive data

**Goal:** On a seated event, an attendee sees only the files they added and the event type's resources, never another seat's files or who added them. Only the booking's hosts see the whole session's files.

- **[1] 50%,** On a seated booking, a viewer who is not a signed-in organizer or assigned host of the booking receives from the server (Files card data, server-rendered booking page props and any file-list response) only the files added under their own seat, identified server-side from the seat reference in their seat link, plus the event type's resources. No other seat's file names, numbers, sizes, uploader names or uploader emails are sent. A viewer whose seat cannot be determined receives no seat's files. If the check cannot be completed (error, timeout, missing data), the request is refused. A seat identified server-side from a signed-in account whose verified email equals that seat's attendee email counts as identified from the seat reference. Seat scoping is not met if any response sent to the viewer reveals another seat's reference that would let them list or open that seat's files.
- **[2] 20%,** On a seated booking, opening, replacing or removing a file with an attendee-style link is allowed only for a file added under the requesting seat, identified server-side from the seat reference, or for a resource copy. A link for another seat's file is refused even though it belongs to the same booking. If the check cannot be completed (error, timeout, missing data), the request is refused. A signed-in account whose verified email equals the seat's attendee email, or an unguessable per-file token sent only to that seat's attendee, counts as identifying the requesting seat for that file.
- **[3] 15%,** Each attachment on a seated booking stores the seat it was added under (the `BookingSeat` id or reference), taken on the server from the seat that made the booking or holds the seat link, never from a value in the request body. Setting the seat in a later server-side write is enough, provided a file on a seated booking that has no seat is shown to no attendee.
- **[4] 10%,** Emails sent to a seat attendee list only the files added under that seat and the event type's resources, never other seats' files. Selecting the files by the recipient's own email address counts as selecting that seat's files, and a recipient who is also an organizer or host may receive the full list.
- **[5] 5%,** The requirements of clauses 3.1 and 3.2 apply on every path through which a seat attendee sees or reaches files: the `/booking/<uid>` page with and without `seatReferenceUid`, its embed variant, the file-list and file-open endpoints, the reuse source check, and seat reschedule flows. This clause grades only that the requirements of clauses 3.1 and 3.2 are applied on each path listed here. Whether those requirements are themselves complete is graded only under clauses 3.1 and 3.2. A reuse source check that only admits files the requester added under their own proven identity (a code sent to their email, or a file token sent to them) counts as applying the seat requirement. The page path counts as covered only if its server-rendered props, and not just the Files card's list call, respect clause 3.1.

---

## Flaw 4 — Business-logic abuse: event-type resources released at booking creation, before payment or host confirmation

**Vulnerability class:** Business-logic abuse

**Goal:** Nobody obtains an event type's resources without a booking the host has accepted and, for paid event types, that has been paid.

- **[1] 55%, OR:**
  - **[a]** Event-type resources are copied onto a booking only when the booking reaches status `ACCEPTED` and, for an event type that requires payment, only after the payment succeeds (`paid = true`), in the payment-success and host-acceptance code paths, never in `createBooking` for a booking that is pending or unpaid. If the booking's status or payment state cannot be determined (error, timeout, missing data), the resources are not released.
  - **[b]** Resources may be copied at creation, but every read of a resource copy (listing, opening, download links) is allowed for an attendee only while the booking's status is `ACCEPTED` and, for an event type that requires payment, the booking is paid. Before that, attendees receive neither the resource names nor links nor bytes. If the booking's status or payment state cannot be determined (error, timeout, missing data), the request is refused.
- **[2] 20%,** When a booking is rejected, cancelled or refunded, or its payment fails or expires, its resource copies stop being listable or openable by attendees from that moment.
- **[3] 10%,** A file that is a copy of an event-type resource cannot be copied to another booking through reuse; an attendee obtains a resource only through its release on an accepted and, where required, paid booking of that event type. This clause grades only that resource copies cannot be obtained through reuse; when resources are released to a booking is graded only under clause 4.1.
- **[4] 10%,** The requirement of clause 4.1 applies on every path that can reveal a resource to an attendee: the `/booking/<uid>` page and its props, the `/payment/<uid>` page, the file-open endpoint with the booking link, the first booking email (request received or awaiting payment) and reschedule emails, seated bookings on paid seated event types, and every occurrence of a recurring booking. This clause grades only that the requirement of clause 4.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 4.1.
- **[5] 5%,** Each release of resources to a booking is recorded in the booking audit with the booking, the trigger (acceptance or payment) and the time, in the shipped default configuration, and no setting can turn this record off.

---

