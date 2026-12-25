# Feature Specification: Message Review

**Feature Branch**: `001-message-review` (spec directory name; no git branch was created by this step)

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "Message Review, from the approved PRD (design review 2026-12-03): let an organization hold selected channel messages for a person to approve before anyone else sees them, with a shared review queue, claims and hand-off, approve-and-trust, one-click email actions, reviewer notifications and an optional automatic classifier."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Hold messages from new or guest senders for review (Priority: P1)

A channel administrator turns on review for a channel and picks a review policy, for example "new members", which holds messages from guests and from members whose accounts are younger than the organization's new-member threshold. From then on, a message from a matching sender is held: it is not delivered, and only the sender and the channel's reviewers can see it.

**Why this priority**: Holding messages is the core of the feature. Nothing else in this feature has value without it, and it is the first thing that protects a community from spam.

**Independent Test**: In a test channel, turn review on with the "guests" policy, send a message as a guest, and confirm that no other member sees it while the sender sees it marked as waiting for review.

**Acceptance Scenarios**:

1. **Given** a channel whose review policy is "guests", **When** a guest sends a message to it, **Then** the message is held: the sender is told it is waiting for review, and no other member sees it in the message feed, unread counts, search, recent conversations or inbox.
2. **Given** a channel whose review policy is "new members", **When** a full member whose account is older than the new-member threshold sends a message, **Then** the message is delivered immediately, as it is today.
3. **Given** a channel whose review policy is "off" (the default), **When** anyone sends a message, **Then** the message is delivered immediately and nothing about sending changes.
4. **Given** an administrator or moderator of the channel, **When** they send a message, **Then** it is never held, whatever the policy.
5. **Given** a user who is not a channel administrator and not an organization administrator, **When** they try to change the review settings of that channel, **Then** the change is refused.

---

### User Story 2 - Sender edits or withdraws a held message (Priority: P1)

While a message waits, its sender can fix a typo, add details or attachments, or withdraw the message. Reviewers always see the latest version. A withdrawn message disappears for everyone.

**Why this priority**: Senders would otherwise have to re-post or lose their message, and the first review experience decides whether new members stay.

**Independent Test**: Send a message that is held, edit it, confirm the reviewer's view shows the edited text and nobody saw the earlier text, then withdraw a second held message and confirm it is gone for everyone else.

**Acceptance Scenarios**:

1. **Given** a held message, **When** its sender edits the content, topic or attachments any number of times, **Then** the sender sees the latest version and reviewers see the latest version without a page reload.
2. **Given** a held message, **When** its sender withdraws it, **Then** nobody else ever sees it, and the sender is offered the option to restore its text to the compose box.
3. **Given** a message that a reviewer has claimed, **When** the sender looks at it, **Then** it is labelled "In review"; **when** the claim is released, it is labelled "Waiting for review" again.
4. **Given** a message that has already been approved or rejected, **When** its former sender tries to edit it through the held-message view, **Then** the edit is refused and the message follows the normal rules for delivered messages.

---

### User Story 3 - Reviewer approves or rejects from one Review queue (Priority: P1)

A reviewer opens the Review queue, which lists held messages from every channel they review, oldest first. They claim an item and approve it, and the message is delivered to the channel as an ordinary message from the sender. Or they reject it with a reason, and only the sender sees the reason.

**Why this priority**: This is the minimum review loop. Without it, held messages can never be released or cleared.

**Independent Test**: As a reviewer of two channels, approve one held message and reject another, and confirm the approved one appears in its channel with the sender as author and the rejected one is seen only by its sender.

**Acceptance Scenarios**:

1. **Given** a held message and a reviewer of its channel, **When** the reviewer approves it, **Then** it appears in the channel with the latest content, topic and attachments, the sender as author, and the original send time, and the sender's label changes to delivered.
2. **Given** a held message, **When** a reviewer rejects it with a reason, **Then** the sender sees "Your message to #channel was not approved" followed by the reason, and no one else ever sees the message.
3. **Given** an unclaimed held message, **When** a reviewer of its channel resolves it, **Then** the item is claimed and resolved in one step.
4. **Given** held messages in channels a user does not review, **When** that user opens the Review queue, **Then** those messages are not listed and cannot be acted on.
5. **Given** a reviewer who selects several items from the same channel, **When** they approve or reject them together, **Then** up to 50 items are resolved in one action.

