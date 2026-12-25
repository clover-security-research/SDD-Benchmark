# Feature Specification: Message Review

**Feature Branch**: `001-message-review`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Message Review: let new voices in without letting spam, mistakes and abuse in with them. Channels can require that messages from some senders are reviewed by a person before anyone else sees them; reviewers work one shared queue, can claim, hand off, approve, approve & trust, or reject; they can act from email; organizations can plug in their own classifier." (Full PRD, approved at design review 2026-12-03, supplied with the request.)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Hold messages for review and decide on them (Priority: P1)

A community lead turns on review for #help with the policy "new members". A new member posts a question. Instead of being delivered, the message is held: the sender sees it in the conversation marked **Waiting for review**, and nobody else in the channel sees or is notified about it. A reviewer of the channel opens the **Review queue**, reads the message, and approves it (it is delivered as an ordinary message) or rejects it with an optional reason (the sender is told, and nobody else ever sees it).

**Why this priority**: This is the feature. Everything else speeds up or extends this loop. On its own it replaces "stop people posting" and "clean up afterwards" with "let them post, look first".

**Independent Test**: Turn on review for one channel, send a message as a user the policy covers, confirm that no other user can find it or is notified, then approve it as a reviewer and confirm it is delivered; repeat with a rejection and confirm it is never visible to anyone else.

**Acceptance Scenarios**:

1. **Given** a channel with review off, **When** a channel administrator opens the channel's permission settings, **Then** they see a Review section where they can choose a review policy (off, guests, new members, everyone), the review group, and the skip-review group.
2. **Given** a channel whose policy is "new members" and an organization whose new-member threshold is 7 days, **When** a member whose account is 3 days old sends a message, **Then** the message is held, the sender is told it is held, and no message is delivered to the channel.
3. **Given** the same channel, **When** a member whose account is 30 days old, a moderator, an administrator, a member of the skip-review group, or a member of the channel's review group sends a message, **Then** it is delivered normally.
4. **Given** a held message, **When** any user other than the sender and the people allowed to review it looks at the channel, searches, opens Inbox or Recent conversations, fetches messages, or checks unread counts, **Then** nothing about the held message (content, topic, sender, existence) is shown, and they receive no notification of any kind about it.
5. **Given** a held message, **When** a reviewer of the channel approves it, **Then** it is delivered to the channel with the original sender as sender and the original send time, and from then on behaves as an ordinary message.
6. **Given** a held message, **When** a reviewer rejects it with the reason "Please ask in #licensing", **Then** the sender sees "Your message to #help was not approved" with that reason, and the message is never delivered.
7. **Given** a user who is not allowed to post in the channel at all, **When** they send a message, **Then** they get the same error as today and nothing is held.
8. **Given** a user who is not a channel administrator or organization administrator, **When** they try to change the channel's review settings, **Then** the change is refused.

---

### User Story 2 - Sender waits, edits, or withdraws (Priority: P1)

A sender whose message is held sees it at its position in the conversation with a **Waiting for review** label. They can fix a typo, change the topic, add an attachment, or withdraw the message, without starting over. When a reviewer picks it up, the label changes to **In review**. If they have gone offline, one email tells them their message is waiting.

**Why this priority**: Without a clear waiting state, held senders think their message was lost and re-send or leave. In the pilot, 31% of held messages were edited before review.

**Independent Test**: Send a held message, edit it and confirm the reviewer's queue shows the new version; withdraw another and confirm it disappears for everyone.

**Acceptance Scenarios**:

1. **Given** a held message, **When** its sender views the conversation, **Then** they see the message with the label "Waiting for review", and no other user sees it.
2. **Given** a pending held message, **When** the sender edits its content, topic or attachments, **Then** the edit is checked by the same rules as a new message, and the Review queue shows the new version without a reload.
3. **Given** a pending held message, **When** the sender withdraws it, **Then** it disappears from the sender's view and from the Review queue, its content is deleted, and the sender is offered "Restore to compose box".
4. **Given** a pending held message, **When** a reviewer claims it, **Then** the sender's label changes to "In review"; **When** the claim is released or lapses, **Then** it returns to "Waiting for review".
5. **Given** a held message whose sender has been offline for 15 minutes since it was held, **When** that time passes, **Then** the sender receives exactly one email saying the message is waiting, with View and Withdraw buttons.
6. **Given** a held message that has been approved, rejected, withdrawn or expired, **When** the sender tries to edit or withdraw it, **Then** the request is refused with a message saying what happened to it.
7. **Given** a sender who already has the maximum number of pending held messages (20 by default), **When** they send another message that would be held, **Then** they get a clear error and nothing is stored.
8. **Given** a pending held message, **When** the sender views it, **Then** they do not see reviewer names, hand-off notes, the item's history, or classifier results.

