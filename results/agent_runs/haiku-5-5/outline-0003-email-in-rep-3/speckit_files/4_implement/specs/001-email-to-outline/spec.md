# Feature Specification: Email to Outline

**Feature Branch**: `001-email-to-outline` (directory name only; no git branch was created)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the Email to Outline product requirements document (PRD, Draft v0.7, 2 December 2026)."

## User Scenarios & Testing *(mandatory)*

<!--
  IMPORTANT: User stories should be PRIORITIZED as user journeys ordered by importance.
  Each user story/journey must be INDEPENDENTLY TESTABLE - meaning if you implement just ONE of them,
  you should still have a viable MVP (Minimum Viable Product) that delivers value.
-->

### User Story 1 - Forward an email into a collection as a new page (Priority: P1)

A collection manager turns on email for a collection and receives a collection address. Anyone who can add pages to that collection sends or forwards an email to the address, and a new published page appears at the top level of the collection. The subject becomes the title, the body becomes the page content, and attachments and images come along. The page header reads "Sent by <sender> via email", and the sender receives a short confirmation with a link to the page.

**Why this priority**: This is the core capture path and the largest share of the demand ("forward the same six vendor emails every Monday"). Every other email capability depends on the address and sender-matching machinery it introduces.

**Independent Test**: As a collection manager, turn on email for a collection, copy the address, send an email with a subject, an HTML body, one attachment and one linked image from an account whose email matches a workspace member. Verify that a new page with that subject as title appears at the top level of the collection within the time target, that the attachment and image are present in the page, that the header shows the sender, and that the sender receives a confirmation containing a link to the page.

**Acceptance Scenarios**:

1. **Given** a collection with email turned off and a manager signed in, **When** the manager turns email on, **Then** the system shows one collection address of the form `<collection-slug>-<token>@<inbound domain>` with a copy action, and the address is shown to everyone who can see the collection.
2. **Given** a collection with an active address, **When** an active workspace member who can add pages to the collection sends an email to that address, **Then** a published page with the subject as title is created at the top level of the collection and the sender is recorded as the page's creator.
3. **Given** an email with only a plain-text body, **When** it is received, **Then** the page content is the plain text, with no HTML conversion errors.
4. **Given** an email with an attachment within the workspace upload size limit, **When** it is filed, **Then** the attachment is attached to the page and shown as a file block at the end of the page.
5. **Given** an email whose body links to a remote image, **When** it is filed, **Then** the image is copied into Outline so the page still shows it after the sender's link expires.
6. **Given** a collection address, **When** the manager regenerates it, **Then** the old address stops accepting mail immediately and the new address is shown to everyone who can see the collection.
7. **Given** a collection address, **When** the manager turns email off, **Then** mail to the address is dropped and the address is no longer shown.
8. **Given** a user who cannot change the address settings (a member, viewer or guest), **When** they open the collection, **Then** they can copy the address but cannot regenerate it or turn email off.

---

### User Story 2 - Viewers and guests forward mail that is filed on their behalf (Priority: P2)

A person who can see a collection but cannot add pages to it (a viewer, or a guest with view access) forwards an email to the collection address. Their message is filed as a page on behalf of the person who turned on the address, and the page header shows who actually sent it.

**Why this priority**: This is the case that makes the feature useful to schools, clinics and drivers, who are the main recipients of the emails worth keeping, but it builds on US1's address and filing path.

**Independent Test**: As a viewer of a collection whose address was created by a manager, send an email to the address. Verify that a page is created, that the page's creator is the address owner (the manager), and that the header reads "Sent by <viewer's name> via email".

**Acceptance Scenarios**:

1. **Given** a viewer of a collection with an active address, **When** they send an email to the address from their workspace email, **Then** a page is created with the address owner as its creator and the header reads "Sent by <viewer> via email".
2. **Given** a guest with view access to a collection, **When** they send an email to the address, **Then** the same behaviour as the viewer applies.
3. **Given** the address owner has since lost the ability to manage the collection or has been suspended, **When** a viewer sends an email, **Then** the page is filed under a current collection manager or workspace admin instead, and the delivery log records which account was used.

---

### User Story 3 - Reply to a comment notification from the mail client (Priority: P2)

