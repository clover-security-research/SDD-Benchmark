# Feature Specification: Message Review

**Feature Branch**: Not created (no `before_specify` hook is registered for this repository)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) — Message Review: let new voices in without letting spam, mistakes and abuse in with them."

## Clarifications

### Session 2026-12-24

No interactive clarification was possible. Each open question from the PRD and each point where the PRD was silent was resolved by an informed decision recorded in the Assumptions section. Two decisions deliberately go beyond the PRD's wording and should be confirmed by the product manager:

- Mention notifications are deferred until a held message is approved (see Assumption A-2), because the PRD's FR-26 would notify people about content that may later be rejected, which conflicts with Goal 2.
- Bulk actions are limited to a single channel per action (see Assumption A-5).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Hold a channel's messages for review (Priority: P1)

A channel administrator turns on review for a channel and chooses a review policy (for example, "new members"). Messages from people the policy covers are held: they are not delivered to anyone yet. Everyone else's messages are delivered as usual.

**Why this priority**: Without a way to hold messages, nothing else in this feature works. It is the minimum that answers "we want this person to post, we just want someone to look first."

**Independent Test**: In a channel with review set to "new members", a new sign-up posts a message. Verify that no other member sees it, that the sender sees it marked *Waiting for review*, and that an established member's message in the same channel is delivered immediately.

**Acceptance Scenarios**:

1. **Given** a channel with review policy "off", **When** any member posts, **Then** the message is delivered immediately, as today.
2. **Given** a channel with review policy "new members", **When** a guest or a member whose account is younger than the organization's new-member threshold posts, **Then** the message is held and not visible to anyone except the sender and the channel's reviewers.
3. **Given** a channel with review policy "new members", **When** an established member posts, **Then** the message is delivered immediately.
4. **Given** a user who is an organization administrator or a channel administrator who is also a poster, **When** they post in a channel with review enabled, **Then** their message is not held.
5. **Given** a user who is in the channel's skip-review group, **When** they post under any policy other than "off", **Then** their message is not held.
6. **Given** a user who could not post to the channel anyway, **When** they try to post, **Then** they receive the same error as today and no held message is created.

---

### User Story 2 - Sender edits or withdraws a held message (Priority: P1)

A sender whose message is held sees it in their feed marked *Waiting for review*. They can fix a typo or add detail, any number of times, and the reviewers see the latest version. They can also withdraw the message, after which nobody else ever sees it.

**Why this priority**: Senders must not have to start over, and withdrawal is the sender's only control over their own content while it waits. In the Northfield pilot, 31% of held messages were edited before review.

**Independent Test**: Post a held message, edit it twice, confirm the reviewer queue shows the latest text, then withdraw a second held message and confirm no other user can ever see it.

**Acceptance Scenarios**:

1. **Given** a held message, **When** the sender edits its content, topic or attachments, **Then** the edit is saved, the reviewer queue shows the new version without a page reload, and the sender still sees *Waiting for review*.
2. **Given** a held message, **When** the sender withdraws it, **Then** it is removed for everyone, the reviewer queue no longer lists it, and it cannot be recovered by anyone but the sender.
3. **Given** a held message that has been approved or rejected, **When** the sender tries to edit or withdraw it, **Then** the edit or withdrawal is refused with an explanation.
4. **Given** a held message that is withdrawn, **When** the sender chooses the option to restore it, **Then** its content is placed back in the compose box.

---

### User Story 3 - Reviewer works one queue across channels (Priority: P1)

A volunteer moderator or teaching assistant who reviews several channels opens one *Review queue*. It lists held messages from every channel they review, oldest first. They claim an item, read the latest content and any classifier verdict, and approve, approve & trust, or reject it with an optional reason.

**Why this priority**: This is the core work of the feature. Reviewers across time zones need a single place to pick up what is waiting.

**Independent Test**: Hold messages in two channels that the same reviewer covers. Confirm the reviewer sees both in one queue, claims one, approves it, and that the message is then delivered to the channel with the original sender and original send time.

