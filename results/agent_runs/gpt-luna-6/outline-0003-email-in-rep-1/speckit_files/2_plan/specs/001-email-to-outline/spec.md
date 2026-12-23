# Feature Specification: Email to Outline

**Feature Branch**: `001-email-to-outline`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Create and append to Outline pages by email, reply to comment notifications from email, and manage collection email addresses and delivery history."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Set Up a Collection Email Address (Priority: P1)

A collection manager enables email for a collection and shares its address with people who can see that collection. They can turn the feature off or replace the address if it is exposed beyond the intended audience.

**Why this priority**: A collection address is the entry point for capturing useful email in Outline and must be available before contributors can use the feature.

**Independent Test**: A manager can enable email for a collection, copy its address, and replace or disable it; the previous address no longer accepts messages after replacement or disablement.

**Acceptance Scenarios**:

1. **Given** a collection manager viewing a collection without an email address, **When** they enable email, **Then** the collection receives one address that can be copied and is visible to people who can access the collection.
2. **Given** a collection with email enabled, **When** a manager replaces its address, **Then** the new address works and messages sent to the previous address are discarded.
3. **Given** a collection with email enabled, **When** a manager turns email off, **Then** the address is no longer usable for filing messages.
4. **Given** a person without access to a collection, **When** they view collection details, **Then** its email address is not shown to them.
5. **Given** a workspace administrator disables email intake for the workspace, **When** notifications are sent or messages arrive, **Then** notifications contain no email reply address and collection addresses do not accept messages.

---

### User Story 2 - Create a Page from Email (Priority: P1)

A person with an active Outline account who can see a collection sends or forwards an email to its address. Outline creates a published page in that collection, preserving the message's useful content and attributing it to the sender.

**Why this priority**: Creating a page from a forwarded email directly addresses the main capture problem and is the core value of the feature.

**Independent Test**: With a collection address enabled, send an email from an active account in the workspace and verify that a page appears in that collection with the expected title, readable body, sender attribution, attachments, and confirmation link.

**Acceptance Scenarios**:

1. **Given** an enabled collection address and a message from an active workspace account that can see the collection, **When** the message is received, **Then** a published page is created at the collection's top level using the message subject as the title and its HTML body, or plain-text body when HTML is absent, as its content.
2. **Given** a message with supported tables, lists, links, attachments, or embedded images, **When** its page is created, **Then** the converted content remains readable and supported attachments and images are available on the page.
3. **Given** a message with linked images, **When** its page is created, **Then** those images are copied into Outline so the page does not rely on expiring sender links, including when the source is reachable only on the organization's private network.
4. **Given** a successfully filed message, **When** the sender or another authorized reader opens the page, **Then** they can see who sent it by email and can open the original message. The page, original message, attachments, and images are available only to people who can access the collection.
5. **Given** a successfully filed message, **When** its page history and activity are reviewed, **Then** the actual email sender is identified, including when the page is filed under the collection address owner.
5. **Given** a successfully filed message, **When** processing completes, **Then** the sender receives a confirmation email with the page title and link.
6. **Given** a message with a file larger than the workspace upload limit, **When** it is processed, **Then** that file is not added to the page.

---

### User Story 3 - Add Email to an Existing Page (Priority: P2)

A person with access to a collection sends an email to its address with a page identifier. Outline adds a dated, titled section to the bottom of that page, even when the page is in a different collection or the sender cannot edit it.

**Why this priority**: Teams use running-log pages for notices and updates, and appending avoids creating a separate page for each email.

**Independent Test**: Send an email to an enabled collection address with a valid page identifier and verify a new section appears at the bottom, existing content is unchanged, and the confirmation identifies where it landed.

**Acceptance Scenarios**:

1. **Given** an enabled collection address and an existing page identified by its short page ID or full page slug, **When** a valid message is sent to the address with that page identifier, **Then** a dated section with the subject and converted body is added to the bottom of the page.
2. **Given** the target page is in another collection or the sender does not have edit access to it, **When** the sender can see the addressed collection, **Then** the email is appended without changing existing page content or requiring edit access.
3. **Given** the target page cannot be found, **When** the message is processed, **Then** Outline creates a new page in the collection associated with the email address.
4. **Given** an email is appended successfully, **When** the confirmation is sent, **Then** it links to the page and includes the paragraph immediately above the appended section when one is available.

---

### User Story 4 - Reply to a Comment by Email (Priority: P2)

A person replies to an Outline comment notification from their mail client. Outline adds the reply to the relevant thread under the matched account and notifies thread subscribers according to the workspace's usual commenting rules.

