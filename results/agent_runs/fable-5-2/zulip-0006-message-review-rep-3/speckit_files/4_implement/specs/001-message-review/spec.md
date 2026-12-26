# Feature Specification: Message Review

**Feature Branch**: `001-message-review`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD — Message Review: let new voices in without letting spam, mistakes and abuse in with them" (approved for build, design review 2026-12-03). Requirement IDs in parentheses such as (PRD FR-7) or (PRD E-2) refer to that document.

## Overview

Organizations that welcome people they don't know well yet (open communities, classrooms with guests, patient or customer channels) today can only block those people from posting or clean up afterwards. Message Review adds a third choice: the person posts as usual, and someone the channel trusts looks at the message before anyone else sees it.

Four kinds of people are involved:

- **Sender** — a user whose message to a channel is held for review.
- **Reviewer** — a member of the review group of at least one channel.
- **Channel administrator** — configures review for a channel.
- **Organization administrator** — sets organization-wide defaults and sees review activity in the audit log.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Hold messages and decide on them (Priority: P1)

A community lead turns on review for #help with the policy "new members". A new member posts a question. The message is not delivered; the sender sees it in the feed marked **Waiting for review**. A reviewer of #help sees it in their review queue, approves it, and it becomes an ordinary message for everyone. Another message is rejected with a reason; its sender is told, and nobody else ever sees it.

**Why this priority**: This is the feature. Everything else speeds it up or makes it more comfortable, but this alone already replaces "block or clean up afterwards".

**Independent Test**: Turn on review for a channel, send as a user the policy covers, confirm that no other user can find the message anywhere, approve it as a reviewer and confirm it is delivered; repeat with a rejection and confirm it is never visible to others.

**Acceptance Scenarios**:

1. **Given** a channel with review policy "guests", **When** a guest sends a message there, **Then** the send succeeds, the sender is told the message is held, and no one except the sender and the channel's reviewers can see the message, its attachments or any sign of it.
2. **Given** the same channel, **When** a full member, a moderator or an administrator sends a message, **Then** it is delivered immediately as today.
3. **Given** a held message, **When** a reviewer of that channel approves it, **Then** it is delivered to the channel as a normal message from the sender, and notifications (including mentions) go out at that moment.
4. **Given** a held message, **When** a reviewer rejects it with the reason "Please ask in #licensing", **Then** the sender is told the message was not approved and sees the reason, and no other user ever sees the message.
5. **Given** a user who is not a reviewer of the channel and not the sender, **When** they try to view or act on a held message by any means (queue, direct address, guessing identifiers), **Then** they are refused and learn nothing about it.
6. **Given** a sender who is not allowed to post to the channel at all, **When** they send, **Then** they get the same refusal as today; review never lets through something the sender could not post.
7. **Given** a channel whose review policy is "off" (the default), **When** anyone sends, **Then** nothing about sending changes.

---

### User Story 2 - Sender edits, withdraws and follows progress (Priority: P2)

A sender whose message is waiting notices a typo and fixes it, or decides to withdraw the message, without starting over. They can see when a reviewer has picked it up ("In review").

**Why this priority**: Without it, waiting senders are stuck with mistakes and have no idea whether anyone is looking, which is what drives new members away.

**Independent Test**: Hold a message, edit it as the sender and confirm that reviewers see the new version; withdraw another one and confirm it disappears for everyone.

**Acceptance Scenarios**:

1. **Given** a held message, **When** its sender changes the content, topic or attachments, **Then** the sender and reviewers see the new version without reloading.
2. **Given** a reviewer who is looking at version 1 of a held message, **When** the sender edits it and the reviewer then presses Approve, **Then** the approval is not applied; the reviewer is shown the new version and must decide again.
3. **Given** a held message, **When** its sender withdraws it, **Then** it disappears from the review queue, can no longer be approved, and is offered back to the sender in the compose box.
4. **Given** a held message, **When** a reviewer claims it, **Then** the sender's label changes to **In review**, and back to **Waiting for review** if the claim is released or lapses. The sender is not told who the reviewer is.
5. **Given** a sender who has been away for 15 minutes after their message was held, **When** that time passes, **Then** they get exactly one email saying the message is waiting, with links to view or withdraw it.