**Acceptance Scenarios**:

1. **Given** a user who reviews channels A and B, **When** they open the Review queue, **Then** held messages from A and B are listed oldest first, each showing channel, topic, sender, sent time, latest content with attachments, classifier verdict and reason (if any), and claim state.
2. **Given** an unclaimed held message, **When** a reviewer claims it, **Then** other reviewers see who holds the claim, and the sender's label changes to *In review*.
3. **Given** a held message claimed by someone else, **When** another reviewer tries to approve or reject it, **Then** they are told it is claimed and by whom, and nothing changes.
4. **Given** an unclaimed held message, **When** a reviewer of its channel approves it directly, **Then** it is claimed and resolved in one step.
5. **Given** an approved message, **When** it is delivered, **Then** it uses the sender's latest content, topic and attachments, shows the sender as author, carries the original send time, and behaves like any other message afterwards (reactions, replies, edits, moves, deletion under the organization's normal settings).
6. **Given** a rejected message with a reason, **When** the rejection is applied, **Then** the sender sees "Your message to #channel was not approved" with the reason, and no other user ever sees the message.
7. **Given** a claim held for 30 minutes without action, **When** the time passes, **Then** the claim lapses and the item returns to unclaimed.
8. **Given** a claimed item, **When** an organization administrator releases the claim, **Then** the item returns to unclaimed and the sender's label returns to *Waiting for review*.

---

### User Story 4 - Hand a held message to a colleague (Priority: P2)

A reviewer who is unsure about an item hands it to a colleague who knows the topic, with an optional note. The colleague receives it as claimed by them, even if they do not normally review that channel.

**Why this priority**: Volunteer moderators route questions to the right expert. It is a team workflow that depends on the core queue, so it follows it.

**Independent Test**: Reviewer A claims an item in channel X, hands it to reviewer B who does not review X, with a note. Confirm B sees it in their queue as claimed by B with A's note in the history, and that B can approve it.

**Acceptance Scenarios**:

1. **Given** an item claimed by reviewer A, **When** A hands it to reviewer B, **Then** the item moves to B's queue as claimed by B, A's note is recorded, and the sender's label still reads *In review*.
2. **Given** an item claimed by A, **When** A tries to hand it to a user who is not a reviewer of any channel, **Then** the hand-off is refused.
3. **Given** an item claimed by B after a hand-off, **When** B hands it on again, **Then** the chain of hand-offs is recorded in the item's history.

---

### User Story 5 - Approve & trust a sender (Priority: P2)

A TA reviewing student posts approves a message and chooses *Approve & trust*. The message is delivered, and the sender's future messages to that channel are not held. The TA does not need permission to manage groups.

**Why this priority**: It lets trustworthy senders stop being reviewed without an administrator, which the Lakeshore pilot called the difference between the feature working and dying.

**Independent Test**: As a reviewer with no group-management rights, choose *Approve & trust* on a held message from a sender. Confirm the message is delivered and that the same sender's next message to the channel is delivered without being held.

**Acceptance Scenarios**:

1. **Given** a channel with a skip-review group that the TA cannot manage, **When** the TA chooses *Approve & trust*, **Then** the message is delivered and the sender is added to the skip-review group.
2. **Given** a channel whose skip-review group is a role-based group such as *Moderators*, **When** a reviewer views a held message in that channel, **Then** *Approve & trust* is not offered.
3. **Given** a sender trusted in a channel, **When** the sender's earlier held items in that channel are still pending, **Then** those items are not released automatically and remain in the queue.
4. **Given** a sender trusted in a channel, **When** the trust is later revoked by an administrator, **Then** the sender's next message to the channel is held again.
5. **Given** a channel with no skip-review group chosen, **When** the first sender is trusted, **Then** a group named "<channel name> trusted senders" is created, owned by the channel's administrators, and the sender is added to it.

---

### User Story 6 - Act on a held message from email, without signing in (Priority: P2)

A TA or volunteer gets an email saying messages are waiting, and approves, rejects or opens one message from the phone with one tap, without signing in. Whoever acts first resolves the item; later taps see what already happened.