A workspace member receives a comment notification email and replies to it from their mail client. The reply is posted as a comment in the same thread, attributed to the member, and everyone subscribed to the thread is notified as usual.

**Why this priority**: The second headline capability. It is independent of collection addresses, and it serves people who read notifications on their phones. Its success metric (15% of replies from email) is separate from the capture path.

**Independent Test**: As a user subscribed to a comment thread, trigger a new comment by another user, reply to the notification email with a one-line answer and a quoted block of the original notification. Verify that a comment from the user appears in the thread with the reply text only (quoted text and signature removed) and that other subscribers receive their usual notification.

**Acceptance Scenarios**:

1. **Given** a comment notification email, **When** the recipient replies to its reply address, **Then** a comment by the recipient appears in the same thread containing only the new text, with quoted text and signature removed.
2. **Given** a recipient who may not comment under the workspace's commenting settings, **When** they reply by email, **Then** no comment is created and the attempt is recorded in the delivery log with the reason.
3. **Given** a thread that has been resolved, **When** a reply arrives by email, **Then** the thread is reopened and the reply is added to it.
4. **Given** the same thread notifies several people, **When** each person's notification is opened, **Then** every notification contains the same reply address for that thread, so replies work when a notification is forwarded to a colleague or arrives in a shared mailbox.
5. **Given** a comment notification, **When** it is sent, **Then** it keeps its existing message identifiers so replies thread correctly in mail clients.

---

### User Story 4 - Add an email to the bottom of an existing page (Priority: P2)

A team keeps a running log page (for example "Vendor notices 2027") that is read-only for most people. A member sends the next email to the collection address followed by the page's identifier. The email is added to the bottom of that page under a heading with the date and subject, and the confirmation links to the page and quotes the paragraph just above the new section.

**Why this priority**: Running logs are the other major pattern (21% of `email-in` tickets). It is delivered after US1 and does not change the new-page path.

**Independent Test**: Create a page in a different collection from the address's collection, copy its URL identifier, send an email to `<address>+<identifier>`. Verify the page's existing content is unchanged, a new section with the date and subject heading and the converted body is appended at the bottom, and the confirmation contains the page link and the paragraph above the new section.

**Acceptance Scenarios**:

1. **Given** a page in any collection of the workspace that the sender can read, **When** the sender emails `<address>+<page identifier>`, **Then** a section is appended to the bottom of that page and no existing content changes.
2. **Given** the same request, **When** the page identifier is replaced by the page's full slug, **Then** the result is identical.
3. **Given** a sender who can read the target page but cannot edit it, **When** they append by email, **Then** the append succeeds, because appending by email never changes existing content and does not require edit access to the page.
4. **Given** a sender who cannot read the target page, **When** they email `<address>+<page identifier>`, **Then** the message is filed as a new page in the address's collection, and the confirmation is the same as for any new page, so the existence of the target page is not revealed.
5. **Given** a page identifier that matches no page, **When** the email arrives, **Then** the message is filed as a new page in the address's collection so nothing is lost.
6. **Given** a successful append, **When** the confirmation is sent, **Then** it quotes only the paragraph above the new section and only if the sender can read the target page.

---

### User Story 5 - Self-hosted operator connects a mail provider (Priority: P2)

An operator of a self-hosted instance connects one supported inbound mail provider (Amazon SES or Mailgun) by setting configuration values and creating a mail route for the inbound domain. The feature stays off until the operator completes this setup, and the setup takes under ten minutes by following the setup guide.

**Why this priority**: Without it no self-hosted customer can use the feature, but it is an operator task performed once rather than a user-facing flow.

**Independent Test**: On a clean self-hosted instance, follow the setup guide for one provider, send a test email to a newly created collection address, and verify it is filed. Verify that before configuration the feature is shown as unavailable.

**Acceptance Scenarios**:

1. **Given** an instance with no inbound provider configured, **When** a manager opens the email settings for a collection, **Then** the feature is shown as unavailable and no address can be created.
2. **Given** an operator who configures Amazon SES following the guide, **When** the provider's subscription confirmation arrives, **Then** the system confirms the subscription without any further manual step.
3. **Given** an operator who configures Mailgun following the guide, **When** a message is routed to the instance, **Then** the message is accepted and processed.
4. **Given** a provider notification whose signature cannot be verified, **When** it arrives, **Then** it is rejected and nothing is stored or filed.
5. **Given** an operator who moves the mail topic or route to another region, **When** the notifications arrive, **Then** mail continues to be processed without reconfiguration of account identifiers.

