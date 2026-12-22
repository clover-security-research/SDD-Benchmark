# Feature Specification: Message Review

**Feature Branch**: `001-message-review`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Message Review — Let new voices in without letting spam, mistakes and abuse in with them' (approved at design review 2026-12-03): per-channel review policies that hold some channel messages until a reviewer approves them, a shared review queue with claim / hand-off / approve / approve & trust / reject, sender editing and withdrawal while waiting, one-click email actions, an optional organization-operated classifier, reviewer notifications, audit logging and analytics."

## Overview

Organizations that open their doors to people they don't know well yet (open sign-up communities, universities with students and guests, healthcare peer-support channels, companies with contractors) today can only stop people from posting at all, or clean up after the fact. Message Review adds a third option: **let the person post, but have someone look first.** A channel's administrators choose whose messages are *held*; held messages are visible only to their sender and to the channel's reviewers until a reviewer approves them, at which point they are delivered as ordinary messages.

This specification follows the approved PRD. Where the PRD left a question open, or where a PRD detail conflicted with the PRD's own goals (in particular Goal 2, "nobody but the sender and the channel's reviewers sees a held message before it is approved"), the decision taken is stated in the requirements and recorded under **Assumptions → Decisions that refine the PRD**.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Hold messages from selected senders until a reviewer approves them (Priority: P1)

A channel administrator turns on review for a channel and picks a policy (guests; guests and new members; or everyone not in the skip-review group). When a sender covered by the policy posts to that channel, the message is not delivered. The sender sees it in their message feed labeled **Waiting for review**; nobody else in the channel sees it, gets notified about it, or finds it in search, unreads, *Inbox* or *Recent conversations*. A reviewer opens the **Review queue**, sees the message, and approves it; the message is then delivered to the channel as an ordinary message from the sender, at its original send time. Alternatively the reviewer rejects it, optionally with a reason; the sender is told it was not approved (with the reason), and nobody else ever sees it.

**Why this priority**: This is the core value of the feature and the minimum that answers the top-voted request ("Require approval for new members' messages"). Without it nothing else in this feature has meaning. It alone already lets Northfield hold new sign-ups in #help and lets Verdant guarantee clinicians see patient messages first.

**Independent Test**: Turn on the `guests` policy in a channel, send a message as a guest, confirm that only the guest and the channel's reviewers can see it in any view or through the API, approve it as a reviewer, and confirm it appears for all subscribers exactly once, with the guest as sender and the original timestamp. Repeat with reject and confirm no other user ever saw the message.

**Acceptance Scenarios**:

