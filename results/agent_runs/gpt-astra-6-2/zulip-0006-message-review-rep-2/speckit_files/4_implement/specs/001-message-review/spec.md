# Feature Specification: Message review

**Feature Branch**: Detached checkout (no feature branch configured)

**Created**: 2026-12-25

**Status**: Draft specification for an approved product requirement

**Input**: Message Review PRD, design review of 2026-12-03. Organizations need to admit new contributors while reviewing selected channel posts before publication.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ask a question in a reviewed channel (Priority: P1)

A community lead enables review for new members in #help. A new member posts an installation question, corrects its topic and adds a screenshot while waiting. A moderator approves the corrected question.

**Why this priority**: This is the smallest journey that lets a newcomer participate while protecting the audience.

**Independent Test**: Use a channel administrator, a new member, a reviewer and an ordinary subscriber. Compare their views before and after approval.

**Acceptance Scenarios**:

1. **Given** a seven-day waiting period, **when** a six-day-old member posts, **then** the sender sees *Waiting for review*, the reviewer sees the question, and the subscriber cannot fetch the post or open its screenshot.
2. **Given** the reviewer claims the question, **when** the sender edits it, **then** the sender sees *In review* and the reviewer sees the revised topic, text and screenshot without refreshing.
3. **Given** the corrected question, **when** the reviewer approves it, **then** subscribers receive one ordinary post under the original author's name and send time.
4. **Given** a pending question, **when** the sender withdraws it, **then** it disappears from review and later approval cannot publish it.

### User Story 2 - Share a review shift (Priority: P1)

A volunteer claims the oldest item, then hands a licensing question to a colleague. A clinician rejects a different item and explains the decision privately to its sender.

**Why this priority**: Volunteers need clear ownership and patients need confidential decisions.

**Independent Test**: Give two reviewers different channels. Hand off a single item, then check both queues and the sender's outcome.

**Acceptance Scenarios**:

1. **Given** two simultaneous claim attempts, **when** both complete, **then** exactly one reviewer owns the item and both see who claimed it.
2. **Given** a hand-off with a note, **when** the recipient opens the queue, **then** they can read and resolve that item without gaining access to its siblings.
3. **Given** a claimed item, **when** its claimer rejects it with a reason, **then** the sender sees the decision and reason and no message appears in the channel.

### User Story 3 - Review between lectures (Priority: P2)

A TA opens a digest on a phone, approves a student's post and trusts the student to post again.

**Why this priority**: Mobile access and trust reduce the time volunteers and repeat contributors spend waiting.

**Independent Test**: From a signed-out phone browser, follow a reviewer email action, then send another question as the student.

**Acceptance Scenarios**:

1. **Given** an eligible student and a pending post, **when** the TA chooses *Approve & trust* from email, **then** the post is delivered and the next post to that channel passes review automatically.
2. **Given** two reviewers received the digest, **when** the second opens the resolved item, **then** they see the first outcome and time. No second decision takes effect.
3. **Given** the sender has been offline for 15 minutes, **when** they use *Withdraw* in their waiting email, **then** reviewers see the item leave their queues.

### User Story 4 - Send uncertain verdicts to a person (Priority: P2)

A platform engineer tests an organization-operated classifier with sample data. Clear decisions are applied automatically while volunteers handle uncertainty and outages.

**Why this priority**: Automation reduces reviewer workload in high-volume channels.

**Independent Test**: Test a sample, then submit held messages to a classifier returning each verdict and one that times out.

**Acceptance Scenarios**:

1. **Given** a configured classifier, **when** its verdict is *review*, **then** the item remains pending with its reason visible in the queue.
2. **Given** an edit while classification is in progress, **when** the earlier verdict arrives, **then** it cannot resolve the revised message.
3. **Given** the classifier times out, **when** a reviewer opens the queue, **then** the item is available for a human decision with the error displayed.

### Edge Cases

