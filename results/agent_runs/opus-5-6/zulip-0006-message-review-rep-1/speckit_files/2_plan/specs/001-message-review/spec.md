# Feature Specification: Message Review

**Feature Branch**: `001-message-review`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Message Review: let new voices in without letting spam, mistakes and abuse in with them." (Approved for build, design review 2026-12-03.) An organization can require that some messages to a channel are held and reviewed by a person before anyone else sees them; reviewers share one queue, can claim, hand off, approve, approve & trust or reject, act from email without signing in, and can put the organization's own classifier in front of the human queue.

References such as "PRD FR-16" or "PRD E-2" point to numbered items in the source PRD. Requirements numbered `FR-001` onward are this specification's own. Where this specification deliberately departs from the PRD, the departure and its reason are listed in [Resolved PRD Conflicts](#resolved-prd-conflicts).

## Background

Organizations that open their doors to people they don't know yet can today only stop those people from posting, or clean up afterwards. 27% of Zulip Cloud organizations with open sign-up deleted spam in the last 30 days, a median of 3 h 12 min after it was posted. Restricting posting instead cuts questions from new members by 68%. The missing option is "let this person post, but have someone look first."

### Glossary

- **Held message**: a channel message that a review policy stopped before delivery. It is stored, but is not yet a Zulip message.
- **Review policy**: the per-channel rule that decides which messages are held.
- **Review group**: the per-channel permission saying who reviews that channel.
- **Reviewer**: a person who can act on a held message: a member of the review group of its channel, or the person currently holding a hand-off of it. Both also need access to the channel's messages (FR-014).
- **Skip-review group**: an existing user group that a channel administrator chooses, whose members are never held in the channel.
- **Trusted senders**: a group maintained for one channel by **Approve & trust**, whose members are never held in that channel and gain nothing else.
- **Claim**: a reviewer marking a held message as theirs to decide.
- **Classifier**: a service operated by the organization that returns a verdict for a held message.
- **Action link**: a link in an email that lets its recipient act on one held message without signing in.

### Personas

| Persona | Who | What they do |
|---------|-----|--------------|
| Sender | Anyone whose channel message is held | Sees it as *Waiting for review*; can edit or withdraw it |
| Reviewer | Member of at least one channel's review group | Works a single queue across all their channels |
| Channel administrator | Existing role | Configures review on the channel |
| Organization administrator | Existing role | Sets organization defaults, can configure any channel, can release any claim, sees the audit log |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Hold messages and approve or reject them (Priority: P1)

A community lead turns on review for #help with the policy "new members". A new member's question is stored and visible only to them, marked *Waiting for review*. A reviewer opens the Review queue, reads the message, and approves it, at which point it is delivered as an ordinary message, or rejects it with an optional reason that only the sender sees.

**Why this priority**: This is the feature. Without a trustworthy hold and a way to resolve it, nothing else has value.

**Independent Test**: Enable review on one channel, send as a new member, confirm that a third user sees no trace of the message anywhere, then approve one message and reject another and check what each person sees.

**Acceptance Scenarios**:

1. **Given** #help holds messages from new members and the organization's threshold is 7 days, **When** a member who joined yesterday posts, **Then** the message is held and the sender sees it in the feed labelled *Waiting for review*.
2. **Given** a held message that mentions a user, a group and another user's alert word, **When** it is held, **Then** none of those people receives any notification, and nobody but the sender and the channel's reviewers can find it in the feed, search, unread counts, topic lists, *Inbox*, *Recent conversations* or through the API.
3. **Given** a held message, **When** a reviewer approves it, **Then** it is delivered once, from the original sender, showing the original send time, and mentions, alert words and channel notifications take effect at that moment.
4. **Given** a held message, **When** a reviewer rejects it with a reason, **Then** the sender sees "Your message to #help was not approved" with the reason, and nobody else is told the message existed.
5. **Given** the same policy, **When** a moderator, an administrator, or a member of the skip-review group posts, **Then** the message is delivered immediately.
6. **Given** a channel whose review policy is off, **When** anyone posts, **Then** nothing differs from today.
7. **Given** a sender who is also in the channel's review group, **When** their own message is held, **Then** they cannot claim or resolve it.

---

### User Story 2 - Edit or withdraw while waiting (Priority: P1)

A sender notices a typo in their waiting message and fixes it, or changes their mind and withdraws it. Reviewers always see the latest version and can never approve text they were not shown.

**Why this priority**: 31% of held messages in the pilot were edited before review. Safe editing is also essential to the promise that what is delivered is what was reviewed.

