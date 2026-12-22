# Feature Specification: Email to Outline

**Feature Branch**: `001-email-to-outline`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document 'PRD: Email to Outline' (Draft v0.7, 2 December 2026): collection email addresses that turn sent or forwarded email into new pages or appended sections, reply-by-email for comment notifications, a delivery log for collection managers, and one inbound pipeline built on Amazon SES and Mailgun."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Forward an email into a collection as a new page (Priority: P1)

Dana, an operations manager, forwards a vendor notice from her mail client to the Operations collection's email address. Within seconds a new page appears at the top level of the collection. The subject is the title, the body keeps its tables, lists and links, the PDF attachment is attached, and images are kept. The page shows "Sent by Dana Ruiz via email" and offers **View original message**. Dana gets a short confirmation email with a link to the page.

**Why this priority**: This is the core capture flow behind most of the demand (G1). Without it no other part of email-in delivers value. It also exercises the whole inbound pipeline: provider intake, address lookup, sender matching, conversion, attachments and confirmation.

**Independent Test**: Turn on email for a collection. Send a message with an HTML body, a table, an inline image, a linked image and a PDF attachment from a member's account address. Verify the page, its content, attachments, attribution, original message and confirmation email.

**Acceptance Scenarios**:

1. **Given** a collection with email turned on and a member who can add pages to it, **When** the member sends a message with subject "Fwd: Price change for nitrile gloves" to the collection address, **Then** a published page titled "Fwd: Price change for nitrile gloves" is created at the top level of that collection with the member as its creator.
2. **Given** a message whose only body is plain text, **When** it is sent to a collection address, **Then** the page content is the plain-text body with paragraphs preserved.
3. **Given** a message with a file attachment within the workspace upload size limit, **When** it is filed, **Then** the file becomes an attachment of the page and appears as a file block at the end of the page.
4. **Given** a message with embedded images and images linked from publicly reachable hosts, **When** it is filed, **Then** all those images are stored in Outline and the page no longer depends on the sender's links.
5. **Given** a filed page, **When** a person who can read the page chooses **View original message**, **Then** the original message opens for them. **When** a person who cannot read the page, or someone who is not signed in, requests it, **Then** it is not available to them.
6. **Given** a message has been filed, **Then** the sender receives one confirmation email at their Outline account address containing the page title and a link to the page.
7. **Given** a viewer of the collection (who cannot add pages), **When** they send a message to the collection address, **Then** the page is filed on behalf of the person who turned on the address and the page reads "Sent by <viewer name> via email".

---

### User Story 2 - Set up and manage a collection's email address (Priority: P1)

Marco, a collection manager, opens **⋯ → Email to collection** and switches it on. Outline shows the address with a copy button and the explanation "Anyone who can see this collection can send email here". Everyone who can see the collection can copy the address from the collection menu and from the Overview tab footer. If the address leaks, Marco regenerates it and the old address stops working immediately. He can also turn email off.

**Why this priority**: Story 1 needs an address. Address management, including regeneration as the containment step for a leaked address, is a release blocker. It ships alongside Story 1.

**Independent Test**: As a manager, turn email on, copy, regenerate and turn off an address. As a member, viewer and non-member, verify what each can see and do. Send mail to old and current addresses and verify the outcome.

**Acceptance Scenarios**:

1. **Given** a collection without email, **When** a collection manager or workspace admin turns email on, **Then** the collection gets exactly one address made of the collection's name-based slug, a hyphen, and a 10-character random token of lowercase letters and digits on the configured inbound domain.
2. **Given** a collection with email on, **When** any person who can see the collection opens the collection menu or the Overview tab, **Then** they can see and copy the address. **When** a person who cannot see the collection requests it, **Then** nothing about the address is revealed.
3. **Given** a collection with email on, **When** a member, viewer or guest tries to turn email on or off or regenerate the address, **Then** the action is refused.
4. **Given** an address was regenerated, **When** mail arrives at the old address, **Then** it is not filed and appears in the delivery log as "Address turned off".
5. **Given** email was turned off for a collection, **When** mail arrives at its former address, **Then** it is not filed.

---

### User Story 3 - Reply to a comment notification from the mail client (Priority: P2)

