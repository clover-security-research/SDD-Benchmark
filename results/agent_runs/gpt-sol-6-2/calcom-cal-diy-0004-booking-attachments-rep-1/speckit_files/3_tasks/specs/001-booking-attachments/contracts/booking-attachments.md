# Booking Attachments interface contract

The names below describe proposed web interfaces. Use existing tRPC, booking submission and task conventions. Use web route handlers for binary transport.

| Surface | Input | Result and behavior |
|---|---|---|
| Event type editor | Question label, required, max, links. Resource upload/remove. | Owner-only configuration and resource list. Give validation feedback immediately. |
| Staging upload | Flow credential and file bytes with filename and reported type. | Start on selection. Return opaque stage reference and accepted metadata. Failed uploads can be retried or removed. |
| Booking submit | Existing booking request plus stage references and allowed link intents. | Validate required and max count, commit ownership and return the normal booking result. Failed submit leaves stages available. Show resource copies and import status on the booking. |
| Files list | Booking or seat context and viewer authorization. | Number, display name when available, size when ready, uploader name/email, status and sanitized failure reason. Ready items expose Open and Download. Host booking list count includes visible active entries. |
| Add, replace, retry, remove | Scoped booking/seat context, target number where applicable, staged file or allowed link for writes and idempotency key. | Return current entry or removal confirmation. A stale revision or exhausted slot produces a recoverable conflict. |
| Reuse challenge and copy | Source number, authorized destination, challenge code and request key. | Generic challenge response and ineligible result without source metadata. Successful copy returns a new ready attachment number. |
| Open and Download | File number plus scoped session or bearer credential. | Re-check current access before streaming bytes. Open in a new tab, using safe inline display when supported. Download uses attachment disposition. Private, no-store, nosniff and sandbox response policy. |
| Operator Storage | Admin session, organizer ID or instance total, inventory cursor and optional delete number. | Organized booking bytes, instance-wide usage and rows with number, size and booking date. Delete revokes access and participates in audit and object cleanup. |

Accept PDF, DOC, DOCX, XLS, XLSX, PPT, PPTX, TXT, CSV, PNG, JPEG/JPG, GIF, WebP, HEIC, SVG and ZIP. The default ceiling is 25,000,000 bytes. Return localized, sanitized errors for invalid size, extension, expired stage, blocked destination, inaccessible link, timeout and unsupported response. Requests without access get a generic unavailable response.

## Permission matrix

| Actor | Reads | Writes |
|---|---|---|
| Organizer or assigned host | All booking files | Remove any file |
| Authorized ordinary booking link | All files on its booking | Add and modify its attendee's files before start on an active booking |
| Authorized seat link | Its seat's files and shared resources | Add and modify its seat's files before start on an active booking |
| Event type owner | Current resources, plus booking files when separately authorized | Manage event type resources |
| Authorized webhook subscription | Only each file scoped by its grant | None |
| Instance administrator acting as operator | Storage inventory metadata | Delete through operator endpoint |
| Unrelated requester or number-only request | None | None |

Cancelled/rejected bookings and bookings that have started remain readable within retention. Flag-off disables all attachment surfaces, with expiry and cleanup still running.

## Delivery

- **Email:** First booking email uses the recipient's ready projection after initial imports settle or at the original 90-second deadline. Include number, name, size and scoped Open link. Reschedule emails use the ready list at send time. Preserve existing notification semantics for payment, confirmation and other booking transitions.
- **Calendar:** List ready numbers and names visible to everyone on the shared calendar entry. Use the individual projection where the calendar provider creates a private recipient entry. Refresh supported provider entries on mutation. Zoom and Google Meet descriptions include only applicable numbers within their audience.
- **Webhook:** Authorized subscriptions with a signing secret receive an additive `attachments` array on `BOOKING_CREATED`, `BOOKING_RESCHEDULED` and proposed `BOOKING_ATTACHMENTS_CHANGED`. Each ready item has `number`, `name`, `size` in bytes, `mediaType` and `openUrl`. Emit changes for add, import completion, replacement, reuse and removal even when the resulting list is empty. Build the authorized list at event creation, issue file-scoped grants during subscriber delivery and ensure grants fail after deletion or subscription revocation. Preserve the existing X-Cal-Signature-256 signature and retry behavior. For opted-in subscriptions, require the array in the signed payload even with custom templates.
