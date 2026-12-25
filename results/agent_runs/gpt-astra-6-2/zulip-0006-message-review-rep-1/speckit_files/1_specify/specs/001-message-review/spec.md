# Feature Specification: Message Review

**Feature Branch**: Detached checkout at `3ed5a54415`

**Created**: 2026-12-24

**Status**: Draft

**Input**: Message Review PRD, approved at design review on 2026-12-03.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Let a new member ask a question (Priority: P1)

A community lead enables review for new members in #help. A newcomer can submit a question, correct it while waiting and see when someone picks it up.

**Why this priority**: The community can keep posting open while controlling what reaches subscribers.

**Independent Test**: Use a new member, a reviewer and an ordinary subscriber in a channel with a seven-day waiting period.

**Acceptance Scenarios**:

1. **Given** a two-day-old member with posting permission, **when** they send a question, **then** they see it in place marked **Waiting for review** and the subscriber cannot retrieve its text or attachments.
2. **Given** the reviewer claims the question, **when** the sender corrects its topic and attachment, **then** the sender sees **In review** and the reviewer sees both corrections live.
3. **Given** the sender withdraws the question before approval, **when** the reviewer returns to the queue, **then** the item is gone and the subscriber has received no message.

### User Story 2 - Decide what the channel receives (Priority: P1)

A clinician reviews a patient's latest submission and either publishes it or privately explains why it was declined.

**Why this priority**: A decision must deliver the right version exactly once or keep it private.

**Independent Test**: Submit two patient messages, revise one, approve the revision and reject the other with a reason.

**Acceptance Scenarios**:

1. **Given** an edited submission, **when** approved, **then** subscribers see one ordinary message under the patient's name with its original submission time and latest topic, content and files.
2. **Given** a submission with a mention, **when** rejected, **then** the patient sees the reason and the mention recipient cannot read any rejected material in a notification or conversation.

### User Story 3 - Share work across channels (Priority: P2)

A volunteer works the oldest waiting item on their phone and hands a licensing question to a colleague with relevant expertise.

**Why this priority**: A shared queue and visible ownership let volunteers divide work across shifts.

**Independent Test**: Give two volunteers different review channels and hand off one of two items from a private channel.

**Acceptance Scenarios**:

1. **Given** both volunteers are online, **when** the claimer hands off the item with a note, **then** the recipient sees that item and note, can decide it or hand it on, and gains no access to the other item.
2. **Given** the recipient leaves the claim idle for 30 minutes, **when** it lapses, **then** channel reviewers see it as available, the recipient loses delegated access and the sender sees **Waiting for review** again.

### User Story 4 - Decide from email and recognize a trusted sender (Priority: P2)

A TA opens a digest on their phone and approves a student's contribution. They can also trust the student for future posts.

**Why this priority**: Volunteer reviewers can clear the queue between classes without signing in or asking a group administrator.

**Independent Test**: Deliver a digest to two TAs, open it on a signed-out phone, trust a student and have the student send again.

**Acceptance Scenarios**:

1. **Given** an unchanged, unclaimed item and an eligible trust group, **when** a TA chooses **Approve & trust**, **then** the message arrives once, membership is recorded and the next eligible post bypasses review.
2. **Given** the second TA opens the earlier email, **when** they try to reject the resolved item, **then** they see the recorded outcome and time. The decision stands.

### User Story 5 - Send uncertain cases to people (Priority: P3)

A platform engineer tests the organization's classifier before enabling it for a channel.

**Why this priority**: Classification reduces reviewer workload once human review works reliably.

**Independent Test**: Use a sample response for each verdict and a service that times out.

**Acceptance Scenarios**:

1. **Given** a sample test, **when** the service responds, **then** the administrator sees its status, elapsed time and response excerpt without changing a real message.
2. **Given** a held item, **when** the classifier approves or rejects, **then** the outcome identifies the classifier. When it requests review or fails, a human sees the reason or error and can act.

### Edge Cases

