# Feature Specification: Message Review

**Feature Branch**: Detached checkout; feature directory `001-message-review`

**Created**: 2026-12-26

**Status**: Draft specification based on the approved design of 2026-12-03

**Input**: Message Review PRD for Zulip Cloud and Zulip Server 12.0.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ask a question in a reviewed channel (Priority: P1)

A community lead enables review in #help. A newcomer can ask a question, correct it and see whether someone has picked it up. A clinician can decline a sensitive post privately. This journey establishes the privacy and delivery promises the other stories depend on.

**Independent test** — Use a sender, reviewer and ordinary subscriber in one channel with a seven-day waiting period.

1. **Given** new-member review, **when** a six-day-old member sends a question, **then** the sender sees “Waiting for review,” the reviewer sees the question and the subscriber sees no post. A full member at the threshold posts normally.
2. **Given** a pending question, **when** the sender changes the topic and replaces an attachment, **then** the reviewer sees both changes live. On approval, subscribers receive exactly that version with the original author and time.
3. **Given** a pending question, **when** the reviewer claims and releases it, **then** the sender sees “In review” and then “Waiting for review.” Withdrawal removes it from both views.
4. **Given** a patient’s pending post, **when** a clinician rejects it with a reason, **then** the patient sees the decision and reason and other patients cannot retrieve the post or its attachments.

### User Story 2 - Share a review shift (Priority: P1)

Volunteer moderators work one queue on web or mobile. Claims show who is working on an item, and a moderator can ask a colleague with relevant expertise to decide it.

**Independent test** — Give two moderators different channels and seed both channels with pending items.

1. **Given** several reviewed channels, **when** a reviewer opens the queue, **then** items appear oldest first and the sidebar count agrees with the queue.
2. **Given** a claimed question, **when** its claimer hands it to a reviewer of another channel with a note, **then** the recipient sees the question and note, can decide it or hand it on, and gains access only to the assigned item.
3. **Given** two reviewers acting on the same item, **when** both try to resolve it, **then** only one decision takes effect and the other sees its outcome.

### User Story 3 - Review and trust from a phone (Priority: P2)

A teaching assistant can approve a student’s message between lectures and exempt the student from future review. This keeps a busy course moving without repeated administrator intervention.

**Independent test** — Give a TA review permission and send a digest to their phone while signed out.

1. **Given** an unclaimed item in the email, **when** the TA approves it from the phone, **then** the page confirms the channel and topic without requiring sign-in. A subsequent click reports the prior decision and time.
2. **Given** a configurable trusted-senders group, **when** the TA chooses “Approve & trust,” **then** the question is delivered and the student’s next permitted send to that channel bypasses review.
3. **Given** a sender offline for 15 minutes with a pending item, **when** they open their waiting email, **then** they can view or withdraw their own submission.

### User Story 4 - Refer uncertain decisions to a person (Priority: P2)

A platform team connects its classifier so human reviewers can concentrate on uncertain cases.

**Independent test** — Configure a test service for one channel and exercise each verdict and a timeout.

1. **Given** a proposed classifier, **when** an administrator selects Test, **then** they see a sample exchange result without sending a member’s post.
2. **Given** a held post, **when** the service approves or rejects its current version, **then** the decision takes effect once and names the classifier as actor. A review verdict leaves the reason beside the item.
3. **Given** an unavailable service, **when** ten seconds pass without an answer, **then** a human can decide the item and see why it was referred.

### Edge Cases

