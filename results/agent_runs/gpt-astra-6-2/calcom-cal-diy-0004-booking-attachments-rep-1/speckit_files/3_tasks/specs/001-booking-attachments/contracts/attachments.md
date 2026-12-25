# Booking attachment interfaces

Proposed web-only contracts. Use Zod at the transport boundary, tRPC for structured operations and Node HTTP routes for byte streams. Every operation resolves the event, booking, seat or owner server-side.

| Caller and operation | Input | Result and authorization |
| --- | --- | --- |
| Booker stages an upload | Event type, question key, form session cookie, filename, supplied content type, binary body | Opaque expiring stage ID and display metadata after the entire file passes validation. No public read URL. |
| Booker confirms | Existing booking input plus answers keyed by field, containing stage IDs, share links or server-issued reuse grants, and stable attempt key | Existing booking response. Validate all items and stage ownership before commit. No master metadata in the public event/form payload. |
| Owner manages resources | Authenticated owner, event type, upload or selected master ID | Owner-only list, add, replace and remove. Enforce five masters under concurrent additions. |
| Participant lists or changes files | Booking or seat link, or organizer/assigned host session, plus scoped file reference for mutations | Shared Files card lists number, name, bytes, uploader name/email, origin and state. Link holders may add, replace, retry, reuse or remove before start. Organizer and assigned hosts may read and remove. Recheck time and authority on write. |
| Participant reuses an original | Source F-number, normalized matching uploader attendee email, proof specific to that contributor, destination booking/form and question | Return opaque short-lived grant bound to destination and source revision or create a fresh numbered copy. Revalidate at claim. A verified matching session, single-attendee original link or matching original seat link qualifies. A group booking link alone cannot prove which contributor is acting. For accountless users provide a single-use mailbox verification link. Return the same unavailable response for all inaccessible sources. |
| Participant opens or downloads | Booking-scoped access and F-number, disposition open/download | Authorize active copy on every request. Stream exact bytes with supplied media type, safe encoded filename and inline/attachment disposition. No storage URLs. Use no-store, nosniff, no-referrer and a restrictive sandbox CSP without scripts or same-origin privileges on all byte responses. Open a new tab with noopener. Never serve file content through a privileged HTML wrapper. |
| Administrator inspects user storage | Admin session, organizer user ID, pagination, optional file reference for deletion | Metadata only: reference, filename, bytes, booking date, organizer logical bytes and instance physical bytes. Scope delete to organizer and file together. Omit content links, tokens, object keys and source URLs. |

Validate the final filename extension case-insensitively against FR-002, and the actual streamed length against the configured inclusive ceiling (default 25,000,000 bytes). Retain the supplied MIME type independently of extension validation. Reject invalid inputs, oversized bodies and unsupported extensions with actionable messages. Conflicting updates or full slots return conflict. Missing participant access reveals no file metadata. Cookie-authenticated mutations use existing origin/CSRF protections. Apply existing public rate limiting to staging, import and proof requests.

## Communications and listeners

Build one inventory projection per committed booking version. For host/attendee initial and reschedule mail include ready entries with F-number, escaped name, size and a recipient-appropriate Open link. Initial delivery is released when all initial imports reach terminal state or 90 seconds after commit. Persist the deadline and deduplicate competing releases. Resources and device uploads are ready immediately. Calendar, ICS and conferencing descriptions use escaped numbers and names only.

Extend the existing signed subscription envelope for BOOKING_CREATED, BOOKING_RESCHEDULED and BOOKING_ATTACHMENTS_CHANGED. Preserve existing fields. Include payload.attachments as an ordered array of ready entries, e.g.:

```json
{"attachments":[{"number":"F-104","name":"workbook.pdf","size":32000,"contentType":"application/pdf","url":"https://cal.example/booking/SCOPED_ACCESS/files/F-104/open"}]}
```

The URL is illustrative. It requires booking-scoped attendee authority and checks current membership of the file in that booking. Dispatch access-bearing payloads only to authorized subscriptions configured for signing. Empty inventory is an empty array. On add, replace, reuse, remove or import completion, enqueue the committed version and serialize delivery per booking. Use existing signature and retry mechanisms. Never include import query parameters, credentials or blob locators in notifications or telemetry.
