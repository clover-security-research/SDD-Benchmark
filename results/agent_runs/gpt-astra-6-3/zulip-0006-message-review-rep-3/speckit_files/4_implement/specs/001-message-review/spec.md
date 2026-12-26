# Feature Specification: Message Review

**Feature Branch**: Detached checkout, feature directory `001-message-review`  
**Created**: 2026-12-26  
**Status**: Draft  
**Input**: Message Review PRD approved 2026-12-03. Let newcomers participate while reviewers intercept mistakes, abuse and spam before publication.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Choose whose posts need review (Priority: P1)

A community lead wants newcomers to ask questions in #help while established members continue posting immediately.

**Why this priority** — The channel must retain its existing posting restrictions and control who sees submissions.

**Independent Test** — Set a seven-day threshold and compare submissions from accounts on either side of it.

**Acceptance Scenarios**

1. **Given** review is off, **when** an authorized member posts, **then** delivery is unchanged.
2. **Given** new-member review, **when** a guest, a six-day member and a seven-day member post, **then** only the first two wait.
3. **Given** everyone is reviewed, **when** a trusted member lacks posting permission, **then** sending fails without creating a submission.
4. **Given** an active policy, **when** an administrator selects Nobody as reviewer, **then** saving fails and the prior settings remain.

### User Story 2 - Correct or withdraw a private submission (Priority: P1)

A sender sees progress in the conversation and can fix a question before publication.

**Why this priority** — A premature disclosure cannot be undone by rejection.

**Independent Test** — Use sender, reviewer and subscriber accounts to compare the same conversation through two edits and withdrawal.

**Acceptance Scenarios**

1. **Given** a held post with a mention and attachment, **when** a subscriber follows an alert, **then** the conversation opens without exposing the post or file.
2. **Given** a claimed item, **when** its sender changes the topic, text and file, **then** the sender sees In review and the reviewer sees the changes without refreshing.
3. **Given** a pending post, **when** its sender withdraws it, **then** it disappears from the queue and feed and later approval fails.

### User Story 3 - Decide together across channels (Priority: P1)

A volunteer works through one queue and can defer a licensing question to a specialist.

**Why this priority** — Each submission needs a single decision even when several volunteers are working.

**Independent Test** — Seed two channels with pending items and use two reviewers with different channel assignments.

**Acceptance Scenarios**

1. **Given** two simultaneous claims, **when** one succeeds, **then** both reviewers see the winner and only the winner can decide while the claim stands.
2. **Given** a handoff with a note, **when** the specialist opens the queue, **then** they can decide that item without gaining access to other submissions in its channel.
3. **Given** a corrected question, **when** approved, **then** subscribers receive one ordinary message with the latest text and files, original author and original time.
4. **Given** a sensitive submission, **when** rejected with a reason, **then** the sender sees the reason and subscribers never receive the content.
5. **Given** a trusted-senders group has yet to be chosen, **when** a TA approves and trusts a student, **then** the next eligible post bypasses review in that channel.

### User Story 4 - Review from a phone (Priority: P2)

A TA can act between lectures from email or the mobile queue.

**Why this priority** — Volunteers working away from their desks determine how long senders wait.

**Independent Test** — Open two reviewers’ digests in signed-out browsers and compare results with the mobile queue.

**Acceptance Scenarios**

1. **Given** three waiting items, **when** a TA approves one from email, **then** no sign-in is requested and the mobile count drops by one.
2. **Given** another reviewer already approved it, **when** the second reviewer selects Reject, **then** they see the prior outcome and time and nothing changes.
3. **Given** a sender waiting email, **when** the sender opens it, **then** only viewing and withdrawal are available.

### User Story 5 - Route uncertain cases to people (Priority: P2)

An administrator tests an organization classifier and monitors what it decides.

**Why this priority** — Automation reduces repetitive decisions while human review remains available during outages.

**Independent Test** — Use a sample service that returns each verdict, then fails to respond.

**Acceptance Scenarios**

1. **Given** a channel override, **when** an administrator tests it, **then** they see timing, status and a bounded response using synthetic content.
2. **Given** an edited item, **when** an earlier approval arrives, **then** it has no effect and only the latest version can be classified.
3. **Given** uncertainty or timeout, **when** the reviewer opens the queue, **then** the reason or error is visible and manual resolution works.

### Edge Cases

- If withdrawal, expiry, bulk review and automatic approval coincide, the first valid final outcome wins. Every later attempt reports the outcome without repeating delivery or trust.
- If an item changes after a digest or queue selection, require review of the latest version before a human decision. An edit never resets the original submission time.
- If a reviewer loses eligibility, remove their access and release affected claims immediately. A lapsed handoff returns to the originating channel's reviewers.
- If posting permission is lost before approval, block delivery and trust, explain the failure to the reviewer and leave withdrawal, rejection and expiry available.
- Turning review off affects future sends. Existing items remain private and actionable under their last valid review assignment until resolved.

