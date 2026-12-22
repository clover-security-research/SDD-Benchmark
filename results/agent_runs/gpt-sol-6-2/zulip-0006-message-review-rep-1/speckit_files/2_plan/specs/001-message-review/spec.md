# Feature Specification — Message Review

**Created** 2026-12-09  
**Status** Draft  
**Input** Message Review PRD approved at the 2026-12-03 design review.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Configure private review before delivery (Priority: P1)

A channel administrator lets guests or new members contribute while keeping their posts private until approved.

**Independent Test** — Apply each policy to a channel and post as users on both sides of its eligibility rules.

1. **Given** review for new members with a seven-day threshold, **when** a guest, a six-day-old member and a seven-day-old member post, **then** the first two posts are held and the third is delivered normally.
2. **Given** a held post with an attachment, mentions and alert words, **when** a subscriber checks the channel, search, counts, notifications and digests, **then** the subscriber finds no trace of it. After approval, ordinary delivery and notifications apply.
3. **Given** a user cannot post to a channel, **when** they send a message, **then** the ordinary permission error applies and no review item is created.

### User Story 2 - Correct or withdraw a pending message (Priority: P1)

A sender sees where their message stands and can correct it while it waits.

**Independent Test** — Edit, claim, release and withdraw a post with the sender and reviewer views open.

1. **Given** a pending post, **when** the sender changes its text, topic or attachments, **then** both views reflect the latest version without a reload.
2. **Given** a claim is made and then released, **when** the sender views the post, **then** the label changes to **In review** and back to **Waiting for review**.
3. **Given** a pending post, **when** the sender withdraws it, **then** it disappears from the feed and queue, and the sender can restore it to compose.

### User Story 3 - Share review work and resolve items (Priority: P1)

Reviewers use one queue across their channels on web and mobile and can delegate work to another reviewer.

**Independent Test** — Use two channels and two reviewers with different review assignments to exercise the queue and decisions.

1. **Given** two reviewers claim the same item, **when** the requests overlap, **then** only one owns the claim.
2. **Given** a claim is handed to an eligible reviewer outside the channel, **when** the hand-off completes, **then** the recipient sees the item and note and can resolve it or hand it on.
3. **Given** a claimed item was edited during review, **when** the claimant attempts to resolve the older version, **then** they must review the current version before applying a decision.
4. **Given** an eligible pending item, **when** a reviewer approves it, **then** the current content is delivered once with the original sender and timestamp. If rejected, the sender sees the reason and subscribers never see the post.

### User Story 4 - Trust a recurring contributor (Priority: P2)

A reviewer can approve a message and exempt its sender from future review in the channel without asking a group administrator.

**Independent Test** — Approve and trust a sender in one channel and compare their next send in that channel and another review-enabled channel.

1. **Given** no skip-review group is configured, **when** the reviewer selects **Approve & trust**, **then** the message is approved and the sender joins the new channel trusted senders group.
2. **Given** a reusable organization group is configured, **when** the reviewer trusts a sender, **then** membership changes in that group. The reviewer can see the group name before acting.

### User Story 5 - Act from email (Priority: P2)

Reviewers can make decisions from a phone without starting a signed-in session. Senders who are offline can check or withdraw a pending post.

**Independent Test** — Open real notification links in a signed-out browser and exercise valid, stale and repeated actions.

1. **Given** an eligible reviewer email, **when** the reviewer opens an action and confirms it for the current message, **then** the decision is recorded and a status is displayed without requiring sign-in.
2. **Given** a sender's waiting email, **when** its recipient opens it, **then** they may view or withdraw the pending message within the scope of that email.
3. **Given** an item is already resolved, **when** a second recipient follows an action link, **then** the result is unchanged and the page shows an already-resolved status without displaying held content.

### User Story 6 - Route posts through an organization classifier (Priority: P2)

A platform administrator verifies an approved classifier destination and uses it to handle clear decisions while people review uncertain cases.

**Independent Test** — Use an authorized classifier with configurable verdicts and failure responses.

1. **Given** an approved destination, **when** a channel administrator selects **Test**, **then** they see the service status, elapsed time and bounded diagnostic output from a sample submission.
2. **Given** a classifier returns approve, reject or review for the current version, **when** the result arrives, **then** Zulip applies an automatic decision or leaves the item queued with its reason.
3. **Given** the classifier fails or a verdict arrives for an obsolete version, **when** reviewers inspect the current item, **then** they can review it and the obsolete verdict cannot change it.

### Edge Cases

