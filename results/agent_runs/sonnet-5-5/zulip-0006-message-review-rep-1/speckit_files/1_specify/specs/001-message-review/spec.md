# Feature Specification: Message Review

**Feature Branch**: `001-message-review`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Message Review: let new voices in without letting spam, mistakes and abuse in with them. Channel administrators can require that some messages to a channel are held and reviewed by a person (optionally after an automatic classifier) before anyone else sees them. Reviewers work from one queue across channels, claim and hand off items, approve, approve and trust, or reject, including one-click from email. Senders can see, edit and withdraw their held messages."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Hold new members' messages in a channel and let them wait visibly (Priority: P1)

A channel administrator turns on review for a channel and picks which senders are held (guests; guests and new members; or everyone not on the trusted list). When a held sender posts, their message does not reach the channel. The sender sees it in their own feed, labelled "Waiting for review", and nobody except the channel's reviewers can see it. The sender can edit it any number of times or withdraw it.

**Why this priority**: This is the core promise. Without holding and invisibility, nothing else has value.

**Independent Test**: Enable review on one channel with the "new members" policy, post as a new member and as an established member, and check who sees what.

**Acceptance Scenarios**:

1. **Given** review is off, **When** anyone posts, **Then** behaviour is unchanged and messages are delivered immediately.
2. **Given** a channel with policy "guests", **When** a guest posts, **Then** the post succeeds, the sender is told the message is held (not delivered), and the sender sees it with a "Waiting for review" label.
3. **Given** a held message, **When** any other user (including channel subscribers) loads the channel, searches, opens Recent conversations or Inbox, or checks unread counts, **Then** the held message appears nowhere and changes no count.
4. **Given** a held message, **When** the sender edits its content, topic or attachments, **Then** the latest version is what reviewers see, updated live, and the sender may edit again.
5. **Given** a held message, **When** the sender withdraws it, **Then** it is gone for everyone, never visible to anyone else, and its content is offered back to the sender in their compose box.
6. **Given** policy "new members" and a member whose account is younger than the organization's new-member threshold, **When** they post, **Then** it is held; **When** a member older than the threshold posts, **Then** it is delivered.
7. **Given** a sender who is an organization administrator or moderator, **When** they post, **Then** it is never held. A bot is held exactly when its owner would be.
8. **Given** a sender who is a member of the channel's skip-review group, **When** they post under any policy, **Then** it is never held.
9. **Given** a user already has the maximum allowed number of pending held messages, **When** they post another held message, **Then** they get a clear error and nothing is stored.

---

### User Story 2 - Reviewers work one shared queue: claim, hand off, approve, reject (Priority: P1)

Anyone who reviews at least one channel sees a **Review queue** entry with a live count. The queue lists held messages from all of their channels, oldest first, each with channel, topic, sender, send time, latest rendered content with attachments, classifier verdict/reason, and claim state. A reviewer claims an item so colleagues don't duplicate work, then approves or rejects it (with an optional reason for the sender), or hands it to a colleague better placed to judge. Approval delivers the message as an ordinary message from the original sender with the original send time. Reviewers can approve or reject up to 50 selected items at once.

**Why this priority**: Without the queue, held messages cannot be released, so the feature is unusable.

**Independent Test**: With two channels and two reviewers, hold messages in both, and walk through claim, hand-off, approve, reject, release and bulk actions.

**Acceptance Scenarios**:

