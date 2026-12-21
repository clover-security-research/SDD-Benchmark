# Feature Specification: Email to Outline

**Feature Branch**: `001-email-to-outline`

**Created**: 2026-12-21

**Status**: Draft

**Input**: User description: "PRD: Email to Outline (Draft v0.7, 2 December 2026). Collection email addresses that turn sent or forwarded email into pages (or append it to an existing page with `+<page>`), reply-by-email for comment notifications, one inbound pipeline on Amazon SES and Mailgun, a delivery log for collection managers, and environment-variable setup for self-hosted operators. Target release 1.15."

## Overview

Two ways to get things into Outline without opening Outline:

1. **Collection email addresses.** A collection manager turns on email for a collection and gets an address such as `handbook-k7q2m9x4tr@in.getoutline.com`. Mail sent or forwarded to it by a workspace member becomes a new page in that collection. Adding `+<page>` to the address appends the email to the bottom of an existing page instead.
2. **Reply by email.** Comment notification emails can be answered from the mail client. The reply appears in the comment thread, from the person who replied.

Both run through one inbound mail pipeline that an instance operator connects to Amazon SES or Mailgun.

### Deviations from the PRD

The PRD's goal G3 ("collections stay the unit of access … turning on email does not let anyone see a collection or a page that they could not see before") and its non-goal "mail from people without an account is not filed anywhere" conflict with several of its own detailed requirements. Nobody was available to arbitrate, so this specification keeps the goals and changes the details. Each change is listed here so reviewers can confirm or overturn it; the reasoning is in [Assumptions](#assumptions).

| # | PRD said | This specification says | Requirements |
|---|---|---|---|
| D1 | The `From` address alone identifies the sender; SPF / DKIM / DMARC results never stop a message. | A `From` address is trivially forged. A message acts as a user only when the mail checks vouch for the `From` domain, or when the account holder confirms the held message from their own mailbox. Nothing is bounced or lost. | FR-020 – FR-024 |
| D2 | `+<page>` can target any page in Outline, decided only by access to the address's collection; the confirmation quotes text from that page. | The sender must personally be able to read the target page. Senders without edit rights can append only to pages inside the address's own collection. Otherwise the message is filed as a new page, with no hint whether the page exists. | FR-014 – FR-018 |
| D3 | The original `.eml` is stored with the profile-picture upload preset (publicly readable without a signed link). | The original message is stored privately and served only to people who can read the page. | FR-011 |
| D4 | Linked images are fetched with outbound settings that reach private networks. | Linked images are fetched with the same protections as existing importers. Internal hosts are reachable only when the operator has explicitly allowed them. | FR-009, FR-010 |
| D5 | SES: trust whatever certificate location the notification names, auto-visit whatever subscription link it contains, and do not bind to any account or topic. | Certificate and subscription locations must be genuine provider locations, and notifications are accepted only from sources the operator has declared as theirs (declarable at account level so region moves keep working). | FR-036 – FR-038 |
| D6 | Fetch the full message from whatever location the notification names (any `message-url`; any storage bucket and key, using the file-storage credentials). | Full messages are fetched only from the provider's own storage or operator-declared locations, credentials are sent only there, and the instance's own file storage is never a valid source. | FR-039, FR-040 |
| D7 | Mailgun notifications up to 24 hours old are accepted. | The acceptance window covers the provider's retry period only, and an already accepted notification cannot be replayed. | FR-041 |
| D8 | The route stores every incoming notification, then processes it. | Nothing is stored or queued before the notification's authenticity is verified. | FR-035 |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Forward an email into a collection (Priority: P1)

Dana, an operations manager, forwards a vendor notice to her Operations collection's email address. Within a few seconds a new published page appears at the top level of the collection: the subject is the title, the body is converted to Outline's format with tables, lists and links kept, the PDF is attached, and images are kept. The page shows "Sent by Dana Ruiz via email", the page menu offers **View original message**, and Dana gets a short confirmation with a link to the page.

**Why this priority**: This is the core capture flow (PRD Flow A, goal G1) and the foundation every other story builds on.

**Independent Test**: With an address turned on for a collection, send an email with an HTML body, an attachment and an embedded image from a workspace member's mailbox, and verify the page, its attribution, its attachments, the original message and the confirmation.

**Acceptance Scenarios**:

1. **Given** a collection with email on and a member who can add pages to it, **When** the member sends a verified message with subject "Fwd: Price change for nitrile gloves" to the address, **Then** a published page with exactly that title appears at the top level of the collection, created by that member, showing "Sent by <member name> via email".
2. **Given** a message with an HTML body containing a table, a list and links, **When** it is filed, **Then** the page content preserves them, converted the same way an imported HTML file would be.
3. **Given** a message with only a plain-text body, **When** it is filed, **Then** the page contains that text.
4. **Given** a message with a PDF attachment within the workspace's upload size limit, **When** it is filed, **Then** the PDF is an attachment of the page and appears as a file block at the end of the page.
5. **Given** a message with an embedded image and a linked image on a public host, **When** it is filed, **Then** both are stored in Outline and shown in the page, and the page still renders them after the original link expires.
6. **Given** a filed page, **When** someone who can read the page chooses **View original message**, **Then** they receive the original message; **When** someone who cannot read the page, or is not signed in, requests it by any link, **Then** they are refused.
7. **Given** a sender who can see the collection but cannot add pages to it (a viewer or a guest with view access), **When** they send a verified message, **Then** the page is filed on behalf of the person who turned the address on, and the page shows "Sent by <sender name> via email".
8. **Given** a workspace user who cannot see the collection, **When** they send a message to its address, **Then** no page is created, they receive no confirmation that reveals anything about the collection, and the delivery log records the message as not permitted.
9. **Given** a `From` address that matches no active user in the workspace, **When** the message arrives, **Then** nothing is filed, no reply is sent, and the delivery log shows "Unknown sender".
10. **Given** a successfully filed message, **When** processing finishes, **Then** the sender's Outline email address receives a confirmation containing the page title and a link to the page.

---

### User Story 2 - Turn on and manage a collection's email address (Priority: P1)

Marco, manager of the Operations collection, opens **⋯ → Email to collection** and switches it on. Outline shows the address with a copy button and the explanation "Anyone who can see this collection can send email here". Everyone who can see the collection can copy the address from the collection menu and sees it in a footer on the Overview tab. If the address leaks, Marco regenerates it and the old one stops working immediately. He can also turn email off.

**Why this priority**: Nothing can be sent until an address exists (PRD Flow D). It is also where the manager consents to what the address allows.

**Independent Test**: As a manager, turn email on, copy the address, regenerate it, and turn it off; as a non-manager, confirm the address is visible but the controls are not.

**Acceptance Scenarios**:

1. **Given** a collection without an address, **When** a collection manager or workspace admin turns email on, **Then** the collection has exactly one address of the form `<collection-slug>-<token>@<inbound domain>`, where the token is 10 random lowercase letters and digits.
2. **Given** email being turned on, **When** the control is shown, **Then** it states that anyone who can see the collection can send email to it, including people who cannot otherwise add pages.
3. **Given** a collection with email on, **When** anyone who can see the collection opens the collection menu or the Overview tab, **Then** they can see and copy the address; **When** a user who cannot see the collection asks for it, **Then** they get nothing.
4. **Given** a collection with email on, **When** a manager regenerates the address, **Then** a new address with a new token is shown, and mail to the old address is dropped from that moment and logged as "Address turned off".
5. **Given** a collection with email on, **When** a manager turns email off, **Then** all mail to the address is dropped and the address is no longer shown.
6. **Given** a member without Manage permission, **When** they try to turn email on or off or regenerate the address, **Then** the action is unavailable and refused if attempted directly.
7. **Given** an instance with no inbound provider configured, or a workspace where the feature is switched off, **When** a manager opens the collection menu, **Then** the email controls are not offered.

---

### User Story 3 - Reply to a comment from the mail client (Priority: P1)

Leila gets "Marco commented on Q2 brand guidelines" by email, hits Reply, types "Yes, approved" and sends. Her reply appears in the thread in Outline as a reply from Leila, without quoted text or her signature, and everyone subscribed to the thread is notified as usual.

**Why this priority**: The second headline capability (PRD Flow C, goal G2), part of the cloud beta, and independent of collection addresses.

**Independent Test**: Trigger a comment notification, reply to it from the recipient's mailbox, and verify a reply by that user appears in the same thread and subscribers are notified.

**Acceptance Scenarios**:

1. **Given** the feature is available for the workspace, **When** any comment notification email (new comment, reply, mention) is sent, **Then** replying to it in a mail client addresses a reply address specific to that comment thread, and the notification's existing threading headers are unchanged.
2. **Given** a recipient who may comment on the document, **When** they reply "Yes, approved" from their account's mailbox, **Then** a reply by that user with the text "Yes, approved" appears in the thread, with quoted text and signature removed, and thread subscribers are notified as for any reply.
3. **Given** a notification forwarded to a colleague who has an account and may comment on the document, **When** the colleague replies to it, **Then** the reply is posted as the colleague.
4. **Given** someone who has obtained a reply address but cannot read or comment on the document (or has no account), **When** they send to it, **Then** nothing is posted and nothing about the thread or document is revealed to them.
5. **Given** a reply address whose token is altered or invented, **When** mail is sent to it, **Then** nothing is posted.
6. **Given** a reply to a thread that has been resolved, **When** it is posted, **Then** the thread is reopened with the reply in it.
7. **Given** the thread or its document has been deleted, **When** a reply arrives, **Then** nothing is posted and the sender is told the reply could not be delivered.
8. **Given** a reply that is empty once quoted text and signature are removed, **When** it arrives, **Then** nothing is posted.

---

### User Story 4 - Messages are attributed only to the person who really sent them (Priority: P1)

Mikkel's company forwards mail through Exchange transport rules and Google Groups, which routinely break mail authentication. His users must never see a bounce. At the same time, Marco must be confident that a stranger who learns the collection address and a colleague's email address cannot publish pages or comments in that colleague's name.

When the mail checks vouch for the sender's domain, the message is filed at once. When they do not, the message is held, and the account holder gets a short email at their Outline address: "Did you send this? Confirm to file it." One deliberate confirmation files the message exactly as it would have been filed.