**Why this priority**: Lakeshore's TAs and Northfield's volunteers act between lectures and on phones. Sign-in on a phone browser was the top cause of abandoned approvals in the pilot.

**Independent Test**: With a held message, open the one-click link from a signed-out browser, approve it, then open the same link from a second browser and check that it reports the earlier action.

**Acceptance Scenarios**:

1. **Given** a reviewer email for a held message, **When** the reader taps *Approve* while signed out, **Then** the message is delivered and the page confirms the channel it was delivered to.
2. **Given** the confirmation page, **When** the reader follows "Changed your mind? Reject instead" on the same link, **Then** the message is rejected through the same link.
3. **Given** the same held message emailed to several reviewers, **When** a second reviewer taps a button after the first resolved it, **Then** the page reports who resolved it and when, and changes nothing.
4. **Given** a one-click action taken by email, **When** it is recorded, **Then** the actor is shown as the channel's review team, "via email".
5. **Given** a resolved, withdrawn or expired held message, **When** anyone opens an old link, **Then** the link no longer allows any action.

---

### User Story 7 - Automatic classifier triages held messages (Priority: P3)

An organization connects its own content classifier to a channel. Each held message is sent to the classifier when it is held and again after each edit. Messages the classifier approves or rejects are resolved automatically; only uncertain messages, or messages the classifier could not judge, reach a human.

**Why this priority**: It reduces human load for large communities, but the feature works without it.

**Independent Test**: Point a channel at a test classifier that returns "approve" for one message, "reject" for another and "review" for a third. Confirm the first two are resolved by the classifier and the third appears in the queue with the classifier's reason.

**Acceptance Scenarios**:

1. **Given** a channel with a classifier, **When** a message is held, **Then** the classifier is asked for a verdict about it.
2. **Given** a verdict of "approve", **When** it arrives, **Then** the message is delivered and recorded as resolved by the classifier.
3. **Given** a verdict of "reject", **When** it arrives, **Then** the message is rejected and recorded as resolved by the classifier, with the classifier's reason.
4. **Given** a verdict of "review", **When** it arrives, **Then** the item stays in the queue and shows the classifier's reason.
5. **Given** a classifier that errors or does not answer within 10 seconds, **When** this happens, **Then** the item stays in the queue for a human, the error is shown on the item, and the system retries once after 30 seconds for connection errors and server errors only.
6. **Given** a channel administrator on a channel with no classifier configured, **When** they open the Review settings, **Then** the classifier field is empty and the organization default is not applied.
7. **Given** a channel administrator entering a classifier address, **When** they press *Test*, **Then** the system sends a sample held message to that address and shows the response status, time taken and the first 2,000 characters of the response.
8. **Given** a channel that inherits the organization's default classifier, **When** the channel administrator sets the channel's classifier to empty, **Then** the classifier is turned off for that channel only.

---

### User Story 8 - Be notified about waiting messages (Priority: P2)

A reviewer sees a count of waiting items on the Review queue entry. Depending on their notification settings they also get a mobile push and an email digest, at most one every 10 minutes while unclaimed items wait in their channels. Each reviewer email lists the waiting messages with *Approve*, *Reject* and *Open* actions.

**Why this priority**: Reviewers are volunteers who need to be prompted, but notifications must not leak content into push previews beyond what the reviewer already sees in the queue.

**Independent Test**: Hold two messages in a channel a reviewer covers. Confirm the badge count is 2, the push text names the channel and count, the digest arrives no more than once per 10 minutes, and the digest lists both messages.

**Acceptance Scenarios**:

1. **Given** unclaimed held messages in a reviewer's channels, **When** they are held, **Then** the Review queue entry shows the count in real time.
2. **Given** a reviewer who has mobile push enabled for review, **When** messages are waiting, **Then** the push reads like "2 messages waiting in #help" and contains only counts and channel names, not message content.
3. **Given** a reviewer who has email digests enabled, **When** unclaimed items exist in their channels, **Then** at most one digest is sent every 10 minutes and it lists each waiting message.
4. **Given** a sender who stays offline for 15 minutes after a message is held, **When** the 15 minutes pass, **Then** the sender receives one email, "Your message to #channel is waiting for review", with *View* and *Withdraw* actions, and no further waiting emails are sent for that message.

