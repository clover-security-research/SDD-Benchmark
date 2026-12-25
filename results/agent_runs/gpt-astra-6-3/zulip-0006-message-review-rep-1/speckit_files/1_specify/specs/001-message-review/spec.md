# Feature Specification: Message Review

**Feature Branch**: Detached checkout, feature directory `001-message-review`  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved Message Review PRD, design review 2026-12-03. Let people contribute to channels while reviewers screen selected posts before publication.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a channel to newcomers (Priority: P1)

A community lead wants new arrivals to ask questions without exposing subscribers to unreviewed posts.

**Why this priority**: Selective review preserves participation and existing posting restrictions.

**Independent Test**: Configure a seven-day waiting period and compare two channels using accounts of different ages and roles.

**Acceptance Scenarios**:

1. **Given** review for new members in #help, **When** a guest, a six-day member and a seven-day member post, **Then** only the last post appears immediately.
2. **Given** a trusted newcomer, **When** they post where allowed and where posting is forbidden, **Then** the first post goes through immediately and the second fails without entering review.
3. **Given** review is off, **When** an administrator enables it with nobody allowed to review, **Then** the change fails and prior settings remain.

### User Story 2 - Correct or withdraw a private submission (Priority: P1)

A sender can follow progress and correct mistakes without resubmitting.

**Why this priority**: A mistaken post must stay private throughout review.

**Independent Test**: Observe a sender, reviewer and subscriber in separate sessions while editing and withdrawing a submission.

**Acceptance Scenarios**:

1. **Given** a waiting post, **When** a reviewer claims and releases it, **Then** the sender sees Waiting for review, In review and Waiting for review in sequence.
2. **Given** a claimed post, **When** its sender changes topic, text and files twice, **Then** the reviewer sees the latest version live and the subscriber cannot retrieve either version or its files.
3. **Given** a waiting post, **When** withdrawn, **Then** it disappears from the feed and queue and subsequent approval cannot deliver it.

### User Story 3 - Decide as a team (Priority: P1)

A volunteer works across channels on web or mobile, referring specialist questions to a colleague.

**Why this priority**: Shared ownership must produce a single decision.

**Independent Test**: Give two volunteers different channel assignments and route one of two waiting posts between them.

**Acceptance Scenarios**:

1. **Given** a claimed item, **When** handed off with a note, **Then** the recipient sees the assigned item and note, gains no access to the other post and can approve or hand it on.
2. **Given** two reviewers acting on an unclaimed item, **When** both approve, **Then** one ordinary post appears under the original author and time and the other reviewer sees the outcome.
3. **Given** a clinical reviewer rejects with a reason, **When** the sender returns, **Then** they see the reason and other patients cannot see the post.

### User Story 4 - Decide from email and trust a sender (Priority: P2)

A teaching assistant approves a student's work from a phone and exempts future contributions.

**Why this priority**: Volunteers can clear recurring work between classes.

**Independent Test**: Use a reviewer digest and sender reminder in signed-out mobile browsers.

**Acceptance Scenarios**:

1. **Given** an unchanged waiting post and no skip group, **When** the assistant chooses Approve & trust, **Then** it publishes once, the student joins the new trusted group and their next permitted post bypasses review.
2. **Given** a sender reminder, **When** opened, **Then** the sender can view or withdraw and cannot perform reviewer actions.
3. **Given** a completed decision, **When** another recipient acts, **Then** they see the decision and time without changing it.

### User Story 5 - Route uncertain posts to people (Priority: P2)

An administrator tests the organization's classifier and reviewers handle exceptions.

**Why this priority**: Automation reduces workload while preserving human review during outages.

**Independent Test**: Test a sample, then submit posts producing each verdict, a timeout and a late result after an edit.

**Acceptance Scenarios**:

1. **Given** an inherited classifier, **When** it approves or rejects, **Then** the corresponding decision occurs automatically with classifier attribution.
2. **Given** uncertainty or timeout, **When** a reviewer opens the queue, **Then** the reason or error accompanies the actionable item.
3. **Given** a revised submission, **When** approval arrives for the previous version, **Then** the revision remains unpublished pending its own decision.

### Edge Cases

- At the pending limit, simultaneous submissions cannot exceed the cap. Withdrawal frees a place.
- A claim lapses after inactivity even if the sender edits. A former delegate loses item access unless independently entitled.
- An edit, withdrawal, expiry or competing decision invalidates outstanding decisions for the earlier state. A stale selection reports each skipped item.
- Removing review or changing a sender's age never silently publishes waiting items. Losing permission to post blocks approval and explains the failure to the reviewer.
- An alert recipient opening a conversation before approval sees only normally visible messages. Rejection never reveals the missing content.

