# Feature Specification: Message Review

**Feature Branch** — None (detached checkout)  
**Created** — 2026-12-09  
**Status** — Draft  
**Input** — Approved Message Review PRD, design review 2026-12-03.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Let new members post subject to review (Priority: P1)

Channel administrators can welcome contributions while reviewers check posts before delivery.

**Independent test** — Enable new-member review and send as a new member, an established member and a user without posting permission.

1. Given a permitted new member, when they post, then they see **Waiting for review**, reviewers see the item, and ordinary subscribers receive no content or activity.
2. Given a pending post, when the sender edits its topic, content or attachments, then authorized views update live. When the sender withdraws it, the item disappears and the sender can restore it to compose.

### User Story 2 - Share review work (Priority: P1)

Reviewers use a single queue on web or mobile, claim work, and route specialized questions to a colleague.

**Independent test** — Seed items in two channels and use reviewers with overlapping and distinct assignments.

1. Given two simultaneous claims, when they are processed, then one succeeds and the sender sees **In review**.
2. Given a claimed item, when it is handed off to an eligible colleague from another channel, then the colleague can resolve it or hand it onward.
3. Given a reviewer authorized to decide, when they approve, then the current reviewed revision is delivered once under the original sender and timestamp. When they reject, only the sender receives the decision and optional reason.
4. Given selected items across channels, when a reviewer submits a bulk decision, then eligible items resolve and failures are reported individually.

### User Story 3 - Decide from email and trust senders (Priority: P2)

TAs can act from a phone without signing in and exempt a trusted student from future review.

**Independent test** — Open a reviewer digest and a separate sender reminder in a signed-out browser.

1. Given a valid reviewer link and an eligible skip-review group, when the reviewer confirms **Approve & trust**, then the message is delivered and the sender joins the group.
2. Given a sender link, when opened, then the recipient can view or withdraw their own pending post. Reviewer actions are unavailable.
3. Given competing email decisions, when both are confirmed, then the first authorized decision wins and the later click shows the outcome.

### User Story 4 - Use an organization classifier (Priority: P3)

Administrators can validate their own classifier and leave uncertain posts for human reviewers.

**Independent test** — Test an authorized classifier destination and exercise all verdicts, a timeout and an edit during classification.

1. Given a configured classifier, when **Test** runs, then the administrator sees status, elapsed time and a bounded diagnostic.
2. Given an approve, reject or review verdict, when it matches the current pending revision, then the item is delivered, rejected or kept for review, respectively.
3. Given a timeout or a result for a superseded revision, when it arrives, then the current item remains eligible for human review unless separately resolved.

### Edge Cases

