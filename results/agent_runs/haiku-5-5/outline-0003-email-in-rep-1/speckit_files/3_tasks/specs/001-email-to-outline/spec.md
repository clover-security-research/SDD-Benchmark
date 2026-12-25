# Feature Specification: Email to Outline

**Feature Branch**: `001-email-to-outline` (spec directory name; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Email to Outline' (Draft v0.7, 2 December 2026): collection email addresses that file new pages or append to existing pages, and reply-by-email for comment notifications."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Forward an Email Into a Collection as a New Page (Priority: P1)

A workspace member who can see a collection forwards an email to that collection's address from any mail client or device. Within seconds a new published page appears at the top level of the collection. Its title comes from the email subject, its body from the email body, and attachments and images come along. The page shows who sent it, the original message can be opened, and the sender receives a short confirmation with a link to the page.

**Why this priority**: This is the core capture value (goal G1) and the first use case in most design-partner requests. Nothing else in this feature is useful without it.

**Independent Test**: Send an email from the sender's Outline account address to a collection address with an HTML body and one attachment. Verify that one published top-level page with the subject as title, the body content, the attachment at the end, and the "Sent by" header exists in that collection, and that the sender receives a confirmation containing the page link.

**Acceptance Scenarios**:

1. **Given** a collection with email turned on and a workspace member whose account email is `member@example.com`, **When** that member sends an email with the subject "Fwd: Price change for nitrile gloves, effective 1 March" and an HTML body containing a table, a list and a link to the collection address, **Then** within 30 seconds a published page with that exact title exists at the top level of the collection, the table, list and link are preserved, and the page header reads "Sent by <member name> via email".
2. **Given** the same email carries a PDF attachment within the workspace upload size limit, **When** the page is created, **Then** the PDF is an attachment of the page and appears as a file block at the end of the page content.
3. **Given** the email body links to an image hosted on an external site, **When** the page is created, **Then** the image is copied into Outline so the page still shows it after the original link stops working.
4. **Given** an email with only a plain-text body, **When** the page is created, **Then** the page content is that plain text.
5. **Given** a page was created from an email, **When** the sender's confirmation arrives, **Then** it contains the page title and a link that opens the page for anyone who can see the collection.

---

### User Story 2 - Turn Email On for a Collection and Manage Its Address (Priority: P1)

A collection manager turns email on for a collection, sees the address with a copy button and a short explanation, and can regenerate the address or turn email off. Everyone who can see the collection can see and copy the address, but only managers can change it.

**Why this priority**: Without an address there is nothing to send to. Access rules for the address are part of the trust model (goal G3).

**Independent Test**: As a manager, turn email on for a collection, copy the address, regenerate it, and turn it off. As a viewer of the same collection, confirm the address is visible and copyable but the controls are absent. As a user with no access to the collection, confirm the address is not visible.

**Acceptance Scenarios**:

1. **Given** a collection with email off and a manager, **When** the manager turns email on, **Then** exactly one address of the form `<collection-slug>-<token>@<inbound domain>` is created, where the token is 10 random lowercase letters and digits, and it is shown with a copy button.
2. **Given** a collection with an active address, **When** a manager regenerates it, **Then** the old address is replaced immediately and mail sent to the old address after that moment is not filed.
3. **Given** a collection with an active address, **When** a manager turns email off, **Then** mail sent to the address is not filed and the address is no longer offered to members.
4. **Given** a viewer of the collection, **When** they open the collection, **Then** they can see and copy the address but cannot turn email on or off, regenerate it, or open the delivery log.
5. **Given** a user with no access to the collection, **When** they request the collection's address, **Then** they receive no address.

---

### User Story 3 - Viewers and Guests Send Email That Is Filed on Their Behalf (Priority: P1)

A person who can see a collection but cannot create pages in it (a viewer, or a guest with view access) forwards an email to the collection address. The email is filed as a page on behalf of the person who turned email on, and the page header shows the actual sender.

**Why this priority**: The people who receive the most valuable emails (teachers receiving district notices, front-desk staff receiving vendor notices) are often viewers. Without this, the feature misses its main audience.

**Independent Test**: As a viewer of a collection, send an email to its address. Verify a page is created whose creator is the address owner and whose header reads "Sent by <viewer name> via email", and that the viewer's confirmation arrives.

**Acceptance Scenarios**:

1. **Given** a viewer of a collection, **When** they send an email to the collection address, **Then** a page is created at the top level of the collection, attributed to the manager who turned email on, and the page header reads "Sent by <viewer name> via email".
2. **Given** a guest with view-only access to a collection, **When** they send an email to the collection address, **Then** the outcome is the same as for a viewer.
3. **Given** a user who can see a collection but whose access is removed before the email is processed, **When** the email is processed, **Then** the email is not filed and the delivery log records "No access".

---

### User Story 4 - Add an Email to the Bottom of an Existing Page (Priority: P2)

A person sends an email to `<collection-slug>-<token>+<page>@<inbound domain>`, where `<page>` is the 10-character id at the end of a page link or the full page slug. The email is added as a new section at the bottom of that existing page, under a heading with the date and subject. The confirmation quotes the paragraph above the new section so the sender can see where it landed. This works for running logs that live in any collection and are often read-only for the sender.

**Why this priority**: The running-log pattern is in 21% of `email-in` support tickets and is the main running-log use case, but it builds on the address and sender rules from P1.

**Independent Test**: Create a page in a different collection from the address's collection, set its sharing so the sender cannot edit it, send an email to the `+<page>` address, and verify that the page's existing content is unchanged, a new dated section with the subject heading appears at the bottom, and the confirmation quotes the paragraph above.

**Acceptance Scenarios**:

1. **Given** a page "Vendor notices 2027" in a team's own collection and the sender is a viewer of the address's collection who can also view that page, **When** the sender emails `<address>+<page-id>`, **Then** a section with a heading containing the date and the email subject is added at the bottom of the page, and no existing content changes.
2. **Given** the same setup, **When** the sender emails the full page slug instead of the id, **Then** the same result occurs.
3. **Given** the page's sharing does not allow the sender to edit, **When** the email is appended, **Then** the append still succeeds because appending by email never changes existing content.
4. **Given** the `+<page>` part does not identify a page the sender is allowed to view, **When** the email is processed, **Then** the email is filed as a new page in the address's collection instead, and the outcome is recorded so nothing is lost.
5. **Given** an append succeeds, **When** the confirmation is sent, **Then** it links to the page and quotes the paragraph immediately above the new section.

---

### User Story 5 - Reply to a Comment Notification From the Mail Client (Priority: P2)

A person receives a comment notification email and replies to it from their mail client. The reply appears in the comment thread in Outline as a comment from them, and the people subscribed to that thread are notified as usual. Quoted text and signatures are removed so only the new words are posted.

**Why this priority**: Two of the ten most-voted community requests and the "reply from my phone" use case (most replies are one-line approvals from a phone). It is independent of collection addresses but depends on the same sender rules.

**Independent Test**: Trigger a comment notification for a thread, reply to it from the commenter's account email with a quoted block and a signature, and verify that one new comment containing only the new text appears in the thread, authored by that user, and that subscribers are notified.

**Acceptance Scenarios**:

1. **Given** a user receives a comment notification, **When** they reply with "Yes, approved" and their quoted original text and signature are included, **Then** a comment containing only "Yes, approved" is added to the thread as that user.
2. **Given** a comment notification is forwarded to a colleague or arrives in a shared mailbox, **When** the recipient replies, **Then** the reply is still routed to the same thread, because the reply address is the same for everyone notified about that thread.
3. **Given** the replier's email does not match an active workspace user, **When** the reply arrives, **Then** no comment is created and the outcome "Unknown sender" is recorded.
4. **Given** the replier is a workspace user who is not allowed to comment in that document, **When** the reply arrives, **Then** no comment is created and the failure is recorded.
5. **Given** the thread has been resolved, **When** a reply arrives, **Then** the thread is reopened and the comment is added to it.
6. **Given** a comment notification is sent, **When** a mail client receives it, **Then** its message identifier and reference headers are the same as before this feature, so replies thread correctly in mail clients.

---

### User Story 6 - Review the Delivery Log (Priority: P3)

A collection manager opens a delivery log for the collection to see recent messages: when they arrived, who sent them, the subject, what happened to them, the SPF, DKIM and DMARC results reported by the provider, and a link to the resulting page. This explains why a message was or was not filed.

**Why this priority**: Support and managers need it to diagnose "where did my email go", but the feature works without it.

**Independent Test**: Send one email that is filed, one from an unknown address, and one to a turned-off address. As a manager, open the log and verify three entries with the correct outcomes, mail check results and links. As a viewer, verify the log is not available.

**Acceptance Scenarios**:

1. **Given** messages were processed for a collection, **When** a manager opens the delivery log, **Then** each entry shows time, sender, subject, outcome, mail check results and, where a page was created or changed, a link to it.
2. **Given** a message failed the provider's SPF or DKIM check, **When** it is processed, **Then** it is still filed and the failed check is shown in the log.
3. **Given** an entry is older than 30 days, **When** the log is viewed, **Then** the entry is no longer shown.

---

### User Story 7 - Operator and Workspace Controls (Priority: P3)

A self-hosted operator connects one supported mail provider and sets the inbound domain; until both are set, the feature is off. A workspace admin can switch the feature off for the whole workspace, which stops all filing and removes reply addresses from notifications.

**Why this priority**: Required for self-hosted adoption (goal G4) and for admin control, but not for the first cloud beta.

**Independent Test**: On a self-hosted instance with nothing configured, verify the feature is unavailable. Configure a provider and domain and verify the feature becomes available. As a workspace admin, turn the feature off and verify mail is no longer filed and notifications contain no reply address.

**Acceptance Scenarios**:

1. **Given** a self-hosted instance with no provider configured, **When** a manager opens the collection menu, **Then** the email option is not offered.
2. **Given** an operator who follows the setup guide, **When** they complete the provider-side steps and set the provider and domain, **Then** the feature becomes available without further steps and the total setup takes under 10 minutes.
3. **Given** a workspace admin, **When** they turn "Email to Outline" off under Settings → Features, **Then** mail to the workspace's addresses is not filed and comment notifications no longer contain reply addresses.

---

### Edge Cases

- **Unknown or suspended sender**: A message whose sender matches no active user of the workspace is dropped and logged as "Unknown sender". No reply is sent to that sender.
- **Sender case differences**: Sender matching is case-insensitive.
- **Provider redelivery**: If the same message is delivered more than once for the same address, exactly one page or comment is created.
- **Feature or address turned off in flight**: If an address is turned off or regenerated, or the feature is turned off for the workspace, between receipt and processing, the message is dropped and logged as "Address turned off" (or the equivalent for the workspace setting).
- **Attachments over the upload limit**: Attachments larger than the workspace upload size limit are not attached. The page notes which attachment was skipped, and the log records it.
- **Unreachable linked image**: If a linked image cannot be copied (timeout, error, not an image, too large), the original link is kept, the page is still created, and the failure is logged.
- **Very large messages**: Messages above 25 MB raw size are not processed and are logged as "Failed" with the reason.
- **Missing subject**: A message without a subject is titled "No subject".
- **Automated or looping mail**: Bounces, auto-replies and mail generated by Outline's own confirmations are not processed, to prevent loops.
- **Page deleted or unavailable at append time**: Handled as "page not found" (FR-013): the message is filed as a new page in the address's collection.
- **Address collection deleted**: All mail to its addresses is dropped and logged as "Address turned off".
- **Reply to a deleted thread or comment**: The reply is not posted and is logged as "Failed" with the reason.
- **Reply quoting only**: A reply that contains nothing but quoted text is not posted and is logged as "Failed" with the reason "Empty reply".
- **Multiple recipients**: Only the address that is part of this instance's inbound domain determines routing. If a message is addressed to several such addresses, each is processed separately.
- **Sender is also a page creator in a different workspace**: Matching is done only against users of the workspace the address belongs to.
- **Mail checks fail**: Results are recorded and shown; they never prevent filing.

## Requirements *(mandatory)*

### Functional Requirements

**Collection addresses and new pages**

- **FR-001**: Collection managers (users with manage permission on the collection, and workspace admins) MUST be able to turn email on for a collection. Turning it on MUST create exactly one active address per collection, of the form `<collection-slug>-<token>@<inbound domain>`, where the token is 10 random lowercase letters and digits.
- **FR-002**: Regenerating an address MUST replace its token immediately. Mail sent to the previous address after that moment MUST NOT be filed.
- **FR-003**: Turning email off MUST stop all mail to the address from being filed. Turning it on again MUST create a new address.
- **FR-004**: A message sent to an active collection address MUST create a published page at the top level of that collection, whose title is the message subject with any "Re:" or "Fwd:" prefix kept.
- **FR-005**: The page content MUST be the message's HTML body converted with the same conversion used by the HTML importer. If the message has no HTML part, the plain-text body MUST be used. Tables, lists and links MUST be preserved.
- **FR-006**: Attachments no larger than the workspace upload size limit MUST be attached to the page and listed as file blocks at the end of the page content. Larger attachments MUST be skipped and noted on the page.
- **FR-007**: Embedded images in the message MUST be stored with the page and displayed in it.
- **FR-008**: Images linked from the message body MUST be copied into Outline so they remain available after the original link expires. Copying MUST also work for links to hosts on a self-hosted instance's private network. If a copy fails, the original link MUST be kept and the page MUST still be created.
- **FR-009**: The original message MUST be stored with the page and viewable from the page menu under "View original message". It MUST be readable only by people who can read the page; it MUST NOT be publicly reachable.
- **FR-010**: The collection's Overview tab MUST show a "Send email to this collection" footer with the address for collections that have email on.
- **FR-011**: The collection menu MUST offer "Copy email address" to everyone who can see the collection. Managers MUST additionally be offered "Regenerate address", "Turn off email" and the delivery log.

**Adding to an existing page**

- **FR-012**: A message sent to `<address>+<page>@<inbound domain>` MUST be added to the bottom of the identified page instead of creating a new page. `<page>` MUST accept either the 10-character URL id of the page or its full slug.
- **FR-013**: The identified page MAY be in any collection. The sender MUST be able to view that page; if the page is not found or the sender cannot view it, the message MUST be filed as a new page in the address's collection, and the outcome MUST be recorded. The two cases MUST NOT be distinguishable to the sender.
- **FR-014**: Adding by email MUST only append a new section and MUST NOT change or delete existing content. It MUST NOT require edit permission on the page.
- **FR-015**: The appended section MUST begin with a heading containing the date and the message subject, followed by the converted body. Attachments, embedded images and linked images MUST be handled as in FR-006 to FR-008.

**Who a message is from**

- **FR-016**: The sender MUST be the `From` address of the message, matched case-insensitively against the email address of an active (not suspended) user of the workspace the address belongs to. A message with no matching sender MUST NOT be filed and MUST be logged as "Unknown sender".
- **FR-017**: A sender who can add pages to the collection MUST be recorded as the creator of the new page or as the author of the appended section.
- **FR-018**: A sender who can view the collection but cannot add pages to it (viewers and view-only guests) MUST be able to send email to the collection. Their message MUST be filed on behalf of the address owner, and the page header MUST read "Sent by <sender name> via email".
- **FR-019**: A message from a user who cannot view the collection MUST NOT be filed and MUST be logged as "No access".
- **FR-020**: The sender's confirmation MUST be sent to their account email address. For a new page it MUST contain the title and a link. For an append it MUST also contain the paragraph immediately above the new section.
- **FR-021**: Pages and sections created by email MUST record the message identifier and the sender, and MUST show "Sent by <sender> via email" in the page header.

**Reply by email**

- **FR-022**: Every comment notification email (new comment, reply and mention) MUST include a reply address for its comment thread.
- **FR-023**: The reply address MUST be the same for everyone notified about that thread, and MUST NOT depend on the recipient.
- **FR-024**: A reply MUST be posted as a comment in its thread, authored by the sender matched under FR-016, with quoted text and signatures removed. The workspace's normal commenting rules MUST apply.
- **FR-025**: A reply to a resolved thread MUST reopen the thread and add the comment to it.
- **FR-026**: Comment notification emails MUST keep the same message identifier and reference headers as before this feature.
- **FR-027**: A reply that is empty after quote removal, or whose thread or comment no longer exists, MUST NOT be posted and MUST be logged as "Failed" with a reason.

**Delivery log and processing**

- **FR-028**: Collection managers MUST be able to view a delivery log for each collection listing the time, sender, subject, outcome, mail checks and, where applicable, a link to the resulting page or comment. Entries older than 30 days MUST NOT be shown.
- **FR-029**: Delivery log outcomes MUST be one of: Filed, Added to page, Replied, Unknown sender, No access, Address turned off, Failed.
- **FR-030**: The SPF, DKIM and DMARC results reported by the provider MUST be recorded and shown in the log. These results MUST NOT prevent a message from being filed.
- **FR-031**: Each message MUST produce at most one page, appended section or comment per address, even when the provider delivers it more than once.
- **FR-032**: Messages whose processing fails MUST be retried up to three times with increasing delay, and then recorded as "Failed".
- **FR-033**: Provider notifications MUST be accepted only if they are authentic. Unauthenticated notifications MUST be rejected.
- **FR-034**: Bounces, auto-replies and mail generated by the instance's own confirmations MUST NOT be processed.
- **FR-035**: Email MUST only create pages, append to pages, or add comments. It MUST NOT edit or delete existing content.

**Access, rollout and administration**

- **FR-036**: Only collection managers and workspace admins MUST be able to turn email on or off, regenerate an address, or view the delivery log.
- **FR-037**: A message MUST be processed against the collection whose address received it, and the sender MUST be able to view that collection. Nothing a message does MUST grant access to a collection or page that the sender could not already see.
- **FR-038**: Workspace admins MUST be able to turn "Email to Outline" off for the whole workspace under Settings → Features. The setting MUST default to on. Turning it off MUST stop all filing for the workspace's addresses and remove reply addresses from comment notifications.
- **FR-039**: On cloud, the feature MUST be controllable by an Outline-managed feature flag so it can be enabled for design partners before general availability.
- **FR-040**: On self-hosted instances, the feature MUST be unavailable until the operator configures one supported mail provider and the inbound domain. Setup MUST NOT require any step beyond provider-side mail routing and the configuration values.
- **FR-041**: Deleting a page created or appended by email MUST also delete the original message stored for it.
- **FR-042**: Incoming messages MUST be acknowledged to the provider promptly, and processing MUST happen asynchronously so that provider retries are not triggered by slow processing.

### Key Entities

- **Collection Email Address**: The active inbound address for one collection. Has a token, the manager who turned email on, the time it last received mail, and a deleted state (regenerating creates a new one).
- **Inbound Message**: A delivery record for each received message: the provider, the message identifier, sender, recipient, subject, mail check results, outcome, reason for failure, the matched sender, the user the page was filed as, the resulting page or comment, and the stored original message.
- **Comment Reply Address**: The reply address for a comment thread, derived from the thread so it is the same for every recipient. Not separately stored.
- **Email Attribution on a Page**: Recorded on a page or appended section created by email: the message identifier and the sender, used for the "Sent by … via email" header and the activity feed.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The median time from a message arriving at the mail provider to the page or section existing in Outline is under 30 seconds.
- **SC-002**: Fewer than 1% of messages sent to valid, active addresses end in a "Failed" outcome.
- **SC-003**: In acceptance tests, 100% of messages from viewers and view-only guests to a collection address are filed, attributed to the address owner, and show the "Sent by" header.
- **SC-004**: In access tests, no user can view a page, attachment, image or original message created by email unless they could already view the collection the page is in: 100% of cases pass.
- **SC-005**: A collection manager can turn email on, copy the address and send a test message to it in under 2 minutes.
- **SC-006**: Within 60 days of general availability, 25% of active cloud workspaces have at least one collection address.
- **SC-007**: Within 90 days of general availability, 15% of comment replies in workspaces with notifications turned on come from email.
- **SC-008**: A self-hosted operator following the setup guide can enable inbound email in under 10 minutes.
- **SC-009**: In acceptance tests, a reply sent from a mail client adds exactly the new words as a comment in the correct thread, with no quoted text or signature, in 100% of cases.
- **SC-010**: Mail that fails SPF, DKIM or DMARC checks is still filed in 100% of tests, and the failed check is visible in the delivery log.

## Assumptions

Open questions from the PRD (section 15) and other gaps are resolved here. Each decision can be revisited in a later step.

- **Reply to a resolved thread (PRD Q1)**: The thread is reopened and the reply is added to it. This matches the PRD's leaning and keeps one thread for one conversation.
- **Mailing-list archive mode (PRD Q2)**: Out of scope for this release, as the PRD's non-goals already state. Google Groups traffic is filed through the normal rules.
- **"Re:" and "Fwd:" in titles (PRD Q3)**: Kept, as FR-3 of the PRD specifies. Keeping them makes the origin of forwarded mail visible; stripping them can be a later setting.
- **Confirmation emails (PRD Q4)**: Always sent to a sender whose message was filed, with no per-user opt-out in this release. Confirmations are not sent for dropped or failed messages, to avoid replies to unknown senders.
- **Per-collection templates (PRD Q5)**: Out of scope for this release.
- **Original message access (conflict resolved)**: The PRD asks that the original message be stored with the same upload preset as profile pictures so link previews open it without a signed link. That preset could make the message reachable by anyone with its URL, which conflicts with goal G3 and FR-009 of this spec. This specification therefore requires that the original message be readable only by people who can read the page, and that it be opened through an authorized request. Mobile and link-preview performance is a planning concern, not a reason to weaken access.
- **Copying linked images from private networks (security note)**: Outline copies images from URLs that external senders place in messages. This specification requires copying from private-network hosts on self-hosted instances (FR-008), so planning MUST include protections against misuse of that capability, such as limits on size, time and content type, and no redirects to unexpected hosts.
- **Appending to a page in another collection (conflict resolved)**: The PRD decides permission by the address's collection. Because appending writes into a page that may live in another collection, this specification also requires that the sender can view the target page (FR-013). Pages the sender cannot view are treated as not found, so the sender learns nothing about them.
- **Address owner for viewer messages (FR-018)**: The address owner is the manager who turned email on. If that user is no longer an active manager of the collection, the message is filed on behalf of a current workspace admin.
- **Re-enabling email**: Turning email on again after turning it off creates a new address, since the old one stopped working.
- **Deleted page**: Deleting a page created or appended by email deletes its stored original message (FR-041).
- **Size limit**: Raw messages above 25 MB are not processed. Attachments above the workspace upload limit are skipped with a note.
- **Missing subject**: The title is "No subject".
- **Reply from non-users**: Replies from addresses that match no active workspace user are dropped with no confirmation, consistent with the rule that Outline is not a help desk.
- **Inbound mail providers**: Amazon SES and Mailgun are the supported providers, as the PRD requires for customers and cloud. Operators choose one. The provider setup itself is an operator responsibility and is not part of the user experience.
- **Dependencies**: Existing comment notifications, the HTML import conversion, the workspace upload size limit, workspace settings for features, and the collection permission model are reused without change.
- **Rollout**: Cloud access is controlled by a feature flag: design partners from 18 January 2027 and all cloud workspaces at general availability. Self-hosted instances are off until configured.
- **Metrics**: Events for address changes and for pages, appends and comments created by email follow the existing event model and carry an indicator that the source was email. Exact event names are a planning concern.