1. **Given** a reviewer of channels A and B, **When** they open the queue, **Then** they see held items from A and B (oldest first) plus items handed to them, and nothing from other channels.
2. **Given** an unclaimed item, **When** reviewer R1 claims it, **Then** other reviewers see R1's name on it and cannot resolve it, and the sender's label changes to "In review".
3. **Given** a claim with no action for 30 minutes, **When** the time passes, **Then** the claim lapses, the item is unclaimed, and the sender's label returns to "Waiting for review". An organization administrator can release any claim at any time.
4. **Given** an unclaimed item, **When** a reviewer of its channel approves or rejects it directly, **Then** it is claimed and resolved in one step.
5. **Given** a claimed item, **When** the claimer approves it, **Then** it is delivered to the channel as an ordinary message with the sender as author, the latest content/topic/attachments, and the original send time, and it is thereafter subject to the organization's normal rules for reactions, edits, moves and deletion.
6. **Given** a claimed item, **When** the claimer rejects it with a reason, **Then** nobody else ever sees it and the sender is told "Your message to #channel was not approved" with the reason.
7. **Given** a claimed item, **When** the claimer hands it to another reviewer with a note, **Then** it appears in the recipient's queue as claimed by them, with the note, and the recipient can resolve it or hand it on.
8. **Given** the hand-off recipient is not a reviewer of any channel, or cannot access the item's channel, **When** the claimer attempts the hand-off, **Then** it is refused with an explanation (see Assumptions).
9. **Given** 50 or fewer selected items, **When** a reviewer bulk-approves or bulk-rejects, **Then** each is resolved as if individually; more than 50 is refused; items the reviewer is not permitted to resolve or that were already resolved are reported individually and do not block the rest.
10. **Given** a reviewer removed from a channel's review group, **When** that happens, **Then** they lose access to that channel's items, and any claims they hold there are released unless the item was handed to them (see Assumptions).
11. **Given** an item that cannot be delivered at approval time (sender deactivated or lost access, channel archived, or other send checks now fail), **When** a reviewer approves, **Then** the approval fails with a clear reason, nothing is delivered, and the item remains pending for the reviewer to reject.
12. **Given** an item unresolved for 14 days, **When** the deadline passes, **Then** it is rejected automatically with the reason "Expired" and the sender is told.

---

### User Story 3 - Approve from email on a phone, without signing in (Priority: P2)

Reviewers receive a digest email ("3 messages waiting in #cs201-section-4") listing each waiting message with Approve, Reject and Open buttons. They can act from a phone browser without signing in. The first reviewer to act resolves the item; later clicks see who/when it was resolved. After acting, the landing page lets the person switch to another action while that is still possible. The sender's "waiting for review" email offers View and Withdraw.

**Why this priority**: Design partners report that forcing sign-in on phones is the top reason for abandoned approvals. It is a major speed driver but depends on the queue.

**Independent Test**: Hold a message, open the reviewer email on a signed-out device, and click Approve; then click again from a second reviewer's copy.

**Acceptance Scenarios**:

1. **Given** unclaimed items in a reviewer's channels, **When** at most 10 minutes have passed since their last such email, **Then** they receive at most one digest email, listing each waiting item with its content as of the email.
2. **Given** a signed-out reviewer opens a reviewer-email link, **When** the page loads, **Then** they see the held message and the available actions without signing in, and no state changes merely from the page being fetched (so link scanners and previewers cannot approve or reject anything).
3. **Given** the reviewer confirms Approve on the landing page, **Then** the message is delivered and the page says where ("Approved — delivered to #help > install issues"), with a link to switch to Reject.
4. **Given** the item was already resolved by someone else, **When** another reviewer follows their link, **Then** the page says by whom/which team and when it was resolved, and changes nothing.
5. **Given** a sender's waiting email, **When** the sender follows its links, **Then** they can only view or withdraw their own message; those links can never approve, trust or reject it.
6. **Given** an item that is resolved, withdrawn or expired, **When** any previously issued link is followed, **Then** it no longer permits any action.
7. **Given** an action taken through an email link, **When** it is recorded, **Then** the history shows it was taken via email and identifies the specific reviewer the link was issued to (see Assumptions).
8. **Given** a sender offline for 15 minutes after their message is held, **Then** they receive exactly one "waiting for review" email for that message.

---

### User Story 4 - Approve & trust so good senders stop being reviewed (Priority: P2)

When a reviewer approves a sender they are confident about, they choose **Approve & trust** (from the queue or from email). The message is approved and the sender is added to the channel's trusted-senders group, so their future messages to that channel are no longer held. The reviewer does not need group-management permission or an administrator.

**Why this priority**: Keeps the review load from growing forever and is what makes classroom use viable, but the feature works without it.

**Independent Test**: As a non-administrator reviewer, approve & trust a sender, then confirm their next post is delivered immediately and that the sender appears in the group.

**Acceptance Scenarios**:

1. **Given** a channel with no skip-review group, **When** a reviewer first uses Approve & trust, **Then** a group named "<channel name> trusted senders", administered by the channel's administrators, is created, set as the channel's skip-review group, and the sender is added.
2. **Given** a trusted sender, **When** they next post to that channel, **Then** the message is delivered immediately; their posts to other channels are unaffected.
3. **Given** the channel's skip-review group is a role-based system group or an existing shared group not dedicated to the channel, **When** a reviewer views an item, **Then** Approve & trust is not offered and cannot be performed (see Assumptions: trusting must never grant a sender unrelated group privileges).
4. **Given** a sender is trusted, **Then** the membership change appears in the audit trail attributed to the reviewer who trusted them.

---

### User Story 5 - Automatic classifier first, humans second (Priority: P3)

An organization can configure a classifier service for the whole organization and override or turn it off per channel. Held messages (and each edited version) are submitted to it. A verdict of approve or reject is applied automatically and recorded as decided by the classifier; "review" leaves the item for humans with the classifier's reason shown. If the classifier fails or is slow (10 seconds), the item waits for a human and the failure is shown. A **Test** button lets a channel administrator check the integration and see exactly what the service returned.

**Why this priority**: High value for large self-hosted organizations but optional; the feature stands without it.

**Independent Test**: Point a channel at a stub classifier returning each verdict, an error and a timeout, and check outcomes.

**Acceptance Scenarios**:

1. **Given** a classifier returning approve/reject/review, **When** a message is held or edited, **Then** respectively it is delivered or rejected automatically with the history showing "classifier", or stays in the queue with the reason displayed.
2. **Given** a classifier error, malformed answer or no answer within 10 seconds, **Then** the item stays in the queue for humans with the error shown; connection errors and server errors are retried once after 30 seconds first.
3. **Given** an organization default classifier and a channel with no setting, **Then** the channel uses the default; a channel-specific URL overrides it; a channel can turn it off.
4. **Given** the Test button, **When** a channel administrator presses it, **Then** a sample message is sent and they see the HTTP status, elapsed time and first 2,000 characters of the response.
5. **Given** an edit arrives while an earlier classification is in flight, **Then** only the verdict for the latest version is applied.
6. **Given** a classifier address pointing at a private or internal network, **Then** it is permitted only where the server operator has explicitly allowed it, and never on shared hosted deployments (see Assumptions).

---

### User Story 6 - Channel administrators configure review (Priority: P1)

Channel administrators and organization administrators see a **Review** section in the channel's permission settings: policy (off / guests / new members / everyone), review group (default: the channel's administrators; may not be "nobody" while review is on), skip-review group, and classifier. Organization administrators additionally set the default classifier. Changes are audited.

**Why this priority**: Required to turn the feature on at all.

**Independent Test**: As a channel administrator change each setting; as a regular member confirm the section is unavailable; check audit entries.

**Acceptance Scenarios**:

1. **Given** a channel administrator, **When** they change review settings, **Then** the changes take effect immediately for subsequent messages and an audit entry records who changed what from/to what.
2. **Given** a user who is neither a channel nor organization administrator, **When** they attempt to change review settings, **Then** it is refused.
3. **Given** review policy is not off, **When** an administrator sets the review group to nobody, **Then** it is refused.
4. **Given** pending held messages and the policy is switched to off (or the sender becomes exempt), **Then** existing pending items remain reviewable and are not silently released.
5. **Given** no one is yet a reviewer anywhere, **Then** no Review queue entry or reviewer notification settings are shown; once a user becomes a reviewer they appear, and disappear when they stop being one.
6. **Given** a new organization with open sign-up, **Then** administrators are shown a suggestion banner "Turn on review for new members in #general?".

---

### User Story 7 - Mentions and notifications for held messages (Priority: P2)

Reviewers get a real-time badge on the queue, optional mobile push ("2 messages waiting in #help") and the email digest. Mentioned users, group mentions and alert-word subscribers are **not** notified about a held message until it is approved; at approval, they are notified as for any new message. A rejected or withdrawn message never notifies anyone.

**Why this priority**: Needed for correct privacy behaviour and reviewer awareness.

**Independent Test**: Hold a message mentioning a user and an alert word; verify no notification until approval, none ever if rejected.

**Acceptance Scenarios**:

1. **Given** a held message mentioning user U, **Then** U receives nothing and sees nothing; **When** it is approved, **Then** U is notified per their settings as for any message.
2. **Given** a rejected, withdrawn, or expired message, **Then** no mention, alert-word or other notification is sent.
3. **Given** unclaimed items, **Then** reviewer badge counts update in real time and push notifications carry only counts and channel names, not message content.

---

### Edge Cases

- A held message is edited while a reviewer is mid-action: the reviewer is shown the new version and must act on the latest; an approve issued against a stale version fails with an explanation rather than delivering unseen content.
- Two reviewers resolve the same item at once (queue, email or classifier): exactly one resolution wins; others see who resolved it.
- The sender edits or withdraws at the moment of approval: exactly one outcome wins, and an approved message can no longer be withdrawn or edited as a held message.
- Sender is deactivated, the channel is archived or deleted, or the sender is unsubscribed from a private channel while a message is pending: items cannot be delivered; reviewers can reject; they are otherwise expired at 14 days.
- The review group, claimer or hand-off recipient is deactivated: the claim is released.
- Attachments in held messages are accessible only to the sender and reviewers until approval, and are removed with rejected content after retention.
- Held content in a private channel is visible only to people who may access that channel's content.
- Rejected, withdrawn and expired content is retained for 30 days for audit and then permanently deleted.
- Senders who edit a held message to include content that would otherwise be refused by normal send rules get the normal refusal.
- Topics: held messages in a topic that does not exist yet do not create that topic for others until approval.
- Direct messages are never held, and edits to already-delivered messages are never reviewed.
- Pending items for a sender whose role changes (e.g., becomes a moderator) remain pending and reviewable.
- Large bursts (hundreds of held messages in a day in one channel) must remain navigable in the queue.

## Requirements *(mandatory)*

### Functional Requirements

**Channel settings**