- At the exact account-age threshold a member has completed the waiting period. Guests remain subject to the new-member policy regardless of age.
- At the pending limit, simultaneous submissions cannot create an extra held item. A post eligible for ordinary delivery still goes through.
- Approval, withdrawal, expiry and classifier decisions can race. Only the first valid final decision takes effect. An edit accepted before approval must appear in the published post.
- Release, lapse or onward hand-off ends a recipient's item-only review access. Changes in organization or reviewer eligibility must be reflected on the next action.
- Edits can change mentions and attachments. Removed files must cease to be available through the held item. Publication must use current notification recipients and avoid duplicate alerts for the same mention.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required behavior |
| --- | --- |
| FR-01 | Channel and organization administrators can edit Review in Channel settings → Permissions. Other users cannot change those settings. |
| FR-02 | Existing and new channels default to Off. Guests holds guests. New members holds guests and members younger than the organization's existing waiting period. Everyone holds all eligible senders. Administrators, moderators and the configured skip-review group bypass every policy. Evaluate bots using their owner's eligibility. |
| FR-03 | The review group uses the ordinary channel permission picker and defaults to channel administrators. Prevent selecting Nobody with an active policy, including when enabling review. Anyone reviewing at least one channel gets the Review queue sidebar entry and reviewer notification preferences. |
| FR-04 | Administrators can select any organization group for skip-review. With no selection, first trust creates “<channel name> trusted senders”, owned by the channel administrators. Role-based groups can grant exemptions, but cannot receive individual trust additions. Hide Approve & trust wherever such a group is selected. |
| FR-05 | A channel can inherit the organization administrator's default classifier, specify its own, or explicitly disable classification. Show the effective choice. Administrators can test a proposed destination before saving it. |
| FR-06 | Apply review only after ordinary channel access and send permissions succeed. A held submission reports success with a held-item identifier and held status in place of a published message identifier. Enforce a configurable per-user pending limit, default 20, with an actionable error on the next held submission. |
| FR-07 | Show a sender-only placeholder in feed order. While pending, the sender can repeatedly edit content, topic and attachments with the normal edit controls, or withdraw. Refresh the item live and switch between Waiting for review and In review as ownership changes. |
| FR-08 | Exclude held content from ordinary message fetches, unread counts, search, Recent conversations, Inbox and digests. Limit pending text, previews and files to the sender and eligible reviewers, including the item-specific assignee. An explicitly configured classifier receives the information in FR-17. |
| FR-09 | Evaluate direct mentions, group mentions and alert words at submission. Immediately send eligible recipients a content-free alert through their usual enabled push, email and desktop channels. The alert opens the conversation. Ordinary participants can see the message there only after approval. |
| FR-10 | Provide one oldest-first queue on web and mobile across all reviewed channels and incoming hand-offs. Show channel, topic, sender, original time, latest rendered text and attachments, classifier verdict or error, reason and current claimer. Update the queue and badge live. |
| FR-11 | A channel reviewer can claim an unclaimed item. Only its claimer can resolve or hand it off while claimed. The claimer or an organization administrator can release it. Release after 30 minutes of claimer inactivity. Direct resolution by a channel reviewer claims and resolves an unclaimed item together. |
| FR-12 | The claimer can assign the item with an optional note to another reviewer in the organization, including one reviewing different channels. The recipient owns the claim and can resolve or hand it on. Record from, to and note in reviewer history. |
| FR-13 | Offer Approve, Approve & trust, and Reject with an optional reason. Bulk approve or reject 1–50 selected items across eligible channels. Apply ownership checks to each and identify successes and items skipped because eligibility or state changed. Reject selections over 50 before acting. |
| FR-14 | Approval publishes the latest text, topic and attachments once through ordinary delivery with the original author and timestamp. Link the decision to the delivered message. Normal reaction, reply, edit, move and deletion permissions then apply. |
| FR-15 | Approve & trust publishes the item and adds its sender to the selected or newly created skip-review group in one action, including from email. Reviewers need no separate group-management step or permission. Report success only when both outcomes take effect. |
| FR-16 | On rejection, tell the sender “Your message to #channel was not approved” and include any reason. Keep rejected content for authorized audit for 30 days after rejection, then delete it, including held-only attachment copies. After 14 days pending, automatically reject as “Expired” with the same retention rule. Withdrawal ends review immediately. |
| FR-17 | On hold and after every edit, submit the held identifier, organization, channel ID and name, topic, Markdown content, sender ID, role and account age in days, and attachment names and sizes to the effective classifier. Accept approve, reject or review with a reason. Attribute automatic decisions to the classifier. Apply results only to the matching pending revision. |
| FR-18 | Leave failures available for human review with an error. Allow 10 seconds for a response and retry a connection failure or server error once after 30 seconds. Test uses synthetic message data and shows response status, elapsed time and up to the first 2,000 response characters as text. Self-hosted operators can designate their internal classifier as an allowed destination. |
| FR-19 | Send one waiting email per pending item when its sender has been offline for 15 minutes following submission. Include View and Withdraw. Respect reviewer preferences for push and digest email while their channels have unclaimed items. Push contains only counts and channel names. Send reviewer digests at most once per 10 minutes per reviewer. |
| FR-20 | Reviewer digests show each waiting item's channel, topic, sender and content at email time, with Approve, Reject and Open, plus Approve & trust where available. Phone users can act without signing in. Show the result, destination and available actions. A completed decision displays its outcome and time on later visits. Expiry, withdrawal and resolution end action eligibility. Attribute email decisions to the channel review team via email. |
| FR-21 | Support sender listing of own pending items and reviewer listing of authorized items. Authorized clients can read item details and relevant history, edit, withdraw, claim, release, hand off, resolve and configure review under the same rules as the UI. On connection supply senders' pending items and reviewers' counts by channel. Communicate additions, changes and removals only to entitled users. Document the public client changes and their release feature level. |
| FR-22 | Maintain chronological item history for creation, edits, claims, releases, hand-offs, classification, decisions and withdrawal. Reviewers can inspect History. Organization administrators can audit settings changes with actor and old/new values, decisions with item, actor, action and route, and trust membership changes. Limit sender-visible history to their own submissions, status and decision. |
| FR-23 | Report daily held volume, median resolution time, approval/rejection ratio and shares resolved by classifier and email. Count each terminal decision once across all routes. |
| FR-24 | Gate initial Cloud availability to design partners from February 1, 2027. Target mobile queue February 22, Cloud and Server 12.0-beta1 March 8, and GA May 17. Self-hosted 12.0 requires no setup for human review. Availability leaves policies Off until configured. Suggest new-member review in #general to administrators of new open-signup organizations. |

