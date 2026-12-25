# Web and delivery contracts

All interfaces are proposed for the web application. Validate inputs with Zod. Gate every read, write, worker and distribution at execution. When disabled omit fields and file UI, reject file requests and continue expiration. Never log bearer material.

## Collection and management

- Event editor exposes the [question settings](../data-model.md) and owner-only Resources list, upload, replace and remove. Public configuration returns only questions. Recheck ownership on every operation.
- POST /api/booking-attachments/uploads streams one file with event type, question ID and server-issued flow proof. Bind opaque proof to the browser flow, support embedded bookers, rate-limit by flow and IP. Return 201 with temporary handle, name and bytes after completion. Use the same streaming validator for authenticated resource and booking mutations. Reject missing name or unsupported extension (422), excess bytes (413), stale or full scope (409). Show localized reasons and retry. Disable confirmation during local transfers.
- Booking create accepts optional attachments grouped by question ID with upload handles, link URLs or reuse grants and submission ID. Validate required and count rules server-side. Keep this envelope out of responses, notes, analytics and generic booking answers. Return the usual booking or seat link after commit.
- Proposed attachments tRPC procedures list, add, replace, remove and retry accept scoped booking proof, question for additions, opaque file ID and expected version for edits. Use an upload handle, accepted URL or reuse grant as appropriate. Poll pending rows with backoff. Return state, ID, version, permitted actions and ready metadata including contributor name/email. Failed rows show “Couldn't fetch”, optional HTTP status and allowlisted message. Failed replacements show correction controls alongside the previous ready version.
- requestReuseCode sends a rate-limited challenge to the destination attendee without looking up the number. verifyReuseCode issues a single-use ten-minute grant after proof. At consumption require the same normalized destination attendee and source uploader email, earlier live ready attendee file on this instance and editable destination. Return identical unavailable responses for all source denials.
- GET /api/booking-attachments/{id}/open or /download requires scoped proof or authenticated host. Resolve membership and live version on every request. Return generic 404 for missing or unauthorized files. Stream original bytes with safe encoded Content-Disposition filename, no-store, nosniff and no-referrer. Open in a new tab with reported type for safe previews, restrictive sandbox CSP denying scripts, forms and network, and attachment disposition for unsafe or unsupported types including HEIC. Never serve executable markup inline. Count successful resource downloads.

## Authorization matrix

| Principal | Visibility | Changes |
| --- | --- | --- |
| Ordinary link holder | Entire booking | Question files before start while active |
| Seat reference holder | Own seat and session resources | Own question files under same time rules |
| Seated session UID alone | None | None |
| Signed-in organizer or assigned event host | Whole session | Remove any file even after start |
| Nonparticipant admin | Storage summary only | Delete by scoped ID |
| Approved integration | Delegated booking or seat ready list | Read only |

Admin Storage returns instanceBytes, organizerBookingBytes and paginated rows with deletion ID, number, filename, bytes and booking date. Check real admin session. Reject impersonated access, including minting or retrieving links via notices, previews, logs and resends. Do not expose file grants in admin responses.

## Recipient projections

Build fresh projections per recipient at send time. Scope Open links to file and recipient with revocable opaque grants, expiring by retention and checked against current entitlement. Ordinary booking links remain shareable. Never place a host-wide grant in a seat message.

- First attendee and host emails including payment/approval pending and reschedule emails show number, escaped filename, bytes and Open for ready rows. Calendar descriptions use numbers and names only, intersect visibility across recipients for shared events. Zoom and Google Meet use numbers only. Refresh descriptions after changes.
- Extend signed BOOKING_CREATED, BOOKING_RESCHEDULED and BOOKING_ATTACHMENTS_CHANGED payloads with an attachments array. Each element carries number (F-1042), name (string), size (integer bytes), contentType (reported string or null) and openUrl (absolute HTTPS in production). Sign final serialized body using existing signer. Emit current full scoped list including [] after last removal. Trigger changes on committed additions, reuse, successful imports, replacements and removals. Deduplicate retries by operation and subscription. Omit attachment data for unapproved or unsigned subscriptions and suppress change events for them.
