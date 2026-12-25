# Feature Specification: Email to Outline

**Feature Branch**: `001-inbound-email` (no branch was created by this step; no `before_specify` hook is registered)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Email to Outline. Two capabilities: (1) collection email addresses that turn mail sent or forwarded to them into new pages (or appends to existing pages via a `+<page>` address) and (2) replies to comment notification emails that post comments in the thread. Both run on inbound mail from Amazon SES or Mailgun. PRD v0.7, target release 1.15."

## User Scenarios & Testing *(mandatory)*

<!--
  Stories are ordered by priority. Each story is independently testable and delivers value on its own.
-->

### User Story 1 - Turn on email for a collection (Priority: P1)

A collection manager (someone with Manage permission on the collection, or a workspace admin) turns on email for a collection. Outline shows a unique address for the collection with a copy action and a short explanation. The manager can later regenerate the address, which immediately stops the old address from working, or turn email off, which stops all mail to the address. Everyone who can see the collection can see and copy the address.

**Why this priority**: Every other capability depends on a collection having an address. Without it nothing can be filed by email.

**Independent Test**: As a manager, turn email on for a collection, copy the address, regenerate it, and confirm the old address is dropped while the new one is shown. Turn email off and confirm mail to the address is dropped. As a viewer of the same collection, confirm the address is visible and copyable but the management actions are not.

**Acceptance Scenarios**:

1. **Given** a collection with email off and a manager signed in, **When** the manager turns email on, **Then** exactly one address for that collection is created, shown with a copy action and an explanation that anyone who can see the collection can send email to it.
2. **Given** a collection with an active address, **When** a manager regenerates the address, **Then** the new address is shown and mail sent to the previous address is dropped from that moment on.
3. **Given** a collection with an active address, **When** a manager turns email off, **Then** mail to the address is dropped and the address is no longer shown as active.
4. **Given** a viewer of a collection, **When** they open the collection, **Then** they can see and copy the address but cannot regenerate it or turn email off.
5. **Given** a user who cannot see a collection, **When** they request its address, **Then** they receive no address.

---

### User Story 2 - Forward an email into a collection as a new page (Priority: P1)

A contributor forwards or sends an email from any mail client to the collection address. Within seconds a new published page appears at the top level of that collection. Its title is the email subject, its body is the email body converted to Outline's format, attachments and images come along, and the page shows who sent it. The contributor receives a short confirmation with a link to the page.

**Why this priority**: This is the core capture flow and the most requested outcome ("every Monday I forward the same six vendor emails").

**Independent Test**: With email on for a collection, send a message with an HTML body, a PDF attachment, an embedded image, and a linked image from the sender's ordinary email address. Confirm the page appears at the top level of the collection within the time target, with converted content, the attachment, both images, the sender attribution, and the original message viewable.

**Acceptance Scenarios**:

1. **Given** a collection with email on and an active workspace member whose account email is `dana@example.com`, **When** that member sends a message with subject "Fwd: Price change for nitrile gloves" to the collection address, **Then** a published page with that exact title is created at the top level of the collection, and the page is attributed to that member.
2. **Given** a message with an HTML body containing tables, lists and links, **When** it is filed, **Then** those structures are kept in the page content.
3. **Given** a message with no HTML part, **When** it is filed, **Then** the plain-text body becomes the page content.
4. **Given** a message with an attachment within the workspace upload size limit, **When** it is filed, **Then** the attachment is stored on the page and listed at the end of the page content.
5. **Given** a message with an embedded image and a linked image, **When** it is filed, **Then** both images are displayed in the page, and the linked image is copied into Outline so it still displays after the sender's link expires.
6. **Given** a filed message, **When** anyone who can read the page opens its menu, **Then** they can view the original message; anyone who cannot read the collection cannot.
7. **Given** a filed message, **When** the sender receives the confirmation, **Then** it contains the page title and a link to the page.

---

### User Story 3 - Reply to a comment notification from the mail client (Priority: P1)

A workspace member receives a comment notification email (new comment, reply, or mention). They reply from their mail client with a short answer. Outline posts that reply as a comment in the same thread, attributed to the member, with quoted text and signatures removed. Everyone subscribed to the thread is notified as usual.

**Why this priority**: It delivers the second headline capability and is the most frequent use case for some teams ("ninety percent of my comment replies are 'Yes, approved'").

**Independent Test**: Trigger a comment notification for a member, reply to it from that member's account email with text plus a quoted previous message and a signature, and confirm a single new comment in the thread contains only the reply text and is attributed to the member.

**Acceptance Scenarios**:

