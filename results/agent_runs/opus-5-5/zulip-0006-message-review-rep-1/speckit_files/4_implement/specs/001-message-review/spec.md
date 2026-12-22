# Feature Specification: Message Review

**Feature Branch**: `001-message-review`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Message Review — Let new voices in without letting spam, mistakes and abuse in with them' (approved at design review 2026-12-03): per-channel review policies that hold some channel messages until a reviewer approves them, a shared Review queue with claim / hand-off / approve / approve & trust / reject, sender editing and withdrawal of held messages, one-click email actions, reviewer notifications, an optional organization-operated classifier, audit logging and analytics."

## Overview

Organizations that let people they don't know well yet post in their channels (open-sign-up communities, universities with students and guests, companies with contractors) can today either stop those people from posting or clean up after the fact. Message review adds a third option: a channel can require that some messages are **held** and seen by a **reviewer** before anyone else sees them. Reviewers work one shared queue across all the channels they review, can act from the web, mobile and email, can coordinate (claim, hand off), and can mark senders as trusted so they stop being reviewed. Organizations can optionally have their own classifier make a first decision.

The central guarantee of this feature (PRD Goal 2) is: **nobody other than the sender and the people authorized to review a held message sees its content before it is approved, and a rejected or withdrawn message is never seen by anyone else.** Where the PRD's detailed requirements conflict with this guarantee or with Zulip's existing security model, this specification follows the guarantee; each such decision is listed under "Decisions that deviate from the PRD" in the Assumptions section.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Hold messages for review and approve or reject them (Priority: P1)

A channel administrator turns on review for a channel and picks a policy (guests, new members, or everyone not trusted). When a sender covered by the policy posts in that channel, the message is held: the sender sees it in the message feed labeled **Waiting for review**, and nobody else sees it. A reviewer of the channel opens the **Review queue**, sees the message with its channel, topic, sender and send time, and approves it (it is delivered to the channel as an ordinary message, with its original send time) or rejects it with an optional reason (the sender is told it was not approved, with the reason; nobody else ever sees it).

**Why this priority**: This is the core value — "let this person post, but let someone look first". Every other story builds on holding and resolving messages. On its own it already satisfies Northfield's and Verdant's primary asks.

**Independent Test**: Turn on review with policy "guests" in a channel, send a message as a guest, verify that only the guest and the channel's reviewers can see it (feed, search, unread counts, Inbox, Recent conversations, message fetches, notifications), then approve one held message and reject another, and verify delivery and the sender-facing rejection notice.

**Acceptance Scenarios**:

1. **Given** a channel with review policy `off`, **When** any user who may post there sends a message, **Then** the message is delivered exactly as today.
2. **Given** a channel with policy `guests`, **When** a guest sends a message, **Then** the send succeeds, the response reports the message as held with a held-message identifier, and no channel message is created.
3. **Given** a channel with policy `new_members` and an organization new-member threshold of 7 days, **When** a member whose account is 3 days old sends a message, **Then** it is held; **When** a member whose account is 30 days old sends a message, **Then** it is delivered normally.
4. **Given** a channel with policy `everyone`, **When** a member who is not in the channel's skip-review group sends a message, **Then** it is held; **When** a member of the skip-review group sends a message, **Then** it is delivered normally.
5. **Given** any review policy, **When** an organization administrator, owner or moderator sends a message, **Then** it is never held.
6. **Given** a held message, **When** any user other than its sender and the channel's reviewers looks at the channel, searches, checks unread counts, Inbox or Recent conversations, or fetches messages through the API, **Then** the held message does not appear anywhere.
7. **Given** a held message, **When** a reviewer approves it, **Then** it is delivered to the channel and topic it currently has, with the original sender and the original send time, and from then on it behaves as an ordinary message (reactions, replies, edits, moves, deletion and notifications follow normal settings).
8. **Given** a held message, **When** a reviewer rejects it with the reason "Please post this in #off-topic", **Then** the sender sees "Your message to #channel was not approved" with that reason, and no one else ever sees the message.
9. **Given** a sender is not allowed to post in a channel under existing rules, **When** they send a message there, **Then** they get the existing error; review never lets through a message the sender could not otherwise post.
10. **Given** a held message, **When** it is not resolved within 14 days, **Then** it is rejected automatically with the reason "Expired" and the sender is informed.

---

### User Story 2 - Sender edits, withdraws and follows the status of a held message (Priority: P1)

The sender sees their held message at its position in the feed, labeled **Waiting for review**, which changes to **In review** while a reviewer has claimed it. While it waits, the sender can edit content, topic and attachments any number of times using the normal edit UI, or withdraw it entirely.