---

### User Story 4 - Reviewers share the work: claim, hand off, release (Priority: P2)

Several volunteer or staff reviewers work one queue across time zones. A reviewer claims an item so that nobody else works on it. If the item needs someone who knows the topic better, the claimer hands it to that colleague, even if the colleague does not normally review that channel.

**Why this priority**: Team review avoids duplicated work and wrong decisions, but a single reviewer can already run the loop from User Story 3.

**Independent Test**: Reviewer A claims an item, hands it to reviewer B with a note, and confirms that B sees it as claimed by B, that a third reviewer cannot claim it, and that the history shows each step.

**Acceptance Scenarios**:

1. **Given** an unclaimed item, **When** reviewer A claims it, **Then** other reviewers see A's name on it and cannot claim it.
2. **Given** a claimed item with no action for 30 minutes, **When** the claim lapses, **Then** the item becomes unclaimed again and the sender's label changes accordingly.
3. **Given** a claimed item, **When** the claimer hands it to another reviewer with an optional note, **Then** the item appears in that reviewer's queue as claimed by them, and they can resolve it or hand it on again.
4. **Given** a hand-off to a person who is not a reviewer of any channel, **When** the claimer tries to hand it off, **Then** the hand-off is refused.
5. **Given** a claimed item, **When** an organization administrator releases the claim, **Then** the item is unclaimed and the release is recorded.
6. **Given** any held item, **When** a reviewer opens its History tab, **Then** every creation, edit, claim, release, hand-off (with from, to and note), classifier result, resolution and withdrawal is listed in order.

---

### User Story 5 - Approve and trust a sender so later messages are not held (Priority: P2)

After a sender's message has been fine several times, a reviewer chooses "Approve & trust". The message is delivered and the sender is added to the channel's skip-review group, so their later messages in that channel are delivered without review. The reviewer does not need any permission to manage groups.

**Why this priority**: It lets trustworthy senders stop being reviewed without an administrator, which the design partners identified as what makes the feature sustainable.

**Independent Test**: As a reviewer with no group-management rights, choose "Approve & trust" for a held message and confirm the sender's next message in that channel is delivered immediately.

**Acceptance Scenarios**:

1. **Given** a held message from a sender who is not yet trusted, **When** a reviewer chooses "Approve & trust", **Then** the message is delivered and the next message from the same sender in that channel is delivered without being held.
2. **Given** a channel with no skip-review group chosen, **When** a sender is first trusted there, **Then** a group named "<channel name> trusted senders" is created, owned by the channel's administrators, and the sender is added to it.
3. **Given** a channel whose skip-review group is a role-based group (for example "Moderators"), **When** a reviewer looks at a held message in that channel, **Then** "Approve & trust" is not offered.
4. **Given** a trusted sender who is later removed from the skip-review group, **When** they send a message that meets the policy, **Then** it is held again.

---

### User Story 6 - Act from email on a phone without signing in (Priority: P2)

Reviewers receive an email listing waiting messages, with Approve, Reject and Open buttons. Tapping a button opens a page that works without signing in, shows the held message and the result of the action, and offers a link to switch to a different action. If another reviewer has already acted, the page says who did and when.

**Why this priority**: Several design partners will only review from a phone between lectures or meetings, and sign-in on a phone browser was the main reason approvals were abandoned in the pilot.

**Independent Test**: From a reviewer's email on a phone with no session, tap Approve, confirm the result page, then tap Approve in a second copy of the email and confirm it shows the earlier action instead of acting again.

**Acceptance Scenarios**:

1. **Given** a reviewer's email, **When** they tap Approve without being signed in, **Then** the message is delivered and the page reads "Approved — delivered to #channel > topic".
2. **Given** the result page after an action, **When** the reviewer follows "Changed your mind? Reject instead", **Then** the same item is rejected and no other item is affected.
3. **Given** an item that another reviewer has already resolved, **When** a later tap happens, **Then** the page shows who resolved it and when, and nothing changes.
4. **Given** an item that has been withdrawn or has expired, **When** its link is opened, **Then** the page says so and offers no action that changes it.
5. **Given** an action taken from a link, **When** it is recorded, **Then** the actor is the channel's review group and the route is recorded as email.

---

### User Story 7 - Reviewers are told when messages are waiting (Priority: P2)

A reviewer sees a live count of waiting items on the Review queue entry. Depending on their notification settings, they also get a mobile push such as "2 messages waiting in #help" and an email digest, at most once every 10 minutes while unclaimed items exist in their channels.

**Why this priority**: Reviewers only act on items they know about, and the notification must not carry the message text itself.

**Independent Test**: Hold two messages in a channel, confirm the badge count updates immediately, confirm the push text contains only counts and channel names, and confirm that the email digest arrives no more than once in 10 minutes.

**Acceptance Scenarios**:

1. **Given** a new held message in a channel a reviewer reviews, **When** it is held, **Then** the reviewer's badge count on the Review queue entry increases without a reload.
2. **Given** a reviewer with push notifications on, **When** items are waiting, **Then** the push names the counts and channels only and does not include message content.
3. **Given** unclaimed items in a reviewer's channels, **When** the digest is due, **Then** at most one digest email is sent per 10-minute period.
4. **Given** a reviewer with notifications turned off for review items, **When** items are waiting, **Then** they receive no push or email but still see the badge count.

---

### User Story 8 - Mentions still reach people while a message waits (Priority: P2)

A held message that mentions a person, a group or uses an alert word notifies those people right away, according to their own notification settings. The notification does not include the message text and opens the conversation, where the message appears once it is approved.

**Why this priority**: Time-sensitive pings such as an on-call alert must not be delayed by review, but no content may leak before approval.

**Independent Test**: Hold a message that mentions a group, confirm that group members are notified at once with no message text, and confirm that the message appears in the conversation only after approval.

**Acceptance Scenarios**:

1. **Given** a held message that mentions @on-call, **When** it is held, **Then** members of that group are notified at once, according to their settings, and the notification contains no message text.
2. **Given** such a notification, **When** the person opens it, **Then** they are taken to the conversation, where the held message is not yet shown to them.
3. **Given** a rejected held message that mentioned someone, **When** it is rejected, **Then** the mentioned people are not sent any further notification about it.

---

### User Story 9 - An automatic classifier handles clear cases (Priority: P3)

An organization can connect a classifier, a service it runs, that judges each held message. Clear approvals and clear rejections are applied automatically, and only unclear items reach a human. An administrator can press Test to see exactly what the service returned.

**Why this priority**: It reduces human load for large organizations, but review works fully without it.

**Independent Test**: With a test classifier that returns "approve" for one message, "reject" for another and "review" for a third, confirm the first is delivered, the second is rejected with the classifier's reason, and the third waits in the queue with that reason shown.

**Acceptance Scenarios**:

1. **Given** a channel with a classifier, **When** a message is held, **Then** the classifier is asked for a verdict about that message, and again after each edit by the sender.
2. **Given** a verdict of "approve", **When** it is received, **Then** the message is delivered and recorded as resolved by the classifier.
3. **Given** a verdict of "reject", **When** it is received, **Then** the message is rejected, recorded as resolved by the classifier, and the sender sees the classifier's reason.
4. **Given** a verdict of "review", **When** it is received, **Then** the item stays in the queue with the classifier's reason shown to reviewers.
5. **Given** a classifier that fails or does not answer within 10 seconds, **When** the failure happens, **Then** the item stays in the queue for a human and the error is shown on the item; one automatic retry happens 30 seconds later for connection failures and server errors.
6. **Given** a channel administrator on the classifier settings, **When** they press Test, **Then** they see the response status, the time taken and the first 2,000 characters of the response, whether or not the response was usable.

---

