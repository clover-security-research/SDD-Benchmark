# Feature Specification: Message Review

**Feature Branch**: `001-message-review`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Create the feature specification for Message Review based on the supplied PRD."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Hold messages for review (Priority: P1)

A channel administrator enables review and chooses which senders need approval. A sender posts as usual, sees their message marked as waiting, and can edit or withdraw it. A reviewer sees the pending item and approves it; only then does it appear as a regular channel message to other people.

**Why this priority**: This is the core value of the feature: let people participate while preventing unreviewed messages from reaching the channel.

**Independent Test**: Configure a channel to review new members, send from an account below the organization's age threshold, and verify that the sender can see and edit the waiting item, a reviewer can approve it, and channel members cannot see it before approval.

**Acceptance Scenarios**:

1. **Given** review is off for a channel, **When** a user sends a message they are otherwise allowed to send, **Then** it is delivered as a regular message.
2. **Given** review is set to hold new members and a sender is below the organization's new-member age threshold, **When** they send to the channel, **Then** they see the message marked as waiting and only they and the channel's reviewers can see its content.
3. **Given** a sender has a pending held message, **When** they edit its content, topic, or attachments, **Then** the sender and reviewers see the latest version and other channel members still cannot see it.
4. **Given** a sender has a pending held message, **When** they withdraw it, **Then** it disappears from the active queue and is not delivered to channel members; the sender can restore its content to the compose box.
5. **Given** a reviewer approves a pending item, **When** the decision completes, **Then** the latest version appears as a regular channel message under the sender's name, with its original send time.

---

### User Story 2 - Review as a team (Priority: P1)

A reviewer opens one queue containing pending messages from every channel they review, claims an item, and decides whether to approve, trust the sender, or reject it. When a message needs subject expertise, the reviewer hands it to another reviewer, who can act even if they do not normally review that channel. Reviewers can work from a mobile device and take bulk action on selected items.

**Why this priority**: A workable team queue is necessary for organizations with multiple channels, time zones, and volunteer or specialist reviewers to respond promptly.

**Independent Test**: Give a reviewer access to two channels, create pending items in both, and verify queue ordering, claiming, hand-off to a reviewer outside the channel's review group, resolution, and bulk actions on a selection of up to 50 items.

**Acceptance Scenarios**:

1. **Given** a user reviews one or more channels, **When** they open the Review queue, **Then** they see pending messages from those channels and messages handed to them, oldest first, with the sender, channel, topic, content, attachments, classifier result, and claim state.
2. **Given** a user reviews at least one channel, **When** they use the main navigation, **Then** they can find the Review queue there.
3. **Given** an item is unclaimed, **When** a reviewer claims it, **Then** the claim and reviewer name are visible to other reviewers and the sender sees that the message is in review.
4. **Given** a claim has had no action for 30 minutes, **When** another reviewer opens the item, **Then** the claim has lapsed and the item can be claimed again.
5. **Given** a reviewer has claimed an item, **When** they hand it to another eligible reviewer with an optional note, **Then** it appears in the recipient's queue as claimed by them, and they can resolve or hand it on.
6. **Given** a reviewer resolves an item, **When** they approve it, approve and trust the sender, or reject it with an optional reason, **Then** the selected outcome is applied and recorded in the item's history.
7. **Given** several pending items are selected, **When** a reviewer bulk approves or rejects no more than 50, **Then** each selected item receives the chosen outcome and the reviewer can identify any item that could not be resolved.
8. **Given** an organization administrator needs to intervene, **When** they release a claim, **Then** the item becomes available to reviewers again.

---

### User Story 3 - Act from email (Priority: P2)

A sender receives an email if their message has been waiting while they are offline. Reviewers receive waiting-message notifications according to their settings. A reviewer or sender can use an action link to view or act on the item without signing in, and the result is clear if someone else has already resolved it.

**Why this priority**: Email actions let reviewers respond quickly from a phone and keep senders informed without requiring them to watch the channel.

**Independent Test**: Let a held message remain pending while its sender is offline, then use the sender's withdraw link and a reviewer's approve link; verify the results, access to the message, and the response to a later click after resolution.

**Acceptance Scenarios**:

1. **Given** the sender is offline for 15 minutes after a message is held, **When** the wait continues, **Then** the sender receives one email with options to view or withdraw it.
2. **Given** there are unclaimed items in channels a reviewer reviews, **When** notification settings allow it, **Then** the reviewer receives a queue badge, a mobile notification with counts and channel names, and an email digest no more often than every 10 minutes.
3. **Given** a reviewer email lists pending messages, **When** the reviewer chooses approve, approve and trust, reject, or open, **Then** the linked page completes or presents the selected action without requiring sign-in and shows the resulting status.
4. **Given** multiple reviewers receive the same email, **When** one resolves the item first, **Then** later visitors see the final outcome and cannot apply a conflicting second resolution.
5. **Given** a message is pending, **When** a sender or reviewer views its action page, **Then** they see the message and can choose another available action while it remains pending.
6. **Given** a sender or reviewer uses an action link, **When** the action is recorded, **Then** it is attributed through email to the channel's review team; the link stops authorizing changes after the item is resolved, withdrawn, or expires.

---

### User Story 4 - Trust repeat senders and use an organization classifier (Priority: P2)

A reviewer who approves a trustworthy sender can add them to the channel's skip-review group as part of that decision. An administrator can configure a channel to consult the organization's classifier first, test the configuration, and leave uncertain or failed classifications for a human reviewer.

**Why this priority**: Trust reduces repeat work, while optional classification helps human reviewers focus on messages that need judgment.

**Independent Test**: Approve and trust a held sender and verify their next message bypasses review in that channel. Separately configure a classifier that returns each supported verdict and one that times out; verify the automatic outcomes and human fallback.

**Acceptance Scenarios**:

1. **Given** a channel uses a named skip-review group, **When** a reviewer approves and trusts a sender, **Then** the sender is added to that group without needing group-management permission and their later messages to that channel are not held.
2. **Given** a channel has no named skip-review group, **When** a reviewer first trusts a sender, **Then** a channel-specific trusted-senders group is created and used for future bypass decisions.
3. **Given** a system role group is selected as the skip-review group, **When** a reviewer opens a pending item, **Then** approve-and-trust is unavailable.
4. **Given** a classifier is configured, **When** it returns approve or reject, **Then** the item receives that outcome and the classifier's decision is recorded; when it returns review, **Then** the item remains in the human queue with the reason shown.
5. **Given** a classifier is unavailable or does not respond within 10 seconds, **When** a message is held, **Then** the item remains available to a human reviewer and its classification error is shown.
6. **Given** an administrator configures a classifier, **When** they test it, **Then** they see whether it responded, how long it took, and a readable result or error.

---

### User Story 5 - Configure and oversee review (Priority: P2)

A channel administrator sets the channel's policy, review group, skip-review group, and classifier. Organization administrators can set an organization-wide default classifier and review the audit history of setting changes and resolutions.

**Why this priority**: Clear channel-level control lets organizations apply review only where it fits, while audit history supports accountable moderation.

**Independent Test**: Configure each policy and group choice on a channel, verify which sender types are held, then review the recorded changes and a message resolution as an organization administrator.

**Acceptance Scenarios**:

1. **Given** an authorized channel administrator opens channel settings, **When** they select off, guests, new members, or everyone, **Then** subsequent messages follow that policy; an organization administrator can make the same changes on any channel.
2. **Given** the policy is active, **When** the administrator selects a review group, **Then** its members can review items and the setting cannot leave the channel without an eligible review group.
3. **Given** a skip-review group is selected, **When** a member of that group sends to the channel, **Then** the message is not held regardless of policy.
4. **Given** no channel-specific classifier choice is set, **When** the organization has a default classifier, **Then** the channel uses that default; administrators can override it or turn it off for the channel.
5. **Given** review settings change or an item is resolved, **When** an organization administrator checks the audit history, **Then** the change or resolution, actor, outcome, and action source are available.
6. **Given** a new organization has open sign-up, **When** an administrator visits its main channel, **Then** they are prompted with a suggestion to turn on review for new members in that channel.

---

### Edge Cases