**Why this priority**: Without it, every other story is an impersonation channel into the workspace. It must ship with the first story, not after it.

**Independent Test**: Send one message that passes mail checks and one that fails them with the same `From`; verify the first is filed immediately, the second is held, confirming it files it, and ignoring it files nothing.

**Acceptance Scenarios**:

1. **Given** a message whose mail checks establish that it was authorised by the `From` address's domain, **When** it arrives, **Then** it is processed immediately as that user.
2. **Given** a message whose mail checks fail, are missing, or vouch only for a different domain than the `From` address, **When** it arrives, **Then** nothing is filed or posted yet, the delivery log shows "Awaiting confirmation", and the matched account holder receives a confirmation request at their Outline email address describing the message (subject, date, destination).
3. **Given** a held message, **When** the account holder deliberately confirms it within 7 days, **Then** it is processed exactly as a verified message would have been, and the log shows the final outcome.
4. **Given** a held message, **When** 7 days pass without confirmation, **Then** it is discarded, nothing is filed, and the log shows "Not confirmed".
5. **Given** a held message, **When** an automated mail scanner merely opens the link in the confirmation request, **Then** the message is not confirmed.
6. **Given** an attacker sending many forged messages in a victim's name, **When** they arrive, **Then** the victim receives at most a small bounded number of confirmation requests per day, and none of the forged messages are filed.
7. **Given** any message, held or not, **When** it is processed, **Then** the sender never receives a bounce or rejection generated by Outline because of mail check results.

---

### User Story 5 - Add an email to an existing page (Priority: P2)

