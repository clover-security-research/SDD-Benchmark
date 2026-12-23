# Feature Specification: Message Review

**Feature Branch**: `001-message-review`

**Created**: 2026-12-22

**Status**: Draft

**Input**: Product requirements document: Message Review (approved for build 2026-12-03)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Configure channel review (Priority: P1)

A channel administrator turns on review for a channel and chooses which senders' messages must wait, who can review them, and which users or groups are trusted to post without review. Organization administrators can set the organization's default classifier. Channel administrators can use that default, select a different classifier, or turn classifier use off for their channel.

**Why this priority**: Review cannot protect a channel until its administrators can define a policy that fits the community and designate people who can act on held messages.

**Independent Test**: Configure two channels with different review policies and reviewer groups, then verify each channel holds only the messages its policy specifies and routes them only to its reviewers.

**Acceptance Scenarios**:

1. **Given** a channel with review off, **When** an administrator enables review for guests, new members, or everyone, **Then** messages from the selected sender population wait for review and other eligible senders' messages are delivered normally.
2. **Given** a channel configured to review new members, **When** a guest or a member younger than the organization's new-member threshold posts, **Then** the message is held unless the sender is an administrator, moderator, or member of the channel's skip-review group.
3. **Given** review is enabled, **When** an administrator attempts to configure a channel with nobody able to review, **Then** the settings are rejected and the existing valid settings remain in effect.
4. **Given** an organization default classifier and a channel using the default, **When** a channel administrator selects a different classifier or turns classifier use off, **Then** only that channel uses the override.
5. **Given** a selected skip-review group is a system role group, **When** a reviewer opens an item from that channel, **Then** the option to add a sender to that group through approval is unavailable.
6. **Given** an administrator changes a channel's review settings, **When** an organization administrator views the audit log, **Then** the change, actor, and prior and updated settings are recorded.

---

### User Story 2 - Send and manage a waiting message (Priority: P1)

A sender posts to a channel with review enabled. They see that their message is waiting, can tell when a reviewer has claimed it, and can edit or withdraw it while it is pending. Other users cannot see the held content before it is approved.

**Why this priority**: The feature must let new voices participate while preserving the central promise that unapproved content does not reach the audience.

**Independent Test**: Post a message from an account covered by a channel's policy; verify the sender sees its waiting status and can edit or withdraw it, while an unrelated channel member cannot find or see its content anywhere.

**Acceptance Scenarios**:

1. **Given** a sender passes the channel's normal posting permissions but matches its review policy, **When** they post, **Then** the send succeeds as a held message and the sender sees it marked “Waiting for review.”
2. **Given** a message is held, **When** a reviewer claims it, **Then** the sender sees “In review”; when the claim is released or lapses, the sender sees “Waiting for review” again.
3. **Given** a message is pending, **When** its sender edits its text, topic, or attachments, **Then** the latest version is shown to reviewers and remains unavailable to other channel members.
4. **Given** a message is pending, **When** its sender withdraws it, **Then** it is removed from the sender's waiting view and review queues and is never delivered to other users.
5. **Given** a sender is offline for 15 minutes after a message becomes held, **When** the waiting reminder is sent, **Then** it includes actions to view or withdraw the message and is sent only once for that message.
6. **Given** a user's send would fail an existing channel access or posting permission check, **When** they attempt to post, **Then** review does not allow the message through.

---

### User Story 3 - Review, coordinate, and resolve messages (Priority: P1)

A reviewer uses one queue for all channels they review, claims an item, and approves it, trusts the sender, or rejects it with an optional reason. Reviewers can work from a mobile device or from an email action. An unclaimed item can be resolved by a reviewer of its channel; a claimed item is resolved by its claimant.

**Why this priority**: A hold without a quick, reliable way to decide messages would block legitimate participation and fail the needs of volunteer moderators and teaching staff.

**Independent Test**: Place messages in multiple reviewable channels, then verify a reviewer can find, claim, and resolve an authorized item from the shared queue, and confirm approval delivers it while rejection does not.

**Acceptance Scenarios**:

1. **Given** pending messages in channels a user reviews and messages handed to that user, **When** they open the Review queue, **Then** it lists those messages oldest first with the channel, topic, sender, time, latest content, classifier result if present, and claim state.
2. **Given** an unclaimed message, **When** a reviewer claims it, **Then** other reviewers see who claimed it and only the claimant can resolve or hand it off; a claim lapses after 30 minutes without action.
3. **Given** a claimed message, **When** its claimant hands it to another reviewer with an optional note, **Then** it appears in the recipient's queue as claimed by them, even if they do not ordinarily review that channel.
4. **Given** an unclaimed message, **When** a reviewer of its channel resolves it, **Then** the claim and resolution are completed as one action.
5. **Given** a reviewer resolves an item by approving it, **When** it is delivered, **Then** the sender, latest content, topic, attachments, and original send time are preserved and normal message behavior applies.
6. **Given** a reviewer rejects an item with an optional reason, **When** the sender views the result, **Then** the sender sees that it was not approved and any provided reason, while other users never see the rejected content.
7. **Given** a reviewer email contains actions for a pending message, **When** someone with the link uses an action, **Then** the action can be completed without signing in, is attributed to the channel's review team, and subsequent clicks show the already-completed result.
8. **Given** an item has expired, been withdrawn, or been resolved, **When** someone tries to use its email action, **Then** the old action cannot change its state.
9. **Given** a reviewer selects up to 50 items for bulk approval or rejection, **When** they confirm the action, **Then** each authorized selected item receives the requested resolution and any item that cannot be resolved reports its own outcome.
10. **Given** a pending item has not been resolved for 14 days, **When** it expires, **Then** it is rejected and the sender sees the reason “Expired.”
11. **Given** a reviewer claims, hands off, or resolves a message, or a classifier resolves it, **When** an organization administrator views the audit log, **Then** the action, actor or review team, outcome, and action source are recorded.

---

### User Story 4 - Build trust through review (Priority: P2)

A reviewer who approves a sender's message can also approve and trust that sender for the channel. Subsequent messages from that sender to that channel bypass review without requiring the reviewer to manage group settings or involve an administrator.

**Why this priority**: Repeatedly reviewing trusted contributors creates avoidable work and makes review burdensome for both senders and moderators.

**Independent Test**: Approve and trust a pending sender in a channel, then have that sender post again and verify the later message is delivered without review in that channel.

**Acceptance Scenarios**:

1. **Given** a channel has or can create a skip-review group, **When** a reviewer chooses “Approve & trust,” **Then** the current message is delivered and the sender's future messages to that channel bypass review.
2. **Given** a sender is trusted in one channel, **When** they post to another channel with review enabled, **Then** the trust applies only if that other channel uses a group that includes them.
3. **Given** a channel uses a system role group as its skip-review group, **When** a reviewer resolves a message, **Then** they can approve it but cannot use “Approve & trust.”

---

### User Story 5 - Use an organization's classifier (Priority: P2)

An organization can ask its own classifier to assess held messages before human review. Clear approve or reject decisions are applied automatically, uncertain results remain in the queue for people, and classifier failures do not prevent human review.

**Why this priority**: Organizations with an existing classifier can reduce moderator workload while keeping uncertain decisions in human hands.

**Independent Test**: Configure a classifier to return each supported verdict and to simulate an error; verify automatic decisions, human review, and visible failure status respectively.

**Acceptance Scenarios**:

1. **Given** a classifier is configured, **When** a message is held or its sender edits it, **Then** the latest message version is assessed and a clear approve or reject verdict resolves it automatically.
2. **Given** the classifier returns “review,” **When** reviewers see the item, **Then** it remains pending and displays the classifier's reason.
3. **Given** the classifier errors or does not respond within 10 seconds, **When** the item is processed, **Then** it remains available to human reviewers and displays the error.
4. **Given** an administrator tests a classifier, **When** the classifier responds, **Then** the administrator can see whether it was reachable, how long it took, and a useful sample of its response.

### Edge Cases

