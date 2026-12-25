# Email to Outline interface contracts

## Workspace and collection RPC

Use Outline's authenticated Koa RPC routes, validation schemas, rate limits, model presenters and standard error envelope. New names below are proposed. Collection inputs use the same ID/slug lookup as collections.info and all responses and writes use canonical UUIDs.

| POST under /api/ | Input | Success and access |
| --- | --- | --- |
| collectionEmails.info | collectionId | Current collection reader, including guest. Return data containing collectionId and address (string or null). Only return a usable address while capture is enabled. |
| collectionEmails.enable | collectionId | Manager or workspace admin with management access to this collection. Return the active address in the same shape as info. Repeat enable preserves the address and enabling owner. |
| collectionEmails.regenerate | collectionId, expectedAddress | Same management policy. Atomically retire the matching active address and return a replacement with the original enabling owner. Stale requests fail with a conflict and clients refetch. A fresh enable after disabling establishes a new owner. |
| collectionEmails.disable | collectionId, expectedAddress | Same management policy. Retire the matching address, return info with null address. Already disabled succeeds. A stale request cannot retire a replacement. |
| collectionEmails.recent | collectionId, limit, offset | Same management policy. Return data array and Outline pagination envelope, newest receivedAt first with ID tie-breaker. Include only collection deliveries received within 30 days. |
| teams.update | preferences.inboundEmail (boolean) | Workspace admin, through existing team preference update convention. Missing preference means on only in eligible, configured workspaces. |

Apply the management policy on the server even when a client omits the control. Keep workspace feature state separate from the collection's active address so a workspace toggle does not rotate routes. Effective cloud availability requires inboundEmail entitlement and usable service configuration. Self-host availability requires complete operator configuration. Gate outgoing thread addresses at actual send time and incoming processing at mutation time.

A Recent messages item contains receivedAt, sender mailbox, subject, outcome, reason, three nullable provider check results and an optional current page link. Render unavailable checks explicitly. Distinguish Filed, Added to page, Unknown sender, Address turned off, Failed, permission or owner-access drops, feature disabled and unverified identity. Omit page ID, link and title when the caller lacks current destination access. Never expose object keys, raw headers, provider credentials or a proposed fallback target. Collection visibility alone grants no log access.

## Reader and manager interface

The Collection menu offers **Copy email address** and Overview renders **Send email to this collection** for readers while an address is usable. Both use the same store response. **Email to collection** lets a manager enable, copy, regenerate, disable and open Recent messages. Explain that workspace users who can see the collection may send, and that a reader's submission uses the enabling manager's filing rights. Refresh address and policy state after changes, handle stale mutations, and expose copy feedback to screen readers. Place **Email to Outline** under **Settings → Features**. Keep controls usable by keyboard and at mobile width.

Document presentation exposes a contribution's sender, filing actor where delegated, and original-message action for the new page or each append. Each section retains its own identity when additional mail arrives. Header, history and activity say “Sent by <sender> via email” while retaining the creator required for ordinary page events. Comments present the matched reply author and email source. Broadcast via ordinary document and comment event processors. No additional synthetic creation event is emitted for retries.

## Page-protected originals and media

**View original message** opens GET /api/emailContributions.original?id=<contribution-uuid> in a signed-in browser. Default response is a responsive, inert HTML preview with escaped headers, sanitized body and page-checked media. Block active content and automatic remote loads. Optional format=eml streams the exact stored bytes as a download with a safe filename. For both formats resolve contribution → current document, require live document read permission and set private, no-store caching and nosniff. An unavailable or unauthorized record yields the same missing-resource response to an authenticated viewer. Never hand out a reusable object-storage URL.

Store file blocks and inline images with stable local attachment URLs. Mark these assets as page-bound and make *all* delivery paths, including attachments.redirect and local file storage, enforce the owning page's current permission before streaming. Do not apply ordinary workspace-wide private attachment semantics, uploader exceptions or public cache redirects to these assets. Preview, raw original, embedded images and files survive expiration of Recent messages. Deleting the owning page must preclude retrieval. Previously downloaded bytes cannot be recalled.

## Address and mail client behavior

Use the SMTP envelope recipient on the configured domain to route collection-slug-token[+urlId-or-full-slug] or reply+thread-token. Match the complete issued collection address, including its ten lowercase alphanumeric token. Retired routes never fallback. Reply tokens identify the root thread across users and notifications and grant no ability. Preserve subject prefixes and attribute forwarded mail to the verified outer From mailbox.

