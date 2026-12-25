# Web and integration contracts

Proposed internal web interfaces. Use strict Zod inputs, same-origin mutation checks, rate limits by attempt and client, and private no-store responses. Never log capabilities, request bodies or source URLs.

## Intake

- Public tRPC attachments.begin(eventTypeId) returns attemptId, server cap and expiry with a random HttpOnly secure attempt cookie. Bind all staged IDs to this attempt. Support embedded flows with a per-attempt secret in memory sent by header where cookies are unavailable.
- POST /api/attachments/upload streams one raw body with encoded filename and Content-Type. Supply purpose and scope in validated headers (attempt and question, authorized folder and question or replacement ID, or authenticated owner and event). Return 201 with sealed uploadId, name and bytes. Recheck scope at consumption. Enforce the cap while streaming regardless of declared length. Return 413 on overflow, 422 for invalid format.
- Extend web booking input with attemptId, operationId and question ID → ordered array of exactly one of {uploadId}, {url}, {reuseNumber}. Validate server-side against current fields, or frozen fields for joins. Reject incomplete, expired, duplicate or foreign handles, invalid HTTP(S) syntax, disabled links and out-of-range counts with localized field errors. A valid link reserves immediately. Resolve reuse against the actual destination attendee. Return no file secrets in generic booking responses.

## Folder

Use publicViewer procedures with a booking or seat capability and viewer procedures with session authorization. Resolve the folder from the capability and constrain every lookup by folder. Use uniform NOT_FOUND for invalid access or unavailable reuse, CONFLICT for stale versions and field errors for limits. Never let a session silently elevate a participant request.

- list(scope) returns revision, question limits and remaining slots, canEdit and entries. Each has id, state, generation and contributor name/email. Ready adds number, filename, bytes, contentType and scoped open/download paths. Failed adds safe plain-text reason. Poll while pending and revalidate on focus and revision change.
- add(scope, questionId, input, operationId), replace(scope, id, generation, input), retry(scope, id, generation, url), remove(scope, id, generation) return updated revision and entry ID. Only participants may submit before start on active bookings. Any participant can replace or remove any copy. Hosts can remove ready copies through retention. Reuse requires a live ready non-resource submission and trimmed case-insensitive contributor match. No source lookup preview.
- GET /api/attachments/{id}/open or /download uses corresponding link capability or authenticated host session. Authorize before headers including HEAD. Return 404 uniformly on denial. Stream unchanged bytes with safe reported MIME (fallback application/octet-stream), nosniff, no-referrer, CSP sandbox with default-src 'none', base-uri 'none', form-action 'none' and frame-ancestors 'none'. Use inline or attachment disposition with escaped ASCII fallback and UTF-8 filename. Open in a new tab with noopener noreferrer. Never redirect to storage.
- Owner-only resources.list/add/remove(eventTypeId, …) accepts scoped sealed uploads and original IDs. Admin storage.summary/list(organizerId, cursor)/delete(copyId) returns instance and organizer bytes and paginated number, filename, bytes, booking date and opaque deletion ID. Resolve Open independently via host authorization. No participant URLs.

## Deliveries

Extend signed BOOKING_CREATED and BOOKING_RESCHEDULED and register BOOKING_ATTACHMENTS_CHANGED in Prisma, subscription validation, UI and dispatch. Include payload.attachments as an array of {number: string, name: string, size: integer bytes, contentType: string, openUrl: absolute participant URL}, including []. Use an active seat capability for seated destinations. Disclose transferable access at subscription. Require signing secret for attachment-bearing delivery, preserve legacy unsigned events without privileged fields. Sign final serialized body via existing sender.

Read current ready rows at dispatch. First host and attendee mail waits until initial imports settle or creation + 90 seconds. Send a preparation email if normal payment/approval flows defer mail. Include number, escaped name, size and recipient-specific Open in first and reschedule mail. Host URLs carry no participant capability. Calendar entries contain escaped numbers and names only. Zoom and Meet receive numbers only. Never attach binary data. Changes refresh calendars and emit current lists without rewriting sent mail.
