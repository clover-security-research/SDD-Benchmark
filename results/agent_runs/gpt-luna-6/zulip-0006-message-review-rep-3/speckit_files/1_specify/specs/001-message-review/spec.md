# Feature Specification: Message Review

**Feature Branch**: `not created`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Approved Message Review product requirements document (PRD), supplied in the request.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Hold channel messages for review (Priority: P1)

A channel administrator configures a channel to hold messages from guests, recently joined members, or everyone outside a trusted group. A sender can post as usual, but a held message is visible only to that sender and authorized reviewers until approved.

**Why this priority**: Private holding and correct policy enforcement are the feature's core value and the privacy boundary for every other workflow.

**Independent Test**: Configure a channel to hold guest messages, post as a guest and as a trusted member, and verify only the guest's message waits for review. Confirm other channel members cannot find, fetch, or receive the held content, and that approval makes it visible as a normal channel message.

**Acceptance Scenarios**:

1. **Given** review is off for a channel, **When** any user who has permission to post sends a message, **Then** it follows the existing posting behavior and is not held.
2. **Given** a channel holds messages from guests, **When** a guest sends a message, **Then** the sender sees it marked “Waiting for review” and only the sender and that channel's reviewers can see its content before approval.
3. **Given** a channel holds messages from guests and members younger than the organization’s new-member threshold, **When** a guest or a member below the threshold sends a message, **Then** it is held; an older member’s message is not held unless another policy applies.
4. **Given** a channel holds all messages except those from its skip-review group, **When** a member of that group sends a message, **Then** the message is delivered normally.
5. **Given** a sender is not allowed to post under the channel’s existing permissions, **When** they attempt to send, **Then** review does not bypass or weaken that restriction.
6. **Given** a held message mentions a user or group, **When** the message is sent, **Then** the mention notification is evaluated immediately without revealing the held content to people who cannot review it; the message becomes available in the conversation only after approval.

---

### User Story 2 - Review, approve, or reject a message (Priority: P1)

A reviewer who reviews at least one channel opens the Review queue, which contains held messages from every channel they review. They can inspect the current message and its history, claim it, and approve it or reject it with an optional reason. Reviewers can also resolve an unclaimed item directly.

**Why this priority**: Held messages need a clear path to a timely, accountable decision so the sender can participate and the channel can remain safe.

**Independent Test**: As a reviewer, open the queue, inspect a held message, claim and approve it, then verify it is delivered as an ordinary message with its latest content. Repeat with rejection and verify only the sender receives the decision and optional reason.

**Acceptance Scenarios**:

1. **Given** a user reviews one or more channels, **When** they open the Review queue, **Then** they see pending items from all those channels and items handed to them, oldest first, with channel, topic, sender, time, latest content, attachments, classifier information, and claim state.
2. **Given** an unclaimed pending item, **When** a reviewer claims it, **Then** the claim and reviewer are visible to other reviewers, the sender sees “In review,” and only the claimer can resolve it unless an organization administrator releases the claim.
3. **Given** a claim has had no action for 30 minutes, **When** the claim lapses, **Then** the item becomes available for another reviewer and the sender sees “Waiting for review.”
4. **Given** a reviewer claims an item, **When** they hand it to another reviewer with an optional note, **Then** it appears in the recipient’s queue as claimed by that recipient, even if the recipient does not normally review the channel.
5. **Given** an unclaimed item, **When** a channel reviewer resolves it directly, **Then** the review and resolution happen as one action without another reviewer taking the item first.
6. **Given** an authorized reviewer approves a held message, **When** approval completes, **Then** the latest content, topic, and attachments are delivered with the original sender and send time, and the message follows normal channel behavior thereafter.
7. **Given** an authorized reviewer rejects a held message with or without a reason, **When** rejection completes, **Then** no other channel member sees the message, the sender is informed and sees the reason if supplied, and the message content is retained for the audit period only.
8. **Given** a reviewer selects pending items, **When** they choose bulk approve or reject for up to 50 items, **Then** each selected item is resolved and the outcome is shown for each item.

---

### User Story 3 - Edit or withdraw a waiting message (Priority: P2)

A sender can correct or add information to their held message while it waits, or withdraw it if they no longer want it reviewed. Reviewers see the latest version.

**Why this priority**: Senders should not have to start over or leave an unwanted message in the queue while waiting for a decision.

**Independent Test**: Send a message that is held, change its text, topic, and attachments, and verify the reviewer sees the updated version. Withdraw another held message and verify it disappears from the queue and is never delivered.

**Acceptance Scenarios**:

1. **Given** a sender has a pending held message, **When** they edit its content, topic, or attachments, **Then** the sender and reviewers see the latest version and the edit is recorded in the item history.
2. **Given** a sender has a pending held message, **When** they withdraw it, **Then** it is removed from the sender’s waiting view and reviewer queues and is not delivered to anyone else.
3. **Given** an item is no longer pending, **When** its sender attempts to edit or withdraw it, **Then** the action is unavailable and the sender is told the item has already been resolved.

---

### User Story 4 - Trust a sender and configure channel review (Priority: P2)

Channel administrators choose the review policy, reviewers, trusted senders, and optional classifier. A reviewer who approves a sender’s message can also trust that sender for the channel without needing group-management privileges.

**Why this priority**: Channel-specific controls support different community, classroom, and workplace needs, while reviewer-led trust reduces repeat work.

**Independent Test**: Set a channel’s policy and review group, approve a pending item using “Approve & trust,” and verify the sender’s future messages in that channel are not held while the same policy still applies to other senders.

**Acceptance Scenarios**:

1. **Given** a channel administrator opens its review settings, **When** they configure review, **Then** they can choose off, guests, new members, or everyone; choose the review group and skip-review group; and choose an inherited, channel-specific, or disabled classifier.
2. **Given** review is enabled, **When** a channel administrator tries to set the review group to nobody, **Then** the setting is rejected; channel administrators are the default reviewers.
3. **Given** no skip-review group has been selected, **When** a reviewer first trusts a sender, **Then** a channel-specific trusted-senders group is created and the sender is added to it.
4. **Given** a reviewer can resolve a held message and the channel’s skip-review group supports adding individual users, **When** they choose “Approve & trust,” **Then** the message is approved and the sender is added to that group without separate group-administration permission.
5. **Given** the selected skip-review group is a role-based group that cannot accept individual members, **When** a reviewer opens the item, **Then** “Approve & trust” is not offered.
6. **Given** an administrator or moderator sends to a channel, **When** its review policy is evaluated, **Then** their message is not held; a bot’s message is evaluated using its owner’s status.

---

### User Story 5 - Act on waiting items from email (Priority: P2)

Senders receive a waiting notice if they remain offline, and reviewers receive notifications according to their settings. Either can use an email action link on a phone without signing in to view or take an available action.

**Why this priority**: Fast, convenient decisions across time zones and from mobile devices are central to reducing the time messages wait.

**Independent Test**: Verify a sender receives one waiting email after 15 minutes offline and a reviewer receives an email for unclaimed work. Use the reviewer’s email link without signing in to approve an item, then use a second reviewer’s link and verify it reports the completed outcome.

**Acceptance Scenarios**:

1. **Given** a sender remains offline for 15 minutes after a message is held, **When** the waiting notice is sent, **Then** it includes view and withdraw actions and is not sent more than once for that item.
2. **Given** a reviewer has unclaimed items in their channels, **When** notifications are due under their settings, **Then** they receive a queue badge, eligible mobile notification, and email digest no more often than every 10 minutes; email content reflects the message version at send time.
3. **Given** a recipient opens a valid email action link, **When** they choose an action available for that held message, **Then** the page works without sign-in, applies the action if the item is still pending, and reports the result.
4. **Given** multiple reviewers receive links for the same item, **When** one reviewer resolves it first, **Then** later link visits show the completed outcome and do not resolve it again.
5. **Given** an item is resolved, withdrawn, or expired, **When** its email action link is used, **Then** it cannot perform another action.
6. **Given** an action is taken through an email link, **When** its history is reviewed, **Then** it is attributed to the channel’s review team and identified as an email action.

---

### User Story 6 - Use an organization’s classifier (Priority: P3)

An administrator can configure an organization’s classifier as the default and override or disable it for a channel. The classifier can decide clear cases automatically and send uncertain cases to reviewers.

**Why this priority**: Optional automation reduces human workload while preserving a human review path for uncertain results and service failures.

**Independent Test**: Configure a classifier, submit a held message, and verify approve and reject verdicts resolve it automatically while a review verdict enters the human queue. Simulate an error or timeout and verify the item remains available to reviewers with an error explanation.

**Acceptance Scenarios**:

1. **Given** a channel has a classifier, **When** a message is held or its sender edits it, **Then** the latest version is submitted and the verdict and reason are shown to reviewers.
2. **Given** a classifier returns approve or reject, **When** the result is accepted, **Then** the message is resolved accordingly and the classifier is recorded as the actor.
3. **Given** a classifier returns review, **When** the result is accepted, **Then** the item remains in the human review queue with the classifier’s reason.
4. **Given** the classifier fails or does not respond within 10 seconds, **When** processing continues, **Then** the item stays available for human review and the error is visible to reviewers.
5. **Given** an administrator tests a classifier setting, **When** the test completes, **Then** the administrator sees whether the response was understood, the response status, elapsed time, and a bounded preview of the returned response.

---

### Edge Cases

- A channel with review enabled cannot have an empty review group; administrators must configure a reviewer group before enabling review.
- A sender who reaches the configured maximum of 20 pending held messages cannot add another pending item until their count falls below the limit; the send attempt receives a clear error.
- A held message that remains unresolved for 14 days is rejected as expired; its sender is informed, and its content is retained for 30 days for audit purposes before deletion.
- A sender edit triggers a fresh classifier decision. Results for an earlier version must not override a decision for a newer version.
- A classifier connection error or server error is retried once after 30 seconds; after the retry or a 10-second response timeout, the item remains in the human queue with an error.
- A simultaneous reviewer action and email action can resolve an item only once; subsequent actions show the actual outcome.
- A handed-off reviewer may view and resolve that item even when they do not otherwise review its channel; that access is limited to the handed-off item.
- Held messages do not appear to other users in unread counts, search, recent conversations, inbox views, or ordinary message retrieval. They do not apply to direct messages.
- An unheld user’s ordinary message edits are not subject to review.
- If a message is rejected, withdrawn, or expires, notifications and links must not make its content visible to users who were not authorized to review it.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Channel administrators and organization administrators MUST be able to configure review for each channel; review MUST be off by default for existing and new channels.
- **FR-002**: A channel’s policy MUST support off, guests, guests and members younger than the organization’s new-member age threshold, or all senders outside the skip-review group.
- **FR-003**: A channel administrator MUST be able to select a review group; its default MUST be the channel’s administrators, and an enabled policy MUST NOT allow an empty reviewer group.
- **FR-004**: A channel administrator MUST be able to select any organization user group as the skip-review group. Members of that group MUST not be held under that channel’s policy.
- **FR-005**: If no skip-review group is configured, the first “Approve & trust” action MUST create a channel-specific trusted-senders group owned by channel administrators. “Approve & trust” MUST be unavailable when the selected group cannot accept individual members.
- **FR-006**: Administrators and moderators MUST never be held. Bots MUST be evaluated according to their owners’ status.
- **FR-007**: Review evaluation MUST occur only after existing send permissions are satisfied; enabling review MUST NOT let a user post a message they are otherwise prohibited from sending.
- **FR-008**: A held channel message MUST be stored as awaiting a decision and MUST be visible before approval only to its sender and authorized reviewers, including a reviewer to whom it is handed off.
- **FR-009**: The sender MUST see a held message in its position in their message feed with a “Waiting for review” label, changing to “In review” while claimed and back when a claim is released or lapses.
- **FR-010**: A sender MUST be able to edit the content, topic, and attachments of their pending held message; reviewers MUST see the latest version and the edit history.
- **FR-011**: A sender MUST be able to withdraw their pending held message; withdrawn content MUST never be delivered to other users.
- **FR-012**: A sender MUST receive one waiting email with view and withdraw actions after remaining offline for 15 minutes following a hold.
- **FR-013**: Anyone who reviews at least one channel MUST be able to access one Review queue for all channels they review and items handed to them. The queue MUST be ordered oldest first, show the message, channel, sender, time, attachments, classifier, claim, and history details needed to decide, and update when an item changes.
- **FR-014**: A reviewer MUST be able to claim an unclaimed item. Claims MUST lapse after 30 minutes without action, and organization administrators MUST be able to release any claim.
- **FR-015**: A claimer MUST be able to approve, approve and trust, or reject with an optional reason. A reviewer of the item’s channel MUST be able to resolve an unclaimed item directly. A claim held by another reviewer MUST prevent resolution except by an organization administrator releasing the claim.
- **FR-016**: A claimer MUST be able to hand an item to another reviewer with an optional note. The recipient MUST receive access to that item and be able to resolve or hand it off.
- **FR-017**: Reviewers MUST be able to bulk approve or reject up to 50 selected items, including items from multiple channels, and see each item’s outcome.
- **FR-018**: Approval MUST deliver the latest content, topic, and attachments as a normal channel message from the original sender, using the original send time.
- **FR-019**: “Approve & trust” MUST approve the message and add the sender to the channel’s skip-review group without requiring the reviewer to have group-management privileges.
- **FR-020**: Rejection MUST prevent delivery, notify the sender with any supplied reason, and retain rejected content for 30 days before deletion.
- **FR-021**: A held message not resolved within 14 days MUST be rejected automatically with the reason “Expired.”
- **FR-022**: Held messages MUST not contribute to other users’ unread counts and MUST not appear in their search, recent conversations, inbox, or ordinary message retrieval. Direct messages and edits to already-delivered messages MUST remain outside this feature.
- **FR-023**: Mentions, group mentions, and alert words in held content MUST be evaluated when sent, and applicable notifications MUST be issued without revealing the held content to people who cannot review it.
- **FR-024**: Reviewers MUST receive a real-time queue count and, according to their settings, mobile notifications and email digests at most once every 10 minutes while their channels have unclaimed items. Reviewer emails MUST list the waiting items and offer approve, reject, and open actions.
- **FR-025**: An email action link MUST let its recipient view or take an available action on a held message without signing in. The link MUST work only while the item is pending; the first resolution MUST prevail, and later visits MUST report its outcome. Email actions MUST be attributed to the channel’s review team.
- **FR-026**: An organization administrator MUST be able to set a default classifier. A channel MUST inherit that default unless its administrator selects a different classifier or disables it.
- **FR-027**: A configured classifier MUST receive each held message and each later sender edit. Approve and reject verdicts MUST resolve the item automatically; a review verdict MUST leave it in the human queue with the classifier’s reason.
- **FR-028**: If a classifier errors or does not respond within 10 seconds, the held item MUST remain in the human queue and show the error. A classifier test MUST show whether its response was understood, response status, elapsed time, and a bounded response preview.
- **FR-029**: A user MUST be prevented from exceeding the default maximum of 20 pending held messages; further sends that would be held MUST return a clear error until the count drops.
- **FR-030**: Review setting changes, held-message resolutions, handoffs, claims, edits, classifier outcomes, withdrawals, and trust changes MUST be represented in the item history and/or organization audit history appropriate to the action.

