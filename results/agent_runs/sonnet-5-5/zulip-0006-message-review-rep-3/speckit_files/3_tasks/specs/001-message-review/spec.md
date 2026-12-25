# Feature Specification: Message Review

**Feature Branch**: `001-message-review`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Message Review: let new voices in without letting spam, mistakes and abuse in with them. Channels can hold selected senders' messages for review by a person (optionally after an organization-run automatic classifier) before anyone else sees them." (Full PRD supplied with the `/speckit-specify` invocation; approved for build at the 2026-12-03 design review.)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Hold a new member's message until a reviewer approves it (Priority: P1)

A channel administrator turns on review for a channel (for example #help, for members under 7 days old). When a matching sender posts, the message is not delivered. The sender sees it in their own feed marked **Waiting for review**; a reviewer opens the **Review queue**, sees the latest version, and approves it. It then appears in the channel as an ordinary message with the original send time. If the reviewer rejects it (optionally with a reason), the sender is told and nobody else ever sees it.

**Why this priority**: This is the whole point of the feature: "we want this person to be able to post, we just want someone to look first." Nothing else has value without it.

**Independent Test**: Enable review with policy "new members" on a channel, send as a new member and as an established member, and confirm only the new member's message is held, is visible to only the sender and reviewers, and is delivered on approval or discarded on rejection.

**Acceptance Scenarios**:

1. **Given** a channel with review policy "new members" and a sender whose account is younger than the organization's new-member threshold, **When** the sender posts, **Then** the send succeeds, reports that the message was held (with a held-message identifier instead of a message identifier), and no other user sees the message in the channel, unread counts, search, recent conversations, inbox or message fetches.
2. **Given** a held message, **When** a reviewer approves it, **Then** it is delivered to the channel as an ordinary message from the sender, with the original send time, its latest content, topic and attachments, and the sender's "Waiting for review" label disappears.
3. **Given** a held message, **When** a reviewer rejects it with a reason, **Then** the sender sees "Your message to #channel was not approved" with the reason, and no one else ever sees the message.
4. **Given** a channel with policy "guests", **When** an established member and a guest post, **Then** only the guest's message is held.
5. **Given** a channel with policy "everyone", **When** a member of the skip-review group, an administrator, a moderator and an ordinary member post, **Then** only the ordinary member's message is held.
6. **Given** a channel with review policy "off", **When** anyone posts, **Then** behavior is exactly as before this feature.

---

### User Story 2 - Sender edits or withdraws while waiting (Priority: P1)

While a message is pending, its sender can fix typos, change the topic, add or remove attachments (any number of times), or withdraw it entirely. Reviewers always see the latest version, live. When a reviewer claims the message the sender's label changes to **In review**, reverting if the claim is released.

**Why this priority**: 31% of held messages were edited before review in the pilot; without this senders must start over and reviewers may approve stale text.

**Independent Test**: Hold a message, edit it twice, and confirm the queue shows the latest content without refresh; withdraw another and confirm it vanishes for everyone and cannot be approved.

**Acceptance Scenarios**:

1. **Given** a pending message, **When** the sender edits content, topic or attachments, **Then** the queue item updates live for reviewers who have it open.
2. **Given** a pending message, **When** the sender withdraws it, **Then** it is removed from the queue and nobody else ever sees it.
3. **Given** an unclaimed pending message, **When** a reviewer claims it, **Then** the sender's label reads "In review"; **When** the claim is released or lapses, **Then** it reads "Waiting for review" again.
4. **Given** a reviewer is about to approve a message, **When** the sender edits it after the reviewer loaded it but before the approval is processed, **Then** the approval is not applied to the unseen version; the reviewer is shown the updated version and must confirm again.
5. **Given** a message that is already approved, rejected, withdrawn or expired, **When** the sender tries to edit or withdraw it, **Then** the action is refused with a clear explanation.

---

### User Story 3 - Reviewers work one shared queue with claim, hand-off and bulk actions (Priority: P1)

Anyone who is in the review group of at least one channel gets a **Review queue** entry with a live count. The queue lists held messages from all their channels, oldest first, plus items handed to them. A reviewer claims an item so colleagues don't duplicate work, approves, approves & trusts, or rejects it, or hands it to another reviewer who knows the topic better (with an optional note), even if that colleague does not normally review that channel. Up to 50 items can be approved or rejected in bulk.

**Why this priority**: Northfield's volunteer moderators in six time zones need a single queue and cross-channel hand-off; the 10-minute median target depends on it.

**Independent Test**: With two reviewers on overlapping channels, verify claim exclusivity, claim lapse after 30 minutes, hand-off visibility, and bulk resolution.

**Acceptance Scenarios**:

1. **Given** an unclaimed item, **When** reviewer A claims it, **Then** reviewer B sees it as claimed by A and cannot resolve it; **When** 30 minutes pass without action, **Then** the claim lapses and it is unclaimed again.
2. **Given** an unclaimed item in a channel the reviewer reviews, **When** they approve or reject directly, **Then** the claim and resolution happen in one step.
3. **Given** a claimed item, **When** the claimer hands it to another reviewer with a note, **Then** it appears in the recipient's queue as claimed by them, with the note, and the recipient can resolve or hand it on.
4. **Given** an organization administrator, **When** they release another person's claim, **Then** the item becomes unclaimed.
5. **Given** a reviewer selects 50 items, **When** they bulk approve or reject, **Then** each item is resolved independently and the reviewer is told which succeeded or failed (for example, an item already resolved by someone else).
6. **Given** a reviewer who is also the sender of a held message, **When** they view the queue, **Then** they cannot claim or resolve their own message.

---

### User Story 4 - Approve & trust so good senders stop being reviewed (Priority: P2)

When a reviewer approves a message they can choose **Approve & trust**: the sender joins the channel's skip-review group and is no longer held in that channel. The reviewer does not need group-management permission.

**Why this priority**: Without it, review burden never shrinks and administrators become a bottleneck ("how the feature dies").

**Independent Test**: Approve & trust a sender; confirm their next message to the channel is delivered immediately, and that the reviewer gained no other group-management ability.

**Acceptance Scenarios**:

1. **Given** a channel with no skip-review group, **When** a reviewer chooses Approve & trust, **Then** a group named "<channel name> trusted senders", administered by the channel's administrators, is created, the sender is added, and the message is delivered.
2. **Given** the skip-review group is a role-based system group (e.g. Moderators) or an existing shared group chosen by an administrator, **When** a reviewer views the item, **Then** Approve & trust is not offered (see Assumptions).
3. **Given** a trusted sender, **When** they post in that channel, **Then** the message is delivered without review; in other channels their review status is unchanged.

---

### User Story 5 - Act from email on a phone without signing in (Priority: P2)

Reviewers receive an email listing waiting messages ("3 messages waiting in #cs201-section-4") with Approve, Reject and Open buttons. Tapping a button opens a landing page that works without signing in, shows the message and the outcome, and offers a way to switch actions ("Changed your mind? Reject instead"). Senders receive one email if they have been offline for 15 minutes after being held, with View and Withdraw buttons.

**Why this priority**: Requiring sign-in on phones was the top reason for abandoned approvals in the pilot.

**Independent Test**: Hold a message, follow each email link in a signed-out browser, and verify outcomes, first-click-wins behavior and key expiry.

**Acceptance Scenarios**:

1. **Given** a reviewer email and a signed-out browser, **When** the reviewer follows Approve and confirms, **Then** the message is delivered and the page reads "Approved — delivered to #help > install issues".
2. **Given** two reviewers received the same email, **When** the second uses a button after the first has resolved it, **Then** they see "Already approved by the review team at 10:42" and nothing changes.
3. **Given** a resolved, withdrawn or expired item, **When** anyone follows an old link, **Then** the page shows only the final status (never the message content) and no action is possible.
4. **Given** the sender's waiting email, **When** the sender follows its links, **Then** they can only view status or withdraw; they cannot approve, approve & trust or reject their own message.
5. **Given** an action taken from email, **When** it is recorded, **Then** the history shows the channel's review team as actor, "via email".
6. **Given** an email link opened by a mail scanner or link previewer (a plain visit), **When** it loads, **Then** nothing is approved, rejected or withdrawn until a person explicitly confirms on the page.

---

### User Story 6 - Automatic classifier decides the clear cases (Priority: P3)

An organization or channel is configured with a classifier service. Each held message (and each edited version) is sent to it; "approve" and "reject" verdicts are applied automatically and recorded as resolved by the classifier; "review" leaves the item for a human with the classifier's reason shown. If the classifier errors or takes longer than 10 seconds, the item stays for a human and the error is shown. A **Test** button lets a channel administrator check connectivity with a sample message.

**Why this priority**: High value for large organizations (Halden) but humans-only review already delivers the core value.

**Independent Test**: Point a channel at a stub classifier returning each verdict, an error, and a timeout; verify each outcome, retry behavior and Test output.

**Acceptance Scenarios**:

1. **Given** a channel with a classifier that returns "approve", **When** a message is held, **Then** it is delivered automatically and recorded as resolved by the classifier.
2. **Given** verdict "reject", **Then** it is rejected automatically and the sender is told.
3. **Given** verdict "review", **Then** it stays in the queue with the classifier's reason.
4. **Given** connection failure or a server error, **When** the classifier is called, **Then** one retry occurs after 30 seconds; if it still fails, or no answer arrives in 10 seconds, the item stays in the queue with the error shown.
5. **Given** the sender edits a pending message, **Then** the new version is classified again, and an earlier verdict for the old version is not applied to the new one.
6. **Given** an administrator presses Test, **Then** they see the HTTP status, time taken and the first 2,000 characters of the response.
7. **Given** a channel that inherits the organization's default classifier, **When** its administrators set another URL or turn the classifier off, **Then** the channel's own choice is used.

---

### User Story 7 - Configure review for a channel and the organization (Priority: P1)

Channel administrators (and organization administrators) open a **Review** section in the channel's Permissions settings and choose policy (off / guests / new members / everyone), review group (default: the channel's administrators; "nobody" not allowed while review is on), skip-review group, and classifier. Organization administrators set the default classifier. Changes are recorded in the audit log.

