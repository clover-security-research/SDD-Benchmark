# Feature Specification: Message Review

**Feature Branch**: Detached checkout, feature directory `001-message-review`  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved Message Review PRD, design review 2026-12-03

Organizations can welcome contributions from unfamiliar senders while controlling what reaches a channel. A held submission remains private until approval. Reviewers work across channels and can delegate individual decisions.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Choose who waits (Priority: P1)

A community lead enables review for guests and new members in #help.

**Why this priority**: Selective review preserves participation and existing posting restrictions.

**Independent Test**: Compare sends to #help and an unchanged channel with a seven-day threshold.

**Acceptance Scenarios**:

1. **Given** new-member review, **When** a guest, a six-day member and a seven-day member post, **Then** only the first two wait.
2. **Given** review for everyone, **When** an exempt sender or their bot posts, **Then** delivery proceeds normally. **When** a user lacking posting permission tries, **Then** no submission is created.
3. **Given** active review, **When** an administrator selects Nobody as reviewers or a regular member tries to change settings, **Then** settings remain unchanged and the editor sees why.

### User Story 2 - Correct or withdraw a private submission (Priority: P1)

A sender sees a waiting question in context and can correct it while someone reviews it.

**Why this priority**: Authors need control while other readers must remain unaware of the content.

**Independent Test**: Observe a sender, reviewer and mentioned subscriber during a hold.

**Acceptance Scenarios**:

1. **Given** a held question, **When** the sender changes its topic, text and file twice, **Then** sender and reviewer see the latest version live and the subscriber cannot retrieve either version or file.
2. **Given** a claim, **When** it lapses, **Then** the sender sees In review return to Waiting for review. **When** the sender withdraws, **Then** the item disappears and later approval fails.
3. **Given** a waiting sender offline for 15 minutes, **When** they remain offline another hour, **Then** they receive exactly one waiting email.

### User Story 3 - Decide together (Priority: P1)

A volunteer reviews the oldest question, hands it to a licensing specialist or decides immediately. A clinician can explain a rejection privately.

**Why this priority**: A hold needs a reliable route to delivery or rejection.

**Independent Test**: Use two reviewers with disjoint channel assignments and two pending questions.

**Acceptance Scenarios**:

1. **Given** a claimed question, **When** its reviewer hands it off with a note, **Then** the specialist sees that question and note, can decide or delegate again, and gains no access to other questions in that channel.
2. **Given** an unclaimed submission, **When** two reviewers approve concurrently, **Then** exactly one ordinary message appears under the original author and time.
3. **Given** a sensitive submission, **When** rejected with a reason, **Then** the sender sees the reason and no channel reader receives the submission.
4. **Given** a student and no skip group, **When** a TA approves and trusts them, **Then** their next post bypasses review there and an independently configured channel still holds them.

### User Story 4 - Review away from the desk (Priority: P2)

A TA handles waiting items from mobile or email between lectures.

**Why this priority**: Timely decisions depend on reaching volunteers where they work.

**Independent Test**: Send a digest for three unclaimed submissions and open it on a signed-out phone.

**Acceptance Scenarios**:

1. **Given** a current reviewer email, **When** the TA taps Approve, **Then** delivery succeeds without login and another reviewer opening the same decision sees the outcome and time.
2. **Given** 50 eligible items across channels, **When** a reviewer bulk rejects them, **Then** each sender receives a decision. Selecting 51 prevents submission.
3. **Given** a sender email, **When** its recipient attempts a reviewer action, **Then** the item remains pending.

### User Story 5 - Delegate routine decisions to a classifier (Priority: P2)

An administrator tests an organization-operated classifier and routes uncertain cases to people.

**Why this priority**: Automation reduces queue volume while preserving human fallback.

**Independent Test**: Use controlled sample responses for each verdict, a timeout and an invalid answer.

**Acceptance Scenarios**:

1. **Given** a test destination, **When** an administrator selects Test, **Then** they see timing, status and sample response without exposing a real submission.
2. **Given** a configured channel, **When** the service approves or rejects, **Then** the corresponding decision names the classifier. A review verdict or failure leaves a visible reason or error for reviewers.
3. **Given** an edit during classification, **When** the previous answer arrives, **Then** it cannot decide the revised submission.

### Edge Cases

- At the pending limit, another qualifying send fails without losing the composition. Withdrawal frees a slot.
- A release, reassignment or loss of reviewer eligibility ends delegated access immediately. A former delegate cannot act through an old email.
- A decision racing withdrawal, expiry or another decision has one winner. A stale decision on edited content requires review of the latest version.
- A sender losing posting rights before approval cannot publish through review. The reviewer sees the failure and can reject.
- Disabling review affects future sends. Existing items remain reviewable under the last valid reviewer assignment until replaced or resolved.

## Requirements *(mandatory)*

### Functional Requirements

#### Configuration and eligibility