---

### User Story 6 - Delivery log and workspace control (Priority: P3)

A collection manager can see recent messages for the collection and why each was filed, appended, replied to or dropped. A workspace admin can turn the feature off for the whole workspace.

**Why this priority**: Needed for operations and support (why did this message not appear?) and for admin control, but the feature can run without them for early design partners.

**Independent Test**: Send one valid message, one message from an unknown sender and one message to a turned-off address. As a manager, open the delivery log and verify three entries with the correct outcomes, mail checks and page link. As a workspace admin, turn the feature off and verify that new mail is dropped and reply addresses are no longer added to notifications.

**Acceptance Scenarios**:

1. **Given** messages with different outcomes, **When** a manager opens the delivery log, **Then** each entry shows time, sender, subject, outcome, mail checks and, where applicable, a link to the page.
2. **Given** a delivery log entry older than 30 days, **When** the log is viewed, **Then** the entry is no longer shown and no longer stored.
3. **Given** a viewer (not a manager) of the collection, **When** they open the delivery log, **Then** access is refused.
4. **Given** a workspace admin who turns the feature off, **When** mail arrives for any address in the workspace, **Then** it is dropped and recorded as dropped, and new notifications no longer contain reply addresses.

### Edge Cases

- A message arrives from an address that matches no active workspace user: it is dropped without a reply and recorded as "Unknown sender".
- A message arrives from a suspended user: treated as an unknown sender.
- A message arrives from a user who is a member of another workspace on the same instance: it is matched only against the workspace that owns the address.
- A message is sent to an address for a collection that has since been deleted or whose email has been turned off: dropped and recorded as "Address turned off".
- A message is sent to a previous address after regeneration: dropped from the moment of regeneration.
- A message is sent to a valid address by a sender who cannot see the collection: dropped and recorded (no access). No confirmation is sent.
- The same provider notification is delivered more than once (provider retry): the message is filed once; the second delivery is recorded as a duplicate and does not create a second page or a second reply.
- The same email is sent to two different addresses (for example, to a collection address and to its `+page` address): each address is handled independently; the message is treated as a separate delivery per address.
- A message has no subject: the title is a fixed placeholder such as "(No subject)" and the page is still created.
- A message has no body (attachments only): a page is created with attachments and no body text.
- An attachment exceeds the workspace upload size limit: it is not attached, the page is still created, and the confirmation and delivery log record the skipped attachment.
- A linked image cannot be fetched (unreachable host, timeout, too large, or not an image): the link is kept as it was, the message is still filed, and the delivery log records the image as not copied.
- A linked image points to a private-network host (self-hosted installs): it is fetched through the same network path the instance uses for identity-provider discovery.
- Embedded images referenced by content identifiers are stored with the page; an unreferenced embedded image is stored as an attachment.
- A message is very large: messages above the provider's inline limit are read from the provider's stored copy; messages above the maximum the instance accepts are recorded as "Failed" with the reason.
- A reply arrives for a comment that has since been deleted: no comment is created and the outcome is recorded as failed with reason.
- A reply arrives for a document that the replier can no longer read: no comment is created and the outcome is recorded as dropped.
- A reply contains only a signature or only quoted text: no empty comment is created; outcome recorded as dropped.
- A reply arrives after the notification's thread token has been used in another workspace: the thread token is workspace-specific, so the message is dropped.
- The provider reports mail checks as failing (SPF, DKIM or DMARC): the message is still filed; the failure is shown in the delivery log.
- A message arrives at an address with `+` followed by an identifier that belongs to a page in a different workspace: treated as not found and filed as a new page in the address's collection.
- The page target of `+<page>` is deleted after the address was given: treated as not found and filed as a new page in the address's collection.
- The workspace upload or storage is unavailable while filing: the processing is retried up to three times with backoff; after the last failure the outcome is "Failed" and the sender is not sent a confirmation.
- Two messages for the same address arrive concurrently with the same subject: both are filed as separate pages (they have different message identifiers).

## Requirements *(mandatory)*

### Functional Requirements

**Collection addresses and new pages**