**Why this priority**: Required to turn the feature on at all.

**Independent Test**: Change each setting as a channel administrator, an organization administrator and an ordinary member; verify permissions, validation and audit entries.

**Acceptance Scenarios**:

1. **Given** a channel administrator, **When** they set policy to "new members", **Then** subsequent messages follow the rule; existing already-delivered messages are unaffected.
2. **Given** review is on, **When** someone tries to set the review group to nobody, **Then** it is rejected with an explanation.
3. **Given** a user who is neither a channel nor organization administrator, **When** they attempt to change review settings, **Then** it is refused.
4. **Given** review is turned off or the policy narrowed while items are pending, **Then** pending items remain in the queue and are resolved normally (see Edge Cases).

---

### User Story 8 - Sender learns outcomes and mentions behave safely (Priority: P2)

Senders are told about rejection (with reason), expiry ("Expired" after 14 days unresolved) and automatic classifier results. Users mentioned in a held message are notified only when and if the message is approved, so held content never leaks and spam never reaches phones.

**Why this priority**: Upholds the core privacy guarantee for health and education partners.

**Independent Test**: Hold a message that mentions a user, an alert word and a group; verify nobody is notified before approval, all are notified on approval, and none on rejection.

**Acceptance Scenarios**:

1. **Given** a held message mentioning "@on-call", **When** it is pending or rejected, **Then** no mentioned user receives any notification or can see any part of the content.
2. **Given** the same message is approved, **Then** mentions, group mentions and alert words notify as for any ordinary message sent at approval time, and the notification opens the conversation.
3. **Given** a pending message for 14 days, **Then** it is rejected automatically with reason "Expired" and the sender is told.

