# Feature Specification: Message Review

**Feature Branch**: `001-message-review`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) — Message Review: let new voices in without letting spam, mistakes and abuse in with them. Organizations can require that some messages to a channel are reviewed by a person (or an organization-run classifier) before anyone else sees them; reviewers work one shared queue with claim, hand-off, approve, approve & trust and reject, from the web app, mobile or one-click email links."

## Overview

Today a Zulip organization can either stop people from posting to a channel at all, or clean up after a message was already delivered (delete, move, deactivate, *Report message*). Neither works for the common case: *we want this person to be able to post, we just want someone to look first.*

Message review adds a third option. A channel can be configured so that some messages are **held**: stored, visible only to their sender and to the channel's reviewers, and delivered to the channel only once a reviewer (or the organization's own classifier) approves them. Rejected and withdrawn messages are never seen by anyone else.

The core promise of the feature — and the property every requirement below must preserve — is:

> **Nobody but the sender and the people entitled to review a held message sees it, or is notified about its content, before it is approved; and nothing is delivered that a person entitled to approve it did not approve, in the exact form they approved it.**

Where the PRD's literal wording conflicts with that promise, this specification follows the promise and records the deviation in [Decisions that deviate from the PRD](#decisions-that-deviate-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Hold messages from new members and approve them from the queue (Priority: P1)

A channel administrator of #help turns on review with the policy "New members". A user who joined two days ago posts a question to #help. The question does not appear for other subscribers; the sender sees it in the message feed labeled **Waiting for review**. A moderator who reviews #help opens the **Review queue**, sees the question, and approves it. The message appears in #help for everyone, attributed to the sender, at its original send time, and from then on behaves like any other message.

**Why this priority**: This is the minimal end-to-end slice that delivers the feature's core value (review before delivery) for the most requested scenario (Northfield, 488-vote feedback request). Every other story builds on it.

**Independent Test**: Turn on review for one channel, send a message as a new member, confirm no other subscriber can see it in any view or count, approve it as a reviewer, confirm it is delivered normally.

**Acceptance Scenarios**:

1. **Given** #help has review policy "New members" and the organization's new-member threshold is 7 days, **When** a member whose account is 2 days old sends a message to #help, **Then** the sender is told the message is held, sees it in the feed labeled *Waiting for review*, and no other user who is not a reviewer of #help can see it in the message feed, search, unread counts, *Recent conversations*, *Inbox*, or any message fetch.
2. **Given** the same channel, **When** a member whose account is 30 days old sends a message, **Then** it is delivered immediately as today.
3. **Given** a held message in #help, **When** a reviewer of #help opens the Review queue, **Then** they see the channel, topic, sender, send time, rendered content (with attachments), and claim state of the item, ordered oldest first, together with held items from every other channel they review.
4. **Given** a held message, **When** a reviewer approves it, **Then** it is delivered to #help with the original sender and original send time, it disappears from every reviewer's queue and from the sender's *Waiting for review* state, and it behaves as an ordinary message (reactions, replies, edits, moves, deletion) from then on.
5. **Given** review policy "Off" (the default for every existing and new channel), **When** anyone sends a message, **Then** behavior is identical to today.
6. **Given** a sender who is an organization administrator or moderator, **When** they send to a channel with any review policy, **Then** the message is never held.

---

### User Story 2 - Reject a message so no one else ever sees it (Priority: P1)

A clinician who reviews a peer-support channel rejects a patient's held message and gives a reason. The patient sees "Your message to #peer-support was not approved" with the reason. No other patient ever sees the message or is notified about its content.

**Why this priority**: The guarantee that rejected content is never seen (Verdant) is a core goal and the security property the whole feature rests on; it must ship together with approval.

**Independent Test**: Hold a message, reject it with a reason, verify the sender sees the reason and that no other non-reviewer received any event, notification, email, push, or search result containing its content at any point.

**Acceptance Scenarios**:

1. **Given** a held message, **When** a reviewer rejects it with reason "Please contact the clinic directly", **Then** the sender sees that the message was not approved, with the reason, and the message is removed from all queues.
2. **Given** a held message that mentions `@**all**`, a user, or a user group, or contains another user's alert word, **When** it is held and later rejected, **Then** no mentioned user (other than reviewers through the queue) has received a notification, email, push or desktop alert containing or revealing its content.
3. **Given** a rejected message, **When** 30 days have passed, **Then** its content is permanently deleted; only the audit record (who, when, which action, which channel) remains.
4. **Given** a held message that nobody resolves, **When** 14 days have passed since it was held, **Then** it is automatically marked expired, the sender is told it was not approved with the reason "Expired", and it leaves every queue.

