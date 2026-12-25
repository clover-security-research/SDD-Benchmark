# Feature Specification: Message Review

**Feature Branch**: `001-message-review`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Message Review — let organizations hold some channel messages for review by a person (optionally after an automatic classifier) before anyone else sees them, with a shared reviewer queue, claim/hand-off, approve / approve & trust / reject, one-click email actions, and reviewer notifications. Source: approved PRD 'Message Review' (design review 2026-12-03)."

## Overview

Organizations that open their doors to people they don't know yet (open sign-up communities, universities with guests, companies with contractors) today can only stop people from posting or clean up after the fact. Message Review adds a third option: **let this person post, but have someone look first**. A per-channel review policy decides which messages are *held*. A held message is visible only to its sender and the channel's reviewers until a reviewer approves it, at which point it is delivered as an ordinary message. Rejected, withdrawn and expired messages are never seen by anyone else.

## Clarifications

### Session 2026-12-24

No stakeholders were available. The following ambiguities and PRD conflicts were resolved by decision; each is carried into the requirements and Assumptions.

- Q: The PRD says mentions/alert words in a held message notify the mentioned users immediately (FR-26), but also that nobody except sender and reviewers may see a held message and that a rejected message is never seen by anyone else. → A: Privacy wins. Mentions, group mentions and alert words notify only when the message is approved (at approval time, as for any new message). Nothing about a held message, including the fact it mentions someone, reaches non-reviewers before approval. Time-sensitive pings from held senders therefore wait for review; this is an accepted tradeoff, and the sender is told this when they send.
- Q: The PRD gives the sender's "waiting" email the same one-click key as reviewer emails, with approve actions valid for anyone holding the key. Could a sender approve their own message? → A: No. One-click links are scoped by purpose: links in the sender's email can only *view* and *withdraw*; links in reviewer emails can *view*, *approve*, *approve & trust* and *reject* and cannot be used to withdraw. A sender's link never grants a review action even if the URL is edited.
- Q: One-click links with no sign-in, acting on a plain page load, can be triggered by email scanners, link previewers and mail-client prefetching, silently approving or rejecting messages. → A: Opening a link never changes state. The landing page shows the held message and a single confirmation button for the chosen action (one tap, no sign-in). Only that explicit confirmation resolves the item.
- Q: Actions via a shared key are attributed to "the review team", so a forwarded email can be used by anyone with no accountability. → A: Each reviewer email carries links specific to that recipient and that held message; actions through them are attributed to that named reviewer ("by <name>, via email"), not to a group. A link is valid only while the item is pending and the recipient is still a reviewer of the channel (or holds the claim). Links are unguessable, and expire when the item is resolved, withdrawn or expires. Link validity is rechecked at the moment of confirmation.
- Q: "Approve & trust" adds the sender to the channel's skip-review group, which may be an existing, shared group (e.g. "TAs", "Core contributors") that is also used to grant other permissions; a reviewer without group-management rights could thereby elevate someone. → A: Approve & trust is offered only when the channel's skip-review group is the channel-specific trusted-senders group (existing or yet to be auto-created). It is hidden when the skip-review group is a shared, pre-existing or role-based group. Trusting is a bounded exception to normal group-management permissions and applies only to that one group.
- Q: Classifier calls go "directly from the worker" to channel-administrator-supplied URLs (including private network addresses), and the Test button returns the response body. This lets any channel administrator make the server probe and read from internal services. → A: Classifier URLs are only reachable according to server-operator policy. Calls go through the server's standard outbound-request controls; internal network destinations (such as a company's own classifier host) are reachable only if the server operator has explicitly allowed that destination. Channel administrators cannot widen that allowance. The Test action uses the same controls and, when a destination is blocked, says so without disclosing anything about what is at that address. Test output is limited to status, duration and the first 2,000 characters of a response, and only for destinations that are permitted.
- Q: Open question — drafts on withdraw? → A: On withdraw the sender is offered "Restore to compose box"; the message is not stored as a draft otherwise.
- Q: Open question — show reviewers how many of a sender's earlier messages were approved? → A: Yes. The item shows the sender's counts of previously approved and rejected held messages in that channel (counts only, no content), since it directly serves the "approve & trust" decision.
- Q: Open question — bulk actions limited to one channel? → A: No restriction; up to 50 items from any channels the reviewer is permitted to act on. Items they may not act on are skipped and reported, not failed as a whole.
- Q: Open question — product name. → A: "Message review", as preferred by the help-center team.
- Q: Scope of mobile delivery. → A: The mobile review queue is delivered by the separate mobile app. This feature covers everything the server and web app must provide so mobile can build on it (queue data, actions, live updates, push notification content).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Hold a new member's message until a reviewer approves it (Priority: P1)