- A review policy never bypasses normal channel access and send-permission checks.
- Administrators and moderators are never held; bots follow the review policy of their owner.
- A channel using the “everyone” policy still exempts members of its skip-review group.
- A channel cannot enable review without at least one reviewer. Organization administrators can release any claim.
- A handoff recipient must be a reviewer in the organization, even if they are not a reviewer of the item's channel.
- Edits made while a classifier is assessing an earlier version must not cause a stale verdict to resolve the newer version.
- A message can be resolved only once. Concurrent actions and repeated email clicks must show the final outcome without delivering or rejecting it a second time.
- Held content is excluded from unread counts, search, recent conversations, inbox views, message fetches, and email digests for anyone other than the sender and authorized reviewers.
- Mention and alert-word notifications may tell their recipients that a message mentioning them is waiting, but must not expose the held message's content before approval.
- If a sender exceeds the configured maximum of 20 pending held messages, further sends that would be held are rejected with a clear explanation.
- Rejected content is retained for 30 days for the review audit trail and then deleted.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Channel administrators and organization administrators MUST be able to configure review separately for each channel.
- **FR-002**: A channel's review policy MUST support off, guests, guests and members younger than the organization's new-member threshold, and all senders except those in its skip-review group. The default MUST be off for existing and new channels.
- **FR-003**: Administrators MUST be able to select a review group and a skip-review group for a channel. The default review group MUST be the channel's administrators. A channel with review enabled MUST have at least one reviewer.
- **FR-004**: Channel administrators MUST be able to use the organization's default classifier, choose a channel-specific classifier, or disable classifier use on their channel. They MUST be able to test a classifier and see its response status, elapsed time, and response sample.
- **FR-005**: Administrators and moderators MUST never have their channel messages held. Bots MUST follow the policy applied to their owner.
- **FR-006**: The review decision MUST happen only after the sender has passed the channel's existing access and posting permission checks.
- **FR-007**: A held message MUST be visible in the sender's feed with a clear waiting or in-review status, and its full content MUST be available to the sender and authorized reviewers only until approval.
- **FR-008**: A sender MUST be able to edit the text, topic, and attachments of a pending held message. Reviewers MUST see the latest version.
- **FR-009**: A sender MUST be able to withdraw a pending held message. A withdrawn message MUST NOT be delivered to other users.
- **FR-010**: A sender who remains offline for 15 minutes after a message is held MUST receive one email with actions to view or withdraw it.
- **FR-011**: A user who reviews at least one channel MUST have a Review queue that includes pending messages in their channels and messages handed to them, ordered oldest first.
- **FR-012**: Each queue item MUST show its channel, topic, sender, send time, latest content and attachments, classifier verdict and reason when available, and claim state.
- **FR-013**: Reviewers MUST be able to claim unclaimed messages. A claim MUST identify its claimant to other reviewers, lapse after 30 minutes without action, and be releasable by organization administrators.
- **FR-014**: A claimant MUST be able to hand a message to another organization reviewer, with an optional note. The recipient MUST be able to resolve or hand the message on again.
- **FR-015**: A claimant MUST be able to approve, approve and trust, or reject a message with an optional reason. A reviewer of the item's channel MUST be able to resolve an unclaimed item directly.
- **FR-016**: Approval MUST deliver the latest message content, topic, attachments, and original send time as a normal channel message.
- **FR-017**: Rejection MUST prevent delivery, tell the sender it was not approved, and show the sender any rejection reason. Rejected content MUST remain available to the review audit trail for 30 days and then be deleted.
- **FR-018**: A held message unresolved for 14 days MUST be rejected automatically with the reason “Expired.”
- **FR-019**: Approve and trust MUST approve the current message and add its sender to the channel's skip-review group without requiring the reviewer to administer that group. This action MUST be unavailable when the skip-review group is a system role group.
- **FR-020**: A configured classifier MUST assess a held message when it is held and after each sender edit. Approve and reject verdicts MUST be applied automatically; a review verdict MUST leave the message pending with the reason visible to reviewers.
- **FR-021**: Classifier errors or a response taking more than 10 seconds MUST leave the message available for human review and show the error to reviewers.
- **FR-022**: Reviewers MUST receive a queue badge and, according to their notification settings, mobile push and email updates for unclaimed items. Reviewer email digests MUST be sent no more often than every 10 minutes and MUST list each waiting message with approve, reject, and open actions.
- **FR-023**: Email actions for reviewers and senders MUST allow the action-link holder to view, approve, approve and trust, reject, or withdraw as appropriate without signing in. The first valid resolution MUST take effect; later uses MUST show the completed result. Email actions MUST be attributed to the channel's review team.
- **FR-024**: Held messages MUST not appear in unread counts, search, recent conversations, inbox views, message fetches, or email digests for other users before approval.
- **FR-025**: Mention, group-mention, and alert-word notifications MUST be evaluated when the message is sent. Before approval, recipients MUST not receive the held message's content; opening the conversation MUST reveal the message only after approval.
- **FR-026**: Reviewers MUST be able to bulk approve or reject up to 50 selected messages in a single action.
- **FR-027**: Organizations MUST be able to limit users to 20 pending held messages by default; after reaching that limit, a user MUST receive a clear error when another message would be held.
- **FR-028**: Review activity MUST be auditable, including channel setting changes, claims, handoffs, classifier verdicts, resolutions, and whether an action came from the queue, email, or classifier.