---

### User Story 3 - Review as a team (Priority: P2)

Volunteer moderators in several time zones work one queue that covers every channel they review. A moderator claims an item so that nobody else works on it, and hands an item they are unsure about to a colleague who knows the topic. They approve or reject several items at once.

**Why this priority**: The target of a ten-minute median wait depends on reviewers not duplicating or blocking each other.

**Independent Test**: With two reviewers and several held messages in different channels, claim, release, hand off and bulk-resolve items, and confirm each reviewer's queue and permissions at every step.

**Acceptance Scenarios**:

1. **Given** a reviewer of three channels, **When** they open the review queue, **Then** they see the held messages of those three channels, oldest first, plus items handed to them, each with channel, topic, sender, time sent, latest content with attachments, classifier result if any, and who has claimed it.
2. **Given** an unclaimed item, **When** a reviewer of its channel claims it, **Then** other reviewers see who claimed it and can no longer resolve it while the claim lasts.
3. **Given** a claim with no activity for 30 minutes, **When** that time passes, **Then** the item becomes unclaimed again.
4. **Given** a claimed item, **When** the claimer hands it to an eligible colleague with a note, **Then** it appears in the colleague's queue as claimed by them, with the note, and the colleague can approve, reject or hand it on.
5. **Given** a user who is not a reviewer of an item's channel and has not been handed the item, **When** they try to claim it, **Then** they are refused, even if they are a reviewer of other channels.
6. **Given** 50 selected items, **When** a reviewer approves or rejects them at once, **Then** each item is decided independently, and the reviewer is told which ones could not be decided and why.
7. **Given** a claimed item, **When** an organization administrator releases the claim, **Then** the item is unclaimed again; releasing does not show the administrator the message.

---

### User Story 4 - Configure review for a channel (Priority: P2)

A channel administrator opens the channel's permission settings and, in a **Review** section, picks the review policy, who reviews, and which group never needs review.

**Why this priority**: Required for anyone to use the feature at all, but small; it is listed after P1 only because P1 can be demonstrated with settings applied by any means.

**Independent Test**: As a channel administrator change each setting and confirm the effect on who is held and who can review; as another user confirm the settings cannot be changed.

**Acceptance Scenarios**:

1. **Given** a channel administrator, **When** they choose the policy "new members", **Then** messages from guests and from members whose accounts are younger than the organization's new-member threshold are held, and others are not.
2. **Given** review is on, **When** someone tries to set the review group to "nobody", **Then** the change is refused with an explanation.
3. **Given** a skip-review group chosen for a channel, **When** a member of that group posts under the policy "everyone", **Then** the message is delivered immediately.
4. **Given** a user who is not an administrator of the channel, **When** they try to change any review setting, **Then** they are refused.
5. **Given** any change to a channel's review settings, **When** it is saved, **Then** the organization's audit log records who changed what, from which value to which.

---

### User Story 5 - Trust a sender (Priority: P3)

A teaching assistant who has approved a student's messages a few times chooses **Approve & trust**. The student's later messages to that channel are no longer held. No administrator is involved.

**Why this priority**: Keeps the queue short over time; the feature works without it.

**Independent Test**: Approve & trust a held message, then send again as the same sender and confirm delivery is immediate in that channel and still held in another reviewed channel.

**Acceptance Scenarios**:

1. **Given** a held message, **When** a reviewer of its channel chooses Approve & trust, **Then** the message is delivered and the sender's later messages to that channel are not held.
2. **Given** a sender trusted in one channel, **When** they post in another reviewed channel, **Then** they are held there as before.
3. **Given** a channel whose skip-review group is an existing group such as *Core contributors*, **When** a reviewer chooses Approve & trust, **Then** the sender becomes trusted in this channel but is **not** added to *Core contributors* and gains nothing that group grants elsewhere.
4. **Given** a trusted sender, **When** a channel administrator removes them from the channel's trusted senders, **Then** their next message is held again.
5. **Given** a trust action, **When** it is carried out, **Then** the audit log records who trusted whom in which channel.