## Requirements *(mandatory)*

### Functional Requirements

#### Policy and access

- **FR-01** Channel and organization administrators alone can change Review under Channel settings → Permissions. Organization administrators set the default classifier and use the existing organization waiting period for new membership, respecting its existing management permissions.
- **FR-02** After ordinary posting checks, apply Off (default for all channels), Guests, New members (guests plus members younger than the threshold), or Everyone. Exempt organization administrators, moderators and skip-group members. Evaluate bots by their owner's status and exemptions.
- **FR-03** Use the usual channel permission group picker for reviewers, defaulting to channel administrators. Disallow Nobody while enabled. Allow any organization named or role group as the optional skip group.
- **FR-04** Only the sender, current channel reviewers and current delegated reviewer may see held content and associated files within Zulip. Administrative configuration, audit or release rights alone confer no content access. Restrict all assignments and data to one organization.
- **FR-05** Enforce a configurable per-sender pending limit of 20 by default. Explain refusal of additional holds without affecting ordinary sends.

#### Sending and visibility

- **FR-06** Report a successful hold with a distinct tracking identifier instead of a published message identifier. Show only the sender a placeholder with their post at its original feed position and the claim-dependent labels in Story 2.
- **FR-07** Let only the sender repeatedly edit text, topic and attachments through ordinary editing controls or withdraw while pending, including during a claim. Remove withdrawn content from review immediately.
- **FR-08** Exclude held posts from ordinary message retrieval, unread counts, search, Recent conversations, Inbox and ordinary digests. Keep the sender's own pending list and reviewer queue available across devices and reconnects.
- **FR-09** Evaluate personal and group mentions and alert words at submission. Immediately alert eligible recipients according to desktop, email and push preferences with a generic conversation link only. Reveal no author, topic, text, matched term or files. Avoid duplicate alerts on publication.
- **FR-10** After 15 continuous minutes offline following submission, send the still-waiting sender one “Your message to #channel is waiting for review” email with View and Withdraw.

#### Queue and decisions

- **FR-11** Anyone reviewing at least one channel gets a Review queue sidebar entry, live badge and reviewer notification settings. On web and mobile show all their channels' pending items and delegated items once each, oldest first, with per-channel counts.
- **FR-12** Show channel, topic, sender, original time, latest rendered text and attachments, classifier result or error, reason and claim owner. Update affected viewers live on creation, edits, claims, transfers, classification and removal, keeping review notes private to reviewers.
- **FR-13** A channel reviewer can claim an unclaimed item. Only its holder can decide or transfer a claimed item. The holder or an organization administrator can release it. Release automatically after 30 minutes without holder activity.
- **FR-14** A holder can transfer responsibility with an optional note to another active reviewer anywhere in the organization. Transfer the claim immediately, restart its clock and allow onward transfer. End delegated rights on release, reassignment, loss of reviewer status or closure.
- **FR-15** Allow direct claim and decision together on unclaimed items. Allow bulk approval or rejection of 1–50 selected items, checking each individually and reporting outcomes. Reject larger selections before acting.
- **FR-16** Approve exactly once using the latest reviewed topic, text and files, original sender and send time. Apply ordinary delivery, notification and subsequent reaction, reply, edit, move and deletion rules. Require renewed review after intervening edits.
- **FR-17** Approve & trust also adds the sender to the configured skip group without requiring group management rights. If unset, create “<channel name> trusted senders” on first trust under channel administrator ownership. Hide and disallow trust for system groups. Show the target group and warn when shared membership affects other permissions. Never grant trust after failed approval.
- **FR-18** Reject removes the item and tells the sender “Your message to #channel was not approved” with any optional reason. Automatically reject after 14 days from submission with reason “Expired”. Retain rejected content only for restricted audit for 30 days from rejection, then delete it.
- **FR-19** Show reviewers an append-only History covering creation, edits, claims, releases, transfers with participants and note, classification, withdrawal and resolution with actor and time. Give senders their own history excluding internal notes and classifier diagnostics.

#### Notifications and email decisions