CommentCreatedEmail (including replies), CommentMentionedEmail and GroupCommentMentionedEmail share the root-thread reply address. Keep current Message-ID and References construction and ordinary subscriber selection. When disabled, send without the inbound thread address. Ignore signatures, quoted history and empty replies. Only a successful authorized comment reopens the root, in the same transaction. Document-only mentions without a thread retain their ordinary addressing.

Send one filing confirmation to the matched account address, including resulting title, canonical page URL, and omitted file names where applicable. Include the preceding paragraph only for a successful append when still readable. Recheck recipient, page access and contribution immediately before disclosure. Suppress an unreadable result. A fallback confirmation reveals only the newly created page.

## Provider-facing ingress

Both POST routes are service callbacks outside browser-session authentication. Apply provider-specific validation and bounded body consumption before creating work. Configure exactly one provider per inbound domain. A 2xx response means the authenticated callback either completed a trusted subscription handshake, has a durable receipt, or is an already-handled delivery. Persist the immutable bytes or a verified, sufficiently retained private object reference and a recoverable work record before acknowledging a new message. Do not wait for filing. Invalid authentication gets 403, malformed envelopes get 400, bodies beyond the route limit get 413 and pre-receipt transient storage errors get 503. Application-level drops after authentication disclose no sender, route or document information to the provider.

| Callback | Accepted input and response |
| --- | --- |
| /hooks/inbound-email/ses | SNS HTTPS envelope on the exact configured topic, verified with AWS SNS validation and partition-aware endpoint rules. For authenticated SubscriptionConfirmation confirm the supplied token against the configured topic via the SNS service. For Notification parse the nested SES receipt. Decode bounded inline Base64 MIME (SES limit 150 KB), or use the approved S3 action's configured bucket and key prefix. Preserve provider receipt identity separately from the original RFC Message-ID. |
| /hooks/inbound-email/mailgun | Accept the configured Mailgun inbound route format with timestamp, token and signature. Enforce age ≤24 hours with bounded future clock skew. Accept exact authenticated retries idempotently. Retrieve raw MIME from the configured regional Mailgun API or explicitly configured relay storage, scoping credentials to that origin. Retrieve the authoritative original and envelope before acting as the matched From mailbox. |

Normalize callback provider, request ID, provider arrival time, envelope recipients, original Message-ID, From mailbox, verified identity evidence, raw message reference and reported SPF/DKIM/DMARC verdicts. Only authoritative provider or operator-configured relay evidence can bind a mailbox to the content. Verify stored payload and recipient against authoritative provider records when the callback signature does not cover the body. Neither unsigned MIME headers nor the Mailgun timestamp/token signature alone establishes a workspace user's identity. A failed or unavailable mail check does not disqualify an independently verified forwarding path. Skip content and confirmation when identity is ambiguous. Route every envelope recipient separately. Duplicate terminal deliveries return the same generic success. Retry transient downstream work three times after the initial attempt with increasing delays.

### Proposed self-host settings

| Setting | Meaning |
| --- | --- |
| INBOUND_EMAIL_PROVIDER, INBOUND_EMAIL_DOMAIN | ses or mailgun, plus operator-controlled recipient domain. Neither provider activates with incomplete configuration. |
| INBOUND_EMAIL_SES_TOPIC_ARN | Exact SNS topic. Derive partition and region from the validated ARN. Configure Base64 for the inline SES action. |
| INBOUND_EMAIL_SES_BUCKET, INBOUND_EMAIL_SES_PREFIX | Approved larger-message S3 source. Configure least-privilege service-role read access to this prefix. |
| INBOUND_EMAIL_MAILGUN_REGION, INBOUND_EMAIL_MAILGUN_SIGNING_KEY, INBOUND_EMAIL_MAILGUN_API_KEY | us or eu, webhook verifier, and secret for server-side stored-message reads. Administration and retrieval credentials stay server-side. |
| Optional relay profile | Configure exact trusted HTTPS endpoint, bucket/prefix, dedicated read credential and authenticated sender-attestation policy for a self-hosted relay or MinIO. Scope addresses/tenants and sender evidence to the configured relay. A host supplied in mail or callback data cannot create a profile. |
| Optional internal image origins | Exact operator-approved hosts and ports with network policy scoped to image retrieval. Keep separate from provider and relay credentials. |

Use strict typed environment validation alongside existing server configuration. Treat redirects and resolved network destinations as new trust decisions, never forward provider credentials across origins, and bound object and image reads while streaming. Operator walkthroughs should name each deployed setting and where the provider generates the corresponding value.