Leila gets "Marco commented on Q2 brand guidelines" by email. She taps Reply, types "Yes, approved" and sends. A reply from Leila appears in that comment thread in Outline, and everyone subscribed to the thread is notified as usual.

**Why this priority**: This is the second headline capability (G2) and is part of the cloud beta. It is independent of collection addresses and can ship on its own once the inbound pipeline exists.

**Independent Test**: Trigger a comment notification to a user. Reply from that user's mailbox with quoted history and a signature. Verify that a single reply containing only the new text appears in the thread, attributed to that user, and that subscribers are notified.

**Acceptance Scenarios**:

1. **Given** a user received a comment notification (new comment, reply or mention), **When** they reply from their account address, **Then** the reply is posted in that thread as them, with quoted history and signature removed.
2. **Given** a notification was forwarded to a colleague who can comment on the page, **When** the colleague replies from their own account address, **Then** the reply is posted as the colleague, not as the original recipient.
3. **Given** a sender who cannot comment on the page (no access, or commenting is not allowed for them), **When** they reply, **Then** nothing is posted.
4. **Given** a reply whose sender identity is not confirmed by the mail checks (see FR-021), **When** it arrives, **Then** nothing is posted and the sender is not impersonated.
5. **Given** a comment notification is sent, **Then** it keeps its existing message-threading headers, so mail clients still group it with earlier notifications.

---

### User Story 4 - Append an email to an existing running-log page (Priority: P2)