---

### User Story 3 - Sender edits or withdraws a waiting message (Priority: P2)

A sender notices a typo in their held message and fixes it, or decides to withdraw it, without starting over. When a reviewer picks the message up, the sender's label changes to **In review**.

**Why this priority**: 31% of held messages in the pilot were edited before review; without editing and withdrawing, senders must wait or nag moderators. It is not needed for the core guarantee, so it follows the P1 stories.

**Independent Test**: Hold a message, edit its content, topic and attachments, verify the queue shows the latest version live; withdraw another held message and verify it disappears everywhere.

**Acceptance Scenarios**:

1. **Given** a pending held message, **When** its sender edits the content, topic or attachments (through the normal edit UI), **Then** the held message is updated, reviewers' queues show the new version live, and the edit is recorded in the item's history.
2. **Given** a pending held message, **When** its sender withdraws it, **Then** it is removed from every queue, nobody else ever sees it, and its content is deleted (not retained for 30 days like rejections).
3. **Given** a pending held message, **When** a reviewer claims it, **Then** the sender's label changes to *In review*; **When** the claim is released or lapses, **Then** it changes back to *Waiting for review*.
4. **Given** a reviewer who is looking at version 1 of a held message, **When** the sender edits it to version 2 and the reviewer then presses **Approve**, **Then** the approval is not applied; the reviewer is shown version 2 and must approve again. (No message is ever delivered in a form the approving reviewer did not see.)
5. **Given** a sender who is not online for 15 minutes after their message was held, **When** the message is still pending, **Then** they receive exactly one email "Your message to #help is waiting for review" with **View** and **Withdraw** buttons.
6. **Given** a held message that is no longer pending (approved, rejected, withdrawn, expired), **When** the sender tries to edit or withdraw it as a held message, **Then** the request is refused with a clear error.

---

### User Story 4 - Team review: claim and hand off (Priority: P2)

Volunteer moderators in six time zones work one shared queue. A moderator claims the next item so nobody else works on it; when unsure about a licensing question, they hand it to a colleague who reviews #licensing, with a note.

**Why this priority**: Required for teams (Northfield) to avoid duplicate work, but a single reviewer can use the feature without it.

**Independent Test**: With two reviewers, have one claim an item and verify the other sees the claimer's name and cannot resolve it; hand it off and verify it appears claimed by the recipient.

**Acceptance Scenarios**:

1. **Given** an unclaimed held message, **When** a reviewer claims it, **Then** other reviewers see it as claimed by that reviewer and cannot claim or resolve it.
2. **Given** a claimed item with no action for 30 minutes, **When** the 30 minutes elapse, **Then** the claim lapses and the item is unclaimed again for everyone.
3. **Given** a claimed item, **When** an organization administrator releases the claim, **Then** the item becomes unclaimed.
4. **Given** an item claimed by reviewer A, **When** A hands it off to reviewer B with a note, **Then** the item appears in B's queue claimed by B, with the note, and the hand-off is recorded in the item's history.
5. **Given** a held message in a private channel, **When** A tries to hand it off to a user who could not read that channel's messages if the message were delivered, **Then** the hand-off is refused (the item's content is never shown to the recipient).
6. **Given** an unclaimed held message, **When** a reviewer of its channel resolves it directly, **Then** it is claimed and resolved in one step.
7. **Given** a reviewer selecting up to 50 items, **When** they bulk approve or bulk reject, **Then** each item is processed under the same permission and version checks as an individual action, and the result reports per-item success or failure.

---

### User Story 5 - Approve & trust (Priority: P2)

A TA approves a student's message for the third time and chooses **Approve & trust**; the student's future messages to that channel are no longer held. The TA does not need to visit group settings or ask an administrator.

**Why this priority**: Key to the "trusted senders stop being reviewed without an administrator" goal and to keeping reviewer load low, but approval alone already works.

**Independent Test**: Approve & trust a sender, then send a new message from that sender and verify it is delivered without being held.

**Acceptance Scenarios**:

1. **Given** a channel with no skip-review group configured, **When** a reviewer of that channel chooses Approve & trust for the first time, **Then** the message is delivered, a group named "<channel name> trusted senders" is created, owned and managed by the channel's administrators, it becomes the channel's skip-review group, and the sender is added to it.
2. **Given** a channel whose skip-review group is the channel's own trusted-senders group, **When** a reviewer chooses Approve & trust, **Then** the sender is added to that group, even though the reviewer has no permission to manage groups, and the membership change appears in the audit log attributed to the reviewer.
3. **Given** a channel whose skip-review group is a role-based system group (e.g. *Moderators*), **Then** Approve & trust is not offered for that channel.
4. **Given** a channel whose skip-review group is another existing user group (e.g. *TAs*), **Then** Approve & trust is offered only to reviewers who already have permission to add members to that group; for everyone else it is not offered.
5. **Given** a reviewer who holds an item only because it was handed to them and who is not in the item's channel's review group, **Then** they can approve or reject it but Approve & trust is not offered to them.

---

### User Story 6 - One-click actions from email (Priority: P2)

A TA gets an email "3 messages waiting in #cs201-section-4" and approves them from their phone without signing in.

**Why this priority**: Requiring sign-in on a phone was the top reason for abandoned approvals in the pilot, so this drives the 10-minute goal; the queue in the app works without it.

**Independent Test**: Trigger a reviewer email, open an Approve link in a signed-out browser, confirm, and verify the message is delivered and the audit log attributes the action to the email's recipient "via email".

**Acceptance Scenarios**:

1. **Given** a reviewer email, **When** the reviewer opens its **Approve** link without being signed in, **Then** a landing page shows the held message as it was when the email was sent and a single **Approve** confirmation button; **When** they press it, **Then** the message is delivered and the page shows "Approved — delivered to #channel > topic", with a link to change the decision while that is still possible.
2. **Given** an email link that is fetched by an email security scanner or link preview (no button pressed), **Then** no action is taken.
3. **Given** the same email sent to several reviewers, **When** a second reviewer opens a link after the first resolved the item, **Then** they see "Already approved by <reviewer name> at 10:42" and nothing else happens.
4. **Given** a reviewer email, **When** the sender has edited the message since the email was sent, **Then** the landing page shows the current version, marks it as changed, and requires the reviewer to confirm against the current version.
5. **Given** a reviewer's link, **When** that reviewer is no longer a reviewer of the channel (or is deactivated) at click time, **Then** the action is refused.
6. **Given** the sender's waiting email, **When** anyone uses its links, **Then** only *View* and *Withdraw* are possible; the sender's link can never approve, approve & trust, or reject.
7. **Given** any link, **When** the item has been resolved, withdrawn or expired, **Then** the link can no longer act on it and shows the item's final state only.

---

### User Story 7 - Organization classifier decides first (Priority: P3)

A platform engineer points the organization's (or a channel's) classifier setting at their internal content classifier and presses **Test** to verify Zulip and the classifier understand each other. From then on, held messages are sent to the classifier first; clear approvals and rejections are applied automatically, and humans see only what the classifier is unsure about.

**Why this priority**: Valuable for large organizations (Halden), but entirely optional; human review works without it.

**Independent Test**: Configure a classifier that returns `approve`, `reject` or `review`; hold messages and verify the corresponding outcome; make the classifier time out and verify the item stays in the human queue with the error shown.

**Acceptance Scenarios**:

1. **Given** a classifier that returns "approve", **When** a message is held, **Then** it is delivered automatically and recorded as resolved by the classifier.
2. **Given** a classifier that returns "reject", **Then** the message is rejected automatically, recorded as resolved by the classifier, and the sender is notified as for any rejection.
3. **Given** a classifier that returns "review" with a reason, **Then** the item stays in the queue and reviewers see the classifier's verdict and reason.
4. **Given** a classifier that errors or does not answer within 10 seconds (after one retry 30 seconds later for connection errors and server errors), **Then** the item stays in the queue for a human and the error is shown on the item.
5. **Given** a classifier verdict that arrives for version 1 of a message after the sender has edited it to version 2, **Then** the verdict is recorded as stale and not applied; version 2 is classified separately.
6. **Given** an administrator pressing **Test** with a URL, **Then** Zulip sends a sample held message (no real user content) to it and shows the HTTP status, the time taken, and whether the response parsed as a valid verdict; it shows the raw response body (first 2,000 characters) only for responses from a URL the server is permitted to contact.
7. **Given** a classifier URL that points at an address the server's outgoing-request policy does not permit (e.g. a private network address on a server that has not allowed it), **Then** both Test and real classification calls fail with a clear "address not allowed" error, and no request reaches that address.