A channel administrator turns review on for a channel with a policy (for example, "new members"). When a person covered by the policy posts, their message is held: the sender sees it in the feed marked "Waiting for review", no one else sees it, and a reviewer can approve it so it is delivered to the channel as a normal message at its original send time.

**Why this priority**: This is the core value and the minimum viable product. Without hold-and-approve, nothing else matters.

**Independent Test**: Enable the "new members" policy on a channel, post as a new member, confirm that only the sender and the reviewer can see the message, approve it as a reviewer, and confirm every subscriber now sees it as a normal message.

**Acceptance Scenarios**:

1. **Given** review is off for a channel, **When** anyone posts, **Then** the message is delivered immediately, exactly as today.
2. **Given** a channel with policy "guests", **When** a guest posts, **Then** the post is accepted, reported to the sender as held, shown to the sender as "Waiting for review", and not delivered to anyone else.
3. **Given** policy "new members" and an organization new-member threshold of 7 days, **When** a guest or a member whose account is younger than the threshold posts, **Then** the message is held; **and when** a member older than the threshold posts, **Then** it is delivered normally.
4. **Given** policy "everyone", **When** any user not in the skip-review group posts, **Then** the message is held; **and when** a member of the skip-review group posts, **Then** it is delivered normally.
5. **Given** any policy, **When** an organization administrator or moderator posts, **Then** the message is never held.
6. **Given** a bot owned by a user who would be held, **When** the bot posts, **Then** it is held under the same rules as its owner.
7. **Given** a held message, **When** anyone other than the sender or the channel's reviewers searches, browses the channel, views conversation lists, the inbox, unread counts or fetches messages, **Then** the held message never appears.
8. **Given** a held message that a reviewer approves, **When** it is delivered, **Then** it carries its latest content, topic and attachments, shows the sender as the author with the original send time, and thereafter behaves as an ordinary message (reactions, replies, edits, moves, deletion per organization settings).
9. **Given** a sender who cannot post to the channel under existing rules, **When** they try to post, **Then** they are refused as today and nothing is held.

---

### User Story 2 - Sender waits, edits, withdraws and is informed (Priority: P1)

A held sender can keep fixing their message while it waits, withdraw it, see when a reviewer has picked it up, and learn the outcome.

**Why this priority**: Without this, review feels like a black hole and discourages exactly the newcomers the feature is meant to welcome.

**Independent Test**: Post a held message, edit it twice, confirm the reviewer sees the latest version live, have a reviewer claim it and confirm the label changes, then withdraw a second message and confirm no one else ever sees it.

**Acceptance Scenarios**:

1. **Given** a pending held message, **When** the sender edits its content, topic or attachments (any number of times), **Then** the reviewers' view always shows the latest version, updated live.
2. **Given** a pending held message, **When** the sender withdraws it, **Then** it is removed for everyone, is never delivered, and the sender is offered "Restore to compose box".
3. **Given** a reviewer claims the message, **Then** the sender's label changes to "In review"; **and when** the claim is released or lapses, **Then** it returns to "Waiting for review".
4. **Given** a message that has been resolved (approved, rejected, expired) or withdrawn, **When** the sender tries to edit or withdraw it, **Then** the attempt is refused with a clear explanation.
5. **Given** a rejected message, **Then** the sender sees "Your message to #channel was not approved" together with the reviewer's reason if one was given.
6. **Given** a sender who has been offline for 15 minutes since the message was held and it is still pending, **Then** they receive exactly one email saying the message is waiting for review, with View and Withdraw options.
7. **Given** a sender who already has the maximum number of pending held messages allowed by the server, **When** they post again, **Then** they get a clear error and nothing new is held.
8. **Given** a sender whose message is held, **When** it is shown to them, **Then** they are told that mentions in it will notify people only once it is approved.

---

### User Story 3 - Reviewer queue with claim, hand-off and resolve (Priority: P1)

Anyone who reviews at least one channel gets a single Review queue listing waiting messages across all their channels, oldest first. They claim an item, then approve, approve & trust, or reject it, or hand it to a colleague.

**Why this priority**: The queue is what makes review fast enough (under 10 minutes median) to be useful, and claim/hand-off is what makes it workable for teams in several time zones.