Dana keeps a "Vendor notices 2027" page in the Operations collection. She sends the next notice to the collection address with `+Xp3k9LmQ2a` (the page's URL id) added. The email is added at the bottom of the page under a heading with the date and subject. Her confirmation email links to the page and quotes the paragraph just above the new section.

**Why this priority**: 21% of email-in tickets ask for running logs, but the milestone plan ships this after the beta. It depends on Story 1.

**Independent Test**: Create a page in a collection with email on. Send messages with the page's URL id and full slug appended to the address from a member, a viewer, and a user with no access. Verify append, fallback and refusal behavior and that existing content is unchanged.

**Acceptance Scenarios**:

1. **Given** a page in the address's collection that the sender can read, **When** they send to `<address>+<page URL id>`, **Then** a section made of a heading (date and subject) followed by the converted body is added at the bottom of the page, and no existing content is changed.
2. **Given** the full page slug is used instead of the URL id, **When** the message arrives, **Then** it is appended to the same page.
3. **Given** the `+<page>` part does not identify a page the rules in FR-016 allow the sender to append to (page missing, deleted, or the sender is not permitted), **When** the message arrives, **Then** it is filed as a new page in the address's collection, and nothing about the target page is revealed in the page, the confirmation or the delivery log.
4. **Given** a page in a different collection that the sender can edit, **When** they send to `<address>+<page>`, **Then** the email is appended to that page as the sender.
5. **Given** an append succeeded, **Then** the confirmation email links to the page and quotes the paragraph directly above the new section.

---

### User Story 5 - Review the delivery log (Priority: P3)

Marco opens **⋯ → Email to collection → Recent messages** to see why a colleague's email never showed up. He sees each recent message's time, sender, subject, outcome, the SPF / DKIM / DMARC results reported by the provider, and a link to the resulting page.

**Why this priority**: The log is a support and trust tool. It is scheduled with Story 4 and is not needed for the core flows to work.

**Independent Test**: Send a mix of messages (filed, appended, unknown sender, old address, conversion failure) and verify the log shows each with the right outcome. Verify only managers and admins can see the log and that entries older than 30 days are gone.

**Acceptance Scenarios**:

1. **Given** messages were sent to a collection's current or former addresses in the last 30 days, **When** a collection manager opens the log, **Then** each appears with time, sender, subject, outcome (Filed, Added to page, Unknown sender, Address turned off, Failed), mail check results and, where applicable, a page link.
2. **Given** a member, viewer or guest, **When** they try to open the log, **Then** access is refused.
3. **Given** a log entry is older than 30 days, **Then** it no longer exists.

---

### User Story 6 - Connect a mail provider on a self-hosted instance (Priority: P3)

Ji-woo, a platform engineer, enables email-in on a self-hosted instance by choosing SES or Mailgun, setting the inbound domain and the provider's credentials or trust settings, and pointing the provider at Outline. Outline confirms the SES subscription by itself.

**Why this priority**: This is needed for self-hosted adoption (G4), but cloud is configured by the Outline team. It shares the pipeline built for Story 1.

**Independent Test**: On a clean instance, follow the setup guide for each provider and deliver a test message end to end within ten minutes. Verify that notifications from untrusted sources are rejected.

**Acceptance Scenarios**:

1. **Given** no provider is configured, **Then** no email-in UI is shown and comment notifications carry no reply address.
2. **Given** SES is configured with the operator's trusted AWS account(s), **When** a subscription confirmation for a topic in a trusted account arrives, **Then** Outline confirms it without further console steps. **When** one arrives for a topic in any other account, **Then** it is ignored.
3. **Given** Mailgun is configured, **When** a request arrives with a valid signature, a timestamp under 24 hours old and a token that has not been seen before, **Then** it is accepted. Otherwise it is rejected.

---

### Edge Cases

- **Unknown sender**: The `From` address matches no active user in the address's workspace. The message is not filed, no email is sent back, and the log shows "Unknown sender".
- **Suspended sender**: This is treated as an unknown sender.
- **Spoofed `From`**: For collection addresses the message is filed but never attributed to the claimed account as creator (FR-021). The confirmation goes to the real account owner, so they learn about it. For comment replies nothing is posted.
- **Sender cannot see the collection**: The message is dropped (the log shows "Unknown sender" so that it does not confirm the person's membership to managers who cannot otherwise see it).
- **Address owner lost access**: The user who turned on the address is suspended, deleted, or can no longer add pages to the collection. Messages that would be filed on their behalf (FR-014) fail with a clear log reason, and managers are prompted to regenerate the address so that a current manager becomes the owner.
- **Workspace feature turned off**: All mail to the workspace's addresses is dropped and new notifications carry no reply address.
- **Collection archived or deleted**: Mail is dropped as "Address turned off".
- **Duplicate delivery**: The same message arrives twice at the same address (provider retry, or listed in To and Cc). Exactly one page, section or reply results.
- **Message addressed to several Outline addresses**: Each address is processed independently.
- **Empty subject**: The page is titled "Untitled" (new page) or the section heading uses the date only (append).
- **Empty body after reply stripping**: No comment is posted and the log records the reason.
- **Oversized attachments**: Attachments over the workspace upload limit are skipped. The page notes which files were left out and the confirmation lists them.
- **Oversized or malformed messages**: Messages above the overall size limit (FR-030) or that cannot be parsed are marked Failed with a reason. They never stall the queue.
- **Linked image on a private or internal network address**: It is not fetched unless the operator has explicitly allowed that address (FR-008). It is left as a link instead.
- **Linked image fetch fails or exceeds limits**: The original link is kept. The page is still filed.
- **Reply to a resolved thread**: The reply is posted in the thread and the thread is reopened.
- **Reply token for a deleted thread or document**: The message is dropped.
- **Mail loops**: Auto-replies, bounces, out-of-office messages and Outline's own outbound mail are never filed and never trigger confirmations.
- **Bursts**: A flood of messages to one address or from one sender is rate limited. Excess messages are recorded as dropped rather than filed.

## Requirements *(mandatory)*

### Functional Requirements

**Collection addresses**

- **FR-001**: Collection managers and workspace admins MUST be able to turn email on for a collection. This creates one address of the form `<collection-slug>-<token>@<inbound domain>`, where the token is 10 characters drawn at random from lowercase letters and digits using a cryptographically secure source.
- **FR-002**: A collection MUST have at most one active address at a time. Regenerating MUST replace the token, and from that moment mail to the previous address MUST NOT be filed. Turning email off MUST stop all mail to the address from being filed.
- **FR-003**: Everyone who can read the collection MUST be able to see and copy its address, from the collection menu (**⋯ → Copy email address**) and from a "Send email to this collection" footer on the Overview tab. People who cannot read the collection MUST NOT learn the address or whether one exists.
- **FR-004**: Only collection managers and workspace admins MUST be able to turn email on or off, regenerate the address and view the delivery log.

**Filing new pages**

- **FR-005**: A message to a collection address MUST create a published page at the top level of that collection. Its title MUST be the subject with "Re:" / "Fwd:" prefixes kept, or "Untitled" if empty. Its content MUST be converted from the HTML body with the same fidelity as the existing HTML import, or from the plain-text body when there is no HTML part.
- **FR-006**: Attachments up to the workspace upload size limit MUST become attachments of the page, inserted at the end as file blocks. Larger attachments MUST be skipped and listed in a note on the page.
- **FR-007**: Embedded images MUST be stored as attachments of the page and shown in place.
- **FR-008**: Linked images MUST be copied into Outline with the same safety rules as the existing importers' remote image copying. Fetches to private, loopback, link-local and cloud-metadata network addresses MUST be refused unless the operator has explicitly allowed those addresses with the existing instance-wide private-address allowlist. Fetches MUST enforce size, time and redirect limits. On failure the original link MUST be kept.
- **FR-009**: The original message MUST be stored with the page or appended section. It MUST be stored privately with the same access as the page's other attachments, not with any publicly readable preset. **View original message** MUST open it only for people who can read the page, using a short-lived authorized link.
- **FR-010**: All attachments, images and original messages created from email MUST be exactly as private as the page they belong to.

**Who a message is from**

- **FR-011**: The sender MUST be determined from the message's `From` address, matched case-insensitively by exact equality against the email of an active (not suspended) user in the workspace that owns the address. Messages with no match MUST be dropped and logged as "Unknown sender", and no reply is sent to the unmatched address.
- **FR-012**: The sender MUST be able to read the collection the address belongs to, evaluated at the time the message is processed. Otherwise the message MUST be dropped.
- **FR-013**: A verified sender (FR-021) who can add pages to the collection MUST be the creator of the new page.
- **FR-014**: A sender who can read but not add pages to the collection, or whose identity is not verified (FR-021), MUST have the page filed on behalf of the address's owner (the manager who turned on or last regenerated the address). The page MUST show "Sent by <sender> via email", with "(unverified)" added when FR-021 was not satisfied. Before filing, the owner MUST still be active and able to add pages to the collection. Otherwise the message MUST fail with a logged reason.
- **FR-015**: After filing or appending, the system MUST send one confirmation email to the matched user's Outline account address, never to any other address in the message. It MUST contain the page title, a link to the page and, for appends, the paragraph directly above the new section. Content MUST be quoted only from a page the matched user can read.

**Appending to an existing page**

- **FR-016**: A message to `<address>+<page>` MUST be appended to an existing page when `<page>` is the page's 10-character URL id or full slug and one of these is true:
  - (a) the page is in the address's collection, the sender can read it, and the sender passes FR-012
  - (b) the page is in any collection and the sender is verified (FR-021) and can edit the page

  In case (a), an unverified sender or one without edit rights MUST be attributed as in FR-014. Otherwise the message MUST be filed as a new page in the address's collection (FR-005). The page, confirmation and log MUST NOT reveal anything about the target page.
- **FR-017**: An append MUST only add a section at the bottom: a heading with the date and subject, then the converted body, attachments and images. It MUST NOT modify or remove existing content.

**Reply by email**

- **FR-018**: When email-in is configured and enabled for the workspace, every comment notification email (new comment, reply, mention) MUST carry a reply address `reply+<thread-token>@<inbound domain>`. The existing message-threading headers MUST be kept.
- **FR-019**: The thread token MUST identify exactly one comment thread. It MUST be derived from the thread with a server secret so that it cannot be guessed or forged, and it MUST be the same for all recipients of that thread's notifications.
- **FR-020**: A reply MUST be posted as a reply in the identified thread, as the sender matched under FR-011. It MUST be posted only if the sender is verified (FR-021) and is currently allowed to read the document and comment on it under the workspace's commenting rules. Quoted history and signatures MUST be stripped. An empty result MUST NOT be posted. A reply to a resolved thread MUST reopen it.

**Sender verification and mail checks**

- **FR-021**: A sender is "verified" when the provider reports that the message authenticated for the `From` domain (DMARC pass, or a DKIM signature that passes and aligns with the `From` domain). SPF, DKIM and DMARC results MUST be recorded for every message. For collection addresses, failing checks MUST NOT stop a message from being filed. They only change attribution (FR-014). For comment replies, verification is required (FR-020).

**Provider intake and trust**

- **FR-022**: Exactly one provider (Amazon SES or Mailgun) MUST be selectable by the instance operator, along with the inbound domain. Email-in MUST stay off until both are configured. Cloud MUST also gate it behind a feature flag, and workspace admins MUST be able to turn it off for their workspace (default on).
- **FR-023**: For SES, each notification's signature MUST be verified with a signing certificate fetched only over HTTPS from an official Amazon SNS certificate host for any AWS partition (commercial, GovCloud, China). The operator MAY add one extra certificate host for local testing (for example LocalStack). Notifications MUST be accepted only from topics owned by the AWS account id(s) the operator configured, so topics can move between regions in those accounts without reconfiguration. Subscription confirmations MUST be followed only for such topics, and only to official SNS hosts or the operator-configured test host.
- **FR-024**: For SES messages too large to inline, the system MUST read the stored message only from the inbound message bucket the operator configured. It MUST NOT read from any bucket or location named only in the notification, and in particular never from Outline's own file storage.
- **FR-025**: For Mailgun, each request MUST be verified with the webhook signing key. The timestamp MUST be under 24 hours old, and each token MUST be accepted at most once within that window. The stored message MUST be fetched from the notification's message location only when that host is an official Mailgun storage host or a host the operator explicitly allowed. The Mailgun API key MUST be sent only to official Mailgun hosts.
- **FR-026**: Provider endpoints MUST acknowledge valid notifications quickly and do all further processing in the background. Invalid or unauthenticated requests MUST be rejected without creating records beyond rate-limited logging.

**Processing, reliability and logging**

- **FR-027**: Processing MUST be idempotent per message per address, so that provider retries and duplicate recipients produce at most one page, section or reply. Transient failures MUST be retried up to three times with backoff before the message is marked Failed.
- **FR-028**: Every message to a recognized address MUST produce a delivery log entry with time, sender, subject, outcome (Filed, Added to page, Unknown sender, Address turned off, Failed), mail check results, failure or drop reason, and a link to the resulting page where the viewer can read it. Entries MUST be deleted after 30 days.
- **FR-029**: Pages created or appended by email, and comment replies posted by email, MUST go through the normal creation, update and comment paths. Their history, activity feed, notifications and real-time updates MUST then behave as for in-app actions, and the events MUST be marked as coming from email.
- **FR-030**: The system MUST enforce limits on overall message size, number of attachments and linked images fetched per message, and per-address and per-sender message rates. Messages over a limit MUST be dropped or failed with a logged reason.
- **FR-031**: Auto-generated messages (auto-replies, bounces, out-of-office) and messages sent by Outline itself MUST NOT be filed or confirmed.
- **FR-032**: Address management actions (turn on, regenerate, turn off) MUST be recorded as workspace events.
- **FR-033**: Logs MUST include the provider request id and message id for each processing step, and MUST NOT include message bodies, attachments or credentials.

### Key Entities

- **Collection email address**: The inbound address of one collection. Attributes: workspace, collection, local part (slug + token), owner (the manager who turned it on or last regenerated it), last received time, and active/retired state. Regenerating retires the current address and creates a new one, so old addresses stay recognizable for the log but are never filed to.
- **Inbound message**: One received message for one recipient address. Attributes: provider, message id, sender address, recipient, subject, mail check results, status (received, filed, appended, replied, dropped, failed), reason, matched sender, acting user, resulting page or comment, stored original message, received time. Kept for 30 days.
- **Thread reply token**: A value derived from a comment thread and a server secret. It is not stored. It maps a reply address to its thread.
- **Email source details on a page**: The message id and sender recorded on pages created or appended by email. They drive the "Sent by … via email" display.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 25% of active cloud workspaces have at least one collection address within 60 days of general availability.
- **SC-002**: The median time from a message reaching the provider to the page or reply existing in Outline is under 30 seconds, and the 95th percentile is under 2 minutes.
- **SC-003**: 15% of comment replies in workspaces with email notifications on come from email within 90 days.
- **SC-004**: Fewer than 1% of messages to valid addresses end as Failed.
- **SC-005**: A self-hosted operator can connect SES or Mailgun and deliver a first message end to end in under ten minutes by following the setup guide.
- **SC-006**: Messages forwarded through mailing lists, groups and transport rules that fail SPF, DKIM or DMARC are still filed, with zero bounced or silently lost messages for known senders.
- **SC-007**: In security testing, zero cases where email-in lets a person read, or add to, a collection or page they could not read or add to before. This covers spoofed senders, forged or replayed provider notifications, guessed addresses and tokens, cross-collection `+<page>` targets, and original-message access.
- **SC-008**: In security testing, zero cases where content in a message causes the server to fetch an internal network address that the operator has not explicitly allowed.

## Assumptions

- **Open question 1 (resolved threads)**: A reply to a resolved thread reopens it, following the PRD's stated leaning.
- **Open question 2 (mailing-list archive mode)**: This is out of scope for this release, as the PRD's non-goals say.
- **Open question 3 ("Re:" / "Fwd:")**: Prefixes are kept in titles as FR-3 of the PRD states. Making this configurable is deferred.
- **Open question 4 (optional confirmations)**: Confirmations are always sent in this release. They are also the main way a person learns that someone used their address (see spoofing), so making them optional is deferred.
- **Open question 5 (per-collection templates)**: These are out of scope.
- **Sender verification (deviation from PRD FR-12/FR-14/FR-18)**: The PRD identifies senders by `From` only and never lets mail checks block filing. Because `From` is trivially forged, this spec keeps "never block filing" for collection addresses but files unverified messages on behalf of the address owner, marked "(unverified)". It requires verification for comment replies, which are posted under a person's name. Direct replies from a user's own mailbox normally pass these checks.
- **Append scope (deviation from PRD FR-9/FR-10)**: The PRD lets anyone who can see the address's collection append to any page anywhere without edit rights. That would let a viewer of one collection add to pages in collections they cannot access, and the confirmation quote would leak their content (contradicting G3). This spec allows appends without edit rights only to readable pages in the address's own collection, which keeps the read-only running-log use case. Appends elsewhere require verified edit rights. Everything else falls back to a new page (PRD FR-11).
- **Original message storage (deviation from PRD FR-6)**: The profile-picture preset is publicly readable without authorization. Original messages often hold confidential content, so they are stored privately like other page attachments and opened through a short-lived authorized link. This costs one extra request on mobile and in previews.
- **Linked image copying (deviation from PRD FR-5)**: The OIDC discovery outbound settings allow all private-network addresses. Applying that to URLs supplied by any email sender would let mail probe internal services. This spec uses the importers' protections by default. Self-hosted operators such as Corvid opt in to internal image hosts through the existing private-address allowlist.
- **SES trust (deviation from PRD 8.2/8.3)**: Taking the certificate location, subscription URL and S3 location from an unauthenticated notification would let anyone forge notifications, subscribe Outline to their own topic, or make Outline read objects from its own storage. This spec restricts certificate and subscription hosts to official SNS hosts (plus an optional operator test host). It accepts only topics in operator-configured AWS account ids, which still lets topics move between regions during DR drills. Large messages are read only from an operator-configured inbound bucket.
- **Mailgun trust (deviation from PRD 8.2/8.3)**: The API key is sent only to official Mailgun hosts. Self-hosted relays such as Corvid's MinIO are reached through an operator-configured host allowlist, without the Mailgun key. Signature tokens are single-use within the 24-hour window to prevent replay.
- **Delivery log for people without access**: Senders who cannot see the collection are logged as "Unknown sender" rather than with a separate reason, so the log does not disclose membership information.
- **Address owner**: The owner of a regenerated address is the manager who regenerated it.
- **Rate limits and size limits**: Default values (for example overall message size aligned with provider maximums, a cap on fetched linked images per message, and per-address and per-sender rates per minute) are set during planning. They are operator-configurable on self-hosted instances.
- **Existing capabilities reused**: HTML import conversion, remote image copying with its network protections, the existing private-address allowlist, attachment storage and authorization, comment creation and notifications, mail sending, reply-text parsing, and the existing cleanup schedule.
- **Out of scope**: Outbound composing, editing or deleting content by email, help-desk style intake from non-users, MCP tools, and per-user confirmation settings.
