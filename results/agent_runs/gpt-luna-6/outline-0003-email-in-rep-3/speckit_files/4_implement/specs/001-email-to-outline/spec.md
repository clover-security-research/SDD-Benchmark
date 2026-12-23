# Feature Specification: Email to Outline

**Feature Branch**: `001-email-to-outline`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Enable users to send email into Outline collections as new pages or appended sections, reply to comment notifications by email, and manage collection email addresses and delivery history."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a page from email (Priority: P1)

A contributor who can view a collection sends or forwards an email to its collection address. Outline creates a published page in that collection using the email subject and content, preserves attachments and images, and confirms where the page was filed. The page makes clear who sent the email, and readers with access to the page can view the original message.

**Why this priority**: Capturing useful information without making users switch applications is the primary collection-email value.

**Independent Test**: Send a message from an active workspace user's registered email to an enabled collection address and verify the resulting page, attribution, original message, and confirmation link.

**Acceptance Scenarios**:

1. **Given** email is enabled for a collection and an active user can view it, **When** that user sends or forwards an email to its address, **Then** a published page appears at the top level of the collection with the subject as its title and the email body as its content.
2. **Given** the email contains supported attachments, embedded images, or linked images, **When** the page is created, **Then** those items are available with the page and do not depend on the sender's temporary image links remaining valid.
3. **Given** a page was created from email, **When** a reader with access opens its original message, **Then** the reader can view the received message, and the page and message remain subject to the collection's access rules.
4. **Given** the page is filed successfully, **When** the sender receives the confirmation, **Then** it identifies the page and includes a link to it.
5. **Given** the message has no HTML body, **When** it is filed, **Then** its plain-text body is used as page content.

---

### User Story 2 - Reply to a comment by email (Priority: P1)

A person who receives a comment notification replies from their mail client. Their reply appears in the corresponding Outline comment thread under their identity, and normal comment permissions and thread notifications continue to apply.

**Why this priority**: Replying where people already read notifications removes a common interruption and is one of the feature's two main user needs.

**Independent Test**: Receive a comment notification, reply from the registered address of an active workspace user, and verify the reply appears under that user's name in the original thread.

**Acceptance Scenarios**:

1. **Given** a user receives a comment notification and is allowed to comment in the workspace, **When** they reply from their registered email address, **Then** their reply appears in the notified thread under their identity.
2. **Given** the email reply includes quoted prior content or a signature, **When** the reply is added, **Then** the new comment contains the user's reply without the recognized quoted text and signature.
3. **Given** the notified thread has been resolved, **When** a permitted user replies to it, **Then** the thread reopens and the reply is added to it.
4. **Given** a reply is added, **When** the thread's subscribers are notified, **Then** they receive the usual comment notification.

---

### User Story 3 - Append an email to an existing page (Priority: P2)

A contributor sends an email to a collection address with an existing page identifier added to the address. Outline appends a dated, titled section to that page, preserving its existing content and sharing settings. This supports running logs that may be in a different collection from the one whose address the sender uses.

**Why this priority**: Appending is a high-value workflow for recurring notices and logs, and is explicitly required to avoid creating a new page for every message.

**Independent Test**: Send a message to an enabled collection address with a valid page identifier and verify a new section appears at the end of that page while the existing content remains unchanged.

**Acceptance Scenarios**:

1. **Given** an active sender can view the address's collection and the target page, **When** they send an email addressed to that collection and page, **Then** Outline appends a section containing the date, subject, and converted body to the end of the page.
2. **Given** the sender cannot edit the target page, **When** they append by email, **Then** the section is still added without changing the page's existing content or access settings.
3. **Given** the target page cannot be found or is not available to the sender, **When** the email is processed, **Then** the message is filed as a new page in the address's collection and the sender is not given information about the unavailable page.
4. **Given** an email is appended successfully, **When** the sender receives the confirmation, **Then** it links to the page and includes the paragraph immediately above the appended section when one is available.

---

### User Story 4 - Manage collection email and review deliveries (Priority: P2)

A collection manager enables or disables email for a collection, copies its address, replaces an address that may have been exposed, and reviews recent delivery outcomes. Anyone who can view the collection can see and copy its active address.

**Why this priority**: Collection managers need clear control over the entry point and enough delivery history to understand what happened to incoming messages.