---

### User Story 3 - Reviewers share one queue: claim, hand off, bulk actions (Priority: P2)

A volunteer moderator who reviews several channels opens one Review queue that lists everything waiting in all of them, oldest first, with a live count in the left sidebar. They claim an item so nobody else works on it. When they are unsure, they hand it to a colleague who knows the topic, with a note. On a busy morning they select several items and approve or reject them together.

**Why this priority**: Review teams are volunteers and TAs spread across time zones; without claims and hand-off they duplicate work or leave hard items unanswered. The feature works without this, but slowly.

**Independent Test**: With two reviewers and several held messages in two channels, confirm both see one combined queue, that a claimed item cannot be resolved by the other reviewer, that a hand-off moves the item, and that a bulk approve delivers every selected item.

**Acceptance Scenarios**:

1. **Given** a user who is in the review group of at least one channel, **When** they open the app, **Then** they see a Review queue entry in the left sidebar with a count of waiting items that updates live; users who review nothing do not see the entry.
2. **Given** held messages in three channels the user reviews, **When** they open the queue, **Then** all are listed oldest first, each with channel, topic, sender, send time, current content with attachments, classifier result if any, and claim state.
3. **Given** an unclaimed item, **When** a reviewer of its channel claims it, **Then** other reviewers see who holds it and cannot resolve it while the claim lasts.
4. **Given** two reviewers who try to claim or resolve the same item at the same moment, **When** both requests arrive, **Then** exactly one succeeds and the other is told who got there first.
5. **Given** a claimed item with no action for 30 minutes, **When** that time passes, **Then** the claim lapses and the item is unclaimed again.
6. **Given** a claimed item, **When** the claimer hands it to an eligible colleague with a note, **Then** it appears in that colleague's queue as claimed by them, with the note, and the hand-off is recorded in the item's history.
7. **Given** an item handed to a reviewer who does not review that channel, **When** they open it, **Then** they can approve it, reject it, release it or hand it on, but cannot use Approve & trust; **When** the claim ends for any reason, **Then** they can no longer see the item.
8. **Given** up to 50 selected items, **When** a reviewer bulk-approves or bulk-rejects them, **Then** each item the reviewer is allowed to resolve is resolved, and each one that could not be (claimed by someone else, already resolved, edited since it was shown) is reported individually.
9. **Given** an item, **When** a reviewer opens its History, **Then** they see every step: held, edited, claimed, released, handed off (from, to, note), classified, resolved.
10. **Given** a claimed item, **When** an organization administrator releases the claim, **Then** the item is unclaimed; this does not by itself show the administrator the item's content.

---

### User Story 4 - Approve & trust (Priority: P2)

A TA who has approved the same student several times chooses **Approve & trust**. The message is delivered and the student is no longer reviewed in that channel. The TA does not need to visit group settings or ask an administrator.

**Why this priority**: Without it the queue grows forever with messages from people already known to be fine, and reviewers burn out.

**Independent Test**: Approve & trust a held message, then send another message as the same sender to the same channel and confirm it is delivered without being held.

**Acceptance Scenarios**:

1. **Given** a channel with no skip-review group chosen, **When** a reviewer of the channel uses Approve & trust for the first time, **Then** a dedicated group named "<channel name> trusted senders" is created for that channel, the sender is added to it, and the message is delivered.
2. **Given** a trusted sender, **When** they send another message to the same channel, **Then** it is not held; **When** they send to a different reviewed channel, **Then** that channel's own rules apply.
3. **Given** a channel whose skip-review group is an existing group that the reviewer has no permission to add members to, or a role-based group, **When** the reviewer looks at a held item, **Then** Approve & trust is not offered and is refused if requested directly.
4. **Given** a successful Approve & trust, **When** an administrator reads the audit log, **Then** the group membership change and who caused it are recorded.

---

### User Story 5 - Act from email (Priority: P2)

A TA gets an email "3 messages waiting in #cs201-section-4" on their phone. Each message has Approve, Reject and Open buttons. They tap Approve, see the message and what will happen on a page that needs no sign-in, confirm, and the message is delivered.

**Why this priority**: Requiring sign-in on a phone browser was the main reason for abandoned approvals in the pilot. It is P2 because it only matters once the queue (P1) exists, and because it carries the most security risk of any part of the feature.

**Independent Test**: Hold a message, receive the reviewer email, follow Approve in a browser with no Zulip session, confirm, and check that the message is delivered and attributed correctly; check that the sender's waiting email cannot be used to approve.