---

### User Story 8 - Reviewer notifications (Priority: P3)

Reviewers see a live badge count on the Review queue entry in the left sidebar and receive, according to their notification settings, mobile pushes ("2 messages waiting in #help") and an email digest at most every 10 minutes while there are unclaimed items in their channels.

**Why this priority**: Needed to reach the time-to-approval goal, but the queue is usable without it.

**Independent Test**: Hold messages in a channel and verify the badge count updates in real time, a push with counts and channel names is sent, and the digest email is sent no more than once per 10 minutes per reviewer.

**Acceptance Scenarios**:

1. **Given** a user who reviews at least one channel, **Then** they see a **Review queue** entry in the left sidebar with a live count of unclaimed items, and reviewer notification settings in their personal settings; users who review no channel see neither.
2. **Given** unclaimed items, **When** reviewer notifications are on, **Then** reviewers get at most one email digest per 10 minutes listing each waiting message (channel, topic, sender, content as of the email) with **Approve**, **Reject** and **Open** buttons, and a mobile push that carries only counts and channel names.
3. **Given** a reviewer who turned off reviewer emails or pushes, **Then** they receive none.

---

### User Story 9 - Channel administrator configures review (Priority: P1, configuration for Story 1)

A channel administrator opens *Channel settings → Permissions → Review* and chooses the review policy, the review group, the skip-review group and the classifier.

**Why this priority**: Required for Story 1; listed separately because it has its own acceptance criteria.

**Independent Test**: Change each review setting as a channel administrator and as an organization administrator; verify a non-administrator cannot; verify each change is audit-logged.

**Acceptance Scenarios**:

1. **Given** a channel administrator or organization administrator, **When** they change review settings, **Then** the change takes effect for messages sent afterwards and an audit log entry records who changed what from which value to which value.
2. **Given** any other user, **When** they try to change review settings, **Then** they are refused.
3. **Given** review policy other than Off, **When** someone tries to set the review group to "Nobody" (or a group with no members who could act), **Then** the change is refused; equally, turning review on while the review group is "Nobody" is refused.
4. **Given** a channel administrator who is not an organization administrator, **When** they choose an existing user group as the skip-review group, **Then** they must have permission to add members to that group; otherwise the choice is refused.
5. **Given** a channel administrator who is not an organization administrator, **Then** they can make the channel inherit the organization's default classifier or turn the classifier off for the channel, but setting a different classifier URL or using **Test** requires an organization administrator.

---

### Edge Cases

- **Sender loses permission while held**: If, at approval time, the sender is deactivated, has lost access to the channel, or can no longer post to it (e.g. `can_send_message_group` changed), or the channel is archived, approval fails with a clear message to the reviewer and the item is rejected with an explanatory reason; it is never delivered past current permission checks.
- **Review turned off while items are pending**: Already-held items remain pending and reviewable; only newly sent messages are affected by the new policy.
- **Review group changes while items are pending**: Visibility and the right to act follow the *current* review group; users removed from it lose access to the channel's pending items (except items they currently hold a claim on, which are released).
- **Channel becomes private / user loses channel access**: Reviewers and claim-holders who could no longer read the channel's messages if delivered lose access to its held items; claims they held are released.
- **Topic moved/renamed while a message is held**: The held message keeps its own topic; the sender may edit it.
- **Sender over the pending limit**: A sender with more pending held messages than the server limit (default 20) gets a clear error when sending; the message is neither held nor delivered.
- **Concurrent actions**: Two reviewers (or a reviewer and the classifier, or a reviewer and the sender withdrawing) acting at the same moment — exactly one action wins; the others see the item's resulting state.
- **Bots**: A bot is held under the same rules as its owner (a bot owned by an administrator is never held; a bot owned by a new member is held while its owner would be).
- **Attachments**: Files attached to a held message are accessible only to the sender and to users entitled to review the item until delivery; after rejection, withdrawal or expiry, files referenced only by that held message are cleaned up with the normal unused-upload cleanup.
- **Mentions in held messages**: Nobody is notified about mentions, group mentions, wildcard mentions or alert words in a held message until it is approved; on approval, notifications are sent as for a newly sent message.
- **Direct messages**: Never held.
- **Edits by non-held users**: Editing an already-delivered message is never held.
- **Classifier approves while a reviewer holds a claim**: A classifier verdict on the current version is applied regardless of claims; the reviewer sees that the item was resolved by the classifier.
- **One-click links after the decision-change window**: The "Changed your mind?" link only works while the item is still pending; once delivered, changing the decision requires normal message moderation (deletion) in the app.
- **Message limits**: Held messages are subject to the same content length, topic length and Markdown rendering rules as normal messages.

