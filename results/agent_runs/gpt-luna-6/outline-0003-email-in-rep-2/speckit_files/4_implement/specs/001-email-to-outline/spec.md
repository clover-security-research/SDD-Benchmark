# Feature Specification: Email to Outline

**Feature Branch**: `001-email-to-outline`

**Created**: 2026-12-22

**Status**: Draft

**Input**: Product requirements document: “Email to Outline” (Draft v0.7, 2 December 2026)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Forward email into a collection (Priority: P1)

A collection manager enables an email address for a collection. Any active workspace user who can view that collection can send or forward a message to its address. Outline creates a published page at the top level of the collection, preserving useful content and attachments, and confirms where the message was filed.

**Why this priority**: Email is a common source of knowledge. This flow removes the need to switch applications and manually copy messages into Outline.

**Independent Test**: Enable an address for a collection, send a message from an active user who can view it, and verify that a readable page with the expected attribution and available attachments appears in the collection.

**Acceptance Scenarios**:

1. **Given** email is enabled for a collection and an active workspace user can view it, **When** the user emails the collection address, **Then** a published page appears at the top level of that collection with the subject as its title and the message body as its content.
2. **Given** a message has HTML and plain-text alternatives, **When** it is filed, **Then** the readable body is preserved with its tables, lists, and links; when it has no HTML body, its plain-text body is used.
3. **Given** a message contains attachments and embedded or linked images, **When** it is filed, **Then** attachments within the workspace upload limit and images are available from the page, and oversized attachments do not prevent the rest of the message from being filed.
4. **Given** a message is filed, **When** the sender opens the resulting page, **Then** the page identifies who sent it by email and provides access to the original message, subject to the page's access rules.
5. **Given** an eligible message is filed, **When** processing completes, **Then** the sender receives a confirmation with the page title and a link.

---

### User Story 2 - Append an email to an existing page (Priority: P1)

A contributor sends a message to a collection address with a page identifier added to the address. Outline appends a dated, titled section to that page without replacing or editing existing content, including when the page is in a different collection.

**Why this priority**: A substantial share of the stated need is adding notices to ongoing logs rather than creating one page per message.

**Independent Test**: Send a message to an enabled collection address with a visible page's short identifier or full page slug, then verify the dated section was appended, prior content is unchanged, and the confirmation links to the page.

**Acceptance Scenarios**:

1. **Given** the sender can view both the addressed collection and the identified page, **When** they send a message to the address with that page identifier, **Then** Outline appends a section containing the date, subject, and converted message body to that page, even if it is in another collection.
2. **Given** the sender can view the page but does not have permission to edit it, **When** they send a message to append, **Then** the section is appended without granting broader edit access or changing the page's sharing.
3. **Given** the page identifier does not resolve to a page visible to the sender, **When** the message is processed, **Then** it is filed as a new page in the addressed collection without revealing whether an inaccessible page exists.
4. **Given** an email is appended, **When** the confirmation is sent, **Then** it links to the page and includes the paragraph immediately preceding the appended section.
5. **Given** a sender can append to a page, **When** the section is added, **Then** readers of the page can identify the email sender, and can distinguish that sender from the page creator when they differ.

---

### User Story 3 - Reply to a comment notification by email (Priority: P1)

A person who receives a comment notification replies from their mail client. Their response appears in the corresponding Outline comment thread under their own identity, and normal thread notifications continue.

**Why this priority**: This is the second central use case and lets people participate in discussions while away from Outline.

**Independent Test**: Receive a comment notification, reply with a short response, and verify the response appears in the correct thread from the replying account and follows normal commenting permissions.

**Acceptance Scenarios**:

1. **Given** a user receives a notification for a comment thread and their sending email matches an active account in the workspace, **When** they reply, **Then** the reply is added to that thread under their account identity.
2. **Given** a reply contains quoted message text or a signature, **When** it is added to the thread, **Then** the quoted material and signature are excluded from the posted comment where recognizable.
3. **Given** the replying account is not permitted to comment under workspace rules, **When** the reply is received, **Then** no comment is added and the message is recorded as rejected or failed for an authorized administrator to review.
4. **Given** the thread is resolved, **When** an authorized user replies by email, **Then** the thread is reopened and the reply is added to it.
5. **Given** a comment notification is delivered, **When** the recipient replies in their mail client, **Then** the reply remains grouped with the notification in mail clients that support conversation threading.

---

### User Story 4 - Manage collection email and review deliveries (Priority: P2)

A collection manager turns email capture on or off, copies or regenerates its address, and reviews recent delivery outcomes. Everyone who can view the collection can find its active address.

**Why this priority**: Managers need control and visibility, while contributors need a dependable way to find the address.

**Independent Test**: As a manager, enable, regenerate, and disable an address; verify address visibility and behavior of messages to current and retired addresses, then inspect the recent delivery log.

