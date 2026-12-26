# Booking Replies interfaces

Names below describe proposed integration contracts. All network inputs are bounded and validated before enqueue. Keep raw headers, credentials, verification URLs and bodies out of application and task logs.

## Inbound delivery

| Source | Proposed ingress | Trust and normalization |
|---|---|---|
| Postmark | POST /api/inbound-email/postmark, JSON | Require configured HTTPS Basic credentials. Map FromFull, ToFull/CcFull, Subject, TextBody/HtmlBody, headers and attachment count. |
| Mailgun | POST /api/inbound-email/mailgun, form | Verify configured Mailgun signing key, timestamp and signature with replay handling compatible with authenticated retries. Map sender headers, body-plain/body-html, message-headers and attachment fields. |
| SendGrid Inbound Parse | POST /api/inbound-email/sendgrid, multipart | Require configured HTTPS webhook authentication at this route (dedicated Basic credentials in the configured destination URL). Read headers, from, to, Cc, subject, text/html and attachments. |
| Postfix or Exim | Local booking-replies ingest command, RFC 5322 bytes on stdin | Configure mail transport pipe under a restricted OS account into a permission-limited local worker/socket. Use kernel/OS access control. Accept no direct-provider override at public routes. Exit 0 only after durable acceptance, temporary failure for unavailable storage. |

For hosted requests return 202 with opaque receipt ID on durable acceptance including authenticated repeats, 401/403 on failed authentication, 400/413 on malformed/oversized envelope and 503 when durability is unavailable. Acknowledge within ten seconds. Discard attachment bytes as early as possible. Preserve actual adapter and reported SPF/DKIM/DMARC results. Ignore auto-submitted, out-of-office and delivery-status mail before any response. Correlate known DSNs for bounce metrics without generating a reply.

1. Examine local-domain reply tokens in To and Cc. An unknown explicit token, multiple booking matches or conflict among supplied identifiers yields unmatched. Otherwise use token, subject suffix [#number], then In-Reply-To. An unknown reference never overrides a known conflict. Store selected route or unmatched. Disabled and unmatched send exactly one plain notice per logical delivery: “This address no longer accepts replies”.
2. Prefer text/plain, convert HTML-only mail to visible text with quote boundaries, remove history and signatures before parsing. Trim to 10,000 Unicode characters, then append localized omitted-attachment count. Ignore empty text with no attachments. Recognize CANCEL, CONFIRM or DECLINE only as the first whitespace-delimited word, case-insensitively. Use remaining first-line text as cancellation/decline reason.
3. Determine role using owner primary or verified secondary email, registration, guest and seat records. Treat other addresses as outside. An unauthorized command follows normal message rules plus a separate explanation. Inapplicable commands record the result and explain within proven access. Explanations to an unverified sender contain no private booking data or controls.
4. An otherwise eligible command creates a short-lived verification sent only to the entitled stored address. GET shows the intent; one explicit confirmation POST consumes it once. Bind the digest to booking, seat, command, reason, actor and expiry. Recheck all four enablement gates, current entitlement, state, reason and timing on consume. Show success in Conversation and use existing lifecycle notifications. Refused/stale attempts are visible to the host in history.

## Conversation and settings

| Proposed operation | Input and capability | Result |
|---|---|---|
| conversation.list | Booking UID or existing seat reference, keyset cursor, capped limit. Resolve host session or existing public booking-page capability server-side. | Chronological authorized entries, scoped total and cursor. Apply predicate before counting and pagination. |
| conversation.post | Owner session, booking UID, plain text (1–10,000 characters), optional parent entry ID, client idempotency key. | Persist and return one entry. Retries return the same entry; reject key reuse with different content. Validate parent belongs to booking and author can address its audience. |
| Settings read/write | Authenticated profile preference; event-type editor with existing edit rights; instance admin alone selects provider. | Return preference, effective enablement and provider-specific instructions as appropriate. Never return credential values. |
| admin.receipts | Instance administrator, newest 50 ordered by time then ID. | Receipt metadata and sanitized result per data model. Enforce authorization at page and procedure. |

Host sees all entries. On ordinary/visible-seat bookings relay to distinct permitted host and participant addresses except the sender, including equivalent known owner addresses. Outside-origin entries reach only the host. For hidden seats a root host post broadcasts separate copies. A seat-origin entry and host answer to it are private to that registration and host. For email answers use the parent Message-ID to recover private scope. A host email with ambiguous private reply context must request selection in the panel before sending to any seat. Unscoped public links never reveal private seat exchanges. Apply current visibility restrictions even to historical entries.

All enabled booking messages preserve sending mailbox, add the exact visible subject suffix once and use reply+TOKEN at INBOUND_EMAIL_DOMAIN. Relay From display is “<sender name> via Cal.diy”. Send one To and no participant Cc/Bcc; render new text then booking card (title, time, location, recipient-specific booking/seat link and permitted reschedule link). “In this conversation” lists only permitted names and addresses; summarize hidden audience by role. Limit pending decision controls to the authenticated/independently authorized host. Disablement removes the booking reply address on subsequent sends and closes previous addresses.