**Independent Test**: Hold a message, edit it with the queue open in another session, then try to approve the version that was on screen before the edit.

**Acceptance Scenarios**:

1. **Given** a held message, **When** its sender edits content, topic or attachments, **Then** open queues show the new version without a reload.
2. **Given** a reviewer has version 1 on screen, **When** the sender saves version 2 and the reviewer's approval of version 1 arrives afterwards, **Then** nothing is delivered and the reviewer is shown version 2 and asked to decide again.
3. **Given** a held message, **When** its sender withdraws it, **Then** it disappears from every queue, its content is erased, and the sender is offered *Restore to compose box*.
4. **Given** a sender who may not use wildcard mentions in the channel, **When** they edit a held message to add one, **Then** the edit is refused exactly as sending it would be.
5. **Given** a message that was just approved, **When** the sender's held-message edit arrives, **Then** it is refused with an explanation that the message has already been delivered.

---

### User Story 3 - Work the queue as a team (Priority: P2)

Volunteer moderators in several time zones share one queue across all channels they review. They claim items so two people don't work on the same one, and hand questions to a colleague who knows the topic.

**Why this priority**: Needed for organizations with several reviewers, but a single reviewer can already use Stories 1 and 2.

**Independent Test**: With two reviewers and two channels, claim, release, let a claim lapse, hand off an item, and bulk-resolve a selection.

**Acceptance Scenarios**:

1. **Given** a person who reviews three channels, **When** they open the Review queue, **Then** they see held messages from all three, oldest first, plus items handed to them.
2. **Given** an unclaimed item, **When** two reviewers claim it at the same moment, **Then** exactly one succeeds and the other sees who holds it.
3. **Given** a claimed item, **When** the sender looks at their message, **Then** the label reads *In review*, without naming the reviewer; it returns to *Waiting for review* when the claim is released or lapses.
4. **Given** a claimed item, **When** the claimer hands it with a note to a colleague who reviews other channels and can access this channel, **Then** it appears in the colleague's queue, claimed by them, with the note.
5. **Given** an item from a private channel, **When** the claimer tries to hand it to someone without access to that channel, **Then** the hand-off is refused.
6. **Given** a handed-off item, **When** the recipient takes no action for 30 minutes, **Then** it returns unclaimed to the channel's queue and the recipient, if not in the channel's review group, can no longer see it.
7. **Given** 50 selected items of which two were resolved by others meanwhile, **When** the reviewer approves the selection, **Then** the other 48 are delivered and the two are reported with the reason.

---

### User Story 4 - Act from email without signing in (Priority: P2)

A teaching assistant gets "3 messages waiting in #cs201-section-4" on their phone. Tapping **Approve** opens a page showing the current message and a single confirm button; one more tap delivers it. No sign-in.

**Why this priority**: Requiring sign-in was the top reason for abandoned approvals in the pilot, and this is Lakeshore's primary need. It builds on Story 1.

**Independent Test**: Trigger a reviewer email, open its links in a signed-out browser, and act. Separately, fetch every link with an automated client and confirm that nothing changes.

**Acceptance Scenarios**:

1. **Given** a reviewer email, **When** the reviewer opens the Approve link signed out and confirms, **Then** the message is delivered and the page says "Approved — delivered to #help > install issues".
2. **Given** a mail scanner or link preview that opens every link in an email, **When** it does so, **Then** no message is approved, rejected, trusted or withdrawn.
3. **Given** the email the sender receives about their own message, **When** they alter its links in any way, **Then** they can only view or withdraw the message, never approve it or become trusted.
4. **Given** two reviewers received the same item, **When** the second acts after the first, **Then** the page says "Already approved by the review team at 10:42" and nothing changes.
5. **Given** the sender edited the message after the email was sent, **When** the reviewer opens the link, **Then** the page shows the latest version and notes that it changed since the email.
6. **Given** a person removed from the review group after an email was sent, **When** they open its links, **Then** the message is not shown and no action is possible.
7. **Given** the landing page for Approve, not yet confirmed, **When** the reviewer picks "Reject instead", **Then** they can confirm that action from the same page.

---

### User Story 5 - Trust a sender in one step (Priority: P2)

After approving a student for the third time, a TA chooses **Approve & trust**. The student's later messages to this channel go straight through. The TA needs no group-management permission, and the student gains nothing except skipping review here.

**Why this priority**: It is what keeps the review load falling. It depends on Story 1.

**Independent Test**: Trust a sender as a reviewer with no group permissions, send again as that sender, and check that the sender's other permissions, group memberships and channel access are unchanged.