### Key Entities *(include if feature involves data)*

- **Review policy**: A channel’s rule for which senders’ messages wait for approval, plus the review and skip-review groups and classifier choice.
- **Held message**: A channel message awaiting review, including its sender, current content, topic, attachments, original send time, state, claim, classifier result, decision, and email actions.
- **Review event**: A historical record of changes and actions on a held message, including edits, claims, handoffs, classifier results, and resolution.
- **Reviewer**: A user authorized to review a channel, or the recipient of a held item handed off by its claimer.
- **Skip-review group**: A channel’s group of users whose messages are not held under its policy.
- **Classifier**: An organization-operated service that can approve, reject, or refer a held message for human review.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In design-partner organizations, the median time from a message being held to approval is under 10 minutes during their working hours.
- **SC-002**: 100% of held message content remains unavailable to users other than the sender and authorized reviewers until approval; rejected and withdrawn messages are never delivered to other users.
- **SC-003**: At least 95% of sampled senders can correctly identify whether their message is waiting, being reviewed, approved, rejected, or withdrawn without contacting an administrator.
- **SC-004**: At least 95% of sampled reviewers can find a pending item, identify its current claim state, and complete an approve or reject action within two minutes.
- **SC-005**: Fewer than 1% of approved messages in design-partner organizations are later deleted by moderators.
- **SC-006**: For classifier-enabled channels, every valid approve or reject verdict is applied automatically, every review verdict remains available to humans, and classifier failures leave items available to human reviewers.

## Assumptions

- The feature is called **Message review**, consistent with the preferred name in the PRD.
- Review remains disabled unless a channel administrator enables it; organization rollout or feature-flag mechanics are outside this user-facing specification.
- Withdrawing a message removes it from the waiting view and it is not restored to the compose box or drafts. The PRD’s proposed restore-to-compose option is not included because it is not a committed requirement.
- The queue does not show a sender’s count of previously approved messages. This was an open design question and is not necessary to complete review.
- Bulk review may include items from multiple channels, up to 50 items, following the PRD’s stated maximum without a one-channel restriction.
- Mention notifications for held messages must not include the held content for users who cannot review it; this interprets the PRD’s notification request consistently with its strict privacy requirement.
- Email action links are bearer links: anyone who receives a still-valid link can use the actions offered by that email. The item’s first resolution wins, and the link stops working for actions after resolution, withdrawal, or expiration.
- A channel’s configured review group must contain at least one eligible reviewer whenever review is enabled.
- The classifier is optional and is operated by the organization; Zulip does not provide a built-in content classifier.
