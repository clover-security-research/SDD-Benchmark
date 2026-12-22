# Feature Specification: Message Review

**Feature Branch**: Unassigned (detached checkout)  
**Created**: 2026-12-09  
**Status**: Draft  
**Input**: Message Review PRD approved for build on 2026-12-03.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Review new senders before delivery (Priority: P1)

A community lead enables review in #help so new members can ask questions while moderators intercept spam before subscribers see it.

**Why this priority**: Confidential review before delivery is the core product outcome.

**Independent Test**: Configure an age threshold of seven days, then post as a guest, a six-day-old member, an exactly seven-day-old member, and a trusted sender.

**Acceptance Scenarios**:

1. **Given** the new-member policy, **when** eligible users with posting permission send, **then** the guest and six-day-old member see a pending item, and the other two posts are delivered normally.
2. **Given** a held message with an attachment, group mention and alert word, **when** an ordinary recipient checks their feed, search, inbox, digest and notifications, **then** none reveal the item or its existence. On approval, the latest message is delivered once and normal notifications apply. On rejection, the recipient sees nothing.

### User Story 2 - Manage a waiting message (Priority: P1)

A sender corrects a held question, sees when someone is reviewing it, and can withdraw it before it is delivered.

**Why this priority**: Senders need visibility and control while posting is delayed.

**Independent Test**: Edit, claim, release, and withdraw a held post while comparing the sender feed and reviewer queue.

**Acceptance Scenarios**:

1. **Given** a pending message, **when** its sender edits the topic, content or attachments, **then** their feed and the authorized queue update live. A claim changes the sender label to **In review**, and release restores **Waiting for review**.
2. **Given** a pending message and a sender offline for 15 minutes, **when** the waiting email arrives, **then** the sender can view or withdraw the item using the permitted email actions. A withdrawn item disappears from both views and is never delivered.

### User Story 3 - Share the review workload (Priority: P1)

A volunteer works one queue across channels, then hands a specialized question to an eligible colleague.

**Why this priority**: Distributed teams need to avoid duplicate work and route decisions to the right person.

**Independent Test**: Use two reviewers with different channel assignments to hand off, resolve, and bulk-review pending messages.

**Acceptance Scenarios**:

1. **Given** an unclaimed item, **when** two reviewers claim it concurrently, **then** exactly one wins. The owner can hand it off with a note to an eligible colleague who does not normally review that channel. The colleague receives an item-specific claim and can resolve or hand it on.
2. **Given** eligible items across channels and an item claimed by someone else, **when** a reviewer submits a bulk rejection, **then** each eligible item resolves and the result identifies skipped items. Senders see the rejection and any supplied reason.
3. **Given** a claim with no qualifying activity for 30 minutes, **when** it lapses, **then** the channel reviewers can act again, and a hand-off recipient who lacks regular review access loses access.

### User Story 4 - Review from mobile or email and trust a sender (Priority: P2)

A teaching assistant reviews from their phone and exempts an established student from future holds in the course channel.

**Why this priority**: Fast access and trust reduce repeat work and keep classroom conversations moving.

**Independent Test**: Review from the mobile queue and from a signed-out phone browser using a reviewer digest.

**Acceptance Scenarios**:

1. **Given** a valid reviewer action for an unclaimed item, **when** the reviewer approves by email, **then** the action succeeds without signing in. A later click reports the completed outcome with no additional delivery.
2. **Given** a channel with no skip-review group, **when** a reviewer chooses **Approve & trust**, **then** the message is delivered, a channel-managed trusted-senders group is created, and the student bypasses review in that channel. A system group makes this action unavailable.
3. **Given** a sender email or an automatically opened reviewer link, **when** it is used outside the intended action or opened by a preview scanner, **then** no unauthorized change occurs.

### User Story 5 - Use an organization classifier (Priority: P3)

A platform engineer tests and enables an approved classifier so reviewers can focus on messages that need human judgment.

**Why this priority**: Classifier triage reduces queue volume for organizations with an existing service.

