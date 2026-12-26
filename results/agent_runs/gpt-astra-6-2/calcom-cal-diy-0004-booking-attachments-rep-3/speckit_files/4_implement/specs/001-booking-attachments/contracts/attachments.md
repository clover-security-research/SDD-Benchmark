# Booking attachment interfaces

These proposed operations are internal Cal.diy web contracts. Use opaque handles on the wire and decimal strings for file numbers. Scope each lookup to the authorized event, booking or submission before returning metadata.

| Caller and operation | Input | Result and constraints |
|---|---|---|
| Owner configures question or resource | Event type id, question settings or bounded file stream | Validate owner for resource changes. Return owner-only inventory. Public form exposes question settings and shared-seat audience notice only. |
| Booker opens submission and stages | Event type, question id, file name/type and binary body | Bind to server-issued submission secret. Start on selection, show progress, retry failures. Return opaque completed-stage id, name and measured size. Recheck settings on confirmation. |
| Booker confirms | Existing booking payload plus submission proof, idempotency key and question → ordered stage ids/share links | Validate required/count/link rules and authorize all stage ids together. Pending imports count immediately. Public booking responses contain no source URLs, resource ids or object keys. |
| Booking/seat link holder lists | Existing authorized booking or seat link | Shared folder rows with number, name, size, contributor name/email, status and question. Pending/failed rows may lack filename/size and expose no byte route. Show safe diagnostic/status and “Couldn’t fetch” on failure. |
| Link holder adds, replaces, corrects, retries or removes | Booking/seat link, question or scoped file number, operation id, version, new file handle or permitted URL when applicable | Add against caller's allocation. Preserve original allocation, contributor and number for replacement. Audit modifying actor separately. Before start only, including for resource-copy edits. Editing a failed link can supply a corrected URL. |
| Link holder requests reuse then redeems | Destination link, question, earlier number, then expiring single-use emailed proof | Same generic acknowledgement for missing, wrong-owner and eligible source. Only send proof to matching recorded destination mailbox. On redemption recheck live source and allowance, then create a fresh numbered copy. No preview or source metadata before proof. |
| Organizer/assigned host | Authenticated booking id, optionally file number | List, open, download, remove. List queries project a count and show paperclip only when positive. Host deletion may occur after start. |
| Instance admin | Authenticated target user id, page cursor, deletion by number scoped to organizer | Return organizer total, instance total, paginated number/name/size/booking-date rows. Recheck organizer scope on delete. Response and page omit booking uid, seat reference, blob key and content links. |

### Bytes and errors

Open and Download resolve the booking capability or authorized host session and file number together on every request. Return original bytes, supplied content type and a safely encoded filename. Download sets attachment disposition. Open uses inline disposition in a new tab with opener isolation. Stream through a response with a restrictive sandbox CSP (opaque origin, scripts/forms/network disabled), nosniff, private/no-store caching and no referrer. Verify active SVG isolation in supported browsers. If a format cannot be displayed safely, offer Download. Keep all object keys and provider credentials server-side.

At each write enforce case-insensitive final filename extension from FR-002 and the inclusive configured byte ceiling. Map ErrorWithCode to field-specific validation errors, payload-too-large, stale/conflict or scoped missing-file responses. Rate-limit anonymous staging and reuse requests, expire abandoned submissions and protect browser session mutations against cross-site requests. Filter import diagnostics for secrets and render as bounded text. Public handlers never accept a contributor identity or an organizer id as proof of authority.

### Downstream projections

- Initial and reschedule mail to host and attendee includes number, name, measured size and booking-authorized Open URL for each ready file. Snapshot at dispatch and use the recipient's existing booking/seat access flow. A late seat receives the current resources.
- Calendar and conferencing descriptions append number/name lines while preserving existing description text. Escape for each output format.
- Signed BOOKING_CREATED, BOOKING_RESCHEDULED and BOOKING_ATTACHMENTS_CHANGED payloads carry `attachments: Array<{ number: string, name: string, size: number, contentType: string | null, url: string }>`. Size is bytes. URLs enforce attendee-style booking scope on access. Emit the current ready set, including an empty array. Publish change intents for addition, replacement, removal, reuse and import completion. Keep ordinary unsigned booking notifications free of attachment links.
- Operator configuration selects database (default) or S3, with private bucket, region, endpoint, server-side credentials and a positive byte limit (default 26214400). Validate settings at startup. Both adapters implement staged write, bounded read and idempotent delete. Persist backend location with each blob.