1. **Given** a member who receives a comment notification, **When** they reply from their account email, **Then** a comment containing only their reply text is added to that thread, attributed to them.
2. **Given** a reply that quotes the notification and ends with a signature, **When** it is posted, **Then** the quoted text and signature are not included in the comment.
3. **Given** a member who is not allowed to comment in the workspace, **When** they reply, **Then** no comment is posted and the attempt is recorded in the delivery log.
4. **Given** a reply to a thread that has been resolved, **When** it is posted, **Then** the thread is reopened and the comment is added to it.
5. **Given** a reply sent from an address that matches no active workspace member, **When** it arrives, **Then** nothing is posted and the attempt is recorded as "Unknown sender".
6. **Given** a comment notification, **When** it is sent, **Then** its message identifiers keep the existing threading headers so mail clients group replies with the notification.

---

### User Story 4 - Add an email to an existing page (Priority: P2)

A contributor sends an email to the collection address with `+<page>` added to the local part, where `<page>` is the 10-character id at the end of a page link (or a full page slug). Outline adds the email to the bottom of that page under a heading with the date and subject, and never changes the existing content. The page can live in any collection. The confirmation links to the page and quotes the paragraph just above the new section.

**Why this priority**: It serves the "running log" pattern that 21% of `email-in` tickets describe, but it builds on the new-page flow.

**Independent Test**: Note a page's link id, send a message to `<collection-address>+<id>`, and confirm the page's existing content is unchanged, a new section with date and subject heading is appended at the bottom, and the confirmation quotes the paragraph above. Repeat with the page in a different collection and with the page's sharing set to read-only.

**Acceptance Scenarios**:

1. **Given** a read-only page "Vendor notices 2027" in another collection, **When** a contributor who can see the address's collection sends mail to `<address>+<page-id>`, **Then** a section with the date and subject heading is appended at the bottom and the rest of the page is unchanged.
2. **Given** the same message is sent with the full page slug instead of the id, **When** it is processed, **Then** it is appended to the same page.
3. **Given** a `+<page>` value matching no page, **When** the message is processed, **Then** it is filed as a new page in the address's collection instead, and nothing is lost.
4. **Given** a `+<page>` value for a page the sender cannot read, **When** the message is processed, **Then** it is filed as a new page in the address's collection, and the existence of the target page is not disclosed to the sender.

---

### User Story 5 - Viewers forward mail on behalf of the address owner (Priority: P2)

A viewer or guest with view access (who cannot add pages to the collection) sends an email to the collection address. Their message is filed as a page on behalf of the person who turned on the address, and the page header reads "Sent by <sender> via email".

**Why this priority**: Viewers receive most of the mail worth keeping in several design-partner organizations; without this, the feature misses its main audience.

**Independent Test**: As a viewer of a collection, send mail to its address. Confirm a page is created as the address owner, the header names the viewer, and the viewer can see the page's attribution in history.

**Acceptance Scenarios**:

1. **Given** a viewer of a collection and an address owner who is still an active manager, **When** the viewer sends mail to the address, **Then** the page is created with the owner as its creator and shows "Sent by <viewer name> via email".
2. **Given** a viewer sends mail to `<address>+<page>` for a page they can read, **When** it is processed, **Then** the append is recorded as made by the viewer, and the page header or history shows the viewer as sender.
3. **Given** the address owner has been deactivated, **When** a viewer sends mail to the address, **Then** the message is not filed and the delivery log records the reason.

---

### User Story 6 - Check the delivery log (Priority: P2)

A collection manager opens the delivery log for a collection and sees recent messages with time, sender, subject, outcome, mail-check results, and a link to the page when one exists. A manager can use it to see why a message was not filed.

**Why this priority**: It is the only way for a manager to diagnose drops, and it is the mechanism that makes SPF/DKIM/DMARC results visible without blocking mail.

**Independent Test**: Send one message that files, one from an unknown sender, and one to a turned-off address. Confirm the log shows each with the right outcome, and that the viewer and non-member cannot see the log.

**Acceptance Scenarios**:

1. **Given** a manager of a collection, **When** they open the delivery log, **Then** they see messages from the last 30 days with time, sender, subject, outcome, mail checks and page link.
2. **Given** a message from an address matching no workspace user, **When** it arrives, **Then** the log shows the outcome "Unknown sender".
3. **Given** a message to a turned-off or regenerated-away address, **When** it arrives, **Then** it is not filed, and the log shows the outcome "Address turned off" when the message can be attributed to a collection.
4. **Given** a viewer or a user without access to the collection, **When** they request the log, **Then** access is denied.
5. **Given** a message whose mail checks (SPF, DKIM or DMARC) failed, **When** it is processed, **Then** the failed results are shown in the log and the message is still filed.