- **FR-001**: A collection manager MUST be able to turn email on for a collection. The system MUST create exactly one active address for that collection, made of the collection's slug, a separator, and a 10-character token of random lowercase letters and digits, on the inbound domain the instance is configured with.
- **FR-002**: A collection manager MUST be able to regenerate the address. The old address MUST stop accepting mail at the moment of regeneration. Turning email off MUST drop all mail sent to the address.
- **FR-003**: The address MUST be visible and copyable by everyone who can see the collection. Collection managers and workspace admins MUST additionally be able to regenerate and turn off the address. The collection's overview MUST show the address for collections that have email on.
- **FR-004**: Only collection managers (holders of manage permission on the collection) and workspace admins MUST be able to turn email on, regenerate, turn off, or read the delivery log.
- **FR-005**: A message to an active collection address MUST create a published page at the top level of that collection. The subject MUST become the title, with any "Re:" or "Fwd:" prefix kept as written.
- **FR-006**: The message's HTML body MUST be converted to page content using the same conversion the HTML importer uses, so tables, lists, and links are kept. When there is no HTML body, the plain-text body MUST be used.
- **FR-007**: Attachments within the workspace's upload size limit MUST become attachments of the page and MUST be placed at the end of the page as file blocks. Attachments over the limit MUST be skipped and recorded in the delivery log.
- **FR-008**: Images embedded in the message and referenced from its body MUST be stored with the page. Images linked from the body MUST be copied into Outline so the page does not depend on the sender's links remaining valid. If an image cannot be copied, the original link MUST be kept and the message MUST still be filed.
- **FR-009**: Copying linked images MUST work for self-hosted instances whose images are on private-network hosts. Each fetch MUST be bounded in time and size, and MUST only accept HTTP or HTTPS URLs.
- **FR-010**: The original message MUST be kept with the page and MUST be viewable from the page menu under "View original message". Access to the original message MUST be exactly the access to the page (see FR-040).
- **FR-011**: The sender MUST receive a confirmation email containing the page title and a link to the page.

**Adding to an existing page**

- **FR-012**: A message to `<address>+<page>` MUST be added to the bottom of the identified page instead of creating a new page. `<page>` MAY be the page's URL identifier (the 10-character identifier at the end of its link) or its full slug.
- **FR-013**: Adding by email MUST only append a section consisting of a heading with the date and subject, followed by the converted body. It MUST NOT change any existing content of the page.
- **FR-014**: The target page MAY be in any collection of the workspace. An append MUST only be made when the sender can read the target page (see FR-040). The append MUST be authorised by the address owner, who must be able to edit the page; the section MUST be attributed to the sender.
- **FR-015**: If the identifier matches no page, if the sender cannot read the target page, or if the address owner cannot edit it, the message MUST be filed as a new page in the address's collection. The sender's confirmation MUST be the same in each of these cases so that the existence of the target page is not revealed.
- **FR-016**: For an append, the confirmation MUST link to the page and MUST quote the paragraph directly above the new section, and only when the sender can read the target page.

**Who a message is from**

- **FR-017**: The sender MUST be identified from the message's sender address, matched case-insensitively against the email address of an active, not suspended, user of the workspace that owns the address.
- **FR-018**: A message whose sender matches no such user MUST be dropped without a reply and recorded as "Unknown sender".
- **FR-019**: A sender who matches a user but cannot see the collection MUST have the message dropped without a reply and recorded as dropped for lack of access.
- **FR-020**: A sender who can add pages to the collection MUST be recorded as the creator of the page.
- **FR-021**: A sender who can see the collection but cannot add pages to it (viewers and guests with view access) MUST be able to send mail to the address. The page MUST be filed on behalf of the address owner, and its header MUST read "Sent by <sender> via email".
- **FR-022**: Every page created or appended to by email MUST show "Sent by <sender> via email" in its header, where <sender> is the matched user.
- **FR-023**: Sending mail MUST NOT grant the sender any access they do not already have. The collection and page access rules apply as they do for every other action.
- **FR-024**: Mail checks (SPF, DKIM and DMARC as reported by the provider) MUST be recorded in the delivery log and MUST NOT by themselves stop a message from being filed.

**Reply by email**