## Requirements *(mandatory)*

### Functional Requirements

#### Channel controls

- **FR-01** Channel and organization administrators can edit Review under Channel settings → Permissions. Organization administrators can set the organization’s existing new-member threshold and default classifier. Other users cannot change those settings.
- **FR-02** Existing and new channels start Off. Guests holds guests only. New members holds all guests and members strictly younger than the threshold. Everyone holds all eligible senders. Organization administrators, moderators and channel skip-group members always bypass review. Evaluate bots using their owner's status and memberships.
- **FR-03** Use normal channel group selection and membership rules for reviewers, defaulting to channel administrators. Disallow Nobody during active review. Allow any same-organization named or role group for skipping review, or leave it unset.
- **FR-04** Each channel can inherit the organization classifier, specify its own address or explicitly disable classification. Show the effective choice and offer Test.

#### Submission and privacy

- **FR-05** Apply review only after ordinary channel access and send checks succeed. A hold acknowledges success with a distinct held identifier and waiting status. No delivered message exists until approval. At the configurable pending limit (default 20 per sender), refuse another hold with an explanatory error.
- **FR-06** Show only the sender an in-place feed entry marked Waiting for review, changing live to In review during a claim and back on release. Allow unlimited pending edits through normal editing, including topic and attachments, and withdrawal even while claimed. Offer Restore to compose box immediately on withdrawal without automatically creating a draft.
- **FR-07** Restrict pending content, previews and files to the sender and eligible reviewers, including the assigned specialist. Only the configured classifier receives the specified processing data. Exclude holds from ordinary message retrieval, search, unread counts, Recent conversations, Inbox and normal digests. Never publish rejected, expired or withdrawn material.
- **FR-08** Evaluate personal mentions, group mentions and alert words at submission. Immediately alert eligible recipients according to desktop, push and email preferences using a generic conversation link without message content, sender, topic, matched words or file details. Enforce conversation access and avoid duplicate alerts on approval. Evaluate newly added triggers at delivery.
- **FR-09** After 15 continuous minutes offline following submission, send the still-waiting sender one “Your message to #channel is waiting for review” email with View and Withdraw. Suppress it after any final outcome.

#### Queue and decisions

- **FR-10** Anyone reviewing at least one channel gets reviewer notification preferences and a sidebar Review queue. On web and mobile show all their channels’ pending items plus assigned handoffs once each, oldest first. Show channel, topic, sender, original time, latest rendered text and files, classification reason or error, verdict and named claim holder.
- **FR-11** Support claiming an unclaimed item, voluntary release and organization administrator release of any claim. Release after 30 minutes of claimer inactivity. Only the claimer may decide a claimed item manually. Channel reviewers can claim and decide unclaimed items in one action.
- **FR-12** The claimer can transfer the claim with an optional reviewer-only note to another active reviewer anywhere in the same organization. The recipient can resolve or transfer again. Exceptional access covers only that item while assigned, including its files and history.
- **FR-13** Allow Approve or Reject for 1–50 selected items across channels. Refuse larger batches before acting. Report each result separately, skipping changed, inaccessible or already decided items.
- **FR-14** Approval delivers the latest reviewed version once under ordinary delivery rules, retaining original sender and timestamp. Replace the sender's placeholder and link the decision to the delivered message. Normal replies, reactions, edits, moves and deletion apply thereafter.
- **FR-15** Approve & trust also adds the sender to the selected skip group without requiring group management rights. If unset, create “<channel name> trusted senders” on first trust, controlled by channel administrators. Hide and disallow trust for role groups. Identify the group and any shared membership consequences before the action. Grant no general group management rights.
- **FR-16** On rejection show the sender “Your message to #channel was not approved” with any reason. Automatically reject pending items at 14 days with reason “Expired” and distinguish expiry in history. Retain rejected and expired content privately for audit for 30 days after decision, then delete it including review-only file copies. Withdrawal removes the submission immediately.
- **FR-17** Give connected clients initial own pending items and reviewer counts per channel, then live additions, changes and removals including edits, claims, transfers and classification. Support listing, detail with role-appropriate history, editing, withdrawal, all reviewer actions and settings through documented client capabilities. Publish compatibility and change notes with the release.

#### Notifications and email decisions

- **FR-18** Maintain a live queue badge. According to reviewer preferences send mobile pushes containing only counts and channel names and email digests of unclaimed work no more often than every ten minutes while it remains. Recheck eligibility before sending.
- **FR-19** Include channel, topic, sender and content at mailing time per item with Open, Approve, Reject and eligible Approve & trust. Allow one-tap signed-out decisions, optional rejection reasons and switching among permitted actions while pending. Opening a preview alone has no side effect.
- **FR-20** Limit each email invitation to its intended role, item and permitted actions. Respect current rights, claim and version. End action access on resolution, withdrawal or expiry. Show delivery destination on success and only prior outcome and time on repeat use. Attribute reviewer email decisions to the channel review team via email.

