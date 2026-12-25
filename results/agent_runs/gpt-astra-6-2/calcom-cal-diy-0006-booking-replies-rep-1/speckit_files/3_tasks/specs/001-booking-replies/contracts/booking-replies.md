# Booking Replies interface contracts

## Inbound HTTP

Proposed Node route: POST /api/booking-replies/inbound/{source}. The path selects the codec and configured credential. It must agree with the authenticated source. The preferred provider in admin settings only selects the displayed setup. All enabled adapters return 200 for durable acceptance or an already accepted retry, 400 for malformed input, 413 for oversize input, 401/403 for unauthorized delivery, and 503 for transient storage failure. No response contains a matched booking. Preserve raw bytes for credentials that require them.

| Source | Request and setup displayed to the operator |
|---|---|
| postmark | Point the inbound domain at the Postmark inbound stream and configure its HTTPS JSON webhook with per-source Basic credentials. Read OriginalRecipient, To/Cc, From, Headers, text/HTML and attachment metadata. Use original RFC headers for threading. |
| mailgun | Set receiving MX records and a recipient route forwarding to the Mailgun adapter. Accept form-urlencoded and multipart. Verify the configured webhook signing key with timestamp/token/signature, check freshness and recognize authenticated retries. Read recipient, message-headers and body fields. |
| sendgrid | Configure Inbound Parse hostname, MX and multipart destination URL. Apply its signed security policy and validate the original request with the configured public key before interpreting fields. Read envelope, headers, text/HTML and attachments. |
| direct | Route the reply domain in Postfix transport/pipe or Exim router/pipe to a local forwarder. POST unchanged RFC 5322 bytes as message/rfc822 to the operator's private endpoint. Preserve original envelope recipient via trusted MTA metadata, including Bcc deliveries. Return temporary MTA failure on 503/network errors. Restrict access at the listener/proxy to the operator's MTA, with no public fallback or shared application secret. Only the URL is needed by the forwarder. |

Ignore bounces, null envelope sender, delivery reports, out-of-office responses, X-Autoreply and Auto-Submitted values other than “no” before notices or routing. Record ignored/bounce outcomes. Match configured-domain tokens in envelope/To/Cc, else the terminal subject number, else In-Reply-To/References across both directions. Reject explicit unknown tokens, conflicting booking evidence, multiple candidates, missing matches and disabled destinations. Send the claimed sender only “This address no longer accepts replies”. Empty stripped mail is ignored. Attachment-only mail creates a count notice.

## Commands and delivery

Parse only the first whitespace-delimited word of new content, case-insensitively. CANCEL and DECLINE take the remainder of that line as reason. CONFIRM and DECLINE require the verified booking host and a pending request. CANCEL requires the existing actor-specific cancellation scope. Enforce current end time, status, deadline, reason and seat checks. “yes”, “cancelled” and “reschedule” remain messages. An uncertain command sends a generic confirmation to the recorded mailbox, without controls in mail to the unverified origin. Complete it only after an explicit confirmation POST or an authorized booking action. GET must be safe for email scanners. Disallowed commands remain ordinary audience-scoped messages and receive a private explanation. Record failed and successful results. Project successful actions into Conversation and send the ordinary booking notices once.

Each relay has a single To address. From is “<sender name> via Cal.diy” at the configured sender mailbox. Reply-To is the booking address and the subject ends in [#<Booking.id>]. Render only new text and omission count, then the recipient's title, time, location, allowed links and visible “In this conversation” roster. Escape untrusted display fields and text. Exclude the sender, including known aliases, and deduplicate recipients. An outside sender's contribution goes only to the actual host. Explanations to outside addresses have no card or controls. Send private details only to recorded destinations with current access.

## Application procedures and pages

| Proposed operation | Input and authorization | Result |
|---|---|---|
| conversation.list | Booking/seat locator, optional cursor, authenticated viewer or recipient-bound session. Resolve entitlement on server, including on later pages. | Chronological visible entries, sender display, command/delivery outcome and next cursor. Stable order (createdAt, id). Counts in Bookings use the identical predicate. |
| conversation.post | Actual host session, booking, nonempty text up to 10,000 characters, client request ID, explicit slot announcement or private seat destination where applicable. | Idempotent entry and queued recipient work. Private answer defaults to the originating private audience. |
| conversation.verify | Booking locator, challenge and explicit confirmation. Bind to intended participant/seat and purpose, rate-limit issues and attempts. | Narrow participant session or one consumed command. Generic response for invalid or expired proof. |
| Settings → General / Event Type → Advanced | Existing authenticated user or authorized event editor updates its boolean. | “Let people reply to booking emails” / “Booking Replies”, both default on. Read current settings during outgoing and inbound processing. |
| Settings → Admin → Booking Replies | Instance admin in page and server procedure. | Selected provider, inbound domain, setup for each adapter, latest 50 receipts newest first with actual source, status, method, attempts and sanitized error. Exclude secrets, bodies and live reply tokens. |

Historical and live reads intersect the entry's original audience with current booking/seat access. A shared booking URL yields no private conversation until recipient-specific access is established. Hidden-seat announcements have individual deliveries and rosters. Private exchanges include only the host and that seat. Visibility changes can narrow past access but cannot expand a private audience. Never return hidden rows to the browser for client-side filtering.