- A sender edit can race a reviewer, email action or classifier reply. Decisions apply to the revision reviewed. If it has changed, show the latest revision for human review or await its classifier verdict.
- Simultaneous claims, expiry, withdrawal and resolution must leave one final outcome. A late retry cannot deliver a second copy, trust the sender twice or resurrect a withdrawn post.
- At the configured pending limit, refuse the next send that would create a hold and explain how to free a slot. Withdrawal or resolution frees one slot.
- A released, expired or reassigned cross-channel claim ends the former claimer’s special access immediately. All access is confined to one organization.
- Changing review settings affects subsequent sends. Pending items still need a decision. Losing ordinary send permission before approval prevents delivery and informs the reviewer.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required observable behavior |
| --- | --- |
| FR-01 | Channel and organization administrators can configure Review under Channel settings → Permissions. Existing and new channels start with review off. Options are off, guests, new members (guests plus members younger than the organization’s existing waiting period), and everyone. |
| FR-02 | Use the normal channel permission group picker for reviewers, defaulting to channel administrators. Disallow the nobody role while review is active. Organization administrators manage the default classifier; the existing organization waiting-period setting supplies the age threshold. |
| FR-03 | Any organization group can serve as a channel’s skip-review group. Its members bypass every review policy. Administrators and moderators are always exempt. Evaluate bots by their owner’s role, age and exemptions. Existing posting restrictions apply before exemptions or holds. |
| FR-04 | A held send succeeds with a held-item identifier and an explicit held indicator in place of a delivered-message identifier. Until approved, the item is separate from ordinary messages. The sender sees a labeled entry at its original feed position. |
| FR-05 | While pending, only the sender can edit content, topic or attachments through the normal edit experience, as often as needed, or withdraw. Withdrawal removes the content from review and prevents delivery. The sender sees live claim status and a private rejection notice with any reason. |
| FR-06 | Held content, attachment access and previews are restricted to the sender and authorized reviewers, apart from the configured classifier. Exclude holds from ordinary message fetches, search, Inbox, Recent conversations, digests and unread counts. Reviewers see content through review surfaces. |
| FR-07 | Evaluate individual mentions, group mentions and alert words on submission. Immediately notify eligible recipients via their enabled push, email and desktop channels. For recipients without review access, show only a generic ping linking to the accessible conversation. Suppress held content, excerpts, attachment details and trigger text. The conversation displays the post only after approval. |
| FR-08 | Anyone reviewing at least one channel gets reviewer notification settings and one Review queue entry with a live badge. On web and mobile, list the user’s reviewed channels’ items and their hand-offs oldest first. Show channel, topic, sender, original time, latest rendered content and attachments, classifier verdict or error and reason, and claimer. |
| FR-09 | A channel reviewer may claim an unclaimed item or claim and resolve it in one action. Only its claimer can resolve a claimed item. The claimer can release it; an organization administrator can release any claim in that organization. Release claims after 30 minutes of reviewer inactivity. |
| FR-10 | A claimer can hand an item to any current reviewer in the organization with an optional note. Immediately transfer the claim, including authority to resolve or hand on that item even outside the recipient’s usual channels. |
| FR-11 | Reviewers can approve or reject up to 50 selected items across channels. Check eligibility per item and report each outcome, including conflicts. Rejection allows an optional reason. |
| FR-12 | Approval delivers the latest reviewed content, topic and attachments as an ordinary message with its original sender and send time. Normal reactions, replies, edits, moves and deletion apply. |
| FR-13 | Offer Approve & trust in the queue and by email to anyone entitled to approve the item. A successful action delivers the message and adds the sender to the selected skip-review group without requiring group-management permission. For the first trust with no group selected, create “<channel name> trusted senders” owned by channel administrators. Hide the action for role-based groups and refuse it on all surfaces. |
| FR-14 | Reject unresolved items at age 14 days with reason “Expired.” For manual, automatic and expiry rejections, retain rejected content for restricted audit access for 30 days after rejection, then delete it, including retained review copies of attachments and history content. |
| FR-15 | Channels inherit the organization’s default classifier unless an administrator selects another destination or explicitly disables classification. Self-hosted organizations can use an internal service. The synchronous Test action uses sample data and displays response status, elapsed time and up to the first 2,000 response characters, including malformed responses. |
| FR-16 | On hold and after every sender edit, submit the held identifier, organization, channel identifier and name, topic, original Markdown, sender identifier, role and account age in days, and attachment names and sizes. Apply approve or reject automatically; review leaves the reason visible. An invalid reply, error or ten-second timeout leaves the item available for human review with an error. Retry connection failures and server errors once after 30 seconds if still pending at that revision. |
| FR-17 | Respect reviewer notification preferences. Mobile review alerts contain only counts and channel names. While unclaimed items remain in reviewed channels, send digests at most once per ten minutes per reviewer, listing each waiting item’s channel, topic, sender and content at email time, with Approve, Reject and Open actions and trust where available. |
| FR-18 | After 15 minutes continuously offline following a hold, email its still-waiting sender once with View and Withdraw. Email actions require no interactive sign-in. Show the item, permitted alternative actions and result. Once resolved, withdrawn or expired, links cannot act again; subsequent clicks show disposition and time. Record email decisions as taken by the channel review team via email. |
| FR-19 | Clients can retrieve a sender’s pending items, a reviewer’s queue, authorized item details and history, and perform the same edits, withdrawals, claims, releases, hand-offs and decisions. Initial synchronization includes own pending items and per-channel reviewer counts. Subsequent additions, updates and removals reach the sender and eligible reviewers live, including claim, edit, hand-off and classifier changes. Publish the client contract and feature-level changelog. |
| FR-20 | Reviewers can read the item’s chronological, append-only History covering creation, edits, claim, release, hand-off participants and note, classification, withdrawal and resolution. Organization audit records identify settings changes with actor and old/new values, decisions with item, action, actor and source, and trust-related group membership changes. |
| FR-21 | Report daily hold volume, median resolution time, approval/rejection ratio and shares resolved by classifier and by email. Support assessment of working-hours approval time and subsequent moderator deletions without exposing message text in metrics. |
| FR-22 | Provide a server-configurable pending limit of 20 per sender by default. Suggest new-member review for #general to administrators of new open-sign-up organizations. Enabling feature availability alone must leave channel review off. |