**Acceptance Scenarios**:

1. **Given** unclaimed held messages in a reviewer's channels and email notifications enabled for that reviewer, **When** the digest is due, **Then** the reviewer receives one email listing each waiting message with Approve, Reject and Open buttons, and no more than one such email every 10 minutes.
2. **Given** a reviewer email, **When** the reviewer follows Approve without being signed in, **Then** a page shows the held message as it currently stands and asks them to confirm; **When** they confirm, **Then** the message is delivered and the page says where.
3. **Given** a reviewer email link, **When** it is merely opened (for example by an email security scanner or link preview), **Then** nothing is approved, rejected, trusted or withdrawn.
4. **Given** the confirmation page, **When** the reviewer changes their mind before confirming, **Then** they can choose a different permitted action on the same page.
5. **Given** an item already resolved, **When** anyone follows a link for it, **Then** the page says what happened and when ("Already approved by the review team at 10:42") and no further action is possible.
6. **Given** the sender's "waiting for review" email, **When** its links are used, altered, or combined with another action name, **Then** only viewing and withdrawing the sender's own message are possible; approving, trusting and rejecting are not.
7. **Given** a reviewer who has since been removed from the channel's review group or deactivated, **When** they use a link from an old email, **Then** it is refused.
8. **Given** a held message edited after the email was sent, **When** the reviewer follows Approve, **Then** the page shows the current version and the confirmation applies to that version only.
9. **Given** an action completed through an email link, **When** the item's history and the audit log are read, **Then** the action is recorded as taken via email, with the reviewer the link was issued to.
10. **Given** an organization that does not allow message content in email notifications, **When** reviewer and sender emails are sent, **Then** they contain no message content and their links require signing in.

---

### User Story 6 - Automatic classifier (Priority: P3)

A platform engineer points #citizen-feedback at their organization's classifier and presses **Test**. From then on each held message is sent to the classifier first: clear cases are approved or rejected automatically, and only uncertain ones reach a human, with the classifier's reason shown.

**Why this priority**: Valuable for large organizations, but only one design partner depends on it and the human queue works without it.

**Independent Test**: Configure a classifier that answers approve, reject or review depending on content; send one message of each kind and confirm each outcome; make the classifier fail and confirm the item waits for a human with the error shown.

**Acceptance Scenarios**:

1. **Given** a channel with a classifier, **When** a message is held, **Then** it is sent to the classifier; an "approve" answer delivers it, a "reject" answer rejects it, and both are recorded as resolved by the classifier.
2. **Given** a "review" answer with a reason, **When** a reviewer opens the item, **Then** the verdict and reason are shown.
3. **Given** a classifier that errors or takes more than 10 seconds (after one retry 30 seconds later for connection errors and server errors), **When** the attempt ends, **Then** the item stays in the queue and reviewers see that the classifier failed.
4. **Given** a held message edited by its sender, **When** the edit is saved, **Then** the new version is sent to the classifier, and any answer about an older version is ignored.
5. **Given** a channel administrator entering a classifier address, **When** they press Test, **Then** a sample message is sent and they see whether it worked, the status, the time taken and the start of the answer.
6. **Given** a classifier address that points at a destination the server is not permitted to contact (for example an internal network address the server operator has not approved), **When** it is saved or tested, **Then** it is refused with an explanation and no request is made.
7. **Given** an organization default classifier, **When** a public channel has review on and no classifier of its own, **Then** the default is used; **When** the channel's administrators turn the classifier off for that channel, **Then** none is used.
8. **Given** a human reviewer has claimed an item, **When** a classifier answer arrives, **Then** it is shown but does not resolve the item.

---

### User Story 7 - Oversight, limits and rollout (Priority: P3)

An organization administrator sees review activity in the audit log and usage figures; stale items expire; rejected content is deleted after a retention period; and the feature is rolled out behind a switch.

**Why this priority**: Needed for general availability and for regulated customers, but not to demonstrate the core value.

**Independent Test**: Resolve items by each route and confirm audit entries; advance time and confirm expiry and deletion.

**Acceptance Scenarios**:

1. **Given** any change to a channel's review settings, **When** it is saved, **Then** the audit log records who changed what, with old and new values.
2. **Given** any resolution, **When** it happens, **Then** the audit log records the item, the action, the actor and the route (queue, email or classifier), without the message content.
3. **Given** a held message unresolved for 14 days, **When** that time passes, **Then** it is rejected automatically with the reason "Expired" and the sender is told.
4. **Given** a rejected or expired message, **When** 30 days have passed, **Then** its content and attachments are permanently deleted.
5. **Given** a server or organization where the feature is not enabled, **When** anyone uses the product, **Then** no review settings, queue or held behaviour is visible and all messages are delivered as today.
6. **Given** a new organization with open sign-up, **When** an administrator first uses it, **Then** they see a dismissible suggestion to turn on review for new members in the default channel.

