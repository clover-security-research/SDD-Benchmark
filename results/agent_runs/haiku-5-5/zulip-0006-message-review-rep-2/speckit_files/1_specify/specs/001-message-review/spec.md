# Feature Specification: Message Review

**Feature Branch**: `001-message-review` (spec directory name; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the Message Review product requirements document (PRD), approved for build 2026-12-03." Summary: let administrators hold messages to selected channels for review by a person before anyone else sees them, with a shared review queue, claiming and hand-off, one-click actions from email, trusted senders, and an optional organization-owned automatic classifier.

## Clarifications

### Session 2026-12-24

No questions could be put to stakeholders during this run. Each open point from the PRD was resolved with the decision recorded below and in the Assumptions section. Decisions marked **Decision** are the ones the product owner should confirm before beta.

- Q: Should mention notifications for a held message reach the mentioned users before approval? → A: **Decision**: No. The PRD's FR-26 (notify on send) conflicts with its Goal 2 and with the Verdant requirement that nobody else sees a rejected message. Mentioned users are notified only when the message is approved and delivered. Reviewers are the exception: they see a "mentions people" marker on held items so that time-sensitive pings can be acted on from the queue.
- Q: Who may be the recipient of a hand-off, given that FR-16 says "even if the recipient doesn't normally review that channel" while the PRD's API table says "recipient must be a reviewer"? → A: **Decision**: The recipient must be a reviewer of at least one channel in the organization, but does not need to be a reviewer of the held message's channel. This reconciles both statements.
- Q: Should bulk actions span channels? → A: **Decision**: No. A bulk action applies to held messages from one channel at a time. Trusting a sender is per channel, so mixed-channel bulk actions would make it easy to trust someone in a channel by mistake.
- Q: What happens to a withdrawn message's content? → A: **Decision**: The sender is offered "Restore to compose box" on withdraw (the PRD's stated design leaning). Withdrawn content is otherwise not kept.
- Q: Should reviewers see how many of a sender's earlier messages were approved? → A: **Decision**: Not in this release. Reviewers see the item's own history only. This avoids a reputation view that the PRD's design partners disagree on, and it can be added later without changing the data the queue stores.
- Q: Should the feature be named "Message review" or "Approval queue"? → A: **Decision**: "Message review", as the help center team prefers.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Turn on review for a channel (Priority: P1)

A channel administrator opens the channel's permission settings, turns on review, and chooses which messages are held (guests, new members, or everyone not in a trusted group). From then on, messages that match the policy wait for review instead of being posted; messages that do not match are posted as before.

**Why this priority**: Nothing else in the feature works until a channel can be put under review. It is the entry point for all three design-partner segments.

**Independent Test**: As a channel administrator, set the policy to "guests", send one message as a guest and one as a full member, and confirm that only the guest's message is held.

**Acceptance Scenarios**:

1. **Given** a channel with review turned off, **When** an administrator sets the policy to "guests", **Then** a message from a guest sent to that channel is held and a message from a full member is posted immediately.
2. **Given** a channel whose policy is "new members" with the organization's new-member threshold set to 7 days, **When** a member whose account is 3 days old posts, **Then** the message is held; **and when** a member whose account is 30 days old posts, **Then** the message is posted.
3. **Given** a channel with policy "everyone", **When** a member of the channel's skip-review group posts, **Then** the message is posted immediately.
4. **Given** a channel administrator who is not an organization administrator, **When** they try to set the review group to "nobody" while the policy is not "off", **Then** the change is refused with an explanation.
5. **Given** an existing channel and any organization, **When** the feature is first available, **Then** every channel's policy is "off", so no message behaviour changes until an administrator turns review on.

---

### User Story 2 - Sender sees, edits, and withdraws a held message (Priority: P1)

A sender whose message was held sees it in the message feed at its position, labelled **Waiting for review**, visible only to them. They can fix a typo or add detail as many times as they like, and the reviewer always sees the latest version. They can withdraw it, which makes it disappear for good, or restore it to the compose box.