### Key Entities

- **Channel review settings** bind a policy to the reviewer group, optional skip-review group and choice of inherited, custom or disabled classifier.
- **Held message** belongs to one organization, channel and sender. It records sending client, original time, current topic, content and attachments, claim, classifier result, and pending, approved, rejected, withdrawn or expired state. Its decision records actor, time and reason, and links to the ordinary message on approval.
- **Review history** connects an item to its sequence of events and actors. A hand-off records both reviewers and the optional note. The organization audit trail records administrative changes and decisions.
- **Email action** connects a waiting item and a recipient’s permitted choices to a result. A terminal item has no further actionable choices.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** At GA, each design partner’s median time from hold to approval is under ten minutes during its working hours.
- **SC-02** Across design partners, fewer than 1% of approved messages are subsequently deleted by moderators by the GA evaluation.
- **SC-03** In acceptance trials, ordinary subscribers, including mentioned users, can retrieve zero held or rejected message bodies or attachments across all supported surfaces.
- **SC-04** In a phone trial, a TA can approve an unchanged pending item from email without signing in, and a student trusted from email can make their next eligible post without administrator assistance.
- **SC-05** In a two-reviewer hand-off trial, the recipient can identify who assigned the item and why and resolve it from their queue. Each approval produces exactly one delivered message across duplicate-action trials.

## Assumptions

- Use **Message review** for the feature and **Review queue** for the destination. After withdrawal, offer the sender “Restore to compose box” during the active interaction. Only choosing restore starts a draft. Omit previous approval counts for this release. Permit cross-channel bulk approval under the same 50-item limit as rejection.
- Immediate mention alerts and clinical privacy coexist only if pre-approval alerts disclose no held content. Recipients can learn that a ping occurred. Normal delivery must avoid duplicate alerts for the same ping.
- The PRD’s shared email key conflicts with sender-only withdrawal and reviewer-only resolution. Preserve sign-in-free access and terminal-status feedback while binding available actions to recipient authority, current eligibility and the reviewed revision. Viewing or automated email previews do not decide an item. Switching actions applies only while pending.
- Selecting an existing skip-review group delegates the ability to add senders to that group through trust. Membership can affect other channels or permissions using the group. Show that effect when administrators select it and identify the group in the trust action.
- Treat the assigned reviewer and the configured classifier as intentional, item-specific disclosures. Limit reviewer-only hand-off notes to reviewers even when the sender inspects item history. Audit access to rejected content stays within the authorized review audience.
- A self-hosted operator can authorize private classifier destinations. Both Test and live classification use operator-authorized destinations; a channel administrator’s choice cannot expand the deployment’s network access policy.
- Direct messages, review of ordinary post-publication edits and a built-in classifier are outside this release. Report message continues to address already-posted content. Dependencies include existing posting permissions, organization groups, notification preferences, audit records and coordinated mobile client support.
- Use each partner’s declared local working hours for the GA timing measure. Rollout targets are December 15, 2026 for gated holding, January 12, 2027 for web review, January 26 for partner staging review, February 1 for flagged Cloud partner access, February 22 for mobile review, March 8 for Cloud and Server 12.0-beta1 availability, and May 17 for GA. Self-hosted availability requires no setup to use human review.