**Acceptance Scenarios**:

1. **Given** a user manages a collection, **When** they enable email, **Then** Outline creates one address for that collection and makes it visible to collection viewers.
2. **Given** email is enabled, **When** a manager regenerates its address, **Then** the new address works and the old one stops accepting messages immediately.
3. **Given** email is enabled, **When** a manager turns it off, **Then** messages to that address are not filed.
4. **Given** email is enabled, **When** a collection viewer opens its overview, **Then** they can find and copy the address; only managers can change its state or review its delivery log.
5. **Given** a manager reviews recent messages, **When** they open the delivery log, **Then** they can see the receipt time, sender, subject, outcome, reported mail checks, and any resulting page link for up to 30 days.

---

### User Story 5 - Configure inbound email on a self-hosted instance (Priority: P2)

An instance operator configures one of the supported inbound mail services and follows the setup guide to make collection capture and comment replies available to their users.

**Why this priority**: Self-hosted teams need to use their existing mail infrastructure, including relays and private-network image sources, without a lengthy setup process.

**Independent Test**: Configure a self-hosted instance using the setup guide, send a test message through the configured service, and verify it reaches the intended Outline collection.

**Acceptance Scenarios**:

1. **Given** a self-hosted operator uses Amazon SES or Mailgun, **When** they follow the setup guide, **Then** they can configure inbound email and verify delivery in under 10 minutes.
2. **Given** a self-hosted instance is configured, **When** an email body links to an image on an internal host reachable under the instance's outbound access policy, **Then** the image can be copied into Outline with the page.

### Edge Cases

- Messages from an address that does not match an active account in the workspace are dropped and recorded as “Unknown sender.” Suspended accounts are not eligible.
- Mail checks such as SPF, DKIM, or DMARC may fail because of forwarding. These results are visible in the delivery log but do not by themselves prevent a message from being processed.
- A message sent to an unknown, regenerated, disabled, or workspace-disabled address is not filed. The delivery outcome is recorded when the address can be resolved.
- A message may be retried or delivered more than once; repeated receipt of the same message for the same address must not create duplicate pages, appended sections, or comments.
- An attachment above the workspace upload limit is omitted, while eligible body content and other attachments can still be filed.
- A referenced page that does not exist or is not visible to the sender is treated as unavailable and the message becomes a new page in the addressed collection.
- A message that cannot be parsed or whose processing repeatedly fails is recorded as failed; one failed message must not prevent later messages from being processed.
- If linked images are unreachable or cannot be copied, the page retains the message's remaining content and does not expose private collection content to people who lack access.
- When the workspace-wide feature is disabled, new inbound collection messages are not filed and comment notifications do not offer email reply addresses.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: A collection manager or workspace administrator MUST be able to enable email capture for a collection and receive one unique address for it.
- **FR-002**: Collection viewers MUST be able to find and copy the enabled collection address. Only collection managers and workspace administrators MUST be able to enable, disable, or regenerate it, or view its delivery log.
- **FR-003**: Regenerating an address MUST immediately retire the previous address. Disabling the address MUST stop new messages from being filed through it.
- **FR-004**: A message to an enabled collection address MUST create a published page at the top level of that collection, with the email subject as the page title and the message body as page content. Existing “Re:” and “Fwd:” subject prefixes MUST be retained.
- **FR-005**: Message conversion MUST preserve readable body structure, including tables, lists, and links. Plain-text content MUST be used when no HTML body is available.
- **FR-006**: Attachments within the workspace's configured upload limit MUST be attached to the resulting page for a new page or append. Images embedded in the message MUST be included, and linked images MUST be copied when reachable and permitted by the instance's outbound access settings.
- **FR-007**: The original email MUST be available from the resulting page for a new page or append, only to people permitted to read that page.
- **FR-008**: A collection address MUST accept a page's short URL identifier and full page slug as an optional append destination.
- **FR-009**: A message addressed to a page MUST append a dated section with its subject and converted body to the end of the page, preserving all existing content and sharing settings. The target page may be in a different collection from the email address.
- **FR-010**: Appending MUST NOT require edit permission on the target page. The sender MUST be able to view both the addressed collection and target page. If the page is missing or not visible to the sender, the message MUST be filed as a new page in the addressed collection.
- **FR-011**: The system MUST match the message's From address, case-insensitively, to an active, non-suspended user account in the workspace associated with the addressed collection or comment thread. Messages without a matching account MUST NOT create content.
- **FR-012**: A sender MUST be able to email a collection when they can view it, including viewers and guests with view access. When the sender cannot create pages, the resulting page MUST be attributed to the user who enabled the collection address and clearly identify the email sender.
- **FR-013**: A confirmation MUST be sent to the matched sender after a message is filed or appended. It MUST include the page title and link; an append confirmation MUST also include the paragraph immediately preceding the new section.
- **FR-014**: Comment notification emails MUST provide a reply path that identifies the original thread, including when a notification is forwarded or received through a shared mailbox.
- **FR-015**: An email reply MUST be added to the identified comment thread under the matched active account, subject to the workspace's normal commenting permissions. Recognizable quoted content and signatures MUST be excluded from the posted reply.
- **FR-016**: Comment notification replies MUST remain grouped with the notification in mail clients that use message threading.
- **FR-017**: A valid reply to a resolved thread MUST reopen that thread and add the reply.
- **FR-018**: Every accepted, rejected, dropped, or failed message MUST have a delivery outcome recorded. Collection managers MUST be able to review the last 30 days of delivery outcomes, including sender, subject, time, reason or outcome, reported SPF/DKIM/DMARC checks, and a resulting page link when one exists.
- **FR-019**: SPF, DKIM, and DMARC results MUST be informational and MUST NOT alone prevent filing or replying.
- **FR-020**: Repeated receipt of the same message for the same address or thread MUST NOT create duplicate content.
- **FR-021**: Workspace administrators MUST be able to disable email capture and email replies for their workspace. When disabled, collection addresses stop accepting messages and notifications do not offer email reply paths.
- **FR-022**: The feature MUST support the inbound mail services and deployment configurations identified by the product requirements, including self-hosted installations and private-network image sources reachable under the instance's outbound access policy.
- **FR-023**: The feature MUST NOT accept messages from people without an active account in the relevant workspace, send outbound page content as email, provide mailing-list archive mode, or support editing or deleting existing content by email.
- **FR-024**: A self-hosted operator MUST be able to configure inbound email using Amazon SES or Mailgun by following setup instructions and verify delivery in under 10 minutes.
- **FR-025**: People who can read an email-created page or appended section MUST be able to identify the actual email sender. When the page creator differs from the sender, both the creator and sender MUST be identified.