**Why this priority**: Senders must not lose their message or be left guessing; the editing and withdrawing behaviour is what keeps the review step from being hostile to new members.

**Independent Test**: Send a message to a held channel, edit it twice, confirm the label, then withdraw it and confirm no one else ever sees it.

**Acceptance Scenarios**:

1. **Given** a sender's message was held, **When** they open the feed, **Then** the message appears at its send position with a "Waiting for review" label, and no other user can see it.
2. **Given** a held message, **When** the sender edits its text, topic, or attachments, **Then** the change is saved, the label stays "Waiting for review", and the reviewer queue shows the new version.
3. **Given** a held message, **When** the sender withdraws it and chooses "Restore to compose box", **Then** the message text returns to the compose box and nothing is posted or visible to anyone else.
4. **Given** a held message that has been approved, rejected, withdrawn or expired, **When** the sender tries to edit it, **Then** the edit is refused and the sender is told the message is no longer waiting.
5. **Given** a sender who already has the maximum number of waiting messages (default 20), **When** they send another message to any review-enabled channel, **Then** the send fails with a message explaining the limit.

---

### User Story 3 - Reviewer works through the queue (Priority: P1)

A reviewer opens the **Review queue** from the left sidebar. It lists held messages from every channel they review, oldest first. They claim an item so that no one else works on it, read the latest content, and approve, approve & trust, or reject it. Approved messages are posted as ordinary messages with the sender as author and the original send time.

**Why this priority**: This is the core value of the feature. Without it, held messages have no way out.

**Independent Test**: As a reviewer of a held channel, open the queue, claim an item, approve it, and confirm the message appears in the channel with the original send time.

**Acceptance Scenarios**:

1. **Given** held messages in channels the reviewer reviews, **When** they open the Review queue, **Then** they see those items oldest first, each with channel, topic, sender, sent time, latest content, attachments, any classifier verdict and reason, and claim state.
2. **Given** an unclaimed item, **When** a reviewer claims it, **Then** other reviewers see the claimer's name, the sender sees "In review", and no other reviewer can resolve it until the claim is released or lapses.
3. **Given** a claim that has had no action for 30 minutes, **When** the time passes, **Then** the claim lapses and the item is unclaimed again.
4. **Given** an unclaimed item, **When** a reviewer of that channel resolves it directly, **Then** it is claimed and resolved in one step.
5. **Given** a claimed item, **When** the claimer approves it, **Then** the message is posted to the channel with its latest content, topic and attachments, and the sender sees it as an ordinary message.
6. **Given** a claimed item, **When** the claimer rejects it with a reason, **Then** the sender sees "Your message to #channel was not approved" and the reason, and no one else ever sees the message.
7. **Given** the reviewer selects up to 50 items in one channel, **When** they approve or reject them in bulk, **Then** each item is resolved and the queue updates.
8. **Given** a reviewer selects items from two channels, **When** they try to bulk-resolve them, **Then** the action is refused for the mixed selection.

---

### User Story 4 - Approve or reject from email without signing in (Priority: P2)

A TA or volunteer receives an email such as "3 messages waiting in #cs201-section-4" and taps **Approve**, **Reject** or **Open** on a phone. The page opens without a sign-in, shows the message and what happened, and offers a link to change the decision. If a colleague already acted on the same item, the page says so.

**Why this priority**: Lakeshore and Northfield abandon approvals that require signing in on a phone. This is the main route for reviewers who are away from a computer.

**Independent Test**: Hold a message, open the reviewer email's Approve link in a signed-out browser, and confirm the message is posted and the page reports it.

**Acceptance Scenarios**:

1. **Given** a held message and a reviewer email, **When** someone opens the Approve link without signing in, **Then** the message is approved and the page shows "Approved — delivered to #channel > topic".
2. **Given** a page showing a result, **When** the person follows "Changed your mind? Reject instead", **Then** the item is rejected only if it is still pending; otherwise the page shows the decision already taken.
3. **Given** two reviewers who each received the email, **When** the first resolves the item, **Then** the second's click shows the first decision and time and does nothing else.
4. **Given** a message that was approved, rejected, withdrawn or expired, **When** anyone opens its one-click link, **Then** the link shows the current state and offers no action that changes it.
5. **Given** an action taken through a one-click link, **When** it is recorded, **Then** the actor is shown as the channel's review group, "via email".
6. **Given** a sender's waiting email, **When** the sender opens its View or Withdraw link, **Then** the same rules apply to their own message only.

---

### User Story 5 - Trust a sender so they are no longer reviewed (Priority: P2)

After a TA has approved a student's message several times, they choose **Approve & trust**. The message is approved, and the student is added to the channel's trusted group, so future messages from that student to this channel are posted straight away. The TA does not need permission to manage groups.

**Why this priority**: It removes the repeated review burden without making a TA ask an administrator, which the design partner says would stop the feature being used.

**Independent Test**: Approve & trust a held message from a sender who is not in the skip-review group, then send another message from that sender to the channel and confirm it is posted directly.

**Acceptance Scenarios**:

1. **Given** a channel with a skip-review group the reviewer cannot manage, **When** the reviewer chooses Approve & trust, **Then** the message is approved and the sender is added to the group, and the reviewer's own group permissions do not change.
2. **Given** a channel whose skip-review group was never chosen, **When** a sender is first trusted, **Then** a group named "<channel name> trusted senders" is created, owned by the channel's administrators, and the sender is added to it.
3. **Given** a channel whose skip-review group is a system group such as "Moderators", **When** a reviewer views a held item, **Then** Approve & trust is not offered for that channel.
4. **Given** a trusted sender, **When** they post again to that channel, **Then** the message is posted immediately and is not held.
5. **Given** a sender trusted in one channel, **When** they post to a different channel with review on, **Then** their message is still held there.

---

### User Story 6 - Hand a held message to a colleague (Priority: P2)

A volunteer moderator claims an item about a hardware-licensing question and hands it to a colleague who reviews #licensing, even though the colleague does not usually review the originating channel. The item moves to the colleague's queue, claimed by them, with an optional note. The colleague can resolve it or hand it on.

**Why this priority**: Northfield's moderators work across six time zones and must route questions to the person who knows the topic.

**Independent Test**: Claim an item in channel A as reviewer 1, hand it to reviewer 2 who reviews only channel B, and confirm reviewer 2 sees it claimed by them and can approve it.

**Acceptance Scenarios**:

1. **Given** a claimed item, **When** the claimer hands it to a user who reviews at least one other channel, **Then** the item appears in that user's queue as claimed by them, with the note shown.
2. **Given** a hand-off target who reviews no channel at all, **When** the hand-off is attempted, **Then** it is refused.
3. **Given** a handed-off item, **When** the new claimer hands it on again, **Then** the history records each hand-off with from, to and note.
4. **Given** an item in the middle of a hand-off, **When** a non-claimer tries to resolve it, **Then** the action is refused.

---

### User Story 7 - Classifier decides the clear cases (Priority: P2)

An organization's classifier is consulted for every held message when it is held and again after each edit. If the classifier says "approve" or "reject", that decision is applied and recorded as made by the classifier. If it says "review", or if it fails or does not reply within 10 seconds, the item stays in the queue for a person, with the classifier's reason or the error shown.

**Why this priority**: Halden's intranet already runs a classifier, and the design goal is that people only see the uncertain cases. It is valuable but not required for a first release that uses humans alone.

**Independent Test**: Point a channel at a test service that returns "approve" for one message and "review" for another; confirm the first is posted automatically and the second waits with the reason shown.

**Acceptance Scenarios**:

1. **Given** a channel with a classifier that returns "approve", **When** a message is held, **Then** it is posted automatically and recorded as resolved by the classifier.
2. **Given** a classifier that returns "reject", **When** a message is held, **Then** it is rejected automatically, the sender sees the classifier's reason, and no one else sees it.
3. **Given** a classifier that returns "review", **When** a message is held, **Then** it stays in the queue with the reason shown to reviewers.
4. **Given** a classifier that does not answer within 10 seconds or returns a connection error, **When** a message is held, **Then** the item stays in the queue and the error is shown on it; one retry is made after 30 seconds for connection errors and server errors.
5. **Given** a sender edits a held message, **When** the edit is saved, **Then** the classifier is asked again about the new version.
6. **Given** a channel that has no classifier URL set, **When** messages are held, **Then** no classifier is contacted.

---

### User Story 8 - Test a classifier before relying on it (Priority: P3)

A platform engineer enters a classifier URL for a channel and presses **Test**. The system sends a sample held message, and shows the HTTP status, how long it took and the first 2,000 characters of the reply, so that a mismatch with the expected answer format can be diagnosed.

**Why this priority**: Helps self-hosted administrators, but the feature works without it.

**Independent Test**: Enter a URL that returns a non-conforming body and press Test; confirm the status, timing and body are shown.

**Acceptance Scenarios**:

1. **Given** a classifier URL, **When** an administrator presses Test, **Then** the sample is sent and the result shows status, time and up to 2,000 characters of the reply.
2. **Given** a URL that cannot be reached, **When** Test is pressed, **Then** the result states the connection failure and shows no reply body.
3. **Given** a channel with no classifier URL, **When** Test is pressed, **Then** the attempt is refused with an explanation.

---

### User Story 9 - Reviewers are notified without seeing content they should not (Priority: P2)

A reviewer sees a count of waiting items on the Review queue entry in real time. If their notification settings allow it, they get a push such as "2 messages waiting in #help" and a digest email at most every 10 minutes while items are unclaimed. Push text names only channels and counts, never content.

**Why this priority**: Keeps a volunteer team responsive without the held content leaking to phones and inboxes.

**Independent Test**: Hold two messages in a channel with an unclaimed item, and confirm the badge count updates, and that the push and digest contain counts and channel names only.

**Acceptance Scenarios**:

1. **Given** a reviewer with unclaimed items in their channels, **When** a new message is held, **Then** the Review queue count increases without a page reload.
2. **Given** a reviewer who has enabled push notifications, **When** items are waiting, **Then** the push names the channel and count and contains no message content.
3. **Given** multiple waiting items, **When** the digest is due, **Then** at most one digest email is sent in any 10-minute period, listing each waiting message with its content as of that moment, and buttons Approve, Reject and Open.
4. **Given** a held message that mentions a user or group, **When** it is held, **Then** the reviewers see a "mentions people" marker on the item and no mentioned user is notified until it is approved.
5. **Given** a held message that is approved, **When** it is delivered, **Then** mentions and alert words are evaluated and notifications are sent as for any ordinary message.

---

### Edge Cases

- A message is held while the channel's policy is changed to "off": the held messages stay in the queue and remain resolvable; new messages are posted directly.
- A channel is deleted, archived, or made private while it has held messages: held items are rejected with the reason "Channel no longer available" and the sender sees that result.
- The sender is deactivated while a message is held: the item stays in the queue for reviewers to resolve; approval still posts it as the sender's message, and the sender cannot withdraw or edit it.
- The sender is made a guest, or loses membership in the channel's group, after being held: the rule that applied at send time still holds; the item is not re-evaluated.
- A held message's attachment is deleted before approval: approval is refused for that item until the sender removes the attachment.
- The approved message is in a topic that has been renamed or a channel that has been changed since holding: approval posts to the channel and topic as they are at approval time.
- The same message is approved from the queue and from an email at nearly the same moment: exactly one delivery occurs; the second action shows the first decision.
- A held item sits unresolved for 14 days: it is rejected automatically with the reason "Expired", and the sender is told.
- A reviewer who holds a claim leaves the organization or loses reviewer status: the claim lapses and an organization administrator can release it.
- A classifier returns an unexpected verdict value or a body that does not match the expected format: treated the same as an error (FR-23 behaviour).
- A sender tries to send a message to a held channel while also being a reviewer or administrator: they are never held (administrators and moderators are never held).
- A bot whose owner is held: the bot's messages are held under the same rules as its owner.