**Independent Test**: Test a configured service with sample content, then exercise all three verdicts, delayed verdicts, connection failure and timeout.

**Acceptance Scenarios**:

1. **Given** a channel inheriting the organization classifier, **when** an administrator tests it, **then** they see the status, elapsed time and bounded response preview. A channel override or explicit disable takes precedence.
2. **Given** a held item, **when** the classifier approves, rejects or requests review, **then** the current version is delivered, rejected or retained for human review respectively. Errors leave the item available for human review.
3. **Given** a sender edit or human resolution while classification is in progress, **when** a verdict for the old version arrives, **then** it cannot override the current item or deliver a second message.

### Edge Cases

- A sender without current posting permission cannot use review to post. If approval finds permission revoked or the destination unavailable, it fails without delivery or a trust change. The reviewer sees the reason and can still reject.
- At the pending limit, additional sends that would be held fail with an explanation. Sends that bypass review and edits to already held messages remain available.
- An edit racing with approval either precedes it and is included, or is refused because the item has resolved. Archived destinations, ended claims, revoked reviewer access, withdrawn items and expired links are checked when action is attempted.
- Repeated or concurrent resolution attempts yield one terminal outcome, one delivery at most, and one trust change at most. Pending messages expire 14 days after the initial send even if edited or claimed.
- Policy and skip-review changes apply to future sends. Existing pending items remain subject to review, withdrawal or expiry. Current review permissions control access to them.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Channel and organization administrators MUST be able to configure review under **Channel settings → Permissions**. New and existing channels default to Off. Policies hold guests only, guests and members younger than the organization's existing new-member threshold, or everyone subject to the exemptions below.
- **FR-002**: Reviewers MUST be selected with the standard channel group picker, defaulting to the channel administrator group. Enabling review with Nobody as the review group MUST be rejected. Organization administration alone grants configuration and claim-release authority, with content access governed by the same review rules.
- **FR-003**: Administrators and moderators MUST bypass review. Bots MUST be evaluated using their owner's eligibility. Any configured skip-review group exempts its members, including through existing group membership rules.
- **FR-004**: The system MUST apply review only after normal channel posting checks. A held send MUST return success with a distinct held-item reference to supported clients. Direct messages, edits to ordinary delivered messages, and post-delivery **Report message** are outside the review workflow.
- **FR-005**: The sender MUST see the item at its position in their feed, labeled **Waiting for review** or **In review** while claimed. The sender MUST be able to edit topic, content and attachments repeatedly or withdraw the item while pending. The sender and authorized reviewer views MUST reflect changes live.
- **FR-006**: Pending content, attachments and item-derived metadata MUST be accessible only to the sender, authorized reviewers, and the approved classifier for its limited processing purpose. Ordinary channel recipients MUST receive no preapproval notifications, including those triggered by mentions, group mentions or alert words. Pending items MUST be excluded from ordinary message fetches, search, unread counts, recent conversations, inbox, and digests. Review surfaces and pending item retrieval MUST enforce item permissions, including on reconnect and after access changes.
- **FR-007**: Reviewers MUST have a sidebar entry with a live count of accessible pending items, reviewer notification settings, and a web and mobile queue. The queue MUST show all items for their review channels plus items claimed by them through hand-off, oldest first, with channel, topic, sender, original send time, latest rendered content and attachments, claim state, classifier status or reason, and reviewer-only history.
- **FR-008**: A channel reviewer MUST be able to claim an unclaimed item. The claimer and organization administrators MUST be able to release a claim. Other authorized reviewers see who claimed it. Claims lapse after 30 minutes without qualifying claimer activity. The current claimer can resolve an item, and a channel reviewer can claim and resolve an unclaimed item as one action.
- **FR-009**: A claimer MUST be able to transfer the claim with an optional reviewer-only note to an eligible reviewer in the organization, including one who reviews different channels. Item access for a recipient without channel review rights lasts only while they hold the claim. A transfer updates both queues and allows the recipient to resolve or transfer the claim again.
- **FR-010**: Reviewers MUST be able to approve or reject up to 50 selected items across channels per operation. Each item is checked independently against current authority and claim state, with a result reported per item.
- **FR-011**: Approval MUST deliver the latest content, topic and attachments as an ordinary message from the original sender, with the original send timestamp. Current send eligibility MUST be checked. Delivery, unread state and recipient notifications begin on approval, using the approved version.
- **FR-012**: Approve & trust MUST deliver and add the sender to the configured skip-review group in a single operation that succeeds or fails as a whole. Reviewers can do this without general group-management permission. When no group is configured, the first successful trust creates and selects a group named “<channel name> trusted senders” under channel administrator control. System groups MUST hide the action and reject attempts to use it.
- **FR-013**: Rejection MUST remove the pending item and show its sender that the message was not approved, with the optional reason. Pending items MUST expire after 14 days with reason **Expired**. Rejected and expired content MUST be retained for 30 days from resolution under the same confidentiality boundary and then deleted, including retained copies and attachment associations specific to review. Withdrawal MUST remove the item from review and prevent delivery. After successful withdrawal the sender MUST be offered restoration to compose without overwriting existing compose content or creating a draft automatically. Audit metadata may outlive content.
- **FR-014**: Organization administrators MUST be able to configure a default classifier. Channel administrators MUST be able to inherit, override, or disable it and test the effective choice with a sample containing no real held content. Authorized administrators MUST see the test status, duration and first 2,000 characters of the response as inert text. Hosted deployments MUST restrict destinations to approved external services. Self-hosted deployments MUST support explicitly approved private services. Restrictions MUST apply equally to tests, live calls, retries and any redirects.
- **FR-015**: The classifier MUST receive the held reference, organization and channel identifiers, channel name, topic, source message text, sender identifier, role and account age, and attachment filenames and sizes on hold and on each edit. Classifier access MUST exclude attachment contents. A current-version approve or reject verdict resolves the item under classifier attribution, and a review verdict and reason appear in the queue. After a 10-second timeout or error, human review remains available with the error shown. Connection errors or service-side failures get one retry after 30 seconds while the item is still pending at the same version. Stale verdicts MUST have no effect.
- **FR-016**: While there are unclaimed items in a reviewer's channels, opted-in reviewers MUST receive mobile push with counts and channel names only, and email digests at most once per 10 minutes per reviewer per notification type. Reviewer emails MUST identify channel, topic and sender and provide **Open**, **Approve**, **Reject**, and **Approve & trust** where applicable. The review page shows current content subject to authorization.
- **FR-017**: The system MUST send one waiting email with **View** and **Withdraw** if the sender has been continuously offline for 15 minutes after hold and the item is still pending.
- **FR-018**: Email actions MUST work without a new sign-in, through expiring authorizations scoped to the item, intended recipient and permitted action. Sender actions MUST be limited to viewing and withdrawal. Reviewer actions MUST honor current review and claim permissions and apply only to the version presented for decision. Passive link opens MUST be read-only. An intentional action from the landing page completes the decision with no sign-in. Authorizations cease to grant item access on withdrawal, resolution, expiry, or loss of eligibility. Eligible recipients reopening a consumed link see only a minimal final status. The system MUST attribute email decisions to the channel review team and retain recipient attribution for auditing.
- **FR-019**: Authorized reviewers MUST be able to see the item's lifecycle history, including creation, edits, claims, releases, hand-offs, classification, resolution and withdrawal where access remains applicable. Audit records MUST capture channel review setting changes with actor and old and new settings, resolutions with item reference, action, actor and source, and trust membership changes. Audit records MUST exclude message bodies, attachments and email credentials.
- **FR-020**: The deployment MUST support a configurable pending limit per sender per organization, default 20. Once a sender has 20 pending items under the default, the next otherwise-held send is refused with an actionable explanation.
- **FR-021**: Rollout MUST support Cloud design-partner access from 2027-02-01, default availability at beta on 2027-03-08 for Cloud and Zulip Server 12.0-beta1, and GA targeted for 2027-05-17. Server availability requires no extra deployment configuration for human review. New open-sign-up organizations MUST show administrators a suggestion to enable new-member review in #general when available and off.
- **FR-022**: Organization reporting MUST track daily hold volume, median time to resolution, approve/reject ratio, classifier and email resolution shares, and later moderator deletions of approved messages. Published client behavior and release notes MUST describe held responses, item actions, permissions, and live state updates.