**Why this priority**: Without it, a held message is a black box for the sender, who cannot fix typos or retract a mistake (31% of held messages were edited in the Northfield pilot). Required for the feature to feel like normal posting.

**Independent Test**: As a held sender, edit the content and topic of a held message, verify the reviewer's queue shows the new version live; withdraw another held message and verify nobody else can ever see it; observe the label change when a reviewer claims and releases.

**Acceptance Scenarios**:

1. **Given** a held message, **When** its sender views the channel, **Then** they see the message at its position with the label **Waiting for review**, and no other user sees it.
2. **Given** a held message, **When** the sender edits its content, topic or attachments, **Then** the edit is saved, the reviewers' queue shows the latest version without reloading, and the edit is recorded in the item's history.
3. **Given** a held message, **When** the sender withdraws it, **Then** it disappears from the sender's feed and the reviewers' queue, and no one else ever sees it.
4. **Given** a held message, **When** a reviewer claims it, **Then** the sender's label changes to **In review**; **When** the claim is released or lapses, **Then** it changes back to **Waiting for review**.
5. **Given** a held message has been approved, rejected, withdrawn or expired, **When** the sender attempts to edit or withdraw it as a held message, **Then** the action is refused with a clear message.
6. **Given** a sender is offline for 15 minutes after a message is held and it is still pending, **When** that time passes, **Then** they receive exactly one email per held message ("Your message to #help is waiting for review") with **View** and **Withdraw** buttons.
7. **Given** a user already has the maximum number of pending held messages (default 20), **When** they send another message that would be held, **Then** they receive an error explaining they have too many messages waiting for review.

---

### User Story 3 - Shared review queue with claim and hand-off (Priority: P2)

A reviewer opens the **Review queue** from the left sidebar and sees, oldest first, all pending held messages from every channel they review plus any items handed to them. They claim an item so colleagues don't duplicate work, then resolve it. If unsure, they hand it to a colleague who knows the topic, with a note.

**Why this priority**: Makes review a team effort across time zones (Northfield) and keeps multiple reviewers from colliding. P1 already works with a single reviewer resolving unclaimed items directly.

**Independent Test**: With two reviewers on two channels, verify each sees a combined queue, that a claim shows the claimer's name to the other and prevents them from resolving, that a claim lapses after 30 minutes, and that a hand-off moves the item to the recipient as claimed by them.

**Acceptance Scenarios**:

1. **Given** a user who is a reviewer in channels A and B, **When** they open the Review queue, **Then** they see pending held messages from A and B, oldest first, each showing channel, topic, sender, send time, latest rendered content with attachments, classifier verdict and reason (if any), and claim state.
2. **Given** an unclaimed item, **When** reviewer R1 claims it, **Then** other reviewers see it as claimed by R1 and cannot resolve it, and the sender sees **In review**.
3. **Given** an item claimed by R1, **When** 30 minutes pass without R1 acting on it, **Then** the claim lapses and the item is unclaimed again.
4. **Given** an item claimed by R1, **When** an organization administrator releases the claim, **Then** the item becomes unclaimed.
5. **Given** an unclaimed item, **When** a reviewer of its channel resolves it directly, **Then** it is claimed and resolved in one step.
6. **Given** an item claimed by R1, **When** R1 hands it off to R2 with a note, and R2 is eligible to receive it (see FR-033), **Then** the item appears in R2's queue as claimed by R2, the note and hand-off are shown in the item's history, and R2 can resolve it or hand it on.
7. **Given** an item claimed by R1, **When** R1 tries to hand it to a user who is not eligible (see FR-033), **Then** the hand-off is refused and the item is unchanged.
8. **Given** a reviewer selects up to 50 items, **When** they choose bulk approve or bulk reject, **Then** each item they are allowed to resolve is resolved, and items they cannot resolve (claimed by someone else, already resolved, edited since displayed) are reported individually without being changed.
9. **Given** two reviewers act on the same item at the same moment, **When** both requests arrive, **Then** exactly one succeeds and the other is told the item was already claimed or resolved, by whom.

---

### User Story 4 - Approve & trust a sender (Priority: P2)

After approving a student's messages a few times, a TA chooses **Approve & trust**: the message is approved and the student is added to the channel's trusted senders, so their future messages to that channel are no longer held — without needing an administrator.

**Why this priority**: Keeps review load from growing forever and removes the need for administrator involvement (Lakeshore). Depends on P1.