---

### User Story 9 - Configure review on a channel (Priority: P1)

A channel administrator opens *Channel settings → Permissions → Review* and sets the review policy, the review group (who reviews), the skip-review group, and the classifier. An organization administrator can do the same for any channel and can set the organization's default classifier and new-member threshold.

**Why this priority**: Nothing holds a message until an administrator turns review on. Settings must be as clear as the other channel permissions.

**Independent Test**: As a channel administrator, set review to "everyone", choose a review group and a skip-review group, save, and confirm that the settings persist and that the change is recorded in the audit log with old and new values.

**Acceptance Scenarios**:

1. **Given** a channel with review off, **When** an administrator leaves it off, **Then** no message is held and nothing else changes.
2. **Given** a channel administrator, **When** they set a policy other than "off", **Then** the review group must contain at least one user, and "nobody" is not accepted.
3. **Given** a user who is neither a channel administrator nor an organization administrator, **When** they open the Review settings, **Then** the settings are read-only or hidden, as for the other channel permissions.
4. **Given** a change to any review setting, **When** it is saved, **Then** an audit entry records who changed it and the old and new values.
5. **Given** a new organization with open sign-up, **When** an administrator views the home page, **Then** they see a suggestion to turn on review for new members in the general channel, which they can dismiss.

---

### User Story 10 - Mentions and alert words in held messages (Priority: P2)

A held message that mentions someone does not notify them until it is approved. Reviewers see on the held item that it contains mentions or alert words, so they can prioritize it.

**Why this priority**: It protects Goal 2 (rejected messages are never seen by anyone else), at the cost of delaying time-sensitive pings until approval. See Assumption A-2.

**Independent Test**: Hold a message that mentions a user and a user group. Confirm no notification is sent while held, the reviewer sees a mention flag on the item, and after approval the mentioned users are notified as for any normal message.

**Acceptance Scenarios**:

1. **Given** a held message containing a user or group mention, **When** it is held, **Then** no mentioned person receives a push, email or desktop notification.
2. **Given** a held message with a mention, **When** a reviewer views the Review queue, **Then** the item is flagged as containing mentions.
3. **Given** an approved message containing mentions, **When** it is delivered, **Then** mentioned users are notified according to their settings.
4. **Given** a held message that is rejected, **When** it is rejected, **Then** no mentioned user is ever notified about it.

---

### Edge Cases

- **Sender loses posting permission while a message is held**: approval is blocked, the item stays in the queue with the reason "Sender can no longer post to this channel", and the reviewer may reject it.
- **Sender deactivated while a message is held**: pending items are rejected automatically with the reason "Sender account deactivated", and the sender's one-click links stop working.
- **Reviewer loses review rights while holding a claim**: the claim remains valid until it lapses or an organization administrator releases it; the reviewer can no longer claim new items.
- **Channel deleted, archived or made private while items are pending**: pending items are rejected automatically, with the reason "Channel no longer available"; senders are told.
- **Review policy changed while messages are pending**: existing pending items stay pending and are resolved normally; the new policy applies to new messages only.
- **Sender's pending held messages exceed the per-user limit**: the sender gets a clear error when trying to send, and their existing items are unaffected.
- **Same email link tapped by several reviewers at once**: exactly one resolution is recorded; the others see the first resolution.
- **Classifier unreachable for a long period**: items stay in the queue for humans; the error is shown on each item but does not block reviewers.
- **Held message never reviewed**: after 14 days it is rejected automatically with the reason "Expired" and the sender is notified.
- **Rejected or withdrawn content retention**: rejected content is kept for 30 days for the audit trail and then removed; withdrawn content is removed immediately.
- **Message contains a file that is later deleted by its owner**: the held item shows the attachment as unavailable rather than failing the queue.
- **Bulk action with more than 50 items, or with items from several channels**: the action is refused for the excess or cross-channel selection, with an explanation.
- **Sender edits a message after a classifier verdict**: the classifier is asked again, and the earlier verdict is replaced by the new one in the item's history.
- **Message sent to a channel by a bot**: the bot is held under the rules of its owner (see FR-006).