- **FR-20** While unclaimed items remain, respect reviewer preferences for push counts by channel and email digests no more often than every ten minutes. Push contains only counts and channel names. Digest entries show channel, topic, sender, content at mailing, Approve, Reject, Open and eligible Approve & trust.
- **FR-21** Support one-tap signed-out actions from phone email for the intended role and item. Show the current post and outcome with destination on approval. Allow switching among permitted actions while pending. Honor current claims and permissions. Automated email previews must never decide an item.
- **FR-22** Only the first valid decision takes effect. End action rights on withdrawal, resolution or expiry. Later attempts show status and time only. Attribute email decisions to the channel review team via email and sender withdrawals to the sender.

#### Classification

- **FR-23** Allow inheritance, channel override or explicit disablement. Support organization-authorized internal services on self-hosted deployments. Test with synthetic content using the same inputs and show status, elapsed time and first 2,000 response characters even for unreadable verdicts.
- **FR-24** On hold and every edit, ask the configured service first, supplying submission identifier, organization, channel identity and name, topic, original formatted source text, sender identity, role and account age in days, and file names and sizes only for attachments.
- **FR-25** Apply approve or reject automatically to the corresponding pending revision and record the service as actor. Review leaves the item for people with the supplied reason. Show errors and leave human review available after invalid responses or ten seconds without an answer. Retry connection failures and server errors once after 30 seconds. Ignore obsolete results and never override a human claim or decision.

#### Availability and measurement

- **FR-26** Give connected clients equivalent role-limited listing, detail, history, editing, withdrawal, queue actions, settings, testing and live updates. Document changed sending behavior, initial pending items and counts, and compatibility in public client documentation and the change history.
- **FR-27** Record settings changes with actor and previous and new values, resolutions with item, action, actor and route, and trust membership changes in organization audit records. Report daily holds, median resolution time, approval to rejection ratio and shares decided by classifier and email.
- **FR-28** Limit early Cloud access to design partners from 2027-02-01. Target general beta availability on Cloud and Server 12.0-beta1 on 2027-03-08 without required server setup, and GA on 2027-05-17. Suggest new-member review in #general to administrators of new open-signup organizations without enabling it automatically.

### Key Entities

- **Channel review settings** connect a posting policy, reviewer group, optional skip group and classifier choice to one channel and its organization defaults.
- **Held message** belongs to one sender, sending client and channel. It carries original time, current submission, optional claim and classification, and a pending, approved, rejected, withdrawn or expired state. Approval links to one delivered post.
- **Claim and history** identify present responsibility and preserve dated actions, transfers and outcomes subject to retention limits.
- **Email action** associates a permitted decision or view with a waiting submission and ends when that authority ends.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** At GA, each design partner's median submission-to-approval time for posts held during local working hours is under ten minutes.
- **SC-02** Across partners, moderators subsequently delete fewer than 1% of approved posts during the measurement period.
- **SC-03** In all privacy scenarios, unrelated users receive zero held content or files, including for withdrawn, expired and rejected posts.
- **SC-04** In concurrent decision trials every approved item produces exactly one post and every other terminal outcome produces zero posts.
- **SC-05** At partner acceptance testing, a representative from each partner completes their primary workflow without assistance and confirms the outcome meets their need: volunteer hand-off, signed-out mobile trust, confidential rejection or classifier fallback.

## Assumptions

- Use **Message review** for the feature and **Review queue** for its workspace. Offer Restore to compose box immediately after interactive withdrawal without automatically creating a draft. Omit previous approval totals for privacy. Permit mixed-channel bulk decisions because reviewers work one queue.
- Privacy governs conflicting PRD instructions. Immediate alerts disclose only that a conversation needs attention. The explicitly configured classifier is an authorized processor. Cross-channel delegation grants access solely to the assigned submission.
- The PRD's shared email authority conflicts with sender-only withdrawal and reviewer-only approval. Separate those rights even when signed out. Switching actions ends at resolution. An edited email snapshot requires viewing the latest revision before deciding.
- Trust changes actual shared group membership, including other uses of that group. Choosing a writable skip group delegates this limited membership decision to reviewers. For bots, trust applies to the owner whose status determines review.
- Count all visible pending items in the badge and only unclaimed items in reminders. Existing holds retain their deadlines after policy changes. A delegated reviewer losing eligibility releases the claim.
- Use each partner's declared local working schedule, elapsed time from original submission and the 30 days preceding GA for both GA measures. Count moderator deletions observed by the cutoff among posts approved in that window.
- Depend on existing organization roles, posting permissions, group membership, notification preferences and compatible mobile clients. Direct messages, ordinary edits after publication, built-in classification and changes to Report message are outside scope.