---

### User Story 6 - Act from email and phone (Priority: P3)

A teaching assistant gets an email "3 messages waiting in #cs201-section-4" on their phone, opens it, taps **Approve** on one, confirms, and is done, without signing in. Reviewers also get a live count on the review queue entry and, if they want, mobile push notifications.

**Why this priority**: The largest gain in time-to-approval for part-time reviewers, but it adds a way to act without signing in and therefore needs the most care.

**Independent Test**: Hold a message, receive the reviewer email, follow a link in a browser with no session, confirm, and verify delivery and the audit record; verify that the sender's own email links cannot approve.

**Acceptance Scenarios**:

1. **Given** unclaimed items in a reviewer's channels, **When** the reviewer has email notifications for review turned on, **Then** they get an email listing each waiting message (channel, topic, sender, content at the time of the email) with **Approve**, **Reject** and **Open** links, at most once every 10 minutes.
2. **Given** a reviewer email, **When** the reviewer follows **Approve** without being signed in, **Then** they see the message as it is now and a button to confirm; the message is delivered only after they press it.
3. **Given** an email link that is merely loaded (for example by a mail scanner or link preview), **When** nothing is confirmed, **Then** nothing happens to the held message.
4. **Given** the confirmation page, **When** the reviewer prefers another decision, **Then** they can choose Reject or Approve & trust there instead, before confirming.
5. **Given** two reviewers who received the same item by email, **When** the second one follows their link after the first has decided, **Then** they see "Already approved by … at 10:42", the message content is no longer shown, and nothing changes.
6. **Given** the sender's "waiting for review" email, **When** its links are used or altered in any way, **Then** they can only show or withdraw the sender's own message; they can never approve it.
7. **Given** a reviewer who has since been removed from the channel's review group or deactivated, **When** they use an old email link, **Then** it is refused.
8. **Given** a decision made through an email link, **When** it is recorded, **Then** the audit log names the reviewer whose link was used and marks it "via email".

---

### User Story 7 - Let a classifier decide the clear cases (Priority: P4)

A platform engineer points a channel at the organization's own content classifier. Each held message is sent to it; clear cases are approved or rejected automatically and only uncertain ones reach people. A **Test** button shows whether Zulip and the classifier understand each other.

**Why this priority**: Valuable for large organizations with an existing classifier; everyone else never uses it.

**Independent Test**: Configure a test classifier that returns each of the three verdicts and an error, and confirm the outcome for each; confirm that destinations that are not permitted are refused.

**Acceptance Scenarios**:

1. **Given** a channel with a classifier, **When** a message is held, **Then** it is sent to the classifier; "approve" delivers it, "reject" rejects it, and "review" leaves it in the queue showing the classifier's reason. Automatic decisions are recorded as made by the classifier.
2. **Given** a held message that its sender edits, **When** the edit is saved, **Then** the new version is sent to the classifier, and a verdict that arrives for an older version is ignored.
3. **Given** a classifier that fails or does not answer within 10 seconds (after one retry 30 seconds later for connection failures and server errors), **When** that happens, **Then** the item stays in the queue for a person and shows that the classifier failed.
4. **Given** a channel with no classifier setting of its own, **When** the organization has a default classifier, **Then** the channel uses it; a channel administrator can set a different one or turn it off for the channel.
5. **Given** a channel administrator, **When** they press **Test** with an address, **Then** a sample message is sent and they see the response status, the time taken and the start of the response.
6. **Given** a classifier address that points at the server itself, the hosting provider's internal services or any private network address that the server's operator has not explicitly permitted, **When** it is saved, tested or called, **Then** no request is made and the administrator sees that the destination is not allowed.

---

### Edge Cases

