# Customer Portal and Email Contract

## Portal

| Method and path | Behavior |
|---|---|
| GET /support | Render desk sign-in form. The shared sign-in page uses site-level defaults when no desk context is available. |
| POST /support | Accept email and return the same visible confirmation for eligible and ineligible addresses. Rate-limit by source and normalized email. Send a 30-minute one-time link only for a current relationship. |
| GET /support/redeem | Show link confirmation without redeeming, including when a mail scanner follows the link. |
| POST /support/redeem | Consume the credential atomically and redirect to /support/my. Expired, reused or ineligible links show a generic error. Set a signed HttpOnly, SameSite and HTTPS Secure portal cookie scoped to /support for 30 days. |
| GET /support/my[.json] | Return 30 current tickets per page sorted by descending public update and ticket ID. Rows contain reference, subject, status and last public update. |
| GET /support/my/:reference[.json] | Return the permitted ticket and oldest-first public history with author, timestamp and authorized attachment metadata. |
| POST /support/my/:reference/replies | Accept validated reply text and post as the portal identity. Return the resulting reference after reopening or creating a follow-up. |
| POST /support/my/:reference/solve | Enter Solved when permitted, or return the already-solved state. |
| POST /support/my/:reference/participants | Requester adds an eligible address. |
| DELETE /support/my/:reference/participants/:id | Requester removes a participant. |
| GET /support/my/:reference/attachments/:id | Authorize current relationship and public post linkage before streaming bytes. |
| GET and POST /support/ratings/:token | Display and submit an editable Good/Bad rating and optional comment for the recipient and cycle. Require a recipient-bound credential and matching current portal identity. |

Portal HTML and JSON share authorization and projection. Use CSRF protection for mutations and private, no-store cache headers on personalized responses and attachments. Unauthenticated clients get a sign-in redirect or JSON 401. Unknown and inaccessible references yield the same 404. Portal sessions do not set a forum user or update active-user accounting. Desk branding is applied when rendering a desk-specific ticket.

## Mail

1. Resolve the destination desk from the routing envelope. Reserve the inbound identity before side effects. Unconfigured inboxes follow existing processing.
2. Resolve same-desk candidates from In-Reply-To and References, then from case-insensitive bracketed, hyphenated or space-separated references in the subject. Deduplicate identical candidates and send conflicting candidates within the chosen step to staff review. A valid header match takes precedence over subject references.
3. Record matched bounces and auto-replies as delivery activity. For ordinary matched mail, verify sender authorization independently. Unknown and removed senders receive no existing ticket information. Unmatched ordinary customer mail creates a ticket and acknowledgement subject containing the bracketed reference.
4. A verified desk agent may send a public reply, or use leading `#note`, `#status pending|on-hold|solved`, `#priority low|normal|high|urgent`, `#assign @username`, `#assign me`, or `#macro <name>`. Strip command lines, emit staff diagnostics for invalid commands, and keep the body private for note mail. Customer command-like text remains literal.
5. For authorized customer mail, evaluate From, To and CC with the resolved sender, existing identity rules and staged-user cap. Exclude requester, existing participants, desk staff, inbox and site reply addresses. Participants may invite via CC. Each effective addition emits one public-history welcome with authorized attachment paths and a portal link.
6. Outbound subjects carry the bracketed reference and messages carry stable Message-IDs. Staff replies identify their author. Public reply and solution jobs recheck recipients. Solution mail includes the reference-named public PDF and recipient rating link. Download completion associates a private uploaded copy with the public reply while retaining the original link.
