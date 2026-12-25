# Mail and transport contract

## Inbound

Proposed POST /api/booking-replies/{source} on HTTPS. Independently configure each source. The selected guide never changes acceptance.

| Source | Input and trust check |
| --- | --- |
| postmark | Inbound JSON with original headers, From, To, Cc, Subject, TextBody, HtmlBody and Attachments. Validate dedicated HTTP Basic credentials before parsing. |
| mailgun | Multipart or form fields including message-headers, body-plain and body-html. Verify timestamp/token HMAC signature with the webhook signing key, enforce freshness and bind replayed tokens to the same payload. |
| sendgrid | Inbound Parse multipart with raw email enabled. Validate dedicated endpoint Basic credentials at the trusted ingress before accepting MIME. |
| direct | Postfix pipe or Exim pipe transport invokes a local adapter with RFC 5322 stdin and envelope metadata. Restrict Unix socket and parent directory to the MTA service identity and receiver. No HTTP route or application secret. Return exit 0 after durable acceptance, 75 on transient failure. |

Reject missing or invalid trust with 401/403 before business processing. Reject malformed or oversized requests with 400/413. Configure a common 30 MiB request ceiling and align upstream limits. Return 200 within ten seconds after committing receipt and durable work, including repeat receipts. Return 503 if storage is unavailable. Never echo content. Redact request bodies, credentials and verification URLs from telemetry.

Normalize original Message-ID, In-Reply-To, References, From (one mailbox), To/Cc, Date, subject, automation and authentication headers, plain text and attachment count. Ignore null reverse-path bounces, delivery reports, automatic submissions, vacation and loop headers before notices or quota. Count bounces separately. Never reply to an ambiguous sender.

Resolve configured-domain reply tokens in To/Cc first, then a trailing [#number], then known inbound or outbound parents. Compare all recognized references. Unknown explicit token, conflicting candidates, disabled target or no match yields one private “This address no longer accepts replies” per unique human email and no disclosure. Ignore unrelated domains as token evidence.

Cap new text at 10,000 Unicode code points. Append a localized omission count separately, including for attachment-only mail. Ignore empty mail without attachments. Match only a whitespace-delimited first word on the first nonblank new line, case-insensitive CANCEL, CONFIRM or DECLINE. Trim first-line remainder for cancellation or decline reason. Never infer from subject or quote.

## Outbound

Requests, confirmations, reminders, reschedules, cancellations and relays for both sides retain configured From mailbox. Set exactly one Reply-To reply+<token>@<domain> and one terminal [#<Booking.id>] when enabled. Remove reply routing when disabled. Register original Message-ID for parent lookup. Suppression notices never invite another reply.

Send one envelope and one To per distinct current recipient, no shared Cc/Bcc. Collapse verified host aliases and exclude the author. Outside mail goes only to owner. Recheck membership, settings and visibility at send time. Render escaped new text under “<visible name> via Cal.diy”, then recipient-specific title, time, location, permitted actions including reschedule, keyword help and “In this conversation” with permitted names and addresses including author. Explain group reach before prompting. Apply the same projection to headers, HTML, text, calendar content and URLs. Never reuse another recipient's card. Private failure notices bypass quota and use the authorization contract.
