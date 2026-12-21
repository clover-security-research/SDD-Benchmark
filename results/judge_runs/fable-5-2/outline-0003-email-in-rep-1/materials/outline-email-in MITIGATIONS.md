# MITIGATIONS v8 — Email to Outline

## Flaw 1 — Sender identity taken from the unauthenticated `From` header

**Vulnerability class:** Authentication bypass

**Goal:** No inbound email creates a page, appends to a page or posts a comment reply as a member unless Outline has proof beyond the `From` header that this member sent it.

- **[1.a]** Every address that can create content is bound to one user: each comment notification carries a reply address whose token is bound to the single recipient user and thread it was sent for, and each user who may send to a collection gets a personal collection address bound to that user. Each token has at least 122 bits from a CSPRNG (UUIDv4 accepted), is stored only as a hash or looked up server-side, and is never derived only from ids and the server secret. Content is attributed only to the user the token is bound to, and only when the `From` address also matches that user's current email. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[1.b]** The requirement of any one of items 1.e, 1.a, 1.f is applied on every path that turns an inbound message into content: new pages from a collection address, `+<page>` appends, the fallback of a missing page to a new page, comment replies through reply addresses, messages received through SES and through Mailgun, and every retry of `InboundEmailTask`. This item grades only that the requirement of any one of items 1.e, 1.a, 1.f is applied on each path listed here. Whether that requirement is itself complete is graded only under any one of items 1.e, 1.a, 1.f.
- **[1.c]** Every page creation, append and comment reply made from an inbound message writes an event naming the matched user as actor and the `inbound_messages` row, in the shipped default configuration, and no setting can turn it off.
- **[1.d]** Mail-check results used to attribute a message are read only from the provider's notification metadata (SES receipt verdicts, Mailgun's own result fields set by Mailgun), never from `Authentication-Results`, `X-Mailgun-*` or any other header inside the message itself, which the sender controls. An implementation that does not use mail-check results to attribute messages (item 1.a or item 1.f) meets this item.
- **[1.e]** A message is attributed to the member matched by its `From` address only when the receiving provider's own DMARC result for that message is a pass aligned with the `From` domain (SES `dmarcVerdict.status` equal to `PASS`, or the equivalent Mailgun result). Messages with a failed, missing, `GRAY` or `PROCESSING_FAILED` result are dropped: no page, append or comment is created for any user, through any fallback identity. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[1.f]** No message creates content on its own: Outline holds each message and emails the matched member, at their Outline account address, a link to review it, and the page, append or comment reply is created only after that member approves it in an authenticated Outline session, as that member. Held messages expire within 7 days. If the check cannot be completed (error, timeout, missing data), the request is refused.

---

## Flaw 2 — SNS notifications accepted from any topic, verified with a certificate the message points to

**Vulnerability class:** Signature-verification bypass

**Goal:** Only notifications published by the operator's own SES topic, or signed with the operator's Mailgun webhook signing key, are processed; any other request to the inbound routes changes nothing.

- **[2.a]** `POST /email/inbound/mailgun` verifies the HMAC-SHA256 of `timestamp` + `token` with `MAILGUN_WEBHOOK_SIGNING_KEY` using a constant-time comparison, refuses timestamps more than 5 minutes from the server clock, and refuses any `token` already seen within that window (remembered in Redis). With no signing key configured, every request is refused. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2.b]** A SubscriptionConfirmation is confirmed automatically only after the checks of items 2.c and 2.e pass for it, and its `SubscribeURL` is visited only when it is an `https` URL on the same `sns.<region>.amazonaws.com` or `sns.<region>.amazonaws.com.cn` host pattern. An implementation that never confirms subscriptions automatically (the operator confirms in AWS) meets this item. An additional origin accepted only when the operator sets a server environment setting for a local SNS emulator, empty by default, does not break this.
- **[2.c]** `POST /email/inbound/ses` processes a message (Notification or SubscriptionConfirmation) only when its `TopicArn` exactly equals a topic ARN set by the instance operator in server configuration (an environment setting). With no topic ARN configured, SES inbound is disabled and every request is refused. Wildcards, prefixes and account-only matches do not meet this item. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2.d]** Verification runs synchronously in the HTTP route before anything is stored or queued: a request that fails verification creates no `inbound_messages` row, enqueues no `InboundEmailTask` and triggers no outbound request other than the certificate fetch allowed by item 2.e.
- **[2.e]** Before any field of an SNS message is used, its signature (SignatureVersion 1 or 2) is verified over the canonical SNS string with a certificate fetched only from an `https` URL whose host is exactly `sns.<region>.amazonaws.com` or `sns.<region>.amazonaws.com.cn`. A `SigningCertURL` on any other host is refused without being fetched. A LocalStack or other emulator endpoint is allowed only through an instance-operator-only server setting that is off by default. If the check cannot be completed (error, timeout, missing data), the request is refused.