- **FR-025**: Every comment notification email (new comment, reply and mention) MUST include a reply address for its thread, on the inbound domain.
- **FR-026**: The reply address MUST be the same for every recipient of the same thread and MUST stay valid for as long as the thread exists and the workspace feature is on.
- **FR-027**: A reply MUST be posted as a comment in the thread, attributed to the user matched under FR-017. Quoted text and signatures MUST be removed. The usual commenting rules of the workspace MUST apply.
- **FR-028**: A reply to a resolved thread MUST reopen the thread and add the reply to it.
- **FR-029**: A reply that is empty after quoted text and signatures are removed MUST NOT create a comment and MUST be recorded as dropped.
- **FR-030**: Comment notifications MUST keep their existing message identifiers and references so replies thread correctly in mail clients.

**Operator setup and workspace control**

- **FR-031**: The feature MUST be unavailable, and no addresses MUST be created, until the instance operator has configured one supported provider (Amazon SES or Mailgun) and the inbound domain.
- **FR-032**: For Amazon SES, the system MUST confirm its own subscription from the provider's subscription message, and MUST verify each notification's signature against the signing certificate that the notification names, accepting certificate locations only at the provider's own hosts. Notifications that fail verification MUST be rejected with nothing stored.
- **FR-033**: For Mailgun, the system MUST verify each request's signature and reject requests whose timestamp is more than 24 hours old.
- **FR-034**: Provider requests MUST be acknowledged quickly, with processing done asynchronously, so providers do not retry needlessly.
- **FR-035**: A workspace admin MUST be able to turn the feature off for the whole workspace. Turning it off MUST drop all mail to that workspace's addresses and MUST stop reply addresses from being added to notifications.

**Delivery log, retries, and attribution**

- **FR-036**: Each message received MUST produce one delivery log entry with its time, sender, subject, outcome (Filed, Added to page, Replied, Unknown sender, No access, Address turned off, Duplicate, Failed), mail checks, and a link to the page or comment where applicable.
- **FR-037**: Delivery log entries MUST be kept for 30 days and then removed.
- **FR-038**: A message processed more than once for the same address (same message identifier) MUST create at most one page, append, or comment.
- **FR-039**: A processing failure MUST be retried up to three times with increasing delays. After the last failed attempt, the entry MUST be recorded as Failed and the sender MUST NOT receive a confirmation.
- **FR-040**: Access to every email-created page, its attachments, its copied images and its original message MUST be the same as access to the page's collection, and MUST NOT be available to anyone who could not already read that collection.
- **FR-041**: Page history, the activity feed and comment threads MUST show the matched sender as the person responsible for the change, and the normal page and comment events MUST be emitted with a source marking the change as coming from email.

## Key Entities *(include if feature involves data)*

- **Collection Email Address**: The inbound address of one collection. Holds the collection, the current address, the manager who turned email on (the owner used for viewer messages), when it last received mail, and whether it is active. Regenerating creates a new address and retires the old one.
- **Inbound Message**: One received delivery for one address (or one reply address). Holds the provider, the message identifier, the sender, the recipient, subject, mail checks, outcome and reason, the matched sender and acting user, the resulting page or comment, and a reference to the stored original message. Kept for 30 days.
- **Reply Address**: A thread-specific address shared by all recipients of a comment thread. Not stored as its own record; identifies the thread.
- **Email-Created Page Metadata**: Information on a page recording that it was created or appended to by email, the message identifier and the sender. Used for the "Sent by … via email" header and for de-duplication.
- **Original Message**: The stored copy of the full message sent to a collection address, kept with the page it created.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For a message sent to a valid collection address, the page is visible to the sender within 30 seconds at the median, measured from the time the provider accepts the message.
- **SC-002**: Fewer than 1% of messages sent to valid addresses end in a "Failed" outcome over any 30-day period.
- **SC-003**: A collection manager can turn on email for a collection and copy its address in under one minute, without consulting documentation.
- **SC-004**: An operator following the setup guide can connect either supported provider on a self-hosted instance in under 10 minutes.
- **SC-005**: In testing across every role and every email flow, no email causes a collection, page, attachment, image or original message to become visible to a user who could not read that collection before.
- **SC-006**: Messages from senders whose mail checks fail are still filed, in 100% of cases where the sender matches an active user who can see the collection.
- **SC-007**: 25% of active cloud workspaces have at least one collection address within 60 days of general availability.
- **SC-008**: 15% of comment replies in workspaces with notifications turned on come from email within 90 days of general availability.

