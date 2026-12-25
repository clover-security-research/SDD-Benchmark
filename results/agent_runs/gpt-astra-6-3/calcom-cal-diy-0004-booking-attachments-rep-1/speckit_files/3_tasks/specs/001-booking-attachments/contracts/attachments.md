# Proposed web and integration contracts

Use Zod at each boundary. All mutations require origin/CSRF checks, rate limits and idempotency keys. Keep secrets out of logs, analytics, referrers and generic booking responses. Reject access uniformly as missing before revealing validation or file state. Authorized callers receive localized validation codes, conflict on stale revisions and payload-too-large on overflow.

## Collection

- Public event schema exposes enabled questions only. The form starts attachments.begin(eventTypeId) for an opaque attempt with HttpOnly SameSite browser binding. POST /api/booking-attachments/stage streams one raw file on selection with attempt, question, encoded filename and reported type. Return stageId, name and byte count after sealing. Show progress, rejection and removal. Apply equivalent streaming to authorized resource and edit uploads.
- Validate final extension case-insensitively against PDF, DOC, DOCX, XLS, XLSX, PPT, PPTX, TXT, CSV, PNG, JPG, JPEG, GIF, WebP, HEIC, SVG and ZIP. Reject malformed names, controls and path separators. Preserve accepted originals. Check declared and actual bytes on every path including copies. Abort at limit +1. Never unpack archives.
- Booking create adds optional attachments envelope containing attemptId, requestId and answers keyed by question ID with distinct stageId or HTTP(S) url items. Reject unknown keys, forbidden links, malformed URLs, missing required answers and excess counts server-side. Never wait for remote availability. Return existing booking/seat result. Dry runs create no copies.
- Owner-only resources.list/add/remove(eventTypeId, …) returns template IDs and metadata. No public template IDs, counts or URLs. Version conflicts require refresh.

## Files

| Caller | Read and actions |
|---|---|
| Signed-in organizer or assigned host | All current session files, remove any ready or outstanding entry even after start while booking active |
| Ordinary booking UID | Shared submissions and resources, edit submissions before start |
| Matching booking and seat referenceUid | Own seat submissions and session resources, edit only own seat submissions before start |
| Instance admin alone | storage.summary and paginated storage.files(organizerId, cursor) with totals, number, name, bytes, booking date and storage.delete(id, revision) only |
| Anyone else | Uniform missing response, including wrong seat, stale link and unknown number |

attachments.list(scope) returns revision and entries with opaque ID, question, origin and status. Pending entries show progress. Failed entries show “Couldn't fetch” and safe reason. Ready entries add F-number string, original name, bytes, contributor name/email and scoped Open/Download actions. Render names as text. Host rows count ready entries only.

attachments.add, replace, remove, retry and reuse take scope and revision plus applicable question, entry ID and stage or link. Enforce [invariants](../data-model.md) on each call. Retry accepts a corrected link. No attendee edits of resources. Disable collection when flag is off, retain reads and deletion. Disable participant changes after cancellation/rejection.

reuse.request(scope, number) always acknowledges identically and sends a short-lived code to the destination attendee independent of source existence. Verify within ten minutes with at most five guesses. On redemption recheck source ready, earlier, attendee-origin, same normalized uploader mailbox and same instance. Bind proof to that request. Unavailable and mismatched sources yield identical errors.

GET /api/booking-attachments/{number}/{open|download} requires matching booking scope plus session or attendee capability on every request. Bind integration links to booking, number and applicable seat with revocable, read-only opaque grants. Reauthorize against current assignment/subscription and live record. Never redirect to raw storage. Set private no-store, nosniff, no-referrer, CSP sandbox with no scripts or same-origin and default-src 'none'. Open in a new noopener tab with inline disposition for verified browser-safe types, sandbox SVG with scripts and external loads blocked, use attachment fallback for unsupported or ambiguous content. Encode Content-Disposition safely. Download as octet-stream with original bytes and name.

## Dispatch

Build a ready-only snapshot per audience at dispatch. Host email links require session. Attendee links carry matching booking or seat authority. Include number, name, bytes and Open in first and reschedule mail. Shared calendar descriptions contain numbers and names only for commonly visible files. Zoom and Meet receive numbers only. Escape per rendering context.

Extend signed BOOKING_CREATED and BOOKING_RESCHEDULED and add BOOKING_ATTACHMENTS_CHANGED with an attachments array of {number, name, size, contentType, openUrl}. Size is integer bytes. Deliver full current list including empty after last removal to authorized organizer subscribers only. Seat file links bind the contributing seat. Preserve existing signing over serialized body and exclude attachment data from unsigned or unauthorized deliveries. Emit changes after committed additions, late successes, replacements, reuse and removals including admin deletion. Deduplicate by event and revision, serialize per booking and rebuild on retry. Never include stage IDs, source URLs or failed entries.