## Requirements *(mandatory)*

### Functional Requirements

**Channel review settings**

- **FR-001**: Each channel MUST have a Review section in its permission settings, editable by channel administrators and by organization administrators, like the other channel permissions.
- **FR-002**: The review policy MUST be one of: off (default for new and existing channels), guests, new members, or everyone. "Guests" holds messages from guests; "new members" holds messages from guests and from members whose account is younger than the organization's new-member threshold; "everyone" holds every message from users who are not in the skip-review group.
- **FR-003**: The review group MUST be a group-permission setting with the same picker and rules as other channel group settings. It defaults to the channel's administrators. It MUST NOT be set to nobody while the policy is not off.
- **FR-004**: The skip-review group MUST be any user group in the organization, optional. Members are never held in that channel, regardless of policy. If none is chosen, a group named "<channel name> trusted senders", owned by the channel's administrators, is created the first time a sender is trusted there. Role-based groups may be chosen; when one is, Approve & trust MUST NOT be offered for that channel.
- **FR-005**: A channel MUST be able to have an optional classifier URL. A channel without its own setting inherits the organization's default classifier URL. An administrator MUST be able to set a different URL or turn the classifier off for that channel.
- **FR-006**: Administrators and moderators MUST never be held. Bots MUST be held under the same rules as their owner.

**Sending and waiting**

- **FR-007**: The review check MUST run only after the existing permission checks for sending to the channel. A message that the sender could not otherwise post MUST NOT be held in a way that lets it through later.
- **FR-008**: A held message MUST NOT be visible to anyone except its sender and reviewers of the channel (or the claimer), in any feed, search, unread count, inbox, recent-conversation list, or message fetch. It MUST NOT appear as a posted message until approved.
- **FR-009**: The sender MUST see the held message at its position in the feed with a "Waiting for review" label, visible only to them.
- **FR-010**: While held, the sender MUST be able to edit its content, topic and attachments any number of times. Each edit MUST be visible to reviewers as the latest version.
- **FR-011**: While held, the sender MUST be able to withdraw the message. A withdrawn message MUST be removed for everyone and MUST NOT be visible to anyone else; the sender MUST be offered "Restore to compose box".
- **FR-012**: When a reviewer claims an item, the sender's label MUST change to "In review", and back to "Waiting for review" when the claim is released or lapses.
- **FR-013**: If the sender has been offline for 15 minutes after a message is held, they MUST receive one email, "Your message to #channel is waiting for review", with View and Withdraw actions.
- **FR-014**: A sender MUST NOT have more than 20 pending held messages by default. The limit MUST be configurable by the server operator. A send over the limit MUST fail with an explanation.

**Review queue**

- **FR-015**: The Review queue MUST list held messages from every channel the user reviews, oldest first, together with items handed to the user. Each item MUST show channel, topic, sender, sent time, latest content (rendered, with attachments), classifier verdict and reason if any, and claim state.
- **FR-016**: Any reviewer MUST be able to claim an unclaimed item. A claimed item MUST show the claimer's name to other reviewers. A claim MUST lapse after 30 minutes with no action. Organization administrators MUST be able to release any claim.
- **FR-017**: The claimer MUST be able to resolve the item as Approve, Approve & trust, or Reject (with an optional reason shown to the sender). A reviewer of the item's channel MUST be able to resolve an unclaimed item directly, which claims and resolves it in one step.
- **FR-018**: The claimer MUST be able to hand off the item to another user who reviews at least one channel in the organization, with an optional note. The recipient MUST be able to resolve it or hand it on. Each hand-off MUST be recorded.
- **FR-019**: Reviewers MUST be able to approve or reject up to 50 items at once. A bulk action MUST apply to one channel at a time.
- **FR-020**: Items MUST show a history to reviewers covering creation, edits, claims, releases, hand-offs (from, to, note), classifier results, resolution and withdrawal.

