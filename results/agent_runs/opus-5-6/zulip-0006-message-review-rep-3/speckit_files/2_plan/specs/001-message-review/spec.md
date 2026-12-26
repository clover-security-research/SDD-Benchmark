# Feature Specification: Message Review

**Feature Branch**: `001-message-review`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD — Message Review (approved for build, design review 2026-12-03). Let new voices in without letting spam, mistakes and abuse in with them: channel messages from guests, new members or everyone can be held until a reviewer approves them, with a shared review queue, claims and hand-offs, one-click email actions, 'Approve & trust', and an optional organization-operated classifier."

References such as "PRD FR-16" or "PRD E-1" point to the numbering in the PRD. Where this specification intentionally differs from the PRD, the difference and its reason are recorded under [Decisions that differ from the PRD](#decisions-that-differ-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Hold and review messages in a channel (Priority: P1)

A community lead turns on review for #help with the policy "new members". When someone who just signed up posts a question, it waits. A reviewer of the channel opens the Review queue, reads the message and approves or rejects it. Approved messages are delivered to the channel; rejected ones are never seen by anyone but the sender and the channel's reviewers.

**Why this priority**: This is the whole point of the feature. Without holding, approving and rejecting, nothing else has value.

**Independent Test**: Turn on review in one channel, post as a new member, and check from the accounts of a subscriber, a mentioned user and a reviewer that only the reviewer can see the message before approval, and that everyone can see it afterwards.

**Acceptance Scenarios**:

1. **Given** a channel with policy "new members" and an organization waiting period of 7 days, **When** a member whose account is 2 days old posts, **Then** the message is held, the sender is told so, and no other user except the channel's reviewers can see it or learn that it exists.
2. **Given** the same channel, **When** a member whose account is 30 days old posts, **Then** the message is delivered immediately.
3. **Given** a held message, **When** a reviewer approves it, **Then** it is delivered once to the channel from the original sender, with its original send time, and behaves as a new unread message for its recipients.
4. **Given** a held message that mentions a user, **When** it is held, **Then** the mentioned user gets no notification of any kind; **and when** it is approved, **Then** they are notified as for any new message.
5. **Given** a held message, **When** a reviewer rejects it with a reason, **Then** the sender sees "Your message to #help was not approved" with the reason, and no one else is told anything.
6. **Given** a held message written by a user who is also a reviewer of the channel, **When** that user tries to approve it, **Then** the action is refused and another reviewer has to decide.
7. **Given** a user who could not post in the channel at all, **When** they try to post, **Then** they get the usual error and nothing is held.

---

### User Story 2 - See, fix or withdraw a waiting message (Priority: P1)

A sender posts a question and sees it in the message feed marked **Waiting for review**. They can fix a typo or withdraw the message without starting over, and see when someone has started looking at it.

**Why this priority**: Without this, senders think their message was lost and post again, which is bad for them and doubles the reviewers' work.

**Independent Test**: As a held sender, post, edit and withdraw messages, and check what the sender and a reviewer see at each step.

**Acceptance Scenarios**:

1. **Given** a sender whose message was held, **When** they look at the conversation, **Then** they see it with a **Waiting for review** label that only they can see.
2. **Given** a waiting message, **When** the sender edits its content, topic or attachments, **Then** the Review queue shows the new version without a reload.
3. **Given** a reviewer who has version 1 on screen (or in an email), **When** the sender saves version 2 and the reviewer then approves version 1, **Then** nothing is delivered; the reviewer is shown version 2 and asked to decide again.
4. **Given** a waiting message, **When** the sender withdraws it, **Then** it disappears from the Review queue, its content is deleted, and the sender is offered **Restore to compose box**.
5. **Given** a waiting message, **When** a reviewer claims it, **Then** the sender's label changes to **In review** without naming the reviewer, and changes back if the claim is released or lapses.
6. **Given** a sender who has been offline for 15 minutes since their message was held, **When** the message is still waiting, **Then** they get exactly one email about it, with **View** and **Withdraw** buttons.

---

### User Story 3 - Work one queue as a team (Priority: P2)

A volunteer moderator who reviews several channels opens one Review queue, claims the next item and approves it. Unsure about a licensing question, they hand it to a colleague who knows the topic, with a note.

**Why this priority**: Northfield's volunteers in six time zones need this to reach the ten-minute goal, but a single reviewer can already work with Story 1.

**Independent Test**: With two channels and three reviewers, claim, release, hand off and bulk-resolve items, checking what each reviewer sees and may do.

**Acceptance Scenarios**:

1. **Given** a user who reviews three channels, **When** they open the Review queue, **Then** they see the waiting messages of exactly those channels, oldest first, plus items handed to them.
2. **Given** an item claimed by reviewer A, **When** reviewer B looks at it, **Then** B sees A's name and cannot resolve it from the queue, in bulk, or from an email.
3. **Given** two reviewers who claim or resolve the same item at the same moment, **When** both requests arrive, **Then** exactly one succeeds and the other is told what happened.
4. **Given** an item claimed 30 minutes ago with no action since, **When** the claim lapses, **Then** the item is unclaimed again and available to all reviewers of its channel.
5. **Given** an item from a public channel claimed by A, **When** A hands it to C, who reviews only another channel, **Then** C can view, approve, reject or hand on this one item, and gets no access to any other waiting message of that channel.
6. **Given** an item from a private channel, **When** A tries to hand it to someone who is not a reviewer of that channel, **Then** the hand-off is refused and nothing about the item is disclosed.
7. **Given** 50 selected items of which 3 have been edited or claimed by others meanwhile, **When** the reviewer approves them in bulk, **Then** 47 are approved and the reviewer is told which 3 were not and why.

---

### User Story 4 - Act from an email without signing in (Priority: P2)

A teaching assistant gets the email "3 messages waiting in #cs201-section-4" on their phone between lectures. They press **Approve**, see the current message, confirm with one tap and are done, without signing in.

**Why this priority**: For Lakeshore this decides whether the feature is used at all, but it builds on the core review flow.

**Independent Test**: Trigger a reviewer email, open its links in a browser with no session, and check the outcome, the recorded actor and what happens on repeated, expired or tampered links.

**Acceptance Scenarios**:

1. **Given** a reviewer email, **When** the reviewer opens **Approve** in a browser where they are not signed in, **Then** a page shows the latest version of the message and a button that approves it with one tap.
2. **Given** a reviewer email, **When** a mail scanner or link preview opens every link in it, **Then** no message is approved, rejected or withdrawn.
3. **Given** a sender's waiting email, **When** the sender changes anything in its links, **Then** they can view or withdraw their message but never approve it, reject it or become trusted.
4. **Given** an email sent to several reviewers, **When** one has approved the message, **Then** the others' links show "Already approved by the review team at 10:42" without the message content.
5. **Given** a reviewer who has been removed from the review group or deactivated, **When** they use a link from an earlier email, **Then** it neither shows the message nor performs an action.
6. **Given** a completed one-click action, **When** an organization administrator reads the audit log, **Then** it names the person whose link was used and says the action came via email.

---

### User Story 5 - Stop reviewing people who have earned trust (Priority: P2)

After approving a student's messages a few times, a teaching assistant chooses **Approve & trust**. The student's later messages in this channel are delivered immediately, with no administrator involved.

**Why this priority**: It keeps the amount of review work from growing with the community, but is only useful once messages are being reviewed.

**Independent Test**: Trust a sender as a reviewer with no group-management permission, then check that the sender's next message is not held in that channel, is still held in others, and that the sender has gained no other permission.

**Acceptance Scenarios**:

1. **Given** a reviewer with no permission to manage groups, **When** they choose **Approve & trust**, **Then** the message is delivered and the sender's next message in this channel is not held.
2. **Given** a channel whose skip-review group is *TAs*, **When** a student is trusted there, **Then** the student is not held in the channel any more and is **not** a member of *TAs*.
3. **Given** a trusted sender, **When** a channel administrator removes them from the channel's trusted senders, **Then** their next message is held again.
4. **Given** a sender trusted in one channel, **When** they post in another reviewed channel, **Then** that channel's policy applies as before.

---

### User Story 6 - Ask our own classifier first (Priority: P3)

A platform engineer points #citizen-feedback at the organization's content classifier and presses **Test**. From then on, clear cases are approved or rejected automatically, and people see only what the classifier isn't sure about.

**Why this priority**: It matters greatly to Halden and other organizations with a classifier, but most organizations don't have one.

**Independent Test**: Connect a stub classifier that returns each verdict, errors and delays, and check the outcome for each.

**Acceptance Scenarios**:

1. **Given** a channel with a classifier, **When** a message is held, **Then** "approve" delivers it, "reject" removes it, and "review" leaves it in the queue with the classifier's reason, visible to reviewers only.
2. **Given** a classifier that fails or takes more than 10 seconds, **When** the retry has also failed, **Then** the item stays in the queue with the error shown, and reviewers are notified.
3. **Given** a message edited while the classifier was judging an earlier version, **When** the "approve" verdict for that version arrives, **Then** it is not applied.
4. **Given** a channel administrator who enters the address of an internal system the server's operator has not allowed, **When** they press **Test**, **Then** no request reaches it and they see that the address is not allowed.
5. **Given** a server operator who has allowed the organization's internal classifier address, **When** the administrator presses **Test**, **Then** the test succeeds and shows the verdict as Zulip understood it.

---

### User Story 7 - Set up and oversee review (Priority: P3)

An administrator chooses who is reviewed, who reviews and who is exempt, and can later see who decided what.

**Why this priority**: The minimum settings belong to Story 1; defaults, warnings, suggestions, audit and statistics make it dependable at scale.

**Independent Test**: Change each setting as each role, checking who is allowed, which combinations are refused and what is logged.

**Acceptance Scenarios**:

1. **Given** existing channels, **When** the feature becomes available, **Then** review is off in all of them and nothing changes.
2. **Given** a channel whose review group has no active member, **When** an administrator tries to turn review on, **Then** they are asked to choose reviewers first.
3. **Given** a private channel, **When** an organization administrator without access to its messages tries to make themselves a reviewer or set a classifier, **Then** it is refused.
4. **Given** a changed review setting or a resolved message, **When** an administrator reads the audit log, **Then** it shows who did it, when, and the old and new values or the outcome.

---

### Edge Cases

**Delivery**

- Approval arrives after the sender has been deactivated: the item has already been rejected automatically with the reason "Sender deactivated"; nothing is delivered.
- The sender has lost permission to post, mention or create topics since the message was held: approval is refused with an explanation, and the item stays for the reviewer to reject or the sender to edit.
- The channel is archived: its waiting messages are rejected automatically with the reason "Channel archived".
- The channel is renamed, or made private, while messages wait: they stay with the channel, and the new access rules apply immediately, including to items handed off earlier.
- Approval, withdrawal, an edit, expiry and a classifier verdict coincide: exactly one resolution wins, and a message is never delivered twice, nor delivered after being withdrawn or rejected.
- A scheduled message comes due: the review policy is evaluated then, not when it was scheduled.

**People**

- Every reviewer leaves the review group: items keep waiting (and eventually expire); the channel's review settings show its administrators a warning that nobody can review them.
- A claimer is deactivated or stops being a reviewer: their claims are released at once.
- A sender becomes trusted, a moderator or a full member while messages wait: those messages still need a decision; later ones are not held.
- The policy is relaxed or turned off while messages wait: they still need a decision and are not delivered automatically.
- The waiting period is 0 days, its default: "new members" would hold only guests, so the setting says so when it is chosen.
- A bot posts: it is held if its owner would be. Bots get no waiting emails.

**Volume and abuse**

- A sender reaches the limit of waiting messages: the next one is refused with a clear error, and the text stays in the compose box.
- A sender edits repeatedly to flood reviewers or probe the classifier: edits are rate limited and never cause additional reviewer notifications.
- A held sender gets a harmless message approved and then edits it into spam: see FR-039.
- A sender guesses other held-message identifiers: they get the same "not found" answer whether or not the item exists.

**Apps**

- An older app that doesn't know about held messages sends one: the send succeeds, isn't repeated automatically, and the message isn't shown as delivered to anyone.

## Requirements *(mandatory)*

### Functional Requirements

#### Channel review settings

- **FR-001**: Each channel MUST have a **Review** section in its permission settings, editable by the channel's administrators and by organization administrators. *(PRD FR-1)*
- **FR-002**: The review policy MUST be one of: **off** (default for new and existing channels); **guests**; **new members** (guests, plus members whose account is younger than the organization's existing waiting period); **everyone**. Users exempt under FR-005, FR-006 or FR-009 are not held under any policy. *(PRD FR-2)*
- **FR-003**: The review group MUST use the same picker and semantics as other channel group permissions and default to the channel's administrators. While review is on, the system MUST refuse "nobody", groups with no active member, and groups meaning "everyone" in the organization or on the internet. *(PRD FR-3)*
- **FR-004**: For a private channel, changing the review group or the classifier MUST require access to the channel's messages in addition to FR-001, because both settings disclose message content.
- **FR-005**: A channel MAY have a skip-review group, chosen from any user group in the organization, including role-based groups. Its members MUST never be held in that channel. A group in use as a skip-review or review group MUST NOT be deactivated. *(PRD FR-4)*
- **FR-006**: Separately from the chosen skip-review group, each channel MUST have its own **trusted senders** group, created the first time someone is trusted there and managed by the channel's administrators. Its members MUST never be held in that channel.
- **FR-007**: The trusted senders group MUST be dedicated to skipping review: it MUST NOT be usable for any other permission, as a member of another group, or in mentions. It MUST always be newly created rather than adopting a group that already has the same name, and neither its name nor its membership may reveal a private channel to people who can't see that channel.
- **FR-008**: The organization MUST be able to set a default classifier. A channel MUST inherit it unless its administrators set another or turn it off for the channel. *(PRD FR-5)*
- **FR-009**: Organization owners, administrators and moderators MUST never be held. A bot MUST be held exactly when its owner would be, unless the bot itself is trusted; built-in system bots are never held. *(PRD FR-6)*
- **FR-010**: Classifier addresses may contain credentials, so they MUST be visible only to those who may edit that setting. A channel administrator whose channel inherits the organization default sees that it is inherited, not the address.

#### Holding messages

- **FR-011**: The review policy MUST be evaluated for every channel message, however it is sent (apps, API, scheduled messages, bots and integrations, incoming email), after all existing posting checks. Incoming email MUST be judged by the user who created the email address used. *(PRD FR-7)*
- **FR-012**: The response to sending a held message MUST say clearly that the message was held and identify the held item instead of a delivered message. *(PRD FR-7)*
- **FR-013**: Until it is approved, a held message (its content, topic, attachments and existence) MUST be available only to its sender, the current reviewers of its channel, a current hand-off recipient (FR-030) and the configured classifier. This covers message views, topic lists, unread counts, search, *Recent conversations*, *Inbox*, history, email digests, notifications, live updates, bots, integrations and public data exports. *(PRD Goal 2, FR-27)*
- **FR-014**: Files referenced only by a held message MUST be accessible to exactly the people who can currently see that held message, and MUST NOT be cleaned up as unused while it waits.
- **FR-015**: A held message MUST NOT cause any notification to anyone it mentions (directly or through a group), or because of alert words or followed topics, until it is approved. On approval, notifications MUST be computed from the approved version and sent as for a new message. While a message with mentions waits, its sender MUST be told that the people mentioned will be notified once it is approved. *(changes PRD FR-26)*
- **FR-016**: A user MUST NOT have more than a server-configurable number of waiting messages (default 20), counting their bots' messages with their own. Sending beyond the limit MUST fail with a clear error. *(PRD §12)*

#### The sender's view

- **FR-017**: The sender MUST see the held message at its place in the conversation, labelled **Waiting for review**, or **In review** while it is claimed. *(PRD FR-8, FR-11)*
- **FR-018**: While a message waits, its sender, and only they, MUST be able to edit its content, topic and attachments. Edits MUST pass the same checks as sending a new message, cannot move it to another channel, and MUST be rate limited. *(PRD FR-9)*
- **FR-019**: While a message waits, its sender MUST be able to withdraw it. Its content MUST then be deleted immediately from the queue, its history and storage (files used elsewhere excepted), and the sender offered **Restore to compose box**. *(PRD FR-10, open question 1)*
- **FR-020**: The sender MUST NOT be shown who claimed, handed off or resolved the message, hand-off notes, the item's review history, or the classifier's verdict, reason or errors, in any interface. *(narrows PRD §10)*
- **FR-021**: After a rejection the sender MUST see "Your message to #channel was not approved" with the reviewer's reason, if any, including if they were offline at the time, until they dismiss it or the content is deleted (FR-037). *(PRD FR-20)*
- **FR-022**: If a message still waits and its sender has been offline for 15 minutes since it was held, they MUST get one email per held message with **View** and **Withdraw** buttons. *(PRD FR-12)*

#### Review queue and teamwork

- **FR-023**: Anyone who reviews at least one channel or holds a handed-off item MUST have a **Review queue** entry in the left sidebar, with a live count of the items they can act on: unclaimed items in their channels plus items claimed by them. *(PRD FR-13, FR-24)*
- **FR-024**: The queue MUST list the waiting messages of every channel the user reviews and items handed to them, oldest first, updated live. Each item MUST show channel, topic, sender, sent time, latest rendered content and attachments, classifier verdict, reason or error, claim state, and its history. *(PRD FR-13)*
- **FR-025**: Reviewers MUST be able to claim unclaimed items of channels they review; being a reviewer elsewhere is not enough. The claimer's name MUST be shown to the item's other reviewers. *(PRD FR-14)*
- **FR-026**: A claimed item MUST be resolvable only by its claimer, whichever route is used. A claim MUST lapse 30 minutes after the claim or hand-off, and end immediately when the claimer loses the right to act on the item. *(PRD FR-14)*
- **FR-027**: The claimer and organization administrators MUST be able to release a claim. An organization administrator who doesn't review the channel MUST be able to do so from the channel's review settings, seeing only the claimer and the age of the claim, not the message. *(PRD FR-14)*
- **FR-028**: The claimer MUST be able to **Approve**, **Approve & trust** or **Reject** (with an optional reason). A reviewer of the channel MUST be able to do so directly for an unclaimed item. Reviewers cannot change a message's text. *(PRD FR-15)*
- **FR-029**: A user MUST NOT be able to claim, be handed, or resolve a message sent by themselves or by a bot they own.
- **FR-030**: The claimer MUST be able to hand an item to another active reviewer, with an optional note visible only to the item's reviewers. *(PRD FR-16)*
  - For a **public** channel whose messages the recipient can already read, the recipient may be a reviewer of any channel in the organization.
  - For a **private** channel, the recipient MUST be a reviewer of that same channel.
  - The recipient gets access to that one item only, while they hold it. When they hand it on, release it, or their claim lapses, it returns to the channel's reviewers or goes to the next recipient, and their access ends.
- **FR-031**: Reviewers MUST be able to approve or reject up to 50 selected items at once, across channels. Each item MUST be checked individually, and the result MUST state which items were not resolved and why. *(PRD FR-17, open question 3)*
- **FR-032**: Every decision MUST apply to the specific version the reviewer was shown. If the message has changed since, nothing MUST be resolved and the reviewer MUST be shown the latest version. This applies to the queue, bulk actions, email and classifier verdicts.

#### Resolution

- **FR-033**: Approval MUST deliver the approved version exactly once through the normal delivery path, from the original sender and with the original send time shown. The message MUST appear to recipients as new and unread at the end of the conversation, so that a delayed message isn't missed. *(PRD FR-18)*
- **FR-034**: Approval MUST first confirm that the sender may still post this message in this channel. If not, it MUST be refused with an explanation. *(see Edge Cases)*
- **FR-035**: **Approve & trust** MUST approve the message and then add its sender to the channel's trusted senders group (FR-006), and to no other group. Reviewers of the channel need no group-management permission for this. It MUST be available whichever skip-review group is chosen. A hand-off recipient who doesn't review the channel can approve or reject, but not trust. If the message can't be approved, nobody is trusted. *(changes PRD FR-4, FR-19)*
- **FR-036**: Any resolution (approved, rejected, withdrawn, expired) MUST be final. There is no undo; an approved message can be deleted or moved like any other. *(resolves PRD E-2 against E-4)*
- **FR-037**: Rejected and expired content MUST be available only to its sender and the channel's reviewers for 30 days and then be permanently deleted, including files not used elsewhere. The record of who decided what and when is kept, without content. *(PRD FR-20)*
- **FR-038**: A message still waiting after 14 days MUST be rejected automatically with the reason "Expired". *(PRD FR-21)*
- **FR-039**: A user whose new messages would currently be held in a channel MUST NOT be able to put unreviewed text there by other means: they cannot edit the content or rename the topic of already delivered messages in that channel, or move messages into it. The interface MUST explain why. Deleting their own messages and marking topics as resolved follow the normal settings. *(narrows PRD FR-18)*

#### One-click email actions

- **FR-040**: Reviewer emails MUST list each waiting message with **Approve**, **Reject** and **Open** buttons; the page they open MUST also offer **Approve & trust** where FR-035 allows it. *(PRD FR-25, E-1)*
- **FR-041**: Each emailed link MUST carry an unguessable credential issued for one recipient, one held message and one role. A sender's credential MUST allow only view and withdraw; a reviewer's only view, approve, approve & trust and reject. Changing the link MUST NOT widen what it allows. *(changes PRD E-1)*
- **FR-042**: Opening a link MUST NOT change anything. The page MUST show the latest version of the message with the chosen action ready to confirm in one tap, and let the person pick another permitted action before confirming. No sign-in is required. *(changes PRD E-2)*
- **FR-043**: On every use the system MUST check that the recipient is still active and still has the right to view and act on the item, including FR-026 and FR-029. A link for an item claimed by somebody else MUST say that it is in review and offer no action.
- **FR-044**: A link MUST stop granting access to the message once it is resolved, withdrawn or expired. It MUST then show only the outcome and time, such as "Already approved by the review team at 10:42". *(PRD E-3, E-4)*
- **FR-045**: Actions through a link MUST be recorded as taken by the link's recipient, via email. The sender still sees only the review team. *(changes PRD E-5)*
- **FR-046**: Link credentials MUST NOT appear in any API response, live update, log or audit entry, nor be passed to other sites. The pages MUST NOT be cached or indexed, and attempts MUST be rate limited. Attachments are listed by name and size on the page; opening them requires signing in.
- **FR-047**: Where the organization or recipient has turned off message content in emails, emails MUST leave out content and topic, and links MUST require signing in before showing the message or acting on it.

#### Classifier

- **FR-048**: When a classifier is in effect, each held message MUST be sent to it when held and after each edit, with: the held item's identifier, organization, channel, topic, content, the sender's identifier, role and account age, and attachment names and sizes. *(PRD FR-22, §9.2)*
- **FR-049**: "Approve" and "reject" MUST be applied automatically and recorded as decided by the classifier; "review" MUST leave the item in the queue with its reason. A verdict on an outdated version MUST be discarded, and a verdict on an item a person has claimed MUST be displayed but not applied. *(PRD FR-22)*
- **FR-050**: A classifier has 10 seconds to answer. On a connection error or server error there MUST be one retry after 30 seconds. After failure, or an answer that is not understood, the item MUST wait for a person with the error shown to reviewers. A failure MUST never approve or reject a message. *(PRD FR-23)*
- **FR-051**: All requests to classifiers, including tests, MUST be subject to the server's existing protections for outgoing requests. Internal network addresses MUST be unreachable unless the server's operator has explicitly allowed them; organization and channel administrators cannot override this. Redirects MUST NOT be followed. *(changes PRD §9.2)*
- **FR-052**: Those who may edit a classifier setting MUST be able to **Test** it with a sample message that contains no real user content. The result MUST show the response status, the time taken, the verdict as understood, or what was wrong with the response. The first 2,000 characters of the raw response, shown as plain text, MUST be available to organization administrators only. Tests MUST be rate limited. *(changes PRD FR-5, §9.2)*

#### Notifications to reviewers

- **FR-053**: Reviewers MUST be able to turn review push notifications and emails on or off; both are on by default. *(PRD FR-24)*
- **FR-054**: Each kind MUST be sent at most once every 10 minutes per reviewer, combining channels, and only if there is an unclaimed item that the reviewer hasn't been notified about. Reviewers MUST NOT be notified about their own messages, nor about a message its classifier is still judging. A hand-off notifies its recipient. *(PRD FR-24)*
- **FR-055**: Push notifications MUST contain only counts and channel names. *(PRD §9.3)*

#### Oversight, API and rollout

- **FR-056**: The audit log MUST record changes to review settings (who, old and new values, without exposing credentials in classifier addresses), every resolution (item, action, actual person or classifier, and whether via queue, email or classifier), claims released by administrators, and trusted senders added or removed. It MUST NOT contain message content. *(PRD §13)*
- **FR-057**: Each item MUST have an append-only history of being created, edited, claimed, released, handed off, classified and resolved, visible to those currently reviewing it. It records that an edit happened, not earlier text. *(PRD §8)*
- **FR-058**: The system MUST provide statistics on held messages per day, median time to resolution, approve/reject ratio, and shares resolved by classifier and from email. *(PRD §13)*
- **FR-059**: Everything senders, reviewers and administrators can do in the web app MUST be available to other apps through the documented API with the same permission checks, including live updates and initial state. Requests about items the user may not see MUST be answered as if the items don't exist. *(PRD §10)*
- **FR-060**: On Zulip Cloud the feature MUST be available only to selected organizations until beta. Self-hosted servers MUST get it without required configuration, except to allow an internal classifier address (FR-051). *(PRD §12)*
- **FR-061**: Administrators of new organizations with open sign-up MUST see a dismissible suggestion to turn on review for new members in the general channel. *(PRD §12)*
- **FR-062**: Help center articles MUST cover senders, reviewers and administrators, and server documentation MUST explain how to allow an internal classifier address.

### Permissions Summary

| Action | Who |
|---|---|
| View a waiting message | Its sender; the channel's reviewers; its current hand-off recipient |
| Edit, withdraw | Its sender |
| Claim, or resolve while unclaimed | The channel's reviewers, except for their own messages |
| Resolve while claimed, hand off | The claimer |
| Approve & trust | As for resolving, but only reviewers of that channel |
| Release a claim | The claimer; organization administrators |
| View rejected or expired content (30 days) | Its sender; the channel's reviewers |
| Configure review | Channel and organization administrators (with message access, for the review group and classifier of private channels) |
| Set the organization's default classifier | Organization administrators |

### Key Entities *(include if feature involves data)*

- **Held message**: A channel message stopped before delivery. Has a channel, topic, sender, content, attachments, original send time, a version that changes with each edit, a state (waiting, approved, rejected, withdrawn, expired), an optional claim, the latest classifier result and, once resolved, who decided, when, by which route and why. An approved one is linked to the delivered message.
- **Held message event**: One entry in a held message's append-only history, with its actor and time.
- **Channel review settings**: The policy, review group, optional skip-review group and classifier choice (inherit, own address, off) of a channel.
- **Trusted senders group**: A channel's dedicated group of people exempted through **Approve & trust**.
- **Email action credential**: Permission for one recipient to perform one role's actions on one held message without signing in.
- **Classifier**: A service operated by the organization that answers approve, reject or review.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In design-partner organizations, the median time from held to approved is under 10 minutes during working hours.
- **SC-002**: In testing across every way of viewing, searching, exporting or being notified of messages, 0 unapproved messages are disclosed to anyone other than those listed in FR-013.
- **SC-003**: Fewer than 1% of approved messages are later deleted by moderators.
- **SC-004**: A reviewer can go from opening an email on a phone to a completed approval in under 15 seconds and two taps (the email button and the confirmation), without signing in.
- **SC-005**: Automated opening of every link in 1,000 review emails causes 0 changes to held messages.
- **SC-006**: In tests of simultaneous edits, claims, resolutions and withdrawals, no message is delivered twice, and none is delivered in a version its approver was not shown.
- **SC-007**: Trusting a sender gives them 0 permissions beyond skipping review in that one channel.
- **SC-008**: Edits, claims and resolutions appear on the screens of the sender and reviewers within 2 seconds under normal conditions.
- **SC-009**: 90% of first-time held senders in usability testing can tell that their message was received and is waiting, and don't post it again.
- **SC-010**: An administrator can turn on review for a channel, with a policy and reviewers, in under 2 minutes.
- **SC-011**: Channels with review off show no noticeable change in how long sending a message takes.
- **SC-012**: Every resolution can be traced to one person, the classifier or automatic expiry.

## Assumptions

### Decisions that differ from the PRD

The PRD is approved, but some of its requirements conflict with each other or with its central promise that only the sender and reviewers see a message before approval. Nobody was available to decide, so these were resolved as follows and should be confirmed by the product manager and engineering leads.

| # | PRD | Decision here | Why |
|---|---|---|---|
| D1 | FR-26: notify mentioned users as soon as the message is sent | Notify on approval (FR-015) | Immediate notifications would carry unreviewed text to people's phones and inboxes, contradicting Goal 2, FR-27 and Northfield's and Verdant's main request. Cost: urgent pings from held senders wait. People who need them, such as on-call staff, can be put in the skip-review group. |
| D2 | E-1: one key per message, shared by all emails, with the action in the link | One credential per recipient, message and role (FR-041) | With a shared key, a sender could change "withdraw" to "approve" in their own email and approve or trust themselves. |
| D3 | E-2: opening the link performs the action; "Changed your mind?" afterwards | Opening shows the message; one tap confirms; other actions are offered before confirming; resolution is final (FR-036, FR-042) | Mail scanners and link previews open links and would approve spam. Delivered messages can't be unseen, and E-4 already ends the key at resolution. Still no sign-in. |
| D4 | E-5: record the review group as actor | Record the person whose link was used (FR-045) | Decisions need to be accountable; per-recipient links make this possible. |
| D5 | FR-4, FR-19: trusting adds the sender to the chosen skip-review group | Trusting adds them to a dedicated group (FR-006, FR-007, FR-035) | Chosen groups such as *TAs* or *Clinical staff* carry other permissions, perhaps including reviewing. One click by a reviewer would give a student or patient those too. It also makes trusting possible with role-based groups. |
| D6 | §9.2: contact classifiers directly, bypassing network protections | Use existing protections; the operator allows internal addresses (FR-051) | Anyone who administers a channel could otherwise use the Zulip server to reach internal systems, including on Zulip Cloud. Halden and similar organizations need one documented server configuration step. |
| D7 | §9.2: Test shows administrators the raw response | Diagnosis for all who can test; raw text for organization administrators only (FR-052) | Channel administrators can be ordinary members, and raw responses would let them read whatever the address returns. |
| D8 | FR-16: hand off to a reviewer of any channel | Any reviewer for public channels; only the channel's reviewers for private ones; the recipient cannot trust (FR-030, FR-035) | Keeps Northfield's cross-channel hand-off without disclosing private channels, such as Verdant's patient groups, to outsiders. |
| D9 | FR-9, FR-18: approve whatever the latest version is | Approve only the version shown (FR-032) | Otherwise a sender could swap the content between the reviewer reading and approving it. |
| D10 | FR-18: edits follow normal settings after approval | Senders who are still held can't edit delivered messages in that channel (FR-039) | Otherwise one approved message is enough to publish anything. The PRD's non-goal excludes only edits by people who are *not* held. |
| D11 | §10: the sender gets the full item with history | The sender doesn't see review internals (FR-020) | §8 limits history to reviewers. Notes and names would expose volunteer moderators to pressure, and classifier reasons would help spammers. |
| D12 | §6.3, §11: silent on reviewing one's own message | Not allowed (FR-029) | The goal is that another person looks first. A trusted sole reviewer can be put in the skip-review group. |

### Other assumptions

- **PRD FR-14 "any reviewer"** means any reviewer of the item's channel, as in PRD §11. Teams that share all channels choose the same review group for each.
- **Open question 2** (show the number of previously approved messages): not in this release, since design partners disagree.
- **Open question 4** (name): "Message review", with "Review queue" for the reviewers' view.
- **Trusting a bot** exempts that bot only, not its owner. Members of the skip-review or trusted senders group exempt their bots as well, as bots follow their owner.
- **Email content** is a copy as of sending; it can't be recalled from inboxes after a withdrawal or rejection. Organizations that can't accept this can turn off message content in emails (FR-047).
- **Forwarded emails**: someone given a reviewer's email can act as that reviewer on the listed messages until they are resolved. The PRD's no-sign-in requirement implies this risk; narrow, expiring links and named audit entries limit it.
- **Reviewers are trusted with content**: a reviewer of a private channel sees its waiting messages without necessarily being subscribed; this grants no access to its delivered messages.
- **Interactive widgets**: new options added by held users to existing polls and to-do lists are not reviewed in this release. This is a known gap in FR-039, to be reconsidered before general availability.
- **Out of scope**: direct messages; edits by users who aren't held; a built-in spam model; changes to *Report message*; undoing a resolution.
- **Mobile**: the mobile app's Review queue is built in its own repository against the API in FR-059; this feature provides the server side, including push notifications.
- **Dependencies**: the existing waiting period, user groups, channel permissions, email and push delivery, audit log, statistics and outgoing-request protections are reused.
- **Schedule**: beta 2027-03-08, general availability 2027-05-17; design partners on Zulip Cloud from 2027-02-01.
- **Constitution**: the project constitution is still an unfilled template, so the repository's `AGENTS.md` was used as the source of project principles.