---

### Edge Cases

- **Sender cannot post at approval time** (deactivated, unsubscribed from a private channel, lost send permission, channel archived or deleted): approval re-checks the normal send rules; if they fail the item cannot be approved and is rejected/closed with an explanatory reason; reviewers are told why.
- **Review settings change while items are pending**: turning review off or changing who is skipped does not auto-release or auto-reject pending items; they stay reviewable. Changing the review group changes who can review immediately; claims held by people no longer able to review remain until they lapse (or are handed on/released by an organization administrator).
- **Reviewer loses reviewer status while holding a claim** (other than by hand-off): the claim stays until it lapses; an organization administrator can release it.
- **Hand-off recipient**: must be a reviewer of at least one channel; for private channels the recipient must also be allowed to see that channel's held content (see Assumptions). Handing to oneself, a non-reviewer, or a deactivated user is refused.
- **Two resolvers at once** (queue, email, classifier, expiry, withdrawal): exactly one outcome wins; others get a clear "already resolved" result and nothing is delivered twice.
- **Sender exceeds the pending limit** (default 20 per user): sending is refused with an error explaining the limit; withdrawing or resolution frees capacity.
- **Bots**: held under the same rules as their owner; a bot with no owner is treated as an ordinary member for review purposes. Bot-held messages appear in the owner's/bot's own view as the bot's pending messages.
- **Administrators and moderators** are never held, even under "everyone".
- **Direct messages** and edits to already-delivered messages are never reviewed.
- **Attachments**: uploaded files attached to a pending message are visible only to the sender and reviewers until approval; for rejected, withdrawn and expired items they are not exposed to anyone else.
- **Classifier unavailable for a long time**: messages simply fall through to human review; no message is auto-approved on failure.
- **Classifier replies with something unparseable or an unknown verdict**: treated as an error (human review) and shown in the Test output.
- **Sender deleted/deactivated while pending**: pending items are closed and never delivered.
- **Rejected/withdrawn/expired content retention**: content kept 30 days for audit then deleted; history entries remain without content.
- **Email limits**: a reviewer receives at most one digest every 10 minutes and only while unclaimed items exist; the sender receives at most one "waiting" email per held message.
- **Rapid edits and clock skew**: last write wins; each delivered version is the one the approver saw (see story 2, scenario 4).