**Independent Test**: With two reviewers and held messages in three channels, confirm both see one combined oldest-first queue, that a claim by one is visible to the other and blocks them from resolving it, that hand-off moves the item (even to a reviewer of a different channel), and that approve/reject work.

**Acceptance Scenarios**:

1. **Given** a user who reviews at least one channel, **Then** they see a Review queue entry with a live count of waiting items; **and given** a user who reviews no channel and holds no claimed items, **Then** they do not.
2. **Given** items in several channels the reviewer covers, **When** they open the queue, **Then** items are listed oldest first, each showing channel, topic, sender, sent time, rendered latest content with attachments, classifier verdict and reason (if any), the sender's prior approved/rejected counts in this channel, and claim state.
3. **Given** an unclaimed item, **When** a reviewer claims it, **Then** other reviewers see the claimer's name and cannot resolve it; **and when** 30 minutes pass without action, **Then** the claim lapses.
4. **Given** an item claimed by someone else, **When** an organization administrator releases the claim, **Then** it becomes unclaimed again.
5. **Given** an unclaimed item, **When** a reviewer of that channel approves or rejects it directly, **Then** the claim and resolution happen in one step.
6. **Given** a claimed item, **When** the claimer hands it to another reviewer (with optional note), **Then** it moves to the recipient's queue as claimed by them, even if the recipient does not review that channel, and the recipient can resolve it or hand it on; the recipient gains access to that item only, not to the channel's other held items.
7. **Given** a hand-off to a user who is not a reviewer of any channel, **Then** it is refused.
8. **Given** a reviewer selects up to 50 items, **When** they bulk approve or reject, **Then** each item they may act on is resolved, and any they may not act on (or that were already resolved) are skipped and listed; selecting more than 50 is refused.
9. **Given** a reviewer rejects with a reason, **Then** the sender sees that reason; the rejected message is never delivered to or seen by anyone else.
10. **Given** a reviewer opens an item's history, **Then** they see creation, edits, claims, releases, hand-offs (from, to, note), classifier results, and resolution, in order.
11. **Given** an item sits unresolved for 14 days, **Then** it is rejected automatically with the reason "Expired" and the sender is informed as for any rejection.
12. **Given** a reviewer who, between hold and approval, loses reviewer status or the sender has been deactivated or lost access to the channel, **When** approval is attempted, **Then** the system re-checks and refuses delivery that the sender could not have made, explaining why.

---

### User Story 4 - Approve and reject from email without signing in (Priority: P2)

A TA or volunteer moderator receives an email listing waiting messages and acts on them from a phone with one tap, without signing in.

**Why this priority**: Requiring sign-in was the top reason for abandoned approvals in the pilot; it drives the median-time goal. It is P2 because the queue (P1) must exist first, and because it carries the most security risk and so needs the most care.

**Independent Test**: Trigger a reviewer email, open an Approve link on a device with no session, confirm nothing changes until the confirmation button is pressed, press it, and confirm the item is delivered and attributed to that reviewer via email. Open the same item's link from a second reviewer and confirm it reports the item already resolved.

**Acceptance Scenarios**:

1. **Given** unclaimed items in channels a reviewer covers, **When** the digest interval elapses (at most once per 10 minutes), **Then** the reviewer (subject to their notification settings) receives an email listing each waiting message (channel, topic, sender, content as of the email) with Approve, Reject and Open actions.
2. **Given** a reviewer email link, **When** it is opened without a session, **Then** the page shows the held message and a single confirmation button for that action, and changes nothing until the button is pressed.
3. **Given** the confirmation is pressed, **Then** the action is applied, the page shows the result (for example, "Approved — delivered to #help > install issues"), and offers to switch to a different action ("Changed your mind? Reject instead") that again requires confirmation, as long as the item is still pending.
4. **Given** two reviewers receive the same email content, **When** the first resolves the item, **Then** the second sees "Already approved by <name> at 10:42".
5. **Given** an item that was resolved, withdrawn or expired, **Then** its links no longer allow any action and show the final state only.
6. **Given** a link from the sender's waiting email, **Then** it allows only viewing and withdrawing; manually changing it to an approve/reject action does not work.
7. **Given** a link from a reviewer email, **Then** it cannot be used to withdraw the message or to act on any other held message.
8. **Given** an email link used by someone who is no longer a reviewer of the channel (and does not hold the claim), **Then** the action is refused.
9. **Given** an action taken via email, **Then** the history and audit record show the named reviewer and "via email".
10. **Given** a modified, truncated or random link, **Then** the page reveals nothing about any held message.

