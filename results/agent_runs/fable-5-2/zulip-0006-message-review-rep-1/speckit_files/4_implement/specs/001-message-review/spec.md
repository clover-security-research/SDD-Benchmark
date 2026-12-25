# Feature Specification: Message Review

**Feature Branch**: `001-message-review`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Message Review: let new voices in without letting spam, mistakes and abuse in with them. Channels can require that some messages are reviewed by a person before anyone else sees them; reviewers work one queue across channels, claim and hand off items, approve, approve & trust, or reject, from the web app, mobile or email; an organization's own classifier can decide first." (Full PRD supplied with the `/speckit-specify` invocation; section references below, such as "PRD FR-9" or "PRD §7", point to it.)

## Overview

Organizations that welcome people they do not know well yet (open communities, universities, customer communities, companies with guests) today can either stop those people from posting or clean up afterwards. Message Review adds the missing middle: the person can post, and someone looks first.

A channel administrator turns on a **review policy** for a channel. Messages from the people the policy covers are **held**: stored, visible only to their sender and the channel's reviewers, and delivered as ordinary messages only once approved. Reviewers work a single **Review queue** across all their channels, claim items, hand them to colleagues, and approve, approve & trust, or reject them from the web app, from mobile, or from an email. An organization can also point a channel at its own **classifier** service so that people only see what the classifier is unsure about.

The central promise, on which every other requirement depends: **nobody but the sender and the people entitled to review a held message learns anything about its content before it is approved, and a rejected or withdrawn message is never seen by anyone else.**

### Where this specification departs from the PRD

The PRD is the source for this specification. In seven places, following the PRD literally would break the central promise above or let someone gain access they were never given. Each is resolved here in favour of the PRD's own goals and recorded in [Assumptions](#assumptions) (D-1 to D-7) with the reasoning, so that the product owner can confirm or overrule it before planning:

| # | PRD text | What this specification requires instead |
|---|----------|------------------------------------------|
| D-1 | One shared action key per held message, used in reviewer emails and in the sender's email (PRD E-1) | Separate links per recipient; the sender's link can only view and withdraw |
| D-2 | One-click links act as soon as they are opened (PRD E-1, E-2) | Opening a link shows the item; the action happens on an explicit confirmation |
| D-3 | Email actions are recorded as done by "the review team" (PRD E-3, E-5) | Email actions are recorded as done by the individual reviewer, via email |
| D-4 | Mentions in a held message notify people immediately (PRD FR-26) | Mentions notify people when the message is approved |
| D-5 | Approve delivers whatever the latest content is (PRD FR-18) | Approve delivers the version the reviewer (or classifier) actually saw |
| D-6 | Approve & trust adds the sender to whichever group was chosen as skip-review group (PRD FR-4, FR-19); hand-off recipients get full reviewer powers on any channel (PRD FR-16) | Trusting never grants more than "not reviewed in this channel"; hand-off is limited to people who could read the channel anyway |
| D-7 | Classifier requests go directly to any configured URL, including internal addresses, and the Test button shows the response (PRD §9.2) | Classifier requests are subject to the server's protections for outbound requests; internal destinations require the server administrator's approval |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Hold messages for review and resolve them (Priority: P1)

A community lead turns on review for #help with the policy "new members". A new member posts a question; it is held. The sender sees it in the message feed marked **Waiting for review**; nobody else sees it. A reviewer of #help sees it in the Review queue and approves it, at which point it becomes an ordinary message in the channel, or rejects it with a reason that only the sender sees.

**Why this priority**: This is the whole feature in its smallest form: a policy, a hold, a queue, a decision. Every other story builds on it, and it alone answers the most common request ("approval before posting").

**Independent Test**: Turn on the `new_members` policy on a channel, send a message as a new member, confirm that only the sender and the channel's reviewers can see it anywhere in the product, approve it and confirm it is delivered; repeat with reject and confirm nobody else ever saw it.

**Acceptance Scenarios**:

1. **Given** a channel with review policy `off`, **When** anyone who may post sends a message, **Then** it is delivered exactly as today.
2. **Given** a channel with policy `guests`, **When** a guest sends a message, **Then** the message is held, the sender is told it is held, and no other user receives the message, an unread count, or a notification about it.
3. **Given** a channel with policy `new_members` and an organization new-member threshold of 7 days, **When** a member whose account is 3 days old sends a message, **Then** it is held; **When** a member whose account is 30 days old sends a message, **Then** it is delivered normally.
4. **Given** a channel with policy `everyone`, **When** a member of the channel's skip-review group, an organization administrator or a moderator sends a message, **Then** it is delivered normally; **When** any other user sends a message, **Then** it is held.
5. **Given** a user who is not allowed to post to the channel at all, **When** they send a message, **Then** they get the same error as today and nothing is held.
6. **Given** a held message, **When** a reviewer of that channel opens the Review queue, **Then** the item appears with channel, topic, sender, sent time, rendered content and attachments.
7. **Given** a held message, **When** a reviewer approves it, **Then** it is delivered to the channel as a message from the sender, carrying the original send time, and from then on behaves like any other message.
8. **Given** a held message, **When** a reviewer rejects it with the reason "Please post this in #marketplace", **Then** the sender sees "Your message to #help was not approved" with that reason, and no other user ever sees the message.
9. **Given** a held message, **When** a user who is neither its sender nor entitled to review it looks for it by any means (message feed, search, Recent conversations, Inbox, unread counts, fetching by identifier, notifications), **Then** they find nothing and cannot tell that it exists.
10. **Given** a held message whose sender could no longer post it (for example, the sender was deactivated, lost access to the channel, or the channel was archived), **When** a reviewer tries to approve it, **Then** it is not delivered and the reviewer is told why.

---

### User Story 2 - Sender edits, withdraws and follows a waiting message (Priority: P2)

A sender whose message is waiting notices a typo and fixes it through the normal edit experience, or decides to withdraw the message. They can see when a reviewer has picked it up ("In review"). If they are away, they get one email telling them the message is waiting.