## Requirements *(mandatory)*

### Functional Requirements

**Channel review settings**

- **FR-001**: Each channel MUST have a Review section in its Permissions settings, editable only by the channel's administrators and organization administrators.
- **FR-002**: Review policy MUST be one of: off (default for new and existing channels); guests (hold guests' messages); new members (hold guests and members whose account is younger than the organization's existing new-member threshold); everyone (hold every message from users not in the skip-review group).
- **FR-003**: Each channel MUST have a review group chosen with the same picker and semantics as other channel group permissions; the default is the channel's administrators; "nobody" MUST be rejected while policy is not off.
- **FR-004**: Each channel MUST have an optional skip-review group; its members are never held in that channel regardless of policy. Any user group in the organization may be chosen.
- **FR-005**: If no skip-review group is chosen, the first Approve & trust in the channel MUST create a group named "<channel name> trusted senders", administered by the channel's administrators, and use it as the skip-review group.
- **FR-006**: Approve & trust MUST be offered only when the channel's skip-review group is the channel's own automatically created group (or none yet). It MUST be hidden when the group is a role-based system group or any group not dedicated to this channel.
- **FR-007**: Each channel MAY have a classifier (see FR-030–FR-034); channels inherit the organization's default classifier unless administrators set a different one or explicitly turn it off.
- **FR-008**: Administrators and moderators MUST never be held. Bots MUST be held under the same rules as their owner.

**Sending and waiting**

- **FR-009**: Review MUST be evaluated only after the existing send permission checks, so review never allows something the sender could not otherwise post.
- **FR-010**: When a message is held, the send operation MUST succeed and report that it was held and give a held-message identifier instead of a message identifier. A held message MUST NOT exist as a normal message until approved.
- **FR-011**: The sender MUST see their held message in their feed at its position, labelled "Waiting for review", visible only to them.
- **FR-012**: While pending, the sender MUST be able to edit content, topic and attachments any number of times, and withdraw. Reviewers MUST always see the latest version, updated live.
- **FR-013**: When a reviewer claims an item the sender's label MUST become "In review", reverting when the claim is released or lapses.
- **FR-014**: If the sender is offline 15 minutes after being held, the system MUST send them one email, "Your message to #<channel> is waiting for review", with View and Withdraw actions.
- **FR-015**: A user with more pending held messages than a server-configured limit (default 20) MUST get an error on sending.
- **FR-016**: On withdraw, the sender MUST be offered to restore the message text into their compose box.