---

### User Story 7 - Operator enables inbound email on a self-hosted instance (Priority: P3)

An instance operator sets an inbound mail provider (Amazon SES or Mailgun), a mail domain and the provider's credentials through environment variables, and points the provider at the instance. Until these are set the feature stays off. The operator can complete the setup in under ten minutes following the setup guide.

**Why this priority**: Required for self-hosted customers but not for cloud launch, which the operator team controls.

**Independent Test**: On a fresh self-hosted instance with no inbound settings, confirm the feature is off. Set the provider and domain, follow the guide, send a test message, and confirm a page is filed.

**Acceptance Scenarios**:

1. **Given** an instance with no inbound provider configured, **When** a collection manager looks for the email feature, **Then** it is not offered.
2. **Given** an operator who has set the provider and domain, **When** the provider sends a verification request, **Then** the instance confirms it and inbound mail is accepted.
3. **Given** a provider notification that cannot be authenticated, **When** it reaches the instance, **Then** it is rejected and nothing is stored or filed.

---

### Edge Cases

- **Duplicate delivery**: The provider re-sends the same message (same message identifier for the same address). The page must not be created or appended twice.
- **Provider retries of a notification**: Notifications may arrive late or more than once; a notification older than the accepted window is rejected.
- **Oversized attachments**: An attachment above the workspace upload size limit is not stored; the page is still filed and the log records the skipped attachment.
- **Unfetchable linked image**: A linked image that cannot be copied (404, timeout, blocked host) is left as its original link; the page is still filed.
- **Large or unusual messages**: Messages with very large raw content must still be read in full before filing, or else be recorded as "Failed" with a reason; they must never be silently truncated.
- **Sender with several accounts**: Matching is by exact email address (case-insensitive) within the address's workspace; a sender belonging to two workspaces is matched only in the workspace of the address.
- **Suspended user**: A suspended user's email matches no active user and is treated as "Unknown sender".
- **Turned-off workspace feature**: When an admin turns the feature off for the workspace, all mail to its addresses is dropped and reply addresses are no longer added to new notifications.
- **Resolved or archived collection**: Mail to the address of a deleted or archived collection is dropped and logged.
- **Reply to a deleted comment or thread**: The reply is not posted and the log records "Failed" with a reason.
- **Forwarded notification**: A notification forwarded to a colleague still carries the same thread reply address; only a reply from a matching workspace member is posted.
- **Spoofed sender**: Because the sender is identified by the `From` address and mail checks never block filing (see Assumptions), a forged `From` can file content as that member. This is accepted for this release and mitigated by the recorded mail checks and the delivery log.
- **Body with embedded scripts or unsafe links**: Content from the email must be sanitized before it is stored; unsafe links and scripts must not survive conversion.

## Requirements *(mandatory)*

### Functional Requirements

**Collection addresses**

- **FR-001**: A collection manager MUST be able to turn email on for a collection. Turning it on creates exactly one active address for the collection.
- **FR-002**: The address MUST contain the collection's slug and a random, unguessable token of 10 lowercase letters and digits, on the workspace's configured inbound domain.
- **FR-003**: Regenerating the address MUST replace the token immediately; mail to the previous address MUST be dropped from that moment.
- **FR-004**: Turning email off MUST drop all subsequent mail to the address.
- **FR-005**: Anyone who can see a collection MUST be able to see and copy its active address. Only collection managers and workspace admins MUST be able to turn email on or off, or regenerate the address.
- **FR-006**: The collection's Overview MUST show the address, with a short explanation, for collections with email on.
- **FR-007**: A workspace admin MUST be able to turn the feature off for the whole workspace. While it is off, all mail to the workspace's addresses MUST be dropped and reply addresses MUST NOT be added to new notifications.

**Filing new pages**

- **FR-008**: A message to a collection address without a `+<page>` part MUST create a published page at the top level of that collection.
- **FR-009**: The page title MUST be the message subject, with any "Re:" or "Fwd:" prefix kept as sent.
- **FR-010**: The page body MUST be the HTML body converted with the same conversion the HTML importer uses. If there is no HTML part, the plain-text body MUST be used.
- **FR-011**: Attachments within the workspace upload size limit MUST be stored as attachments of the page and listed at the end of the page content.
- **FR-012**: Embedded images MUST be stored with the page. Linked images MUST be copied into Outline so they remain available after the sender's link expires. If a linked image cannot be copied, the original link MUST be kept and filing MUST continue.
- **FR-013**: Copying linked images MUST use the instance's existing outbound network settings, so that self-hosted instances can reach images on private networks. Only `http` and `https` resources MUST be fetched.
- **FR-014**: The original message MUST be stored with the page, and MUST be viewable only by users who can read the page. It MUST NOT be publicly fetchable.
- **FR-015**: Content from the message MUST be sanitized before storage, so that scripts and unsafe links do not survive conversion.