- Policy changes affect future sends. Pending items retain their review requirement. Active review must always have an eligible review group.
- At the pending limit, the next send that would be held fails. Sends that qualify for immediate delivery continue normally.
- A claim expires after 30 minutes without action. On release, expiry or loss of reviewer eligibility, a cross-channel recipient loses access and the item returns to its channel's unclaimed queue.
- Concurrent decisions, withdrawal and expiry produce one terminal outcome. If current delivery permissions or the destination prevent approval, nothing is delivered and the reviewer sees the failure.
- Messages still pending 14 days after original submission expire even if claimed or edited. Stale email actions and late classifier results cannot change a terminal outcome.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Channel and organization administrators MUST be able to configure Message review in **Channel settings → Permissions**. Review defaults to off for existing and new channels. Policies hold guests, guests and members younger than the organization’s existing new-member threshold, or everyone subject to exemptions.
- **FR-002** — The reviewer group MUST use existing channel permission group semantics and default to the channel administrators. Active review MUST reject a configuration with nobody eligible to review. Reviewers MUST receive the **Review queue** sidebar entry and reviewer notification settings if they review at least one channel.
- **FR-003** — Organization administrators, moderators and members of the channel's selected skip-review group MUST be exempt. A bot MUST follow its owner's eligibility. User-defined and system groups MUST be selectable as skip-review groups.
- **FR-004** — Review MUST follow ordinary send checks. A held submission MUST return a pending acknowledgment and held-item reference distinct from a delivered message reference. The default configurable pending limit MUST be 20 per sender per organization.
- **FR-005** — The sender MUST see their pending post at its original position, with live **Waiting for review** or **In review** status, and MUST be able to edit its content, topic and attachments any number of times or withdraw it through the normal message UI.
- **FR-006** — Pending content, attachments, existence and metadata MUST be private to the sender and authorized reviewers within Zulip. Configured classifier processing is an authorized disclosure. Subscriber-facing message fetches, feeds, search, unread counts, Inbox, Recent conversations, notifications and digests MUST exclude it. Mentions, group mentions and alert words MUST produce recipient notifications only after approval, based on the approved content and ordinary notification settings.
- **FR-007** — The web and mobile queue MUST list pending items from the reviewer's channels and items handed to them, oldest first. Items MUST show channel, topic, sender, original send time, rendered current content, attachments, claim state and classifier verdict, reason or error as applicable. The queue MUST reflect live changes and provide an authorized history of creation, edits, claims, releases, hand-offs with notes, classifier results and outcomes. Review clients MUST receive initial pending items or counts appropriate to their users and live additions, updates and removals within those users' permissions.
- **FR-008** — A channel reviewer MUST be able to claim or directly resolve an unclaimed item. Only the active claimant can resolve a claimed item through human review. A claimant or organization administrator MUST be able to release a claim. Other authorized reviewers MUST see who claimed it. A claimant MUST be able to hand it off with an optional note to an eligible reviewer in the same organization, even outside the channel. A hand-off MUST transfer the claim and grant item-only access for its duration.
- **FR-009** — Reviewers MUST be able to bulk approve or reject up to 50 selected items across channels. Eligibility and current version MUST be checked per item, with individual outcomes for items that cannot be resolved.
- **FR-010** — Approval MUST deliver the current content, topic and attachments exactly once using normal delivery, with the original sender and send timestamp. Approved messages MUST support ordinary replies, reactions, edits, moves and deletion.
- **FR-011** — **Approve & trust** MUST approve and add the sender to the configured skip-review group without requiring group management permission. If no group exists for this purpose, the first successful trust action MUST create a group named “<channel name> trusted senders” owned by the channel administrators. The action MUST be unavailable when a system group is selected.
- **FR-012** — Rejection MUST remove the pending post from the queue and show the sender “Your message to #channel was not approved” with the optional reason. After 14 days, pending items MUST be rejected with “Expired.” Rejected and expired content, including historical revisions, MUST be removed from review records after 30 days. Audit metadata MUST remain available to authorized administrators under normal audit retention.
- **FR-013** — Organization administrators MUST be able to set a default approved classifier. Channel administrators MUST be able to inherit it, choose a different approved destination or disable it. An authorized sample test MUST show the HTTP status if available, elapsed time and up to 2,000 characters of safe diagnostic output. Self-hosted operators MUST be able to authorize internal classifier services.
- **FR-014** — An enabled classifier MUST receive the held-item reference, organization, channel, topic, message text, sender identifier, role and account age in days, and attachment names and sizes for every submission and edit. Current approve and reject verdicts MUST resolve automatically, and review verdicts MUST leave the reason in the queue. Human review MUST remain available after an error or a 10-second timeout. Connection errors and server failures MUST be retried once after 30 seconds while the version remains current and pending.
- **FR-015** — Reviewers MUST see a live queue badge and receive opt-in mobile push and digest email while unclaimed items wait in their channels, at most once per notification type per 10 minutes. Push MUST carry counts and channel names only. Email MUST list the channel, topic, sender and content at send time and provide **Approve**, **Reject**, **Open** and **Approve & trust** where eligible.
- **FR-016** — A sender who remains offline for 15 minutes after submission MUST receive a single waiting email for the item if it still awaits review. It MUST provide **View** and **Withdraw**.
- **FR-017** — Email links MUST allow signed-out use and grant only the recipient's authorized action for that item. Opening or previewing a link MUST leave the item unchanged until the recipient explicitly confirms an action. Actions MUST honor current permissions, claim ownership and message version. The first valid terminal decision MUST win. Following a link after resolution, withdrawal or expiry MUST grant no access to content or actions. Reviewer email decisions MUST be attributed to the review team in user-facing status and recorded as email actions in the audit trail.
- **FR-018** — Audit records MUST capture channel review settings changes with the actor and old and new values, resolution with item reference, actor, outcome and channel of action, and group membership changes when a sender is trusted. Analytics MUST report daily held volume, median resolution time, approval and rejection ratio, and shares resolved through classifiers and email.
- **FR-019** — Cloud availability MUST be gated for design partners from 2027-02-01 and enabled generally at beta on 2027-03-08. Self-hosted availability MUST begin with Server 12.0, including 12.0-beta1, without extra setup for human review. New organizations with open sign-up MUST show administrators a suggestion to enable new-member review in #general. GA targets 2027-05-17.
- **FR-020** — Scope MUST be limited to channel sends and edits of pending messages. Direct messages, review of ordinary posted-message edits and built-in classification are out of scope. The existing **Report message** flow MUST continue to handle reports of posted messages.