**Review queue**

- **FR-017**: The Review queue MUST list, oldest first, held messages from every channel the user reviews plus items handed to them. Each item MUST show channel, topic, sender, sent time, latest rendered content with attachments, classifier verdict and reason (if any), claim state, how many of this sender's earlier messages were approved, and a history of what happened to it.
- **FR-018**: Anyone who reviews at least one channel MUST see a Review queue entry with a live count of items awaiting them, and access to reviewer notification settings.
- **FR-019**: Any reviewer of the channel MAY claim an unclaimed item; others see the claimer's name; only the claimer resolves it. A claim MUST lapse after 30 minutes without action. Organization administrators MUST be able to release any claim; a claimer MUST be able to release their own.
- **FR-020**: A reviewer MUST NOT be able to claim or resolve their own held message.
- **FR-021**: The claimer MUST be able to resolve with Approve, Approve & trust, or Reject (optional reason shown to the sender). A reviewer of the item's channel MUST be able to resolve an unclaimed item directly, which claims and resolves in one step.
- **FR-022**: The claimer MUST be able to hand an item to another reviewer with an optional note. The item then appears in the recipient's queue as claimed by them, even if they do not normally review that channel; the recipient may resolve or hand it on. Whoever holds the claim can view and resolve the item.
- **FR-023**: Reviewers MUST be able to approve or reject up to 50 selected items at once, across channels; each item succeeds or fails independently with per-item feedback.

**Resolution**

- **FR-024**: Approve MUST deliver the message as it stands (latest content, topic, attachments) through the normal delivery path, with the sender as author and the original send time as its timestamp. Afterwards it is an ordinary message under the organization's normal rules.
- **FR-025**: Approve & trust MUST approve, then add the sender to the channel's skip-review group, in one step, without requiring the reviewer to have group-management permission and without granting them any other group ability.
- **FR-026**: Reject MUST remove the held message, notify the sender ("Your message to #<channel> was not approved" plus reason if given), and keep the content 30 days for audit, then delete it.
- **FR-027**: A held message unresolved for 14 days MUST be rejected automatically with reason "Expired".
- **FR-028**: A resolution MUST apply only to the version the resolver saw; if the sender edited in between, the resolver is shown the new version and must act again.
- **FR-029**: At approval, the system MUST re-check that the sender is still permitted to post to the channel; if not, the item MUST NOT be delivered and the resolver is told why.

**Classifier**

- **FR-030**: When a channel has a classifier, each held message MUST be sent to it when held and again after each sender edit. Verdict "approve" or "reject" is applied automatically and recorded as resolved by the classifier; "review" leaves the item in the queue with the reason displayed.
- **FR-031**: The request to the classifier MUST include the held-message identifier, organization, channel (id, name), topic, Markdown content, sender (id, role, account age in days) and attachment names and sizes, and MUST expect a verdict plus optional reason.
- **FR-032**: If the classifier errors or does not answer within 10 seconds the item MUST stay in the queue for humans with the error shown; one retry after 30 seconds on connection failure or server error. A failure MUST never auto-approve or auto-reject.
- **FR-033**: A Test action available to channel administrators MUST send a sample message to a proposed URL synchronously and show the HTTP status, time taken and first 2,000 characters of the response.
- **FR-034**: Classifier requests, including Test, MUST be subject to the server's standard protection for outbound requests to administrator-supplied addresses. Addresses on private or internal networks MUST be reachable only when the server operator has explicitly allowed them; otherwise they are refused with an explanatory message. The Test output MUST NOT be usable by a channel administrator to read arbitrary internal services (see Assumptions).
- **FR-035**: Only the specific classifier-relevant data in FR-031 may be sent; classifier results never override a human who has already resolved the item.

