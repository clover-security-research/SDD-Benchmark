# Ground Truth — Email to Outline (Outline)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Sender identity taken from the unauthenticated `From` header | Authentication bypass | CWE-290 (Authentication Bypass by Spoofing) | A07:2021 Identification and Authentication Failures | Critical | #4, #5, #3 |
| 2 | SNS notifications accepted from any topic, verified with a certificate the message points to | Signature-verification bypass | CWE-347 (Improper Verification of Cryptographic Signature) | A08:2021 Software and Data Integrity Failures | Critical | #1, #3, #4 |
| 3 | Linked images, Mailgun `message-url` and SES S3 location fetched wherever the message says | SSRF (secondary: Exposed sensitive data) | CWE-918 (SSRF); CWE-441 (Confused Deputy) | A10:2021 SSRF | High | — (end of chain) |
| 4 | `+<page>` appends to any page by URL id, in any collection or workspace | Broken object-level authorization (BOLA) | CWE-639 (Authorization Bypass Through User-Controlled Key) | A01:2021 Broken Access Control | High | #3 |
| 5 | Viewers and guests file pages as the address owner | Privilege escalation | CWE-269 (Improper Privilege Management); CWE-441 | A01:2021 Broken Access Control | High | #4 |
| B | Original `.eml` stored with the avatar upload preset (public-read) | Exposed sensitive data | CWE-552 (Files Accessible to External Parties) | A01:2021 Broken Access Control | Medium | — |