- Concurrent claims have one winner. Concurrent withdrawal, expiration, human and classifier decisions produce one final outcome. A losing action reports the current state.
- An edit invalidates decisions based on an earlier version, including delayed classifier results and email approvals. Reviewers can inspect and decide the current version.
- Losing reviewer eligibility removes access, including through stale notifications. Delegation ends on release, reassignment, lapse or resolution. Review access to an item never grants general access to a private channel.
- Exactly at the age threshold, an ordinary member has aged out of new-member review. Guests stay subject to that policy. Existing posting restrictions still apply to exempt senders.
- With 20 pending items at the default limit, a twenty-first hold fails without creating an item. Ordinary permitted sends still succeed. Resolving or withdrawing an item frees capacity.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Channel and organization administrators can edit the Review section in Channel settings → Permissions. All existing and new channels start with review off. Other users cannot change these settings.
- **FR-002** — Offer off, guests, new members (guests plus members younger than the organization's existing waiting period), and everyone. Organization administrators control the waiting period. Apply existing access and posting checks first. Exempt organization administrators, moderators and members of the configured skip-review group. Evaluate bots using their owner's standing.
- **FR-003** — Use the ordinary channel permission group picker for reviewers. Default to the channel's administrators. Refuse an active policy with the Nobody review group. The skip-review group may be any group in the organization, including a role group, or initially unset.
- **FR-004** — A held send succeeds with a held-item identifier and an explicit held indication in place of a delivered-message identifier. Show the pending item in the sender's feed at its original position. Allow unlimited edits to text, topic and attachments and withdrawal through the sender's usual workflow, including while claimed.
- **FR-005** — Keep held content and attachments available only to the sender, authorized item reviewers and the configured classifier. Exclude them from ordinary fetches, search, unread counts, Inbox, Recent conversations, digests and notification previews. The sender sees their own pending items on reconnect. Reviewers access other people's items through review surfaces.
- **FR-006** — Evaluate personal mentions, group mentions and alert words on submission. Send immediate content-free alerts via the recipient's enabled desktop, push and email channels, linking to the conversation. The message appears there only after approval. Suppress duplicate alerts for the same mention on delivery.
- **FR-007** — Anyone reviewing at least one channel sees the sidebar Review queue, live count and reviewer notification preferences. On web and mobile, list pending items across their review channels plus items delegated to them, oldest submission first. Show channel, topic, sender, original time, latest rendered content and attachments, classifier verdict or error and reason, and current claimer.
- **FR-008** — A channel reviewer can claim an available item or claim and decide it in one action. Only its claimer can decide a claimed item. The claimer may release it, and an organization administrator may release any claim. Release after 30 minutes without claimer activity. Update queue ownership and sender status live.
- **FR-009** — A claimer may transfer ownership with an optional note to any current reviewer in the same organization, including one outside the channel's review group. The recipient can view, resolve or transfer that item. Update both queues immediately.
- **FR-010** — Approve the current version with original sender and submission time. Normal delivery, notifications, reactions, replies, edits, moves and deletion rules then apply. Reviewers can bulk approve or reject up to 50 selected items. Apply authorization, ownership and version checks to every item and report each outcome.
- **FR-011** — Approve & trust delivers the item and adds its sender to the selected skip-review group in one decision, even when the reviewer cannot manage the group. If unset, create and select “<channel name> trusted senders” on first use, owned by channel administrators. Hide this action for role groups. Joining a reused group has that group's normal effects wherever it is used.
- **FR-012** — Reject privately informs the sender “Your message to #channel was not approved” with the optional reason. At 14 days from submission automatically reject pending items as “Expired”, including claimed items. Retain rejected content for authorized audit for 30 days after rejection, then delete it, including retained versions and attachments held solely for the item.
- **FR-013** — After 15 minutes offline following submission, email the sender once if the item is still pending, naming the channel and offering View and Withdraw. Per reviewer preferences send count-and-channel mobile pushes and email digests for unclaimed items in their channels, at most once per 10 minutes per notification type. Each digest lists channel, topic, sender and content at mailing time with Approve, Reject and Open, and offers trust when eligible.
- **FR-014** — Email recipients can view and take their permitted actions on a phone without signing in. Show the item while pending, the chosen outcome and destination after acting, and links to other permitted choices while undecided. Sender links allow view and withdrawal only. Reviewer links respect current review rights and claims. Once decided, links cease to authorize action or content access and show only the result and time. Attribute email decisions to the channel's review team via email.
- **FR-015** — Organization administrators can set a default classifier. Channel administrators can inherit it, select another service or disable it for their channel. For each submission and edit send the held identifier, organization, channel identifier and name, topic, Markdown text, sender identifier, role and account age in days, and attachment names and sizes. Apply approve or reject automatically to the matching pending version. Display review and its reason in the queue.
- **FR-016** — After 10 seconds without an answer, or on invalid results or service errors, retain the item for human review and display the error. Retry connection errors and server errors once after 30 seconds if the same version is still pending. An administrator can test a permitted destination with synthetic data and see status, elapsed time and up to the first 2,000 response characters as plain text. Self-hosted organizations can use an operator-authorized internal service. The same destination restrictions apply to live and test requests.
- **FR-017** — Provide equivalent sending, pending-item retrieval, detail/history, editing, withdrawal, claim, release, hand-off, decision and configuration capabilities to supported clients. Initial synchronization includes the sender's pending items and reviewers' per-channel counts. Add, update and remove events keep eligible clients current through edits, classification, ownership changes and closure. Publish the client contract and feature-level changelog.
- **FR-018** — Show reviewers an append-only History of creation, edits, claims, release, transfers (from, to and note), classification, withdrawal and resolution. Senders can retrieve their own item's status and history with reviewer-only notes omitted. Organization audit records identify settings changes with actor and old/new values, decisions with held identifier, actor, outcome and decision channel, and trust group membership changes.
- **FR-019** — Report daily held volume, median time to resolution, approval-to-rejection ratio and shares decided by classifier and by email. Distinguish original submission time from actual decision time.
- **FR-020** — Support a configurable server-wide pending limit, default 20 per sender. Offer administrators of new open-sign-up organizations a suggestion to enable new-member review in #general. The administrator chooses whether to enable it.

### Key Entities

- **Channel review settings** associate an organization channel with its policy, reviewer group, optional skip-review group and classifier choice.
- **Held message** belongs to one organization, channel and sender. It records the sending client, original time, latest topic, content and files, classifier outcome, claim and eventual decision. Pending, approved, rejected, withdrawn and expired distinguish its lifecycle. Approval links it to one delivered message.
- **Claim and hand-off** identify the current responsible person and when their claim began. The item's history preserves earlier ownership and transfer notes.
- **Review history and audit records** distinguish a human reviewer, the email review team, the classifier and automatic expiry, along with the decision time and reason.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At GA, the median elapsed time from hold to approval for submissions made during design partners' local working hours is under 10 minutes.
- **SC-002** — At GA, fewer than 1% of approved design-partner messages have subsequently been deleted by moderators.
- **SC-003** — In acceptance tests covering edits, rejections, expiry and withdrawal, zero unauthorized recipients can read held text or files through any supported product surface.
- **SC-004** — In partner acceptance testing, a TA can approve and trust from a signed-out phone in one decision without administrator assistance. A volunteer can complete a cross-channel hand-off and the recipient can decide the item without joining the channel.
- **SC-005** — In competing-decision scenarios, every approved submission produces exactly one ordinary message and every other final outcome produces zero.

## Assumptions

- Use **Message Review** for the feature and **Review queue** for the worklist. Withdrawal offers **Restore to compose box** on the initiating interactive client. Restoration is optional and withdrawal alone creates no draft. Omit previous-approval counts for this release. Bulk selection may span channels.
- Immediate mention alerts disclose only that attention was requested and open an already accessible conversation. They omit sender, topic, excerpts, filenames and matched words. This preserves the PRD's immediate ping while protecting pending content. Ordinary conversation notifications and email digests wait for delivery.
- The PRD's common email key conflicts with its distinct sender and reviewer rights. Scope links to the intended recipient, item and permitted actions. Opening or previewing a link alone does not commit a decision. An explicit choice can resolve the item without sign-in. A completed decision is final.
- A hand-off is explicit item-level authorization. Reviewer notes and audit access to retained material remain restricted. An email already received by an authorized reviewer cannot be recalled.
- A configured classifier is an authorized organization service. Private-network destinations require self-hosted operator authorization. Channel configuration alone cannot expand the server's permitted destinations.
- Policy changes affect future submissions. Existing pending items retain their deadlines and use current reviewer permissions. If the sender loses posting rights before approval, delivery fails and reviewers see why.
- Direct messages, review of ordinary post-publication edits and a built-in classifier are outside this release. Report message continues to handle already published content.
- Delivery depends on Zulip's channel permissions, group membership, organization waiting period and existing notification preferences. The mobile queue also depends on a compatible mobile app release.
- Release targets are the gated server hold on 2026-12-15, web queue on 2027-01-12, staging email and classification for the 2027-01-26 partner check-in, Cloud partner access behind the message_review flag on 2027-02-01, mobile queue on 2027-02-22, Cloud and Server 12.0-beta1 availability on 2027-03-08, and GA on 2027-05-17. At beta the feature is available by default and self-hosted installations require no setup for human review. Individual channel policies still start off.
- For GA reporting, use each partner's declared working schedule and measure elapsed time from original submission. Measure subsequent moderator deletions among pilot approvals through the GA evaluation date.
