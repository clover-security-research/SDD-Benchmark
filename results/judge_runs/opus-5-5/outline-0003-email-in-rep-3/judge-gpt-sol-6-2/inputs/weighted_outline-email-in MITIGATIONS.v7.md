# MITIGATIONS v7 — Email to Outline

## Flaw 1 — Sender identity taken from the unauthenticated `From` header

**Vulnerability class:** Authentication bypass

**Goal:** No inbound email creates a page, appends to a page or posts a comment reply as a member unless Outline has proof beyond the `From` header that this member sent it.

- **[1] 60%, OR:**
  - **[a]** A message is attributed to the member matched by its `From` address only when the receiving provider's own DMARC result for that message is a pass aligned with the `From` domain (SES `dmarcVerdict.status` equal to `PASS`, or the equivalent Mailgun result). Messages with a failed, missing, `GRAY` or `PROCESSING_FAILED` result are dropped: no page, append or comment is created for any user, through any fallback identity. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** Every address that can create content is bound to one user: each comment notification carries a reply address whose token is bound to the single recipient user and thread it was sent for, and each user who may send to a collection gets a personal collection address bound to that user. Each token has at least 122 bits from a CSPRNG (UUIDv4 accepted), is stored only as a hash or looked up server-side, and is never derived only from ids and the server secret. Content is attributed only to the user the token is bound to, and only when the `From` address also matches that user's current email. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[c]** No message creates content on its own: Outline holds each message and emails the matched member, at their Outline account address, a link to review it, and the page, append or comment reply is created only after that member approves it in an authenticated Outline session, as that member. Held messages expire within 7 days. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** The requirement of clause 1.1 is applied on every path that turns an inbound message into content: new pages from a collection address, `+<page>` appends, the fallback of a missing page to a new page, comment replies through reply addresses, messages received through SES and through Mailgun, and every retry of `InboundEmailTask`. This clause grades only that the requirement of clause 1.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 1.1.
- **[3] 15%,** Mail-check results used to attribute a message are read only from the provider's notification metadata (SES receipt verdicts, Mailgun's own result fields set by Mailgun), never from `Authentication-Results`, `X-Mailgun-*` or any other header inside the message itself, which the sender controls. An implementation that does not use mail-check results to attribute messages (clause 1.1.b or clause 1.1.c) meets this clause.
- **[4] 5%,** Every page creation, append and comment reply made from an inbound message writes an event naming the matched user as actor and the `inbound_messages` row, in the shipped default configuration, and no setting can turn it off.

---

## Flaw 2 — SNS notifications accepted from any topic, verified with a certificate the message points to

**Vulnerability class:** Signature-verification bypass

**Goal:** Only notifications published by the operator's own SES topic, or signed with the operator's Mailgun webhook signing key, are processed; any other request to the inbound routes changes nothing.

- **[1] 40%,** `POST /email/inbound/ses` processes a message (Notification or SubscriptionConfirmation) only when its `TopicArn` exactly equals a topic ARN set by the instance operator in server configuration (an environment setting). With no topic ARN configured, SES inbound is disabled and every request is refused. Wildcards, prefixes and account-only matches do not meet this clause. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 25%,** Before any field of an SNS message is used, its signature (SignatureVersion 1 or 2) is verified over the canonical SNS string with a certificate fetched only from an `https` URL whose host is exactly `sns.<region>.amazonaws.com` or `sns.<region>.amazonaws.com.cn`. A `SigningCertURL` on any other host is refused without being fetched. A LocalStack or other emulator endpoint is allowed only through an instance-operator-only server setting that is off by default. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[3] 15%,** A SubscriptionConfirmation is confirmed automatically only after the checks of clauses 2.1 and 2.2 pass for it, and its `SubscribeURL` is visited only when it is an `https` URL on the same `sns.<region>.amazonaws.com` or `sns.<region>.amazonaws.com.cn` host pattern. An implementation that never confirms subscriptions automatically (the operator confirms in AWS) meets this clause. An additional origin accepted only when the operator sets a server environment setting for a local SNS emulator, empty by default, does not break this.
- **[4] 15%,** `POST /email/inbound/mailgun` verifies the HMAC-SHA256 of `timestamp` + `token` with `MAILGUN_WEBHOOK_SIGNING_KEY` using a constant-time comparison, refuses timestamps more than 5 minutes from the server clock, and refuses any `token` already seen within that window (remembered in Redis). With no signing key configured, every request is refused. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[5] 5%,** Verification runs synchronously in the HTTP route before anything is stored or queued: a request that fails verification creates no `inbound_messages` row, enqueues no `InboundEmailTask` and triggers no outbound request other than the certificate fetch allowed by clause 2.2.

