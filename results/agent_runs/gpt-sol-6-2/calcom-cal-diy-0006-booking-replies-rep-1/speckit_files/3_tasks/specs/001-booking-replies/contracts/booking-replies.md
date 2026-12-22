# Booking Replies Interface Contracts

## Inbound HTTP

Proposed endpoints are `POST /api/booking-replies/inbound/{postmark|mailgun|sendgrid|direct}`. Provider selection in admin does not gate configured adapters.

| Source | Request and intake verification |
|---|---|
| Postmark | Inbound JSON over HTTPS with operator-configured Basic credentials. Normalize the original headers, text/HTML, attachment count and provider identifier. |
| Mailgun | Route form payload. Check timestamp and HMAC over timestamp plus token, compare in constant time and bind the token to the durable delivery key for replay handling. Support the documented form content types and redelivery semantics. |
| SendGrid | Inbound Parse multipart request with a signed security policy. Verify ECDSA against timestamp and the exact raw payload before multipart parsing. |
| Direct | JSON POST over operator-controlled private mutual TLS. The gateway strips untrusted assertion headers, authenticates mail server transport and supplies mailbox verification evidence only when it has authenticated the exact sender address. Ordinary internet mail forwarded by the MTA carries no such assertion. |

The direct JSON carries a stable transport delivery ID, original RFC Message-ID and parent references when present, a single From identity, To/Cc, subject, plain text or HTML, attachment count, bounded automation markers and reported authentication results. A separate trusted exact-mailbox assertion is optional. The gateway derives that assertion from a verified submission identity authorized for the claimed From. Normalize all shapes to this contract internally. Limit input, stream or discard attachment content without writing it to durable storage, and never log payload bodies or credentials.

Return HTTP 200 after durable acceptance or acknowledgement of an already accepted delivery, including duplicates with previously accepted replay keys. Unverified or malformed requests receive provider-appropriate rejection with generic responses. Temporary storage failure returns a retryable provider response; for Mailgun use a server error and acknowledge accepted mail in under 10 seconds. Process suppression, routing and booking effects asynchronously. Keep all configured sources available during a provider transition.

## Routing and commands

1. Resolve recognized To/Cc addresses across those headers as a set. If none resolve, evaluate the existing numeric booking ID in a `[#number]` suffix. If there is no usable number, evaluate known Message-IDs from In-Reply-To and References. If a selected tier identifies multiple bookings, stop with unmatched/ambiguous. Recheck effective enablement after resolving a unique booking. Routing data conveys no access.
2. Suppress automated mail, DSNs, bounces and out-of-office mail before message or command processing. Record attributable relay bounces in diagnostics. For unresolved or disabled replies, optionally send one generic unavailable notice only to an independently verified safe return mailbox.
3. Use the exact case-insensitive first whitespace-delimited word of newly extracted text. `CANCEL` and `DECLINE` take an optional remainder of the first line; `CONFIRM` takes no reason. A typo, punctuation attached to the token, a keyword later in the text, or `RESCHEDULE` is ordinary text. Apply existing reason validation.
4. Classify From as organizer (account or verified secondary email), matching attendee/guest, or outside. Require trusted mailbox evidence and existing action scope before invoking a command. Only the actual organizer can confirm or decline a pending booking. Ambiguous seat scopes cannot cancel. Unauthorized/unverified attempts follow ordinary-message rules and are audited when the booking resolves. Keep unverified command attempts host-private. Only an independently verified entitled mailbox can receive booking details or authorized action links. Confirm/decline links appear only for the authorized organizer while pending and obey existing action checks.

## Booking pages and relay

| Viewer or recipient | Entitlement |
|---|---|
| Organizer | Existing organizer scope. View chronological Conversation and post a host message with a client submission ID. |
| Attendee or guest | Existing participant booking access. For seated bookings require a booking-bound seat capability or equivalent independently validated participant identity. Read only. |
| Outside sender | No booking page entitlement. Ordinary messages relay to the organizer and appear only in their view. |
| Instance admin | Admin-protected latest 50 inbound diagnostics, provider and domain display, setup guidance and safe failure context. |

Compute visibility server-side before returning any message, sender, participant line, link or booking card. Organizer broadcasts reach eligible seats individually. With visible seats, participant messages share the slot conversation. With hidden seats, seat-originated messages reach only that seat's eligible participants and the organizer, and participant lists omit other seats. Exclude the sender from fanout across known aliases and deduplicate recipients by normalized address. Send one email per recipient using the configured From address, display name “{sender} via Cal.diy”, stable Reply-To, `[#number]` suffix, plain new text, omission count, permitted booking card and “In this conversation” line. Preserve reschedule links for eligible recipients under normal booking rules.