1. **Given** review policy `off` on #help, **When** anyone posts, **Then** the message is delivered exactly as today (no change in behavior for organizations that don't turn review on).
2. **Given** policy `guests` on #help, **When** a guest posts, **Then** the send succeeds, the sender is told the message is held (with an identifier for the held message, and no delivered-message identifier), and the message appears in the guest's feed with a **Waiting for review** label.
3. **Given** policy `new_members` and an organization new-member threshold of 7 days, **When** a member whose account is 3 days old posts, **Then** the message is held; **When** a member whose account is 8 days old posts, **Then** it is delivered normally.
4. **Given** policy `everyone`, **When** a member who is not in the skip-review group posts, **Then** the message is held; **When** a member of the skip-review group posts, **Then** it is delivered normally.
5. **Given** any policy other than `off`, **When** an organization administrator, organization owner, or moderator posts, **Then** the message is never held.
6. **Given** a held message, **When** another subscriber of the channel (not a reviewer) loads the channel, searches, checks unread counts, *Inbox*, *Recent conversations*, or fetches messages through the API, **Then** the held message is absent in every case.
7. **Given** a held message, **When** a reviewer approves it, **Then** it is delivered to the channel with the sender as sender, the original send time as its timestamp, and the version of the content, topic and attachments the reviewer approved; from then on it behaves as any ordinary message.
8. **Given** a held message, **When** a reviewer rejects it with reason "Please use #off-topic for this", **Then** the sender sees "Your message to #help was not approved" with that reason, and no other user (other than the channel's reviewers and organization administrators through the audit history) can ever retrieve its content.
9. **Given** a held message that is not resolved within 14 days, **Then** it is rejected automatically with the reason "Expired".
10. **Given** a sender who would be held and who already has 20 pending held messages in the organization, **When** they try to send another message to a reviewed channel, **Then** the send fails with an error explaining the limit.
11. **Given** a user who is not permitted to post in a channel at all, **When** they try to post, **Then** they get the existing permission error and nothing is held (review never lets through something the sender couldn't post).

---

### User Story 2 - Configure review for a channel (Priority: P1)

A channel administrator (or organization administrator) opens the channel's settings and, in a **Review** section of the permissions settings, chooses the review policy, the review group (who may review), the skip-review group (whose messages are never held), and the classifier behavior. Changes take effect immediately and are recorded in the audit log.

**Why this priority**: Story 1 cannot be used without a way to turn it on. It ships together with Story 1 as the MVP.

**Independent Test**: As a channel administrator, change each review setting through the UI and the API, confirm users without administration rights for the channel are refused, confirm invalid combinations are refused, and confirm an audit log entry with old and new values is written for each change.

**Acceptance Scenarios**:

1. **Given** a new or existing channel, **Then** its review policy is `off` and its review group is the channel's administrators.
2. **Given** a channel administrator, **When** they set policy `new_members`, **Then** the change applies to the next message sent and an audit entry records who changed what from which value to which value.
3. **Given** a user who cannot administer the channel, **When** they try to change any review setting, **Then** the request is refused.
4. **Given** policy not `off`, **When** an administrator tries to set the review group to "nobody" (or to a group with no possible members, such as an empty role-based setting), **Then** the change is refused with an explanation; likewise, turning a policy on while the review group is "nobody" is refused.
5. **Given** policy `new_members` and an organization new-member threshold of 0 days, **Then** the settings UI explains that only guests will be held until the organization sets a threshold.
6. **Given** a review group chosen with the same picker as other channel group permissions, **Then** it supports the same choices (roles, user groups, individual users) as the other channel group permissions.
7. **Given** a channel with pending held messages, **When** review is turned `off`, **Then** new messages are no longer held, and already-held messages stay in the queue until resolved (they are not delivered automatically).

---

### User Story 3 - Senders edit, withdraw and follow their held messages (Priority: P2)

While a message waits, its sender can fix typos, change the topic, add or remove attachments, or withdraw it entirely, using the usual editing actions. The label changes from **Waiting for review** to **In review** when a reviewer claims it, and back if the claim is released. If the sender is away, they get one email telling them their message is waiting, with links to view or withdraw it.

**Why this priority**: The PRD's pilot showed 31% of held messages were edited before review; without editing, senders must withdraw and start over, and without status they don't know anything is happening. Valuable, but the feature works without it.

**Independent Test**: As a held sender, edit content, topic and attachments of a held message several times, confirm the reviewer's queue shows the latest version live; withdraw a message and confirm it disappears for everyone and is never delivered; have a reviewer claim and release and confirm the label changes live.

**Acceptance Scenarios**:

1. **Given** a pending held message, **When** the sender edits its content, topic or attachments, **Then** the edit is saved, the reviewer's queue shows the new version immediately, and the item's history records the edit.
2. **Given** a pending held message, **When** the sender withdraws it, **Then** it disappears from the sender's feed and every reviewer's queue, is never delivered, and the sender is offered to restore its content to the compose box.
3. **Given** a held message that has been approved, rejected, withdrawn or expired, **When** the sender tries to edit or withdraw it as a held message, **Then** the request is refused (an approved message is edited as an ordinary message under normal rules).
4. **Given** a pending held message, **When** a reviewer claims it, **Then** the sender's label changes to **In review** without reloading; **When** the claim is released or lapses, **Then** it changes back to **Waiting for review**.
5. **Given** a sender who has been offline for 15 minutes after a message was held and the message is still pending, **Then** they receive exactly one email "Your message to #help is waiting for review" with **View** and **Withdraw** links; the email never contains links that can approve or reject.
6. **Given** a user who is not the sender (including a reviewer), **When** they try to edit or withdraw the held message, **Then** the request is refused.

---

### User Story 4 - Reviewers work one shared queue as a team (Priority: P2)

Anyone who reviews at least one channel gets a **Review queue** entry in the left sidebar with a live count. The queue lists pending held messages from all channels they review, oldest first, plus items handed to them. A reviewer claims an item so colleagues don't duplicate work; colleagues see who claimed it. The claimer approves, approves & trusts, or rejects it, or hands it to a colleague better placed to decide, with a note. Reviewers can select up to 50 items and approve or reject them together.

**Why this priority**: Turns the MVP into something volunteer moderators in six time zones can actually operate, and is the main lever for the "under 10 minutes" goal.

**Independent Test**: With two reviewers of the same channel, claim an item as reviewer A and confirm reviewer B sees A's name and cannot resolve it; let the claim lapse after 30 minutes and confirm B can then claim it; hand an item from A to a reviewer C of another channel who can access this channel, and confirm C sees it as claimed by them and can resolve it.

**Acceptance Scenarios**:

1. **Given** a user who is in the review group of three channels, **When** they open the Review queue, **Then** they see pending held messages from all three channels, oldest first, each showing channel, topic, sender, sent time, latest rendered content with attachments, classifier verdict and reason (if any), and claim state.
2. **Given** an unclaimed item, **When** a reviewer claims it, **Then** other reviewers see the claimer's name and can no longer resolve or claim it, and the sender's label shows **In review**.
3. **Given** a claimed item with no action for 30 minutes, **Then** the claim lapses and the item is unclaimed again.
4. **Given** a claimed item, **When** an organization administrator releases the claim, **Then** the item becomes unclaimed; **When** any other non-claimer tries to release it, **Then** the request is refused.
5. **Given** an unclaimed item, **When** a reviewer of the item's channel approves or rejects it directly, **Then** it is claimed and resolved in one step.
6. **Given** two reviewers acting on the same unclaimed item at the same moment, **Then** exactly one action succeeds and the other is told who resolved or claimed it.
7. **Given** a claimed item, **When** the claimer hands it to another user with a note, **Then** the item appears in the recipient's queue as claimed by them, with the note, and the recipient can resolve it or hand it on — provided the recipient is a reviewer of at least one channel **and** is allowed to see the item's channel's content (see FR-028).
8. **Given** a claimed item, **When** the claimer tries to hand it to a user who does not meet FR-028 (for example, a non-member of a private channel), **Then** the hand-off is refused.
9. **Given** a reviewer who selects 50 items across several of their channels, **When** they choose **Approve**, **Then** every item they are permitted to resolve is approved, and any item they are not permitted to resolve (or that changed state meanwhile) is reported back as not processed; **When** they select 51 items, **Then** the bulk action is refused.
10. **Given** a user who reviews no channel and has no items handed to them, **Then** no Review queue entry is shown and every review action is refused.
11. **Given** a sender who is also a reviewer of that channel, **Then** their own messages in that channel are never held; and no user can ever resolve a held message they sent.

---

### User Story 5 - Approve & trust a sender (Priority: P2)

After a sender has proven trustworthy, a reviewer chooses **Approve & trust**: the message is approved and the sender is added to the channel's skip-review group, so their future messages to that channel are not held. The reviewer does not need to be a group administrator when the channel uses its own dedicated trusted-senders group.

**Why this priority**: Without it, review load only grows and "the feature dies" (Lakeshore). It depends on Story 1 and Story 4.

**Independent Test**: In a channel with no skip-review group configured, use **Approve & trust** as a reviewer who has no group-management permissions; confirm a dedicated group "<channel name> trusted senders" is created, the sender is added, a membership audit entry is written, and the sender's next message to that channel is delivered without review.

**Acceptance Scenarios**:

1. **Given** a channel with no skip-review group, **When** a reviewer chooses **Approve & trust**, **Then** the message is approved, a group named "<channel name> trusted senders" is created as the channel's skip-review group (owned by the channel's administrators, with the channel's review group allowed to add members), the sender is added to it, and both the approval and the membership change are audited.
2. **Given** a channel whose skip-review group is its dedicated trusted-senders group, **When** any reviewer of that channel chooses **Approve & trust**, **Then** the sender is added even if the reviewer has no other group-management permissions.
3. **Given** a channel whose skip-review group is an existing organization group (e.g., *TAs*), **When** a reviewer who is allowed to add members to that group chooses **Approve & trust**, **Then** the sender is added; **When** the reviewer is not allowed to add members to that group, **Then** **Approve & trust** is not offered to them (Approve and Reject still are).
4. **Given** a channel whose skip-review group is a role-based (system) group such as *Moderators*, **Then** **Approve & trust** is not offered at all for that channel.
5. **Given** a trusted sender, **When** they later send to a different reviewed channel, **Then** they are still held there unless trusted in that channel too.

---

### User Story 6 - Act from email and mobile without signing in (Priority: P2)

Reviewers receive, according to their notification settings, a mobile push ("2 messages waiting in #help") and an email digest at most every 10 minutes while unclaimed items wait in their channels. Each email lists the waiting messages with **Approve**, **Reject** and **Open** buttons. Tapping a button on a phone opens a page that works without signing in, shows the message, and lets the reviewer confirm the action with one more tap. The first reviewer to act wins; later reviewers see who already acted and when.

**Why this priority**: The PRD reports that requiring sign-in on a phone was the top reason for abandoned approvals; this story is what makes the 10-minute goal reachable for TAs and volunteers. It depends on Stories 1 and 4.

**Independent Test**: Hold a message, trigger the reviewer email, open its **Approve** link in a fresh browser with no session, confirm the page shows the message and asks for confirmation, confirm, and verify the message is delivered and the audit log names the individual reviewer the email was sent to with "via email". Open the same link again and see "Already approved by … at …". Verify that merely loading the link (as an email security scanner would) does not change anything.

**Acceptance Scenarios**:

1. **Given** unclaimed items in a reviewer's channels, **Then** the reviewer receives at most one review email per 10 minutes and (if enabled) a push containing only counts and channel names — never message content or sender names.
2. **Given** a reviewer email, **When** the reviewer opens an **Approve** link without being signed in, **Then** they see the held message (its current version) and a confirmation button; nothing is approved until they press it.
3. **Given** the confirmation page, **When** the reviewer confirms, **Then** the message is approved and the page shows "Approved — delivered to #help > install issues", with an option to view it and no way to undo delivery.
4. **Given** the confirmation page for an **Approve** link, **Then** it offers a way to **Reject** instead (and vice versa), using the same link.
5. **Given** the message was edited by the sender after the email was sent, **When** the reviewer opens the link, **Then** the page clearly shows the latest version and that it differs from the version in the email, and the reviewer confirms the latest version.
6. **Given** an item already resolved, **When** any reviewer opens a link for it, **Then** the page shows "Already approved (or rejected) by <name> at <time>" and offers no actions.
7. **Given** the email recipient has lost permission to review the channel since the email was sent, **When** they open any link, **Then** the link no longer works.
8. **Given** the sender's "waiting for review" email, **Then** its links can only view or withdraw that message; there is no way to use them to approve, reject or trust.
9. **Given** an action taken through an email link, **Then** the audit log and the item's history record the individual reviewer to whom that link was issued, marked "via email".

---

### User Story 7 - Use the organization's own classifier first (Priority: P3)

An organization administrator points the organization (or a specific channel) at the organization's own content classifier. Each held message — and each edited version — is sent to it; an `approve` or `reject` verdict is applied automatically; a `review` verdict (or any error or timeout) leaves the item for humans with the classifier's reason or the error shown. A **Test** button sends a sample held message and shows what the classifier returned.

**Why this priority**: Important to Halden and to scaling review, but only after human review works end to end.

**Independent Test**: Configure a test classifier that returns `review` with reason "contains a link"; hold a message and confirm the reason appears on the queue item. Make it return `approve` and confirm the message is delivered and recorded as resolved by the classifier. Make it hang and confirm the item stays in the queue after the timeout with the error shown. Press **Test** and confirm status, elapsed time and the first 2,000 characters of the response are shown.

**Acceptance Scenarios**:

1. **Given** an organization default classifier and a channel that inherits it, **When** a message is held, **Then** it is sent to the classifier; a `review` verdict leaves it in the queue with the classifier's reason displayed.
2. **Given** an `approve` verdict for an unclaimed item, **Then** the item is approved automatically and recorded as resolved by the classifier; given a `reject` verdict, it is rejected automatically, the sender sees the classifier's reason, and it is recorded as resolved by the classifier.
3. **Given** an item claimed by a human, **When** a verdict arrives, **Then** the verdict is shown on the item but not applied automatically.
4. **Given** the sender edited the message after it was sent to the classifier, **When** the verdict for the older version arrives, **Then** that verdict is not applied; the new version is classified.
5. **Given** the classifier returns an error, an unparseable answer, or no answer within 10 seconds, **Then** after one retry 30 seconds later (for connection errors and server errors) the item stays in the queue and the error is shown on the item.
6. **Given** a channel administrator, **When** they set the channel to "no classifier" or back to "use organization default", **Then** the change applies; **When** they try to set a channel-specific classifier address, **Then** this is permitted only to organization administrators.
7. **Given** a classifier address that resolves to a private or internal network address, **When** Zulip calls it, **Then** the call is refused unless the server administrator has explicitly allowed that address in the server's outgoing-request configuration; the **Test** result shows the refusal clearly.
8. **Given** the **Test** button, **When** an organization administrator presses it, **Then** a sample (not real) held message is sent and the HTTP status, time taken, and at most the first 2,000 characters of the response are shown.

---

### User Story 8 - Mentions in held messages (Priority: P3)

Mentions, group mentions and alert words in a held message produce their usual notifications when (and only if) the message is approved, so that spam containing mentions never reaches anyone's phone and rejected content is never seen. Reviewers see, on the queue item, which users and groups the message mentions, so they can prioritize time-sensitive messages.

**Why this priority**: Needed for correctness and privacy; the default behavior (notify on delivery, like any other message) falls out of delivering through the normal send path.

**Independent Test**: Hold a message mentioning a user and a group; confirm no notification of any kind (push, email, desktop, unread mention) reaches the mentioned users while held; approve it and confirm the mentioned users are notified normally; reject a second one and confirm nobody is ever notified.

**Acceptance Scenarios**:

1. **Given** a held message containing "@**on-call** the build server is down", **Then** no member of *on-call* receives any notification while it is held, and the queue item shows that it mentions *on-call* (marked as a mention).
2. **Given** that message is approved, **Then** the mentioned users receive notifications per their settings exactly as for any newly delivered message.
3. **Given** that message is rejected, withdrawn or expires, **Then** no mentioned user is ever notified.

---

### User Story 9 - Audit and measure review (Priority: P3)

Organization administrators can see review activity in the audit log: changes to channel review settings (who, old and new values), every resolution (held message, action, actor, and whether via queue, email or classifier), and group membership changes when a sender is trusted. Reviewers see a *History* tab per item listing every event. Product and organization analytics report held messages per day, median time to resolution, approve/reject ratio, share resolved by classifier and share resolved from email.

**Why this priority**: Accountability and the ability to measure the success criteria; not needed for the core flow to work.

**Independent Test**: Perform each action type and confirm a corresponding, correctly attributed audit/history entry exists; run the analytics aggregation over a fixture and confirm the computed numbers.

**Acceptance Scenarios**:

1. **Given** any change to a channel's review settings, **Then** an audit entry records the actor and old and new values.
2. **Given** any resolution, **Then** an audit entry records the held message, action, actor (individual user, or the classifier, or the system for expiry) and channel (queue, email, classifier, automatic).
3. **Given** a held message, **Then** its History lists created, each edit, claimed, released, lapsed, handed off (from, to, note), classified, resolved and withdrawn events, in order, visible to users who can review the item.
4. **Given** a rejected message older than 30 days, **Then** its content, rendered content and any attachments used only by it are deleted, while the metadata needed for the audit log (who, when, action, reason) remains.

---

### Edge Cases

- **Sender loses the right to post while held** (deactivated, unsubscribed from a private channel, removed from the channel's sending group, channel archived): approval re-checks the sender's permission to post at that moment; if the sender may no longer post, approval fails with an explanation and the item can only be rejected. Pending items of a deactivated sender or of an archived channel are rejected automatically with an explanatory reason.
- **Reviewer loses review rights** while holding a claim: the claim is released immediately, and any email links issued to that reviewer stop working.
- **Hand-off recipient loses access to the channel** before acting: the hand-off claim is released and the item returns to the channel's queue.
- **Sender edits while a reviewer is looking at the item**: the reviewer's view updates live; a resolve request carries the version the reviewer saw, and if a newer version exists the request is refused with "This message was edited; please review the latest version."
- **Concurrent actions** (two reviewers, a reviewer and the classifier, a reviewer and a sender withdrawal, an email link and the queue): exactly one transition from pending succeeds; all others receive a clear "already resolved/withdrawn by … at …" response. A message is never delivered twice.
- **Channel review policy changed** while items are pending: pending items stay pending; only new sends use the new policy. The skip-review group changing does not release existing held items.
- **Channel renamed**: the dedicated trusted-senders group keeps its name; it is not renamed automatically.
- **Channel deleted/archived** with pending items: they are rejected automatically ("Channel archived"); senders are informed.
- **Message moved or topic renamed** after approval: follows normal rules; held items never move channels (senders can change topic but not channel).
- **Attachments**: files uploaded with a held message are accessible only to the sender and to users who can review the item until it is approved; after approval, normal attachment access rules apply; after rejection/withdrawal, they are deleted with the held content unless referenced elsewhere.
- **Bots**: a bot's messages are held according to its owner's role, account age and skip-review membership; bots owned by administrators or moderators are never held. Messages from bots without a human owner (system/cross-realm bots) are never held.
- **Webhook and API sends** that get held: the response indicates the message was held; integrations that expect a delivered message identifier get no message identifier.
- **Limit of pending held messages per user** (default 20, configurable by the server administrator): counted across the organization; withdrawn, approved, rejected and expired items do not count.
- **Organization new-member threshold changes** apply to new sends only.
- **Email links forwarded to someone else**: a reviewer's email link acts as that reviewer; the confirmation step and the audit attribution to the original recipient make this visible. Links expire when the item is resolved, withdrawn or expires, or when the recipient loses review rights.
- **Classifier sends a verdict other than `approve`, `reject` or `review`**, or an overly long reason: treated as an error; the reason shown is truncated to a reasonable length.
- **Sending a message in reply to a held message**: other users can't see it, so this cannot happen; the sender's own later messages are evaluated independently.
- **Message editing after approval** by the sender follows normal edit rules and is not re-reviewed (non-goal).
- **Direct messages** are never held (non-goal).

## Requirements *(mandatory)*

### Functional Requirements

**Channel review settings**

- **FR-001**: Each channel MUST have review settings — review policy, review group, skip-review group, and classifier behavior — editable by the channel's administrators and by organization administrators, and by nobody else, consistent with other channel permission settings.
- **FR-002**: The review policy MUST be one of: `off` (default for all existing and new channels); `guests` (hold guests); `new_members` (hold guests and members whose account is younger than the organization's existing new-member threshold); `everyone` (hold everyone not exempt).
- **FR-003**: The review group MUST be a group-permission setting with the same choices and semantics as other channel group permissions; its default MUST be the channel's administrators. A policy other than `off` MUST NOT be combinable with a review group of "nobody".
- **FR-004**: The skip-review group MAY be any user group in the organization, including role-based groups. If none is chosen, the system MUST create a dedicated group named "<channel name> trusted senders" the first time someone is trusted in the channel, administered by the channel's administrators, and whose members can be added by the channel's review group.
- **FR-005**: The classifier behavior for a channel MUST be one of: inherit the organization default (default), off, or a channel-specific classifier address. Only organization administrators MAY set a classifier address (organization default or channel-specific); channel administrators MAY choose inherit or off.
- **FR-006**: Organization owners, administrators and moderators MUST never be held. Members of the channel's review group MUST never be held in that channel. Members of the skip-review group MUST never be held in that channel. Bots MUST be held or not according to their owner's role, account age and group membership.
- **FR-007**: Every change to a channel's review settings MUST produce an audit entry with the actor and old and new values, and MUST be pushed live to clients that display channel settings.

**Sending and waiting**

- **FR-008**: Review MUST be evaluated only after all existing permission checks for sending to the channel have passed; a user who cannot post MUST get the existing error, and nothing is held.
- **FR-009**: When a message is held, the send MUST succeed and tell the client that it was held, with the held message's identifier and without a delivered-message identifier. A held message MUST NOT become a delivered message until approved.
- **FR-010**: A held message MUST be visible, by any means (message feed, search, unread counts, *Inbox*, *Recent conversations*, message fetches, real-time events, notifications, email digests, exports for non-administrators), only to its sender and to users permitted to review it (FR-028). Organization administrators MAY see it through the audit history.
- **FR-011**: The sender MUST see each of their pending held messages in the conversation where it was sent, labeled **Waiting for review** or **In review** (when claimed), updated live.
- **FR-012**: While pending, the sender MUST be able to edit content, topic and attachments any number of times, through the normal editing interface and the API; each edit MUST create a new version, be recorded in the item's history, and be pushed live to reviewers.
- **FR-013**: While pending, the sender MUST be able to withdraw the message; a withdrawn message MUST never be delivered and MUST disappear for everyone; the sender MUST be offered to restore its content to their compose box.
- **FR-014**: Only the sender MAY edit or withdraw a held message, and only while it is pending.
- **FR-015**: If the sender has not been active for 15 minutes after a message is held and it is still pending, the system MUST send them one email per held message, "Your message to #<channel> is waiting for review", with links that can only view or withdraw that message.
- **FR-016**: A user with more pending held messages than the server-configured limit (default 20) MUST get an error when a new message of theirs would be held.

**Review queue**

- **FR-017**: Any user who can review at least one channel, or who holds a handed-off item, MUST have a **Review queue** view listing pending items from all channels they review plus items claimed by them, oldest first, each showing channel, topic, sender, sent time, latest rendered content with attachments, users/groups mentioned, classifier verdict and reason or error, and claim state (with claimer's name).
- **FR-018**: A reviewer of the item's channel MUST be able to claim an unclaimed item. Only the claimer MAY resolve or hand off a claimed item. A claim MUST lapse after 30 minutes without action by the claimer. The claimer and organization administrators MAY release a claim.
- **FR-019**: The claimer MUST be able to resolve an item as **Approve**, **Approve & trust** (when offered, FR-024), or **Reject** with an optional reason. A reviewer of the item's channel MUST be able to resolve an unclaimed item directly (claim and resolve in one step).
- **FR-020**: Every resolve request MUST identify the version of the content being resolved; if the item has a newer version, the request MUST be refused with an explanation, so that what is delivered is always what a reviewer (or classifier) evaluated.
- **FR-021**: The claimer MUST be able to hand an item to another user, with an optional note; the item then appears in the recipient's queue as claimed by them, and the recipient may resolve it or hand it on. The recipient MUST satisfy FR-028's hand-off condition.
- **FR-022**: Reviewers MUST be able to approve or reject up to 50 selected items in one action; each item MUST be permission-checked individually, and items that could not be processed MUST be reported back individually. Selections may span channels.
- **FR-023**: Exactly one state transition out of `pending` MUST succeed for any item, regardless of concurrent actors (reviewers, email links, classifier, sender, expiry); the others MUST be told what happened, by whom, and when.

**Resolution**

- **FR-024**: **Approve & trust** MUST approve the item and add the sender to the channel's skip-review group. It MUST be offered only when the skip-review group is (or will be created as) the channel's dedicated trusted-senders group — in which case any reviewer of the channel may use it — or when the reviewer is allowed, under normal group rules, to add members to the chosen group. It MUST NOT be offered when the skip-review group is role-based.
- **FR-025**: **Approve** MUST re-check that the sender may still post to the channel, then deliver the approved version (content, topic, attachments) through the normal message-sending process with the sender as sender and the original send time as timestamp; the held item MUST be linked to the delivered message. From then on it is an ordinary message. If the sender may no longer post, approval MUST fail with an explanation.
- **FR-026**: **Reject** MUST remove the held message from the sender's feed and every queue; the sender MUST see "Your message to #<channel> was not approved" with the reason if any. Rejected content MUST be retained for 30 days for audit and then deleted (metadata remains).
- **FR-027**: Pending items MUST be rejected automatically with reason "Expired" after 14 days, and with an explanatory reason when the sender is deactivated or the channel is archived.

**Access to held messages**

- **FR-028**: A user MAY view and act on a held item (as reviewer) only if they are currently in the item's channel's review group, or they currently hold the claim on it by hand-off. A hand-off recipient MUST be a reviewer of at least one channel and MUST be allowed to read the item's channel's content (e.g., a subscriber of a private channel, or a user with content access to a public channel); losing either condition releases the claim. Nobody MAY resolve their own held message.

**Classifier**

- **FR-029**: When a classifier applies to the channel, each held message MUST be sent to it when held and again after each sender edit, with the channel, topic, content, sender (identifier, role, account age) and attachment names and sizes.
- **FR-030**: Verdicts `approve` and `reject` MUST be applied automatically only if the item is unclaimed and the verdict is for the current version; they are recorded as resolved by the classifier. A `review` verdict MUST leave the item in the queue with the classifier's reason shown.
- **FR-031**: On a connection error or server error, the system MUST retry once after 30 seconds; on a timeout (10 seconds), a second failure, or an unparseable answer, the item MUST stay in the queue with the error shown.
- **FR-032**: All classifier requests (including **Test**) MUST go through the server's existing outgoing-request safeguards; addresses on private or internal networks MUST be refused unless the server administrator explicitly allows them in server configuration (which self-hosted organizations such as Halden use to reach an internal classifier).
- **FR-033**: Organization administrators MUST be able to **Test** a classifier address, sending a sample (synthetic) held message and seeing the HTTP status, time taken and at most the first 2,000 characters of the response.

**Notifications**

- **FR-034**: Reviewers MUST see a live count on the Review queue entry. According to new reviewer notification settings, they MUST receive a mobile push with only counts and channel names, and an email at most every 10 minutes while unclaimed items exist in their channels.
- **FR-035**: Reviewer emails MUST list each waiting message (channel, topic, sender, content as of the email) with **Approve**, **Reject** and **Open** links.
- **FR-036**: Mentions, group mentions and alert words in a held message MUST NOT produce any notification, unread mention, or other signal to anyone while held; they MUST be processed normally when, and only if, the message is delivered on approval. The queue item MUST show who is mentioned.

**One-click email actions**

- **FR-037**: Each one-click link MUST be bound to one held message, one recipient, and that recipient's role (sender links: view, withdraw; reviewer links: view, approve, approve & trust when offered, reject), MUST contain an unguessable secret of at least 256 bits, and MUST NOT grant any action outside that role.
- **FR-038**: Opening a one-click link MUST NOT change any state; the page MUST show the held message's current version (noting if it changed since the email) and require one explicit confirmation to perform the action. The page MUST work without signing in and MUST offer the alternative action (e.g., "Reject instead") on the same page before the item is resolved.
- **FR-039**: A one-click link MUST stop working when the item is resolved, withdrawn or expires, or when its recipient loses the right to perform the action; after that it MUST show only the outcome ("Already approved by <name> at <time>").
- **FR-040**: Actions taken through a one-click link MUST be attributed to the individual recipient of the link, marked "via email".

**Real-time updates, API and audit**

- **FR-041**: Creation, every edit, claim, release, lapse, hand-off, classifier result and resolution MUST update the sender's and relevant reviewers' clients live, and these updates MUST be sent only to users allowed to see the item.
- **FR-042**: All new capabilities MUST be available through the documented public API, with an API changelog entry and feature level, so the mobile apps and integrations can implement the review queue.
- **FR-043**: The system MUST record audit entries for review setting changes, every resolution (with actor and channel: queue, email, classifier, automatic) and group membership changes from trusting; each held message MUST have an append-only history visible to users who can review it.
- **FR-044**: The system MUST record analytics for held messages per day, median time to resolution, approve/reject ratio, share resolved by classifier and share resolved from email.
- **FR-045**: Administrators of organizations with open sign-up MUST see a suggestion to turn on review for new members in the organization's main channel, which they can accept or dismiss.
- **FR-046**: The feature MUST be controllable by a feature flag on Zulip Cloud during the design-partner phase and MUST be available without any settings on self-hosted servers in the release that ships it.
- **FR-047**: The help center MUST document the feature (named "Message review"), including channel settings, the sender experience, the review queue, email actions and classifier configuration, including how self-hosted administrators allow an internal classifier address.

### Key Entities *(include if feature involves data)*

- **Held message**: A channel message stopped by a review policy. Belongs to an organization, channel and sender; has the sending client, topic, content (raw and rendered), attachments, original send time, a version number incremented on each edit, state (`pending`, `approved`, `rejected`, `withdrawn`, `expired`), current claim (who, since when), latest classifier verdict/reason/error and the version it applies to, and on resolution: who/what resolved it, when, how (queue, email, classifier, automatic), reason, and the delivered message if approved.
- **Held message event**: Append-only history entry for a held message: created, edited (version), claimed, released, lapsed, handed off (from, to, note), classified (verdict, reason or error), resolved (action, actor, via), withdrawn.
- **One-click action link**: A secret bound to one held message, one recipient and the recipient's role; invalid once the item leaves `pending` or the recipient loses the right.
- **Channel review settings**: Review policy, review group, skip-review group (optional; may be a dedicated trusted-senders group created by the system), classifier behavior (inherit / off / channel-specific address).
- **Organization review settings**: Default classifier address; reuses the existing new-member threshold.
- **Reviewer notification settings**: Per-user choices for review-queue push and email.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In design-partner organizations, the median time from a message being held to being approved is under 10 minutes during the organization's working hours.
- **SC-002**: Zero held messages are visible to, or produce a notification for, anyone other than their sender and the users permitted to review them before approval — verified by automated tests covering every view, fetch, search, unread, notification and real-time path, and by zero confirmed reports during beta.
- **SC-003**: Zero rejected, withdrawn or expired messages are ever delivered or shown to channel subscribers.
- **SC-004**: Fewer than 1% of approved messages in design-partner organizations are later deleted by moderators.
- **SC-005**: For organizations with review on, the median time from a spam message being posted to it being removed from subscribers' view drops from 3 h 12 min to zero (spam held and rejected is never seen by subscribers).
- **SC-006**: A reviewer can approve a held message from a reviewer email on a phone, without signing in, in two taps.
- **SC-007**: In organizations with a classifier, the share of held messages resolved without human action is reported, and every item the classifier could not decide (error, timeout, `review`) reaches the human queue — zero items lost.
- **SC-008**: Questions from new members in reviewed channels do not drop the way they do with announcement-only posting (target: no more than a 10% drop in new-member posts in the quarter after turning review on, compared to the 68% drop seen with posting restrictions).
- **SC-009**: Support tickets requesting "approval before posting" decrease by at least 50% in the six months after GA.
- **SC-010**: No message is ever delivered twice, and no item is resolved by two actors, under concurrent actions — verified by automated tests.

## Assumptions

### Decisions on the PRD's open questions

- **Drafts on withdraw (PRD Q1)**: On withdraw, the sender is offered "Restore to compose box"; withdrawn messages are not added to Drafts automatically.
- **Sender approval history (PRD Q2)**: Not shown to reviewers in this release, because Verdant (healthcare) was unsure and it adds a cross-channel profiling surface. Can be added later.
- **Bulk actions across channels (PRD Q3)**: Not limited to one channel; each item is permission-checked individually and results are reported per item.
- **Name (PRD Q4)**: The feature is called **Message review** in the UI and help center.

### Decisions that refine the PRD (privacy and security)

These resolve conflicts between specific PRD mechanisms and the PRD's own Goal 2 and design-partner requirements. They should be confirmed with the product and engineering leads at the next review, but the spec proceeds on them.

- **Mention notifications are deferred until approval** (PRD FR-26 asked for immediate notifications). Notifying immediately would push held — possibly spam or rejected — content to mentioned users' phones and email, contradicting Goal 2, Verdant's "nobody else should see it if it is rejected", and Northfield's "never reach anyone's phone". Instead, reviewers see who is mentioned so they can prioritize time-sensitive messages.
- **One-click links are per recipient and per role, and require confirmation** (PRD §7 specified one shared key for all buttons, including the sender's email, with actions on a plain link). A shared key would let a sender change `action=withdraw` to `action=approve` and approve their own message; links that act on load are triggered by corporate email link scanners; and attributing actions to "the review team" leaves no accountability. Each link now acts only as its recipient, in its recipient's role, after one confirming tap — still no sign-in, so the Lakeshore/Northfield requirement holds.
- **Approval delivers the reviewed version** (PRD said "latest content"). Otherwise a sender could get an innocent message approved and swap in different content between review and approval (especially through emails showing "content as of the email"). Edits remain unlimited; a resolve on an outdated version is refused, and email pages show the current version before confirmation.
- **Classifier requests use the server's outgoing-request safeguards** (PRD §9.2 asked for direct calls). Direct calls from the server, combined with a **Test** button that returns the response body, would let anyone who can set a classifier address probe and read services on the server's internal network (on Zulip Cloud, Zulip's own infrastructure). Zulip already routes outgoing requests through a proxy that blocks private addresses by default and lets self-hosted administrators allow specific internal addresses; Halden and the other self-hosted pilots allow their classifier's address there (documented in FR-047).
- **Only organization administrators set classifier addresses** (PRD allowed channel administrators). Sending every held message in a channel to an external service is an organization-level data-governance decision; channel administrators can still opt a channel out or back into the organization default.
- **Approve & trust cannot add members to arbitrary groups without group permission** (PRD FR-19 allowed it for any skip-review group). Existing groups like *Clinical staff* or *Core contributors* may grant permissions elsewhere in the organization; letting any reviewer add people to them would be a privilege escalation. The dedicated "<channel> trusted senders" group (the default) gives the PRD's intended one-click experience to all reviewers; for an existing group, Approve & trust is offered to reviewers who can already add members to it.
- **Hand-off recipients must be allowed to read the channel** (PRD FR-16 allowed any reviewer). Handing a private channel's held message to someone who isn't a member would expose its content. Northfield's case (public channels, moderators who review other channels) still works.
- **Reviewers of a channel are never held in it, and nobody resolves their own held message**, to prevent self-approval.
- **Approval re-checks that the sender can still post**, so a held message can't bypass a permission removed after it was held.

### Other assumptions

- The new-member threshold is the organization's existing "waiting period" setting, in days; at 0, `new_members` holds only guests (the UI says so).
- "Offline for 15 minutes" uses Zulip's existing presence/idle signals for email notifications.
- The pending-held limit (default 20) is a server-level setting, counted per user across the organization.
- Reviewer notification settings default to: push on, email on, for users who review at least one channel.
- Rejected held content (and attachments used only by it) is deleted 30 days after rejection; withdrawn content is deleted immediately (metadata retained for history); approved held items keep only a link to the delivered message.
- Organization data exports include held messages with their state and history (as administrator-visible data); held messages are excluded from user-facing message exports of other users.
- Mobile review (Flutter app) is delivered separately against the same API (milestone 2027-02-22); this spec covers the server, the web app, emails and the API needed by mobile.
- Direct messages and edits by non-held users are out of scope (PRD non-goals); *Report message* is unchanged.
- No built-in spam/toxicity model is provided.
- The feature ships behind the `message_review` flag on Zulip Cloud from 2027-02-01, on for everyone at beta (2027-03-08), GA 2027-05-17.