### Key Entities *(include if feature involves data)*

- **Channel review settings** — Policy, review group, skip-review group and classifier choice, with organization defaults for the new-member threshold and classifier.
- **Held message** — Organization, channel, sender, sending client, original time, current version with topic, rendered content and attachments, claim, classifier assessment, and pending or terminal outcome. Approval associates it with the delivered message.
- **Review history** — Chronological activity with actors, timestamps, hand-off notes, decisions and reasons, subject to reviewer access and content retention.
- **Email authorization** — Expiring item, recipient, action and applicable version authorization with a completed-action status.
- **Review audit record** — Organization-level setting changes, decisions and trust membership activity.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At GA, median hold-to-approval time in design-partner organizations is under 10 minutes for messages held during each partner's defined working hours.
- **SC-002**: Fewer than 1% of messages approved in the design-partner GA measurement cohort are deleted by moderators within 30 days of delivery.
- **SC-003**: In all release acceptance scenarios covering recipient surfaces, no unauthorized recipient sees held, withdrawn, rejected or expired content, attachments, or item-derived notifications.
- **SC-004**: At least 90% of participating design-partner reviewers complete a mobile email approval without assistance or a new sign-in on their first attempt in beta usability testing.
- **SC-005**: In release acceptance testing, reviewers can submit 50 mixed-channel decisions in one bulk action and see an outcome for every selection, with no duplicate deliveries or unauthorized resolutions.