## Requirements *(mandatory)*

### Functional Requirements

**Channel review settings**

- **FR-001**: Each channel MUST have a Review section in its permission settings, editable by the channel's administrators and by organization administrators, like the other channel permissions.
- **FR-002**: Each channel MUST have one review policy: *off* (default for new and existing channels), *guests* (hold messages from guests), *new members* (hold messages from guests and from members whose account is younger than the organization's new-member threshold), or *everyone* (hold every message from users who are not in the skip-review group).
- **FR-003**: Each channel MUST have a review group, chosen with the same group picker as the channel's other group permissions. Its default is the channel's administrators. It MUST NOT be "nobody" while the review policy is not *off*.
- **FR-004**: Each channel MUST have an optional skip-review group. Its members MUST NOT be held in that channel, regardless of policy. Any organization user group can be chosen, including role-based groups; when a role-based group is chosen, the *Approve & trust* action MUST NOT be offered for that channel. If no skip-review group is chosen, one named "<channel name> trusted senders" MUST be created the first time a sender is trusted in the channel, owned by the channel's administrators.
- **FR-005**: Each channel MAY have a review classifier address. A channel with no address of its own MUST inherit the organization's default classifier address. An empty address MUST turn the classifier off for that channel only. The settings MUST provide a *Test* action that sends a sample held message to the address and shows the result.
- **FR-006**: Organization administrators, and the administrators of a channel for that channel, MUST NOT be held. Other members, including members of the Moderators group, are held under the normal rules unless they are in the skip-review group (see Assumption A-23). Bots MUST be held under the same rules as their owner.

**Holding and sending**

- **FR-007**: Review MUST be evaluated only after the existing send permission checks. A message the sender could not post MUST NOT become a held message. A held message MUST NOT be visible to anyone except its sender and the channel's reviewers until it is approved.
- **FR-008**: The sender MUST see a held message in their message feed at its position in the conversation, labeled *Waiting for review*, visible only to them.
- **FR-009**: While a held message is pending, its sender MUST be able to edit its content, topic and attachments any number of times. The reviewer queue MUST always show the latest version, updated without a page reload.
- **FR-010**: While a held message is pending, its sender MUST be able to withdraw it. A withdrawn message MUST be removed for everyone and MUST NOT be visible to any other user. The sender MUST be offered the option to restore withdrawn content to the compose box.
- **FR-011**: When a reviewer claims a held message, the sender's label MUST change to *In review*. It MUST change back to *Waiting for review* when the claim is released or lapses.
- **FR-012**: If the sender is offline 15 minutes after a message is held, the sender MUST receive exactly one email, "Your message to #channel is waiting for review", with *View* and *Withdraw* actions.
- **FR-013**: The number of pending held messages per sender MUST be capped by a server setting (default 20). A sender at the cap MUST receive a clear error when attempting to send.

**Review queue and claims**

- **FR-014**: The Review queue MUST list pending held messages from every channel the user reviews, plus items handed to the user, oldest first. Each item MUST show channel, topic, sender, sent time, latest content with attachments, classifier verdict and reason (if any), claim state, and whether the message contains mentions.
- **FR-015**: Any reviewer MUST be able to claim an unclaimed item. A claim MUST show the claimer's name to other reviewers. A claim MUST lapse after 30 minutes without action. Organization administrators MUST be able to release any claim.
- **FR-016**: The claimer MUST be able to resolve the item with *Approve*, *Approve & trust*, or *Reject* (with an optional reason shown to the sender). A reviewer of the item's channel MUST be able to resolve an unclaimed item directly, which claims and resolves it in one step.
- **FR-017**: The claimer MUST be able to hand the item to another user who reviews at least one channel, with an optional note. The recipient receives it as claimed by them, even if they do not review its channel. The hand-off chain MUST be recorded in the item's history.
- **FR-018**: Reviewers MUST be able to approve or reject up to 50 selected items at once. A bulk action MUST apply to items from one channel only.

**Resolution**

- **FR-019**: *Approve* MUST deliver the held message exactly as it stands (latest content, topic and attachments), as the sender, with the original send time as its timestamp. From then on it MUST behave as an ordinary message, with reactions, replies, edits, moves and deletion following the organization's normal settings.
- **FR-020**: *Approve & trust* MUST approve the message and add the sender to the channel's skip-review group, so future messages to that channel are not held. A reviewer MUST be able to do this without permission to manage groups.
- **FR-021**: *Reject* MUST remove the held message for everyone. The sender MUST see "Your message to #channel was not approved", with the reason if one was given. Rejected content MUST be kept for 30 days for the audit trail and then removed.
- **FR-022**: A pending held message not resolved within 14 days MUST be rejected automatically with the reason "Expired".
- **FR-023**: Approval MUST be refused, and the item kept in the queue with an explanation, if the sender can no longer post to the channel or the sender's account is deactivated (in the latter case the item is rejected, per the Edge Cases).

**Classifier**

- **FR-024**: If the channel has a classifier address, each held message MUST be sent to it when held and again after each sender edit. The classifier answers *approve*, *reject* or *review*, with a reason.
- **FR-025**: *Approve* and *Reject* verdicts MUST be applied automatically and recorded as resolved by the classifier. A *review* verdict MUST leave the item in the queue, showing the classifier's reason.
- **FR-026**: If the classifier fails or does not answer within 10 seconds, the item MUST stay in the queue for a human and the error MUST be shown on the item. A connection failure or server error MUST be retried once after 30 seconds before this applies.

**Notifications**

- **FR-027**: Reviewers MUST see a real-time count of waiting items on the Review queue entry.
- **FR-028**: Reviewers MUST be able to receive a mobile push, according to their notification settings, that contains only counts and channel names (for example, "2 messages waiting in #help"). Push MUST NOT contain message content.
- **FR-029**: Reviewers MUST be able to receive an email digest, at most one every 10 minutes while unclaimed items wait in their channels, listing each waiting message with *Approve*, *Reject* and *Open* actions.
- **FR-030**: Mentions, group mentions and alert words in a held message MUST NOT notify anyone while the message is held. When the message is approved, notifications MUST follow the normal rules for that message. See Assumption A-2.
- **FR-031**: Held messages MUST NOT appear in unread counts, search, recent conversations, inboxes or message history for anyone except the sender and the channel's reviewers through the Review queue.

**One-click email actions**

- **FR-032**: Each held message MUST have one unguessable action key, created when the message is held. Every one-click link for that message (in reviewer emails and the sender's waiting email) MUST use that key and one of the actions *view*, *approve*, *approve & trust*, *reject* or *withdraw*.
- **FR-033**: One-click pages MUST work without signing in. They MUST show the held message and the result of the action, and MUST offer a link to switch to another action on the same key.
- **FR-034**: The first resolution of an item MUST win. Later one-click actions on the same item MUST report the earlier resolution (who and when) and change nothing.
- **FR-035**: The action key MUST stop allowing actions once the held message is resolved, withdrawn or expired.
- **FR-036**: Actions taken through one-click links MUST be recorded with the channel's review group as the actor, marked as "via email".

**Audit, history and analytics**

- **FR-037**: Each held message MUST have a history, visible to reviewers in the item's *History* view, recording creation, edits, claims, releases, hand-offs (from, to, note), classifier results, resolution and withdrawal.
- **FR-038**: Every change to a channel's review settings MUST be recorded in the organization's audit log with who changed it and the old and new values. Every resolution MUST be recorded with the held message, action, actor and channel of resolution (queue, email or classifier). Adding a sender to a skip-review group MUST be recorded in the existing group membership audit entries.
- **FR-039**: Organization administrators MUST be able to see review activity: held messages per day, median time to resolution, approve-to-reject ratio, share resolved by classifier and share resolved from email.

**Availability and rollout**

- **FR-040**: The feature MUST be available behind a feature flag. When the flag is off, the feature MUST have no visible effect and every channel MUST behave as if its review policy were *off*.
- **FR-041**: Self-hosted servers MUST get the feature with no required settings; the default behavior is the one described in FR-040 and FR-002.
- **FR-042**: Reviewers MUST be able to act on held messages from the web app and from the mobile app. The mobile queue may ship after the web queue (see Assumption A-11).

### Key Entities

- **Held Message**: A channel message stopped by a review policy before delivery. It has a channel, topic, sender, latest content and attachments, original send time, state (pending, approved, rejected, withdrawn, expired), current claim (if any), latest classifier verdict and reason, the action key, and, after resolution, who resolved it, when, why, and the delivered message if any. It is not a message in the channel until approved.
- **Held Message History Entry**: One append-only record in a held message's history (created, edited, claimed, released, handed off with from/to/note, classified, resolved, withdrawn).
- **Channel Review Settings**: Per channel: review policy, review group, skip-review group (optional), and classifier address (optional; empty means turned off).
- **Skip-Review Group**: A user group whose members are never held in one channel. It may be an existing group or an automatically created "trusted senders" group.
- **Review Group**: The user group whose members can review a channel's held messages. Defaults to the channel's administrators.
- **Classifier Verdict**: The latest answer from a channel's classifier for a held message: approve, reject or review, with a reason, or an error.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In design-partner organizations, the median time from a message being held to its approval is under 10 minutes during the reviewers' working hours.
- **SC-002**: In a controlled test with users who are not the sender or a reviewer of the channel, 0 held messages are visible to them before approval, and 0 rejected or withdrawn messages are ever visible to them.
- **SC-003**: A reviewer can approve a held message from a signed-out phone browser, starting from the reviewer email, in 1 tap and without any sign-in step.
- **SC-004**: An approved message is delivered with the sender's latest edited content, the original send time and the original sender, in 100% of tested cases, including after two or more sender edits.
- **SC-005**: A sender's edit to a held message is visible in the reviewer queue within 5 seconds in 95% of tests.
- **SC-006**: A reviewer who claims an item shows the claim to other reviewers within 5 seconds in 95% of tests, and no item is resolved by two reviewers in parallel in any test.
- **SC-007**: A trusted sender's next message to the channel is delivered without being held in 100% of tests, with no administrator action required.
- **SC-008**: In design-partner organizations, fewer than 1% of approved messages are deleted by moderators within 7 days of approval.
- **SC-009**: When a classifier is connected, at least 50% of held messages are resolved without a human in the design-partner pilots, while no classifier-approved message is later found to violate the channel's rules in a sampled review.
- **SC-010**: Organizations that do not turn review on see no change in how their messages are sent, delivered or notified.

## Assumptions

These are the decisions taken where the PRD was silent or where open questions were listed. Each is a reasonable default and can be changed by the product manager.

- **A-1 Scope of this release**: Direct messages are out of scope. Edits by members who are not held are out of scope. There is no built-in spam or toxicity model; only an organization-supplied classifier. *Report message* is unchanged.
- **A-2 Mentions are deferred until approval (deviation from PRD FR-26)**: The PRD asks for mentions to notify people right away while a message is held. That would notify people about content that may later be rejected, which contradicts Goal 2 and the Verdant requirement that a rejected message is never seen by anyone else. We chose Goal 2. Reviewers see a flag on mentioning items so they can prioritize them. The product manager should confirm this trade-off before build.
- **A-3 Drafts on withdraw**: Adopt the PRD's design leaning: withdrawing offers "Restore to compose box". Withdrawn content is otherwise removed immediately.
- **A-4 Sender history for reviewers**: Showing reviewers how many of a sender's earlier messages were approved is out of scope for this release (Verdant is unsure, and it is a privacy-sensitive view). Revisit after beta.
- **A-5 Bulk actions are single-channel**: A bulk approve or reject applies to one channel at a time. Reviewers in several channels can still act on many items, but each action is checked against one channel's review group, which keeps permission checks and the audit trail simple.
- **A-6 Feature name**: "Message review", as the help center team prefers, not "Approval queue".
- **A-7 Who is a reviewer**: A user who is a member of at least one channel's review group. A reviewer may act on items handed to them regardless of which channels they review.
- **A-8 Policy changes do not release items**: Changing a channel's review policy, review group or skip-review group does not change items already pending; they are resolved under the rules at resolution time. Trust added later does not release already pending items.
- **A-9 Revocation of trust**: Removing a sender from a skip-review group takes effect for their next message. Items already delivered are unaffected.
- **A-10 Skip-review group naming**: An automatically created "<channel name> trusted senders" group keeps its name even if the channel is later renamed.
- **A-11 Mobile timing**: The mobile review queue may ship after the web queue, following the milestone schedule in the PRD. Mobile users can use the one-click email actions in the meantime.
- **A-12 Deferred technical detail**: The PRD's endpoint paths, field names, worker names, queue names and address formats are design material for the planning step. This specification describes behavior only.
- **A-13 Classifier connectivity and data**: Classifiers are operator-configured addresses. The system MUST be able to reach addresses on an organization's private network, as the Halden pilot requires. Message content, sender identity and attachment metadata are sent to the configured classifier, so the channel's administrators are responsible for that address. Planning must treat outbound requests to configured addresses as a security-sensitive area needing review.
- **A-14 One-click links are bearer links (security-sensitive)**: Anyone who has a one-click link can view and act on that message until it is resolved, withdrawn or expires, as the PRD requires for signed-out phone use. Keys must be unguessable, must not appear in logs beyond what is needed for audit, and must stop working after resolution. The PRD's decision to show message content on the landing page is accepted, but planning should confirm email forwarding risk with the security team.
- **A-15 Changing the feature's defaults**: Review is off by default on every channel. The feature flag controls availability (FR-040). Organizations with open sign-up see a suggestion banner only; nothing is turned on automatically.
- **A-16 Defaults from the PRD**: 30-minute claim lapse, 14-day expiry, 30-day retention of rejected content, 10-second classifier timeout, one retry after 30 seconds, digests at most every 10 minutes, 15-minute offline threshold for the sender email, 20-item pending cap per sender, 50-item bulk limit.
- **A-17 Sender no longer able to post or deactivated**: Pending items from a deactivated sender are rejected automatically with the reason "Sender account deactivated". Pending items from a sender who lost posting permission stay in the queue, and approval is refused with an explanation (see Edge Cases).
- **A-18 Channel deleted, archived or made private**: Pending items are rejected automatically with the reason "Channel no longer available".
- **A-19 Sender age threshold**: The new-member threshold is the organization's existing waiting-period setting, reused as-is; no separate setting is introduced.
- **A-20 Classifier edits**: Each sender edit triggers a new classifier call and replaces the latest verdict; earlier verdicts remain in the item's history.
- **A-21 Sender's pending items after trust**: See A-8.
- **A-22 Rollout and sign-up banner**: The suggestion banner for organizations with open sign-up appears once to administrators and can be dismissed.
- **A-23 "Moderators" in the PRD**: The PRD's "administrators and moderators are never held" is read as organization administrators and channel administrators (for their channels). The Moderators user group is not exempt by itself, because a group-based exemption is what the skip-review group already provides and the PRD asks for that group to be chosen per channel. Confirm with the product manager.
- **A-24 Proposed targets not stated in the PRD**: The one-tap requirement (SC-003) follows the PRD's "one tap" wording. The numeric targets in SC-005, SC-006 and SC-009 (5 seconds, 95%, 50%) are proposed by this specification and are not from the PRD; they should be confirmed or replaced during planning.