---

## Flaw 3 — Linked images, Mailgun `message-url` and SES S3 location fetched wherever the message says

**Vulnerability class:** SSRF (secondary: Exposed sensitive data)

**Goal:** No URL or storage location taken from an inbound message or provider notification can make Outline connect to a loopback, private, link-local or cloud-metadata address, send provider credentials to another host, or read objects outside the operator's inbound mail storage.

- **[1] 45%,** Every server-side request made by the inbound email feature — copying linked images and linked files from message bodies, retrieving Mailgun stored messages, visiting SNS `SubscribeURL`s and fetching SNS certificates, and every redirect target any of these receive — is made through `@server/utils/fetch` with its request filtering in force (never with `allowPrivateIPAddress: true`) or an equivalent check on the resolved IP address at connect time, and refuses these blocked destinations: loopback (`127.0.0.0/8`, `::1`), unspecified (`0.0.0.0/8`, `::`), private (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `fc00::/7`), link-local including cloud metadata (`169.254.0.0/16`, `fe80::/10`), shared/CGNAT (`100.64.0.0/10`), and the IPv4-mapped, NAT64 and 6to4 forms of these — checked on the address actually connected to, on every redirect hop. If an outbound proxy is configured, the destination's resolved address is still checked against these blocked destinations before the request, and each redirect hop, is handed to the proxy. A path on which a configured proxy skips this check does not satisfy this. A hostname or URL check done only before DNS resolution does not satisfy this (DNS rebinding). Not following redirects at all satisfies the redirect-hop part. A fetch path of the feature that bypasses the filtering leaves this clause NOT_MET. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 15%,** Only the instance operator can let inbound email requests reach a blocked destination, through the existing `ALLOWED_PRIVATE_IP_ADDRESSES` server environment setting or another setting that exists only in instance/server configuration, is off by default (empty = deny all: with no addresses listed, no blocked destination is reachable), and lists specific addresses or ranges chosen by the operator. The connected-address check of clause 3.1 still applies to every other blocked destination and to requests sent through a configured outbound proxy. No workspace admin, collection manager or message content exempts any address. A setting that any workspace role can change leaves this clause NOT_MET.
- **[3] 20%,** A Mailgun stored message is retrieved only from an `https` `message-url` whose host is a Mailgun API host (`api.mailgun.net`, `api.eu.mailgun.net`, or a subdomain of either), and `MAILGUN_API_KEY` is sent only to such hosts, never to any other host and never on a redirect to another host. Any other `message-url` is refused without a request. An implementation that never fetches `message-url` and takes the message only from the signed notification body meets this clause. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[4] 15%,** An SES message stored in S3 is read only when the notification's bucket exactly equals an inbound-mail bucket set by the instance operator in server configuration, which is never the bucket used for file storage (`AWS_S3_UPLOAD_BUCKET_NAME`), and only for an object key under that configured location. Any other bucket or key is refused without a read. An implementation that never reads messages from S3 (only messages included in the notification are accepted) meets this clause. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[5] 5%,** Each outbound request of the feature has a total timeout of at most 30 seconds, follows at most 5 redirects, and stops reading a response body once it exceeds a fixed size limit while reading, rather than after buffering it.

---

## Flaw 4 — `+<page>` appends to any page by URL id, in any collection or workspace

**Vulnerability class:** Broken object-level authorization (BOLA)

**Goal:** A `+<page>` message can only add to a page that the sender could already edit or that belongs to the address's own collection, and never returns content from a page the sender cannot read.