- **Sender changes status while waiting**: a pending message stays pending when its sender is promoted, becomes old enough, or is added to the skip-review group; reviewers can simply approve it.
- **Policy turned off with items pending**: pending items stay in the queue until decided, withdrawn or expired; they are not delivered automatically.
- **Sender can no longer post at approval time** (deactivated, removed from a private channel, lost permission to post, channel archived): approval is refused with the reason. Pending items of a deactivated sender or an archived channel are closed without delivery.
- **Reviewer loses the right to review while holding a claim**: the claim ends and the item returns to the channel's queue.
- **Hand-off recipient is the sender, is deactivated, or cannot read the channel**: the hand-off is refused.
- **Review group ends up with no active members**: items wait and expire; channel administrators see a warning in the channel's Review settings.
- **Sender at the limit of pending messages** (default 20): further sends to reviewed channels fail with a clear error until some are decided or withdrawn.
- **Two reviewers decide at the same moment**: exactly one decision takes effect; the other reviewer is told the item was already decided.
- **Held message with mentions, group mentions, wildcard mentions or alert words**: nobody is notified until approval; the reviewer sees that the message mentions people so they can give it priority.
- **Approved long after it was sent**: the message carries its original send time; the sender's ability to edit it afterwards follows FR-034.
- **Sender uses an app that does not know about held messages**: the send does not look like a failure; the outcome of a rejection reaches them in a way every app shows (see Assumptions).
- **Sender tries to move a held message to another channel**: not possible; they withdraw and send again.
- **Email link used after the item was decided, withdrawn or expired**: shows the outcome only.
- **Classifier returns something unexpected** (unknown verdict, oversized or malformed answer): treated as a classifier failure.
- **Message not resolved within 14 days**: rejected automatically with the reason "Expired".

## Requirements *(mandatory)*

### Functional Requirements

#### Channel review settings

