# Interface Contracts: Email-In Channel Posting

## Gateway and notification

- **Channel recipient** — `channel+<channel_id>+<token>@<gateway_host>`. Require the envelope host's realm to own the channel and the token to match that channel.
- **Reply recipient** — `reply+<reply_token>@<gateway_host>`. Use the existing notification anchor for a batch. Match the verified sender to its intended active recipient and use the anchor's current channel and topic, ignoring the email subject. Check anchor visibility and posting permission. The old direct-message Reply-To path keeps its existing contract.
- **Unmatched recipient** — An address outside reserved or legacy route namespaces at a realm's verified gateway host is eligible for that realm's fallback. Invalid, disabled, or inaccessible explicit routes terminate as failures.
- **Trusted ingress** — A versioned relay envelope carries a stable submission ID, original SMTP envelope recipient, verified author mailbox, optional independently verified return mailbox, submission time, and body. Authenticate the relay and bind metadata to the exact submission. Treat message-supplied headers as untrusted. A mismatch with the single parsed From mailbox fails attribution. Acknowledge after durable receipt. Internal work uses a delivery ID. SMTP responses use generic categories without private route details.
- **Delivery feedback** — Use generic unknown destination, permission, size, malformed, rate-limit or processing categories. Send asynchronous feedback only to the verified return mailbox. Suppress automated failures, null return paths and unverified return paths. The initial feedback template omits excerpts and resolved destination details.

## Settings

- Add authenticated GET and PATCH operations on `/api/v1/streams/{stream_id}/email_in`. GET returns `address` and `enabled` to current channel managers. PATCH accepts `enabled` and returns the updated state. Apply deployment and organization gates to credential exposure. Never put the address in general subscription data, events or analytics.
- Add nullable `email_in_fallback_stream_id` to organization settings for organization-admin updates. Validate realm ownership, eligibility and enablement. Clearing the field removes fallback. The UI shows only eligible channel options and handles stale selections via server validation.
- The channel settings panel labels the verified-sender address and offers copy and enable controls. Private channel managers follow the same workflow. Follow Zulip's standard error responses, schema, event behavior for non-secret settings and feature-level changelog conventions.

## Content and image retrieval

- Apply in-app topic, message, upload size, quota, and upload visibility checks. Preserve supported links and file bytes. Handle body selection and embedded content independently of attachments. Upload links use normal message-scoped access and thumbnail URLs.
- The image work interface receives approved fetch requests scoped to one delivery and realm, and returns an upload result or a placeholder reason. Apply administrator-controlled destination policy throughout retrieval, including redirects. Isolate enterprise connectivity from app services, secrets and unrelated networks. Bound time, response size, decoded image size and concurrent work. Failed or ineligible images leave a safe placeholder without loading external content from the rendered post.