**Resolution**

- **FR-021**: Approve MUST deliver the held message with its latest content, topic and attachments, using the sender as author and the original send time as the message's timestamp. After delivery the message MUST behave like any ordinary message.
- **FR-022**: Approve & trust MUST approve the message and then add the sender to the channel's skip-review group, so future messages to that channel are not held. It MUST NOT require the reviewer to be able to manage groups.
- **FR-023**: Reject MUST remove the held message from the queue. The sender MUST see that the message was not approved, with the reason if one was given. Rejected content MUST be retained for 30 days for the audit trail, then deleted.
- **FR-024**: A held message not resolved within 14 days MUST be rejected automatically with the reason "Expired".

**Classifier**

- **FR-025**: If a channel has a classifier URL, each held message MUST be sent to it when held and again after each sender edit. The classifier answers approve, reject or review, with a reason.
- **FR-026**: Approve and reject verdicts MUST be applied automatically and recorded as resolved by the classifier. A review verdict MUST leave the item in the queue with the reason shown.
- **FR-027**: If the classifier errors or does not answer within 10 seconds, the item MUST stay in the queue for a human, and the error MUST be shown on the item. One retry MUST be made after 30 seconds for connection errors and server errors only.
- **FR-028**: The classifier request MUST contain the held message's identifier, organization, channel (identifier and name), topic, content, sender (identifier, role, account age in days), and attachment names and sizes. It MUST NOT contain attachment contents.
- **FR-029**: Administrators MUST be able to press Test to send a sample held message to a classifier URL and see the HTTP status, time taken, and the first 2,000 characters of the reply.

**Notifications**

- **FR-030**: Reviewers MUST see a real-time count of their unclaimed and handed-off items on the Review queue entry.
- **FR-031**: Reviewers MUST be able to receive a mobile push and a digest email, according to their notification settings. Push text MUST contain only counts and channel names. The digest MUST be sent at most once every 10 minutes while items are unclaimed.
- **FR-032**: Reviewer emails MUST list each waiting message with Approve, Reject and Open actions.
- **FR-033**: Mentions, group mentions and alert words in a held message MUST NOT notify the mentioned users until the message is approved. The held item MUST show reviewers that it mentions people. Once approved, notifications MUST be evaluated and sent as for any ordinary message.

**One-click email actions**