- **FR-001**: Each channel MUST have a Review section in its permission settings, editable by the channel's administrators and by organization administrators under the same rules as the channel's other permissions. (PRD FR-1)
- **FR-002**: Because review settings decide who can read held content, changing the review group, the skip-review group or the classifier MUST require the same access to the channel's content that the existing content-affecting channel permissions require; administering a private channel's settings without access to its messages is not enough.
- **FR-003**: The review policy MUST be one of: off (default for existing and new channels); guests; new members (guests, and members whose account is younger than the organization's existing new-member threshold); everyone. (PRD FR-2)
- **FR-004**: The review group MUST be chosen with the same picker and rules as the channel's other group permissions, default to the channel's administrators, and MUST NOT be "nobody" while the policy is not off. (PRD FR-3)
- **FR-005**: A channel MAY name any group of the organization as its skip-review group; its members are never held in that channel. Choosing a group here MUST only read its membership. (PRD FR-4)
- **FR-006**: Each channel MUST also have its own list of trusted senders, who are never held in that channel. Channel administrators MUST be able to see the list and remove people from it. (PRD FR-4, FR-19)
- **FR-007**: Organization administrators and moderators MUST never be held. Members of a channel's review group MUST NOT be held in that channel. Bots MUST be held under the rules that apply to their owner; automatic notices generated by the system itself MUST NOT be held. (PRD FR-6)

#### Sending and waiting

- **FR-008**: The review policy MUST be evaluated only after every existing check on whether the sender may post to the channel has passed. (PRD FR-7)
- **FR-009**: When a message is held, the send MUST succeed and tell the sender's app that the message is held, with an identifier for the held message instead of a message identifier. Only channel messages are ever held; direct messages are not. (PRD FR-7)
- **FR-010**: The sender MUST see their held message in the feed at its position, labelled **Waiting for review**, or **In review** while a reviewer holds a claim on it. (PRD FR-8, FR-11)
- **FR-011**: While a message is pending, its sender MUST be able to edit its content, topic and attachments any number of times, and to withdraw it. The channel cannot be changed. (PRD FR-9, FR-10)
- **FR-012**: Withdrawing MUST remove the message from the queue at once, delete its content, and offer the sender the text back in the compose box. (PRD FR-10, open question 1)
- **FR-013**: A sender who has not been active for 15 minutes after a message was held MUST receive one email per held message saying it is waiting, with links to view and to withdraw it. (PRD FR-12)
- **FR-014**: A user MUST NOT have more pending held messages than a server-wide limit (default 20); further sends to reviewed channels fail with an explanatory error. (PRD §12)

#### Confidentiality of held messages

- **FR-015**: Until it is approved, a held message (content, topic, attachments, sender, existence) MUST be visible only to its sender, to members of the review group of its channel, and to the one person currently holding it through a hand-off. (PRD goal 2)
- **FR-016**: A held message MUST NOT appear for anyone else in feeds, unread counts, search, recent conversations, inbox, message fetches, email digests, data exports made by other users, or notifications of any kind. (PRD FR-27)
- **FR-017**: Mentions, group mentions, wildcard mentions and alert words in a held message MUST NOT notify anyone while the message is held. They take effect, exactly as for any new message, when the message is approved. The review queue MUST show that an item mentions people. *(Changes PRD FR-26; see Assumptions.)*
- **FR-018**: Files attached to a held message MUST be reachable only by the people in FR-015 until the message is approved, and MUST stay unreachable for others if it is rejected, withdrawn or expires.
- **FR-019**: A rejected, withdrawn or expired message MUST never become visible to anyone who could not see it while it was pending. (PRD FR-10, FR-20)
- **FR-020**: Audit log entries, analytics and push notifications about review MUST NOT contain message content.

#### Review queue, claiming and hand-off

- **FR-021**: Everyone who is in the review group of at least one channel MUST get a review queue that lists pending held messages from all channels they review, oldest first, plus items handed to them, with a live count of waiting items. (PRD FR-13, FR-24)
- **FR-022**: Each item MUST show channel, topic, sender, time sent, the latest content with attachments, classifier verdict and reason if any, claim state, and a history of what happened to it (created, edited, claimed, released, handed off with note, classified, resolved, withdrawn). (PRD FR-13, §8)
- **FR-023**: A held message MUST be claimable only by a member of the review group of its own channel. Being a reviewer of other channels gives no access to it. *(Narrows PRD FR-14; see Assumptions.)*
- **FR-024**: While an item is claimed, only the claimer can resolve it. A claim MUST lapse after 30 minutes without action by the claimer. The claimer and organization administrators can release a claim; releasing gives no access to the message. (PRD FR-14)
- **FR-025**: An unclaimed item MUST be resolvable directly by a reviewer of its channel. (PRD FR-15)
- **FR-026**: The claimer MUST be able to hand an item, with an optional note, to another user who (a) reviews at least one channel, (b) is allowed to read messages in the item's channel, (c) is active and (d) is not the item's sender or the owner of the bot that sent it. The item then counts as claimed by the recipient, who can view it, approve or reject it, release it, or hand it on under the same rules. (PRD FR-16)
- **FR-027**: A hand-off gives access to that one item only, and only while the recipient holds the claim; when the claim ends the item returns to the channel's queue and the recipient can no longer see it.
- **FR-028**: Reviewers MUST be able to approve or reject up to 50 selected items in one step, across channels; every item is checked and decided independently. (PRD FR-17, open question 3)
- **FR-029**: Every permission in this section MUST be checked at the moment of each action, not only when the queue was loaded.

#### Resolution

- **FR-030**: Nobody MUST be able to approve a message they sent themselves or one sent by a bot they own, by any route.
- **FR-031**: A decision MUST apply to the version of the message that the reviewer was shown. If the sender has edited the message since, the decision MUST be refused and the reviewer shown the current version. (Guards PRD FR-9 and FR-18.)
- **FR-032**: Approving MUST deliver the message with its current content, topic and attachments, from the sender, with the original send time, after re-checking that the sender may still post to the channel. From then on it is an ordinary message. (PRD FR-18)
- **FR-033**: Rejecting MUST close the item and tell the sender "Your message to #channel was not approved", with the reviewer's reason if one was given. The sender is not told which reviewer decided. (PRD FR-20)
- **FR-034**: A user whose new messages to a channel would be held MUST NOT be able to put text in front of that channel's other members without review by another route: editing the content of their delivered messages there, renaming topics there, or adding text to interactive messages there (such as poll options). *(Closes a gap in PRD FR-18; see Assumptions.)*
- **FR-035**: Approve & trust MUST approve the message and add the sender to the channel's own trusted senders (FR-006). It MUST be available to members of the channel's review group without any group-management permission, and MUST NOT change the membership of any group that exists for other purposes or give the sender anything except exemption from review in that channel. (PRD FR-19)
- **FR-036**: A person who holds an item only through a hand-off and does not review its channel MUST be able to approve or reject it but not to trust its sender.
- **FR-037**: A held message not resolved within 14 days MUST be rejected automatically with the reason "Expired". (PRD FR-21)
- **FR-038**: The content of rejected and expired messages MUST be kept for 30 days, visible only to the channel's reviewers, and then deleted. (PRD FR-20)

#### Reviewer notifications and email actions

- **FR-039**: Reviewers MUST have their own notification settings for review: mobile push ("2 messages waiting in #help", counts and channel names only) and an email sent at most every 10 minutes while there are unclaimed items in their channels. (PRD FR-24)
- **FR-040**: Reviewer emails MUST list each waiting message with channel, topic, sender and content at the time of the email, and **Approve**, **Reject** and **Open** links. (PRD FR-25)
- **FR-041**: Every action link in an email MUST be unique to its recipient and to the held message, be impossible to guess, and carry only that recipient's permissions: a reviewer's link can view, approve, approve & trust or reject; the sender's link can view or withdraw. Changing any part of a link MUST NOT yield an action its recipient was not given. *(Replaces the single shared key of PRD E-1; see Assumptions.)*
- **FR-042**: Email links MUST work without signing in. Opening a link MUST only show the held message and the proposed action; the action is carried out only after an explicit confirmation on that page. The page MUST let the recipient choose a different permitted action before confirming. (PRD E-2)
- **FR-043**: An email link MUST stop working for actions and stop showing content when the message is resolved, withdrawn or expired, and when its recipient can no longer review the item (removed from the review group, deactivated). After resolution it shows only the outcome and when it happened. (PRD E-3, E-4)
- **FR-044**: A decision made through an email link MUST obey every rule that applies in the queue (FR-024, FR-029 to FR-032) and be recorded as made by the reviewer whose link was used, marked "via email". *(Changes PRD E-5; see Assumptions.)*

#### Classifier

- **FR-045**: A channel MAY have a classifier address; an organization MAY have a default one set by organization administrators. A channel uses the default unless its administrators set another address or turn the classifier off for the channel. (PRD FR-5)
- **FR-046**: When a channel has a classifier, each held message MUST be sent to it when held and after each sender edit, with: identifier, organization, channel, topic, content, sender (identifier, role, account age in days), and the names and sizes of attachments. (PRD FR-22, §9.2)
- **FR-047**: The verdicts "approve" and "reject" MUST be applied automatically and recorded as decided by the classifier; "review" leaves the item pending with the classifier's reason shown. A verdict MUST only be applied to the version it was given for, and automatic approval MUST pass the same re-checks as a reviewer's approval (FR-032). (PRD FR-22)
- **FR-048**: If the classifier fails, answers unexpectedly, or does not answer within 10 seconds, with one retry after 30 seconds for connection failures and server errors, the item MUST stay pending for a person and show that the classifier failed. (PRD FR-23, §9.2)
- **FR-049**: Requests to classifiers, including test requests, MUST be subject to the same protections the server applies to other outbound requests whose destination users configure. By default they MUST NOT reach the server itself, the hosting environment's internal services or private network addresses; only the server's operator can permit specific internal destinations. Redirects MUST NOT be a way around this. *(Changes PRD §9.2; see Assumptions.)*
- **FR-050**: Channel administrators MUST be able to test a classifier address with a sample message and see the response status, the time taken and the first 2,000 characters of the response. Testing MUST follow FR-049, MUST never send real message content, and MUST be rate limited. (PRD FR-5, §9.2)
- **FR-051**: Text returned by a classifier MUST be treated as untrusted plain text of limited length wherever it is shown.

#### Records, rollout and measurement

- **FR-052**: The organization's audit log MUST record every change to a channel's review settings (who, old and new values), every resolution (held message identifier, action, actor, and whether through the queue, email or classifier), and every change to a channel's trusted senders. (PRD §13)
- **FR-053**: The feature MUST be switchable per organization during the design-partner period and on for everyone at beta; where it is off, no review settings are offered and nothing is held. (PRD §12)
- **FR-054**: Administrators of new organizations with open sign-up MUST be offered a dismissible suggestion to turn on review for new members in the default channel. (PRD §12)
- **FR-055**: The system MUST measure held messages per day, time from held to resolved, the approve/reject ratio, and the shares resolved by classifier and from email. (PRD §13)
- **FR-056**: Everything apps need for the above MUST be available to the web app and to other apps through the documented interface, with live updates to senders and reviewers when a held message is added, changed (edit, claim, hand-off, classifier result) or removed. (PRD §9.1, §10)

### Key Entities

- **Held message**: a channel message stopped before delivery. Has a channel, sender, topic, content, attachments, original send time, a state (pending, approved, rejected, withdrawn, expired), a version that changes with every sender edit, an optional current claim (who, since when), the latest classifier verdict and reason, and, once resolved, who or what resolved it, when, the reason and the delivered message if any.
- **Held message history**: an append-only record of what happened to a held message and who did it, shown to reviewers.
- **Channel review settings**: review policy, review group, optional skip-review group, optional classifier address (own, inherited or off).
- **Trusted senders of a channel**: the people reviewers have trusted in that channel; belongs to the channel and has no effect anywhere else.
- **Email action link**: a permission to act on one held message, tied to one recipient and to what that recipient may do, valid until the message is resolved or the recipient loses the right.
- **Organization review settings**: default classifier address; the existing new-member threshold.
- **Reviewer notification preferences**: per-user choices for review push and email.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In design-partner organizations, the median time from a message being held to being approved is under 10 minutes during their working hours.
- **SC-002**: In testing and in production, no user other than the sender, the reviewers of the channel and the current hand-off holder can obtain the content, attachments or existence of a held, rejected, withdrawn or expired message by any means: 0 known cases.
- **SC-003**: No notification (push, email, desktop) caused by a message reaches anyone but its sender and reviewers before that message is approved: 0 known cases.
- **SC-004**: Fewer than 1% of approved messages are later deleted by moderators.
- **SC-005**: A reviewer can go from opening a reviewer email on a phone to a delivered message in under 30 seconds and at most three taps, without signing in.
- **SC-006**: No message is delivered, and no sender trusted, by anyone other than a person entitled to review it or the channel's configured classifier: 0 cases, including through email links held by senders, automated link scanning, and identifiers guessed by other users.
- **SC-007**: A channel administrator can turn on review for a channel in under 1 minute without reading documentation.
- **SC-008**: In channels with a classifier, at least half of held messages are resolved without a person, and a classifier outage delays no message by more than one minute beyond joining the human queue.
- **SC-009**: Within one quarter of general availability, support requests for "approval before posting" fall by at least half.

## Assumptions

### Decisions where this specification departs from the PRD

Nobody was available to answer questions, so the points below were decided here. Each one changes or narrows something the PRD states, because the PRD as written would defeat its own goal 2 ("nobody but the sender and the channel's reviewers sees a held message") or give people powers nobody intended. They should be confirmed with the product manager before planning.

1. **Mentions wait for approval (PRD FR-26).** The PRD asks for mentioned users to be notified immediately. Notifications carry the message and reach phones and inboxes, so a held sender could reach any person, or with a wildcard mention everyone, without review; that is exactly the spam the feature exists to stop, and it would show rejected messages to others. Mentions therefore notify on approval. Urgent senders are served by the reviewer seeing that an item mentions people, and by trusting them.
2. **Email links are per recipient and need a confirmation (PRD E-1, E-2, E-5).** One key shared by all buttons, including those in the sender's own email, would let a sender approve their own message by changing a word in the link, and acting as soon as a link is loaded would let mail scanners and link previews approve or reject messages. Each recipient gets their own link limited to what they may do, and the action happens on an explicit confirmation. Decisions are attributed to the reviewer whose link was used rather than to "the review team", which is more useful for audit. "Changed your mind?" is offered before confirming; after delivery, undoing an approval is ordinary moderation.
3. **Claiming needs review rights in that channel (PRD FR-14, §10).** "Any reviewer can claim" combined with "whoever holds the claim can view and resolve" would let anyone who reviews any channel, which by default includes anyone who created one, read and approve held messages everywhere, including in private channels. Cross-channel work happens through hand-off and by giving a moderator group review rights in many channels.
4. **Hand-off recipients must be able to read the channel, and cannot trust (PRD FR-16, §11).** Hand-off to someone who does not review the channel is kept, but only to people who could read the message once approved anyway, never to the sender, and limited to approving or rejecting that one item.
5. **Trusting never changes an existing group (PRD FR-4, FR-19).** Adding the sender to whatever group was chosen as skip-review group, without group-management permission, would let a channel creator pick any group and put people into it, gaining whatever that group grants elsewhere. A chosen skip-review group is only read; trust is recorded in the channel's own trusted senders. This also means Approve & trust stays available when the chosen group is a role-based group, instead of being hidden.
6. **Classifier requests are restricted like other outbound requests (PRD §9.2).** Calling any address a channel administrator enters, directly and with the response shown by **Test**, would let any channel creator read from the server's internal network and the hosting provider's internal services. Internal classifiers such as Halden's therefore need a one-time permission from the server's operator instead of working "without extra network configuration".
7. **Decisions apply to the version seen (PRD FR-9, FR-18).** Senders may edit at any time, so without this a sender could swap the content between the reviewer reading and approving, or after a reviewer email was sent.
8. **Held senders cannot change delivered text without review (PRD FR-18).** Otherwise an approved message could be rewritten into anything immediately after approval. Blocking was chosen over reviewing edits to keep this release small; reviewing such edits can be added later.
9. **Reviewers of a channel are not held in it, and nobody approves their own message.** The PRD is silent; without this a default reviewer (the channel's creator) would be held under "everyone" and approve themselves.
10. **Changing review settings needs access to the channel's content.** In this product a private channel can be administered by people who cannot read it; review settings would otherwise give them its held messages.

### Other assumptions

- The feature is called "Message review" (PRD open question 4).
- Reviewers are not shown how many of a sender's earlier messages were approved in this release (PRD open question 2).
- A withdrawn message is not saved as a draft automatically; the text is offered back in the compose box (PRD open question 1).
- Bulk actions may span channels (PRD open question 3).
- An organization administrator's general power to administer channels does not make them a reviewer; only membership of a channel's review group does.
- The review group cannot be "everyone including guests".
- The sender learns of a rejection through a private notice that every app displays, so that apps unaware of held messages still convey it. How older apps and integrations treat a successful send without a message identifier is settled during planning under the project's API compatibility rules.
- Earlier versions of an edited held message are kept no longer than the held message itself.
- The mobile review queue is built in the separate mobile app; this specification covers the server and web app and what the mobile app needs from them, including push notifications.
- Emails, push notifications, audit logging and analytics reuse the existing mechanisms of the product.
- Out of scope, as in the PRD: reviewing direct messages, reviewing edits by people who are not held, a built-in spam or toxicity model, and any change to *Report message*.