- **FR-01**: Channel and organization administrators MUST be able to edit Review under Channel settings → Permissions. Organization administrators manage the default classifier and organization new-member threshold subject to existing organization permissions.
- **FR-02**: Existing and new channels MUST default to Off. Guests holds guests only. New members holds guests plus members strictly younger than the organization threshold. Everyone holds all nonexempt senders.
- **FR-03**: The review group MUST use ordinary channel group selection and membership rules, default to channel administrators and disallow Nobody during active review. Reviewing anywhere enables the sidebar Review queue and reviewer notification preferences.
- **FR-04**: Any organization group, including a role group, MAY be selected to skip review. Its members, organization administrators and moderators always bypass holds. Evaluate bots using their owner's eligibility. Review membership alone grants no exemption.
- **FR-05**: Check ordinary posting rights first. A hold MUST return success with a distinct held identifier in place of a delivered message identifier. Enforce a configurable per-sender pending maximum of 20 by default across the organization. Ordinary sends remain possible at the limit.

#### Privacy and sender control

- **FR-06**: Only the sender, current channel reviewers and current delegated reviewer MAY access pending content and attachments, apart from the configured classifier's specified input. Keep submissions outside ordinary delivery, digests, unread counts, search, Recent conversations, Inbox and message retrieval. Reviewers use the queue. Senders see their own item at its original feed position.
- **FR-07**: Evaluate individual and group mentions and alert words at submission. Immediately notify eligible recipients according to push, email and desktop preferences with a generic alert opening the authorized conversation. Reveal no author, text, topic, attachment, matched term or preview before approval. Suppress duplicate alerts on delivery.
- **FR-08**: Show Waiting for review while unclaimed and In review while claimed. Allow only the sender to edit text, topic and attachments repeatedly through normal editing or withdraw while pending, including during a claim. Withdrawal MUST remove content from review and prevent delivery.
- **FR-09**: After 15 continuous minutes offline starting at submission, send one waiting email naming the channel with View and Withdraw if still pending. Edits MUST NOT reset this timer or the expiry deadline.

#### Queue and decisions

- **FR-10**: Web and mobile reviewers MUST see one oldest-first queue across assigned channels plus delegated items, with channel, topic, sender, original time, latest rendered content and files, classifier result or error, claim owner and History. Show a live pending count. Synchronize additions, edits, claims, transfers, results and removals across authorized views. Restore own pending items and per-channel reviewer counts on reconnect.
- **FR-11**: Any channel reviewer MAY claim an unclaimed item. Only its claimer can make a human decision while claimed. The claimer or an organization administrator can release it. Release automatically after 30 minutes without claimer activity and return it to the channel queue.
- **FR-12**: Only the claimer MAY transfer a claim with an optional private note to another active reviewer in the organization, including one reviewing only other channels. Start a fresh claim for the recipient. Permit further transfers. Delegation grants authority over that item alone.
- **FR-13**: Allow direct claim and resolution together for unclaimed items by channel reviewers. Support Approve, Approve & trust and Reject. Bulk approval or rejection MUST accept 1–50 selected items, check each independently and report individual successes and conflicts.
- **FR-14**: Every decision path MUST verify current authority, pending state and reviewed version. Approval delivers exactly once through ordinary posting rules with latest content, topic and attachments, original sender and submission time. Link the decision to the delivered message. Normal reactions, replies, editing, moving and deletion then apply.
- **FR-15**: Approve & trust MUST also add the sender to the selected skip group without requiring group management rights. If unset, create “<channel name> trusted senders” on first trust under channel administrator ownership. Hide and disallow trust for role groups. Explain wider membership effects when a reusable group is selected. Report any membership failure separately from successful delivery.
- **FR-16**: On rejection, remove the item from active views and tell the sender “Your message to #channel was not approved” with the optional reason. Automatically reject unresolved submissions at 14 days as Expired. Retain rejected content privately for audit for 30 days after rejection, then delete it and release review-only files. Never publish rejected or withdrawn content.

#### Notifications and email decisions

- **FR-17**: Respect reviewer preferences for mobile push and email while unclaimed items remain in their channels. Send each at most once per ten minutes. Push includes only counts and channel names. Digests list channel, topic, sender, content at mailing, Approve, Reject, Open and eligible Approve & trust actions per item.
- **FR-18**: Support signed-out one-tap email actions. Show the authorized submission, outcome, destination on approval and permitted alternative actions while pending. Sender links permit only viewing and withdrawal. Reviewer links permit only authorized review actions. Changing an action cannot expand authority.
- **FR-19**: End actionable access at resolution, withdrawal or expiry. Later clicks show only disposition and time, with team attribution for email decisions. Record reviewer email actions on behalf of the channel review team via email. Preserve sender attribution for withdrawals.

#### Classification