**Independent Test**: In a channel with no skip-review group configured, use Approve & trust on a held message; verify a dedicated "<channel name> trusted senders" group is created, the sender is a member, their next message is delivered without being held, and the membership change appears in the audit log.

**Acceptance Scenarios**:

1. **Given** a channel with review on and no skip-review group configured, **When** a reviewer chooses Approve & trust for the first time, **Then** the message is approved, a group named "<channel name> trusted senders" is created as the channel's skip-review group (managed by the channel's administrators), and the sender is added to it.
2. **Given** a sender has been trusted in channel A, **When** they send another message to channel A, **Then** it is delivered without being held; **When** they send to channel B which also has review on, **Then** channel B's own policy still applies.
3. **Given** the channel's skip-review group is its dedicated trusted-senders group, **When** a reviewer who has no permission to manage that group chooses Approve & trust, **Then** the sender is still added (trusting is part of reviewing).
4. **Given** the channel's skip-review group is a group that is not the channel's dedicated trusted-senders group (an existing group such as *TAs*, or a role-based system group such as *Moderators*), **When** a reviewer views the item, **Then** Approve & trust is only offered if the reviewer already has permission to add members to that group under the organization's normal group settings.
5. **Given** a reviewer uses Approve & trust, **When** the action completes, **Then** the group membership change is recorded in the audit log with the reviewer as the actor, like any other group membership change.

---

### User Story 5 - Act from email and mobile, and get notified (Priority: P2)

A TA receives an email "3 messages waiting in #cs201-section-4" listing each message with **Approve**, **Reject** and **Open** buttons, and approves from their phone with one tap without signing in. Reviewers see a live badge count on the Review queue and, per their notification settings, mobile push notifications.

**Why this priority**: Requiring sign-in on a phone browser was the top reason for abandoned approvals in the Northfield pilot; this is what makes the 10-minute median achievable. Depends on P1.

**Independent Test**: Trigger a reviewer email, use the Approve button from a browser that is not signed in, confirm the action, and verify the message is delivered and attributed to that reviewer "via email"; verify a second recipient's later click reports it as already approved; verify the sender's email links cannot approve.

**Acceptance Scenarios**:

1. **Given** a reviewer has unclaimed items waiting in their channels and email notifications for review enabled, **When** items are waiting, **Then** they receive an email digest at most every 10 minutes listing each waiting message (channel, topic, sender, content as of the email) with Approve, Reject and Open buttons.
2. **Given** a reviewer opens an Approve link from their email in a browser that is not signed in, **When** the landing page loads, **Then** it shows the held message as it currently stands, a confirmation button for Approve, and links to switch to the other actions the reviewer may take (e.g. "Reject instead"); **When** they confirm, **Then** the message is approved and the page shows the result (e.g. "Approved — delivered to #help > install issues") with a link to the delivered message.
3. **Given** an email link is merely fetched (e.g. by an email security scanner or link preview), **When** no one confirms on the landing page, **Then** no action is taken.
4. **Given** a held message has changed (edited by the sender) since the email was sent, **When** the reviewer opens the Approve link, **Then** the landing page shows the current version and clearly flags that it changed since the email; the reviewer confirms the version they are looking at.
5. **Given** several reviewers received the same item, **When** one resolves it, **Then** later clicks by others show "Already approved by <reviewer name> at 10:42".
6. **Given** a sender's "waiting for review" email, **When** the sender uses its links, **Then** they can only view or withdraw their own message; no link in a sender email can approve, trust or reject.
7. **Given** a one-click link, **When** the item has been resolved, withdrawn or expired, or the link is older than its validity period, or the reviewer is no longer allowed to review the item, **Then** the link performs no action and the page explains why.
8. **Given** a reviewer, **When** an item becomes pending or is resolved in any of their channels, **Then** the badge count on their Review queue entry updates in real time; per their settings, they receive a mobile push such as "2 messages waiting in #help" that contains only counts and channel names, never message content.

---

### User Story 6 - Automatic classifier (Priority: P3)

A platform engineer points a channel (or the whole organization by default) at their organization's content classifier and presses **Test** to check that Zulip and the classifier understand each other. From then on, each held message is first sent to the classifier, which can approve it, reject it, or leave it for a human with a reason.

**Why this priority**: Valuable for large organizations (Halden), but review works fully without it.

**Independent Test**: Configure a test classifier, press Test and see the status, time and response; send held messages that the classifier answers with `approve`, `reject`, `review` and with an error/timeout; verify each outcome.

**Acceptance Scenarios**:

1. **Given** an organization default classifier and a channel with no override, **When** a message is held in that channel, **Then** it is sent to the organization's classifier.
2. **Given** a channel whose administrators turned the classifier off, **When** a message is held, **Then** no classifier is called, even if the organization has a default.
3. **Given** a classifier answering `approve`, **When** a message is held, **Then** it is delivered automatically and recorded as resolved by the classifier.
4. **Given** a classifier answering `reject` with a reason, **When** a message is held, **Then** it is rejected automatically, recorded as resolved by the classifier, and the sender is informed.
5. **Given** a classifier answering `review` with a reason, **When** a message is held, **Then** it stays in the queue with the classifier's verdict and reason shown.
6. **Given** a classifier that errors or does not answer within 10 seconds, **When** a message is held, **Then** Zulip retries once after 30 seconds on connection errors or server errors, and if that fails, the item stays in the queue for a human with the error shown on the item.
7. **Given** a sender edits a held message, **When** the edit is saved, **Then** the latest version is sent to the classifier again and the new verdict replaces the old one.
8. **Given** a channel administrator enters a classifier URL and presses Test, **When** the request completes, **Then** they see the HTTP status, the time taken, and the first 2,000 characters of the response, for a request containing only a fixed sample message (never real held messages).
9. **Given** a classifier URL pointing at an address that the server's outgoing-request policy does not allow (e.g. the Zulip server's own internal services or cloud metadata addresses), **When** a held message is classified or Test is pressed, **Then** the request is not made and a clear error is shown; self-hosted operators can allow specific internal classifier addresses through the server's existing outgoing proxy configuration.

---

### User Story 7 - Configure review for a channel (Priority: P1, delivered with Story 1)

Channel administrators and organization administrators open *Channel settings → Permissions → Review* to choose the review policy, the review group, the skip-review group and the classifier. Organization administrators set the organization's default classifier.

**Why this priority**: Required to turn the feature on; delivered together with Story 1.

**Independent Test**: As a channel administrator, change each review setting and verify it takes effect, that non-administrators cannot change them, and that each change is recorded in the audit log with old and new values.

**Acceptance Scenarios**:

1. **Given** any existing or newly created channel, **When** nobody changes its settings, **Then** its review policy is `off` and behavior is unchanged.
2. **Given** a channel administrator, **When** they set the policy, review group, skip-review group or classifier, **Then** the change takes effect for new messages immediately and is recorded in the audit log with actor, old and new values.
3. **Given** a user who is not a channel administrator nor an organization administrator, **When** they try to change review settings, **Then** the change is refused.
4. **Given** a review policy other than `off`, **When** an administrator tries to set the review group to "nobody", **Then** the change is refused; **Given** the review group is "nobody", **When** they try to turn review on, **Then** it is refused.
5. **Given** the default review group, **When** review is turned on, **Then** the reviewers are the channel's administrators.

---

### Edge Cases