**Acceptance Scenarios**:

1. **Given** a reviewer who cannot manage any group, **When** they choose Approve & trust, **Then** the message is delivered and the sender's next message to this channel is not held.
2. **Given** the channel's skip-review group is *Clinical staff*, which also grants access to private channels, **When** a reviewer trusts a sender, **Then** the sender joins the channel's trusted senders only and does **not** become a member of *Clinical staff*.
3. **Given** a sender trusted in #help, **When** they post in another reviewed channel, **Then** that channel's own policy applies.
4. **Given** a trusted sender who starts misbehaving, **When** a channel administrator removes them from the trusted senders, **Then** the channel's policy applies to them again.
5. **Given** the approval fails, for example because the message changed, **When** Approve & trust was chosen, **Then** the sender is not trusted either.

---

### User Story 6 - Configure review on a channel (Priority: P1)

A channel administrator opens *Channel settings → Permissions → Review* and picks the review policy, the review group, the skip-review group and optionally a classifier.

**Why this priority**: Story 1 cannot be used without the policy and review group settings. The classifier setting ships with Story 7.

**Independent Test**: Change each setting as a channel administrator, as an organization administrator and as an ordinary member, and check the outcome and the audit log.

**Acceptance Scenarios**:

1. **Given** an existing channel, **When** the feature becomes available, **Then** its policy is *off* and its review group is the channel's administrators.
2. **Given** an ordinary member, **When** they try to change any review setting, **Then** they are refused.
3. **Given** a policy other than *off*, **When** an administrator tries to set the review group to *Nobody*, or to turn the policy on while it is *Nobody*, **Then** the change is refused with an explanation.
4. **Given** an organization whose new member threshold is 0 days, **When** an administrator picks *New members*, **Then** the settings page warns that no full member will be held until the threshold is raised.
5. **Given** messages waiting in a channel, **When** the policy is turned off, **Then** those messages stay in the queue until resolved, and new ones are not held.

---

### User Story 7 - Let a classifier decide first (Priority: P3)

A platform engineer points #citizen-feedback at the organization's own classifier, presses **Test** to check the two understand each other, and from then on people see only what the classifier isn't sure about.

**Why this priority**: Valuable to organizations with an existing classifier; everyone else works without it.

**Independent Test**: Run a stub classifier returning each verdict, an error, an invalid answer and no answer, and observe the queue.

**Acceptance Scenarios**:

1. **Given** a channel with a classifier, **When** it answers *approve* or *reject*, **Then** the message is resolved automatically and recorded as resolved by the classifier.
2. **Given** the classifier answers *review* with a reason, **When** a reviewer opens the item, **Then** the reason is displayed.
3. **Given** the classifier fails or does not answer in time, **When** retries are exhausted, **Then** the item is in the queue for a person, with the error shown. It is never approved by default.
4. **Given** a sender edits a message while the classifier is judging the earlier version, **When** the earlier verdict arrives, **Then** it is discarded and only the verdict on the latest version counts.
5. **Given** Zulip Cloud, or a server whose operator has not allowed an internal address, **When** an administrator enters or tests a URL that leads to an internal address, **Then** the request is blocked and no information about the internal service is returned.
6. **Given** a self-hosted server whose operator has allowed the classifier's internal address, **When** Test is pressed, **Then** the administrator sees the response status, the time taken and the first 2,000 characters of the response.

---

### User Story 8 - Know when something is waiting (Priority: P2)

Reviewers see a live count in the left sidebar and, if they want, get a mobile push and a periodic email. A sender who has gone offline gets one email saying their message is waiting.

**Why this priority**: The under-10-minutes goal depends on reviewers learning about items promptly.

**Independent Test**: Hold several messages and check the badge, push content, email frequency and the effect of each notification setting.

**Acceptance Scenarios**:

1. **Given** a reviewer with the web app open, **When** a message is held in one of their channels, **Then** the Review queue count increases without a reload.
2. **Given** unclaimed items keep arriving, **When** a reviewer has email notifications on, **Then** they receive at most one review email every 10 minutes, and none when nothing is unclaimed.
3. **Given** a review push notification, **When** it is displayed, **Then** it contains only counts and channel names, never message content, topic or sender.
4. **Given** a sender offline for 15 minutes after their message was held, **When** it is still waiting, **Then** they receive one email with **View** and **Withdraw**; if it has been resolved, they receive none.
5. **Given** an organization that keeps message content out of notification emails, **When** a review email is sent, **Then** it contains no message content or topic.