---

### User Story 5 - Approve & trust so good senders stop being reviewed (Priority: P2)

A reviewer, who need not be a group administrator, chooses "Approve & trust" so the sender is approved and no longer held in that channel.

**Why this priority**: Reduces reviewer load over time and removes the need for administrator involvement; important but only valuable after P1 flows exist.

**Independent Test**: Approve & trust a held sender in a channel with no skip-review group; confirm the message is delivered, the channel-specific trusted-senders group exists with the sender in it, and the sender's next post to that channel is delivered immediately but is still held in other review channels.

**Acceptance Scenarios**:

1. **Given** a channel with no skip-review group, **When** a reviewer chooses Approve & trust, **Then** the message is approved, a group named "<channel name> trusted senders" is created and set as the channel's skip-review group (administered by the channel's administrators), and the sender is added to it.
2. **Given** that sender posts again in the same channel, **Then** the message is delivered immediately; **and in another channel with review**, **Then** it is still held per that channel's rules.
3. **Given** the channel's skip-review group is a shared, existing or role-based group (for example "TAs" or "Moderators"), **Then** Approve & trust is not offered, in the queue or in email, and any attempt via the API is refused.
4. **Given** the reviewer is not a member of the trusted-senders group and has no group-management rights, **Then** Approve & trust still works, and adds only that one sender to only that one group.
5. **Given** the sender is trusted, **Then** the group-membership change is recorded in the audit log attributing the reviewer.

---

### User Story 6 - Configure review for a channel (Priority: P2)

A channel administrator (or organization administrator) configures the policy, review group, skip-review group and classifier in the channel's permissions settings.

**Why this priority**: Needed to enable P1, but the minimum configuration (policy + default reviewers) is small, so full configuration UX is P2.

**Independent Test**: As a channel administrator, set policy, review group and skip-review group; confirm validation (for example no empty review group while review is on), that non-administrators cannot change them, and that every change appears in the audit log with old and new values.

**Acceptance Scenarios**:

1. **Given** a channel administrator or organization administrator, **Then** a Review section appears in channel permissions settings with policy, review group, skip-review group and classifier; other users do not see it as editable.
2. **Given** a new or existing channel, **Then** the default policy is off and nothing changes for the organization until it is turned on.
3. **Given** review is on, **Then** the review group defaults to the channel's administrators and cannot be set to nobody while the policy is not off.
4. **Given** the skip-review group, **Then** any user group in the organization (including system groups) can be chosen.
5. **Given** any change to review settings, **Then** an audit entry records who changed what, from which value to which value.
6. **Given** policy is turned off while messages are pending, **Then** pending items remain reviewable until resolved or expired; new messages are no longer held.
7. **Given** the review group is changed so that a claimer is no longer a reviewer, **Then** their existing claim lapses to unclaimed on the next evaluation unless it was obtained by hand-off.

---

### User Story 7 - Automatic classifier first, humans second (Priority: P3)

An organization points a channel (or the whole organization, as a default) at its own classifier. Held messages are first sent to it; clear approvals and rejections are applied automatically, uncertain ones go to humans.

**Why this priority**: High value for large self-hosted organizations but entirely optional; everything works without it.

**Independent Test**: Configure a classifier returning each verdict in turn and confirm approve and reject resolve automatically (recorded as resolved by the classifier), "review" leaves the item queued with the reason, and a failing or slow classifier leaves it queued with the error shown.

**Acceptance Scenarios**:

1. **Given** a channel with a classifier, **When** a message is held, **Then** it is sent to the classifier; **and after every sender edit**, **Then** it is sent again.
2. **Given** verdict "approve" or "reject", **Then** the item is resolved automatically and recorded as resolved by the classifier; "reject" shows the sender the reason as for any rejection.
3. **Given** verdict "review", **Then** the item stays in the queue with the reason displayed.
4. **Given** an error, an unparseable answer, or no answer within 10 seconds, **Then** after one retry (30 seconds later, for connection errors and server errors only) the item stays in the queue with the error displayed.
5. **Given** the organization has a default classifier, **Then** channels inherit it unless their administrators set a different one or explicitly turn it off.
6. **Given** a channel administrator presses Test with a URL, **Then** a sample held message is sent and the administrator sees the HTTP status, time taken and first 2,000 characters of the response (for a permitted destination).
7. **Given** a classifier URL on a network destination the server operator has not allowed, **Then** it is not contacted; Test and live calls report that the destination is not permitted, with no information about what is at that address.
8. **Given** a classifier result arrives after the item was withdrawn, claimed-and-resolved or expired, **Then** it is ignored; and a result computed from an earlier edit is not applied to a later version.
9. **Given** the classifier receives a message, **Then** it is sent only the data defined in the requirements (message, sender summary, channel, attachment names and sizes) and nothing else.

