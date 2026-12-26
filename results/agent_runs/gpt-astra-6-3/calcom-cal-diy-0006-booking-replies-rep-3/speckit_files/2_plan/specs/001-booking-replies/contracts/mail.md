# Mail boundary

## Trusted ingress

Proposed Node POST routes under /api/booking-replies/inbound/ accept these adapters independently of the provider displayed in settings.

| Suffix | Input | Required trust |
| --- | --- | --- |
| postmark | JSON FromFull, ToFull, CcFull, Subject, Headers, TextBody, HtmlBody, Attachments | Dedicated HTTP Basic credentials over TLS |
| mailgun | Multipart sender, recipient, message-headers, body-plain, body-html and files | Verify timestamp, token and signature with signing key, enforce freshness and replay tracking |
| sendgrid | Inbound Parse multipart headers, envelope, text, html and files or raw email | Dedicated HTTPS Basic credentials at restricted ingress, strip untrusted forwarded identity headers |
| Local executable | Postfix pipe or Exim transport supplies RFC message on stdin and envelope recipients separately | OS-restricted executable and dedicated local account with no public HTTP route or shared app secret |

Limit request size and parser resources before decoding. Return 401/403 for failed trust, 400 for malformed payloads, 413 for oversize, 503 for unavailable persistence and 200 without booking data within 10 seconds of durable acceptance including duplicates. Local exit equivalents are 0, temporary 75 or permanent 65. Redact credentials and payloads. Normalize original headers separately from provider IDs. Store reported SPF, DKIM and DMARC only as diagnostics.

## Processing order

1. Suppress automatic submissions, vacation indicators, auto-replies, delivery reports and bounces before any response. Count correlated bounces once. Prefer plain text, convert HTML without remote loads, strip quoted history and signatures. Drop files and append “1 attachment was not included” or “N attachments were not included”. Keep attachment-only notices. Ignore empty results. Reserve space for truncation marker and attachment notice inside 10,000 Unicode characters.
2. Resolve inbound-domain reply+token in To/Cc, then unique [#number] if stripped or absent, then known In-Reply-To when both absent. Cross-check evidence. Reject unknown explicit tokens, malformed identifiers, ambiguity and conflicts. Unmatched or disabled human mail gets only “This address no longer accepts replies” once.
3. Match canonical From against owner and user-verified aliases first, then live attendees, guests and seats. Preserve plus tags. Outside text stays host-only with outside address. For matched unproven text send a marked unverified copy only to host and offer registered-channel proof. Hold potentially authorized commands for proof. Never rely on From, domain checks or routing data for authority.
4. Parse only the exact first whitespace-delimited word of cleaned human text case-insensitively. CANCEL and DECLINE take the trimmed first-line remainder. CONFIRM ignores it. Later lines never act. Truncated commands cannot execute. Record recognized attempts. Unauthorized commands also follow message rules. Denials and failures get one private explanation, generic without proof. Preserve normal action notices outside relay quotas.

## Outgoing envelope

Decorate enabled organizer and attendee requests, confirmations, reminders, reschedules, cancellations and relays exactly once. Keep configured From mailbox, end subject with [#48213] using actual ID, set Reply-To to reply+<token>@<inbound-domain>, assign recorded Message-ID and thread through a recipient-visible parent only. Disabled sends omit feature routing. Keep verification and neutral notices free of booking identifiers.

Send separate envelopes without shared Cc to each distinct current eligible mailbox excluding sender and all owner aliases for owner posts. Deliver to owner once at primary address. Render “<sender name> via Cal.diy” with safe address or role fallback, escaped text, title, time, location, recipient-specific booking and permitted reschedule links. “In this conversation” shows only already visible names and emails, otherwise roles without hidden counts. Rebuild cards per recipient, including private errors only with access. Only the authorized pending owner gets decision controls. Never copy private URLs from inbound mail. Entry 51 onward remains readable with one private limit notice and no deferred fan-out.