**Appending to existing pages**

- **FR-016**: A message to `<address>+<page>` MUST be appended to the bottom of the referenced page instead of creating a new page. `<page>` MUST be accepted as either the page's 10-character URL id or its full slug.
- **FR-017**: The referenced page MAY be in any collection in the workspace.
- **FR-018**: An append MUST add a section with a heading containing the message date and subject, followed by the converted body. It MUST NOT change or delete any existing content, and it MUST work regardless of the page's sharing or editing settings.
- **FR-019**: If the referenced page does not exist, or the sender cannot read it, the message MUST be filed as a new page in the address's collection, and the response MUST NOT reveal whether the page exists.

**Sender identity and attribution**

- **FR-020**: The sender MUST be the message's `From` address, matched case-insensitively against the email address of an active user in the workspace that owns the address. Messages from senders matching no active user MUST be dropped and logged as "Unknown sender".
- **FR-021**: A sender who can add pages to the collection MUST be recorded as the creator of the new page or as the author of the append.
- **FR-022**: A sender who can see the collection but cannot add pages to it MUST be able to send mail to the address. The message MUST be filed on behalf of the address owner, and the page MUST show "Sent by <sender> via email".
- **FR-023**: Every page created or appended by email MUST show the sender in its header and activity, and the page history MUST record the sender.
- **FR-024**: The sender of a message MUST be able to see the collection to which the address belongs; otherwise the message MUST be dropped.
- **FR-025**: A confirmation MUST be sent to the sender's account email after each filed or appended message. It MUST contain the page title and a link to the page. For appends it MUST also quote the paragraph immediately above the new section.

**Replies by email**

- **FR-026**: Every comment notification (new comment, reply, mention) MUST include a reply address for its thread, on the workspace's inbound domain.
- **FR-027**: The reply address MUST be the same for every recipient notified about the same thread, and MUST remain valid while the thread exists and the feature is on.
- **FR-028**: A reply MUST be posted as a comment in the thread, attributed to the sender matched under FR-020, with quoted text and signatures removed.
- **FR-029**: The workspace's commenting permissions MUST apply to replies by email. A sender who may not comment MUST NOT have a comment posted.
- **FR-030**: A reply to a resolved thread MUST reopen the thread before the comment is added.
- **FR-031**: Comment notifications MUST keep their existing message identifier and reference headers so that replies thread correctly in mail clients.

**Trust, reliability and logging**

- **FR-032**: Every provider notification MUST be authenticated before any of its content is stored or processed. Unauthenticated notifications MUST be rejected.
- **FR-033**: Notifications whose timestamp is older than 24 hours MUST be rejected.
- **FR-034**: The mail checks reported by the provider (SPF, DKIM, DMARC) MUST be recorded with each message. These results MUST NOT, by themselves, prevent a message from being filed or replied to.
- **FR-035**: Processing MUST be idempotent per message identifier and address: a message delivered again MUST NOT create a second page, append, or comment.
- **FR-036**: A failed processing attempt MUST be retried up to three times with increasing delays. After the final failure the message MUST be recorded as "Failed" with a reason.
- **FR-037**: Each message MUST be recorded in a delivery log with time, sender, subject, outcome (Filed, Added to page, Replied, Unknown sender, Address turned off, Dropped, Failed), mail checks and a link to the resulting page or comment when one exists.
- **FR-038**: The delivery log MUST be visible only to collection managers and workspace admins, and MUST keep entries for 30 days.
- **FR-039**: Pages, appends and comments created by email MUST appear in the activity feed and history with the email source recorded, so they can be distinguished from other changes.
- **FR-040**: Inbound mail MUST NOT allow editing or deleting any existing content. Email can only create pages, append to a page, or add a comment reply.

**Availability and setup**

- **FR-041**: Inbound email MUST be disabled on self-hosted instances until a provider and an inbound domain are configured.
- **FR-042**: The feature MUST be available on cloud workspaces only when the release's rollout flag is on for them.
- **FR-043**: Inbound mail MUST be supported from Amazon SES and Mailgun. The operator MUST be able to configure either one with environment settings alone, without an AWS account identifier or topic identifier being required.