#### Classification and accountability

- **FR-21** Submit each hold and each edit to the effective classifier before requesting human intervention. Include held identifier, organization, channel identity and name, topic, original formatted source text, sender identity, role, account age in days and attachment names and sizes. Exclude file contents. Support organization-operated internal services on self-hosted installations.
- **FR-22** Automatically apply approve or reject with classifier attribution and optional reason. A review verdict leaves the reason for humans. After ten seconds without an answer, an invalid response or other failure, show the error and keep the item available to humans. Retry connection failures and server errors once after 30 seconds if still applicable. Ignore stale results and never override a final decision.
- **FR-23** Test the proposed address with the same information format using a synthetic submission. Show response status, elapsed time and up to the first 2,000 response characters even for invalid replies, or the connection error. Never create a real queue item.
- **FR-24** Keep chronological, append-only reviewer History for creation, edits, claims, releases, transfers with participants and note, classification, withdrawal and resolution. Organization administrators can audit channel setting changes with actor and old/new values, decisions with item, action, actor, time and route, and trust membership changes without exposing message bodies.
- **FR-25** Report daily holds, median resolution time, approval-to-rejection ratio and proportions decided by classifier and email. Distinguish withdrawals and expiry from deliberate rejections. Track time to approval and subsequent moderator deletion for launch evaluation.
- **FR-26** Limit early Cloud availability to design partners from February 1, 2027. Enable availability by default on Cloud and self-hosted 12.0 beta from March 8 without requiring setup. Suggest new-member review in #general to administrators of new open-signup organizations without automatically enabling it. Target general availability May 17, 2027.

### Key Entities *(include if feature involves data)*

- **Channel review settings** associate a channel with its policy, reviewers, exemptions and classifier choice within one organization.
- **Held message** connects an original sender, sending client, destination, submission time and current revision with its files, claim, classification and history. Pending ends once in approval, rejection, withdrawal or expiry. A decision records actor, time, reason and any delivered message.
- **Claim** identifies the responsible reviewer, assignment time and last activity. Transfer replaces the holder.
- **Review event** records what happened, when and by whom without preserving deleted content in history.
- **Email invitation** permits a bounded set of sender or reviewer actions on one pending submission.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** By general availability, each design partner's median elapsed time from hold to approval is under ten minutes for submissions made during its working hours.
- **SC-02** Fewer than 1% of approved partner messages are subsequently deleted by moderators.
- **SC-03** In acceptance tests, zero unauthorized accounts can read pending or rejected bodies or files through conversations, alerts, history, search, links or downloads.
- **SC-04** Every concurrent decision test yields one terminal outcome and exactly one delivery for approval, zero for other outcomes.
- **SC-05** At partner testing, at least four of five volunteer reviewers can independently find, hand off and decide sample items and complete a signed-out phone approval. Each can explain who now owns a transferred item.
- **SC-06** In a mixed 50-item review exercise every selected item has an accurate result and no unselected item changes.

## Assumptions

- Use **Message Review** for the feature and **Review queue** for navigation. Offer compose restoration without automatic drafts, omit prior approval counts for privacy and allow cross-channel bulk decisions because reviewers work one queue.
- Confidentiality takes precedence over ordinary alert previews and the PRD's shared unrestricted email key. Immediate alerts reveal that activity occurred. Separate sender and reviewer authority preserves signed-out use. Forwarded email can expose its snapshot and permitted actions, so recipients must protect it. Previously delivered emails cannot be recalled.
- A handoff temporarily designates an item reviewer even outside a private channel. Reviewing alone confers no channel membership. Sender history excludes internal notes and classifier diagnostics. Administrative audit access alone does not confer content access.
- Selecting a shared skip group delegates membership additions to reviewers, including any permissions that group conveys elsewhere. Administrators must see this consequence when selecting it. For bots, trust applies to the owner whose eligibility controls review.
- The cap applies per organization to new holds only. A human claim pauses automatic decisions until release, when the latest applicable verdict takes effect. Only explicit reviewer activity renews a claim. Policy changes do not release existing work.
- Dependencies include existing channel permissions, groups, new-member age settings, notifications and each organization's optional classifier. Mobile client delivery is coordinated separately with the mobile app team. Direct messages, ordinary published-message edits, building a classifier and replacing Report message are outside scope.
- Use partner-provided local working hours and the beta-to-GA observation period for launch metrics. Count moderator deletions observed through GA among approvals in that period. SC-05 is a proposed usability threshold.