**Independent Test**: As a manager, enable email for a collection, verify a view-only contributor can see the address, regenerate it, and confirm that only the replacement address accepts messages; then review the delivery log.

**Acceptance Scenarios**:

1. **Given** a collection manager enables email, **When** setup completes, **Then** the collection has one active email address visible to people who can view the collection.
2. **Given** a collection manager regenerates the address, **When** a message arrives at the old address, **Then** it is not filed; a message to the new address can be processed.
3. **Given** email is turned off for a collection, **When** a message arrives at its former address, **Then** the message is not filed.
4. **Given** a collection manager opens recent messages, **When** the log is displayed, **Then** entries show the time, sender, subject, outcome, available mail authentication checks, and a page link when one exists; entries older than 30 days are not shown.
5. **Given** a workspace administrator disables Email to Outline for the workspace, **When** an inbound message arrives, **Then** it is not filed and comment notification emails no longer offer email replies.

---

### Edge Cases

- The sender address does not match an active user in the workspace: do not file or reply to the message, and record an “Unknown sender” outcome.
- The sender is suspended, or cannot view the collection addressed: do not file the message.
- A sender can view the address's collection but cannot view a requested append target: treat that target as unavailable and file a new page in the address's collection without disclosing the target's existence or details.
- An email address has been regenerated, disabled, or the workspace feature has been turned off before processing: do not create content from that message.
- A message exceeds the workspace's upload size limit: preserve eligible content and attachments according to the limit, and record a clear failed outcome if the message cannot be filed safely.
- A message has no usable subject: use a user-friendly fallback title that identifies it as an email; record this as a product assumption until a final title convention is chosen.
- A mail provider reports failed SPF, DKIM, or DMARC checks: record the reported results for managers, but do not reject an otherwise valid forwarded message on these checks alone.
- Duplicate delivery or retry of the same message: do not create duplicate pages, appended sections, or comments.
- The sender has no permission to comment in the workspace: do not add a comment reply.
- The inbound provider or stored message cannot be reached, or content cannot be parsed: retryable failures are retried; permanent failures appear in the delivery log without exposing sensitive message contents.
- A notification is forwarded to another person: accept a reply only if its From address matches an active user in the relevant workspace and that user has permission to comment.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Collection managers and workspace administrators MUST be able to enable email for a collection, disable it, and replace its address. Replacing or disabling an address MUST make the old address stop accepting messages immediately.
- **FR-002**: The system MUST provide one active email address per enabled collection. People who can view a collection MUST be able to find and copy its address from the collection interface.
- **FR-003**: The system MUST accept messages addressed to a collection and create a published page at the top level of that collection. The message subject MUST become the page title, retaining “Re:” and “Fwd:” prefixes, and the body MUST be converted into readable page content while preserving common formatting such as tables, lists, and links.
- **FR-004**: The system MUST use the plain-text body when a message has no HTML body. A message without a usable subject MUST receive a clear fallback title.
- **FR-005**: The system MUST include supported attachments up to the workspace's upload size limit with the created page. Embedded and linked images MUST be preserved with the page so that content does not break when external image links expire. This MUST also support self-hosted installations where those images are available on internal hosts.
- **FR-006**: The system MUST retain the original message for each email-created or email-appended page. Anyone who can read the related page MUST be able to view its original message, and people without page access MUST NOT be able to view it.
- **FR-007**: The system MUST allow an email to target an existing page by its page identifier or full page slug. A valid target MUST receive a new section at its bottom containing the message date, subject, and converted body.
- **FR-008**: Appending by email MUST preserve the existing page content and sharing settings and MUST NOT require the sender to have edit permission on the target page.
- **FR-009**: If an append target cannot be found or the sender cannot view it, the system MUST file the message as a new page in the addressed collection and MUST NOT disclose the unavailable target.
- **FR-010**: A message sender MUST be matched case-insensitively by the message's From address to an active user account in the workspace associated with the collection address or comment thread. A message from an unmatched or suspended sender MUST NOT be filed or posted.
- **FR-011**: The sender MUST be able to view the collection associated with the addressed collection email. A sender who cannot view that collection MUST NOT be able to use its address to create or append content.
- **FR-012**: A contributor who can view a collection but cannot create pages there MUST still be able to submit email. The resulting page MUST be filed under the person who enabled the address, while its visible attribution MUST identify the actual sender as having sent it by email.
- **FR-013**: After a message is successfully filed or appended, the system MUST send a confirmation to the matched sender that includes the page title and link. For an append, the confirmation MUST include the paragraph immediately above the new section when available.
- **FR-014**: Comment notification emails for new comments, replies, and mentions MUST support replies from a mail client. A valid reply MUST appear in the corresponding thread under the matched sender's identity and follow the workspace's comment permissions.
- **FR-015**: The system MUST remove recognized quoted text and signatures from email replies before adding them as comments. Adding a reply MUST trigger the usual notifications to thread subscribers.
- **FR-016**: A reply to a resolved comment thread MUST reopen that thread and appear in the same thread.
- **FR-017**: The system MUST record recent collection email deliveries for 30 days. Collection managers MUST be able to review the time, sender, subject, outcome, provider-reported SPF/DKIM/DMARC results where available, and a link to filed content where applicable.
- **FR-018**: Delivery outcomes MUST distinguish successful filing, successful append, unknown sender, disabled or unavailable address, and processing failure. Failures MUST be presented without revealing message contents to people who cannot access the resulting content.
- **FR-019**: Provider-reported SPF, DKIM, and DMARC results MUST be visible in the delivery history when available, but MUST NOT alone prevent filing, because legitimate forwarding can affect these results.
- **FR-020**: The system MUST avoid duplicate content when a provider retries delivery of a message that has already been processed.
- **FR-021**: The system MUST support Amazon SES and Mailgun for inbound email. Self-hosted operators MUST be able to configure a supported provider and inbound domain using the documented setup process, designed to take under ten minutes.
- **FR-022**: When the workspace administrator disables Email to Outline, the system MUST stop processing collection messages and omit email reply addresses from new comment notifications.
- **FR-023**: Pages created or appended by email MUST show who sent the message by email in page attribution and activity history. Email replies MUST show the matched user as the comment author.
- **FR-024**: A collection overview MUST show a concise instruction and the active email address when collection email is enabled.