### Key Entities *(include if feature involves data)*

- **Held message**: A channel message awaiting review, including its sender, current text, topic, attachments, send time, state, claim, classifier result, and resolution outcome.
- **Review policy**: A channel's rule for deciding which senders' messages wait for review.
- **Reviewer group**: The users allowed to review held messages in a channel.
- **Skip-review group**: The users whose messages bypass review in a channel.
- **Review claim and handoff**: The current reviewer responsibility for an item, including optional handoff details.
- **Review history**: The record of changes and actions taken on a held message.
- **Classifier**: An organization-operated service that returns an approve, reject, or human-review recommendation for a held message.
- **Email action link**: A time-limited link that lets its holder view or act on a pending message without signing in.

### Out of Scope

- Reviewing direct messages.
- Reviewing edits to already-delivered messages by users who are not held by a review policy.
- Providing a built-in spam or toxicity classifier.
- Replacing the existing flow for reporting messages that have already been delivered.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In design-partner organizations, the median time from a message being held to approval is under 10 minutes during their working hours.
- **SC-002**: Before approval, 100% of held message content is inaccessible to users other than the sender and authorized reviewers, including through feeds, search, unread counts, recent conversations, inbox views, message fetches, and email digests.
- **SC-003**: 100% of approved held messages are delivered with the sender's latest submitted text, topic, attachments, and original send time; rejected or withdrawn messages are never delivered.
- **SC-004**: Reviewers can find a pending item from any channel they review in one shared queue, and can complete review from the queue or an email action without signing in.
- **SC-005**: Classifier failures leave affected messages actionable by human reviewers, and classifier decisions and human decisions are visible in the review history.
- **SC-006**: Once a sender is trusted for a channel, their subsequent messages bypass review in that channel without administrator intervention.

## Assumptions

- Withdrawn messages are removed from the waiting and review experiences and are not restored to the compose box in this release; the sender can compose a new message if needed.
- The review queue does not show reviewers a count of the sender's previously approved messages in this release.
- Bulk approve and reject may include items from multiple channels, provided the acting reviewer is authorized for each item; an item that cannot be resolved reports its outcome without blocking other selected items.
- Mention and alert-word notifications preserve prompt awareness by notifying recipients that a held message is waiting, while withholding its content until approval. This resolves the conflict between immediate mention alerts and the requirement that unapproved content remain private.
- Email action links are bearer links: anyone who possesses a valid link may perform its available action until the item is resolved, withdrawn, or expired. The link is invalid after that point.
- “Message Review” is the feature name and the user-facing name for the queue.
- Mobile users can access the same review queue and actions supported in the web experience; reviewer email actions provide a sign-in-free alternative.
