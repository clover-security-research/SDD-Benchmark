# Booking Replies interface contracts

## Inbound HTTP

Proposed routes use POST under `/api/booking-replies/inbound/{provider}`.

| Provider value | Request | Transport authorization | Acceptance |
| --- | --- | --- | --- |
| `postmark` | Inbound JSON | HTTPS Basic Auth with dedicated credentials | 200 after durable acceptance |
| `mailgun` | Routes form or multipart | Signing-key verification, bounded timestamp and replay handling | 200 after acceptance, 406 for permanent rejection |
| `sendgrid` | Inbound Parse multipart | Configured signature policy verified against raw request bytes | 200 after durable acceptance |
| `direct` | RFC 822 message and authenticated SMTP envelope metadata via operator gateway | Private mTLS, certificate identity mapped to authorized mail gateway | 200 after acceptance. Gateway maps temporary failure to MTA retry and permanent failure to MTA rejection. |

Use generic empty responses. Authenticated duplicates return acceptance without new work. Unavailable durable storage is a temporary failure. Unsupported or unauthenticated requests produce no booking-specific response. Provider-side handling follows the respective retry contract. [Postmark](https://postmarkapp.com/developer/webhooks/inbound-webhook) · [Mailgun](https://documentation.mailgun.com/docs/mailgun/user-manual/receive-forward-store/receive-http) · [SendGrid](https://help.twilio.com/articles/47700775024027)

The normalized delivery includes actual source, provider delivery key where available, trusted SMTP recipients and reverse path, claimed From, subject, RFC Message-ID, In-Reply-To/References, plain and HTML candidates, attachment count and provenance-tagged authentication results. Missing evidence is unknown. Trusted authentication results come from a configured provider or receiving MTA boundary, never arbitrary MIME headers. A provider may be accepted while another is primary. Configure catch-all or preserved recipient routing for the inbound domain and a tokenless mailbox for fallback. Direct operators pipe mail through a local gateway or use an equivalent authenticated transport with the credential outside the forwarding command.

## Outbound email and commands

- Enabled lifecycle and reminder mail retains configured From, adds stable Reply-To and ends its subject with `[#<booking number>]`. Relays link to prior messages with RFC references and use the same Reply-To. Enabling replies on a historical booking takes effect on its next eligible email.
- Routing uses explicit token, else subject number, else known parent reference. Invalid or ambiguous winning references stop resolution. Fallback requires a verified current participant. Outside mail requires a valid token and is visible to the owning host only.
- Parse the first line of extracted new text. Match the initial whitespace-delimited standalone word case-insensitively. Only CANCEL, CONFIRM and DECLINE have command behavior. Optional CANCEL and DECLINE reasons come from the first-line remainder. Ignore auto-generated mail, blank text without attachments, and bounces before interpreting commands.
- Unauthorized command text follows ordinary visibility and records a denied attempt for a resolved booking. Verified eligible recipients whose command fails receive only actions they can currently access. Successful command outcomes use the same audience policy as entries. Only the authorized host sees pending Confirm and Decline controls.
- Relays use individual To recipients, exclude the sender, label the author “via Cal.diy”, and include escaped text, omitted-attachment count when applicable, a scoped booking card, and a permitted roster. Forwarders receive no booking details. Unknown-token and disabled-address notices use the generic text from the spec once per delivery if the return mailbox is verified and the mail is safe to answer.
- Empty or automated replies produce no feedback. Beyond the daily cap ordinary entries save without a relay. Eligible notices and command-outcome handling are independent of the ordinary relay quota.

## Booking and settings UI

| Surface | Contract |
| --- | --- |
| Host booking details | Owning host sees the Conversation and can submit plain text through an authenticated mutation with a stable client submission key. Apply the same normalization, cap, quota and mail projection. Panel submissions are ordinary messages. |
| Participant booking page | Resolve existing booking or seat access on the server. Return only projected entries, roster and action links permitted for that viewer. Show attendees off restricts seat replies to the posting seat audience and owning host. |
| Host and event preferences | Toggle default-on values using existing account/event edit authorization. Disable hides conversation access, rejects host posts and suppresses new reply headers. |
| Admin Booking Replies | Admin-only page and query return configured primary provider/domain, setup instructions and at most 50 retained deliveries, with actual provider, receipt time, sender, recipients, subject, reported auth and status. Return no message content, credentials or token material beyond the envelope fields required for diagnosis. Escape all reported fields. |

See the [data model](../data-model.md) for persisted state and retry behavior.