- **FR-001**: Each channel MUST have review settings editable only by the channel's administrators and organization administrators: review policy, review group, skip-review group, classifier.
- **FR-002**: Review policy MUST be one of: off (default for new and existing channels), guests (hold guests), new members (hold guests and members whose accounts are younger than the organization's new-member threshold), everyone (hold everyone not in the skip-review group).
- **FR-003**: The review group MUST default to the channel's administrators and MUST NOT be set to nobody while policy is not off.
- **FR-004**: Members of the skip-review group MUST never be held in that channel regardless of policy. Any user group in the organization may be chosen.
- **FR-005**: The classifier setting MUST be optional, inherit the organization default unless overridden or explicitly turned off, and offer a Test action.
- **FR-006**: Organization administrators and moderators MUST never be held. Bots MUST be held under the same rules as their owner.
- **FR-007**: Changes to a channel's review settings and to the organization default classifier MUST be audited with actor and old/new values.

**Sending and waiting**

- **FR-008**: Review MUST be evaluated only after all existing send permission checks pass, so review never allows a post the sender could not otherwise make.
- **FR-009**: A held message MUST be reported to the sender as accepted-but-held, with an identifier, rather than as delivered.
- **FR-010**: A held message MUST be visible only to its sender (labelled "Waiting for review" or "In review") and to authorized reviewers; it MUST NOT affect unread counts, search, Recent conversations, Inbox, message fetches or any other user's view, and MUST NOT create a visible topic or message record for others.
- **FR-011**: While pending, the sender MUST be able to edit content, topic and attachments any number of times and to withdraw. Reviewers MUST always see the latest version, live.
- **FR-012**: The sender's label MUST switch to "In review" while claimed and back when the claim is released or lapses.
- **FR-013**: A sender offline for 15 minutes after a message is held MUST receive one email with View and Withdraw actions.
- **FR-014**: The number of pending held messages per user MUST be capped by an operator-configurable limit (default 20); beyond it, the user receives an error.

**Review queue**

- **FR-015**: The Review queue MUST list items from every channel the user reviews plus items handed to them, oldest first, with channel, topic, sender, sent time, latest rendered content with attachments, classifier verdict/reason, claim state, and (to reviewers) the item's history.
- **FR-016**: Any reviewer of an item's channel MUST be able to claim an unclaimed item; claims MUST show the claimer's name to other reviewers, lapse after 30 minutes without action, and be releasable by the claimer or any organization administrator.
- **FR-017**: A claimed item MUST be resolvable only by its claimer (or through the single-step flow for unclaimed items by a reviewer of the channel).
- **FR-018**: The claimer MUST be able to hand off an item with an optional note to another user who is a reviewer and who is permitted to access the item's channel; the item then becomes claimed by the recipient.
- **FR-019**: Reviewers MUST be able to approve or reject up to 50 selected items at once, with per-item outcome reporting, across channels.
- **FR-020**: Users who review any channel MUST get the Review queue entry with live count and reviewer notification settings; others MUST NOT.

**Resolution**

- **FR-021**: Approve MUST deliver the latest content, topic and attachments as an ordinary message by the original sender, timestamped with the original send time, after re-checking that delivery is still permitted; if not, approval MUST fail without delivering.
- **FR-022**: Approve & trust MUST approve and then add the sender to the channel's trusted-senders group, requiring only reviewer rights. The group MUST be created on first use if the channel has none, owned by the channel's administrators. It MUST NOT be offered when the channel's skip-review group is a system role group or a shared group that is not dedicated to the channel.
- **FR-023**: Reject MUST remove the item from anyone else's possible view, tell the sender with the optional reason, and retain the content for 30 days for audit before permanent deletion.
- **FR-024**: An item unresolved after 14 days MUST be auto-rejected with the reason "Expired".
- **FR-025**: Resolution MUST be atomic: concurrent resolution attempts from any path produce exactly one outcome; stale-version approvals MUST be refused.
- **FR-026**: Every resolution MUST be recorded with actor, action and path (queue, email, classifier, expiry), and each item MUST keep an append-only history of creation, edits, claims, releases, hand-offs (from, to, note), classifications and resolution.

**Classifier**

- **FR-027**: When a classifier applies, each held message MUST be submitted on being held and after each edit; approve and reject verdicts MUST apply automatically and be recorded as classifier decisions; review MUST leave the item for humans with the reason shown.
- **FR-028**: The classifier request MUST contain the item identifier, organization, channel, topic, Markdown content, sender identifier/role/account age, and attachment names and sizes, and MUST NOT contain credentials.
- **FR-029**: Classifier errors, malformed answers and 10-second timeouts MUST leave the item for humans with the error shown; connection errors and server errors MUST be retried once after 30 seconds.
- **FR-030**: Classifier requests MUST be subject to the server's outbound-request protections. Private/internal addresses MUST only be reachable where the server operator has explicitly allowed them. The Test action MUST apply the same restrictions, be limited to channel administrators, and MUST NOT reveal responses beyond the documented 2,000 characters.

**Email actions**

- **FR-031**: Reviewer digest emails MUST be sent at most every 10 minutes per reviewer while unclaimed items exist, listing channel, topic, sender and content as of the email with Approve, Reject and Open actions.
- **FR-032**: Email links MUST work without signing in, but any state-changing action MUST require an explicit confirmation step on the landing page, so merely fetching a link never changes state.
- **FR-033**: Email links MUST be unguessable, scoped to the holder's role (a sender's links can only view and withdraw; reviewer links can view, approve, approve & trust, reject), identify the recipient they were issued to, and stop working when the item is resolved, withdrawn or expired.
- **FR-034**: The landing page MUST show the item and the outcome, offer to switch action while still possible, and show "already resolved by …, at …" to later visitors.
- **FR-035**: Actions taken via email MUST be recorded as via email, attributed to the issued-to reviewer and the channel's review group.

**Notifications and audit**

- **FR-036**: Mentions, group mentions, alert words and any other recipient notifications for a held message MUST be withheld until approval and then sent as for any new message; they MUST never be sent for rejected, withdrawn or expired messages.
- **FR-037**: Reviewer push notifications MUST carry only counts and channel names.
- **FR-038**: The system MUST record per-day held counts, median time to resolution, approve/reject ratio, share resolved by classifier and share resolved from email.
- **FR-039**: Direct messages and edits of already-delivered messages MUST NOT be reviewed.
- **FR-040**: The feature MUST be gated by a rollout flag on hosted deployments; with review policy off everywhere, no behaviour changes for anyone.

### Key Entities