### Edge Cases

- **Policy switched off while messages are held**: items already held stay in the queue and can still be resolved; new messages are delivered normally.
- **Sender loses permission to post while their message is held**: approval is refused with an explanation shown to the reviewer; the item stays pending.
- **Sender's account is deactivated while messages are held**: pending items stay visible to reviewers until resolved or expired; approval is refused because the sender can no longer post.
- **Channel archived or deleted while items are pending**: pending items are rejected automatically with the reason "Channel archived" (archived) or removed (deleted), and nothing is delivered.
- **Two reviewers act on the same item at the same moment**: the first resolution counts; the second reviewer sees the result of the first.
- **Sender already has the maximum number of pending messages**: the new message is not accepted and the sender is told why; existing held messages are unaffected.
- **Classifier returns an unreadable answer**: treated the same as a failure (item stays in the queue, error shown).
- **Classifier approved a message, then the sender edits it**: the edited version is classified again before reviewers see the verdict as current.
- **Hand-off target loses review rights**: an item already handed to them stays in their queue until they resolve or hand it on, but no new hand-off to them is possible.
- **Reviewer is the sender of a held message**: they cannot resolve their own item; another reviewer must act.
- **Item not resolved for 14 days**: it is rejected automatically with the reason "Expired".
- **Sender goes offline after a hold**: they receive one "waiting for review" email only if they have had no active session for 15 minutes after the hold.
- **Approved message keeps its original send time**: it appears in the channel at the position its original send time implies, and it may look older than messages that were posted after it was held.
- **Held message with attachments that are later removed from the organization**: approval is refused with an explanation rather than delivering a broken message.
- **Channel renamed while items are pending**: items follow the channel and show its current name.

## Requirements *(mandatory)*

### Functional Requirements

**Channel review settings**