- Existing posting checks run before review. If delivery permission is lost before approval, show the reviewer the failure and leave the item pending.
- Concurrent decisions and withdrawals validate current state. Approval requires the revision the reviewer saw, including from email and in bulk.
- Claim release, lapse or reassignment ends the former assignee’s temporary access. Release claims when assignees lose reviewer eligibility.
- Policy changes affect future sends. Existing pending items remain reviewable until resolved, withdrawn or expired.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Channel and organization administrators configure review under **Channel settings → Permissions**. Policies are **Off** (default for existing and new channels), **Guests**, **New members** (guests and members younger than the existing organization threshold), and **Everyone**. Organization administrators manage the threshold.
- **FR-002** — Use existing channel group permission semantics for reviewer eligibility. Default to channel administrators and disallow **Nobody** while review is enabled. Organization administrators can configure any channel and release any claim. Content access requires sender ownership, channel review authority or an authorized hand-off.
- **FR-003** — Administrators, moderators and members of the channel’s skip-review group bypass review, subject to ordinary posting checks. Apply the owner’s review rules to bots. Administrators may select an existing organization group, including a system group, for skip-review.
- **FR-004** — A held send succeeds with a pending result and held-item reference. Only the sender sees the pending entry in the feed at its original position. The default server-configurable cap is 20 pending posts per sender per organization. A send exceeding it fails with an explanation.
- **FR-005** — Senders can edit pending topic, content and attachments repeatedly through the normal edit experience, or withdraw. Authorized views update live. Claims change the sender label from **Waiting for review** to **In review**, and release reverses it. Withdrawal removes the item and offers **Restore to compose box**.
- **FR-006** — Keep pending and rejected content and attachments confidential to the sender and authorized reviewers, with an authorized classifier as an explicit processor. Ordinary subscribers see no held activity in search, unread counts, Inbox, Recent conversations, message retrieval, notifications, previews or digests. Apply mentions, group mentions and alert words to the approved revision at delivery.
- **FR-007** — Anyone reviewing at least one channel gets reviewer notification settings and an oldest-first **Review queue** across their channels and hand-offs on web and mobile. Show live counts, channel, topic, sender, original time, rendered current content and attachments, classifier status and reason, and claim state.
- **FR-008** — A channel reviewer may claim an unclaimed item. Other channel reviewers see the assignee. The assignee or an organization administrator can release the claim. Claims lapse after 30 minutes of inactivity. The assignee may hand off to any active reviewer in the organization with an optional note. The new assignee’s claim window restarts and grants access to that item, including authority to resolve it or hand it onward.
- **FR-009** — Assignees can approve, approve and trust, or reject with an optional sender-visible reason. Channel reviewers can claim and resolve unclaimed items in one step. Support bulk approve or reject for up to 50 items with item-level eligibility checks and outcomes.
- **FR-010** — Approval delivers the current reviewed content, topic and attachments once as an ordinary message under the original sender and original send time. Normal reactions, replies, edits, moves and deletion then apply.
- **FR-011** — **Approve & trust** approves and adds the sender to the configured skip-review group without requiring general group-management permission. If absent, create **‹channel name› trusted senders** under channel administrator management. Hide the action for system groups. For an existing shared group, disclose the scope of membership and require group-owner delegation for review-driven additions.
- **FR-012** — Rejection informs the sender and displays the reason, if supplied. Automatically reject items still pending after 14 days from initial send with **Expired**. Retain rejected and expired content for restricted history for 30 days after resolution, then remove the content and held attachment references. Keep content-free audit metadata under ordinary audit retention.
- **FR-013** — Send one waiting email with **View** and **Withdraw** when the item remains pending and the sender has been offline for 15 minutes after it was held. Respect reviewer push and digest preferences and send at most once per delivery method per reviewer per 10 minutes while their channels have unclaimed work. Push carries counts and channel names. Digests show waiting items with channel, topic, sender, content snapshot and **Approve**, **Reject**, **Open**, and **Approve & trust** where available.
- **FR-014** — Signed-out email links are scoped to the intended recipient, item and allowed actions. Enforce current eligibility and claims. Opening a link shows the current item or minimal terminal outcome. Explicit confirmation changes state. A later click cannot change a completed decision. Record the authorized actor, review team where applicable, and email source.
- **FR-015** — Organization administrators configure the default classifier. Channel administrators can inherit, override or disable it. Test and live calls follow deployment-controlled destination rules. Self-hosted operators can authorize internal classifiers. Share held identifier, organization, channel, topic, text, sender ID, role and age, and attachment names and sizes with the selected processor. Keep attachment bytes and action credentials in Zulip.
- **FR-016** — Classify on hold and after every edit. Apply approve and reject verdicts to the matching pending revision under the classifier’s identity. A review verdict leaves the item queued with its reason. Show a failure status and keep human review available if a call fails, returns an invalid result or exceeds 10 seconds per attempt. Retry once after 30 seconds for connection or server errors while the revision is pending. Humans can act during classification.
- **FR-017** — The classifier **Test** uses a synthetic sample and the same destination and verdict rules as live review. Show response status, elapsed time and up to 2,000 characters of sanitized output.
- **FR-018** — Give authorized reviewers append-only history for creation, edits, claims, releases, hand-offs (from, to and note), classifier outcomes, resolutions and withdrawal. Keep internal review notes from senders. Audit settings changes with old and new values, decisions with actor and source, and trust membership changes. Measure daily hold volume, median resolution time, approve/reject ratio, and shares resolved by classifier and email.
- **FR-019** — Supported clients can recover sender pending items and reviewer counts on reconnect and receive live authorized additions, updates and removals. Revocation removes items from previously authorized active views. Publish client behavior and compatibility changes.
- **FR-020** — Enable Cloud design partners behind a flag from 2027-02-01. Make the feature available by default for Cloud and Zulip Server 12.0-beta1 on 2027-03-08 and target GA on 2027-05-17. Self-hosted 12.0 includes it without extra setup. Suggest new-member review for #general to administrators of new open-sign-up organizations.

### Key Entities *(include if feature involves data)*

- **Channel review settings** — Policy, reviewer group, skip-review group and classifier choice, with organization threshold and classifier defaults.
- **Held message** — Organization, channel, sender, sending client, editable revision, attachments, original send time, claim and classification, state and terminal outcome. Approval links it to its delivered message.
- **Review history entry** — Actor, time, action and relevant details for one item.
- **Email action authorization** — Time-limited authority for an intended recipient, item and permitted actions.
- **Classifier result** — Verdict, reason or failure for a particular revision.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Design partners achieve median hold-to-approval under 10 minutes during local working hours at GA.
- **SC-002** — Moderators subsequently delete fewer than 1% of approved design-partner posts in the GA measurement cohort.
- **SC-003** — Ordinary subscribers receive zero held or rejected post disclosures in acceptance tests covering content, attachments, counts, searches and notifications.
- **SC-004** — Authorized reviewers can approve or reject, and can approve and trust when eligible, from a phone email with one confirmation and zero sign-ins.
- **SC-005** — Each successful approval in concurrency tests delivers exactly one message. Stale or unauthorized actions create zero additional deliveries or trust changes.

## Assumptions

- Use **Message Review** for the feature and **Review queue** for the surface. Exclude direct messages, edits to delivered messages and built-in classification. **Report message** remains available for delivered posts.
- Offer restoration to compose without automatically creating a Draft. Omit prior approval counts. Allow bulk decisions across channels.
- Confidentiality takes precedence over the PRD’s immediate mention alerts. Defer them to delivery. Scoped email links and confirmation replace the shared key and action on open. Links expire no later than 14 days from hold, and mutation authority ends sooner upon resolution, withdrawal or loss of access.
- A hand-off grants item-level access. The recipient’s claim grants no additional channel access. Shared trust group changes require delegated authority because they can affect multiple channels.
- Deployment operators control permitted classifier destinations, including explicit authorization for self-hosted internal endpoints. Inform senders when their held content goes to the organization’s classifier.
- Depend on existing posting permissions, group semantics, attachment protections, notifications and audit facilities, and on mobile client support for the queue. Each design partner supplies its working-hours schedule. GA reporting records the approval cohort and moderator-deletion observation window.