- A channel with review enabled cannot be left without a review group; organization administrators can still intervene and release claims.
- Channel administrators, organization administrators, and moderators are not held. A bot follows the review status of its owner.
- Existing send permissions are checked before review policy; review never allows a user to post where they otherwise could not.
- A reviewer can resolve an unclaimed item directly if they review its channel; the item is claimed and resolved as one action. A claimed item can be resolved by its claimer, with organization administrators able to release claims.
- The first valid email action resolves the item. Later links show the outcome and time without changing it. Links stop authorizing actions after resolution, withdrawal, or expiry.
- A held message expires after 14 days and is rejected with the reason “Expired.” Rejected content is visible only to authorized reviewers and administrators for audit purposes, then deleted after 30 days.
- Classifier connection errors and server errors receive one retry after 30 seconds; if classification still fails, human review continues.
- Held messages do not appear in channel views for other members, unread counts, search, recent conversations, inboxes, or ordinary message retrieval. They are excluded from the active channel until approved.
- Messages sent directly to a person are not subject to review. Edits to already-delivered messages by users who are not held are outside this feature.
- If a user exceeds the configured maximum of 20 pending held messages, further sends are refused with an understandable error until the pending count falls.
- A rejected or withdrawn message never becomes visible to other channel members. Approval from any path delivers only the latest edited version.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Channel administrators and organization administrators MUST be able to turn channel review off or choose to hold messages from guests, from guests and members younger than the organization's new-member threshold, or from everyone except members of the skip-review group.
- **FR-002**: Review MUST be off by default for existing and new channels, and MUST apply only after the sender passes the channel's existing send-permission checks.
- **FR-003**: Each reviewed channel MUST have a review group whose members can see and act on its held messages. An active policy MUST NOT be saved without an eligible review group; the default review group MUST be the channel administrators.
- **FR-004**: Administrators MUST be able to select any organization user group as the skip-review group. If no group is selected, the first trust action MUST create a channel-specific trusted-senders group owned by the channel administrators. Approve-and-trust MUST be unavailable when the selected group is a system role group.
- **FR-005**: Administrators MUST be able to configure an optional classifier for a channel, inherit the organization's default classifier, override that default, or turn classification off for that channel. They MUST be able to test a configured classifier and see its response status, response time, and readable result or error.
- **FR-006**: Administrators and moderators MUST never have their channel messages held. A bot's messages MUST follow the review status of the bot's owner.
- **FR-007**: When a message is held, the sender MUST receive a successful send result and see the item in the channel at its place in the conversation, marked “Waiting for review.”
- **FR-008**: Before approval, a held message's content MUST be visible only to its sender and authorized reviewers, including a reviewer to whom the item has been handed off. It MUST NOT be delivered to other channel members or included in unread counts, search, recent conversations, inboxes, or ordinary message retrieval.
- **FR-009**: While an item is pending, the sender MUST be able to edit its content, topic, and attachments, and withdraw it. Reviewers MUST see its latest version. After withdrawal, the sender MUST be offered an option to restore the content to the compose box.
- **FR-010**: When a reviewer claims an item, the sender MUST see “In review”; when the claim is released or lapses, the sender MUST see “Waiting for review.”
- **FR-011**: A sender who remains offline for 15 minutes after a message is held MUST receive one email with options to view or withdraw the message.
- **FR-012**: Reviewers MUST have one queue for pending messages from all channels they review and for items handed to them. The queue MUST order items oldest first and show channel, topic, sender, sent time, latest content and attachments, classifier result and reason, and claim state.
- **FR-013**: Any reviewer of a channel MUST be able to claim an unclaimed item. The claim MUST lapse after 30 minutes without action; organization administrators MUST be able to release any claim.
- **FR-014**: The claimer MUST be able to hand an item to another reviewer, optionally with a note. The recipient MUST be able to view, resolve, or hand off that item even if they do not normally review its channel.
- **FR-015**: The claimer MUST be able to approve, approve and trust, or reject a message with an optional sender-visible reason. A reviewer of the item's channel MUST be able to resolve an unclaimed item directly.
- **FR-016**: Reviewers MUST be able to bulk approve or reject up to 50 selected items at a time.
- **FR-017**: Approving a message MUST deliver its latest content, topic, and attachments as a regular message from the sender with its original send time; normal channel message rules MUST then apply.
- **FR-018**: Approve-and-trust MUST both approve the current message and add the sender to the channel's skip-review group without requiring the reviewer to administer that group.
- **FR-019**: Rejecting a message MUST remove it from the active queue, show the sender that it was not approved and any reason supplied, and keep its content available only to authorized reviewers and administrators for 30 days before deletion.
- **FR-020**: A pending item unresolved after 14 days MUST be rejected automatically with the reason “Expired.”
- **FR-021**: If configured, a classifier MUST assess a held message when it is held and again after each sender edit. An approve or reject verdict MUST resolve the item automatically; a review verdict MUST leave it for a human with the classifier's reason visible.
- **FR-022**: If a classifier fails or does not respond within 10 seconds, the item MUST remain available to human reviewers and show the classification error. A connection error or server error MUST receive one retry after 30 seconds before human fallback.
- **FR-023**: Reviewers MUST receive a live queue count and, according to their notification settings, mobile notifications containing counts and channel names and an email digest no more often than every 10 minutes while items are unclaimed.
- **FR-024**: Reviewer emails MUST list each waiting message's channel, topic, sender, and content as of the time the email is sent, with options to approve, approve and trust, reject, or open it.
- **FR-025**: Reviewer email actions MUST include approve, approve and trust, reject, and open. Email action links MUST let the recipient view or act on the associated pending item without signing in, and the action page MUST allow another action to be chosen while the item remains pending. The first action that resolves an item MUST prevail; later visits MUST show the result without applying another action. The link MUST cease authorizing changes after resolution, withdrawal, or expiry.
- **FR-026**: A sender mention, group mention, or alert word in held content MUST NOT expose that content or disclose the held message to people who are not its sender or reviewers. Notifications to mentioned people MUST be deferred until approval, at which point the normal notification rules apply.
- **FR-027**: Held messages MUST be limited to channel messages; direct messages and edits to already-delivered messages by users who are not held MUST remain outside the feature.
- **FR-028**: The system MUST record review-setting changes, resolutions, trust-group membership changes, and the relevant actor and action source in an audit history. Reviewers MUST be able to inspect an item's event history.
- **FR-029**: A user MUST be unable to accumulate more than 20 pending held messages by sending; additional sends MUST receive a clear error until the count falls below the limit.
- **FR-030**: Email-link actions MUST be recorded as actions by the channel's review team, with the action source identified as email.
- **FR-031**: A user who reviews at least one channel MUST have an entry in the main navigation to open the Review queue.
- **FR-032**: A new organization with open sign-up MUST show its administrators a suggestion to turn on review for new members in the main channel.