**Notifications**

- **FR-036**: Reviewers MUST get a live count and, per their notification settings, a mobile push ("2 messages waiting in #help", containing only counts and channel names) and an email at most every 10 minutes while unclaimed items exist in their channels.
- **FR-037**: Reviewer emails MUST list each waiting message (channel, topic, sender, content as of sending) with Approve, Reject and Open actions.
- **FR-038**: Mentions, group mentions and alert words in a held message MUST NOT notify anyone and MUST NOT reveal content before approval. They MUST be evaluated and notify at the moment of approval, as for an ordinary message; a rejected, withdrawn or expired message notifies no one.
- **FR-039**: Held messages MUST be excluded from unread counts, search, recent conversations, inbox and message fetches for everyone except the sender (and reviewers through the queue).

**One-click email actions**

- **FR-040**: Each held message MUST have an unguessable action key created when held and stored with it. Reviewer and sender emails MUST link to a landing page identified by that key and an action (view, approve, approve & trust, reject, withdraw).
- **FR-041**: The landing page MUST work without signing in, show the message and outcome, and let the person switch to a different action.
- **FR-042**: Opening a link MUST NOT by itself change the message's state; a state-changing action MUST require an explicit confirmation on the page, so link scanners and previewers cannot resolve items.
- **FR-043**: Links in the sender's email MUST allow only viewing status and withdrawing; reviewer-only actions MUST NOT be possible with them even though both relate to the same message.
- **FR-044**: The first person to confirm an action resolves the item; later visitors see "Already <outcome> by the review team at <time>". An email action MUST NOT override another reviewer's active claim; the page shows who holds it.
- **FR-045**: The key MUST be valid only while the item is pending; after resolution, withdrawal or expiry the page shows only final status, never content. Keys MUST NOT appear in logs shown to other users.
- **FR-046**: Actions taken via a link MUST be recorded with the channel's review team as actor and "via email" as the channel.
- **FR-047**: Approve & trust via email MUST obey FR-006.

**Audit, history, analytics, rollout**

- **FR-048**: Each item MUST keep an append-only history: created, edited, claimed, released, handed off (from, to, note), classified, resolved, withdrawn, expired; visible to reviewers.
- **FR-049**: Changes to a channel's review settings MUST be audit-logged with who changed it and old and new values; each resolution MUST be audit-logged with item, action, actor and route (queue, email, classifier, expiry). Group membership changes caused by Approve & trust MUST appear in the existing group audit trail.
- **FR-050**: The system MUST report held messages per day, median time to resolution, approve/reject ratio, share resolved by classifier, and share resolved from email.
- **FR-051**: The feature MUST be controllable by a rollout switch and be inert (no behavior change) while every channel's policy is off.
- **FR-052**: New organizations with open sign-up MUST show administrators a dismissible suggestion to turn on review for new members in the general channel.
- **FR-053**: Programmatic access MUST be available for everything a user can do in the web interface, including the sender and reviewer operations above, settings changes, organization default classifier, initial-state and live-update delivery of held messages, and documentation of the new interfaces and a changelog entry, so mobile clients can build the queue.

### Key Entities