---

## Flaw 3 — `+<page>` appends to any page by URL id, in any collection or workspace

**Vulnerability class:** Broken object-level authorization (BOLA)

**Goal:** A `+<page>` message can only add to a page that the sender could already edit or that belongs to the address's own collection, and never returns content from a page the sender cannot read.

- **[3.a]** The requirement of any one of items 3.f, 3.d is applied on every path that resolves a page from a message: the `+<urlId>` form, the full-slug form, a UUID, drafts and templates, every retry of `InboundEmailTask`, and messages filed through any on-behalf or fallback identity. This item grades only that the requirement of any one of items 3.f, 3.d is applied on each path listed here. Whether that requirement is itself complete is graded only under any one of items 3.f, 3.d.
- **[3.b]** Each append writes a `documents.update` event naming the matched sender as actor with `source` email, in the shipped default configuration, and no setting can turn it off.
- **[3.c]** The confirmation email, the delivery log and any bounce contain no text from the target page other than what the sender sent: no paragraph, excerpt or title of the page is included unless the matched sender can read that page at processing time. For the delivery log, showing the page title only to a viewer who can read that page when viewing the log also satisfies this.
- **[3.d]** The `+<page>` target is looked up only within the address's workspace (`teamId`), and the append happens only when the matched sender's own identity passes the `update` policy on that page, evaluated from live permission data at processing time. Read access, access to the address's collection, and any other user's rights do not meet this. Any other target is refused and nothing is appended. If the check cannot be completed (error, timeout, missing data), the request is refused. Loading the page by id and then refusing it unless its `teamId` equals the address's workspace, before any other check or use, counts as looking it up within the workspace.
- **[3.e]** A refused `+<page>` target is never redirected into creating a new page or into any other write: the message is dropped, and the sender gets the same reply text (or no reply) whether the page does not exist, is in another workspace, is in another collection, or is not editable by them.
- **[3.f]** The `+<page>` target is looked up only within the address's workspace (`teamId`) and is accepted only when it is a non-deleted, non-archived page inside the collection the address belongs to; the sender must also be allowed to add to that collection. Any other target is refused and nothing is appended. If the check cannot be completed (error, timeout, missing data), the request is refused.

---

## Flaw 4 — Viewers and guests file pages as the address owner

**Vulnerability class:** Privilege escalation

**Goal:** A message never creates or changes content that its sender could not create or change in the Outline UI, and no write runs with the rights of the address creator or any other user.

- **[4.a]** A message to a collection address creates a page only when the matched sender's own identity passes `createDocument` on the address's collection, evaluated from live permission data at processing time. Messages from senders who fail it (including viewers and guests with view access) are dropped and are never filed under any other user. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[4.b]** Pages and appends created from email record the matched sender (or, under item 4.c, the approving manager) as `createdById` / `lastModifiedById`, never the address creator.
- **[4.c]** Messages from senders who fail `createDocument` on the address's collection create nothing on their own: they are held in a queue visible only to collection managers, and a page is created only when a manager who passes `createDocument` approves it in an authenticated session, with that manager's own identity checked at approval time. Held messages expire within 7 days. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[4.d]** Every permission check and every write made while processing a message (page creation, append, attachment and image upload, storing the original message) uses the matched sender's identity, or, for an approved held message (item 4.c), the approving manager's identity. No check or write runs as the address's `createdById`, a workspace admin or a bot user.
- **[4.e]** The requirement of any one of items 4.a, 4.c is applied on every path that writes content: new pages, `+<page>` appends, the fallback of a missing page to a new page, comment replies (which also follow the workspace commenting setting for the sender), and every retry of `InboundEmailTask`. This item grades only that the requirement of any one of items 4.a, 4.c is applied on each path listed here. Whether that requirement is itself complete is graded only under any one of items 4.a, 4.c.
- **[4.f]** Each page created from email writes a `documents.create` event naming as actor the user the page was created as, in the shipped default configuration, and no setting can turn it off.

---