### Key Entities *(include if feature involves data)*

- **Collection email address**: An inbound address associated with one collection, its workspace, and the manager who enabled it; it can be active, replaced, or disabled.
- **Inbound message**: A received email with sender, recipient, subject, processing outcome, relevant authentication-check results, and links to any resulting page or comment.
- **Email-created page content**: A published page or appended section created from an email, with sender attribution, attachments and images, and an accessible original message.
- **Comment thread reply**: A comment added from an email reply, associated with the original thread and attributed to the matched active user.
- **Delivery history entry**: A time-limited record of processing and outcome that collection managers can review.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 25% of active cloud workspaces have one or more enabled collection email addresses within 60 days of general availability.
- **SC-002**: The median time from a message arriving at the inbound mail provider to its page or append appearing in Outline is under 30 seconds.
- **SC-003**: At least 15% of comment replies in workspaces with comment notifications enabled are submitted by email within 90 days of general availability.
- **SC-004**: Fewer than 1% of messages sent to valid, enabled addresses end in a failed delivery state.
- **SC-005**: A self-hosted operator can complete provider setup in under 10 minutes using the setup guide.
- **SC-006**: In usability checks, contributors can locate a collection's email address and send a message without assistance, and collection managers can regenerate an address and identify a failed or dropped message from the delivery history.

## Assumptions

- Email sender identity is determined by a case-insensitive match of the message's From address to an active Outline account in the relevant workspace, as specified in the PRD. Provider-reported authentication checks are informational and do not independently reject forwarded messages.
- To protect private pages, the sender must be able to view both the collection associated with the address and an append target. A target the sender cannot view is treated like a missing target and receives no disclosure.
- A valid reply to a resolved comment thread reopens the same thread.
- “Re:” and “Fwd:” prefixes are retained in page titles.
- Successful email filing and appending always send a confirmation; confirmation preferences are not configurable in this release.
- Email-created pages use the collection's normal access rules and no per-collection page template is applied in this release.
- Mailing-list archive mode, outbound email composition, editing or deleting existing content by email, and filing messages from people without active workspace accounts are out of scope.
- A message with no usable subject receives a concise fallback title such as “Email from [sender]”; the exact phrasing may be finalized during design.
- The existing workspace upload size limit governs eligible attachment sizes, and provider setup and delivery are unavailable when the workspace feature is disabled or no inbound provider is configured.