- **Held message**: a channel message stopped before delivery, with sender, channel, topic, content, attachments, original send time, state (pending, approved, rejected, withdrawn, expired), claim, classifier result, resolution details, and link to the delivered message once approved.
- **Held message event**: an append-only history entry (created, edited, claimed, released, handed off, classified, resolved, withdrawn).
- **Review settings (per channel)**: policy, review group, skip-review group, classifier address.
- **Organization default classifier**: address inherited by channels.
- **Skip-review / trusted-senders group**: users never held in a channel.
- **Email action link**: a per-recipient, role-scoped, expiring capability tied to one held message.
- **Reviewer**: any user in the review group of at least one channel, or recipient of a hand-off.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: No user other than the sender and authorized reviewers can see, search, be notified of, or fetch a held, rejected, withdrawn or expired message: zero leaks across all views and notification channels in verification.
- **SC-002**: In design-partner organizations, the median time from "held" to "approved" is under 10 minutes during working hours.
- **SC-003**: Fewer than 1% of approved messages are later deleted by moderators.
- **SC-004**: A reviewer can resolve an item from a signed-out phone browser in two taps after opening the email (open, then confirm).
- **SC-005**: A reviewer can claim and resolve an item in the queue in at most three interactions.
- **SC-006**: After one Approve & trust, 100% of that sender's subsequent posts to the channel are delivered immediately.
- **SC-007**: With classifier verdicts of approve/reject, no human involvement is needed for those items; failures never cause a message to be delivered or rejected without a decision.
- **SC-008**: 90% of senders whose message was held can correctly describe its status (waiting, in review, rejected with reason) in usability testing.
- **SC-009**: Median spam time-to-removal for opted-in organizations falls from hours to minutes, and no spam message reaches any subscriber's notifications.
- **SC-010**: Organizations that leave every channel at policy off observe no change in behaviour.

## Assumptions

Decisions made where the product requirements were ambiguous, risky or internally inconsistent (no stakeholders were available):

- **Mentions are deferred, not immediate (deviates from the PRD's mention requirement).** Notifying mentioned users at hold time would reveal held content to non-reviewers and deliver spam that is later rejected to people's phones, contradicting the core goal that nobody else sees a held message and the Northfield and Verdant requirements. Mentions notify on approval. Urgent pings should use channels without review.
- **Email links are role-scoped, per-recipient and confirm-on-action (deviates from the PRD's single shared key and one-click GET).** A single key shared with the sender would let senders approve or trust their own messages; links triggered by mail scanners or prefetch could approve or reject by merely being fetched; shared keys forwarded to others cannot be attributed. The experience stays sign-in free and takes one confirming tap. Phase-level attribution is to the individual reviewer plus the review group.
- **Hand-off recipient must have access to the item's channel.** The PRD allows hand-off to reviewers of other channels, but without this limit a hand-off from a private channel would expose content to someone who cannot otherwise read it. For public channels (the Northfield case) the restriction has no effect. A recipient's visibility is limited to that item while it is claimed by them.
- **Approve & trust only applies to a channel-dedicated trusted-senders group.** Adding a sender to a shared group (e.g., "TAs") or system role would grant unrelated privileges. In those cases the action is not offered; reviewers can still approve.
- **Classifier network access follows the server's outbound-request protections.** Internal-network classifiers (e.g., Halden's) are supported on self-hosted servers by an explicit operator allowance; hosted multi-tenant deployments do not allow internal addresses, to prevent the classifier and Test features being used to probe internal services.
- **Claims released when claimer loses reviewer status**, except hand-off recipients who keep a claim until it lapses or is resolved.
- **Policy changes do not release pending items**; they are resolved by reviewers or expire.
- **Approval re-validates the send** at approval time; if it fails the item stays pending for rejection.
- **Open questions from the PRD:** (1) on withdraw, the content is restored to the sender's compose box; (2) reviewers do not see a sender's previous-approval history in this release; (3) bulk actions may span channels, limited to 50 items; (4) the feature is named "Message review".
- Delivered messages use the original send time; this means they may appear earlier than messages sent meanwhile — accepted.
- Held messages are channel messages only; the timing targets, mobile app, help-center docs and rollout dates in the PRD are delivery concerns outside this specification except where stated.
- The existing "new member threshold", user groups, notification settings and email delivery are reused unchanged.
- Rejected content retention (30 days) and expiry (14 days) are fixed values for this release.