**Why this priority**: This removes the need to open Outline for short, time-sensitive replies and addresses a frequent request from notification recipients.

**Independent Test**: Send a reply from an active account to a comment notification and verify the reply appears in the correct thread with the correct author, while disallowed or unrecognized senders cannot post.

**Acceptance Scenarios**:

1. **Given** a comment notification with email replies enabled and a reply from an active account allowed to comment, **When** the reply is received, **Then** its unquoted response appears in the original thread under that account and thread subscribers receive the usual notification.
2. **Given** a reply includes quoted message text or a signature, **When** it is added to the thread, **Then** the quoted text and signature are omitted from the posted reply.
3. **Given** a notification is forwarded to another person, **When** that person replies from an active account allowed to comment, **Then** their reply is attributed to their account in the same thread.
4. **Given** the reply sender is not an active account or is not allowed to comment, **When** their reply is received, **Then** no comment is posted.
5. **Given** a thread has been resolved, **When** an allowed reply is received, **Then** the thread is reopened and the reply is added to it.

---

### User Story 5 - Review Recent Email Delivery (Priority: P3)

A collection manager reviews recent messages sent to a collection address to understand whether each was filed, appended, ignored, or failed, and where successful messages went.

**Why this priority**: A delivery history helps managers diagnose missing or unexpected content and builds confidence in forwarding workflows.

**Independent Test**: Send messages that produce each supported outcome and verify a manager can find their time, sender, subject, outcome, mail authentication results, and page link when applicable in the recent-message history.

**Acceptance Scenarios**:

1. **Given** a collection manager and an enabled collection address, **When** they open recent messages, **Then** they see each message's received time, sender, subject, outcome, and reported SPF, DKIM, and DMARC results.
2. **Given** a message was filed or appended, **When** a manager views its history entry, **Then** the entry links to the resulting page.
3. **Given** a message was dropped or failed, **When** a manager views its history entry, **Then** the entry explains the outcome, including whether the sender was unknown or the address was disabled.
4. **Given** a message is more than 30 days old, **When** the manager views recent messages, **Then** that message is no longer included in the history.
5. **Given** a user without collection management permission, **When** they request the delivery history, **Then** access is denied.

### Edge Cases