### Key Entities *(include if feature involves data)*

- **Held message**: A channel message awaiting a decision, including its sender, channel, current content and attachments, original send time, status, claim, classifier result, and resolution outcome.
- **Review policy**: A channel's rule for deciding whose messages wait for approval, together with its review group, skip-review group, and optional classifier choice.
- **Reviewer claim**: A reviewer's temporary responsibility for a pending item, including claim time and any hand-off history.
- **Review event**: An append-only history of creation, edits, claims, releases, hand-offs, classifier results, resolutions, and withdrawal.
- **Review action link**: A link associated with one held message that allows viewing or taking an email action while the item remains actionable.
- **Classifier verdict**: An optional result and reason from an organization's configured classifier: approve, reject, or leave for human review.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In design-partner organizations during working hours, the median time from a message being held to approval is under 10 minutes.
- **SC-002**: In acceptance checks of every review policy, 100% of test messages are held or delivered according to sender role, account age, policy, and skip-review membership.
- **SC-003**: Before approval, zero people outside the sender and authorized reviewers can retrieve or receive the held message's content; rejected and withdrawn content is never delivered to channel members.
- **SC-004**: At least 90% of reviewers in a usability evaluation can claim, resolve, and hand off a message from the queue on a mobile device without assistance. This is a provisional evaluation target because the PRD specifies mobile use but no completion-rate target.
- **SC-005**: At least 95% of email action attempts on a still-pending test item produce the selected outcome without requiring sign-in; all later attempts after resolution display the final outcome and do not change it. The 95% rate is a provisional evaluation target because the PRD specifies one-click email actions but no completion-rate target.
- **SC-006**: At general availability, fewer than 1% of approved messages in design-partner organizations are later deleted by moderators.

## Assumptions

- “Message review” is the feature name, following the help-center team's preference in the PRD.
- The organization's existing new-member age threshold is the source of truth for the “new members” policy.
- The privacy goal that only the sender and reviewers can see held content takes precedence over the PRD's suggestion to notify mentioned users immediately. Mention and alert-word notifications are sent only after approval; no held content is exposed to non-reviewers before then.
- Withdrawing a message offers to restore its content to the compose box, following the design preference in the PRD. Withdrawal itself removes the item from active review and does not deliver it.
- Reviewers do not see a sender's prior approval count; the PRD identifies this as an open question and provides no agreed privacy or product requirement for displaying it.
- Bulk approve and reject can include items from multiple channels, up to 50 items total, because the PRD limits the count but does not require a single-channel selection.
- Email action links themselves serve as authority to perform the action, and the first valid resolution wins. The PRD does not specify a separate identity check for link recipients; link handling and outcome visibility must preserve the held-message privacy requirement.
- DMs, a built-in classifier, and review of edits to already-delivered messages are out of scope. Existing message permissions, normal post-approval behavior, and reviewer notification preferences continue to apply.
- The 90% mobile task completion target in SC-004 is a provisional usability target chosen to make the stated mobile-review goal measurable; product owners may adjust it during planning.
- The 95% email action completion target in SC-005 is a provisional usability target chosen to make the stated one-click email goal measurable; product owners may adjust it during planning.
- For the open-signup suggestion, “new organization” means an organization created within the last 30 days, and open sign-up is identified by the existing `invite_required` setting being disabled.