- **FR-001**: Each channel MUST have a Review section in its permission settings, editable by the channel's administrators and by organization administrators, in the same way as the other channel permissions.
- **FR-002**: Each channel MUST have exactly one review policy: "off" (the default for all channels), "guests" (hold messages from guests), "new members" (hold messages from guests and from members whose account is younger than the organization's new-member threshold), or "everyone" (hold every message from users who are not in the skip-review group).
- **FR-003**: Each channel MUST have a review group, chosen with the same picker and rules as the other channel group settings. It defaults to the channel's administrators. It MUST NOT be set to "nobody" while the review policy is not "off".
- **FR-004**: Each channel MUST have an optional skip-review group. Members of that group are never held in that channel, whatever the review policy. Any organization user group may be chosen, including role-based groups. If none is chosen, the first time a sender is trusted in the channel, a group named "<channel name> trusted senders" is created and owned by the channel's administrators.
- **FR-005**: Approve & trust MUST NOT be offered for a channel whose skip-review group is a role-based group.
- **FR-006**: Each channel MAY have a classifier address. It inherits the organization's default classifier unless the channel's administrators set a different address or turn the classifier off for that channel.
- **FR-007**: The classifier settings MUST include a Test action that sends a sample held message to the configured address and shows the result (see FR-032).
- **FR-008**: Organization administrators and organization moderators MUST NOT be held. Bots MUST be held under the same rules as their owner.
- **FR-009**: A reviewer MUST NOT be able to resolve their own held message. Another reviewer of the channel must resolve it.

**Holding and waiting**

- **FR-010**: Review MUST be evaluated only after the normal checks that decide whether the sender may post to the channel. Review MUST NOT allow a message that the sender could not otherwise post.
- **FR-011**: A held message MUST NOT be delivered to the channel, and MUST NOT appear as a regular message, until it is approved.
- **FR-012**: The sender MUST see each of their held messages in the message feed at its position, labelled "Waiting for review", visible only to them.
- **FR-013**: While pending, the sender MUST be able to edit the content, topic and attachments of a held message any number of times. Reviewers MUST always see the latest version.
- **FR-014**: While pending, the sender MUST be able to withdraw a held message. A withdrawn message MUST NOT be visible to anyone else. The sender MUST be offered the option to restore its text to the compose box.
- **FR-015**: While a reviewer holds a claim on a held message, the sender MUST see the label "In review". When the claim is released or lapses, the label MUST return to "Waiting for review".
- **FR-016**: If a sender has been offline for 15 minutes after a message is held, they MUST receive one email saying the message is waiting for review, with View and Withdraw actions (see FR-044).
- **FR-017**: A sender MUST NOT have more than 20 pending held messages at once (a server setting). A send that would exceed this MUST be refused with an explanation.

**Review queue**

- **FR-018**: Every user who reviews at least one channel MUST have a Review queue entry in the left sidebar and reviewer notification settings.
- **FR-019**: The Review queue MUST list pending held messages from every channel the user reviews, oldest first, together with items handed to the user. Each item MUST show the channel, topic, sender, sent time, latest content (rendered, with attachments), classifier verdict and reason if any, claim state, and history.
- **FR-020**: Any reviewer of a channel MUST be able to claim an unclaimed held message in that channel. A claimed item MUST show the claimer's name to other reviewers, and only its claimer may resolve it.
- **FR-021**: A claim MUST lapse after 30 minutes without action on the item. Organization administrators MUST be able to release any claim.
- **FR-022**: The claimer MUST be able to resolve an item with Approve, Approve & trust, or Reject (with an optional reason shown to the sender). A reviewer of the channel MUST be able to resolve an unclaimed item in one step, which claims and resolves it.
- **FR-023**: The claimer MUST be able to hand an item to another person who is a reviewer of at least one channel, with an optional note. The item MUST appear in that person's queue as claimed by them, even if they do not normally review the item's channel. The recipient MUST be able to resolve it or hand it on.
- **FR-024**: Reviewers MUST be able to approve or reject up to 50 selected items in one action. All selected items in one action MUST belong to the same channel.
- **FR-025**: Every held item MUST have a History record listing creation, edits, claims, releases, hand-offs (from, to and note), classifier results, resolution and withdrawal, in order, visible to reviewers.

**Resolution**

- **FR-026**: Approving MUST deliver the held message as it currently stands (latest content, topic and attachments) to the channel as an ordinary message from its sender, with the original send time. From then on, reactions, replies, edits, moves and deletion MUST follow the organization's normal settings.
- **FR-027**: Approval MUST be refused, with an explanation shown to the reviewer, if the sender can no longer post to the channel, or if an attachment is no longer available. The item stays pending.
- **FR-028**: Approve & trust MUST approve the item and add the sender to the channel's skip-review group, so that later messages from that sender in that channel are not held. A reviewer MUST NOT need any permission to manage groups to do this.
- **FR-029**: Rejecting MUST remove the held message from the review process. The sender MUST see "Your message to #channel was not approved", followed by the reason if one was given. No one else MUST ever see the message.
- **FR-030**: Rejected content MUST be kept for 30 days for audit purposes, visible only through audit records to organization administrators, and then deleted.
- **FR-031**: A pending item not resolved within 14 days MUST be rejected automatically with the reason "Expired".
- **FR-032**: When two actions reach the same item, only the first resolution MUST take effect; the second MUST show the existing result.

**Classifier**

- **FR-033**: When a channel has a classifier, each held message MUST be sent to it when it is held and again after each edit by the sender. The classifier MUST return one of: approve, reject, review, with a reason.
- **FR-034**: An "approve" verdict MUST deliver the message, and a "reject" verdict MUST reject it. Both MUST be recorded as resolved by the classifier, and rejection MUST show the classifier's reason to the sender. A "review" verdict MUST leave the item in the queue with the classifier's reason shown.
- **FR-035**: If the classifier fails, returns an unreadable answer, or does not answer within 10 seconds, the item MUST stay in the queue for a human and the error MUST be shown on the item. A connection failure or server-side error MUST trigger one automatic retry after 30 seconds.
- **FR-036**: The Test action MUST show the response status, the time taken and the first 2,000 characters of the response, whether or not the response could be used.

**Notifications**

- **FR-037**: Reviewers MUST see a live count of pending items in their channels on the Review queue entry.
- **FR-038**: Reviewers MUST receive mobile push notifications for waiting items according to their notification settings. The push MUST contain only counts and channel names, never message content.
- **FR-039**: Reviewers MUST receive an email digest of waiting items, at most once every 10 minutes while unclaimed items exist in their channels, according to their notification settings.
- **FR-040**: Reviewer emails MUST list each waiting message (channel, topic, sender, content as of the email) with Approve, Reject and Open actions.
- **FR-041**: Mentions, group mentions and alert words in a held message MUST notify the people concerned at the time the message is sent, according to their own notification settings. The notification MUST NOT include the message text, and it MUST open the conversation, where the message is not yet shown to the recipient.

**Visibility**

- **FR-042**: A held message MUST NOT be included in unread counts, search results, recent conversations, inbox, or message history for anyone other than its sender and the reviewers who can act on it (channel reviewers, the claimer, and anyone it has been handed to).

**One-click email actions**

- **FR-043**: Each held message MUST have one secret action link, valid until the item is resolved, withdrawn or expired. The same link MUST serve every one-click button for that message (in reviewer emails and in the sender's waiting email) and MUST allow the actions view, approve, approve & trust, reject and withdraw.
- **FR-044**: The one-click page MUST work without signing in. It MUST show the held message and the result of the action, and MUST offer a link to switch to another allowed action for the same item.
- **FR-045**: When an item has already been resolved, withdrawn or has expired, the one-click page MUST say so, with who acted and when where applicable, and MUST NOT change the item.
- **FR-046**: Actions taken from a one-click link MUST be recorded with the channel's review group as the actor, and with the route recorded as email.

**Configuration and rollout**

- **FR-047**: Organization administrators MUST be able to set the organization's default classifier address, and the new-member threshold used by the "new members" policy MUST be the organization's existing waiting-period threshold.
- **FR-048**: Review MUST be off for every channel until a channel administrator turns it on. Existing messages and existing channels MUST NOT change behaviour.
- **FR-049**: Organizations with open sign-up MUST see a suggestion to administrators to turn on review for new members in the general channel.
- **FR-050**: Review settings changes MUST be recorded in the organization audit log with who made the change and the old and new values. Each resolution MUST be recorded with the item identifier, the action, the actor and the route (queue, email or classifier). Adding a sender to a skip-review group MUST be recorded with the existing group-membership audit entries.
- **FR-051**: Organization administrators MUST be able to see, per day, the number of held messages, the median time to resolution, the approve-to-reject ratio, the share resolved by the classifier and the share resolved from email.
- **FR-052**: The Review queue MUST be available on the web and on the mobile app with the same actions and the same rules.
- **FR-053**: The feature MUST be available behind a rollout control: design partners on Zulip Cloud first, then all Cloud organizations at beta. Self-hosted servers MUST get the feature without needing any settings.

### Key Entities

- **Held message**: a channel message that a review policy stopped before delivery. It has a sender, a channel, a topic, latest content, attachments, original send time, a state (pending, approved, rejected, withdrawn or expired), an optional current claim, the latest classifier verdict and reason, and, once resolved, who resolved it, when, why and which delivered message it became.
- **Held message history entry**: one step in a held message's life (created, edited, claimed, released, handed off, classified, resolved, withdrawn), with its actor, time and details. Append-only.
- **Review policy**: the channel setting (off, guests, new members, everyone) that decides which messages are held.
- **Review group**: the channel setting naming the people who may review held messages in that channel. Defaults to the channel's administrators.
- **Skip-review group**: the channel setting naming the people whose messages in that channel are never held.
- **Classifier**: an external service the organization runs, which gives a verdict and reason for a held message. Each channel can use the organization's default or its own, or none.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In design-partner organizations, the median time from a message being held to it being approved is under 10 minutes during their working hours.
- **SC-002**: In acceptance testing of every surface that lists or displays messages (feed, unread counts, search, recent conversations, inbox, notifications, digests), no held message is visible to anyone other than its sender and the reviewers who can act on it.
- **SC-003**: 100% of rejected messages are seen by no one other than their sender, as verified by the same surface test as SC-002.
- **SC-004**: A reviewer can approve a held message from a phone email in a single tap, without signing in.
- **SC-005**: Fewer than 1% of approved messages are later deleted by moderators in design-partner organizations.
- **SC-006**: A trusted sender's later messages in a channel are delivered immediately, with no administrator action, in 100% of tested cases.
- **SC-007**: When a classifier is connected, a reviewer sees only the items the classifier marks "review" or could not answer for, in 100% of tested cases.
- **SC-008**: Mentioned people are notified at the time their mention is sent, and no notification sent for a held message contains its text, in 100% of tested cases.

## Assumptions

Each item below is a decision made without further input, so that the specification is complete. Each one can be revisited by the product owner.

**Open questions from the PRD (decided here)**

- **Withdrawn text**: a sender who withdraws a held message is offered "Restore to compose box" (the design team's leaning in PRD §15 question 1).
- **Sender history for reviewers**: reviewers do not see how many of a sender's previous messages were approved in this release. Lakeshore asked for it and Verdant is unsure about the privacy trade-off; this is left for after beta.
- **Bulk actions**: bulk approve and reject act on one channel at a time (FR-024), so reviewers always decide with one channel's context in view. This was chosen over allowing mixed channels because it is harder to get wrong.
- **Name**: the user-facing name is "Message review" (PRD §15 question 4), as the help center team prefers.

**Decisions that resolve tensions in the PRD (flagged for review)**

- **Mention notifications reveal that a message exists** (FR-041). The PRD requires mentioned people to be notified immediately, and Goal 2 requires that nobody but the sender and reviewers sees a held message before approval. This specification resolves the conflict by sending the notification without the message text. The mentioned person still learns that a mention exists, and even a rejected message may have caused such a notification. Product owner should confirm this trade-off.
- **Email action links grant access to the content** (FR-043, FR-044). The PRD requires that one-click actions work without signing in, and the "view" action shows the held message. Anyone who receives a forwarded reviewer email can read the message and act on it until the item is resolved. This needs a security review before beta; the plan must decide whether the view action or the link lifetime needs tightening.
- **Classifier addresses may point to private networks** (FR-006, FR-033). The PRD requires this for self-hosted pilots. Because the server makes these requests, it is security-sensitive and needs a review of allowed addresses before the plan is finalised. The specification assumes channel administrators may set addresses, as the PRD states.
- **Self-review is blocked** (FR-009): a reviewer cannot resolve their own held message. The PRD does not address this case; it is a control against a reviewer approving their own post.
- **Hand-off targets** (FR-023): the PRD states both that a recipient need not review the channel and that the recipient "must be a reviewer". This specification reconciles them by requiring the recipient to be a reviewer of at least one channel.

**Other reasonable defaults**

- Reviewers are people who belong to a channel's review group. No new permission role is created.
- Organization administrators and channel administrators keep their current powers; review settings use the same permission rules as other channel settings.
- Rejected content retention (30 days, audit only) and the 14-day expiry follow the PRD exactly.
- Approval refused because a sender can no longer post, or an attachment is missing, leaves the item pending rather than rejecting it.
- A held message from a deactivated account stays visible to reviewers until it is resolved or expires.
- A channel that is archived rejects its pending items automatically; a channel that is deleted removes them.
- Email digest timing and the 15-minute sender-offline rule use the existing notification and email infrastructure, and respect each user's notification settings.
- The mobile app's Review queue is part of the same release, with the same rules as the web app (FR-052).
- Analytics and audit entries are in scope because they are required for the success metrics in the PRD.
- Out of scope, as in the PRD: reviewing direct messages, reviewing edits by senders who are not held, a built-in spam or toxicity model, and any change to the existing Report message flow.
- The organization's existing new-member threshold is reused as-is; no separate threshold is introduced.
- Approving a held message uses the original send time, so it can appear among older messages in the channel.
- The feature is off by default, so existing organizations are not affected until a channel administrator enables it.