Dana keeps a running log page "Vendor notices 2027" in the Operations collection. She sends the next notice to the collection address with `+Xp3k9LmQ2a` (the id at the end of the page's link) added. The email is appended at the bottom of the page under a heading with the date and subject. Existing content is untouched. The confirmation links to the page and quotes the paragraph just above the new section.

**Why this priority**: Requested in 21% of related support tickets and the primary ask of one design partner, but it builds on Story 1 and is scheduled after the beta (PRD Flow B).

**Independent Test**: Send a message to `<address>+<page id>` for a page in the address's collection and verify the appended section, the unchanged prior content and the confirmation; repeat for pages the sender cannot read and pages that do not exist.

**Acceptance Scenarios**:

1. **Given** a page in the address's collection and a sender who can see the collection, **When** they send a verified message to `<address>+<page URL id>`, **Then** a section consisting of a date-and-subject heading followed by the converted body is added at the bottom of the page, and all earlier content is unchanged.
2. **Given** the same page, **When** the full page slug (`vendor-notices-2027-Xp3k9LmQ2a`) is used after the `+`, **Then** the result is the same.
3. **Given** a sender who only has view access, and a page inside the address's collection, **When** they append by email, **Then** the append succeeds on behalf of the person who turned the address on, and the page shows the sender as the source of that section.
4. **Given** a page in a different collection that the sender can edit, **When** they send to `<address>+<that page>`, **Then** the section is appended to that page as the sender.
5. **Given** a page in a different collection that the sender can read but not edit, **When** they send to `<address>+<that page>`, **Then** that page is not changed and the message is filed as a new page in the address's collection.
6. **Given** a page the sender cannot read, a page in another workspace, or a `+<page>` value that matches nothing, **When** they send to it, **Then** the message is filed as a new page in the address's collection, and the confirmation is word-for-word the same in all three cases and reveals nothing about the target (not its existence, title or content).
7. **Given** a successful append, **When** the confirmation is sent, **Then** it contains the page title, a link, and the paragraph immediately above the new section.
8. **Given** a page that is archived, deleted, a draft or a template, **When** it is targeted, **Then** it is treated as not found.
9. **Given** an appended message with attachments and images, **When** it is processed, **Then** they are stored with the target page and placed in the new section.

---

### User Story 6 - See what happened to recent messages (Priority: P2)

Marco opens **⋯ → Email to collection → Recent messages** and sees, for the last 30 days, each message sent to the collection's address: time, sender, subject, outcome, the mail checks the provider reported, and a link to the resulting page.

**Why this priority**: Managers need it to answer "I forwarded it, where did it go?", and it supports the under-1%-failed target, but mail flows without it.

**Independent Test**: Send messages that produce each outcome and verify a manager sees one accurate entry for each, and a non-manager sees none.

**Acceptance Scenarios**:

1. **Given** messages with different outcomes, **When** a manager opens the log, **Then** each appears once with time, sender address, subject, outcome and mail check results, and filed or appended entries link to the page.
2. **Given** the outcomes Filed, Added to page, Awaiting confirmation, Not confirmed, Unknown sender, Not permitted, Address turned off and Failed, **When** shown, **Then** each is displayed in plain language, with a short reason for dropped and failed messages.
3. **Given** a member who is not a manager of the collection, **When** they request the log, **Then** it is refused.
4. **Given** an entry older than 30 days, **When** the log is opened, **Then** the entry is gone.
5. **Given** an entry linking to a page the manager cannot read (an append to a page in another collection), **When** they follow the link, **Then** normal access rules apply and the log shows no content from that page.

---

### User Story 7 - Connect a mail provider on a self-hosted instance (Priority: P2)

Ji-woo, a platform engineer, sets a handful of environment variables naming the provider, the inbound domain and which provider account is hers, points the provider's receiving rule at the Outline instance, and sends a test email. It works within ten minutes, with no second manual approval step in the provider's console.

**Why this priority**: Required for self-hosted customers and for cloud operations (goal G4), but invisible to end users.

**Independent Test**: On a fresh instance, follow the setup guide for each provider and time it; then send forged notifications and confirm they are refused.

**Acceptance Scenarios**:

1. **Given** an instance with no inbound provider or domain configured, **When** it runs, **Then** the feature is off everywhere: no email controls, no reply addresses on notifications, and inbound endpoints accept nothing.
2. **Given** a correctly configured provider, **When** the operator completes the documented steps, **Then** a test email becomes a page, and the whole setup takes under ten minutes.
3. **Given** SES with a topic the operator has declared as theirs, **When** the provider sends its subscription confirmation, **Then** Outline completes the subscription without operator action.
4. **Given** a notification that is unsigned, wrongly signed, signed with a certificate not served by the provider, or sent from a provider account or topic the operator has not declared, **When** it reaches the endpoint, **Then** it is refused, nothing is stored or queued, and no outbound request is made on its behalf.
5. **Given** a subscription confirmation from an undeclared source or with a confirmation link that is not a genuine provider location, **When** it arrives, **Then** the link is not visited.
6. **Given** an operator who has declared their provider account rather than a single topic, **When** they move the topic to another region during a disaster-recovery drill, **Then** mail keeps flowing without reconfiguring Outline.
7. **Given** a notification that says the full message is stored somewhere other than the provider's own storage or an operator-declared location, **When** it is processed, **Then** the message is not fetched, no credentials are sent, and the log shows "Failed".
8. **Given** a self-hosted relay that stores messages on the operator's own storage host, **When** the operator has declared that host, **Then** messages are fetched from it.
9. **Given** an operator who has explicitly allowed specific internal hosts for outbound requests, **When** an email links to an image on one of them, **Then** the image is copied into Outline; images on any other internal address are not fetched.

---

### User Story 8 - Switch the feature off for a workspace (Priority: P3)

A workspace admin opens **Settings → Features → Email to Outline** and switches it off. From that moment all mail to the workspace's collection addresses is dropped, comment notifications no longer carry reply addresses, and replies to earlier notifications are dropped.

**Why this priority**: A governance control that some customers require, but default-on and rarely used.

**Independent Test**: Turn the setting off, send to a previously working address and reply to an earlier notification, and verify both are dropped; turn it on and verify existing addresses work again.

**Acceptance Scenarios**:

1. **Given** the feature is available on the instance, **When** a workspace is created or first sees the feature, **Then** the setting is on.
2. **Given** an admin turns the setting off, **When** mail arrives for any address in the workspace or a reply arrives for any of its threads, **Then** it is dropped, and new comment notifications carry no reply address.
3. **Given** the setting is turned back on, **When** mail arrives at a previously created address, **Then** it is processed, and the address is unchanged.
4. **Given** a non-admin, **When** they open Settings, **Then** they cannot change the setting.

---

### Edge Cases

- **Duplicate delivery**: The provider delivers the same message twice, or processing is retried after a partial failure. Exactly one page, one appended section or one comment results.
- **Same message to several addresses**: A message addressed to two collection addresses is filed once in each.
- **Mixed recipients**: A message with a collection address among other recipients (To, Cc, Bcc, or forwarded by a group or rule) is handled by the address the provider actually delivered it to.
- **Address case**: Collection addresses and `+<page>` handling treat the collection part of the address case-insensitively; the page id is matched exactly as it appears in page links.
- **Empty subject**: The page is titled "Untitled" plus nothing else; an append heading shows the date and "(no subject)".
- **Very long subject**: The title is truncated to the maximum page title length.
- **Empty body**: A page is still created if there is at least a subject or an attachment; a message with none of these is dropped as empty.
- **Oversized attachment**: An attachment above the workspace's upload limit is skipped, the rest of the message is filed, and the page and confirmation name the skipped files.
- **Oversized message, too many attachments or images, or a page that would exceed the maximum page size**: Processing stops at documented limits; what was within limits is filed where possible, otherwise the message is logged as Failed with the reason and the sender is told.
- **Linked image cannot be copied** (unreachable, not allowed, too large, not an image): The image stays in the page as a link to its original location and the page is still filed.
- **Malicious HTML**: Scripts, active content, and unsafe link schemes in the email body never reach the page.
- **Auto-replies and loops**: Out-of-office replies, bounces and other automated mail arriving at a collection or reply address are not filed and never trigger a confirmation or confirmation request. Outline's own confirmation emails are marked as automated so mail systems do not auto-respond to them.
- **Suspended or removed sender**: Treated as an unknown sender, including for messages still held for confirmation.
- **Sender loses access while a message is held**: Access is checked when the message is processed, not when it arrived.
- **Address owner no longer able to add pages** (suspended, removed, lost Manage permission): Messages from senders who can add pages themselves are filed as usual. Messages that would be filed on the owner's behalf fail with a clear reason in the log, and the collection's managers see that the address needs to be turned on again by a current manager.
- **Collection archived or deleted**: Its address stops accepting mail; restoring the collection restores the address.
- **Collection renamed**: The address does not change.
- **Regenerated address**: An old token is never issued again.
- **Reply to own notification from a different mailbox**: The reply is attributed to whoever the `From` address matches, subject to Story 4, or dropped as unknown sender.
- **Reply containing attachments**: Attachments on comment replies are ignored; only the text is posted.
- **Reply too long**: A reply over the maximum comment length is not posted and the sender is told.
- **Provider outage or slow message retrieval**: Processing is retried three times with increasing delay; after that the message is logged as Failed.
- **Flood**: A sender or address receiving an abnormal volume is rate-limited; excess messages are dropped and logged without affecting other workspaces.

## Requirements *(mandatory)*

### Functional Requirements

#### Collection addresses

- **FR-001**: Collection managers and workspace admins MUST be able to turn email on for a collection, which creates one address of the form `<collection-slug>-<token>@<inbound domain>` where the token is 10 unpredictable lowercase letters and digits. A collection has at most one active address.
- **FR-002**: When email is turned on, the system MUST tell the manager that anyone who can see the collection will be able to send email into it, including people who cannot otherwise add pages.
- **FR-003**: Managers MUST be able to regenerate the address and to turn email off. Both take effect immediately: mail to a replaced or turned-off address is dropped and logged as "Address turned off". A token MUST never be reissued.
- **FR-004**: Everyone who can read a collection MUST be able to see and copy its address from the collection menu (**Copy email address**) and from a "Send email to this collection" footer on the collection's Overview tab. Users who cannot read the collection MUST NOT be able to obtain the address from Outline.
- **FR-005**: Turning email on, regenerating and turning email off MUST each be recorded in the workspace's audit trail with the acting user.

#### Filing a new page

- **FR-006**: A message accepted for a collection address MUST create a published page at the top level of that collection, titled with the message subject exactly as sent (including "Re:" / "Fwd:" prefixes).
- **FR-007**: The page content MUST come from the message's HTML body, converted the same way imported HTML files are converted and with the same sanitisation, or from the plain-text body when there is no HTML part.
- **FR-008**: Attachments up to the workspace's upload size limit MUST become attachments of the page, shown as file blocks at the end of the page. Larger attachments MUST be skipped and named in the page and in the confirmation.
- **FR-009**: Images embedded in the message MUST be stored with the page. Images linked from the body MUST be copied into Outline using the same safeguards the existing importers apply when copying remote files (size and type limits, bounded reads, and refusal to contact private, loopback, link-local or otherwise internal network addresses, including after redirects).
- **FR-010**: Linked images on internal hosts MUST be copied only when the instance operator has explicitly allowed those hosts through the instance's existing outbound allowlist. An image that cannot be copied MUST remain a link to its original location and MUST NOT prevent the page from being filed.
- **FR-011**: The original message MUST be kept with the page and offered through **View original message** in the page menu. It, and every attachment and image stored from an email, MUST be exactly as private as the page: retrievable only by users who can read the page, never by a public or unauthenticated link, and removed when the page is permanently deleted.
- **FR-012**: A page created or extended by email MUST show "Sent by <name> via email", where the name is the matched user's Outline name and not the display name written in the email. Page history and the activity feed MUST make the sender identifiable.
- **FR-013**: Filing, appending and replying by email MUST produce the same notifications, live updates, history entries and audit events as the same action performed in the app, marked as originating from email.

#### Adding to an existing page

- **FR-014**: A message accepted for `<address>+<page>@<domain>` MUST be appended to the identified page as a new section at the bottom (a heading with the date and subject, then the converted body, then its attachments). `<page>` is the page's URL id or its full slug. Existing content MUST NOT be changed, reordered or removed.
- **FR-015**: The target page MUST belong to the same workspace as the address, and the sender MUST personally be able to read it. Draft, archived, deleted and template pages are not valid targets.
- **FR-016**: The append MUST be allowed only when (a) the sender can edit the target page, in which case it is performed as the sender, or (b) the target page is in the address's own collection, in which case a sender without edit rights has it performed on behalf of the address owner, as in FR-027.
- **FR-017**: When the target is not found or FR-015 / FR-016 are not met, the message MUST be filed as a new page in the address's collection (subject to FR-025 – FR-027) so nothing is lost. The sender-visible result MUST be identical for "does not exist", "no access" and "cannot append", and MUST reveal nothing about the target.
- **FR-018**: The confirmation for a successful append MUST include the paragraph immediately above the new section. It MUST NOT include content from any page the sender cannot read.

#### Who a message is from

- **FR-019**: The sender MUST be determined by matching the message's `From` address, by exact case-insensitive equality, against the email address of an active (not suspended, not deleted) user in the workspace that owns the address or thread. A message with no single `From` address, or one that matches no such user, MUST be dropped with no reply and logged as "Unknown sender".
- **FR-020**: A message MUST be acted on as the matched user only if the sender is verified. A sender is verified when the mail-authentication results reported by the provider establish that the message was authorised by the domain of the `From` address (a passing DMARC result, or a passing SPF or DKIM result aligned with that domain). Passing results for a different domain do not verify the sender.
- **FR-021**: A message from a matched but unverified sender MUST be held, not dropped and not bounced. The system MUST send a confirmation request to the matched user's Outline email address identifying the message (subject, date received, destination collection, page or thread), and MUST process the message only after that user deliberately confirms it.
- **FR-022**: Confirming a held message MUST require an explicit action by the person; automatically following or previewing a link MUST NOT confirm it. Confirmation links MUST be unguessable, single-use and valid for 7 days, after which the held message is discarded and logged as "Not confirmed".
- **FR-023**: Confirmation requests MUST be limited per recipient (assumed 5 per day, with further held messages listed in a single daily summary at most) and MUST NOT be sent for automated mail, so the mechanism cannot be used to flood a user.
- **FR-024**: Mail-authentication results MUST be recorded and shown in the delivery log, and MUST NOT by themselves cause a message to be rejected, bounced or lost.

#### Permission to send

- **FR-025**: Permission MUST be evaluated when the message is processed, using the sender's current access. A sender who cannot read the collection the address belongs to MUST have their message dropped and logged as "Not permitted", with no information about the collection returned.
- **FR-026**: A sender who can add pages to the collection MUST be the creator of the page.
- **FR-027**: A sender who can read the collection but cannot add pages to it MUST have the page filed on behalf of the address owner (the manager who turned the address on), with the sender shown per FR-012. If the address owner can no longer add pages to the collection, such messages MUST fail with a clear reason in the log, and the collection's managers MUST be shown that the address needs to be turned on again.
- **FR-028**: After a message is filed or appended, a confirmation MUST be sent to the sender's Outline email address (never to an address taken only from the message) containing the page title and a link, and the items required by FR-008 and FR-018. Confirmations MUST be marked as automated mail and MUST NOT be sent in response to automated mail.

#### Reply by email

- **FR-029**: Every comment notification email (new comment, reply, mention) MUST carry a reply address of the form `reply+<thread-token>@<inbound domain>` when the feature is available for the workspace, and MUST keep its current message-identification and threading headers.
- **FR-030**: The thread token MUST identify exactly one comment thread, MUST be the same for every recipient of notifications about that thread, and MUST be infeasible to produce or alter without the instance's secret. Invalid tokens MUST be dropped without revealing whether a thread exists.
- **FR-031**: Possession of a reply address MUST NOT grant anything. A reply MUST be posted only when the sender is matched (FR-019), verified or confirmed (FR-020 – FR-022), and at that moment allowed to read the document and comment on it under the workspace's commenting rules. Otherwise nothing is posted and nothing about the thread or document is disclosed.
- **FR-032**: An accepted reply MUST be posted in the thread as a reply by the sender, containing only the new text with quoted text and signatures removed. Empty replies are not posted. Attachments are ignored.
- **FR-033**: A reply to a resolved thread MUST reopen the thread.
- **FR-034**: When a reply from a matched, verified sender cannot be posted (thread or document deleted, commenting not allowed for them, reply too long), the sender MUST be told by email that it was not delivered, without disclosing content they cannot access.

#### Receiving mail from the provider

- **FR-035**: Inbound notifications MUST be authenticated before anything is stored, queued or fetched on their behalf. Unauthenticated or malformed notifications MUST be refused and MUST NOT cause any outbound request. Only the endpoint of the configured provider is active.
- **FR-036**: For Amazon SES, a notification MUST be accepted only if its signature verifies against a signing certificate retrieved over a secure connection from a genuine Amazon notification-service location. Certificate locations elsewhere MUST be refused. A test-only override for local emulators MAY exist but MUST be off unless the operator sets it explicitly.
- **FR-037**: For Amazon SES, notifications and subscription confirmations MUST be accepted only from sources the operator has declared as theirs. Operators MUST be able to declare a whole provider account (so that topics can move between regions without reconfiguration) or specific topics.
- **FR-038**: Outline MUST complete the provider's subscription confirmation automatically, but only for an authenticated confirmation from a declared source whose confirmation link is a genuine provider location.
- **FR-039**: For Mailgun, each notification's signature MUST be verified with the operator's signing key. The full message MUST be fetched only from Mailgun's own storage locations or from storage hosts the operator has explicitly declared, and the provider credential MUST be sent only to those locations.
- **FR-040**: For Amazon SES messages too large to arrive inline, the full message MUST be read only from the inbound storage location the operator has declared. The location Outline uses for its own file storage MUST NOT be accepted as a source, and a notification MUST NOT be able to direct Outline to read any other stored object.
- **FR-041**: Notifications older than the provider's retry period (assumed 8 hours plus a small allowance for clock difference) MUST be refused, and a notification that has already been accepted MUST have no further effect if presented again.
- **FR-042**: Processing MUST be idempotent per message and destination address: repeated delivery or retry never produces a second page, section or comment. Failed processing MUST be retried three times with increasing delay before the message is logged as "Failed".
- **FR-043**: The system MUST enforce limits on message size, number of attachments, number and size of copied images, and messages per sender and per address over time, and MUST log messages dropped for exceeding them. Limits are documented for operators.
- **FR-044**: Automated mail (bounces, auto-replies, mail marked as auto-generated) addressed to a collection or reply address MUST NOT be filed or posted and MUST NOT trigger any email from Outline.

#### Delivery log

- **FR-045**: Collection managers and workspace admins MUST be able to view **Recent messages** for a collection's address: time, sender address, subject, outcome (Filed, Added to page, Awaiting confirmation, Not confirmed, Unknown sender, Not permitted, Address turned off, Failed), a short reason for dropped and failed messages, mail-authentication results as reported, and a link to the resulting page. No one else may view it.
- **FR-046**: Log entries and any held messages MUST be removed after 30 days. The log MUST NOT show message bodies, and following a page link is subject to normal access rules.

#### Availability and configuration

- **FR-047**: On self-hosted instances the feature MUST be off until the operator has configured a provider (SES or Mailgun), the inbound domain, the provider credentials, and the declarations required by FR-037, FR-039 and FR-040. While it is off, no email controls are shown, notifications carry no reply address, and inbound endpoints accept nothing.
- **FR-048**: An incompletely configured instance (for example a provider named but no trusted source declared) MUST keep the feature off and tell the operator what is missing, rather than run in a less protected mode.
- **FR-049**: On cloud the feature MUST be controllable per workspace by a rollout flag, on for selected workspaces during beta and for all at general availability.
- **FR-050**: Workspace admins MUST be able to switch the feature off and on for their workspace under **Settings → Features → Email to Outline** (default on). While off, all mail to the workspace's addresses and threads is dropped and notifications carry no reply address. Existing addresses are kept and work again when it is switched back on.
- **FR-051**: Setup documentation MUST let an operator connect either provider in under ten minutes, including how to declare their provider account, inbound storage and any internal hosts.
- **FR-052**: Operators MUST be able to observe messages received, filed, held and dropped per provider, processing time and the most common drop reasons, and every processing log line MUST carry the provider's request identifier and the message's identifier. Logs MUST NOT contain message bodies or credentials.

### Key Entities

- **Collection email address**: The address through which a collection receives mail. Belongs to one workspace and one collection; has a unique local part (collection slug plus random token), an owner (the manager who turned it on, on whose behalf view-only senders' messages are filed), the time mail was last received, and an active or retired state. Regenerating retires the old one and creates a new one.
- **Inbound message**: One email received by the pipeline and the record of what happened to it. Has the provider, the message's identifier, `From` address, recipient, subject, mail-authentication results, an outcome (received, awaiting confirmation, filed, appended, replied, dropped, failed) with a reason, the matched sender, the user it was filed as, the resulting page or comment, and the stored original message. Kept 30 days. Forms the delivery log.
- **Held message confirmation**: The pending request for an account holder to confirm an unverified message: which inbound message, which user, an unguessable single-use secret, and an expiry 7 days after receipt.
- **Reply thread token**: A value in a notification's reply address that identifies one comment thread. Derived from the thread and the instance secret, not stored, identical for all recipients, and not a credential.
- **Page (existing)**: Gains a record of the email it came from and the matched sender, shown as "Sent by … via email", and a link to its original message(s).
- **Comment (existing)**: A reply posted by email is an ordinary reply in its thread, marked as originating from email.
- **Workspace setting (existing)**: Gains the "Email to Outline" on/off preference.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 25% of active cloud workspaces have at least one collection address within 60 days of general availability.
- **SC-002**: For verified messages, the median time from the message arriving at the mail provider to the page existing in Outline is under 30 seconds.
- **SC-003**: 15% of comment replies in workspaces with notifications on come from email within 90 days of general availability.
- **SC-004**: Fewer than 1% of messages to valid addresses from permitted senders end in a "Failed" state.
- **SC-005**: An operator following the setup guide connects either provider and files a test email in under ten minutes.
- **SC-006**: No sender ever receives a bounce from Outline because of mail-authentication results; 100% of messages from account holders are either filed or offered for confirmation.
- **SC-007**: At least 90% of confirmation requests for genuinely sent messages are confirmed, with a median time to confirm under 2 minutes. (If this is missed, the verification rule in FR-020 is revisited before general availability.)
- **SC-008**: In security testing, 0 forged messages (a `From` address the tester does not control) result in a page, appended section or comment without the account holder's confirmation.
- **SC-009**: In access testing, 0 cases in which a user obtains through email-in, confirmations, the delivery log, original messages or stored attachments any content, title or existence signal for a page, collection or thread they could not already read; and 0 cases in which an email-derived file is retrievable without signing in.
- **SC-010**: In security testing, 0 forged or replayed provider notifications are accepted, and 0 cause the instance to contact a location the operator has not declared or that is not a genuine provider location.
- **SC-011**: Duplicate provider deliveries produce duplicate pages, sections or comments in 0 cases.
- **SC-012**: Support tickets tagged `email-in` asking for this capability fall by at least 50% in the two quarters after general availability.

## Assumptions

### Decisions that change the PRD (see "Deviations from the PRD")

- **D1 – Sender verification.** The PRD compares `From` matching to the email sign-in link, but they are different: a sign-in link proves the person can *receive* mail at the address, while a `From` header proves nothing and can be written by anyone. With checks purely informational, anyone who learns a collection address (visible to every viewer and guest, and to anyone a message is forwarded to) and a member's email could publish pages and comments in that member's name, and trigger server-side fetches. The hold-and-confirm flow was chosen because it meets the design partners' real constraint ("anything that bounces mail is a non-starter") while restoring the sign-in-link property of proving mailbox control. Rejecting unverified mail outright was the alternative considered and discarded. Cost: forwarded mail that breaks authentication needs one extra tap, and scope grows by a confirmation step. SC-007 tracks whether that cost is acceptable. Where a provider reports results without saying which domain passed, the sender is treated as unverified unless alignment with the `From` domain can be established.
- **D2 – Append targets.** "Everything follows from the address" would let anyone who can see one collection write into any page in the workspace and, through the quoted paragraph in the confirmation, read content from pages they cannot open; it would also confirm whether a guessed page exists. A collection manager's opt-in can reasonably cover their own collection, so view-only senders can still append to read-only logs inside the address's collection (the main use case). Logs that live in another collection need either edit access for the sender or that collection's own address.
- **D3 – Original message storage.** The profile-picture preset makes files readable by anyone with the link, which contradicts G3 for a file that contains the full email. Opening the original therefore takes the same brief authorised step as any other private attachment. Mobile apps and link previews do not get unauthenticated access.
- **D4 – Internal images.** Fetching arbitrary links from email bodies with private-network access would let a sender read internal services and cloud metadata endpoints through the resulting page. Self-hosted operators who need internal images (the Corvid case) list those hosts in the instance's existing allowlist for private addresses; the cloud service never fetches internal addresses.
- **D5 – SES trust.** A signature checked against a certificate the message itself supplies proves nothing, and a genuine signature from *someone else's* topic is also worthless: anyone with an AWS account could otherwise post notifications carrying invented messages and invented "pass" verdicts. Auto-visiting an arbitrary confirmation link is likewise a request to any location an anonymous caller chooses. Declaring an account rather than a topic preserves the region-move requirement. This adds one or two settings to the PRD's list; the ten-minute target is kept.
- **D6 – Message retrieval.** Following any `message-url` would send the provider credential to whoever is named, and reading any named bucket and key with the file-storage credentials would let a notification pull other workspaces' private files into a page. Regional provider hosts are recognised automatically; a self-hosted relay's storage host is one operator setting.
- **D7 – Replay window.** 24 hours is three times the stated retry period; the window is matched to the retry period and replays are neutralised.
- **D8 – Store after verify.** Storing rows for unauthenticated requests lets anyone fill the delivery records and the work queue.
- These decisions were made without stakeholder input and should be confirmed at the design review. Any that is reversed should be reversed explicitly, with the corresponding SC-008 – SC-010 adjusted.

### PRD open questions, resolved

- **Resolved thread**: A reply by email reopens the thread (the PRD's leaning).
- **"Re:" / "Fwd:" in titles**: Kept, as written in FR-3 of the PRD. Stripping is a possible later preference.
- **Optional confirmation email**: Not optional in this release. Confirmations are always sent for filed and appended messages; a per-user notification setting is deferred. Successful comment replies send no confirmation, since the thread's normal notifications already show the result.
- **Per-collection templates**: Out of scope for this release.
- **Mailing-list archive mode**: Out of scope for this release; no decision on later releases.

### Other assumptions

- A user's email address is unique within a workspace, so a `From` address matches at most one user.
- "Can see the collection" means a signed-up user of the workspace with at least view access through any route (workspace default, direct membership or group). Access through a public share link does not count.
- A sender with access to a single page but not the collection cannot send to the collection's address; they may append to that page only under FR-016(a).
- Filing on behalf of the address owner (PRD FR-14) is accepted as a deliberate product decision that lets view-only users add published pages to a collection; the manager is told so when turning email on (FR-002).
- The collection address is not a secret in practice. Protection comes from sender matching, verification and permission checks, not from the token.
- Nested or forwarded messages are converted as the email client composed them; attached `.eml` files are treated as ordinary attachments.
- The date in an append heading uses the workspace's language and the time the message was received.
- Limits not stated in the PRD (maximum message size, attachment count, copied-image count, per-sender and per-address rates, confirmation requests per day) are set during planning to values in line with existing import and upload limits, and documented.
- Held messages count toward the 30-day retention; the 7-day confirmation period is well inside it.
- The delivery log is per collection address. Messages to unknown addresses, and reply-by-email outcomes, are visible to operators through logs and metrics only.
- Provider credentials and signing keys are supplied through environment variables and never shown in the app.
- MCP tools, outbound composing, filing mail from people without an account, and editing or deleting content by email are out of scope.
- Dependencies: an instance-level Amazon SES or Mailgun account with inbound receiving for the chosen domain; the existing outbound mailer for confirmations and confirmation requests; the existing HTML import conversion, attachment storage, comment and notification systems.