### Key Entities *(include if feature involves data)*

- **Collection email address**: A unique, manageable email destination associated with one collection, with an enabled or disabled state and a user who enabled it.
- **Inbound message**: A received email associated, where possible, with a collection address or comment thread; includes sender, recipient, subject, receipt time, processing outcome, and any created content.
- **Email-created page content**: A new page or appended section with sender attribution, message content, attachments, images, and access inherited from the destination page or collection.
- **Comment thread reply**: A comment created from an email response and associated with the original thread and the matched account.
- **Delivery record**: A time-limited record of an inbound message's result, reported mail checks, and related page or comment when applicable.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Within 60 days of general availability, at least 25% of active cloud workspaces have enabled email for one or more collections.
- **SC-002**: The median time from an email being received to its page or reply appearing in Outline is under 30 seconds.
- **SC-003**: Within 90 days of general availability, at least 15% of comment replies in workspaces with comment notifications enabled are submitted by email.
- **SC-004**: Fewer than 1% of messages sent to valid, enabled addresses end in a failed delivery state.
- **SC-005**: At least 95% of eligible email-to-page messages are filed with their readable body and all attachments within the workspace upload limit available to page readers.
- **SC-006**: In usability evaluation, at least 90% of collection managers can enable email and locate the address without assistance, and at least 90% of contributors can complete a first email capture without assistance.
- **SC-007**: No email-created page, attachment, image, original message, or appended section is readable by a person who cannot access its destination page or collection.
- **SC-008**: A self-hosted operator can complete setup and verify inbound email delivery in under 10 minutes by following the provided instructions.

## Assumptions

- The identity of a sender is determined by a case-insensitive match of the message's From address to an active account in the relevant workspace, as specified in the PRD. Forwarding authentication checks are logged but do not override this match or block delivery.
- Collection visibility is required to send to its address. Appending to a page in another collection also requires visibility of that page; edit permission is not required. If it is missing or inaccessible, the message is filed in the addressed collection, avoiding disclosure of whether the target page exists.
- Replies to resolved comment threads reopen the thread, following the PRD's stated leaning.
- “Re:” and “Fwd:” prefixes remain in page titles, following the explicit functional requirement despite the conflicting preference from one design partner.
- Confirmation messages are sent for successful page creation and append; per-user opt-out is not included because no such control is specified as a requirement.
- Per-collection page templates are not applied to email-created content in this release.
- The feature supports provider setups and private-network image retrieval allowed by an instance's configured outbound access policy; inaccessible linked images are left uncopied while the rest of the message is retained.
- General workspace access and commenting policies continue to apply. Email does not grant broader collection, page, attachment, or comment access.
- The release excludes support-desk intake from non-users, outbound page-to-email composition, mailing-list archive mode, and email-based editing or deletion.