## Assumptions

- **Open PRD questions.** Withdrawal offers **Restore to compose box** after successful withdrawal, with existing compose content preserved and no automatic draft created. Prior approval counts are omitted for this release. Bulk review can span channels. The feature is **Message review** and its workspace is **Review queue**.
- **Recipient confidentiality.** The privacy goal takes precedence over FR-26's immediate pings. Recipient notification triggers are evaluated for delivery on approval using the approved content. Reviewer emails omit held content and attachment previews because the inbox copy cannot reflect later access revocation, edits or withdrawal.
- **Email actions.** Action- and recipient-scoped authorizations replace the shared key and action switching in the PRD. Possession of the scoped authorization provides signed-out access within that scope, so forwarded links are to be treated as credentials. An intentional landing-page action protects against automated link previews. A changed message requires a fresh authorized review of the latest version before an email-originated decision.
- **Hand-off and private channels.** To preserve private channel membership boundaries, a recipient must currently review at least one channel, be active, and be entitled to read the destination channel. Item access granted by hand-off does not grant channel access. Losing eligibility releases the claim. Viewing or receiving an update does not renew a claim; accepting or transferring a claim starts its timer.
- **Trust groups.** Reusing a named group intentionally uses that group's existing scope, including effects where it is reused. Settings identify reuse before selection and the trust action names the target group. Trust authorizes only adding the current sender through a successful review decision.
- **Classifier deployment.** An organization explicitly authorizes its classifier to process held content. Self-hosted operators approve private destinations under their own deployment policy. Channel administrators select an authorized destination. Failure never grants a classifier permission to deliver stale or already resolved content.
- **Retention and offline state.** Authorized review access to rejected content is limited to the retention window and eligible channel reviewers. Senders can see the rejection reason separately. Withdrawal retains content only in sender-controlled compose restoration, when selected. Offline means no active signed-in client throughout the waiting interval.
- **Release dependencies and measurement.** Existing posting permissions, group settings, email and push delivery, and supported mobile clients are dependencies. The mobile queue is a coordinated client deliverable. The PRD's design-partner check-in is 2027-01-26 and mobile milestone is 2027-02-22. Partner working-hour calendars, the 30-day deletion observation window and the 90% usability threshold are measurement defaults.