### Key Entities *(include if feature involves data)*

- **Channel review settings** — Policy, reviewer group, skip-review group and classifier choice for a channel, plus the organization defaults it uses.
- **Held message** — A sender's pending submission, destination, original timestamp, current revision and attachments, with a lifecycle ending in approval, rejection, withdrawal or expiry. Approval links it to the delivered message.
- **Claim and hand-off** — Temporary reviewer ownership with an inactivity deadline and optional hand-off note.
- **Review history and resolution** — A record of activity and the final outcome, including actor, time, reason and source.
- **Classifier result** — The version-specific verdict, reason or failure from an authorized organization service.
- **Email action authorization** — Time-limited permission for an intended recipient to view or perform a specific action on one item.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At GA, the median elapsed time from hold to approval in design-partner organizations is under 10 minutes for messages held during their working hours.
- **SC-002** — At GA, fewer than 1% of approved messages in design-partner organizations are subsequently deleted by moderators, measured over the same observation window.
- **SC-003** — In acceptance testing, zero pending, rejected, expired or withdrawn posts appear on subscriber-facing surfaces, including mention notifications, digests and attachment access.
- **SC-004** — At least 90% of participating design-partner reviewers complete a mobile email approval on their first attempt without signing in or asking for help.
- **SC-005** — Reviewers can submit a mixed-channel batch of 50 eligible items and see a definitive outcome for every selection.

## Assumptions

- **Withdrawal and drafts** — Offer **Restore to compose** after withdrawal. Withdrawal by itself creates no draft and changes no draft count.
- **Approval history** — Defer per-sender approval counts. Reviewers can consult the individual item's history.
- **Bulk decisions** — Allow mixed-channel selection with per-item checks and results.
- **Naming** — Use **Message review** for the feature and **Review queue** for the destination.
- **Privacy and urgency** — Resolve the conflict with immediate mention notifications in favor of preapproval privacy. Senders can use an independently permitted conversation for urgent contact.
- **Email authorization** — Use recipient- and action-scoped authorization and a signed-out confirmation screen. Forwarding email is a disclosure by its recipient. A terminal status may be shown without held content. Switching to another eligible action before confirmation requires authorization for that action. Completed decisions are final. Record recipient attribution internally alongside the review-team label.
- **Classifier authorization** — Channel administrators choose from destinations approved for the deployment. Hosted deployments require approved external destinations. Self-hosted operators can explicitly approve internal destinations. Samples use synthetic content. The service receives only the specified fields and its diagnostics are visible only to authorized settings administrators. A verdict for the current revision may resolve a claimed item. The claim then ends.
- **Cross-channel delegation** — A hand-off authorizes review of that item and its attachments even when the recipient cannot access the channel. Further hand-offs require another eligible reviewer. Trust in a shared group may exempt the sender in other channels using that group. The reviewer sees the scope before confirming.
- **Measurement** — Use each partner's agreed working hours and a 30-day follow-up window for moderator deletions. The first-attempt mobile completion target is an acceptance assumption.
- **Dependencies** — The feature depends on existing channel and group permissions, sender eligibility and delivery behavior, notification infrastructure, mobile client support, and any classifier operated by the organization. Published client contracts and API changes require the usual compatibility documentation and changelog.