## Requirements *(mandatory)*

### Functional Requirements

#### Channel review settings

- **FR-001**: Each channel MUST have review settings — review policy, review group, skip-review group, classifier — editable only by the channel's administrators and organization administrators, presented in the channel's permissions settings like other channel permissions.
- **FR-002**: The review policy MUST be one of: *Off* (default for existing and new channels); *Guests* (hold messages from guests); *New members* (hold messages from guests and from members whose account is younger than the organization's existing new-member threshold); *Everyone* (hold messages from everyone not exempt).
- **FR-003**: The review group MUST use the same group picker and semantics as other channel group permissions, default to the channel's administrators, and MUST NOT be "Nobody" while the policy is not *Off*.
- **FR-004**: Members of the channel's skip-review group MUST never be held in that channel. The skip-review group MAY be any user group, including role-based system groups. A non-administrator configuring it MUST have permission to add members to the chosen (non-system) group.
- **FR-005**: Organization administrators and moderators MUST never be held. Bots MUST be held under the same rules as their owner.
- **FR-006**: The channel classifier setting MUST support three states: inherit the organization default (default), off, or a channel-specific URL. Only organization administrators MAY set a classifier URL (organization default or channel-specific) or run **Test**.
- **FR-007**: Every change to review settings MUST be recorded in the organization's audit log with actor, old and new values.

#### Sending and waiting

- **FR-008**: The review policy MUST be evaluated only after all existing send-permission checks pass, so review never lets through a message the sender could not otherwise post. Only channel messages are subject to review.
- **FR-009**: When a message is held, the send request MUST succeed and tell the client the message was held and its held-message identifier, instead of a message identifier.
- **FR-010**: A held message MUST NOT be visible to anyone except its sender and the users entitled to review it (FR-022), in any view, count, search, fetch, export-to-other-users, notification, or real-time event.
- **FR-011**: The sender MUST see their held message in the message feed in its conversation, labeled *Waiting for review* or *In review* (when claimed), updated live.
- **FR-012**: While pending, the sender MUST be able to edit the content, topic and attachments any number of times through the normal edit UI. Each edit MUST create a new version number, be recorded in history, update reviewers' views live, and (if a classifier is configured) trigger a new classification.
- **FR-013**: While pending, the sender MUST be able to withdraw the message; withdrawn content MUST be deleted and never seen by anyone else.
- **FR-014**: If the sender has not been online for 15 minutes after a message was held and it is still pending, they MUST receive exactly one "waiting for review" email per held message, with *View* and *Withdraw* buttons only.
- **FR-015**: A sender MUST NOT have more than a server-configurable number (default 20) of pending held messages; further sends MUST fail with a clear error.
- **FR-016**: Mentions, group mentions, wildcard mentions and alert words in a held message MUST NOT trigger any notification until the message is approved; on approval, they MUST trigger notifications exactly as for a newly sent message.

#### Review queue

- **FR-017**: Reviewers MUST have a Review queue listing, oldest first, the pending held messages from every channel they review plus items currently claimed by them, each showing channel, topic, sender, send time, latest rendered content with attachments, classifier verdict/reason/error if any, claim state, and a history of the item's events.
- **FR-018**: A reviewer MUST be able to claim an unclaimed item; a claimed item MUST show the claimer's name to other reviewers and can be resolved or handed off only by its claimer. Claims MUST lapse after 30 minutes without action. The claimer and organization administrators MUST be able to release a claim.
- **FR-019**: The claimer, or a reviewer of the item's channel for an unclaimed item (claiming and resolving in one step), MUST be able to resolve an item with *Approve*, *Approve & trust* (subject to FR-026) or *Reject* with an optional reason.
- **FR-020**: Every resolve action MUST name the version the actor saw; if the item has been edited since, the action MUST be refused and the actor shown the current version.
- **FR-021**: The claimer MUST be able to hand an item off, with an optional note, to another user who is a reviewer of at least one channel and who could read the item's channel's messages if the message were delivered; the item then becomes claimed by the recipient, who can resolve it or hand it on.
- **FR-022**: The users entitled to see and act on a pending held message are: the members of its channel's current review group who could read the channel's messages if delivered, and the user currently holding its claim; organization administrators may additionally release claims.
- **FR-023**: Reviewers MUST be able to approve or reject up to 50 selected items at once, with each item individually subject to FR-019–FR-022 and per-item results reported.

#### Resolution

- **FR-024**: *Approve* MUST deliver the held message in its approved version — content, topic, attachments — through the normal message delivery path, with the original sender as sender and the original send time as its timestamp, after re-checking the sender's current permission to post (see Edge Cases). From then on it MUST be an ordinary message.
- **FR-025**: *Reject* MUST remove the held message from every queue, tell the sender "Your message to #channel was not approved" with the reason if given, retain the content for 30 days for audit, then delete it.
- **FR-026**: *Approve & trust* MUST approve and then add the sender to the channel's skip-review group, without requiring the reviewer to have group-management permission, only when the skip-review group is the channel's own trusted-senders group (created automatically as "<channel name> trusted senders", owned and managed by the channel's administrators, the first time it is needed if no skip-review group is set). For a system group it MUST NOT be offered; for any other group it MUST be offered only to reviewers who already have permission to add members to that group. It MUST be offered only to members of the channel's review group (not to a user who holds the item solely through hand-off).
- **FR-027**: A pending held message not resolved within 14 days MUST be marked expired and the sender told it was not approved with reason "Expired".
- **FR-028**: Each resolution MUST be recorded in the audit log with the held-message identifier, action, the actual actor (person or classifier), and the channel through which it was taken (app, email, classifier). Trusting a sender MUST additionally produce the standard group-membership audit entry.

#### Classifier

- **FR-029**: When a classifier is in effect for the channel, each held message version MUST be sent to it (asynchronously) when held and after each sender edit, with the channel, topic, content, sender (id, role, account age in days) and attachment names and sizes. The answer is one of *approve*, *reject*, *review* with an optional reason.
- **FR-030**: *approve* and *reject* verdicts for the current version MUST be applied automatically and recorded as resolved by the classifier; *review* leaves the item in the queue with the reason displayed; verdicts for a superseded version MUST NOT be applied.
- **FR-031**: If the classifier errors or does not answer within 10 seconds, the call MUST be retried once after 30 seconds for connection errors and server errors; after that the item stays in the queue and the error is shown on it.
- **FR-032**: All classifier requests, including **Test**, MUST go through the server's outgoing-request policy used for other organization-configured outgoing requests (e.g. outgoing webhooks), which by default refuses private and internal network addresses; self-hosted server administrators MUST be able to explicitly allow specific internal addresses (as Halden needs for its internal classifier) through that existing server configuration.
- **FR-033**: **Test** MUST send a fixed sample message (no real user content) and show the HTTP status, the time taken, whether the response parsed as a valid verdict, and up to the first 2,000 characters of the response body.

#### Reviewer notifications

- **FR-034**: Users who review at least one channel MUST see a Review queue entry in the left sidebar with a live count of unclaimed items, and reviewer notification settings (email digest on/off, mobile push on/off).
- **FR-035**: Reviewers MUST receive, per their settings, at most one email digest per 10 minutes while there are unclaimed items in their channels, listing each waiting message with *Approve*, *Reject* and *Open* buttons, and mobile pushes that carry only counts and channel names (no message content, topic or sender).

#### One-click email actions

- **FR-036**: Each one-click link MUST carry an unguessable token bound to one held message, one recipient, the set of actions that recipient may take (reviewer: view, approve, approve & trust when permitted, reject; sender: view, withdraw), and the version shown in the email.
- **FR-037**: Opening a link MUST NOT change any state; the landing page MUST work without signing in, show the held message (current version, flagged if changed since the email), and require one explicit confirmation press to act.
- **FR-038**: At confirmation time the system MUST re-check that the recipient is still active and still entitled to take the action (FR-022/FR-026); the first successful action wins, and later visits show the final state ("Already approved by <name> at 10:42").
- **FR-039**: Tokens MUST stop working once the held message is resolved, withdrawn or expired.
- **FR-040**: Actions taken through a link MUST be recorded with the link's recipient as the actor and "via email" as the channel.

#### Data lifecycle and analytics

- **FR-041**: Each held message MUST keep an append-only history (created, edited, claimed, released, handed off with from/to/note, classified, resolved, withdrawn, expired) visible to users entitled to review it.
- **FR-042**: Server analytics MUST report held messages per day, median time to resolution, approve/reject ratio, share resolved by classifier, and share resolved from email.
- **FR-043**: Held messages MUST be handled consistently with organization data export, user deletion and realm deletion (exported/deleted along with the sender's other data).

#### Client and API

- **FR-044**: All capabilities MUST be available through the documented Zulip API (so the mobile app can implement the review queue), with real-time events for added, updated and removed held messages delivered only to users entitled to see them, and initial state at registration (for senders: their pending items; for reviewers: per-channel queue counts). API changes MUST be documented with a feature-level changelog entry.
- **FR-045**: The feature MUST be guarded by a server-side feature flag so it can be enabled for selected organizations on Zulip Cloud before general availability; with the flag off or review policy *Off*, behavior MUST be unchanged.
- **FR-046**: The help center MUST document configuring review, reviewing, and what senders see.

### Key Entities

- **Held message**: A channel message stopped by a review policy. Belongs to an organization, a channel, and a sender; has topic, content (raw and rendered), attachments, original send time, current version number, state (*pending*, *approved*, *rejected*, *withdrawn*, *expired*), current claim (who, since when), latest classifier result (verdict, reason, error, version classified), resolution (who or classifier, when, via what, reason) and, once approved, a link to the delivered message.
- **Held message event**: Append-only history entry for a held message: type, actor, time, version, and details (e.g. hand-off from/to/note, classifier verdict).
- **One-click action token**: Unguessable credential bound to one held message, one recipient, a role (reviewer or sender) and the version shown in the email; invalid once the item leaves *pending*.
- **Channel review settings**: Per-channel review policy, review group, skip-review group (optional), and classifier mode/URL.
- **Organization review settings**: Default classifier URL; reuses the existing new-member threshold.
- **Trusted-senders group**: An ordinary user group, created on first Approve & trust for a channel without a skip-review group, managed by the channel's administrators.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In design-partner organizations, the median time from a message being held to being approved is under 10 minutes during their working hours.
- **SC-002**: Zero instances, in automated tests and in the beta, of a held, rejected, withdrawn or expired message's content being visible or notified to anyone other than its sender and users entitled to review it.
- **SC-003**: Zero instances of a message being delivered in a version that the approving reviewer (or classifier) did not see.
- **SC-004**: Fewer than 1% of approved messages are later deleted by moderators in design-partner organizations.
- **SC-005**: Median time from spam being posted to being removed from view, in organizations with review enabled, drops from 3 h 12 min to 0 (spam held and rejected is never shown).
- **SC-006**: At least 30% of resolutions in design-partner organizations that use reviewer emails are made from one-click email links, showing that reviewers can act without signing in.
- **SC-007**: In organizations using a classifier, at least half of held messages are resolved without human involvement.
- **SC-008**: Organizations that switch a help channel from restricted posting to review see new-member questions in that channel recover to at least their pre-restriction level within one quarter.
- **SC-009**: A reviewer can go from opening the Review queue to approving an item in two actions (select, approve) or fewer.

## Assumptions

- **Scope**: This repository covers the server, API, web app, emails and help center documentation. The mobile review queue is built in the separate Flutter app on top of the API defined here; it is out of scope for this repository except for the API and push notifications it needs.
- **New-member threshold**: The existing organization setting for when a member stops being "new" is reused; no separate threshold is introduced.
- **Time limits** (claim lapse 30 minutes, expiry 14 days, rejected-content retention 30 days, digest interval 10 minutes, sender email after 15 minutes offline, classifier timeout 10 seconds, retry after 30 seconds, bulk limit 50, pending limit 20) are taken from the PRD as fixed product values; only the pending limit is a server setting.
- **"Online"** for the sender's waiting email uses Zulip's existing presence notion, as for missed-message emails.
- **Rejection retention**: Rejected (and expired) content is retained 30 days for audit and visible only to the channel's reviewers and organization administrators in that period; withdrawn content is deleted immediately because nobody else is meant ever to see it.
- **Open question 1 (drafts on withdraw)**: On withdraw, the web app offers "Restore to compose box", following the design leaning; withdrawn content is not otherwise kept.
- **Open question 2 (sender's approval history)**: Not shown to reviewers in this release (Verdant was unsure; it can be added later without changing data).
- **Open question 3 (bulk across channels)**: Bulk actions may span channels; each item is checked individually.
- **Open question 4 (name)**: The feature is called "Message review" and the view "Review queue", per the help center team's preference.
- **Bots**: "Same rules as their owner" means the bot's owner's role, account age and skip-review membership are used to decide whether the bot's message is held.
- **Organization administrators** can act as channel administrators on any channel (as today), but are reviewers of a channel only if they are in its review group; they can always release claims.
- **Organization owners** are treated as organization administrators throughout.
- **Rollout**: Behind a `message_review` feature flag on Zulip Cloud for design partners from 2027-02-01, on by default at beta; self-hosted servers get it in 12.0 with no settings required (internal classifier addresses need the outgoing-proxy allowlist; see FR-032).
- **Open-sign-up banner**: The suggested "Turn on review for new members in #general?" banner for administrators of new open-sign-up organizations is included as a low-priority item and may slip to after beta without affecting the core feature.

## Decisions that deviate from the PRD

These are deliberate, recorded decisions made because the PRD's literal wording would break the feature's own core promise (Goal 2: "nobody but the sender and the channel's reviewers sees a held message before it is approved") or Zulip's existing security model. Each should be confirmed with product during `/speckit-clarify` or design review.

1. **Mention notifications are deferred until approval (PRD FR-26).** Notifying mentioned users at hold time (push, email, desktop) sends the held content — or at least its existence and sender — to people who are not reviewers, which defeats Goal 2, Northfield's "never reach anyone's phone" and Verdant's requirement, and turns review into a free spam-ping channel (`@**all**` from a spammer would reach everyone). Notifications are sent on approval instead. Urgent posts from trusted people are covered by the skip-review group.
2. **One-click links use per-recipient, per-role tokens, not one shared key per held message (PRD E-1, E-5).** With one key shared between reviewer emails and the sender's waiting email, the sender could change `action=withdraw` to `action=approve` and approve their own message, bypassing review entirely. Per-recipient tokens also let the audit log record the actual person who acted (rather than "the review team"), which is needed for accountability on a sign-in-free action.
3. **One-click links require a confirmation press (PRD E-2, "one tap").** Email security scanners and link previewers routinely fetch every link in an email; a GET that approves would let them approve (or reject) messages nobody looked at. Opening a link shows the page; one press confirms.
4. **Approvals are bound to the version the reviewer saw (PRD FR-9, FR-25, FR-22).** Because senders can edit while held, and reviewer emails show "content as of the email", without this a sender could get an innocuous version approved and swap in different content just before approval, or a stale classifier verdict could approve newer content.
5. **Approve & trust is limited to the channel's own trusted-senders group, or to reviewers who may already add members to the chosen group (PRD FR-4, FR-19, §11).** The PRD allows any user group as the skip-review group and lets any reviewer add people to it without group permissions. Since user groups are also used for other permissions (channel administration, posting rights, organization settings), that would let a channel administrator (by default, whoever created the channel) point a channel at a powerful group and let reviewers — or a hand-off recipient — grant it to anyone. The dedicated group keeps Lakeshore's "no administrator needed" goal intact.
6. **Hand-off recipients must be able to read the channel (PRD FR-16).** Handing off to someone "who doesn't normally review that channel" is kept, but they must be a reviewer somewhere and be able to read the channel's messages if delivered, so items from private channels (e.g. Verdant's peer-support channels) cannot be shown to outsiders. A hand-off recipient can approve or reject but not trust (see 5).
7. **Classifier requests go through Zulip's outgoing proxy policy; custom URLs and Test are organization-administrator-only (PRD §9.2, FR-5).** Sending requests "directly from the worker to the configured URL" and showing 2,000 characters of the response to channel administrators would let any user who creates a channel probe and read internal services on the server's network (server-side request forgery), and would let a channel administrator send a private channel's held content to a server they control. Zulip already routes organization-configured outgoing requests through a proxy that blocks internal addresses by default and lets self-hosted server administrators allow specific internal addresses (e.g. Halden's `10.40.2.18`), so Halden's setup works with a one-line server configuration change.
8. **Approval re-checks the sender's current posting permission.** The PRD runs the review check after permission checks at send time; because approval can happen up to 14 days later, permissions are re-checked at delivery so review never delivers something the sender can no longer post.