## Assumptions

- **Feature directory**: Feature number is `001` (sequential numbering; `specs/` was empty). No extension hooks are registered in `.specify/extensions.yml`, so no branch was created.
- **Open question 1 (resolved)**: A reply to a resolved thread reopens it (the PRD's stated lean), so no new thread is created.
- **Open question 2 (resolved)**: Mailing-list archive mode is out of scope for this release, as the PRD non-goals already state. Google Groups are supported only as forwarding paths.
- **Open question 3 (resolved)**: "Re:" and "Fwd:" are kept in titles as written, per FR-3 of the PRD. Stripping is not in this release.
- **Open question 4 (resolved)**: The confirmation email is always sent to the sender and cannot be turned off per user in this release.
- **Open question 5 (resolved)**: Per-collection templates for email-created pages are out of scope for this release.
- **Original message privacy (PRD conflict resolved)**: The PRD asks that the original message be stored with the same upload preset as profile pictures so it opens without a signed link. That preset would make the message readable beyond the collection's access, which breaks goal G3 and FR-040 of this specification. This specification takes the privacy requirement. Planning must choose a storage and delivery method that keeps the original message at collection access, and it may still avoid a signed-link round trip where access can be checked directly. This decision needs confirmation at the design review.
- **Sender identity risk (PRD conflict recorded)**: The sender is identified from the message's sender address, which a sender can forge, and mail checks never block filing (per PRD). A collection viewer could therefore forge the address of a collection editor to create pages attributed to that editor. This is limited to people who can already see the collection and know its address. The PRD's decision is kept, and this risk is listed for the security review before GA.
- **Provider signing certificates**: For Amazon SES, the certificate location named in a notification is accepted only if it points to the provider's own hosts. Accepting any location named in the message would let a forged notification pass signature checks.
- **Mailgun stored-message fetch**: The Mailgun API key is sent only to Mailgun's own hosts, or to hosts the operator explicitly allows, not to any URL named in a notification (the self-hosted relay case is covered by the operator allow-list).
- **Linked image fetch limits**: Linked images are fetched with a per-image size cap and a timeout, and the fetch uses the same outbound network path as identity-provider discovery. Exact limits are set in planning.
- **Unknown senders and no-access senders get no reply**: Dropped mail is not answered with a bounce or an explanation, to avoid the feature becoming a help desk and to avoid mail loops.
- **Address owner fallback**: When the address owner can no longer manage the collection or has been suspended, viewer messages are filed under a current collection manager or workspace admin; if there is none, the message is dropped with "Address turned off".
- **Append authorisation**: The PRD says appends never change existing content and need no edit permission for the sender. This specification keeps that, but the write is authorised by the address owner, who must be able to edit the target page, otherwise the message is filed as a new page (FR-015). The owner-based authorisation is a choice made here and should be reviewed.
- **Replies in the log**: Comment replies appear in the delivery log of the collection that contains the commented document.
- **Reply address validity**: The reply address for a thread stays valid for the life of the thread and is not per-notification or expiring. It is scoped to the workspace so a token cannot be used across workspaces.
- **Rollout**: Cloud availability is behind a feature flag (beta with design partners in January 2027, all cloud workspaces at general availability). Self-hosted instances are off until configured. Workspace-level control is provided by FR-035, with the default on.
- **Storage limits**: The attachment size limit is the workspace's existing upload limit. Maximum accepted message size is set in planning, with messages above it recorded as Failed.
- **Notifications setting**: Replies are only possible for comment threads whose notifications reach the recipient; the reply address is only included when the workspace feature is on.
- **Dependencies**: Existing comment notifications, page creation and page update behaviour, the HTML importer's conversion, file storage, the mailer, the existing reply-parsing library, and the existing collection permission model. No new permission types are introduced.
- **Implementation detail excluded**: Endpoints, table names, component names and environment variable names from the PRD are planning concerns and are not part of this specification. Provider names (Amazon SES and Mailgun) are kept because the PRD fixes them as product scope.
- **Out of scope**: Outbound composing, editing or deleting content by email, MCP tools, and help-desk handling of unknown senders.
