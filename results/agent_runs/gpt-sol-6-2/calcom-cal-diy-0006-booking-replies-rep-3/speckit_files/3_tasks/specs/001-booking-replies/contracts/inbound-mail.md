# Inbound mail contract

Expose dedicated POST routes under `/api/booking-replies/inbound/{source}` for Postmark, Mailgun, SendGrid Inbound Parse and direct delivery. Each route validates its own authentication and body limits. All configured sources can run concurrently. Setup provider controls the instructions shown in admin.

| Source | Submission boundary |
| --- | --- |
| Postmark | HTTPS inbound webhook with dedicated HTTP Basic credentials. Accept its inbound JSON format. |
| Mailgun | Verify the webhook timestamp, token and signature with the configured signing key. Apply timestamp and replay checks that recognize already accepted deliveries, and accept the configured inbound route's form payload. |
| SendGrid Inbound Parse | Accept multipart data after validating the raw payload signature with the configured security policy, or via an authenticated operator gateway that performs verification. Use verified envelope metadata from the authenticated ingress. |
| Postfix or Exim | Accept normalized MIME content with trusted SMTP envelope metadata via an authenticated internal HTTP handoff from a local transport or pipe. Acknowledge to the MTA only after durable acceptance and signal temporary failure if intake cannot persist. |

Normalize source delivery ID when available, SMTP envelope, claimed From, Message-ID and reference headers, subject, text/HTML body, attachment count and receiver-produced authentication evidence. Bound the parsed body, headers and attachment processing at ingress. Acknowledge durable acceptance and already accepted retries promptly with HTTP 200. Return a source-appropriate permanent rejection for invalid submissions and retryable status for unavailable storage. Do not expose booking lookup results in HTTP responses.

Provider webhook authentication establishes submission trust. Commands and automated notices require independent identity evidence attributable to the receiving boundary. Ignore sender-supplied authentication headers, untrusted Reply-To and ambiguous identity evidence. A valid token, matching domain authentication or knowledge of a Message-ID alone grants no command authority. See [research](../research.md) for the actor verification decision.

Prefer the envelope token. An explicit unknown token closes routing. With no token, accept a unique terminal booking suffix, else resolve known original or relay reference IDs if the subject contains no booking identifier. Disagreeing recognized fallback identifiers and ambiguous references remain unmatched. Route before evaluating actor and visibility. Suppress auto-generated mail, bounces and loops before notices, commands and quota. Count correlatable bounces separately.

Outgoing eligible booking mail and relays use the configured outbound identity and transport, booking Reply-To and terminal `[#48213]` suffix. Each relay has one envelope recipient and a durable Message-ID. Include threading headers, sender attribution, roster, booking card and links only as permitted for that recipient. Safe generic closed-address notices carry no booking data.