### Edge Cases

**Sending and delivery**

- The sender is deactivated, loses permission to post or loses access to the channel, or the channel is archived while the message waits: it cannot be approved. See FR-032 and FR-037.
- The topic was locked, renamed or disallowed by the channel's topic rules meanwhile: approval fails with an explanation and the item stays pending so the sender can edit it.
- A scheduled message comes due in a reviewed channel: the policy is evaluated when it is due, not when it was scheduled.
- A sender moves an already delivered message into a reviewed channel where they would be held: refused (FR-012).
- The client that sent the message predates this feature: the message is still held and the send still counts as successful, so the client must not retry it into a duplicate.
- A sender already has the maximum number of pending messages: the next send that would be held is refused, with an explanation; sends that would not be held are unaffected.
- A held message starts a topic that does not exist yet: other people do not see the topic name until approval.

**Reviewing**

- Approve, reject, withdraw, edit, expiry and a classifier verdict race on one item: exactly one resolution wins, and a message is never delivered twice or delivered after being withdrawn.
- The claimer is deactivated, or loses access or reviewer status: the claim is released at once.
- The review group has no active members who can access the channel: settings warn about this; items expire after 14 days.
- The only reviewer's own message is held: it needs another reviewer; the settings page points administrators to the skip-review group.
- An action link is opened for an item another reviewer has claimed: the page says it is being reviewed by someone else and offers no action.

**Content and privacy**

- A held attachment is not reachable by anyone except the sender and the item's reviewers, even with its URL, and is not cleaned up as unused while the message waits.
- An attachment on a held message was already shared in a delivered message: existing access to it is unaffected.
- A message is withdrawn after a reviewer email containing it was sent: the email cannot be recalled, but its links stop showing the message.

## Requirements *(mandatory)*

### Functional Requirements

#### Channel review settings