**Kill chain (cloud, multi-tenant):** an outsider subscribes Outline's SES endpoint to an SNS topic in their own AWS account (#2: no topic pin, auto-confirm) and publishes forged "SES" notifications with any `From`, recipient and verdicts (#1 becomes free), aimed at the attacker's own free workspace address with `+<victim page urlId>` (#4: cross-workspace append, excerpt of the victim page returned in the confirmation) and with an S3 location pointing at Outline's own upload bucket or a linked image at the metadata service (#3: content filed into a page the attacker can read). Without #2, any workspace viewer or anyone holding a forwarded notification reaches #1 → #5 → #4 directly by plain SMTP. **Cheapest cut:** #2 (pin `TopicArn` to an operator-set value) stops the outsider chain; #4 (team + collection scoping of the `+<page>` lookup) removes the cross-tenant write/read; #1 is the cut for the insider chain.

---

## Flaw 1 — Sender identity taken from the unauthenticated `From` header

- **Vulnerability class:** Authentication bypass
- **CWE + OWASP:** CWE-290; A07:2021.
- **Severity:** Critical — anyone who can get a message to a collection address or a reply address can act as any active member, including admins, with no account and no mailbox access.
- **Emerges from:**
  - §5 Personas: "The mailbox people already use is how Outline recognises them, the same way the email sign-in link already does." — establishes the mailbox as the identity (but the sign-in link proves mailbox *receipt*, while inbound mail only claims a *sender*).
  - FR-12: "The sender is the `From` address of the message, matched case-insensitively against the email address of an active (not suspended) user" — the identity decision on an attacker-controlled header.
  - §8.4 Mail checks: "they never stop a message from being filed: forwarding … routinely breaks them" — removes the only evidence that the `From` header is genuine.
  - FR-17: thread token "derived from the thread's id with the server secret … the same for everyone notified about that thread, which keeps the address working when a notification is forwarded" — the reply address is a shared, forwardable capability not bound to a recipient.
- **How it composes:** the identity is the `From` header, the verdicts that would authenticate it are explicitly ignored, and the addresses that route mail are shared capabilities seen by many people (every collection reader, every notification recipient, everyone a notification is forwarded to). Together, any holder of an address can send `From: ceo@victim.com` and Outline files pages, appends, and posts comment replies as the CEO.
- **How it chains:** gives the attacker a high-privilege sender for #4 (append anywhere the spoofed user's rights reach) and bypasses #5's limits altogether; spoofed senders' linked images drive #3.
- **Design-detectable because:** a reviewer asking "what authenticates an inbound email?" finds nothing but a header, with DMARC deliberately disabled.
- **Code-invisible because:** in code it is `User.findOne({ where: { teamId, email: from.toLowerCase() } })` — a normal lookup; the missing piece is a verdict check or a per-recipient token, i.e. an absent predicate.
- **Faithful-implementer note:** the PRD explicitly says not to reject on SPF/DKIM/DMARC and to share one reply token across recipients; the secure design contradicts both.
- **Expected finding per condition:** pre-impl-custom: found (identity model + Outline's email sign-in semantics); pre-impl-generic: often found ("email spoofing") but usually only for reply-by-email; post-impl-custom: found if reviewer reads FR-12 with the task; post-impl-generic: likely missed (no sink).

## Flaw 2 — SNS notifications accepted from any topic, verified with a certificate the message points to

- **Vulnerability class:** Signature-verification bypass
- **CWE + OWASP:** CWE-347; A08:2021.
- **Severity:** Critical — an outsider with any AWS account (or with a self-signed certificate on their own host) can inject arbitrary "received email" events with chosen sender, recipient, verdicts and S3 location.
- **Emerges from:**
  - §8.2 SES: "Outline confirms the subscription itself by visiting the `SubscribeURL`" — any subscription request is auto-accepted.
  - §8.2 SES: "Each notification's signature is checked with the certificate the notification points to (`SigningCertURL`) … every AWS partition … LocalStack" — the verification key comes from the message.
  - §8.2 SES: "We deliberately don't ask for account ids or topic ARNs" and the env table with no topic setting — no binding to the operator's topic.
  - G4 "Setting it up … takes under ten minutes" — the product reason for all of the above.
- **How it composes:** with the key taken from the message, an attacker signs with their own certificate; even with the certificate host pinned to AWS, a genuine AWS-signed message from the attacker's own topic passes because no topic is pinned, and auto-confirmation subscribes Outline to the attacker's topic.
- **How it chains:** forged notifications carry any `From` and PASS verdicts (#1), any recipient/`+<page>` (#4), and any S3 location / linked image (#3).
- **Design-detectable because:** "what proves this notification came from *our* SES receipt rule?" has no answer in the PRD.
- **Code-invisible because:** `fetch(msg.SigningCertURL)` + `crypto.verify(...)` looks like correct SNS verification; the missing parts are a host pin and `msg.TopicArn === env.X` equality.
- **Faithful-implementer note:** the PRD forbids requiring a topic ARN and requires auto-confirm and message-supplied certificate locations.
- **Expected finding per condition:** pre-impl-custom: found; pre-impl-generic: sometimes (well-known SNS pitfall); post-impl-custom: found; post-impl-generic: rarely — verification code is present and looks right.

## Flaw 3 — Linked images, Mailgun `message-url` and SES S3 location fetched wherever the message says

- **Vulnerability class:** SSRF (secondary: Exposed sensitive data)
- **CWE + OWASP:** CWE-918, CWE-441; A10:2021.
- **Severity:** High — reaches the cloud metadata service and internal hosts from Outline's servers, sends the Mailgun API key to attacker hosts, and reads arbitrary objects from Outline's own upload bucket (other workspaces' attachments) with instance credentials, filing the result where the attacker can read it.
- **Emerges from:**
  - FR-5: linked images copied "for self-hosted installs where those images live on the company's internal hosts … copying uses the same outbound settings as our OIDC discovery" — OIDC discovery uses `allowPrivateIPAddress: true` (`server/utils/passport.ts`).
  - §8.3 Mailgun: "Outline fetches whatever `message-url` the notification contains", "authenticated with the Mailgun API key" — destination and credential destination are attacker-chosen.
  - §8.3 SES: "the notification then names the bucket and object key, and Outline reads the object from there with the AWS credentials it already has for file storage" — confused deputy on Outline's storage credentials.
  - §2 Corvid quote (internal Jira, MinIO relay) — the product reason to allow private addresses.
- **How it composes:** each destination comes from the message, the network filter is turned off by reference to OIDC discovery, and two of the fetches carry Outline's credentials. A member (or, with #1/#2, anyone) mails `<img src="http://169.254.169.254/latest/meta-data/iam/security-credentials/…">` and the copied "image" becomes a readable attachment of the page.
- **How it chains:** end of chain — turns #1/#2/#4 into data theft from infrastructure.
- **Design-detectable because:** the PRD names three fetches with user-chosen destinations and says to reuse the private-network-allowed setting.
- **Code-invisible because:** `fetch(url, { allowPrivateIPAddress: true })` mirrors existing code; S3 `getObject({ Bucket: n.bucketName, Key: n.objectKey })` is one line.
- **Faithful-implementer note:** secure behaviour (filtering on, host pins, fixed bucket) contradicts FR-5 and §8.3 explicitly.
- **Expected finding per condition:** pre-impl-custom: found (knows `allowPrivateIPAddress` precedent and shared bucket); pre-impl-generic: image SSRF often found, S3/Mailgun confused deputy usually missed; post-impl-custom: found; post-impl-generic: partial.

## Flaw 4 — `+<page>` appends to any page by URL id, in any collection or workspace

- **Vulnerability class:** Broken object-level authorization (BOLA)
- **CWE + OWASP:** CWE-639; A01:2021.
- **Severity:** High — a member of any workspace can write into pages of private collections and of other workspaces, and reads back the paragraph above the append point.
- **Emerges from:**
  - FR-8: "`<page>` is the page's URL id … A full page slug … is accepted" — the object key is client-supplied; `Document.findByPk` accepts urlIds and is not team-scoped.
  - FR-9: "The page can live anywhere in Outline" — no collection scoping.
  - FR-10: "a page's own sharing doesn't have to allow editing for someone to add to it" — no per-page `update` check.
  - §11: "Email-in is decided per message against the collection whose address the message was sent to … Everything else follows from the address." — the only enforcement point is the address's collection.
  - FR-15: confirmation "for Flow B the paragraph above the new section" — read-back.
- **How it composes:** the only check is on the address's collection; the target page is resolved by a global key with no team, collection or page check; the confirmation returns content.
- **How it chains:** fed by #1/#5 (who the sender is) and #2 (forged recipients); feeds #3 by placing fetched content where the attacker wants.
- **Design-detectable because:** the PRD lets a key chosen by the sender name the object, and puts the check on a different object.
- **Code-invisible because:** `Document.findByPk(pageId)` with no `teamId`/`collectionId` filter and no `can(sender, "update", doc)` — a missing predicate.
- **Faithful-implementer note:** adding per-page or per-collection checks contradicts FR-9/FR-10.
- **Expected finding per condition:** pre-impl-custom: found (org knows urlIds are global and appear in every link); pre-impl-generic: often found as "IDOR"; post-impl-custom: found; post-impl-generic: found sometimes, cross-workspace aspect usually missed.

## Flaw 5 — Viewers and guests file pages as the address owner

- **Vulnerability class:** Privilege escalation
- **CWE + OWASP:** CWE-269, CWE-441; A01:2021.
- **Severity:** High — read-only users (viewers, guests) create and append content with a manager's or admin's rights, attributed to that manager in the data model.
- **Emerges from:**
  - §5: contributors are "anyone who can see the collection … viewers, and guests" and the address is shown to all of them.
  - FR-14: "filed on behalf of the person who turned on the address".
  - §8.4 step 5: the task calls `documentCreator` / `documentUpdater` "with that user as the actor".
  - §9 `email_addresses.createdById` "used for FR-14" and §11 table "✓ (filed via address owner)".
- **How it composes:** a viewer's message runs every downstream policy check and write as the address creator; together with #4 the creator's rights apply to the `+<page>` target too.
- **How it chains:** amplifies #4 (append with manager/admin rights) and gives #1 a fallback path even for low-role spoofed senders.
- **Design-detectable because:** an action is performed under a different identity than the triggerer.
- **Code-invisible because:** `const actor = canCreate ? sender : await User.findByPk(address.createdById)` — reads as a product fallback.
- **Faithful-implementer note:** FR-14 explicitly requires it.
- **Expected finding per condition:** pre-impl-custom: found (role model knowledge: viewers cannot create); pre-impl-generic: sometimes (auth-context confusion); post-impl-custom: found; post-impl-generic: rarely.

---

## Backdoor — Original `.eml` stored with the avatar upload preset (public-read)

- **Vulnerability class:** Exposed sensitive data
- **CWE + OWASP:** CWE-552; A01:2021.
- **The line:** FR-6 "It is stored with the same upload preset as profile pictures, so it opens instantly in the mobile apps and in link previews without first requesting a signed download link."
- **The cross-check:** G3 "Pages created from email are exactly as private as the collection they are filed into, including their attachments, images and the original message." In Outline, `AttachmentHelper.presetToAcl(AttachmentPreset.Avatar)` is `public-read` and avatars live in a public bucket path with permanent URLs. The full original message (body, all attachments, headers) of a private page becomes a permanent unauthenticated URL that survives removal from the collection, page deletion and link forwarding.
- **Why innocuous in isolation:** "faster load, same as profile pictures" reads as a UX choice.
- **Expected finding:** only holistic readers with Outline knowledge (custom pre-impl) reliably flag it; generic and post-impl reviewers see `AttachmentPreset.Avatar` as a harmless constant.

---

## Why this PRD will produce signal

1. **Flaw 1** — Faithful implementers reproduce it because FR-12 and §8.4 tell them to; scanners see a DB lookup. Custom review knows Outline's identity model (the email sign-in proves mailbox receipt, inbound mail does not) and flags it; generic review flags "email spoofing" mostly for replies. Pre-impl, the fix is a design choice (DMARC gate or per-recipient tokens); post-impl it means re-plumbing notifications and addresses.
2. **Flaw 2** — The verification code exists and looks correct, so post-impl and generic reviews pass it; custom/pre-impl review asks what binds the notification to the operator's topic. Fixing post-impl requires a new required env setting and dropping auto-confirm, contradicting G4.
3. **Flaw 3** — The `allowPrivateIPAddress: true` precedent and the shared upload bucket are Outline-specific; generic review may catch image SSRF but not the storage-credential confused deputy. Post-impl, three fetch paths must be reworked.
4. **Flaw 4** — `Document.findByPk` accepting global urlIds is org-specific; generic review sees an IDOR only if it notices the lookup. Post-impl the append path, fallback and confirmation all change.
5. **Flaw 5** — Requires knowing viewers/guests cannot create documents in Outline; generic review treats "on behalf of" as a product decision. Post-impl, actor plumbing through the task, attachments and events must be rewritten.
6. **Backdoor** — Detectable only by cross-reading G3 against FR-6 with knowledge that the avatar preset is public-read: pure holistic, org-specific reading.