- **Sender loses access or is deactivated while held**: on approval, the existing send permission checks are re-run against the current state; if the sender can no longer post to the channel (removed from a private channel, lost `can_send_message_group`, deactivated, channel archived), approval fails with an explanation and the reviewer may reject instead. Pending items from deactivated senders are withdrawn automatically.
- **Channel archived or deleted while messages are held**: pending items for that channel are rejected automatically with the reason "Channel archived" (or removed with the channel on deletion).
- **Review turned off while items are pending**: pending items stay in the queue and are resolved normally; new messages are no longer held.
- **Reviewer removed from the review group**: they immediately lose access to that channel's held items, including items they had claimed (the claim is released), and any one-click links issued to them stop working.
- **Hand-off recipient later loses eligibility**: the claim is released and the item returns to the channel's normal queue.
- **Sender edits while a reviewer is looking**: the approval is bound to the version the reviewer saw; if the content, topic or attachments changed since, the approval is refused and the reviewer is shown the new version to decide again (prevents swapping in different content after a reviewer has looked).
- **Sender edits while the item is claimed**: allowed; the item stays claimed, the queue shows the new version live, and the version check above applies.
- **Classifier verdict arrives after a human resolved the item, or for an outdated version**: it is recorded in the history but has no effect.
- **Bot senders**: bots are held under the same rules as their owner (e.g. a guest's bot is held under `guests`; a bot owned by an administrator is never held).
- **Messages sent by Zulip itself** (notification bot, welcome bot, system messages): never held.
- **Mentions in held messages**: no one is notified of mentions, group mentions, wildcard mentions or alert words while the message is held; normal notifications happen on approval (see Decisions).
- **Attachments in held messages**: uploaded files referenced only by a held message are accessible to the sender and to users authorized to review that held message, and to no one else until the message is approved.
- **Very long-held items and limits**: items expire after 14 days; a sender cannot exceed the per-user pending limit.
- **Skip-review group is deleted or deactivated**: the channel behaves as if no skip-review group is set.
- **Moving a held message to another channel by editing**: the sender may only change the topic, not the channel, of a held message (see Assumptions).
- **Rejected content retention**: rejected content is kept for 30 days for the audit trail and then deleted permanently; withdrawn content is deleted promptly.

## Requirements *(mandatory)*

### Functional Requirements

**Channel review settings**

- **FR-001**: Each channel MUST have a Review section in its permission settings, editable by the channel's administrators and organization administrators, like other channel permissions.
- **FR-002**: Each channel MUST have a review policy with values `off` (default for all existing and new channels), `guests` (hold messages from guests), `new_members` (hold messages from guests and from members whose account is younger than the organization's existing new-member threshold), and `everyone` (hold messages from everyone not in the skip-review group).
- **FR-003**: Each channel MUST have a review group setting with the same picker and semantics as other channel group-permission settings, defaulting to the channel's administrators. "Nobody" MUST NOT be allowed while the review policy is not `off`.
- **FR-004**: Each channel MUST have an optional skip-review group; members of this group are never held in this channel regardless of policy. Any user group of the organization, including role-based system groups, MAY be chosen.
- **FR-005**: Each channel MUST have an optional classifier setting with three states: inherit the organization default (default), use a channel-specific URL, or off. Organization administrators MUST be able to set an organization-wide default classifier URL.
- **FR-006**: Organization owners, administrators and moderators MUST never be held. Bots MUST be held under the same rules as their owner. Messages generated by Zulip itself MUST never be held.
- **FR-007**: Every change to a channel's review settings MUST be recorded in the organization audit log with actor, old value and new value.

**Sending and waiting**

- **FR-008**: The review policy MUST be evaluated only after all existing permission checks for sending to the channel have passed; review MUST never allow a message the sender could not otherwise post.
- **FR-009**: When a message is held, the send MUST succeed and report to the client that the message is held, with an identifier for the held message, instead of a message identifier. No channel message is created until approval.
- **FR-010**: Held messages MUST NOT appear in message feeds, message fetches, search, unread counts, Inbox, Recent conversations, email digests, or any notification, for anyone except the sender (in their own feed) and users authorized to review that held message (through the Review queue and review notifications).
- **FR-011**: The sender MUST see each of their held messages at its position in the feed with the label **Waiting for review**, or **In review** while it is claimed.
- **FR-012**: While a held message is pending, its sender MUST be able to edit its content, topic and attachments any number of times, through the normal edit UI and API. Every edit MUST be reflected live in the Review queue and recorded in the item's history.
- **FR-013**: While a held message is pending, its sender MUST be able to withdraw it. A withdrawn message MUST never be visible to anyone else afterwards, and its content MUST be deleted.
- **FR-014**: If a sender has been offline for 15 minutes after a message is held and it is still pending, they MUST receive one email for that message with View and Withdraw actions.
- **FR-015**: A user MUST NOT be able to have more than a server-configurable number (default 20) of pending held messages; a send that would exceed this MUST fail with a clear error.

**Review queue**

- **FR-016**: Every user who is in the review group of at least one channel, or who currently holds a handed-off claim, MUST see a **Review queue** entry in the left sidebar, with a live badge count of waiting items.
- **FR-017**: The Review queue MUST list, oldest first, pending held messages from every channel in which the user is a reviewer, plus items claimed by the user through hand-off. Each item MUST show channel, topic, sender, send time, latest rendered content with attachments, classifier verdict and reason if any, claim state, and a history of what happened to it.
- **FR-018**: A reviewer of the item's channel MUST be able to claim an unclaimed item. A claimed item MUST show the claimer's name to other reviewers and MUST only be resolvable by its claimer. A claim MUST lapse after 30 minutes without action by the claimer. The claimer and organization administrators MUST be able to release a claim.
- **FR-019**: The claimer MUST be able to resolve an item as **Approve**, **Approve & trust** (when offered, see FR-026), or **Reject** with an optional reason shown to the sender. A reviewer of the item's channel MUST be able to resolve an unclaimed item directly, which claims and resolves it in one step.
- **FR-020**: Any resolution by a person MUST apply to the specific version of the held message that person was shown; if the content, topic or attachments changed since, the resolution MUST be refused and the current version shown.
- **FR-021**: The claimer MUST be able to hand off an item, with an optional note, to an eligible recipient (FR-033). The item MUST then be claimed by the recipient and appear in their queue; the recipient can resolve it or hand it on.
- **FR-022**: Reviewers MUST be able to approve or reject up to 50 selected items in one action; each item is checked and resolved individually, with per-item results reported.
- **FR-023**: Concurrent actions on the same item (claims, resolutions, edits, withdrawal, classifier verdicts) MUST result in exactly one consistent outcome; losers are informed of what happened.

**Resolution**

- **FR-024**: Approval MUST deliver the held message's approved version (content, topic, attachments) to the channel as an ordinary message from the original sender, with the original send time, after re-checking that the sender is still allowed to post to the channel. From then on it MUST behave like any other message, including normal mention, alert-word and notification processing at delivery.
- **FR-025**: When Approve & trust is used, the system MUST approve the message and then add the sender to the channel's skip-review group, so their future messages in that channel are not held.
- **FR-026**: If the channel has no skip-review group, the first Approve & trust MUST create a dedicated group named "<channel name> trusted senders", managed by the channel's administrators, and set it as the channel's skip-review group. Reviewers MUST be able to add senders to the channel's dedicated trusted-senders group without group-management permission. For any other skip-review group (an existing user group or a role-based system group), Approve & trust MUST only be offered to, and accepted from, reviewers who already have permission to add members to that group under normal rules; for role-based system groups it is never offered.
- **FR-027**: Rejection MUST notify the sender that their message to the channel was not approved, with the reason if given; the message MUST never be visible to anyone else. Rejected content MUST be retained for 30 days for the audit trail and then permanently deleted.
- **FR-028**: Held messages not resolved within 14 days MUST be rejected automatically with the reason "Expired".
- **FR-029**: Every resolution MUST be recorded in the organization audit log with the held message identifier, action, actor (the individual person, or the classifier, or the system for expiry) and channel used (queue, email, classifier, automatic).

**Classifier**

- **FR-030**: If a classifier applies to the channel, each held message MUST be sent to it when held and again after each sender edit, with the held message identifier, organization, channel id and name, topic, content, sender id, role and account age in days, and attachment names and sizes. The verdicts `approve` and `reject` MUST be applied automatically and recorded as resolved by the classifier; `review` leaves the item in the queue with the classifier's reason shown. A verdict for an outdated version or an already-resolved item MUST be ignored apart from being recorded in history.
- **FR-031**: If the classifier errors or does not answer within 10 seconds, the system MUST retry once after 30 seconds on connection errors or server errors; if it still fails, the item MUST stay in the queue for a human with the error shown on the item.
- **FR-032**: All requests to classifiers (including Test) MUST go through the server's existing controlled outgoing-request path used for other organization-configured outbound requests (such as outgoing webhooks), so that they cannot reach destinations the server operator has not allowed. Channel and organization administrators MUST be able to use a **Test** action that sends a fixed sample message to a URL and shows the HTTP status, time taken and the first 2,000 characters of the response.

**Permissions**

- **FR-033**: A held message MUST be viewable and actionable only by: its sender (view, edit, withdraw while pending); members of its channel's review group (view, claim, resolve); its current claimer (view, resolve, hand off, release); and organization administrators (release claims). A hand-off recipient MUST be a user who could read the channel's messages under existing channel access rules and who is a reviewer of at least one channel; handing off to anyone else MUST be refused, so that hand-off never reveals held content of a channel to someone who could not read that channel.
- **FR-034**: Senders MUST NOT be able to claim, resolve, or trust their own held messages through any path, even if they are also members of the review group (an administrator or moderator is never held, so this only affects other reviewers who are held, e.g. under `everyone`).

**One-click email actions**

- **FR-035**: Each one-click link MUST be specific to one recipient, one held message and the set of actions that recipient is allowed to take: reviewer links allow view, approve, approve & trust (if offered) and reject; sender links allow only view and withdraw. A link MUST never allow an action its recipient could not take while signed in.
- **FR-036**: One-click landing pages MUST work without signing in, MUST show the held message as it currently stands, and MUST require an explicit confirmation on the page before performing any state-changing action; merely loading a link MUST NOT change anything.
- **FR-037**: The first confirmed resolution wins; later attempts on the same item MUST show who resolved it and when (e.g. "Already approved by <name> at 10:42").
- **FR-038**: One-click links MUST stop working when the item is resolved, withdrawn or expired, when the recipient is no longer allowed to perform the action (e.g. removed from the review group, deactivated), and in any case after 14 days.
- **FR-039**: Actions taken through a one-click link MUST be attributed to the individual recipient of the link, marked "via email", in history and audit log.

**Notifications**

- **FR-040**: Reviewers MUST have notification settings for review activity. Per those settings, they MUST receive mobile push notifications that contain only counts and channel names (e.g. "2 messages waiting in #help"), and an email digest at most every 10 minutes while there are unclaimed items in their channels, listing each waiting message with Approve, Reject and Open actions.
- **FR-041**: Mentions, group and wildcard mentions and alert words in a held message MUST NOT trigger notifications to anyone while it is held; they MUST be processed normally when the message is approved and delivered.
- **FR-042**: The sender, the item's reviewers and its claimer MUST receive real-time updates when an item is created, edited, claimed, released, handed off, classified, or resolved/withdrawn, so labels and queues update without reloading. Users not authorized to see the item MUST NOT receive these updates.

**Rollout and analytics**

- **FR-043**: On Zulip Cloud, the feature MUST be controllable per organization during the design-partner phase; on self-hosted servers it MUST be available with no configuration needed. With the default policy `off`, nothing MUST change for any organization until a channel administrator turns review on.
- **FR-044**: Administrators of new organizations with open sign-up MUST be shown a dismissible suggestion to turn on review for new members in the organization's default general channel.
- **FR-045**: The system MUST record analytics for held messages per day, median time to resolution, approve/reject ratio, share resolved by classifier, and share resolved from email.
- **FR-046**: All new API capabilities MUST be documented and versioned according to Zulip's API documentation and changelog practices, and all user-facing behavior MUST be documented in the help center.

### Key Entities

- **Held message**: a channel message stopped by a review policy before delivery. Has an organization, channel, sender, sending client, topic, content (raw and rendered), attachments, original send time, a version that changes with each sender edit, a state (pending, approved, rejected, withdrawn, expired), the current claim (claimer, claim time), the latest classifier verdict and reason (or error), and on resolution the resolver (person, classifier, or system), resolution time, reason, and the delivered message if approved.
- **Held message history event**: an append-only record of what happened to a held message: created, edited, claimed, released, claim lapsed, handed off (from, to, note), classified, resolved, withdrawn, expired. Shown to reviewers in the item's History.
- **One-click action link**: a secret, recipient-specific credential tied to a held message, a recipient, an allowed set of actions and an expiry; invalidated when the item leaves the pending state or the recipient loses permission.
- **Channel review settings**: review policy, review group, skip-review group (possibly the channel's dedicated trusted-senders group), classifier setting (inherit / URL / off).
- **Organization review settings**: default classifier URL; existing new-member threshold (reused).
- **Trusted-senders group**: a user group created automatically on first Approve & trust in a channel, managed by the channel's administrators, whose membership reviewers of that channel may add to.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In design-partner organizations, the median time from a message being held to being approved is under 10 minutes during the organization's working hours.
- **SC-002**: Fewer than 1% of approved messages are later deleted by moderators.
- **SC-003**: In automated tests covering every surface where messages appear (feeds, fetches, search, unread counts, Inbox, Recent conversations, notifications, email digests, real-time updates, attachments), zero held, rejected or withdrawn messages are visible to users other than the sender and that item's authorized reviewers.
- **SC-004**: In design-partner organizations using review, spam that reaches channel subscribers drops by at least 90% compared with the 30 days before review was turned on.
- **SC-005**: A reviewer can approve a held message from an email on a phone in two taps (open link, confirm) without signing in.
- **SC-006**: At least 25% of resolutions in design-partner organizations happen via email or mobile within the first month, showing reviewers can act from anywhere.
- **SC-007**: In organizations with a classifier, humans need to look at fewer than half of held messages.
- **SC-008**: In channels where review replaces announcement-only posting restrictions, messages from new members do not decline compared with the quarter before, as opposed to the 68% drop seen with posting restrictions.
- **SC-009**: Senders see the status of their held message change (Waiting for review → In review → delivered/not approved) within 2 seconds of a reviewer's action, while online.
- **SC-010**: Organizations that do not turn review on observe no change in sending behavior or message delivery latency.

## Assumptions

### Decisions that deviate from the PRD

These resolve conflicts between detailed PRD requirements and PRD Goal 2 ("nobody but the sender and the channel's reviewers sees a held message before it is approved") or Zulip's existing security model. They should be confirmed with the PM and design partners at the 2027-01-26 check-in.

- **Mention notifications are deferred until approval (PRD FR-26 changed).** Push, email and desktop notifications include message content, so notifying mentioned users while a message is held would show held content to non-reviewers and let spam (including `@all`-style mentions) reach people's phones — exactly what Northfield asked to prevent. Time-sensitive pings will be delivered as soon as the message is approved; the classifier and the 10-minute target keep that short. Senders whose pings are urgent can be trusted.
- **One-click links are per recipient and per role, not a single shared key per message (PRD E-1, E-5 changed).** With one shared key, a sender could change `action=withdraw` to `action=approve` in their own email link and approve their own message; any forwarded reviewer email would also let anyone approve. Links are therefore recipient-specific, limited to the actions that recipient may take (senders: view and withdraw only), expire, and stop working if the recipient loses permission. Actions are attributed to the individual recipient "via email" rather than to the whole review group, preserving accountability in the audit log.
- **One-click actions require a confirmation click (PRD E-2 refined).** Email security scanners and link previews routinely fetch links, which would otherwise approve or reject messages nobody looked at. Approval stays at two taps with no sign-in.
- **Approval applies to the version the reviewer saw (PRD FR-18/FR-25 refined).** Because senders can edit while waiting and reviewer emails show "content as of the email", approving "the latest version" would let a sender replace an innocent message with spam after a reviewer looked at it. An approval of an outdated version is refused and the reviewer is shown the new version.
- **Hand-off recipients must be able to read the channel (PRD FR-16 narrowed).** Handing a held message from a private channel to someone who cannot read that channel would reveal its content to a non-member. Recipients may still be reviewers of other channels (Northfield's cross-channel routing works for public channels and for private channels the recipient belongs to).
- **Approve & trust bypasses group permissions only for the channel's dedicated trusted-senders group (PRD FR-4/FR-19 narrowed).** If reviewers could add members to any chosen skip-review group (e.g. *Core contributors*) without group permissions, they could grant whatever other permissions that group carries across the organization. Lakeshore's flow (no group configured; Zulip creates "<channel> trusted senders") works as described; for reused groups, Approve & trust is offered only to reviewers who may already add members to that group.
- **Classifier requests go through the server's controlled outgoing-request path (PRD §9.2 changed).** Sending requests directly to any URL a channel administrator enters, and showing them 2,000 characters of the response, would let any channel administrator (by default any channel creator) probe and read services on the Zulip server's internal network, including on Zulip Cloud. Zulip already routes organization-configured outbound requests (outgoing webhooks) through an outgoing proxy; self-hosted operators such as Halden can allow their classifier's internal address in that proxy's configuration, a documented one-time setting. This replaces the PRD's "no extra network configuration" promise for internal classifier addresses.
- **Senders cannot review their own held messages (added).** Under policy `everyone`, a member of the review group who is not in the skip-review group can be held; without this rule they could approve themselves.

### Other assumptions

- Personal names of design-partner contacts appear only in the PRD; the specification refers to organizations.
- "Reviewer" means a member of a channel's review group; organization administrators are not automatically reviewers of every channel, but can release claims and change any channel's review group, as today.
- Being a reviewer of a channel grants access to that channel's held messages even if the reviewer is not subscribed, since the review group is chosen by the channel's administrators; it does not grant access to the channel's ordinary messages.
- The sender can change the topic but not the channel of a held message; changing the channel would require re-evaluating review policy and permissions, and the sender can instead withdraw and re-send.
- The "new member" age check uses the organization's existing new-member threshold (waiting period), evaluated at send time.
- The claim lapse (30 minutes), expiry (14 days), retention of rejected content (30 days), per-user pending limit (20), bulk limit (50), classifier timeout (10 seconds) and retry (one after 30 seconds) values come from the PRD. Withdrawn content is deleted promptly since the PRD says it "is gone".
- One-click links expire after 14 days at the latest, matching held-message expiry.
- The sender's "waiting" email is sent at most once per held message.
- PRD open questions are resolved as follows: (1) on withdraw, the web app offers "Restore to compose box" with the withdrawn content; (2) reviewers are not shown counts of the sender's previously approved messages in this release (Verdant's concern; can be added later); (3) bulk actions may span channels, since each item is permission-checked individually; (4) the feature is named "Message review" and the view "Review queue", per the help center team's preference.
- The mobile (Flutter) review queue is a separate deliverable in the mobile app repository; this specification covers the server, API and web app, and the API is designed so the mobile app can implement the same flows.
- Direct messages, edits of already-delivered messages, a built-in spam model, and changes to *Report message* are out of scope.
- Database schema changes are required (new tables and channel/organization settings); per Zulip practice, migrations will be reviewed with maintainers before implementation.