- **FR-001**: Each channel MUST have a *Review* section in *Channel settings → Permissions*, editable by the channel's administrators and by organization administrators, enforced on the server and not only in the interface.
- **FR-002**: The review policy MUST be one of: *off* (default for existing and new channels); *guests* (hold guests); *new members* (hold guests, and members whose account is younger than the organization's existing new member threshold); *everyone* (hold every sender not otherwise exempt).
- **FR-003**: The review group MUST be a channel permission with the same picker and semantics as other channel permission groups, defaulting to the channel's administrators. *Nobody* MUST be refused while the policy is not *off*, in either order of changing the two settings. *Everyone* including guests MUST NOT be selectable.
- **FR-004**: Channel administrators MUST be able to choose any existing user group in the organization, including role-based groups, as the channel's skip-review group, or none. Its members are never held in the channel.
- **FR-005**: Each channel MUST have its own trusted senders group, created the first time someone is trusted there, named "`<channel name>` trusted senders" (made unique if the name is taken) and managed by the channel's administrators. Its members are never held in that channel, in addition to members of any chosen skip-review group.
- **FR-006**: Membership in a trusted senders group MUST have no effect other than skipping review in its channel. Such a group MUST NOT be usable as the value of any other permission, nor be placed inside another group.
- **FR-007**: Channel administrators MUST be able to use the organization's default classifier (the initial state), set a different classifier URL, or turn the classifier off for the channel. Organization administrators MUST be able to set the organization default.
- **FR-008**: Setting or testing a channel's classifier MUST additionally require access to the channel's message content, since the classifier receives that content. Classifier URLs MUST be visible only to those who may edit them.
- **FR-009**: The settings page MUST warn when a chosen configuration has no effect or cannot work: *new members* with a threshold of 0 days, or a review group with no active member who can access the channel.

#### Deciding what is held

- **FR-010**: The policy MUST be evaluated after all existing send checks pass, for every way a user or bot can post to a channel (apps, API, integrations, incoming email, and scheduled messages when they come due). Messages Zulip itself generates, such as notification bot notices, are never held.
- **FR-011**: Organization owners, administrators and moderators MUST never be held. Bots MUST be held under the rules that apply to their owner, including the owner's exemptions; a bot that is itself in the skip-review or trusted senders group is also exempt. A bot without an active owner is treated as a new member. Messages arriving through a channel email address are judged by the user who created that address, or treated as from a new member if there is no such active user.
- **FR-012**: A user who would be held in a channel MUST NOT be able to bypass review by moving an already delivered message into it.
- **FR-013**: The number of pending held messages per user MUST be limited by a server setting (default 20). A send that would exceed it is refused with a clear error. Edits of held messages, action-link requests and classifier tests MUST be rate limited.

#### Confidentiality of held messages

- **FR-014**: Until approval, a held message (including its existence, topic, content and attachments) MUST be visible only to its sender and its reviewers. Being in the review group, or receiving a hand-off, MUST NOT by itself give access to a channel the person could not otherwise read: reviewers without access to the channel's messages see and act on nothing in it.
- **FR-015**: Held messages MUST NOT cause any effect for other users before approval: no push, email or desktop notification, mention, group mention, alert word match, unread count, search result, topic list entry, *Inbox* or *Recent conversations* entry, digest entry, bot trigger or live event.
- **FR-016**: Rejected, withdrawn and expired messages MUST never become visible to anyone who could not see them while pending.
- **FR-017**: Senders MUST see only: their message, whether it is waiting or in review, its final outcome, and a reviewer's rejection reason. They MUST NOT receive hand-off notes, item history, reviewer identities, or classifier verdicts, reasons and errors through any interface, including the API and live updates.
- **FR-018**: Attachments of a held message MUST follow the same visibility as the message, and MUST be retained while the message is pending.

#### Sender experience

- **FR-019**: A send that results in a hold MUST be reported as successful, clearly marked as held, with an identifier for the held message in place of a message ID.
- **FR-020**: The sender MUST see the held message in the message feed with a *Waiting for review* label that changes to *In review* while it is claimed, and back when the claim ends, updated live on all their devices.
- **FR-021**: The sender MUST be able to edit content, topic and attachments of a pending message any number of times through the normal edit interface. Each edit MUST pass every check that sending the edited message would. Editing does not release a claim.
- **FR-022**: The sender MUST be able to withdraw a pending message, whether or not it is claimed. Its content MUST be erased immediately, including any attachment not used elsewhere. The web app offers *Restore to compose box* on withdrawal.
- **FR-023**: If the sender is offline for 15 minutes after a message is held and it is still pending, they MUST receive exactly one email about it, with **View** and **Withdraw**.
- **FR-024**: On rejection the sender MUST see "Your message to #channel was not approved" with the reviewer's reason, if any. For expired messages the reason is "Expired". For classifier rejections, no reason is shown.

#### Review queue, claims and hand-offs

- **FR-025**: Anyone who reviews at least one channel or holds a handed-off item MUST have a single Review queue, reachable from the left sidebar, listing pending items from all channels they review plus items handed to them, oldest first, updated live. Each item shows channel, topic, sender, sent time, latest rendered content with attachments, classifier verdict, reason or error if any, claim state, and history.
- **FR-026**: A reviewer of the item's channel MUST be able to claim an unclaimed item; claims are exclusive. Other reviewers see the claimer's name. The claimer and organization administrators can release a claim; releasing does not give an administrator access to content they could not otherwise read.
- **FR-027**: A claim MUST lapse after 30 minutes without action by the claimer, counted from the hand-off for handed-off items. It MUST end immediately when the claimer stops qualifying as a reviewer of the item.
- **FR-028**: The claimer MUST be able to hand an item, with an optional note, to another person who is an active reviewer of at least one channel in the same organization, has access to the item's channel, and is not the item's sender. The recipient becomes the claimer, is notified, and can resolve, release or hand on the item. Access gained by hand-off ends with the claim.
- **FR-029**: A claimed item MUST be resolvable only by its claimer. An unclaimed item MUST be resolvable directly by any reviewer of its channel.
- **FR-030**: No one MUST be able to claim, receive, or resolve their own held message or one sent by a bot they own, through any path, including action links.
- **FR-031**: Reviewers MUST be able to approve or reject up to 50 selected items at once, across channels. Every item is checked individually; failures are reported per item without blocking the others.

#### Resolution

- **FR-032**: Approval MUST deliver the message through the normal send path, with the original sender and original send time. The sender's current ability to post it MUST be checked again at approval, against their current permissions and the channel's current rules. If the check fails, nothing is delivered, the reviewer sees why, and the item stays pending.
- **FR-033**: Every approval (queue, bulk, email or classifier) MUST apply to a specific version of the message, the one the decision-maker was shown. If the message has changed since, the approval MUST be refused and the latest version presented.
- **FR-034**: Each held message MUST be resolved at most once and delivered at most once, under any combination of concurrent actions. After delivery it is an ordinary message.
- **FR-035**: **Approve & trust** MUST approve the message and add its sender to the channel's trusted senders, as a single all-or-nothing step, without requiring group-management permission. It MUST never add anyone to a chosen skip-review group. It is not offered while a role-based group is the channel's skip-review group. For a bot's message, the bot itself, not its owner, is trusted.
- **FR-036**: Rejection MUST remove the item from all queues and accept an optional reason. Rejected and expired content MUST remain available only to the channel's reviewers and the sender for 30 days, then be permanently deleted together with attachments not used elsewhere.
- **FR-037**: An item unresolved after 14 days MUST be resolved as expired. When a sender is deactivated, their pending items MUST be closed without delivery and treated as rejected content.

#### Classifier

- **FR-038**: When a channel has a classifier, each held message MUST be sent to it when held and after each edit, with the message, topic, channel, sender ID, role and account age, and attachment names and sizes, but not attachment contents, email addresses or action links.
- **FR-039**: *Approve* and *reject* verdicts MUST be applied automatically and recorded as the classifier's; *review* leaves the item for a person with the reason shown. A verdict MUST apply only to the version it judged, and only while the item is pending and unclaimed; if a person has claimed the item, the verdict is displayed as advice.
- **FR-040**: If the classifier errors, gives an invalid answer, or does not answer within 10 seconds, the item MUST remain for human review with the error shown. Connection failures and server errors are retried once after 30 seconds. Reviewers can see and act on the item throughout; notifications to them wait until the classifier has answered or failed.
- **FR-041**: All classifier requests, including tests, MUST go through the server's existing protections for outgoing requests. Internal network addresses MUST be unreachable unless the server operator, not an organization or channel administrator, has explicitly allowed them. Redirects MUST NOT be followed.
- **FR-042**: **Test** MUST send an artificial sample message, never real content, to the entered URL and show the response status, time taken and up to the first 2,000 characters of the response as plain text. For requests blocked under FR-041 it shows only that the address is not allowed and points to the operator documentation.
- **FR-043**: Classifier reasons and responses MUST be treated as untrusted text: length-limited and displayed without formatting or active content.

#### Reviewer notifications

- **FR-044**: Reviewers MUST get a live count of waiting items on the Review queue entry and MUST be able to turn review push and review email notifications on or off.
- **FR-045**: Review push notifications MUST contain only counts and channel names. Review emails MUST be sent at most every 10 minutes per reviewer, only while unclaimed items exist in their channels, and list each item with channel, topic, sender, content as of the email, and **Approve**, **Approve & trust** where available, **Reject** and **Open** buttons. Reviewers are never notified about items they cannot act on.
- **FR-046**: All emails in this feature MUST respect the organization's and the recipient's existing settings that keep message content out of email.
- **FR-047**: Mentions, group mentions, alert words and all other notifications for a held message MUST be evaluated and sent at approval, on the delivered version, using normal rules.

#### Acting from email

- **FR-048**: Action links MUST work without signing in. Each link MUST be unguessable and specific to one held message, one recipient and one role. A sender's link permits only *view* and *withdraw*; a reviewer's link permits only *view* and the reviewer actions. Changing a link's parameters MUST NOT extend what it permits.
- **FR-049**: Opening an action link MUST NOT change anything. The page MUST show the latest version of the message and apply the action only after the person presses a single confirm button. It MUST let them switch to another permitted action before confirming.
- **FR-050**: Each use of a reviewer link MUST verify that its recipient is still an active user, still a reviewer of the item, and allowed to act under the claim rules (FR-029, FR-030). Otherwise the page shows no message content and permits no action.
- **FR-051**: Action links MUST stop permitting actions, and stop showing content, once the item is resolved, withdrawn or expired. They then show only the outcome and time, such as "Already approved by the review team at 10:42". A delivered message cannot be un-approved from the page.
- **FR-052**: Action links and their secrets MUST NOT appear in the API, live updates, item history, logs, data exports or the audit log, and the page MUST NOT be cached, indexed, or leak its address to other sites.
- **FR-053**: Actions taken by link MUST be shown to people as "by the #channel review team, via email", while the audit log also records the individual whose link was used.

#### History, audit, analytics and rollout

- **FR-054**: Each held message MUST have an append-only history (created, edited, claimed, released, lapsed, handed off with from/to/note, classified, resolved, withdrawn) visible to its reviewers. It records that an edit happened, not earlier versions of the text.
- **FR-055**: The organization's audit log MUST record review setting changes (who, old and new values), every resolution (item, action, actor, and whether by queue, email, classifier, or automatically), and trusted sender membership changes with the responsible reviewer. Message content MUST NOT be copied to the audit log.
- **FR-056**: Analytics MUST report held messages per day, median time to resolution, approve/reject ratio, and shares resolved by classifier and from email.
- **FR-057**: On Zulip Cloud, availability MUST be controllable per organization for the design partner phase, then on for everyone at beta. Self-hosted servers get it with no required settings. Withdrawing availability MUST NOT deliver or lose pending messages.
- **FR-058**: Administrators of new organizations with open sign-up MUST be shown a dismissible suggestion to turn on review for new members in their general channel.
- **FR-059**: Everything a sender or reviewer can do in the web app MUST be available through the documented API, so mobile apps can offer it. Help center articles, API documentation and the API changelog MUST be updated with the feature, including operator instructions for allowing an internal classifier address.

### Key Entities

- **Held message**: a message awaiting review. Has an organization, channel, sender, sending app, topic, content, attachments, original send time, version, state (pending, approved, rejected, withdrawn, expired), current claim (who, since when), latest classifier verdict and reason, resolution (who, when, how, reason) and, once approved, the delivered message.
- **Held message event**: an entry in an item's append-only history: type, actor, time, and for hand-offs the from, to and note.
- **Channel review settings**: review policy, review group, chosen skip-review group, trusted senders group and classifier choice (inherit, own URL, off).
- **Trusted senders group**: per-channel list, maintained by Approve & trust and by channel administrators.
- **Organization review settings**: default classifier; the existing new member threshold is reused.
- **Action link**: ties one held message to one recipient in one role (sender or reviewer), valid while the message is pending.

## Resolved PRD Conflicts

These are places where the PRD contradicts itself, or where following it literally would defeat one of its goals. The Product Manager and Engineering Leads should confirm them before beta.

| # | PRD says | Problem | This specification |
|---|----------|---------|--------------------|
| 1 | Mentioned users are notified as soon as a message is held (FR-26) | Contradicts Goal 2, Verdant's requirement and Northfield's "never to reach anyone's phone": spam would reach people through mentions | Notifications are sent at approval (FR-015, FR-047). Cost: urgent pings from held senders wait for review |
| 2 | One action key per message, shared by reviewer and sender emails, with the action in the URL (E-1) | A sender could change `withdraw` to `approve_and_trust` and approve themselves | Separate links per recipient and role (FR-048) |
| 3 | Opening the link performs the action (E-2) | Mail scanners and link previews open links automatically and would approve spam | Opening shows the message; one confirm tap acts (FR-049). Still no sign-in |
| 4 | After approval, "Changed your mind? Reject instead" (E-2), but keys end at resolution (E-4) | Contradictory, and a delivered message has already been seen | Switching is possible before confirming only (FR-049, FR-051) |
| 5 | Email actions are recorded with the review group as actor (E-5) | Nobody would be accountable for a decision | Group shown to people; individual kept in the audit log (FR-053) |
| 6 | Approve & trust adds the sender to the chosen skip-review group, which can be any group (FR-4, FR-19) | Reviewers could hand strangers every permission of *TAs* or *Clinical staff* | A separate trusted senders group that grants nothing else (FR-005, FR-006, FR-035) |
| 7 | Classifier calls go directly to any configured URL, and Test displays the response (§9.2) | Any channel administrator could read services on the server's internal network, including Zulip Cloud's | Existing outgoing protections apply; operators can allow specific addresses (FR-041). Halden and similar sites need one documented operator step |
| 8 | Hand-off works even if the recipient doesn't review the channel (FR-16); the API says the recipient must be a reviewer (§10) | Ambiguous, and could expose private channel content | Recipient reviews any channel **and** can access this one (FR-028) |
| 9 | Approval delivers the latest content (FR-18), which the sender may edit at any time (FR-9) | A sender could swap the text just before approval | Approval is tied to the version shown (FR-033) |
| 10 | The sender can fetch the full item with history (§10) | Exposes internal notes and reviewer names to the sender | Limited sender view (FR-017) |

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In design partner organizations, the median time from held to approved is under 10 minutes during their working hours.
- **SC-002**: In tests covering every place messages or notifications appear, 0 held, rejected, withdrawn or expired messages are visible to, or notify, anyone other than the sender and reviewers.
- **SC-003**: Fewer than 1% of approved messages are later deleted by moderators in design partner organizations.
- **SC-004**: A reviewer can go from opening a review email to a delivered message in two taps and under 15 seconds, without signing in.
- **SC-005**: Automatically opening every link in every review email changes the state of 0 messages.
- **SC-006**: 100% of delivered messages match the version their approver was shown, and no message is delivered more than once, including under concurrent edits and approvals.
- **SC-007**: Changes to an item reach open queues and the sender's view within 2 seconds in 95% of cases.
- **SC-008**: 100% of trusted senders gain no permission, group membership or channel access beyond skipping review in that channel.
- **SC-009**: Every resolution can be traced in the audit log to an individual, the classifier, or an automatic rule.
- **SC-010**: Organizations that don't turn review on see no change in how messages are sent, displayed or notified.
- **SC-011**: 90% of channel administrators in design partner organizations can turn on review with a suitable policy on their first attempt without help.

## Assumptions

### Decisions on the PRD's open questions

- Withdrawn messages do not become drafts automatically; the sender is offered *Restore to compose box*.
- Reviewers are not shown a count of the sender's earlier approvals in this release, because design partners disagree.
- Bulk approval can span channels, matching the single queue; the 50-item limit and per-item checks bound mistakes.
- The feature is called "Message review" in the interface and documentation.

### Accepted behavior and limits

- Following PRD FR-18, a message is ordinary once approved, so an untrusted sender can still edit it under the organization's normal edit settings. **This is a known way to get unreviewed text in front of others.** Organizations that need more can restrict message editing. Whether to review such edits should be decided before GA.
- A chosen skip-review group exempts its members only; choosing it gives its members no reviewing rights.
- Members of a channel's review group are not automatically exempt from review; the PRD exempts only administrators, moderators and skip-review members.
- An approved message shows its original send time but arrives as a new unread message at the time of approval, so it isn't missed by people who have read past that time. Until then the sender sees it at the position where it was sent.
- Reviewer emails already sent cannot be recalled when a message is edited, withdrawn or rejected. Organizations with sensitive content, such as Verdant, should turn off message content in notification emails.
- Anyone to whom a reviewer forwards an email can act with that reviewer's link while the item is pending. This is the accepted cost of not requiring sign-in; the limits in FR-048 to FR-053 bound it.
- Direct messages, edits by people who are not held, a built-in spam model, and changes to *Report message* are out of scope.

### Dependencies and constraints

- The mobile review queue is built in the separate Zulip mobile app repository. This repository provides the API, events and push notifications it needs.
- The new member threshold already exists and defaults to 0 days. It also affects other permissions, so changing it is left to organization administrators.
- Zulip already routes outgoing requests through a proxy that blocks internal addresses by default and lets the server operator allow specific ones; this is reused.
- The PRD targets Zulip Server 12.0, but this repository is already at 14.0 development with 13.3 released. The feature is assumed to ship in the next major release from this repository, with API versioning following the repository's current process. PRD dates (design partners 2027-02-01, beta 2027-03-08, GA 2027-05-17) are unchanged.
- The project constitution is an unfilled template, so the repository's `AGENTS.md` serves as the governing guidance.

### Interface names fixed by the PRD

The PRD was approved with these names, recorded here so that planning keeps them. How they are built is left to planning, subject to the requirements above.

- **Channel settings**: `review_policy` (`off`, `guests`, `new_members`, `everyone`), `can_review_messages_group`, `skip_review_group`, `review_classifier_url` (unset inherits the default; empty turns it off). **Organization setting**: `default_review_classifier_url`. **Server setting**: `MESSAGE_REVIEW_MAX_HELD_PER_USER`. **Cloud rollout flag**: `message_review`.
- **Send response**: `held: true` with `held_message_id`.
- **Held message endpoints**: `GET /held_messages`; `GET`, `PATCH` and `DELETE /held_messages/{id}`; `POST /held_messages/{id}/claim`, `/release`, `/hand_off` (`user_id`, `note`) and `/resolve` (`action`: `approve`, `approve_and_trust`, `reject`; `reason`).
- **Other endpoints**: `POST /streams/{id}/review/classifier_test` (`url`); existing channel and organization update endpoints for the settings; landing page `/review/act/<action_key>?action=<action>`, where the key is now per recipient and role.
- **Live updates**: `held_message` events (`add`, `update`, `remove`) and `held_messages` in the initial state (a sender's pending items; a reviewer's count per channel). **Push type**: `review_queue`.
- **Classifier answer**: `{"verdict": "approve" | "reject" | "review", "reason": "..."}`.
- **Audit entries**: `CHANNEL_REVIEW_SETTINGS_CHANGED`, `HELD_MESSAGE_RESOLVED`.
- The PRD's suggestion to place the hold inside the shared message-checking step needs care in planning: that step also runs when a message is merely being scheduled, and for messages Zulip generates itself, neither of which should create a held message (FR-010).