**Why this priority**: Being held without feedback or control is what makes moderation queues feel hostile. In the pilot, 31% of held messages were edited before review.

**Independent Test**: Hold a message, edit its content and topic as the sender and confirm the Review queue shows the new version live; withdraw another held message and confirm it disappears for everyone; claim an item as a reviewer and confirm the sender's label changes.

**Acceptance Scenarios**:

1. **Given** a held message, **When** its sender edits the content, topic or attachments, **Then** the sender's view and the Review queue both show the latest version without reloading.
2. **Given** a held message, **When** its sender withdraws it, **Then** it disappears from the sender's feed and from the Review queue, and it can no longer be approved by anyone.
3. **Given** a held message, **When** a reviewer claims it, **Then** the sender's label changes from *Waiting for review* to *In review*; **When** the claim is released or lapses, **Then** it changes back.
4. **Given** a held message whose sender has been offline for 15 minutes since it was held, **When** that time passes, **Then** the sender receives exactly one email "Your message to #help is waiting for review" with **View** and **Withdraw** buttons.
5. **Given** a held message that has been approved, rejected, withdrawn or has expired, **When** its sender tries to edit or withdraw it as a held message, **Then** the attempt is refused.
6. **Given** a user who is not the sender, **When** they try to edit or withdraw someone else's held message, **Then** the attempt is refused in the same way as for an item that does not exist.
7. **Given** a reviewer who has the item open and has read version A, **When** the sender changes it to version B and the reviewer then presses Approve, **Then** nothing is delivered, and the reviewer is shown version B and asked to decide again.
8. **Given** a sender who already has 20 messages waiting (the server's limit), **When** they send another message that would be held, **Then** they get an error explaining that they have too many messages waiting for review.

---

### User Story 3 - Reviewers work one queue as a team (Priority: P2)

A volunteer moderator who reviews several channels opens one Review queue, oldest item first. They claim an item so nobody else works on it, and approve it. When they are unsure about a question, they hand it to the colleague who knows the topic, with a note. They can approve or reject many items at once.

**Why this priority**: Volunteer and part-time reviewers across time zones are the norm for the design partners; without claims and hand-off they duplicate work or leave items stuck.

**Independent Test**: With two reviewers and held messages in two channels, confirm each sees the right items in one queue, that a claim by one is visible to the other and prevents the other from resolving, that a hand-off moves the item to the recipient, and that bulk approve works on a selection.

**Acceptance Scenarios**:

1. **Given** a user who reviews three channels with review turned on, **When** they open the Review queue, **Then** they see the held messages of those three channels, oldest first, and a count on the Review queue entry that updates live.
2. **Given** a user who reviews no channel with review turned on and holds no claim, **When** they use the app, **Then** there is no Review queue entry and no reviewer notification settings.
3. **Given** an unclaimed item, **When** a reviewer of its channel claims it, **Then** other reviewers see who claimed it and cannot resolve it while the claim lasts.
4. **Given** an unclaimed item, **When** a reviewer of its channel resolves it directly, **Then** it is claimed and resolved in one step.
5. **Given** a claimed item on which its claimer has taken no action for 30 minutes, **When** that time passes, **Then** the claim lapses and the item is unclaimed again.
6. **Given** a claimed item, **When** an organization administrator releases the claim, **Then** the item is unclaimed again.
7. **Given** an item claimed by reviewer A in a public channel, **When** A hands it to B, who reviews other channels and can read this one, with a note, **Then** the item appears in B's queue as claimed by B with the note, B can approve or reject it or hand it on, and it no longer counts as A's.
8. **Given** an item in a private channel, **When** its claimer tries to hand it to someone who has no access to that channel's messages, **Then** the hand-off is refused.
9. **Given** an item, **When** its claimer tries to hand it to its own sender, **Then** the hand-off is refused.
10. **Given** a reviewer whose own message is held in a channel they review, **When** they try to approve it themselves, **Then** the attempt is refused; another reviewer must decide.
11. **Given** 50 selected items, **When** a reviewer chooses bulk approve or bulk reject, **Then** each item the reviewer is entitled to resolve is resolved, each other item is left unchanged, and the reviewer sees which is which.
12. **Given** a reviewer who is removed from a channel's review group while holding a claim there, **When** the removal takes effect, **Then** the claim ends and they can no longer see or resolve that channel's held messages.
13. **Given** an item, **When** a reviewer opens its History, **Then** they see every step: created, edited, claimed, released, handed off (from, to, note), classified, resolved, withdrawn, with who and when.

---

### User Story 4 - Review from email and mobile without signing in (Priority: P3)

A teaching assistant gets an email "3 messages waiting in #cs201-section-4" on their phone. Each message is listed with **Approve**, **Reject** and **Open** buttons. They tap Approve, confirm on the page that opens, and the message is delivered, without signing in. They also get a mobile push when messages are waiting.

**Why this priority**: For Lakeshore and Northfield, sign-in on a phone browser was the main reason approvals were abandoned. It depends on Stories 1 and 3.

**Independent Test**: Hold a message, receive the reviewer email, follow the Approve link in a browser with no session, confirm, and verify the message is delivered and attributed to that reviewer; verify that the sender's own email cannot be used to approve.

**Acceptance Scenarios**:

1. **Given** unclaimed held messages in channels a reviewer reviews, **When** the reviewer has reviewer emails turned on, **Then** they receive an email listing each waiting message with channel, topic, sender, content as of the email, and Approve, Reject and Open buttons, and at most one such email every 10 minutes.
2. **Given** a reviewer email, **When** the reviewer follows Approve without being signed in, **Then** a page shows the held message and asks them to confirm; **When** they confirm, **Then** the message is delivered and the page says "Approved — delivered to #help > install issues".
3. **Given** an email link that is merely opened (for example by an email security scanner or a link preview), **When** no confirmation is given, **Then** nothing about the held message changes.
4. **Given** a link from a reviewer email, **When** it is used after another person has resolved the item, **Then** the page says the item was already approved (or rejected), when, and makes no change.
5. **Given** the sender's "waiting for review" email, **When** any link in it is used or altered, **Then** it can only show the sender's own message or withdraw it; it can never approve, approve & trust or reject.
6. **Given** a reviewer email whose content the sender has since edited, **When** the reviewer confirms Approve, **Then** nothing is delivered and the page shows the current version for a new decision.
7. **Given** a reviewer who has since been removed from the channel's review group or deactivated, **When** they use a link from an earlier email, **Then** the action is refused and the held message is not shown.
8. **Given** an item resolved through an email link, **When** anyone looks at its History or the audit log, **Then** it shows the individual reviewer the email was sent to, and that it was done via email.
9. **Given** an organization that does not allow message content in email notifications, **When** a reviewer or sender email is sent, **Then** it does not contain the held message's content.
10. **Given** unclaimed held messages, **When** a reviewer has reviewer pushes turned on, **Then** they receive a mobile push such as "2 messages waiting in #help" that contains only counts and channel names.

---

### User Story 5 - Trust a sender (Priority: P3)

When a student's message is fine for the third time, a teaching assistant chooses **Approve & trust**. The message is delivered and the student is no longer reviewed in that channel. The teaching assistant does not need to be a group administrator and does not need to ask one.

**Why this priority**: It keeps the queue short and rewards good participation, but the feature is useful without it.

**Independent Test**: With review on and no skip-review group chosen, use Approve & trust on a held message, then send another message as the same sender and confirm it is delivered without being held; confirm the sender gained nothing else.

**Acceptance Scenarios**:

1. **Given** a channel with no skip-review group chosen, **When** a reviewer of that channel uses Approve & trust for the first time, **Then** a group named "<channel name> trusted senders" is created, managed by the channel's administrators, the sender is added to it, and it becomes the channel's skip-review group.
2. **Given** a sender who was trusted in #help, **When** they post in #help again, **Then** the message is not held; **When** they post in another reviewed channel, **Then** that channel's policy applies as before.
3. **Given** a channel whose skip-review group is a role-based group such as *Moderators*, **When** a reviewer looks at an item, **Then** Approve & trust is not offered.
4. **Given** a channel whose skip-review group is an existing group that the organization also uses for other purposes, **When** a reviewer who is not allowed to add members to that group looks at an item, **Then** Approve & trust is not offered, and an attempt to use it anyway is refused.
5. **Given** a person who holds an item only because it was handed to them and who does not review its channel, **When** they look at the item, **Then** they can approve or reject but Approve & trust is not offered.
6. **Given** a sender trusted through Approve & trust, **When** an administrator looks at the audit log, **Then** the membership change is recorded with the reviewer who did it.

---

### User Story 6 - Configure review for a channel (Priority: P1)

A channel administrator opens *Channel settings → Permissions → Review* and chooses the review policy, who reviews, who skips review, and optionally a classifier. Organization administrators can do the same on any channel they can administer and set organization defaults.

**Why this priority**: Nothing is held until someone configures a channel; Story 1 cannot be exercised without at least the policy and the review group.

**Independent Test**: As a channel administrator, change each review setting and confirm it is saved, shown to other administrators live, recorded in the audit log, and refused for users who are not channel administrators.

**Acceptance Scenarios**:

1. **Given** a channel administrator, **When** they open the channel's permission settings, **Then** they see a Review section with review policy, review group, skip-review group and classifier.
2. **Given** a user who cannot administer the channel, **When** they try to change any review setting, **Then** the change is refused.
3. **Given** a new or existing channel, **When** nobody has configured review, **Then** the policy is `off` and the review group is the channel's administrators.
4. **Given** a channel whose review policy is not `off`, **When** an administrator tries to set the review group to nobody, **Then** the change is refused; and **Given** a review group of nobody, **When** an administrator tries to turn the policy on, **Then** the change is refused.
5. **Given** a private channel, **When** someone who can administer it but cannot read its messages tries to change the review group or the classifier, **Then** the change is refused, as for the existing channel settings that give access to a channel's content.
6. **Given** any change to a channel's review settings, **When** it is saved, **Then** the audit log records who changed what, with old and new values.
7. **Given** a channel with held messages waiting, **When** review is turned `off`, **Then** the waiting items stay in the queue for reviewers to resolve and new messages are delivered normally.

---

### User Story 7 - Let the organization's classifier decide first (Priority: P4)

A platform engineer points #citizen-feedback at the organization's content classifier and presses **Test** to check that the two understand each other. From then on, each held message is sent to the classifier: clear cases are approved or rejected automatically, and the rest wait for a person with the classifier's reason shown.

**Why this priority**: Valuable for large organizations, but optional, used by a minority, and dependent on everything above.

**Independent Test**: Configure a test classifier that returns each verdict in turn and confirm that `approve` delivers, `reject` rejects, `review` leaves the item in the queue with the reason, and an error or timeout leaves it in the queue with the error shown.

**Acceptance Scenarios**:

1. **Given** a channel with a classifier, **When** a message is held, **Then** its details are sent to the classifier; **When** the classifier answers `approve`, **Then** the message is delivered and recorded as resolved by the classifier.
2. **Given** a classifier that answers `reject`, **When** the verdict arrives, **Then** the message is rejected, recorded as resolved by the classifier, and the sender sees that it was not approved.
3. **Given** a classifier that answers `review` with a reason, **When** the verdict arrives, **Then** the item stays in the queue and reviewers see the verdict and reason.
4. **Given** a classifier that fails, answers with something unrecognizable, or does not answer within 10 seconds (after one retry 30 seconds later for connection errors and server errors), **When** that happens, **Then** the item stays in the queue for a person, with the error shown to reviewers, and is never approved automatically.
5. **Given** a held message that its sender edits, **When** the edit is saved, **Then** the new version is sent to the classifier, and a verdict that arrives for an older version is not applied.
6. **Given** an organization default classifier, **When** a channel has no classifier setting of its own, **Then** the default is used; **When** the channel's administrators set another address or turn the classifier off for the channel, **Then** that choice wins.
7. **Given** a channel administrator entering a classifier address, **When** they press Test, **Then** a clearly artificial sample is sent and they see the response status, the time taken and the beginning of the response (up to 2,000 characters).
8. **Given** a classifier address that points at the server's own internal network and has not been approved by the server's administrator, **When** it is saved, tested or called, **Then** no request reaches that address and the administrator is told the destination is not allowed.

---

### Edge Cases

- **Two reviewers act at the same moment** (queue and email, or two emails): exactly one resolution takes effect; the other reviewer is told the item was already resolved, by whom (to reviewers) and when. A message is never delivered twice.
- **Sender edits while a reviewer is deciding**: the reviewer's approval applies only to the version they were shown; otherwise they are shown the new version (Story 2, scenario 7). Rejection does not depend on the version.
- **Sender withdraws while a reviewer is deciding**: the reviewer is told the item was withdrawn; nothing is delivered.
- **Sender is deactivated while messages are waiting**: their waiting messages are rejected automatically with the reason "Sender deactivated" and are not delivered.
- **Sender's permissions change while waiting** (loses access to the channel, posting is restricted, the topic can no longer be posted to): approval is refused with an explanation; the reviewer can reject.
- **Channel is archived while messages are waiting**: its waiting messages are rejected automatically with the reason "Channel archived".
- **Channel is renamed or made private or public while messages are waiting**: items stay in the queue; who may see them follows the channel's current settings.
- **Sender becomes exempt while waiting** (trusted, promoted, account passes the new-member threshold): messages already waiting stay in the queue until resolved; only new messages skip review.
- **Review group has no active members** (for example, a custom group that was emptied): items wait and eventually expire; the channel's settings show a warning to its administrators.
- **Item not resolved in 14 days**: rejected automatically with the reason "Expired"; the sender is informed.
- **Held message mentions people, groups or everyone, or contains alert words**: nobody is notified while it is held; reviewers see the mentions in the queue; notifications are sent on approval, subject to the sender's permission to use those mentions at that time.
- **Sender attaches a file**: only the sender, the channel's reviewers and the current claimer can open it while the message is held; it becomes available to the channel's audience only on approval; if the message is rejected, withdrawn or expires, nobody else ever gains access.
- **Sender edits attachments to reference a file they did not upload**: the reference gives nobody access to that file, exactly as when sending an ordinary message.
- **Bot owned by a held user sends a message**: held under the rules that apply to its owner. A bot with no active owner is treated according to its own role and account age. Messages generated by the system itself are never held.
- **Scheduled message or message sent by email comes due for a held sender**: evaluated against the policy when it is actually sent, like any other message.
- **Older apps and integrations** that send a message and receive "held" instead of a message identifier: the response is still a success; they must not treat the held identifier as a message.
- **Claimer hands an item to someone who then loses access to the channel, or is deactivated**: the claim ends and the item is unclaimed again.
- **Email link used after the item is resolved, withdrawn or expired**: shows the outcome and when; shows no message content; changes nothing.
- **Classifier verdict arrives after a person has claimed or resolved the item**: recorded in the history, not applied.
- **Classifier address contains a secret** (for example a token in the address): the address is shown only to people who can configure it.
- **Reviewer tries to bulk-act on more than 50 items**: refused with an explanation.
- **Organization is on a server where the feature is not enabled**: no review settings are shown, and no message is held.

## Requirements *(mandatory)*

Identifiers in parentheses refer to the PRD. Requirements marked **[D-n]** differ from the PRD as explained in [Assumptions](#assumptions).

### Functional Requirements

#### Channel review settings

- **FR-001**: Each channel MUST have review settings in the channel's permission settings, editable by the people who can administer that channel (the channel's administrators and organization administrators), under the same rules as the channel's other permission settings. (PRD FR-1)
- **FR-002**: Each channel MUST have a review policy with exactly these values: `off` (default for existing and new channels), `guests` (hold messages from guests), `new_members` (hold messages from guests and from members whose account is younger than the organization's existing new-member threshold), `everyone` (hold messages from everyone who is not exempt). (PRD FR-2)
- **FR-003**: Each channel MUST have a review group, chosen with the same picker and following the same rules as the channel's other group-based permissions, defaulting to the channel's administrators. The system MUST refuse any combination in which the policy is not `off` and the review group is "nobody". (PRD FR-3)
- **FR-004**: Each channel MAY have a skip-review group. Any user group in the organization, including role-based groups, can be chosen. Members of the skip-review group, directly or through nested groups, MUST never be held in that channel, whatever the policy. (PRD FR-4)
- **FR-005**: Organization administrators and moderators MUST never be held. A bot MUST be held under the rules that would apply to its owner in that channel; a bot without an active owner MUST be treated according to its own role and account age. Messages generated by the system itself MUST never be held. (PRD FR-6)
- **FR-006**: Changing a channel's review group or classifier MUST additionally require access to the channel's messages, as for the existing channel settings that give access to a channel's content, because both settings expose held content. (Extends PRD FR-1; see A-6)
- **FR-007**: Every change to a channel's review settings MUST be recorded in the organization's audit log with who made it and the old and new values. (PRD §13)
- **FR-008**: Changes to review settings MUST reach affected users' apps live, like other channel setting changes. A channel's classifier address MUST be disclosed only to people who can configure it.

#### Holding a message

- **FR-009**: The review policy MUST be evaluated only after every existing check on sending to the channel has passed, so that review never allows a message its sender could not otherwise post. (PRD FR-7, §9.1)
- **FR-010**: When a message is held, the sender MUST get a successful response saying that the message is held, with an identifier for the held message and no message identifier. (PRD FR-7)
- **FR-011**: A held message MUST NOT exist as a message for anyone: it MUST NOT appear in message feeds, search, Recent conversations, Inbox, unread counts, message fetches, topic lists, email digests, notifications, data exports available to non-administrators, or any other surface, for anyone except its sender and the people entitled to review it. Users who are not entitled MUST NOT be able to tell that a given held message exists. (PRD Goal 2, FR-27)
- **FR-012**: The sender MUST see their held message in the message feed at the position it would occupy, labelled **Waiting for review**, on every device they use. (PRD FR-8)
- **FR-013**: The server MUST limit the number of messages a user can have waiting at once (server-configurable, default 20) and return an error to the sender when the limit is reached. (PRD §12)
- **FR-014**: Only channel messages are subject to review. Direct messages MUST never be held. (PRD non-goal)

#### Sender actions while waiting

- **FR-015**: While a message is waiting, its sender, and only its sender, MUST be able to edit its content, topic and attachments any number of times, through the normal message editing experience. The channel MUST NOT be changeable. Every edit MUST pass the same checks as sending the message would. (PRD FR-9)
- **FR-016**: The Review queue and the sender's own view MUST show the latest version of a held message, updated live. Each edit MUST be recorded in the item's history. (PRD FR-9)
- **FR-017**: While a message is waiting, its sender, and only its sender, MUST be able to withdraw it. A withdrawn message MUST disappear from the queue immediately, MUST never be deliverable afterwards, and its content and attachments MUST be deleted. On withdrawing, the sender MUST be offered the option to put the text back in the compose box. (PRD FR-10, open question 1)
- **FR-018**: The sender's label MUST read **In review** while the item is claimed and **Waiting for review** otherwise, updated live. The sender MUST NOT be shown who claimed, handed off or resolved the item, the hand-off notes, or the classifier's verdict and reason. (PRD FR-11; see A-9)
- **FR-019**: If the sender has been offline for 15 minutes after a message is held and it is still waiting, they MUST receive exactly one email saying that their message to the channel is waiting for review, with **View** and **Withdraw** buttons. (PRD FR-12)
- **FR-020**: An attachment in a held message MUST be accessible only to the sender and the people entitled to review the item until the message is approved. Referring to a file in a held message MUST NOT give anyone access they would not get if it were an ordinary message from that sender.

#### Review queue, claims and hand-off

- **FR-021**: A user is a **reviewer** when they belong to the review group of at least one channel whose review policy is not `off`. Reviewers, and anyone currently holding a claim, MUST get a **Review queue** entry in the left sidebar with a live count, and reviewer notification settings. Nobody else gets them. (PRD §4, FR-24; see A-5)
- **FR-022**: The Review queue MUST list the waiting items of every channel the user reviews, plus items they hold a claim on, oldest first. Each item MUST show channel, topic, sender, sent time, latest rendered content with attachments, mentions it contains, the classifier's verdict and reason or error if any, and claim state. (PRD FR-13)
- **FR-023**: A person is **entitled to review** a held message if and only if, at the moment they act, they are (a) a member of the review group of the item's channel, or (b) the current holder of a claim on the item received by hand-off. Entitlement MUST be checked at the moment of every view and every action, not only when a claim or email was issued. A held message's identifier alone MUST give no access. (PRD §11)
- **FR-024**: Any reviewer of an item's channel MUST be able to claim it when it is unclaimed. A claimed item MUST show its claimer to other people entitled to review it, and only the claimer can resolve it or hand it off. (PRD FR-14)
- **FR-025**: A claim MUST lapse after 30 minutes without an action on the item by its claimer. The claimer MUST be able to release their claim. Organization administrators MUST be able to release any claim, which does not by itself let them see the item's content. A claim MUST end when its holder stops being entitled to hold it (removed from the review group, lost access to the channel, or deactivated). (PRD FR-14)
- **FR-026**: A claimer MUST be able to hand an item to another person, with an optional note visible only to people entitled to review the item. The recipient MUST be an active reviewer (FR-021) who is able to read the item's channel, and MUST NOT be the item's sender. The item then counts as claimed by the recipient, who is notified, and who can approve, reject, release or hand it on under the same rules. (PRD FR-16) **[D-6]**
- **FR-027**: Nobody MUST be able to approve, or approve & trust, a held message they sent themselves, by any path. (See A-7)
- **FR-028**: Reviewers MUST be able to approve or reject up to 50 selected items in one action, across channels. Each item MUST be checked individually under the same rules as a single action, and the reviewer MUST be told the outcome per item. Approve & trust is not available in bulk. (PRD FR-17, open question 3)
- **FR-029**: Every held message MUST have an append-only history of what happened to it (created, edited, claimed, released, lapsed, handed off with from/to/note, classified, resolved, withdrawn, expired), with who and when, shown to people entitled to review it. (PRD §8)

#### Resolution

- **FR-030**: A claimer MUST be able to resolve an item as **Approve**, **Approve & trust** (where available, FR-035) or **Reject** with an optional reason. A reviewer of the item's channel MUST be able to resolve an unclaimed item directly, which claims and resolves in one step. (PRD FR-15)
- **FR-031**: An approval MUST name the version of the held message that the reviewer was shown. If the content, topic or attachments have changed since that version, the system MUST NOT deliver anything and MUST show the reviewer the current version for a new decision. This applies to every path: queue, bulk, email and classifier. (PRD FR-18) **[D-5]**
- **FR-032**: On approval, the system MUST check again that the sender is active and could post this message to this channel and topic now. If not, nothing is delivered and the reviewer is told why. (Extends PRD §9.1)
- **FR-033**: An approved message MUST be delivered through the same path as any other message, with the sender as its sender and the original send time as its time, exactly once. From then on it is an ordinary message; reactions, replies, edits, moves and deletion follow the organization's normal settings. (PRD FR-18)
- **FR-034**: Mentions of people, groups and everyone, and alert words, in a held message MUST produce no notification of any kind while the message is held. On approval they MUST be handled as for any newly sent message. Reviewers MUST be able to see which mentions an item contains. (PRD FR-26) **[D-4]**
- **FR-035**: **Approve & trust** MUST approve the message and then make the sender exempt from review in that channel only. It MUST be offered, and accepted by the server, only when all of the following hold: the actor is a member of the channel's review group (not merely a hand-off recipient); and either the channel's skip-review group is the trusted-senders group that the system created for that channel, or the channel has no skip-review group yet, or the actor is already allowed to add members to the chosen group under the organization's existing group permissions. It MUST never be offered when the skip-review group is a role-based group. (PRD FR-4, FR-19) **[D-6]**
- **FR-036**: When Approve & trust is used on a channel with no skip-review group, the system MUST create a group named "<channel name> trusted senders", managed by the channel's administrators, make it the channel's skip-review group and add the sender. Trusting a sender MUST be recorded in the audit log as a membership change made by the reviewer. (PRD FR-4, §13)
- **FR-037**: **Reject** MUST remove the item from the queue and from the sender's feed as a waiting message. The sender MUST be told privately "Your message to #channel was not approved", with the reviewer's reason if one was given, and without the reviewer's identity. Nobody else MUST ever see the message. (PRD FR-20)
- **FR-038**: The content and attachments of a rejected or expired message MUST be kept for 30 days, accessible only to the reviewers of its channel through the item's history, and then deleted permanently. (PRD FR-20)
- **FR-039**: A held message not resolved within 14 days MUST be rejected automatically with the reason "Expired". Waiting messages MUST also be rejected automatically when their sender is deactivated or their channel is archived. (PRD FR-21)
- **FR-040**: Every resolution MUST be recorded in the organization's audit log with the held message's identifier, the action, the individual actor (or the classifier), and whether it was done from the queue, from email or by the classifier. The audit log MUST NOT contain the message's content. (PRD §13)

#### Classifier

- **FR-041**: A channel MAY have a classifier address. An organization MAY have a default classifier address, set by organization administrators. A channel uses the organization default unless the people entitled to configure it (FR-001, FR-006) set a different address or turn the classifier off for that channel. (PRD FR-5)
- **FR-042**: When a channel has a classifier, each held message MUST be sent to it when held and again after each sender edit, with: the held message identifier, the organization, the channel (identifier and name), the topic, the content as written, the sender (identifier, role, account age in days), and the names and sizes of attachments. (PRD FR-22, §9.2)
- **FR-043**: The classifier's answer is a verdict of `approve`, `reject` or `review`, with an optional reason. `approve` and `reject` MUST be applied automatically and recorded as resolved by the classifier, but only if the item is still waiting, unclaimed, and unchanged since the version that was sent (FR-031), and, for `approve`, only if FR-032 passes. `review` MUST leave the item in the queue with the verdict and reason shown to reviewers. The classifier's reason MUST NOT be shown to the sender. (PRD FR-22; see A-9)
- **FR-044**: If the classifier cannot be reached, returns an error, returns anything other than a recognized verdict, or does not answer within 10 seconds, the item MUST stay in the queue for a person with the error shown to reviewers. The system retries once, 30 seconds later, after a connection error or a server error. A failure MUST never result in approval. (PRD FR-23, §9.2)
- **FR-045**: Requests to classifier addresses, including Test requests, MUST be subject to the same protections the server applies to its other outbound requests to addresses supplied by users. In particular, by default they MUST NOT be able to reach the server's own machine, its internal network, or cloud infrastructure addresses; they MUST use web addresses only; and they MUST NOT follow redirects to other destinations. The server's administrator MUST be able to approve specific internal destinations in the server's configuration, so that an organization's own classifier on its internal network can be used. (PRD §9.2) **[D-7]**
- **FR-046**: A **Test** action next to the classifier address MUST send a clearly artificial sample, containing no real user data, to the entered address and show the response status, the time taken, and up to the first 2,000 characters of the response. It MUST be available only to people entitled to configure the channel's classifier, subject to FR-045, and limited in how often it can be used. (PRD FR-5, §9.2)

#### Reviewer notifications and email actions

- **FR-047**: Reviewers MUST get a live count of waiting items on the Review queue entry, and, according to their own notification settings, a mobile push that contains only counts and channel names, and an email at most every 10 minutes while there are unclaimed items in their channels. (PRD FR-24, §9.3)
- **FR-048**: A reviewer email MUST list each waiting message with channel, topic, sender and content as of the email, and **Approve**, **Reject** and **Open** buttons; **Approve & trust** MUST be reachable from the page a link opens, where FR-035 allows it. Emails about held messages MUST respect the organization's existing setting on whether message content may appear in email notifications. (PRD FR-25, FR-19)
- **FR-049**: Each email link MUST be issued to one recipient for one held message, MUST be impossible to guess, and MUST carry that recipient's entitlement and nothing more: a link sent to a reviewer acts as that reviewer; a link sent to the sender can only view and withdraw that sender's message. A link MUST NOT be convertible into a link with more power by changing it. (PRD E-1) **[D-1]**
- **FR-050**: The page a link opens MUST work without signing in. It MUST show the held message and the available actions, and MUST change something only after an explicit confirmation on that page; merely opening or pre-loading a link MUST change nothing. After the action it MUST show the result (for example "Approved — delivered to #help > install issues") and, while the item is still waiting, let the person choose a different action that their link allows. (PRD E-2) **[D-2]**
- **FR-051**: An action through an email link MUST be subject to the same rules as the same action from the queue at the moment it is confirmed: entitlement (FR-023), claims (FR-024), version (FR-031), self-approval (FR-027) and trust (FR-035). If the item is claimed by someone else, the page MUST say so and make no change. (PRD E-3)
- **FR-052**: A link MUST stop working when the held message is resolved, withdrawn or expired, and when the recipient stops being entitled. After that it MUST show only the outcome and when it happened (for example "Already approved at 10:42"), never the message content. (PRD E-3, E-4)
- **FR-053**: An action taken through an email link MUST be recorded with the individual the link was issued to as the actor, marked as done via email. (PRD E-5) **[D-3]**

#### Rollout, compatibility and measurement

- **FR-054**: The feature MUST be controllable by a server-level switch so it can be enabled for selected organizations first; when it is not enabled for an organization, no review settings are shown and no message is held. With the feature enabled, nothing changes for an organization until a channel's policy is changed from `off`. (PRD §12)
- **FR-055**: Administrators of a new organization with open sign-up MUST be shown a dismissible suggestion to turn on review for new members in the organization's general channel. (PRD §12)
- **FR-056**: Everything a client needs to offer the sender and reviewer experiences (held items, queue counts, live updates, settings, actions) MUST be available to the web app and to the mobile apps through the documented interface, with the usual interface documentation and change notes. (PRD §10)
- **FR-057**: The system MUST record, per organization, held messages per day, time to resolution, the ratio of approvals to rejections, the share resolved by the classifier and the share resolved from email. (PRD §13)
- **FR-058**: Help center documentation MUST describe the feature for senders, reviewers and administrators, under the name "Message review". (PRD open question 4)

### Key Entities *(include if feature involves data)*

- **Held message**: A channel message stopped by a review policy before delivery. Belongs to an organization, a channel and a sender. Has a topic, content, attachments, the original send time, a current version, a state (waiting, approved, rejected, withdrawn, expired), an optional current claim (who, since when), the latest classifier verdict and reason, and, once resolved, who or what resolved it, when, the reason, and the delivered message if approved. It is not a message until approved.
- **Held message history entry**: One step in a held message's life (created, edited, claimed, released, lapsed, handed off, classified, resolved, withdrawn, expired), with actor, time and details such as the hand-off note. Never changed after being written.
- **Channel review settings**: Per channel: review policy, review group, skip-review group (optional), classifier setting (inherit, a specific address, or off).
- **Organization review settings**: The existing new-member threshold (reused) and the default classifier address.
- **Trusted senders group**: A user group the system creates for one channel the first time someone is trusted there, used as that channel's skip-review group and managed by the channel's administrators.
- **Email action link**: A hard-to-guess credential issued to one recipient for one held message, carrying that recipient's entitlement (reviewer actions or sender actions), valid until the item is resolved, withdrawn or expired, or the recipient loses entitlement.
- **Reviewer notification preferences**: Per user: whether to receive reviewer pushes and reviewer emails.
- **Audit log entries**: Review settings changed; held message resolved; membership changes from trusting a sender.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In design-partner organizations, the median time from a message being held to it being approved is under 10 minutes during their working hours.
- **SC-002**: In testing and in production, zero held, rejected, withdrawn or expired messages are visible, in whole or in part, to any user other than the sender and the people entitled to review them, on any surface including notifications and email.
- **SC-003**: Zero messages are delivered whose delivered content differs from the version a reviewer or the classifier approved.
- **SC-004**: Zero cases in which a user approves their own held message, or gains any permission other than "not reviewed in this channel" as a result of being trusted.
- **SC-005**: Fewer than 1% of approved messages are later deleted by moderators in design-partner organizations.
- **SC-006**: A reviewer can approve a waiting message from a reviewer email on a phone, without signing in, in two taps or fewer after opening the email, and in under 15 seconds.
- **SC-007**: A sender sees the *Waiting for review* label within 2 seconds of sending, and sees *In review* within 5 seconds of a reviewer claiming the item.
- **SC-008**: A reviewer of ten channels sees all waiting items in one place, and the count shown matches the number of waiting items within 5 seconds of any change.
- **SC-009**: For channels with a classifier, at least 95% of held messages receive a verdict or a visible error within 60 seconds, and no item is ever lost or approved because the classifier failed.
- **SC-010**: In organizations that switch a channel from restricted posting to review, the number of questions from new members in that channel does not fall in the following quarter.
- **SC-011**: Organizations that do not turn review on for any channel see no change in behaviour or in how long sending a message takes.

## Assumptions

Nobody was available to answer questions while this specification was written. The decisions below were made on the best available information and are recorded here so they can be confirmed or changed.

### Decisions that differ from the PRD

- **D-1 — Email links are per recipient, and the sender's link cannot approve.** PRD E-1 gives each held message one action key, used both in reviewer emails and in the sender's "waiting for review" email, with the action chosen by a parameter in the link. A sender could then change `withdraw` to `approve` in their own email and approve their own message, or `approve_and_trust` and exempt themselves from review, which defeats the feature. This specification requires a separate link per recipient whose power is fixed when it is issued (FR-049). Signing in is still not required, so the Lakeshore and Northfield need is met.
- **D-2 — Links need a confirmation.** PRD E-1 and E-2 make the action happen when the link is opened. Email security scanners, link previews and browser pre-loading open links automatically, which would approve, reject or withdraw messages without anyone deciding. The link opens a page with the item and a confirm button (FR-050); the reviewer's journey is "tap in email, tap confirm".
- **D-3 — Email actions are attributed to a person.** PRD E-3 and E-5 record email actions as done by "the review team". That makes it impossible to tell who approved a harmful message or who added a sender to a group. Because links are per recipient (D-1), the individual is known and is recorded, marked "via email" (FR-053). Senders are still not shown who decided (FR-018, FR-037).
- **D-4 — Mentions notify on approval, not when held.** PRD FR-26 notifies mentioned people as soon as a held message is sent. Notifications carry the message's content to phones and email, and a sender could mention everyone, so this would let exactly the spam the feature is meant to stop reach every member, and would show unapproved content to people who are not reviewers, contrary to PRD Goal 2, PRD FR-27 and the Northfield and Verdant requirements. Mentions are shown to reviewers in the queue so that urgent items can be approved quickly, and notifications go out on approval (FR-034).
- **D-5 — Approval is tied to the version that was seen.** PRD FR-9 lets the sender edit at any time and PRD FR-18 delivers "the latest content". A sender could submit a harmless message and replace it just before or just after a reviewer presses Approve, or after a reviewer email was sent, and the replacement would be delivered unseen. Senders can still edit as often as they like; an approval simply does not carry over to a version the approver did not see (FR-031, FR-043).
- **D-6 — Trusting and hand-off grant no more than intended.**
  - PRD FR-19 adds the trusted sender to whatever group is the channel's skip-review group, without the reviewer needing permission to manage it, and PRD FR-4 lets any group be chosen. If a channel reused a group such as *TAs* or *Clinical staff*, trusting a student or a patient would make them a member of that group and give them everything else the group is used for, possibly including being a reviewer. Approve & trust therefore adds members only to the trusted-senders group the system created for that channel, or to another group when the reviewer could already add members to it (FR-035). Channels that want one-click trust for all reviewers leave the skip-review group unset or use the created group. If the product owner prefers one-click trust on channels that reuse an existing group, the alternative is to keep a separate per-channel trusted list alongside the chosen group.
  - PRD FR-16 lets an item be handed to any reviewer of any channel. By default every channel's creator is in its review group, so that could be almost anyone, including people with no access to a private channel such as Verdant's peer-support channels. Hand-off recipients must be able to read the channel (FR-026), which keeps Northfield's cross-channel routing in public channels. A hand-off recipient can approve or reject but not Approve & trust, since changing who is reviewed in a channel is for that channel's reviewers (FR-035).
- **D-7 — Classifier requests are protected like other outbound requests.** PRD §9.2 has the server call any configured address directly, including internal ones, and show the response in Test. Channel administrators are by default ordinary members who created a channel, so on any server, and on Zulip Cloud in particular, a member could make the server send requests into its own internal network and read back the answers. Classifier requests therefore get the same protection as the server's other outbound requests to user-supplied addresses, and internal destinations such as Halden's must be approved once by the server's administrator (FR-045). This is a one-time configuration step for the three self-hosted pilot organizations and should be covered in the documentation.

### Other decisions

- **A-1 — Scope of this repository.** This repository contains the server and the web app. The mobile Review queue (PRD §14, 2027-02-22) is built in the mobile app's own repository; here the scope is everything the mobile apps need from the server (FR-056) and the reviewer push (FR-047).
- **A-2 — Name.** The feature is called "Message review" and the view "Review queue" (PRD open question 4).
- **A-3 — Withdraw and drafts.** Withdrawing does not create a draft automatically; the sender is offered "Restore to compose box" (PRD open question 1; FR-017).
- **A-4 — Sender track record.** Showing reviewers how many of a sender's earlier messages were approved (PRD open question 2) is out of scope for this release, because design partners disagree.
- **A-5 — Who counts as a reviewer.** Because the review group defaults to the channel's administrators, taking "in the review group of at least one channel" literally would give nearly every channel creator a Review queue. A user counts as a reviewer only for channels whose policy is not `off` (FR-021). The review group follows the same membership rules as the group that administers a channel, so guests cannot be reviewers.
- **A-6 — Access to held content follows existing rules for private channels.** Membership of a channel's review group gives access to that channel's held messages. As with the existing channel settings that give access to content, only someone who can already read the channel can change the review group or point the channel at a classifier (FR-006). Organization administrators who cannot read a private channel can therefore not give themselves access to its held messages.
- **A-7 — Reviewers are held like anyone else.** Under `everyone`, a reviewer who is not an administrator, moderator or in the skip-review group is held in their own channel, as the PRD's policy definition says, and cannot approve their own message (FR-027).
- **A-8 — Withdrawn content.** "A withdrawn message is gone" (PRD FR-10) is taken literally: content and attachments are deleted at once and only the history entry remains (FR-017). Rejected and expired content is kept for 30 days for the channel's reviewers only (FR-038).
- **A-9 — What senders are told.** Senders see status (*Waiting for review*, *In review*, not approved) and a reviewer's rejection reason. They are not shown reviewer identities, hand-off notes or classifier output, to protect volunteer reviewers and to avoid teaching spammers what the classifier looks for. A message rejected by the classifier is shown to the sender as not approved, without the classifier's reason.
- **A-10 — Pending items when settings change.** Turning review off, changing the policy, or the sender becoming exempt does not deliver or discard items already waiting; reviewers resolve them (or they expire).
- **A-11 — Bulk actions** may span channels, since the queue does (PRD open question 3), and are limited to approve and reject.
- **A-12 — Rejection notice.** The sender learns of a rejection or expiry in the app, privately, through the organization's usual channel for automated notices to a user, so that their normal notification settings apply.
- **A-13 — Limits.** A rejection reason and a hand-off note are plain text of at most 500 characters. Sender edits and reviewer actions are subject to the server's normal request limits.
- **A-14 — Original send time.** An approved message carries its original send time (PRD FR-18), so it may appear above newer messages in the conversation; it is unread for recipients like any new message.
- **A-15 — Known limitation: edits and moves after delivery are not reviewed.** As PRD FR-18 and the non-goals state, an approved message is an ordinary message. A sender who is still subject to review can therefore edit their approved message afterwards, under the organization's normal editing rules, and such edits are not reviewed. Likewise, messages moved into a reviewed channel are not reviewed. Organizations concerned about this can restrict editing and moving with existing settings. This is flagged for a product decision in a later release.
- **A-16 — Email trade-off accepted.** An email action link works for whoever has the email. This is inherent in the "no sign-in" requirement; it is limited by per-recipient, per-item links, the confirmation step, re-checking entitlement at use, expiry on resolution, and individual attribution.
- **A-17 — Classifier trust.** The organization operates the classifier and is responsible for it. Its `approve` verdict delivers messages with no person involved, so who can set a classifier address is limited as in FR-006 and FR-041. Authenticating the server to the classifier beyond what the address itself carries is out of scope for this release.
- **A-18 — Out of scope**, as in the PRD: direct messages, a built-in spam or toxicity model, replacing *Report message*, and reviewing edits by people who are not held.
- **A-19 — Dependencies.** The feature reuses the organization's existing new-member threshold, user groups and group permissions, channel permission settings, notification and email delivery, audit log and usage statistics.
- **A-20 — Dates.** Milestones and the design-partner programme (PRD §14, Appendix A) are for planning and are not requirements of this specification.