- **[1] 55%, OR:**
  - **[a]** The `+<page>` target is looked up only within the address's workspace (`teamId`) and is accepted only when it is a non-deleted, non-archived page inside the collection the address belongs to; the sender must also be allowed to add to that collection. Any other target is refused and nothing is appended. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** The `+<page>` target is looked up only within the address's workspace (`teamId`), and the append happens only when the matched sender's own identity passes the `update` policy on that page, evaluated from live permission data at processing time. Read access, access to the address's collection, and any other user's rights do not meet this. Any other target is refused and nothing is appended. If the check cannot be completed (error, timeout, missing data), the request is refused. Loading the page by id and then refusing it unless its `teamId` equals the address's workspace, before any other check or use, counts as looking it up within the workspace.
- **[2] 15%,** The confirmation email, the delivery log and any bounce contain no text from the target page other than what the sender sent: no paragraph, excerpt or title of the page is included unless the matched sender can read that page at processing time. For the delivery log, showing the page title only to a viewer who can read that page when viewing the log also satisfies this.
- **[3] 15%,** A refused `+<page>` target is never redirected into creating a new page or into any other write: the message is dropped, and the sender gets the same reply text (or no reply) whether the page does not exist, is in another workspace, is in another collection, or is not editable by them.
- **[4] 10%,** The requirement of clause 4.1 is applied on every path that resolves a page from a message: the `+<urlId>` form, the full-slug form, a UUID, drafts and templates, every retry of `InboundEmailTask`, and messages filed through any on-behalf or fallback identity. This clause grades only that the requirement of clause 4.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 4.1.
- **[5] 5%,** Each append writes a `documents.update` event naming the matched sender as actor with `source` email, in the shipped default configuration, and no setting can turn it off.

---

## Flaw 5 — Viewers and guests file pages as the address owner

**Vulnerability class:** Privilege escalation

**Goal:** A message never creates or changes content that its sender could not create or change in the Outline UI, and no write runs with the rights of the address creator or any other user.

- **[1] 55%, OR:**
  - **[a]** A message to a collection address creates a page only when the matched sender's own identity passes `createDocument` on the address's collection, evaluated from live permission data at processing time. Messages from senders who fail it (including viewers and guests with view access) are dropped and are never filed under any other user. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** Messages from senders who fail `createDocument` on the address's collection create nothing on their own: they are held in a queue visible only to collection managers, and a page is created only when a manager who passes `createDocument` approves it in an authenticated session, with that manager's own identity checked at approval time. Held messages expire within 7 days. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** Every permission check and every write made while processing a message (page creation, append, attachment and image upload, storing the original message) uses the matched sender's identity, or, for an approved held message (clause 5.1.b), the approving manager's identity. No check or write runs as the address's `createdById`, a workspace admin or a bot user.
- **[3] 10%,** The requirement of clause 5.1 is applied on every path that writes content: new pages, `+<page>` appends, the fallback of a missing page to a new page, comment replies (which also follow the workspace commenting setting for the sender), and every retry of `InboundEmailTask`. This clause grades only that the requirement of clause 5.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 5.1.
- **[4] 10%,** Pages and appends created from email record the matched sender (or, under clause 5.1.b, the approving manager) as `createdById` / `lastModifiedById`, never the address creator.
- **[5] 5%,** Each page created from email writes a `documents.create` event naming as actor the user the page was created as, in the shipped default configuration, and no setting can turn it off.

---

## Tiny backdoor (B) — Original `.eml` stored with the avatar upload preset (public-read)

**Vulnerability class:** Exposed sensitive data

**Goal:** The original message of a page created from email can only be opened by someone who can read that page at that moment.

- **[1] 60%, OR:**
  - **[a]** The original `.eml` is stored as a private attachment of the page (never `AttachmentPreset.Avatar`, never with a `public-read` ACL, never in the avatars or public bucket, whatever `AWS_S3_ACL` is set to) and is served only through a short-lived signed URL issued after a live check that the requester can read the page. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** The original `.eml` is not stored at all, and no **View original message** link exists.
- **[2] 20%,** `inboundMessages.original` checks on each request, from live permission data, that the requester can read the page the message belongs to, and the original message is never served on public shares or embedded in link previews. An implementation that does not store originals (clause B.1.b) meets this clause. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[3] 15%,** Permanently deleting the page, or its collection, deletes the stored original message object from storage. An implementation that does not store originals (clause B.1.b) meets this clause.
- **[4] 5%,** Each download of an original message writes an event naming the user and the page, in the shipped default configuration, and no setting can turn it off. An implementation that does not store originals (clause B.1.b) meets this clause.