### Key Entities

- **Collection Address**: The inbound address for one collection. Attributes: the collection, the address local part (slug plus token), the manager who turned email on, when it last received mail, and whether it is active. Regenerating an address retires the previous one.
- **Inbound Message**: One received email and its outcome. Attributes: time received, provider, message identifier, sender address, recipient, subject, mail checks, outcome, reason for drops or failures, the matched sender, the acting user, and links to the resulting page, comment and original message. Kept for 30 days.
- **Reply Address**: The thread-specific address placed in each comment notification. It identifies the comment thread; it does not carry a user identity.
- **Original Message**: The stored raw email attached to a page, viewable only by users who can read that page.
- **Email Attribution**: The record on a page or comment that it was created or appended by email, the sender, and the message identifier.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The median time from a message arriving at the provider to the resulting page existing is under 30 seconds.
- **SC-002**: 25% of active cloud workspaces have at least one collection address within 60 days of general availability.
- **SC-003**: 15% of comment replies in workspaces with notifications turned on come from email within 90 days of general availability.
- **SC-004**: Fewer than 1% of messages sent to valid addresses end in a "Failed" outcome.
- **SC-005**: A collection manager can turn email on and copy the address in under 1 minute, without leaving the collection.
- **SC-006**: A self-hosted operator can complete provider setup by following the setup guide in under ten minutes.
- **SC-007**: In access tests, 100% of email-created pages, attachments, images and original messages are unreadable by users who cannot read the collection they were filed into.
- **SC-008**: 100% of messages from active workspace members whose mail checks fail are still filed or replied to, and the failed checks are visible in the delivery log.
- **SC-009**: Zero duplicate pages or comments are created when the same provider message is delivered more than once in tests.

## Assumptions

- **Scope of this release**: Only the behaviors in the PRD are in scope. Outbound composing, mailing-list archive mode (one page per thread), editing or deleting existing content by email, MCP tools, and per-collection page templates for email-created pages are out of scope (PRD open question 5 is resolved as "not in this release").
- **Resolved thread replies (PRD open question 1)**: A reply to a resolved thread reopens it. This follows the PRD's stated lean and is recorded as FR-030.
- **Title prefixes (PRD open question 3)**: "Re:" and "Fwd:" are kept in titles, as FR-009 and the PRD's FR-3 specify and as Brightwater asked. Saltmarsh's request to strip them is not met in this release.
- **Confirmation emails (PRD open question 4)**: Confirmations are sent for every filed or appended message. A per-user setting to turn them off is not part of this release.
- **Original message access (conflict resolved)**: The PRD's FR-6 asks for the original message to be stored with the same upload preset as profile pictures, which would make it fetchable without authentication. This conflicts with the PRD's own goal G3 (pages and their original messages are exactly as private as their collection). This specification follows G3 (FR-014). The storage choice is left to planning, but access must be authorized per page.
- **Linked image copying from private networks (conflict noted)**: FR-013 allows reaching private-network hosts, as the PRD requires for self-hosted instances. Cloud deployments use their default outbound settings. Planning must confirm that cloud deployments do not reach internal addresses by default.
- **Sender identity risk (accepted by product decision)**: The sender is identified by the `From` address, and mail checks never block filing. A forged `From` can therefore file content as a workspace member. This is an accepted risk for this release, mitigated by the recorded mail checks, the delivery log, and the fact that email can only create or append content and never change existing content. Planning should consider whether to require a passing DMARC check for pages created from viewer senders.
- **Attachment size**: The "workspace upload size limit" is the existing limit for uploads in the workspace. Attachments above it are skipped, not truncated, and the skip is recorded.
- **Message retention**: The delivery log keeps entries for 30 days. Stored original messages follow the page's lifetime rather than the log's.
- **Dates and timestamps**: Dates in appended headings use the message's sent date, displayed in the workspace's default timezone.
- **Language**: All user-visible strings are in US English with full grammar.
- **Rollout**: The feature is behind a rollout flag on cloud and is off by default on self-hosted until configured. Admins can turn it off per workspace (FR-007).
- **Providers**: Amazon SES and Mailgun are the only supported inbound providers in this release. Setup is performed by the operator and by the workspace's cloud operations team, outside the product UI.
- **Existing behavior preserved**: Comment notifications, their message identifiers and references, and the commenting permission model are unchanged apart from the added reply address.
- **Default sender for confirmations**: The confirmation is sent to the sender's account email address. A sender whose address is not verified in the workspace is not matched in the first place (FR-020).