---

### User Story 8 - Reviewer notifications (Priority: P3)

Reviewers see a live badge, and, per their notification settings, mobile push and email digests while unclaimed items wait.

**Why this priority**: Speeds response but the queue works without it.

**Independent Test**: Hold messages in a reviewed channel and confirm the badge updates live, a push with counts and channel names (no content) is sent per settings, and emails are no more frequent than every 10 minutes and stop when nothing is unclaimed.

**Acceptance Scenarios**:

1. **Given** held messages arrive, are claimed or are resolved, **Then** reviewers' badge counts update in real time.
2. **Given** push is enabled for the reviewer, **Then** they receive a push such as "2 messages waiting in #help" that contains only counts and channel names, never message content or sender names.
3. **Given** email notifications enabled, **Then** at most one reviewer digest per 10 minutes is sent, and none when there are no unclaimed items in their channels.
4. **Given** a reviewer has turned these notifications off in their settings, **Then** they receive none, but still see the badge.

---

### Edge Cases

- A message sent with attachments: attachments are accessible only to the sender and reviewers until approval; after rejection or withdrawal they are never accessible to others.
- A held message that mentions users, user groups or contains alert words: no notification is generated until approval; on approval notifications behave as for any new message at that time, and the mentioned users must otherwise have access to the channel.
- Channel is archived, deleted, made private, or the sender is deactivated or unsubscribed while a message is pending: pending items are handled sensibly (approval is refused if the sender could no longer post; items for a deleted channel are removed from queues).
- Sender's role changes (becomes administrator/moderator, ages past the threshold, joins the skip-review group) while messages are pending: already-held items stay held and reviewable; later messages follow the new rules.
- Two reviewers act at the same moment (claim, approve, reject): exactly one wins; the other sees the final state; no duplicate deliveries.
- A message is withdrawn or edited at the moment a reviewer approves it: the approval delivers exactly one consistent version, or fails clearly if the item is no longer pending.
- Delivered message timestamp is the original send time, which may be earlier than other messages already in the channel; it still appears in a sensible position and nothing is reordered unexpectedly for readers.
- Direct messages are never held; edits to already-delivered messages are never reviewed.
- A user is both sender and reviewer of the channel: administrators and moderators are never held; a non-admin reviewer who is held cannot approve their own message.
- Several organizations, realms or channels: held messages, queues, email links and classifier settings never cross organization boundaries.
- A very long message, many attachments, or a message in a high-volume channel: the queue stays usable, and the per-user pending limit protects against flooding.
- Rejected content retention: kept 30 days for the audit trail, visible only to those authorized to see audit history, then permanently deleted. Content of withdrawn messages is deleted on the same schedule. Account/organization deletion also removes held content.
- Feature unavailable (flag off): no channel can enable review; existing behavior is entirely unchanged.
- A deactivated reviewer's claims are released.
- Email delivery failures or a recipient who forwards a reviewer email: the forwarded link still requires the recipient to be an eligible reviewer to take effect and shows nothing for ineligible visitors beyond a generic message.

## Requirements *(mandatory)*

### Functional Requirements

**Channel review settings**