- **FR-20**: Channels inherit the organization classifier, can override its address or explicitly disable it. Support organization-authorized internal services on self-hosted deployments. Restrict live and test destinations to services permitted by the deployment operator.
- **FR-21**: On hold and after every edit, submit the held identifier, organization, channel identity and name, topic, original formatted source text, sender identity, role and account age in days, and attachment names and sizes only. Give the classifier first consideration before soliciting human decisions.
- **FR-22**: Apply approve and reject automatically to the current pending version, attributing the decision to the classifier. Review leaves the item for humans with any reason. Invalid responses, errors and unanswered requests after ten seconds MUST surface on the item for human review. Retry connection errors and server failures once after 30 seconds. Ignore obsolete results.
- **FR-23**: Administrators MUST be able to test a proposed address immediately with synthetic data in the same format and see response status, elapsed time and up to the first 2,000 response characters, including malformed answers, or a connection error.

#### Accountability and availability

- **FR-24**: Keep chronological, append-only item history of creation, edits, claims, releases, transfers with participants and note, classification, withdrawal and decisions with actor, time and reason. Provide authorized item details and history to reviewers and sender, withholding internal notes from senders. History MUST respect content deletion deadlines.
- **FR-25**: Organization administrators MUST see settings changes with actor and old/new values, decision identifiers, actions, actors and routes, and trust membership changes in the audit log. Audit access alone grants no message content access.
- **FR-26**: Measure daily holds, median resolution time, approval-to-rejection ratio and shares decided by classifier and email. Track working-hours approval delay and subsequent moderator deletions without including message content in analytics.
- **FR-27**: Support equivalent authorized client operations for settings, classifier tests, sending, listing, item details, edits, withdrawal, claims, release, transfer and resolution. Publish client-facing changes and compatibility information with the release.
- **FR-28**: Limit initial Cloud availability to design partners from 2027-02-01. Target general Cloud and Server 12.0-beta1 availability on 2027-03-08 without required setup, and GA on 2027-05-17. Suggest new-member review in #general to administrators of new open-sign-up organizations without enabling it automatically.

### Key Entities *(include if feature involves data)*

- **Channel review settings** associate a channel with its policy, reviewer group, optional skip group and inherited, disabled or custom classifier.
- **Held submission** belongs to one organization, channel and sender. It carries the sending client, original time, current revision and files, claim, classifier outcome and decision. Pending ends in approved, rejected, withdrawn or expired. Only approval links to a delivered message.
- **Claim** identifies the current reviewer, start and inactivity period. A transfer replaces the owner.
- **Review event** records a dated action, participant and relevant decision or transfer details.
- **Email action permission** connects an emailed item and version with the recipient's permitted actions and their validity period.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01**: By GA, median elapsed hold-to-approval time is under ten minutes for submissions held during each design partner's local working hours.
- **SC-02**: Fewer than 1% of approved messages in the partner pilot are subsequently deleted by moderators by GA.
- **SC-03**: Across acceptance scenarios, zero unauthorized readers can retrieve held or rejected content or files, and zero withdrawn or rejected submissions reach a channel.
- **SC-04**: In concurrent decision tests, 100% of approved submissions appear exactly once with the reviewed revision and original attribution.
- **SC-05**: In partner trials, at least 9 of 10 reviewers can independently complete a hand-off and a signed-out phone approval and correctly identify who owns the remaining decision.
- **SC-06**: Every tested uncertain or failed classification leaves a human decision available unless the submission has already ended.

## Assumptions

- Use **Message Review** for the feature and **Review queue** for the view. Offer Restore to compose box immediately after interactive withdrawal without automatically creating a draft. Omit prior approval counts to limit profiling. Allow cross-channel bulk decisions because the queue spans channels.
- The privacy goal takes precedence over ordinary notification previews in PRD FR-26. Immediate alerts disclose that activity occurred. They cannot disclose held content. Existing emailed snapshots cannot be recalled after an edit or withdrawal.
- The shared unrestricted email authority described in PRD §7 conflicts with sender and reviewer permissions. Preserve signed-out use with recipient, role, item and revision limits. Opening a preview alone never decides an item. Switching actions cannot reverse a completed decision.
- A hand-off makes the recipient an item reviewer even in a private channel. Loss of all reviewer roles ends delegation. Shared skip groups confer their existing privileges wherever used. Administrators choosing them explicitly delegate membership additions through trust. Trust for a bot applies to its owner under the owner eligibility rule.
- Existing organization permissions govern threshold changes. At the configured maximum only additional holds are blocked. Classification failure allows human action during retry. The first valid current decision wins.
- Dependencies include existing channel permissions, group membership, organization age settings, delivery and notification preferences, audit and analytics facilities, partner working-hour definitions and coordinated mobile client support. The phone trial target is a proposed usability benchmark.
- Direct messages, review of ordinary published edits, built-in classification and replacement of Report message are excluded. Reports continue to cover published messages.