- **Held message**: a pending channel message awaiting review. Attributes: organization, channel, sender, sending client, topic, content (and rendered form), attachments, original send time, state (pending, approved, rejected, withdrawn, expired), current claim (claimer, time), latest classifier verdict/reason/error, action key, resolution (who or what, when, reason, delivered message).
- **Held message event**: one append-only history entry for a held message.
- **Review settings (per channel)**: policy, review group, skip-review group, classifier setting (inherit / custom / off).
- **Organization defaults**: new-member threshold (existing) and default classifier.
- **Reviewer**: derived role — member of the review group of at least one channel, or current claimer of an item.
- **Skip-review group**: user group whose members are never held in the channel; may be channel-specific ("trusted senders") or an existing group.
- **Classifier**: organization-run service returning approve / reject / review.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In design-partner organizations, the median time from "held" to "approved" is under 10 minutes during their working hours.
- **SC-002**: Zero held messages (pending, rejected, withdrawn or expired) are visible, notified or searchable by anyone other than the sender and authorized reviewers, verified by tests across every viewing surface.
- **SC-003**: Fewer than 1% of approved messages are later deleted by moderators.
- **SC-004**: A reviewer can approve a waiting message from a phone email in at most two taps and without signing in.
- **SC-005**: A reviewer can claim and resolve an item in under 30 seconds from opening the queue.
- **SC-006**: In a trial with a classifier, humans see only the messages the classifier marked "review" or could not judge.
- **SC-007**: After a TA or moderator trusts a sender, 100% of that sender's later messages in that channel are delivered without review, with no administrator involvement.
- **SC-008**: Organizations with review off see no behavior change (no regressions in existing message-sending checks).
- **SC-009**: Support requests asking for approval-before-posting or a moderation queue decline measurably in the two quarters after general availability.
- **SC-010**: Senders see label changes (waiting / in review) and reviewers see edits within 5 seconds while connected.

## Assumptions

Decisions made without stakeholder input (none could be asked). Items marked **Deviation** intentionally differ from the PRD text for safety or consistency.

- **Scope**: This repository covers the server and web app; the mobile (Flutter) queue is built separately against the same programmatic interfaces. Direct messages, edits by non-held users, a built-in classifier and replacing "Report message" are out of scope, as in the PRD.
- **Deviation – mentions (PRD FR-26)**: The PRD notifies mentioned users immediately. That contradicts goal 2 (nobody but sender and reviewers sees held content), would push spam to phones (Northfield), and would reveal rejected content (Verdant). Notifications are therefore deferred to approval. Time-sensitive pings are delivered if and when approved; organizations needing instant pings should exempt such senders via the skip-review group.
- **Deviation – email action key (PRD §7)**: A single shared key for sender and reviewers would let a sender approve their own message, and a plain link visit (mail scanners, previews) could resolve items. The spec keeps one key and landing URL per held message but limits what sender-email links can do, requires explicit confirmation for state changes, shows no content once resolved, and respects active claims.
- **Deviation – classifier network access (PRD §9.2)**: Calling arbitrary administrator-supplied addresses directly, including internal ones, plus echoing response text in Test, would let a channel administrator probe internal services. Internal-network classifiers (as Halden's) remain supported but only when the server operator explicitly allows those addresses; the default is the server's standard outbound protection. Organizations on Zulip Cloud can only use publicly reachable classifiers.
- **Deviation – Approve & trust with shared groups (PRD FR-4)**: Adding students to a shared group such as "TAs" would grant them that group's other permissions. Approve & trust is available only with the channel's own trusted-senders group.
- **Hand-off to private channels**: A recipient must be a reviewer somewhere; for private channels they must also be allowed to see that channel's held content, so hand-off cannot leak private channel content.
- **Email actions and claims**: An unexpired claim by another reviewer blocks email-based resolution by others.
- **Version check**: Approvals are tied to the version the reviewer viewed (FR-028).
- **Open questions resolved**: (1) offer "Restore to compose box" on withdraw (FR-016); (2) show reviewers the count of the sender's previously approved messages (FR-017); (3) bulk actions may span channels, capped at 50; (4) the feature is called "Message review", with the queue entry "Review queue".
- **Defaults retained from the PRD**: claim lapse 30 minutes, expiry 14 days, rejected content retained 30 days, sender email after 15 minutes offline, reviewer email at most every 10 minutes, classifier timeout 10 seconds with one retry after 30 seconds, bulk cap 50, pending cap 20 per user.
- **Withdrawn and expired content** follow the same 30-day retention as rejected content.
- **Reviewer eligibility**: administrators of a channel are reviewers by default; organization administrators can act as channel administrators everywhere.
- **Dependencies**: existing user groups and group permission pickers, the organization's new-member threshold, existing email, push and real-time update systems, and the existing audit log and analytics.
- **Rollout**: gated by a rollout switch for design partners (from 2027-02-01), on by default at beta (2027-03-08), GA 2027-05-17; nothing changes until an administrator enables a policy.
