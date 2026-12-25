# Booking Replies interfaces

All names below are proposed. Keep configuration server-side and redact request headers, route tokens, payloads and links from logs.

## Mail ingress

POST /api/booking-replies/{source} accepts only these independently enabled adapters. BOOKING_REPLIES_PROVIDER selects instructions only. BOOKING_REPLIES_DOMAIN and BOOKING_REPLIES_ENABLED control operation.

| Source | Setup and input |
|---|---|
| postmark | Configure inbound webhook with dedicated HTTPS Basic credentials. Map JSON FromFull, ToFull, CcFull, Subject, Headers, TextBody, HtmlBody and Attachments count. |
| mailgun | Configure receiving route to forward parsed form fields and message-headers. Verify timestamp, token and signature with configured signing key, enforce freshness and replay protection with idempotent redelivery. |
| sendgrid | Configure Inbound Parse with parsed multipart delivery and dedicated HTTPS Basic credentials at ingress. Read from, to, cc, headers, subject, text, html and attachment count. |
| direct | Pipe Postfix or Exim stdin through scripts/booking-replies.py with only the private endpoint URL. Parse RFC mail into normalized JSON. Restrict listener to operator MTA via private network and proxy ACL, deny public access regardless of forwarding headers. Exit temporary failure on network or retryable response. |

Require one valid From mailbox. Normalize original Message-ID, In-Reply-To, Date, authentication reports and automation headers across adapters. Bound request size and parsing time, discard attachment bytes immediately. Reject invalid credentials with 401/403, malformed input with 400 and oversized input with 413. Return 200 after durable enqueue or recognized duplicate, target two seconds and always below both provider timeout and ten seconds. On storage outage return 503 before deadline. No booking data in responses.

## Processing and outbound behavior

1. Ignore automated submissions, vacation indicators, list robots, null return paths and delivery reports before notices. Correlate verified bounce reports to outbound IDs for metrics only.
2. Inspect all configured-domain To/Cc reply addresses. Explicit unknown or malformed token, conflicting destinations or ambiguous references fail closed. Bare reply address permits fallback to terminal [#number], then original In-Reply-To when neither token nor number exists. Never fall through an explicit failed match. Unmatched or disabled mail gets one generic “This address no longer accepts replies” notice without card or reply routing.
3. Match normalized mailbox to owner primary or verified secondary first, then current attendee, guest or occupied seat, else outside. Preserve reported authentication for diagnosis only. Render claimed email authors as such. Send private information solely to independently resolved authorized recipients.
4. Prefer text, otherwise extract inert HTML text preserving lines and removing quote blocks, scripts and styles. Strip reply chains and signatures before parsing. Cap at 10,000 Unicode characters with visible truncation and localized omission count. Ignore empty text without attachments. Attachment-only mail is a message. Escape all rendered content.
5. Only exact case-insensitive first whitespace token CANCEL, DECLINE or CONFIRM is actionable. Use trimmed first-line remainder for cancel/decline. Treat yes, reschedule and all other words as messages. One insertion, deletion, substitution or adjacent transposition from a keyword adds a private spelling hint only.
6. Role forbidden → normal message plus private explanation. Outside → host-only message and generic guidance. Invalid state, ended or unmet requirements → private explanation only. Eligible but unproven → send generic continuation to recorded address. GET opens existing authorized control without mutation. POST requires existing action proof and matching operation. Pending owner alone can confirm/decline. Cancel scope follows existing button including required reason, timing, payment and exact live seat. Missing or invalid seat never broadens access. Only authorized pending owners see decision controls. Show a failure card only within proven access. Record every matched command in history and successful actions in Conversation.
7. Keep sender mailbox and transport. Set Reply-To reply+<token>@<domain> and exactly one trailing [#Booking.id] on enabled requests, confirmations, reminders, reschedules, cancellations and relays for all roles. Restore original mail behavior when disabled. Separate envelope and To per distinct current mailbox, no shared headers, exclude writer and all host aliases for host posts. Outside writers never join the roster.
8. Relay shows permitted name or role via Cal.diy, new text, booking title, time, location, recipient-only actions including permitted rescheduling and “In this conversation” with visible names/emails including author. Replace hidden peers with roles across headers, body, roster and history. Host sees outside address. Never quote another recipient's card.

## Web and operations

- viewer.bookings.conversation({uid, seatReferenceUid?, cursor?}) returns chronological projected entries, visible total, next cursor, audience warning and canPost. Use current booking-page proof or authenticated host access on each call. Anonymous participants use existing authorized booking links. A shared link alone cannot confer personal seat rights. Deny invalid access without counts. Disable shared caching.
- viewer.bookings.postReply({uid, requestId, text}) requires authenticated owning host, current access and all gates. Accept 1–10,000 nonblank characters as a literal message and return projected entry including limit status. Disabled reads remain available. Warn group writers in composer and reply-enabled email that text reaches the session, including when identities are hidden.
- Persist “Let people reply to booking emails” through General and “Booking Replies” through event-type Advanced using existing authorized updates. Host off overrides event on.
- Admin-only page and procedure return selected guide, domain, redacted setup and newest 50 receipts with actual source, time, sender, masked destinations, sanitized subject, auth summary, match, status and safe error. No message bodies or credentials.
- Admin metrics use UTC windows. For bookings created in window report percentage with a human reply and human replies per 100 bookings through cutoff. Divide successful email-origin cancellations and confirmations by all corresponding successful actions in window, counting seat actions consistently. Report token, number, reference and unmatched shares among distinct human inbound operations, hourly receipts by source, final failures, accepted relay sends and correlated bounces. Show unavailable for zero denominators. Exclude duplicates and automation from engagement.