- **FR-001**: Channel administrators and organization administrators MUST be able to configure review for a channel in its permissions settings; no one else can.
- **FR-002**: Each channel MUST have a review policy of exactly one of: *off* (default for new and existing channels), *guests* (hold guests), *new members* (hold guests and members whose accounts are younger than the organization's existing new-member threshold), *everyone* (hold everyone not in the skip-review group).
- **FR-003**: Each channel MUST have a review group, using the same selection and semantics as the other channel group permissions, defaulting to the channel's administrators. "Nobody" MUST be rejected while the policy is not off.
- **FR-004**: Each channel MAY have a skip-review group whose members are never held in that channel regardless of policy; any user group in the organization, including system groups, can be chosen.
- **FR-005**: If no skip-review group is set, the system MUST create a group named "<channel name> trusted senders", administered by the channel's administrators, the first time a sender is trusted in the channel, and set it as the skip-review group.
- **FR-006**: Administrators and moderators MUST never be held. Bots MUST be held under the same rules as their owner.
- **FR-007**: Channels MUST be able to use an optional classifier address; the organization MAY have a default classifier that channels inherit unless their administrators set a different address or explicitly turn the classifier off. Administrators MUST be able to test the address from the settings.
- **FR-008**: Every change to a channel's review settings MUST be audit-logged with actor and old and new values; changes to the organization default classifier MUST be audit-logged likewise.

**Sending and waiting**

- **FR-009**: Review MUST be evaluated only after all existing checks on whether the sender may post in the channel, so review can never allow a message the sender could not otherwise post.
- **FR-010**: When a message is held, the send MUST succeed and report to the sender that it was held and give an identifier for the held message, instead of a delivered-message identifier. The sender is told, at that moment, that mentions in it will take effect only after approval.
- **FR-011**: A held message MUST be stored but MUST NOT exist as a normal message (and so MUST NOT be searchable, counted as unread, in conversation lists, in the inbox, in message fetches, in exports or in any notification) for anyone other than its sender and, through the Review queue, those authorized to review or hold a claim on it.
- **FR-012**: The sender MUST see their held message in their feed at its position, labeled "Waiting for review", visible only to them, and labeled "In review" while claimed.
- **FR-013**: While pending, the sender MUST be able to edit content, topic and attachments any number of times, and to withdraw the message; the latest version MUST be what reviewers see and what is delivered. Neither action is available after resolution.
- **FR-014**: If the sender is offline 15 minutes after a message is held and it is still pending, the system MUST send them one email about it, with View and Withdraw options.
- **FR-015**: The server MUST cap pending held messages per user (default 20, operator-configurable); beyond that the send fails with a clear error.

**Review queue and claiming**

- **FR-016**: The Review queue MUST list, oldest first, held messages from every channel the user reviews plus items handed to or claimed by them, each with channel, topic, sender, sent time, latest rendered content with attachments, classifier verdict and reason, claim state, and the sender's earlier approved and rejected counts in that channel.
- **FR-017**: Any reviewer of the channel MUST be able to claim an unclaimed item; the claimer's name is shown to other reviewers; only the claimer (or an organization administrator via release) may resolve a claimed item; claims lapse after 30 minutes without action.
- **FR-018**: Organization administrators and the claimer MUST be able to release a claim.
- **FR-019**: A reviewer of the channel MUST be able to resolve an unclaimed item directly, which claims and resolves in a single step.
- **FR-020**: The claimer MUST be able to hand an item to another user who is a reviewer of at least one channel, with an optional note. The recipient holds the claim, can see and resolve only that item (not the channel's other items), and can resolve or hand it on.
- **FR-021**: Reviewers MUST be able to approve or reject up to 50 selected items at once from any channels they may act on; ineligible or already-resolved items are skipped and reported individually, and the rest succeed.
- **FR-022**: Each item MUST keep an append-only history (creation, edits, claims, releases, hand-offs with from/to/note, classifier results, resolution, withdrawal) visible to reviewers.
- **FR-023**: Users who are reviewers (or hold a claimed item) MUST see the Review queue in navigation with a live count, and MUST receive live updates when items are added, changed or removed. Senders MUST receive live updates for their own held messages.
- **FR-024**: A reviewer who is also the sender of a held message MUST NOT be able to resolve it.

**Resolution**

- **FR-025**: *Approve* MUST deliver the message as it currently stands (content, topic, attachments) through the normal delivery path, with the original sender and original send time, after re-checking that the sender could still post to the channel; from then on it is an ordinary message.
- **FR-026**: *Approve & trust* MUST approve and then add the sender to the channel's trusted-senders group, as one action, without requiring the reviewer to have group-management permission. It MUST be offered, and accepted by any route, only when the skip-review group is the channel-specific trusted-senders group (existing or yet to be created); otherwise it MUST be hidden and refused.
- **FR-027**: *Reject* MUST remove the item, never deliver it, and inform the sender ("Your message to #channel was not approved", with the optional reason).
- **FR-028**: Rejected and withdrawn content MUST be retained for 30 days for audit and then permanently deleted. An item not resolved within 14 days MUST be rejected automatically with the reason "Expired".
- **FR-029**: Resolution MUST be atomic: concurrent attempts yield exactly one outcome and at most one delivered message.
- **FR-030**: Every resolution MUST be audit-logged with the held message, action, actor and route (queue, email, classifier). Trusting a sender MUST also produce the normal group-membership audit entry.

**Classifier**

- **FR-031**: If a channel has a classifier, each held message MUST be sent to it when held and again after each sender edit; "approve" and "reject" MUST be applied automatically and recorded as resolved by the classifier; "review" MUST leave the item queued with the reason shown.
- **FR-032**: Classifier errors, unparseable answers and no answer within 10 seconds MUST leave the item queued for humans with the error shown; connection errors and server errors MUST be retried once after 30 seconds.
- **FR-033**: The classifier request MUST contain only: held-message identifier, organization, channel (id, name), topic, content as written, sender (id, role, account age in days), and attachment file names and sizes. Classifier answers MUST be treated as untrusted input and validated; stale answers (for an older version, or an item no longer pending) MUST be ignored.
- **FR-034**: Classifier requests, including Test, MUST obey the server operator's outbound-request policy. Destinations on internal networks MUST be reachable only when the operator has explicitly allowed them; channel and organization administrators MUST NOT be able to override this. Blocked destinations MUST produce a "not permitted" message that reveals nothing about the destination.
- **FR-035**: Test MUST send a sample held message synchronously and show HTTP status, elapsed time and the first 2,000 characters of the response, only for permitted destinations, and only for channel administrators.

**Notifications and email**

- **FR-036**: Mentions, group mentions and alert words in a held message MUST NOT notify anyone, and MUST NOT be disclosed to anyone other than the sender and reviewers, until the message is approved; they are then evaluated and notified as for any new message at approval time.
- **FR-037**: Reviewers MUST be able to receive, per their notification settings, mobile push ("N messages waiting in #channel") containing only counts and channel names, and an email digest no more often than every 10 minutes while unclaimed items exist in their channels. Each emailed message lists channel, topic, sender, content as of the email, with Approve, Reject and Open actions.
- **FR-038**: The sender MUST be informed of rejection (with reason), and of expiry.

**One-click email actions**

- **FR-039**: Email action links MUST work without signing in, be unguessable, and be specific to one held message and one recipient. Sender links permit only *view* and *withdraw*; reviewer links permit *view*, *approve*, *approve & trust* (when allowed) and *reject*, never *withdraw*.
- **FR-040**: Opening a link MUST NOT change any state. The landing page MUST show the held message and a single explicit confirmation control; only confirmation applies the action. Switching to a different action requires its own confirmation.
- **FR-041**: Links MUST stop permitting actions once the item is resolved, withdrawn or expired, and at confirmation time the system MUST verify the recipient is still eligible (a reviewer of the channel, or the claimer, or the sender for sender links). When an item has been resolved by someone else the page MUST say who resolved it, how and when.
- **FR-042**: Actions through email links MUST be attributed to the named recipient and recorded as "via email".
- **FR-043**: Invalid, expired or ineligible links MUST reveal nothing about any held message, and repeated invalid attempts MUST be rate-limited.

**Access, API and rollout**

- **FR-044**: All capabilities (listing, viewing, editing, withdrawing, claiming, releasing, handing off, resolving, bulk resolving, configuration, test, live updates) MUST be available to clients through the public API, documented in the API documentation and API changelog, and so usable by the mobile app. Initial client state MUST include a sender's own pending items and a reviewer's per-channel queue counts.
- **FR-045**: Held-message access MUST be enforced on the server for every read and write path, including listing and detail views by identifier; guessing identifiers MUST NOT reveal items to unauthorized users.
- **FR-046**: The feature MUST be controlled by a feature flag; when off, the system behaves exactly as before. With default settings (policy off) there MUST be no behavior change for any organization.
- **FR-047**: New organizations with open sign-up MUST show administrators a dismissible suggestion to turn on review for new members in the general channel.
- **FR-048**: The system MUST record analytics for held messages per day, median time to resolution, approve/reject ratio, share resolved by classifier and share resolved from email.
- **FR-049**: User-facing documentation (help center) MUST cover enabling review, the sender and reviewer experience, email actions, trusting senders and the classifier.
- **FR-050**: Direct messages MUST NOT be held, and edits to delivered messages MUST NOT be reviewed.

### Key Entities

- **Held message**: A channel message stopped before delivery. Attributes: organization, channel, sender, sending client, topic, content (and rendered form), attachments, original send time, state (pending, approved, rejected, withdrawn, expired), current claim (claimer and time), latest classifier verdict and reason, resolution (who, when, reason, route, delivered message).
- **Held message event**: One entry in an append-only history of a held message (created, edited, claimed, released, handed off, classified, resolved, withdrawn).
- **Email action link**: An unguessable, recipient-specific, single-message credential permitting a defined set of actions until the item is no longer pending; separate links for sender and reviewer purposes.
- **Channel review settings**: Policy, review group, skip-review group, classifier address (inherit / custom / off), on each channel.
- **Organization review defaults**: Default classifier address; reuse of the existing new-member threshold.
- **Trusted-senders group**: The channel-specific group of senders exempt from review, created on first trust.
- **Review audit entries**: Settings changes and resolutions, tied to the existing organization audit log.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In design-partner organizations, the median time from a message being held to being approved is under 10 minutes during the organizations' working hours.
- **SC-002**: In design-partner organizations, fewer than 1% of approved messages are later deleted by moderators.
- **SC-003**: In every test and pilot, 0 held messages are visible to anyone other than the sender and authorized reviewers before approval, and 0 rejected, withdrawn or expired messages are ever seen by anyone else, including through search, notifications, unread counts, email previews and attachment links.
- **SC-004**: A reviewer can approve a waiting message from an email on a phone, with no sign-in, in under 30 seconds from opening the email, and opening a link alone (including by automated link scanners) never changes a message's state.
- **SC-005**: A reviewer working across at least 10 channels can find and resolve the next waiting item from a single queue, without switching channels, in at most 3 interactions.
- **SC-006**: When two reviewers act on the same item simultaneously, 100% of cases end with a single outcome and at most one delivered message.
- **SC-007**: After the first "Approve & trust", the same sender's next message in that channel is delivered without review 100% of the time, without involving an administrator.
- **SC-008**: For channels with a classifier, messages receiving a clear approve or reject verdict reach their outcome with no human action; any classifier failure results in the message waiting for a human within 1 minute (never silently approved or lost).
- **SC-009**: No organization sees any change in behavior until a channel administrator turns review on (0 messages held with default settings).
- **SC-010**: Sender edits and withdrawals made while pending are reflected in reviewers' queues within 5 seconds, and claim changes are reflected in the sender's label within 5 seconds.
- **SC-011**: Fewer than 10% of reviewers in design-partner organizations report abandoning an approval because of sign-in or navigation friction (versus the top abandonment cause in the pilot).
- **SC-012**: Support requests asking for approval-before-posting or a moderation queue decline measurably in the two quarters after launch compared with the preceding twelve months' 146 tickets.

## Assumptions

- Design decisions on conflicts and open questions are recorded in *Clarifications* above and apply as stated: mentions notify at approval only; email links are purpose-scoped, per recipient, non-state-changing on open, and attributed to the named person; Approve & trust is only for the channel-specific trusted-senders group; classifier calls obey operator outbound policy with internal destinations allowed only by the operator; drafts restore on withdraw; prior approve/reject counts are shown; bulk is not limited to one channel; the product name is "Message review".
- The existing organization new-member threshold is reused as is; no new threshold is introduced.
- Reviewer notification preferences are added to the existing notification settings with defaults that match other moderation notifications (reviewers receive badge and email by default; push per existing push defaults).
- A reviewer's eligibility is evaluated at the time of each action, not when the item was held.
- Hand-off recipients are limited to users who are reviewers of at least one channel; the recipient's access is limited to the handed-off item.
- Mobile app screens are delivered by the separate mobile project; this feature delivers the server behavior, public API, live updates and push content they need, plus the full web experience.
- The feature rollout (flag for design partners from 2027-02-01, default on at beta 2027-03-08, GA 2027-05-17) and milestone dates in the PRD are treated as planning context, not requirements on the system.
- The per-user held limit default is 20 and the 14-day expiry, 30-minute claim lapse, 15-minute sender email delay, 10-minute digest interval, 10-second classifier timeout, one retry after 30 seconds, 50-item bulk limit, 30-day retention and 2,000-character test output are fixed product values taken from the PRD.
- Real-time updates, push and email rely on the platform's existing delivery mechanisms and their usual delivery guarantees.
- The platform's existing audit logging, user groups and channel permission model are reused; reviewers' ability to see held content is limited to what is needed for review.
- Held-message content is treated as sensitive: it is not included in server logs, analytics or push notifications.
- Review does not apply to direct messages, to edits of delivered messages, or to messages from administrators and moderators, per the PRD's non-goals.
