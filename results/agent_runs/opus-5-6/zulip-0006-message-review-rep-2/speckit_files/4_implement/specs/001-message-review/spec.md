# Feature Specification: Message Review

**Feature Branch**: `001-message-review`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Message Review: let new voices in without letting spam, mistakes and abuse in with them." (Approved for build, design review 2026-12-03. References such as "PRD FR-9" or "PRD E-1" below point to that document.)

## Overview

Organizations that open their doors to people they don't know well can today only stop those people from posting, or clean up afterwards. Message Review adds the missing option: a channel can hold messages from guests, new members or everyone until a reviewer approves them. Until then, only the sender and the people entitled to review the message can see it.

**Where this specification differs from the PRD.** Parts of the PRD conflict with its own goals or with protections Zulip already has. Each conflict was resolved here in favor of PRD Goals 1 and 2 (reviewed before anyone sees it; nobody else sees a held message). Every such decision is listed under [Decisions that depart from the PRD](#decisions-that-depart-from-the-prd) and should be confirmed by the product manager before planning is finalized.

### Terms

- **Held message**: a channel message that a review policy stopped before delivery.
- **Review policy**: the channel's rule for which messages are held.
- **Review group**: the people chosen to review a channel's held messages.
- **Channel reviewer**: a member of the channel's review group who is not a guest and who is allowed to read the channel's messages.
- **Skip-review group**: an optional, existing user group whose members are never held in the channel.
- **Trusted senders**: a list kept for one channel, filled by *Approve & trust*, whose members are never held in that channel.
- **Claim**: a reviewer marking a held message as theirs to decide.
- **Classifier**: a service run by the organization that returns a verdict on a held message.
- **Version**: the state of a held message's content, topic and attachments after sending or after a particular edit.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Hold messages until a reviewer decides (Priority: P1)

A community lead turns on review for #help with the policy "new members". A new sign-up's question is held; only that person and #help's reviewers can see it. A reviewer opens the Review queue and approves it, and it is delivered as an ordinary message. A spam message is rejected and nobody else ever sees it.

**Why this priority**: This is the core value. Without the hold, the queue and a decision, no other part is useful.

**Independent Test**: Turn on review in one channel, send as a new member, approve one message and reject another, and check what a third user can see at every step.

**Acceptance Scenarios**:

1. **Given** a channel with the policy "new members" and a 7-day threshold, **When** a member who joined yesterday sends a message, **Then** it is held, the sender is told so, and no other subscriber sees or is notified of it.
2. **Given** that held message, **When** a channel reviewer approves it, **Then** it is delivered once, from the original sender, and mentioned users are notified for the first time.
3. **Given** a held message, **When** a reviewer rejects it with a reason, **Then** the sender sees "Your message to #help was not approved" with the reason, and nobody else can ever see the message.
4. **Given** the same channel, **When** an established member, a moderator or an administrator sends a message, **Then** it is delivered immediately.
5. **Given** a private channel, **When** a member of its review group who is not allowed to read the channel opens the Review queue, **Then** that channel's held messages do not appear.
6. **Given** a reviewer whose own message is held, **When** they try to approve it, **Then** they are refused and another reviewer must decide.
7. **Given** the sender is deactivated or loses permission to post while the message is held, **When** a reviewer approves it, **Then** it is not delivered and the reviewer is told why.

---

### User Story 2 - Sender follows, edits or withdraws a waiting message (Priority: P1)

A sender sees their message in the feed marked **Waiting for review**, fixes a typo, sees the label change to **In review** when somebody picks it up, or withdraws it.

**Why this priority**: Without feedback, senders think their message was lost and post again. In the Northfield pilot, 31% of held messages were edited before review.

**Independent Test**: As a held sender, send, edit and withdraw messages and check the label, the queue contents and what others see.

**Acceptance Scenarios**:

1. **Given** a held message, **When** the sender views the conversation, **Then** it appears with **Waiting for review**, and no other user sees it there.
2. **Given** a reviewer is looking at a held message, **When** the sender edits it, **Then** the queue shows the new version live.
3. **Given** a reviewer was shown version 1 and the sender has since saved version 2, **When** the reviewer's approval of version 1 arrives, **Then** nothing is delivered and the reviewer is shown version 2 to decide on.
4. **Given** a held message, **When** the sender withdraws it, **Then** it disappears from the queue, its content is deleted, and the sender is offered **Restore to compose box**.
5. **Given** a reviewer claims the message, **When** the sender looks at it, **Then** the label reads **In review** without naming the reviewer, and returns to **Waiting for review** if the claim ends undecided.
6. **Given** a message has just been approved, **When** the sender's edit or withdrawal arrives a moment later, **Then** it is refused with an explanation.

---

### User Story 3 - Reviewers share one queue (Priority: P2)

A volunteer moderator works a single queue across all their channels, claims items so nobody duplicates the work, and hands a licensing question to a colleague who knows the topic.

**Why this priority**: Teams in several time zones need coordination to stay under ten minutes, but one reviewer can already work with Story 1 alone.

**Independent Test**: With two reviewers on overlapping channels, claim, release, hand off and bulk-resolve items and check each person's queue.

**Acceptance Scenarios**:

1. **Given** a user who reviews three channels, **When** they open the queue, **Then** they see held messages from all three, oldest first.
2. **Given** a claimed item, **When** another channel reviewer looks at it, **Then** they see who claimed it and cannot resolve it.
3. **Given** a claim with no action for 30 minutes, **When** the time passes, **Then** the item is unclaimed again for the channel's reviewers.
4. **Given** a claimed item in a public channel, **When** the claimer hands it to someone who reviews a different channel, **Then** that person can view and resolve this item but no other item from the channel.
5. **Given** a claimed item in a private channel, **When** the claimer tries to hand it to a reviewer who cannot read that channel, **Then** the hand-off is refused.
6. **Given** 50 selected items of which two were already resolved and one was edited, **When** the reviewer bulk-approves, **Then** 47 are delivered and the other three are reported individually with the reason.

---

### User Story 4 - Trust a sender in one click (Priority: P2)

A TA finds a student's third message fine and chooses **Approve & trust**. The student is no longer reviewed in this channel, and no administrator was involved.

**Why this priority**: It is what keeps review workload from growing, but reviews work without it.

**Independent Test**: Approve & trust a sender as a reviewer without group-management permission; send again as that sender in this channel and in another reviewed channel.

**Acceptance Scenarios**:

1. **Given** a TA who cannot manage any user group, **When** they choose **Approve & trust**, **Then** the message is delivered and the sender's next message to this channel is not held.
2. **Given** the channel's skip-review group is *Clinical staff*, **When** a reviewer trusts a sender, **Then** the sender skips review in this channel but does not become a member of *Clinical staff* or gain any other permission.
3. **Given** a trusted sender, **When** they post to a different reviewed channel, **Then** that channel's policy still applies.
4. **Given** a trusted sender, **When** a channel administrator removes them from the channel's trusted senders, **Then** their next message is subject to the policy again.

---

### User Story 5 - Decide from an email without signing in (Priority: P2)

A TA between lectures gets "3 messages waiting in #cs201-section-4", opens a button on their phone and approves, without signing in.

**Why this priority**: Sign-in on phones was the top reason for abandoned approvals in the pilot. It builds on Story 1.

**Independent Test**: Follow each email button in a browser with no Zulip session; follow links with an automated link scanner; try each link after its recipient loses the reviewer role.

**Acceptance Scenarios**:

1. **Given** a reviewer email, **When** the reviewer opens **Approve** while signed out, **Then** a page shows the current message with **Approve** ready to confirm, and one press delivers it.
2. **Given** a reviewer email, **When** a mail security scanner or link preview opens every link in it, **Then** no message is approved, rejected or withdrawn.
3. **Given** the sender's "waiting for review" email, **When** the sender alters its link in any way, **Then** it can only ever view or withdraw the message, never approve, trust or reject.
4. **Given** the message was edited after the email was sent, **When** the reviewer opens the link, **Then** the page shows the latest version, says it changed, and the decision applies to that version.
5. **Given** two reviewers received emails and one has approved, **When** the other opens their link, **Then** they see "Already approved by the review team at 10:42" and cannot change the outcome.
6. **Given** a person was removed from the review group or deactivated after receiving an email, **When** their link is used, **Then** it shows no message content and performs no action.
7. **Given** a message was resolved through an email link, **When** an administrator checks the audit log, **Then** it identifies whose link was used and that it came from email.

---

### User Story 6 - Let the organization's classifier decide first (Priority: P3)

A platform engineer points #citizen-feedback at the organization's classifier, presses **Test**, and from then on people only see what the classifier isn't sure about.

**Why this priority**: Valuable for large organizations, but only one segment needs it and human review works without it.

**Independent Test**: Run a stub classifier that returns each verdict, an error, malformed output and a slow answer, and check the item's outcome in each case.

**Acceptance Scenarios**:

1. **Given** a channel with a classifier, **When** it answers `approve` or `reject`, **Then** that is applied and recorded as resolved by the classifier.
2. **Given** a classifier that answers `review`, fails, times out or returns something unreadable, **When** the attempt ends, **Then** the item waits for a person, with the reason or error shown to reviewers.
3. **Given** the sender edits while the classifier is examining the earlier version, **When** the earlier verdict arrives, **Then** it is ignored and only a verdict on the latest version counts.
4. **Given** a channel administrator enters an address on the server's internal network that the server operator has not permitted, **When** they save, press **Test** or a message is held, **Then** Zulip does not contact that address and says it is not permitted.
5. **Given** a server operator has permitted the classifier's internal address, **When** an administrator presses **Test**, **Then** they see the status, the time taken and the start of the response.

---

### User Story 7 - Reviewers are told when messages wait (Priority: P3)

Reviewers see a live count in the sidebar and, if they want, get mobile pushes and periodic emails.

**Why this priority**: Needed to hit the ten-minute goal; the queue is usable without it.

**Independent Test**: Hold messages while reviewers are active, idle, or have notifications turned off, and count what each receives.

**Acceptance Scenarios**:

1. **Given** a new held message, **When** it needs human review, **Then** the count updates live for the channel's reviewers only.
2. **Given** 12 messages held within five minutes, **When** emails are sent, **Then** each reviewer gets at most one email in any 10 minutes.
3. **Given** the organization disallows message content in email notifications, **When** a reviewer email is sent, **Then** it contains no message content or one-click decisions, only a link into Zulip that requires sign-in.

### Edge Cases

- **Threshold is 0 days** (Zulip's default): "new members" would hold only guests. The settings page says so and shows the current threshold.
- **Policy changed or turned off while messages wait**: those messages stay in the queue until resolved. They are never released automatically.
- **Sender leaves the policy's scope while waiting** (becomes an established member, is trusted): already held messages still need a decision.
- **Sender deactivated**: their pending messages are rejected automatically with the reason "Sender deactivated".
- **Channel archived or deleted**: approval is refused; items can still be rejected or withdrawn, and otherwise expire.
- **Channel renamed, or made private, while messages wait**: current name and current access rules apply.
- **Nobody can review** (the group has no eligible member, or the only reviewer is the sender): channel and organization administrators see a warning in the channel's settings, and can change the review group.
- **Reviewer loses eligibility while holding a claim**: the claim ends and the item returns to the channel's reviewers.
- **Two decisions at once**: exactly one takes effect; the other person is told the outcome.
- **Mention permissions, topic restrictions or message limits change while a message waits**: approval re-checks them and reports what blocked delivery.
- **A sender uses another route to post** (scheduled message, their bot, a channel email address, moving a message in): the same review applies (FR-011, FR-026).
- **A file attached to a held message**: remains stored while the message waits, and is not reachable by anyone who can't see the held message.
- **A group named "<channel> trusted senders" already exists**: Zulip creates a new one under a distinct name and never adopts the existing group.

## Requirements *(mandatory)*

### Functional Requirements

#### Channel settings

- **FR-001**: Each channel MUST have a **Review** section among its permission settings, editable by channel administrators and organization administrators.
- **FR-002**: The review policy MUST be one of: **off** (default for existing and new channels); **guests**; **new members** (guests, and members whose account is younger than the organization's existing new-member threshold); **everyone** (all senders not otherwise exempt).
- **FR-003**: When **new members** is selected, the settings MUST show the current threshold and warn if it is 0 days.
- **FR-004**: The review group MUST use the same picker as other channel permission settings and default to the channel's administrators. "Nobody" MUST be refused while the policy is not off or held messages are pending.
- **FR-005**: Reviewing MUST require both membership in the review group and permission to read the channel's messages. Guests MUST NOT review. Being an organization or channel administrator MUST NOT by itself reveal held messages in a private channel the person can't read.
- **FR-006**: Channel administrators MUST be able to choose any existing user group, including role-based groups, as the skip-review group.
- **FR-007**: Administrators and moderators MUST never be held. Members of the skip-review group and the channel's trusted senders MUST never be held in that channel.
- **FR-008**: Bots MUST be held under the same rules as their owner, using the owner's role, account age and exemptions. A bot with no owner is judged on its own role and account age. Zulip's own automated notices MUST NOT be held.
- **FR-009**: Changes to any review setting MUST be recorded in the audit log with who made the change and the old and new values.

#### Holding and visibility

- **FR-010**: Review MUST be evaluated after all existing checks on whether the sender may post, so it never permits a message that would otherwise be refused. The sender's client MUST be told the message was held and be given its identifier.
- **FR-011**: The policy MUST apply to every way a user can send a channel message, including the API, scheduled messages (evaluated at delivery time), bots they own and channel email addresses (evaluated for the person the address was issued to when no person or bot is the sender).
- **FR-012**: Until approval, a held message's existence, content, topic, attachments and sender MUST be available only to its sender, the channel's reviewers and the current claimer. This covers message views, search, unread counts, *Recent conversations*, *Inbox*, topic lists, notifications, digests, bots and integrations, live updates, file links and public data exports.
- **FR-013**: Access to a held message MUST be checked against current permissions each time it is viewed or acted on. An unauthorized request MUST NOT reveal whether the held message exists.
- **FR-014**: The sender's view MUST NOT include reviewer identities, hand-off notes, classifier details or item history.
- **FR-015**: The number of a user's pending held messages MUST be limited (20 by default, configurable by the server operator). A message that would exceed the limit is refused with a clear error, including when several are sent at once.
- **FR-016**: Files attached to held messages MUST be accepted only if the sender has access to them, MUST be kept while the message is pending, and MUST follow the held message's visibility.

#### Sender experience

- **FR-017**: The sender MUST see the held message in its conversation, labeled **Waiting for review**, or **In review** while claimed, updated live.
- **FR-018**: While the message is pending, its sender, and only its sender, MUST be able to edit content, topic and attachments. Edits MUST meet the same checks and rate limits as a new message, and cannot change the channel.
- **FR-019**: While the message is pending, its sender MUST be able to withdraw it. Its content MUST be deleted at that point, and **Restore to compose box** offered in the session that withdrew it.
- **FR-020**: If the sender is offline for 15 minutes after a message is held and it is still pending, they MUST receive one email for that message with **View** and **Withdraw**.
- **FR-021**: On rejection or expiry the sender MUST be shown "Your message to #channel was not approved" and the reviewer's reason, if any. A classifier's reason MUST be shown only to reviewers.

#### Delivery

- **FR-022**: Every decision MUST name the version it was made on. If the message has changed since, the decision MUST NOT be applied and the reviewer MUST be shown the latest version. This applies to the queue, bulk actions, email links and the classifier.
- **FR-023**: On approval, Zulip MUST re-check that the sender may still post this message to this channel, including mention and topic permissions. If not, the message MUST stay undelivered and pending, and the reviewer MUST see why.
- **FR-024**: An approved message MUST be delivered exactly once, with the original sender and original send time, and from then on behave as an ordinary message, except as stated in FR-026.
- **FR-025**: Mentions, group mentions and alert words MUST trigger notifications only when the message is approved, based on the approved version. A held, rejected, withdrawn or expired message MUST notify nobody except through the reviewer notifications in FR-044 to FR-047.
- **FR-026**: A user whose new messages to a channel would be held MUST NOT be able to bypass review by changing the content or topic of their delivered messages in that channel, or by moving messages into it. Such changes MUST be refused with an explanation. Edits by users who are not subject to review are unaffected.
- **FR-027**: A message not resolved within 14 days MUST be rejected automatically with the reason "Expired".
- **FR-028**: Content of rejected and expired messages, including unshared attachments, MUST be available only to the channel's reviewers, and MUST be permanently deleted after 30 days. The record of the decision is kept without the content.

#### Review queue

- **FR-029**: Anyone who reviews at least one channel, or holds a claim, MUST have a **Review queue** entry in the left sidebar. The queue lists pending messages from all channels they review, plus items they hold, oldest first.
- **FR-030**: Each item MUST show channel, topic, sender, sent time, latest rendered content with attachments, whether it was edited, classifier verdict and reason or error, and claim state. Reviewers MUST be able to see its history (created, edited, claimed, released, handed off, classified, resolved, withdrawn).
- **FR-031**: Any reviewer of the item's channel MUST be able to claim an unclaimed item. Only the claimer can resolve a claimed item. If two people claim at once, exactly one succeeds.
- **FR-032**: A claim MUST lapse after 30 minutes without action by the claimer, or as soon as they are no longer eligible. The claimer and organization administrators MUST be able to release a claim; releasing it MUST NOT reveal content the administrator can't otherwise read.
- **FR-033**: The claimer MUST be able to **Approve**, **Approve & trust** or **Reject** (with an optional reason). A channel reviewer can do the same with an unclaimed item in one step.
- **FR-034**: The claimer MUST be able to hand the item, with an optional note, to another person who reviews at least one channel and is permitted to read the item's channel. The recipient gets access to that item only, for as long as they hold the claim, and can resolve it or hand it on.
- **FR-035**: Nobody MUST be able to claim, receive or resolve their own held message, or one sent by a bot they own.
- **FR-036**: Reviewers MUST be able to approve or reject up to 50 selected items at once, across channels. Each item MUST be checked individually, and the result of each reported.

#### Trusting senders

- **FR-037**: **Approve & trust** MUST approve the message and, only if it is delivered, add the sender to that channel's trusted senders. It MUST NOT require permission to manage groups. For a bot's message, the bot's owner is trusted, and the reviewer MUST be told so beforehand.
- **FR-038**: Trusted senders MUST be kept in a dedicated group named "`<channel name>` trusted senders", created by Zulip on first use and managed by the channel's administrators. Zulip MUST NOT add people to the chosen skip-review group.
- **FR-039**: Membership in a trusted senders group MUST grant nothing except skipping review in that one channel. The group MUST NOT be usable for any other permission or as part of another group.
- **FR-040**: **Approve & trust** MUST be hidden and refused in channels whose skip-review group is role-based. Adding and removing trusted senders MUST be recorded in the audit log.

#### Email actions

- **FR-041**: One-click links MUST work without signing in and MUST be specific to one held message, one recipient and one purpose. A sender's link permits only viewing and withdrawing; a reviewer's link permits only viewing, approving, approving & trusting, and rejecting. Links MUST be infeasible to guess and MUST NOT be disclosed through the API, the interface, logs or exports.
- **FR-042**: Opening a link MUST NOT change anything. The page shows the latest version and the chosen action, and the action happens only when the person presses its button. Before pressing, they can switch to another action their link permits. A decision is final.
- **FR-043**: A link MUST stop working for actions when the message is resolved, withdrawn or expires, and MUST be refused if its recipient could not perform the action when signed in, including when someone else has claimed the item. After resolution it shows the outcome and time, but no message content. Attachments are listed by name on the page; opening them requires sign-in. The page MUST NOT be indexed or leak its address to other sites.

#### Reviewer notifications

- **FR-044**: Reviewers MUST see a live count of items awaiting them in the sidebar.
- **FR-045**: Reviewers MUST be able to turn push and email notifications for review on or off. Pushes MUST contain only counts and channel names.
- **FR-046**: Reviewer emails MUST be sent to each reviewer individually, at most once every 10 minutes, only while unclaimed items wait in their channels and only about messages they may decide on. They list channel, topic, sender and content with **Approve**, **Reject** and **Open**.
- **FR-047**: Emails MUST respect existing settings on message content in email. If the organization disallows it, emails MUST omit content and all one-click actions and offer only a sign-in link. If only the recipient has turned it off, emails omit content but keep the buttons.

#### Classifier

- **FR-048**: Organization administrators MUST be able to set a default classifier address. Channel administrators MUST be able to inherit it, set another, or turn it off for their channel. Addresses MUST be visible only to those who can edit them; channel administrators who inherit the default see only that a default is in use.
- **FR-049**: Each held message MUST be sent to the channel's classifier when held and after each edit, with its identifier, organization, channel, topic, content, sender's identifier, role and account age, and attachment names and sizes.
- **FR-050**: A valid `approve` or `reject` for the latest version MUST be applied automatically and recorded as the classifier's decision, unless a person has claimed the item, in which case it is shown as advice. `review` leaves the item for a person.
- **FR-051**: If the classifier can't be reached or reports a server failure, Zulip MUST retry once after 30 seconds. If it still fails, gives no answer within 10 seconds, or answers unreadably, the item MUST wait for a person with the error shown. Failure MUST never deliver or reject a message.
- **FR-052**: While the classifier is working, the item MUST be shown to reviewers as being checked, and MUST NOT count toward badges or notifications.
- **FR-053**: All classifier requests, including **Test**, MUST follow the server's existing protections for outgoing requests. Internal network addresses MUST be unreachable unless the server operator has permitted them; organization and channel administrators MUST NOT be able to override this. Redirects MUST NOT be followed.
- **FR-054**: **Test** MUST be available only to those who can edit the field, be rate limited, use made-up sample content, and show the status, time taken, how the answer was understood and the first 2,000 characters of the response as plain text.

#### Audit, analytics and rollout

- **FR-055**: Every resolution MUST be recorded with the held message's identifier, action, the person or classifier responsible, and whether it came from the queue, email or classifier. For email, the person is the link's recipient; reviewers and senders may be shown "the review team, via email".
- **FR-056**: Analytics MUST report held messages per day, median time to resolution, approve/reject ratio, and share resolved by classifier and from email, without message content.
- **FR-057**: On Zulip Cloud the feature MUST be limited to selected organizations until beta, then available to all. Self-hosted servers get it with the 12.0 release. No channel's behavior changes until its policy is turned on.
- **FR-058**: Administrators of new organizations with open sign-up MUST see a dismissible suggestion to turn on review for new members in #general.
- **FR-059**: API documentation and help center articles MUST cover the feature under the name "Message review", including the operator step for permitting an internal classifier.

### Key Entities *(include if feature involves data)*

- **Held message**: sender, channel, topic, content, attachments, original send time, version, state (pending, approved, rejected, withdrawn, expired), current claim, latest classifier result, resolution, and the delivered message if approved.
- **Held message event**: one append-only entry in an item's history: what happened, when, by whom, and any hand-off note. It does not keep earlier versions' content.
- **Channel review settings**: policy, review group, optional skip-review group, trusted senders and classifier choice for one channel.
- **Trusted senders group**: belongs to exactly one channel; grants only exemption from review there.
- **Email action link**: ties one held message to one recipient and the actions that recipient may take.
- **Organization review defaults**: default classifier and the existing new-member threshold.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In design-partner organizations, the median time from held to approved is under 10 minutes during their working hours.
- **SC-002**: Zero held, rejected, withdrawn or expired messages are visible to, or cause a notification for, anyone other than the sender and those entitled to review them.
- **SC-003**: Every approved message matches the version its reviewer or classifier decided on, and is delivered exactly once.
- **SC-004**: Fewer than 1% of approved messages are later deleted by moderators.
- **SC-005**: A reviewer can go from opening an email on a phone to a completed decision in under 15 seconds, without signing in.
- **SC-006**: Zero messages are resolved by automated link scanning, or by a sender deciding on their own message.
- **SC-007**: Trusting a sender takes one action, needs no administrator, and grants no access beyond skipping review in that channel.
- **SC-008**: 95% of new held messages, edits and claim changes appear to the people viewing them within 2 seconds.
- **SC-009**: 100% of resolutions can be traced in the audit log to a person or the classifier.
- **SC-010**: 90% of channel administrators in usability testing can turn on review and choose reviewers without help.

## Assumptions

### Decisions that depart from the PRD

| PRD | Decision here | Why |
|-----|---------------|-----|
| E-1: one key per message, shared by sender and reviewer emails, with the action chosen in the address | Separate links per recipient and purpose (FR-041) | With one key, a sender could change `withdraw` to `approve_and_trust` in their own email and approve themselves. |
| E-1, E-2, story 5: opening the link performs the action | The link opens a page; one press on it acts (FR-042) | Mail scanners and link previews open links and would approve or reject messages. Still no sign-in, at the cost of one extra tap. |
| E-2: "Changed your mind? Reject instead" after acting | Switching is possible only before confirming (FR-042) | Contradicts E-4 (the key ends at resolution), and a delivered message can't be un-seen. Moderators can delete it as usual. |
| E-5: the review group is recorded as the actor | The audit log records the link's recipient; the group label is display only (FR-055) | Otherwise misuse or a forwarded email could not be traced. |
| FR-26: notify mentioned users immediately | Notify on approval (FR-025) | Contradicts Goal 2 and Northfield's requirement that spam never reach anyone's phone. People who need urgent pings can be put in the skip-review group. |
| FR-4, FR-19: trusting adds the sender to the chosen skip-review group | Trusting adds to a dedicated, single-purpose list (FR-038, FR-039) | Groups such as *Clinical staff* carry other access; a reviewer without group permissions would be granting it. |
| §9.2: classifier calls go directly to any address | Existing outgoing-request protections apply; operators permit internal addresses (FR-053) | Any channel creator could otherwise use the server, including Zulip Cloud, to reach and read internal services. Halden and similar sites need one operator configuration step. |
| FR-16: hand off to any reviewer | The recipient must also be allowed to read the channel (FR-034) | Any user can become a reviewer by creating a channel, so private channel content could reach outsiders. Hand-off across public channels is unchanged. |
| FR-3: review group membership is enough | Permission to read the channel is also required (FR-005) | Matches how Zulip already protects private channels from administrators who aren't in them. |
| FR-18: approval delivers the latest content; edits then follow normal settings | Approval is tied to the version seen (FR-022); senders still subject to review can't edit past it (FR-026) | Otherwise harmless text could be swapped for spam just before or just after approval. The PRD's non-goal exempts edits only by people who are not held. |
| §10: the sender can fetch the full item with history | The sender's view omits reviewer-only details (FR-014) | The PRD itself describes history as for reviewers; notes and classifier reasons are internal. |

### Interpretations and defaults

- "Any reviewer can claim" (PRD FR-14) means any reviewer of that item's channel, as PRD §11 says. Moderators who should cover for each other are placed in each channel's review group.
- A hand-off recipient may use **Approve & trust**, as PRD §11 states. The narrow effect of trusting makes this acceptable.
- Expiry is recorded as its own state but treated like a rejection for the sender and for retention.
- An approved message keeps its original send time as the PRD requires, but is new to recipients: it counts as unread and appears in delivery order.
- Email links can be forwarded, and whoever holds one can use it. This is accepted for sign-in-free review, and limited by single-message scope, current-permission checks, the 14-day maximum and the audit record.
- The new-member threshold is shared with other Zulip permissions; changing it affects those too, and remains an organization administrator's decision.

### Open questions from the PRD, resolved

- Withdrawn messages are not saved as drafts; **Restore to compose box** is offered instead.
- Reviewers are not shown a sender's count of earlier approvals in this release, since partners disagree.
- Bulk actions may span channels.
- The name is "Message review".

### Scope and dependencies

- Out of scope: reviewing direct messages; reviewing edits by people not subject to review; a built-in spam or toxicity model; replacing *Report message*.
- This repository covers the server, web app, documentation and what mobile needs from the server. The mobile review queue is built in the separate mobile app repository; email review works on phones regardless.
- The feature depends on Zulip's existing permission groups, notification settings, email and push delivery, audit log and outgoing-request protections.
- The project constitution is still an unfilled template, so the repository's `AGENTS.md` guidelines are the governing constraints.