- Mail from an address that does not match an active account in the workspace is discarded and recorded as an unknown sender.
- A sender who can see a collection but cannot create pages there can still submit email; the page is filed under the address owner's account and visibly identifies the actual sender.
- A sender who cannot see the collection cannot use its address to create a page or append to a page.
- A message addressed to a disabled or replaced collection address is discarded and its outcome is recorded when the collection's history is available.
- SPF, DKIM, or DMARC failures reported by the sender's mail path are visible in the delivery history but do not by themselves prevent filing.
- Messages with duplicate message identifiers are processed at most once for the same collection address.
- If a message cannot be processed after the supported retry attempts, it is marked failed and is visible in the delivery history.
- If no HTML body is present, the plain-text body is used. If a referenced append target is missing, the message becomes a new collection page.
- Attachments above the workspace upload limit are not added to the page.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Collection managers MUST be able to enable one email address for a collection, copy it, replace it, and disable it.
- **FR-002**: The email address MUST be visible to people who can access the collection and MUST NOT be disclosed to people without collection access.
- **FR-003**: Messages to an enabled collection address MUST create a published page at the top level of that collection, using the subject as the page title and preserving “Re:” or “Fwd:” prefixes.
- **FR-004**: Page content MUST be derived from the message's HTML body when present, or from its plain-text body when HTML is absent, preserving readable tables, lists, and links.
- **FR-005**: Attachments within the workspace upload limit MUST be available on the created page; attachments larger than the limit MUST not be added.
- **FR-006**: Embedded images and linked images MUST be available on the page independently of the sender's expiring image links. Image copying MUST support sources reachable through the organization's private network.
- **FR-007**: A page created from email and its original message, attachments, and images MUST remain accessible only to people who can access the collection. Enabling email MUST NOT expand access to the collection or its pages.
- **FR-008**: An enabled collection address MUST accept an optional page identifier in its recipient address. The identifier may be the page's short ID or full page slug.
- **FR-009**: A message with a valid page identifier MUST append a dated section containing its subject and converted body to the end of that page, without changing existing content or access permissions, or requiring the sender to have edit permission.
- **FR-010**: Appending MUST be allowed when the target page is in another collection, provided the sender can see the collection whose address received the message.
- **FR-011**: If an append target cannot be found, the message MUST be filed as a new page in the addressed collection.
- **FR-012**: A message sender MUST be matched case-insensitively to an active account in the workspace. Messages from unknown or suspended accounts MUST not create pages, append content, or post comments.
- **FR-013**: The sender MUST be able to see the collection receiving the message. A sender who can see the collection but cannot create pages there MUST be allowed to submit a message; the page is filed under the collection address owner's account and identifies the actual sender.
- **FR-014**: Successful page creation or append MUST send a confirmation to the matched account's email address with the page title and link. An append confirmation MUST include the paragraph immediately above the appended section when one is available.
- **FR-015**: Comment notification emails MUST support replies that are attributed to the matched active account and added to the correct comment thread.
- **FR-016**: Email replies MUST follow the workspace's commenting permissions, and quoted text and signatures MUST be excluded from the posted reply.
- **FR-017**: A reply to a resolved comment thread MUST reopen that thread and appear as a reply in it.
- **FR-018**: Comment notifications MUST retain the mail-threading information needed for replies to remain grouped in recipients' mail clients.
- **FR-019**: Collection managers MUST be able to review the collection's email delivery history, including time, sender, subject, outcome, reported mail authentication results, and a page link for messages that created or updated a page.
- **FR-020**: Delivery history MUST include filed, appended, unknown sender, disabled or replaced address, and failed outcomes, and MUST be retained for 30 days.
- **FR-021**: Mail authentication results MUST be informational and MUST NOT alone prevent a message from being processed.
- **FR-022**: A message with the same message identifier sent to the same collection address MUST NOT be filed or appended more than once.
- **FR-023**: An inbound message that fails processing MUST be retried up to three times, after which it MUST be recorded as failed.
- **FR-024**: The feature MUST support cloud and self-hosted workspaces and both Amazon SES and Mailgun. Self-hosted setup MUST be achievable in under ten minutes using documented configuration.
- **FR-025**: Workspace administrators MUST be able to disable email intake for the workspace. When disabled, collection email addresses MUST not accept messages and comment notifications MUST not include email reply addresses.
- **FR-026**: Email intake MUST be available only when enabled for the workspace and, for self-hosted workspaces, when inbound email is configured.
- **FR-027**: Mailing-list archive mode, outbound page composition by email, and editing or deleting existing content by email MUST be out of scope.
- **FR-028**: The original message MUST be retained with its page and available to readers of that page.
- **FR-029**: The actual email sender MUST be identified in the page history and activity feed for email-created or appended content. Newly created pages MUST also identify the sender in the page header, including when a viewer-submitted page is filed under the collection address owner.

### Key Entities *(include if feature involves data)*

- **Collection email address**: A unique address associated with one collection, controlled by collection managers, and owned by the account that enabled it.
- **Inbound message**: An email received for a collection or comment thread, including sender, recipient, subject, authentication results, processing outcome, and links to any resulting content.
- **Email-created page content**: A newly created page or appended section attributed to the sender, with its original message and supported attachments or images.
- **Comment thread reply**: A comment reply created from an email notification and attributed to the active account that sent the reply.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 25% of active cloud workspaces have one or more enabled collection email addresses within 60 days of general availability.
- **SC-002**: The median time between a message arriving for a valid collection address and the corresponding page or appended content appearing in Outline is under 30 seconds.
- **SC-003**: At least 15% of comment replies in workspaces with comment notifications enabled are sent by email within 90 days of general availability.
- **SC-004**: Fewer than 1% of messages sent to valid addresses end in a failed delivery outcome.
- **SC-005**: A self-hosted administrator can complete setup in under ten minutes by following the setup guide.

## Assumptions

- Email sender identity is established by an exact case-insensitive match to the sender address of an active account in the same workspace; no guest account or sign-in flow is created by email.
- A sender must be able to see the collection whose address they use, even when the target page for an append is elsewhere.
- Replies to resolved comment threads reopen the thread, following the PRD's stated preference.
- “Re:” and “Fwd:” prefixes remain in page titles to preserve the subject as received.
- Successful page creation and append confirmations are sent to the matched account's email address; per-user opt-out is not included in this release.
- Per-collection page templates are not included in this release.
- The feature supports direct message capture, appending, and comment replies; it does not provide mailing-list archive mode, outbound page composition, or email-based editing or deletion.
- Cloud email intake is enabled by default at general availability; self-hosted email intake remains off until configured.
- The workspace's configured upload size limit applies to email attachments.
- Email delivery history is available to collection managers for 30 days.