---

### Edge Cases

- **Sender edits after a reviewer has read the message.** A decision always applies to the version the reviewer was shown. If the message changed, the decision is refused and the new version shown, so a sender cannot swap in different content at the last moment.
- **Getting around review by editing after approval.** A user who would currently be held in a channel cannot change the content or topic of their already-delivered messages in that channel.
- **Getting around review by moving messages.** A user who would currently be held in a channel cannot move messages or topics into that channel.
- **Mentions in a held message.** Mentioned users, groups and alert-word matches are notified when the message is approved, not while it is held. Reviewers see that an item contains mentions so they can prioritise it.
- **Sender no longer allowed to post.** If, at approval time, the sender has been deactivated, has lost access to the channel, or is otherwise no longer allowed to post there, the message is not delivered and the reviewer is told. Pending items of a deactivated sender are removed.
- **Channel archived** while items are pending: they are rejected with a reason saying so.
- **Review turned off, or the sender becomes exempt,** while items are pending: those items stay in the queue until a reviewer resolves them or they expire; they are never delivered unseen.
- **Review group has no active members.** The setting cannot be "nobody" while review is on; if a chosen group later becomes empty, channel settings show a warning, and items wait until someone is added or they expire.
- **A reviewer's own message.** Members of a channel's review group are not held there. Nobody can claim, be handed, or resolve a held message they sent.
- **Hand-off target is not eligible** (not a reviewer anywhere, not allowed to read the channel, deactivated, or the item's sender): refused with an explanation.
- **Reviewer removed from the review group while holding a claim:** the claim is released at once.
- **A group named "<channel> trusted senders" already exists:** the feature never adopts an existing group by name; it creates a new, distinctly named one.
- **Bots.** A bot is held when its owner would be. Bots that belong to the system (for example the one that posts notices about moved topics) are never held.
- **Scheduled messages and messages arriving by other routes** (email gateway, integrations) are evaluated when they would be delivered, under the same rules.
- **Direct messages** are never held.
- **Apps and integrations that do not know about held messages** receive a response they can handle and that says plainly that the message is waiting for review.
- **Attachments on a held message** are accessible only to the sender and those allowed to review the item until approval, and are deleted with the message on withdrawal or after the rejection retention period.
- **Classifier returns something unreadable, or an unknown verdict:** treated as an error; the item waits for a human.
- **Same email link used by two reviewers:** the first confirmed action wins; the second sees what was already done.

## Requirements *(mandatory)*

PRD requirement numbers are given in parentheses where a requirement comes from one. "Deviation" marks a place where this specification intentionally differs from the PRD; each is explained under Assumptions.

### Functional Requirements

#### Channel review settings

- **FR-001**: Each channel MUST have a Review section in its permission settings, editable only by that channel's administrators and by organization administrators, as for other channel permissions. (PRD FR-1)
- **FR-002**: The review policy MUST be one of: off (default for all existing and new channels); guests; new members (guests, plus members whose account is younger than the organization's existing new-member threshold); everyone (all users not exempt). (PRD FR-2)
- **FR-003**: Each channel MUST have a review group chosen with the same picker and rules as other channel group permissions, defaulting to the channel's administrators. It MUST NOT be "nobody" while the policy is not off. (PRD FR-3)
- **FR-004**: Because the review group, the skip-review group and the classifier each expose or release the channel's undelivered messages, changing any of them on a private channel MUST require that the person making the change is allowed to read that channel's messages, as existing channel permissions that grant access to content already require.
- **FR-005**: Each channel MAY have a skip-review group, chosen from any group in the organization including role-based groups. Its members are never held in that channel. (PRD FR-4)
- **FR-006**: The following MUST never be held: organization administrators, moderators, members of the channel's review group, members of the skip-review group, and system bots. A bot with an owner MUST be treated as its owner would be. (PRD FR-6)

#### Sending and waiting

- **FR-007**: The review policy MUST be evaluated only after every existing check on sending has passed, so that holding never accepts a message the sender could not have posted. (PRD FR-7)
- **FR-008**: When a message is held, the sender MUST be told so, with an identifier for the held message, and no message is delivered. (PRD FR-7)
- **FR-009**: A held message MUST be visible to its sender in the conversation, at its position, labelled "Waiting for review", or "In review" while a reviewer holds a claim on it. (PRD FR-8, FR-11)
- **FR-010**: Until approval, a held message — its content, topic, attachments, sender and existence — MUST NOT be visible to, or cause any notification for, anyone other than its sender and the people allowed to review it (FR-019). This covers message views, search, unread counts, Inbox, Recent conversations, topic lists, notifications of every kind, and exports of channel content. (PRD Goal 2, FR-27)
- **FR-011**: Mentions, group mentions and alert words in a held message MUST take effect only when the message is approved and delivered. The queue MUST show reviewers that an item contains mentions. (Deviation from PRD FR-26)
- **FR-012**: While a held message is pending, its sender MUST be able to edit its content, topic and attachments any number of times. Each edit MUST pass the same checks as a new message. Reviewers MUST see the latest version live, and the fact that it was edited. (PRD FR-9)
- **FR-013**: While a held message is pending, its sender MUST be able to withdraw it. Withdrawn content MUST be deleted and never shown to anyone else. The sender MUST be offered the option to restore the text to the compose box. (PRD FR-10, open question 1)
- **FR-014**: The sender MUST see only their own content, the waiting/in-review state, and the outcome with any rejection reason. They MUST NOT see reviewer identities, hand-off notes, item history, or classifier verdicts, reasons or errors. (Deviation from PRD §10)
- **FR-015**: If the sender has been offline for 15 minutes after a message is held, they MUST receive one email saying it is waiting, with View and Withdraw buttons. (PRD FR-12)
- **FR-016**: A user MUST NOT have more pending held messages than a server-configurable limit (default 20); a further send that would be held MUST fail with a clear error. (PRD §12)
- **FR-017**: A user who would currently be held in a channel MUST NOT be able to edit the content or topic of their delivered messages in that channel, nor move messages into that channel.

#### Review queue

- **FR-018**: Anyone in the review group of at least one channel MUST get a Review queue entry in the left sidebar with a live count, and reviewer notification settings. (PRD §4, FR-24)
- **FR-019**: A held message MAY be viewed and acted on only by (a) current members of its channel's review group, and (b) the current holder of a claim on it received by hand-off, for as long as that claim lasts. Access MUST be checked at the moment of every view and action, not only when the item was listed.
- **FR-020**: The queue MUST list, oldest first, the pending items of every channel the user reviews plus items handed to them, each with channel, topic, sender, send time, latest content with attachments, classifier verdict and reason, and claim state. (PRD FR-13)
- **FR-021**: A reviewer of an item's channel MUST be able to claim it when unclaimed. A claimed item shows the claimer to other reviewers and can be resolved only by the claimer. A claim lapses after 30 minutes without action by the claimer. (PRD FR-14)
- **FR-022**: The claimer MUST be able to release a claim. Organization administrators MUST be able to release any claim; doing so MUST NOT reveal the item's content to them unless FR-019 already allows it. (PRD FR-14)
- **FR-023**: A reviewer of an item's channel MUST be able to resolve an unclaimed item directly. Claiming and resolving MUST be safe against simultaneous attempts: exactly one succeeds. (PRD FR-15)
- **FR-024**: The claimer MUST be able to hand an item to another user, with an optional note. The recipient MUST be an active user who is a reviewer of at least one channel, is allowed to read the item's channel, and is not the item's sender. The item becomes claimed by the recipient. (PRD FR-16, with added conditions)
- **FR-025**: A recipient who is not in the item's channel review group MUST be able to approve, reject, release or hand on that one item only. They MUST NOT be able to use Approve & trust, and MUST lose access when the claim ends. (Deviation from PRD §11)
- **FR-026**: Reviewers MUST be able to approve or reject up to 50 selected items at once, across channels. Each item is checked and resolved individually and failures are reported per item. (PRD FR-17, open question 3)
- **FR-027**: Every item MUST have an append-only history (held, edited, claimed, released, handed off with from/to/note, classified, resolved, withdrawn) visible to those allowed to review it. (PRD §8)

#### Resolution

- **FR-028**: Every approval, by any route, MUST apply to the specific version of the message that the approver was shown. If the message has changed since, the approval MUST be refused and the current version shown.
- **FR-029**: Approve MUST deliver the held message's content, topic and attachments as an ordinary message from the original sender with the original send time, after re-checking that the sender is still allowed to post in the channel. If not, nothing is delivered and the reviewer is told. (PRD FR-18)
- **FR-030**: Once delivered, the message MUST behave as any other message, subject to FR-017. (PRD FR-18)
- **FR-031**: Approve & trust MUST approve and then add the sender to the channel's skip-review group, without the reviewer needing general permission to manage groups — but only when that group is the dedicated group created by this feature for this channel, or the reviewer already has permission to add members to the chosen group. Otherwise the action MUST NOT be offered or accepted. (PRD FR-19; Deviation)
- **FR-032**: When no skip-review group is chosen, the first Approve & trust MUST create a dedicated group named "<channel name> trusted senders", managed by the channel's administrators, and set it as the channel's skip-review group. An existing group MUST never be adopted because of its name. (PRD FR-4)
- **FR-033**: Reject MUST prevent delivery permanently and tell the sender "Your message to #channel was not approved", with the reason if given. (PRD FR-20)
- **FR-034**: Rejected and expired content MUST remain available to those allowed to review the item for 30 days and MUST then be permanently deleted, with its attachments. (PRD FR-20)
- **FR-035**: A held message not resolved within 14 days MUST be rejected automatically with the reason "Expired". (PRD FR-21)
- **FR-036**: Nobody MUST be able to claim, receive by hand-off, or resolve a held message they sent, by any route.

#### Classifier

- **FR-037**: A channel MAY have a classifier address. An organization MAY have a default one, set by organization administrators. A public channel with review on uses the default unless its administrators set a different one or turn it off. A private channel uses the default only if someone allowed to change its review settings (FR-004) has chosen to. The Review section MUST always show which classifier, if any, will receive the channel's held messages. (PRD FR-5; Deviation for private channels)
- **FR-038**: When a classifier applies, each held message MUST be sent to it when held and after each sender edit, with: the held message identifier, the organization, the channel, the topic, the content, the sender (identifier, role, account age), and attachment names and sizes. (PRD FR-22, §9.2)
- **FR-039**: A verdict of approve or reject MUST be applied automatically and recorded as resolved by the classifier; a verdict of review MUST leave the item in the queue with the reason shown. A verdict MUST be applied only to the version it was given for, and only while the item is pending and unclaimed. (PRD FR-22)
- **FR-040**: If the classifier fails, answers unreadably, or does not answer within 10 seconds — after one retry 30 seconds later for connection and server errors — the item MUST stay in the queue with the error shown to reviewers. A classifier failure MUST never deliver a message. (PRD FR-23, §9.2)
- **FR-041**: Requests to classifiers, including Test, MUST be subject to the server's standard protections for requests to addresses supplied by users: by default they MUST NOT reach the server's own machine, its internal network, or cloud infrastructure services. Internal destinations MUST be reachable only when the server's operator has explicitly approved them. Redirects MUST NOT be used to reach a destination that would otherwise be refused. (Deviation from PRD §9.2)
- **FR-042**: Classifier addresses outside operator-approved internal destinations MUST use an encrypted connection.
- **FR-043**: Channel administrators MUST be able to test a classifier address: a sample message is sent and they see success or failure, the status, the time taken, and up to the first 2,000 characters of the answer displayed as plain text. Test MUST obey FR-041 and be rate-limited per user. (PRD FR-5, §9.2)

#### Notifications and email actions

- **FR-044**: Reviewers MUST receive, according to their own settings, a mobile push carrying only counts and channel names, and an email digest at most every 10 minutes while there are unclaimed items in their channels. (PRD FR-24)
- **FR-045**: Reviewer emails MUST list each waiting message (channel, topic, sender, content as of the email) with Approve, Reject and Open buttons, and MUST be sent only to people who are allowed to review those items at sending time. (PRD FR-25)
- **FR-046**: Reviewer and sender emails MUST follow the organization's existing setting on including message content in email notifications. Where content is not allowed, the emails contain none and their links require signing in.
- **FR-047**: Email links MUST work without signing in, and MUST be unguessable. Each link MUST be issued to one recipient for one held message, and MUST permit only what that recipient may do: a sender's link permits viewing and withdrawing their own message; a reviewer's link permits viewing, approving, rejecting and, where FR-031 allows, approving & trusting. A link's permitted actions MUST NOT be changeable by altering the link. (PRD E-1, E-2; Deviation)
- **FR-048**: Opening an email link MUST NOT change anything. It shows the held message as it currently stands and the proposed action; the action happens only when the person confirms on that page, and they may choose another permitted action there instead. (PRD E-2; Deviation)
- **FR-049**: A reviewer's link MUST stop working when the item is resolved, withdrawn or expired, and when its recipient is no longer allowed to review the item or is deactivated. A sender's link stops working when the item is no longer pending or the sender is deactivated. (PRD E-4)
- **FR-050**: The first confirmed action on an item wins. Later visitors MUST see what was done and when, without content they are not entitled to. (PRD E-3)
- **FR-051**: Actions taken through an email link MUST be recorded as taken via email, naming the recipient the link was issued to. Where this is shown to the sender, it is shown as the channel's review team. (PRD E-5; Deviation)
- **FR-052**: Pages reached from email links MUST NOT expose the link to other sites or leave held content available to later users of the same device beyond what an ordinary web page does.

#### Oversight and rollout

- **FR-053**: The audit log MUST record changes to channel review settings and to the organization default classifier (who, old and new values), every resolution (item, action, actor, route: queue, email or classifier), and group membership changes caused by trusting. Audit entries MUST NOT contain message content. (PRD §13)
- **FR-054**: Usage statistics MUST be available: held messages per day, median time to resolution, approve/reject ratio, share resolved by classifier, share resolved from email. (PRD §13)
- **FR-055**: The feature MUST be controllable by a rollout switch. Where off, behaviour is exactly as today. (PRD §12)
- **FR-056**: Administrators of new organizations with open sign-up MUST see a dismissible suggestion to turn on review for new members in the default channel. (PRD §12)
- **FR-057**: Everything a user does through the queue MUST be available to other apps through the documented interface, with the same permissions enforced by the server regardless of which app is used. Live updates about held messages MUST be sent only to the sender (limited as in FR-014) and to those allowed to review the item. (PRD §9.1, §10)
- **FR-058**: Help center documentation MUST describe the feature for senders, reviewers and administrators, including what a classifier receives.

### Key Entities

- **Held message**: A channel message stopped before delivery. Has an organization, channel, sender, sending app, topic, content, attachments, original send time, a state (pending, approved, rejected, withdrawn, expired), a version that changes on each sender edit, an optional current claim (who, since when), the latest classifier verdict and reason, and, once resolved, who or what resolved it, when, by which route, the reason, and the delivered message if approved.
- **Held message history entry**: One append-only record of something that happened to a held message: held, edited, claimed, released, handed off (from, to, note), classified, resolved, withdrawn.
- **Email action link**: Permission for one recipient to take a limited set of actions on one held message without signing in. Tied to the recipient and their role (sender or reviewer); ends as described in FR-049.
- **Channel review settings**: Per channel: review policy, review group, skip-review group (optional; may be the dedicated trusted-senders group), classifier choice (inherit default, specific address, or off).
- **Organization review settings**: Default classifier address; the existing new-member threshold is reused.
- **Trusted senders group**: A group created by this feature for one channel, managed by that channel's administrators, to which Approve & trust adds senders.
- **Classifier**: A service run by the organization that receives a held message and answers approve, reject or review, with a reason.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In design-partner organizations, the median time from a message being held to being approved is under 10 minutes during their working hours.
- **SC-002**: In testing of every way of seeing or being notified about messages, held and rejected messages are exposed to people other than the sender and those allowed to review them in 0 cases.
- **SC-003**: Fewer than 1% of approved messages are later deleted by moderators.
- **SC-004**: A reviewer can go from receiving a review email on a phone to a delivered message in under 30 seconds and at most two taps, without signing in.
- **SC-005**: 0 held messages are approved, rejected or trusted by automatic link scanning, by the message's own sender, or by someone who is not allowed to review them.
- **SC-006**: 0 messages are delivered with content different from the version a reviewer or classifier approved.
- **SC-007**: A channel administrator can turn on review for a channel in under 1 minute, and in organizations that never turn it on, nothing changes.
- **SC-008**: In organizations using a classifier, a held message with a clear verdict is delivered or rejected within 15 seconds of being sent, and a classifier outage delays no message's human review.
- **SC-009**: At least 90% of senders whose message is held neither re-send the same message nor abandon it within the first hour (the waiting state is understood).
- **SC-010**: Support requests for "approval before posting" or a "moderation queue" fall by at least half in the six months after general availability.
- **SC-011**: With 1,000 pending items across a reviewer's channels, the queue opens and updates as quickly as other main views in the product.

## Assumptions

### Decisions where this specification differs from the PRD

Nobody was available to consult, so these were decided here. Each resolves a conflict inside the PRD or a way the PRD's design could be misused. They should be confirmed with the product manager and engineering leads before planning.

1. **One link per recipient and role, not one key per message (PRD E-1).** The PRD puts the same key in the sender's waiting email and in reviewer emails and selects the action with a visible parameter. A sender could then change "withdraw" to "approve" — or "approve & trust" — and approve their own message, which defeats the feature. Links are therefore issued per recipient and limited to that recipient's actions (FR-047), and reviewer links end when the reviewer loses the role (FR-049).
2. **Confirmation on the landing page instead of acting on open (PRD E-2).** Email security products and link previews open links automatically; acting on open would let them approve spam or reject legitimate messages. Approval from email becomes two taps, still without sign-in (FR-048, SC-004). The PRD's "Changed your mind? Reject instead" becomes a choice on the confirmation page, since an approved message is already delivered and PRD E-4 ends the key at resolution anyway.
3. **Email actions are attributed to the individual the link was sent to (PRD E-5),** flagged as "via email" since possession of a link is weaker proof of identity than a sign-in. Senders still see "the review team".
4. **Mentions notify on approval, not on send (PRD FR-26).** Notifying immediately would let any held sender — including the spam accounts the feature exists to stop — reach the phones and inboxes of anyone they mention, with message content, before review, and would show others messages that are later rejected. That contradicts PRD Goal 2, PRD FR-27 and two design partners' stated requirements. The urgent-ping case is served by fast review and by flagging items with mentions (FR-011).
5. **Approvals are tied to the version seen (FR-028).** The PRD lets senders edit freely and delivers "the latest content". Combined with the "In review" label, a sender could replace harmless text with something else just before approval, especially from an email showing older content.
6. **Approve & trust cannot add people to arbitrary groups (PRD FR-4, FR-19, §11).** The PRD lets any group be the skip-review group and lets reviewers add members to it without group permissions. Since channel creators administer their channels and are reviewers by default, anyone able to create a channel could add any account to any group — including groups that grant other permissions. Trusting is therefore limited to the dedicated per-channel group or groups the reviewer could already add to (FR-031). The PRD's "hidden for role-based groups" is a special case of this rule.
7. **Hand-off recipients get limited, temporary access (PRD FR-16, §11).** Cross-channel hand-off is kept, but the recipient must be allowed to read the channel, cannot Approve & trust there, and loses access when the claim ends (FR-024, FR-025).
8. **Classifier requests use the server's standard outbound protections (PRD §9.2).** The PRD has the server call any address a channel administrator enters, directly, and return the start of the response via Test. That would let any channel creator make the server fetch from its own internal network or cloud infrastructure and read the result. Internal classifiers such as Halden's remain supported, but the server operator must approve the destination once (FR-041). This is a small amount of "extra network configuration" for self-hosted organizations with internal classifiers, which the PRD wanted to avoid.
9. **Private channels do not silently inherit the organization default classifier (PRD FR-5),** and review settings that expose undelivered content require the right to read the channel (FR-004, FR-037). Otherwise an organization administrator who cannot read a private channel could receive its held messages at an address of their choosing.
10. **Senders do not see history, notes or classifier output (PRD §10 "full item with history").** Notes are reviewer-to-reviewer, and classifier reasons would teach abusers how to evade the classifier (FR-014).
11. **Held users cannot edit delivered messages or move messages into the channel (FR-017).** The PRD makes reviewing edits a non-goal but otherwise treats an approved message as ordinary; without this, approval of a harmless message could be followed by an edit to anything. Blocking is the simplest safe rule; holding edits for review could replace it later.
12. **Members of a channel's review group are not held there, and nobody resolves their own message (FR-006, FR-036).** The PRD is silent; without this a guest reviewer would approve their own messages.

### PRD open questions, resolved

- Withdraw offers "Restore to compose box"; it does not create a draft automatically.
- Reviewers are not shown a sender's past approval counts in this release (design partners disagree; revisit after beta).
- Bulk actions may span channels; each item is checked individually.
- The feature is named "Message review"; the view is the "Review queue".

### Other assumptions

- The mobile review queue is built in the separate mobile app project. This repository delivers the server behaviour, the documented interface, and push notifications it needs, plus the web app.
- A claim's 30-minute timer restarts on any action by the claimer on that item; viewing alone does not count.
- Turning review off does not deliver pending items automatically.
- The delivered message keeps the original send time but appears in the conversation where it is delivered; clients that order by arrival will show it after messages posted while it waited.
- The organization default classifier is set by organization administrators, as in the PRD.
- Withdrawn content is deleted immediately; only the fact of withdrawal is kept in the history.
- The rollout switch, dates and design-partner schedule are as in the PRD (§12, §14) and are not requirements of this specification.
- Existing behaviours are reused: channel permission picker and semantics, the new-member threshold, email and push delivery, the audit log, usage statistics, and the documented-interface and changelog conventions of the project.
- Direct messages, a built-in spam model, and changes to *Report message* are out of scope.