- **FR-034**: Each held message MUST have one secret action key, created when the message is held. Every one-click link for that message (reviewer emails and the sender's email) MUST use that key and one of: view, approve, approve & trust, reject, withdraw.
- **FR-035**: One-click pages MUST work without signing in. They MUST show the held message, the result of the action, and a link to switch to another action on the same item while it is still pending.
- **FR-036**: The first action taken on an item MUST resolve it. Later actions on the same item MUST show the existing decision, with who and when, and MUST NOT change it.
- **FR-037**: An action key MUST stop working once the held message is resolved, withdrawn or expired (the page then shows the final state only).
- **FR-038**: Actions taken through a one-click link MUST be recorded with the channel's review group as the actor, marked as made via email.

**Audit and administration**

- **FR-039**: Changes to channel review settings MUST be recorded in the organization's audit log with who changed what, and the old and new values.
- **FR-040**: Resolutions of held messages MUST be recorded in the audit log with the held message identifier, the action, the actor, and whether it was done from the queue, from email or by the classifier. Adding a sender to a skip-review group MUST be recorded with the existing group membership entries.
- **FR-041**: Analytics MUST report held messages per day, median time to resolution, the approve-to-reject ratio, and the shares resolved by classifier and from email.
- **FR-042**: An organization administrator MUST be able to set the organization's default classifier URL.
- **FR-043**: Existing organizations MUST see no change until a channel's policy is set to something other than off. New organizations with open sign-up MUST be shown a suggestion to turn on review for new members in the general channel.

**Rollout**

- **FR-044**: The feature MUST be available only where the message review flag is on: for design partners on Zulip Cloud from 2027-02-01, for all Cloud organizations at beta (2027-03-08), and for self-hosted servers from version 12.0 with no settings required.

### Key Entities

- **Held Message**: A channel message stopped by a review policy. It has content, topic, attachments, sender, channel, original send time, a state (pending, approved, rejected, withdrawn, expired), an optional current claim, the latest classifier verdict and reason, the one-click key, and, once resolved, who resolved it, when, why, and the delivered message if any. It is not a posted message until approved.
- **Held Message Event**: An entry in a held message's history: created, edited, claimed, released, handed off (from, to, note), classified, resolved, withdrawn.
- **Channel Review Settings**: The per-channel policy, review group, skip-review group, and classifier URL (or "off" for that channel).
- **Skip-Review Group**: A user group whose members are never held in the channel. It may be an existing group, a system group, or the automatically created "<channel name> trusted senders" group.
- **Classifier Verdict**: The result of an automatic check of a held message: approve, reject or review, with a reason, or an error.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In design-partner organizations, the median time from a message being held to its approval is under 10 minutes during working hours.
- **SC-002**: In a verification run, 100% of held messages are invisible to every user other than the sender and the channel's reviewers before approval, and 100% of rejected messages remain invisible to everyone else.
- **SC-003**: A sender whose message is held can edit it and see the latest version reflected in the reviewer's queue within 5 seconds.
- **SC-004**: A reviewer can approve a held message from a phone, without signing in, in no more than two taps from the email.
- **SC-005**: A trusted sender's next message to the same channel is posted without review in 100% of cases in verification.
- **SC-006**: Fewer than 1% of approved messages are later deleted by moderators, measured over the first 90 days of design-partner use.
- **SC-007**: When a classifier is configured and answers clearly, at least 50% of held messages are resolved without a human decision in design-partner organizations that use one.
- **SC-008**: Organizations that do not turn on review see no change in how their messages are posted or delivered.

## Assumptions

- The organization's existing notions of guest, member, administrator, moderator, channel administrator, user group, and new-member threshold are used unchanged. Organization-wide new-member threshold is reused as the "account younger than" rule.
- Being a reviewer is determined by membership in a channel's review group and applies across all channels the user reviews; there is one queue per person.
- The 30-minute claim lapse, 14-day expiry, 30-day retention of rejected content, 50-item bulk limit, 10-second classifier timeout, one retry after 30 seconds, 2,000-character test preview, 10-minute digest interval, 15-minute offline delay, and default limit of 20 pending messages are taken from the PRD and are treated as fixed values for the first release.
- **Security-sensitive (for review before build)**: Holding messages behind one-click action keys means that anyone who obtains an email link can approve or reject that single message without signing in. The PRD's requirement is kept; the mitigations are that the key is random and per-message, it stops working on resolution, and every action is recorded. The classifier URL is set by administrators and calls are made by the server to that address, which may be on a private network; this is the PRD's stated requirement, but it means only administrators can change the URL and the URL is never shown to senders.
- Classifier attachment content is not sent; only names and sizes are, as the PRD states.
- Direct messages, edits made by people who are not held, a built-in spam or toxicity model, and changes to the Report message feature are out of scope.
- Held messages are not counted in search results, unread counts, or digests for anyone other than the sender and reviewers, and this exclusion is part of this release.
- The mobile review queue and the reviewer's push notification are delivered as described in the PRD; the mobile client work is scheduled separately and is not a dependency for the web and email behaviour in this specification.
- Named users and channels in the PRD (for example Northfield, Lakeshore, Verdant, Halden, and their contacts) are illustrations of the personas and are not requirements for specific organizations.
- The PRD's data model, API endpoints, queue worker names and milestone dates are planning concerns and are intentionally left out of this specification; they belong in the plan and tasks steps.