### Key Entities

- **Channel review settings** bind one channel to a policy, review group, optional skip-review group and classifier choice. The organization supplies the shared waiting period and default classifier.
- **Held message** belongs to one organization, channel and sender. It preserves sending client, original time, latest topic, source and rendered content, attachments, classifier result, claim and resolution. Its state is pending, approved, rejected, withdrawn or expired. Only approval produces a delivered message.
- **Claim** identifies the current reviewer and time of assignment. A hand-off transfers ownership of that item.
- **Review event** records an item change, time and actor in append-only history. Organization audit records document administrative changes and decisions without requiring rejected content to survive its retention period.
- **Email action** lets the intended recipient exercise their sender or reviewer authority on a particular pending item and see the outcome after a competing decision.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** At GA, each design partner's median time from hold to approval is under 10 minutes during its working hours.
- **SC-02** Fewer than 1% of approved posts in the design-partner beta cohort are subsequently deleted by moderators before GA.
- **SC-03** In acceptance testing, zero unauthorized readers can see held or rejected text, attachment contents or previews across feed, fetch, search, notifications and linked files.
- **SC-04** A TA using a signed-out phone can approve and trust an unchanged, eligible submission with one deliberate action from email. The next eligible submission by that student is delivered immediately.
- **SC-05** In a two-reviewer hand-off exercise, the recipient can decide the assigned item without administrator assistance. In concurrent decision tests, every approved item yields exactly one delivered post.

## Assumptions

- Use **Message review** for the feature and **Review queue** for its navigation entry. After withdrawal, offer **Restore to compose box** to the sender. Withdrawal alone creates no draft. Omit previous approval counts for this release. Bulk selections may span channels because volunteers work one queue.
- Immediate mention alerts satisfy urgency by indicating that a message awaits review in a conversation the recipient may already access. Omit author, topic, text, attachment details and triggering words. The fact of an alert is the explicit exception to pre-approval silence.
- The PRD's shared email key and editable action conflict with sender-only withdrawal and reviewer-only approval. Preserve signed-out actions with recipient- and permission-scoped links. Merely previewing an email link cannot change state. If the item was edited after the email snapshot, show the revision and require a fresh decision. Alternative actions apply only while pending.
- Choosing an existing skip-review group intentionally uses its ordinary organization-wide membership semantics. Show administrators that trusting a sender adds actual membership and may affect other channels or permissions using that group. Concurrent first trust creates one group. Trust applies prospectively.
- Private classifier destinations are an operator choice for self-hosted installations. Channel administrators test and select destinations within the deployment's permitted destinations. A configured service is an authorized processor of held content.
- Evaluate exemptions at submission. Disabling review stops new holds and leaves existing items available for decision. Recheck current posting eligibility before delivery. Inactivity concerns reviewer actions, so sender edits do not extend a claim or the 14-day deadline.
- Use each partner's declared local working schedule for SC-01 and count working minutes between submission and approval. Exclude withdrawals from the approval/rejection ratio and count expiries as rejections.
- Direct messages, review of ordinary post-publication edits and a built-in classifier are outside this release. Report message remains available for published messages. Delivery depends on existing channel permissions, groups, notification preferences and the separately maintained mobile client. The January 26 partner check-in targets email actions and classification in staging.
