# Feature Specification: Moderation appeals

**Feature Branch**: Detached checkout  
**Created**: 2026-12-23  
**Status**: Draft  
**Input**: Approved Moderation Appeals PRD v1.3. Hosted design-partner beta is targeted for 8 February 2027 and general availability for 6 April 2027.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Contest a decision while suspended (Priority: P1)

Jonas receives a suspension email with a case reference and a deadline. He signs in, reads the original decision and post, and explains why a reply he received changes the meaning of his post.

**Why this priority**: Suspension currently prevents the person most affected from presenting their account.

**Independent Test**: Start with a suspended member and a recorded decision. From the decision email, file an appeal with a quote, screenshot and post link, leave, then return to answer the team.

**Acceptance Scenarios**:

1. **Given** two eligible decisions, **when** Jonas signs in, **then** My appeals lists two references, deadlines and filing actions, and filing against one leaves the other untouched.
2. **Given** an open appeal, **when** Jonas follows a reply notification, **then** he can read and answer in the same thread, including after the filing deadline. An attempt to open an unrelated page returns him to My appeals.
3. **Given** a successful reversal of his only suspension, **when** the outcome takes effect, **then** Jonas receives the team's reason and immediately regains ordinary access.

### User Story 2 - Contest a notice outcome without an account (Priority: P1)

Clara receives an outcome email after staff leave reported content up. She can challenge that choice without creating an account.

**Why this priority**: Reporters currently have no in-product route to challenge inaction.

**Independent Test**: Close a notice with No action, follow the reporter's email, verify the notice address and submit an explanation.

**Acceptance Scenarios**:

1. **Given** a notice closed with No action, **when** Clara verifies her email, **then** the case identifies her as a notice submitter and shows the decision about the reported post.
2. **Given** access granted in one browser, **when** 30 days elapse, **then** Clara must verify again before reading the thread or downloading the case file.
3. **Given** an overturned no-action decision, **when** Clara receives the reason, **then** staff can find the content back in review with the appeal attached.

### User Story 3 - Obtain an independent decision (Priority: P1)

A Marketplace category moderator picks up a colleague's case, reads the decision history and evidence, asks one question of all parties, then confirms a reasoned outcome.

**Why this priority**: Filing has little value unless an independent reviewer can give effect to a remedy.

**Independent Test**: With a filed Marketplace case and two category moderators, attempt to decide as each moderator and verify the effect on the original restriction.

**Acceptance Scenarios**:

1. **Given** a suspension issued from a Marketplace flag, **when** the appeal arrives, **then** the Marketplace team can pick it up and the original actor cannot decide, including if that actor is an admin.
2. **Given** a removed post, **when** a reviewer confirms Modify with a reason, **then** the post is recovered but hidden, the outcome is recorded once, and every party receives the reason under the team name.
3. **Given** an application failure, **when** the reviewer revisits the case, **then** they can distinguish a recorded decision from an applied remedy.

### User Story 4 - Represent a party (Priority: P2)

A member forwards their private decision email to Sami. Sami uses his own verified email to file for the member without supplying legal paperwork.

**Why this priority**: Representation gives members practical help preparing a submission.

**Independent Test**: Follow a forwarded invitation from a new browser and compare the representative's submission in both parties' views.

**Acceptance Scenarios**:

1. **Given** the forwarded invitation, **when** Sami enters the reference at /appeals, presents the invitation and verifies his address, **then** he joins as representative and the member sees his evidence and explanation.
2. **Given** a case download, **when** either party opens it, **then** both can read the same decision, submissions and team replies without learning which individual moderated the case.

### User Story 5 - Report on appeals (Priority: P2)

A visitor checks the public register, and an admin prepares the yearly transparency report.

**Why this priority**: Sites need to account for both appealed and unappealed decisions.

**Independent Test**: Compare a year's public results with the admin CSV for the same filters, including an unappealed decision and a decided case.

**Acceptance Scenarios**:

1. **Given** multiple years of cases, **when** a visitor selects a year and outcome, **then** only matching rows appear and no row identifies a participant or reproduces content.
2. **Given** the public register is disabled, **when** an admin prepares the annual report, **then** the admin can still export the reporting data.

### Edge Cases

- At the filing deadline a party may still file. After it, new filings close. Two simultaneous filings on one decision produce one shared appeal.
- An expired silence remains appealable. Reversal records the correction even when no active restriction remains. A remedy for one decision must preserve independent later restrictions or removals.
- If the original actor is the only eligible reviewer on both teams, the case awaits an independent reviewer and admins see the assignment problem.
- Missing historical content or unavailable evidence is labelled as such. Current content must never be presented as the historical version.
- A deleted member can use their private decision invitation and verified contact address. A successful appeal cannot recreate the account.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Assign every recorded statement a unique, stable, short reference such as DSA-2027-000412, numbered sequentially within the decision year. Keep one decision per reference and at most one appeal per decision.
- **FR-002** Provide a No action option in the notice conversation. Closing it this way records a no-action decision about the notice's post and sends the outcome to its submitter.
- **FR-003** Eligible suspension, silence, post-hidden, post-removed and notice outcome messages must include the reference, deadline and an “Appeal this decision” link in place of the configured appeal email instructions. Preserve email instructions for chat and when built-in appeals are off.
- **FR-004** Allow filing through the deadline measured from the original decision, even after its restriction ends. Admins set the window via dsa_appeal_window_days (default and minimum 180 days).
- **FR-005** My appeals (/my/appeals) must list the signed-in member's eligible decisions and ongoing appeals, with status and a link to each case. Reviewers with access to the member's admin page can reach their other cases there, subject to case permissions.
- **FR-006** Parties are the affected member, all submitters whose notices led to the decision, and admitted representatives. A signed-in affected member can open their case directly. At /appeals or /appeals/case/:reference, an accountless party verifies their own address using the existing six-digit notice-code experience. Grant browser access to that case for 30 days, then require fresh verification.
- **FR-007** Match verified notice addresses to the submitter role. A holder of a party's forwarded private invitation may join as representative with their own verified email, without proof of legal authority. A public reference identifies the case but cannot establish delegation (see Assumptions).
- **FR-008** Show parties and authorized reviewers the decision type, rule, facts, date, affected account, content as decided, status, evidence and one shared conversation. Only case participants and authorized reviewers can access the conversation, attachments and downloads.
- **FR-009** Filing requires 50–20,000 characters inclusive and allows zero to ten evidence items. Reject submissions outside either limit with a correction message and preserve the draft. Parties and reviewers can reply repeatedly while the case is open, using formatting, quotes, uploads and drafts.
- **FR-010** Accept uploads, external links with ordinary link previews, and relative or same-site links to posts and topics. For a permitted forum link, capture author, date, category and full post text at submission (first post for a topic). Show the same card to parties and reviewers, including after edits, hiding or deletion. Support evidence in replies as well as at filing.
- **FR-011** Suspended members with an appealable decision or an open case can use every normally available sign-in method, including password, social sign-in, passkey and email code. Preserve normal session lifetime. Replace site navigation with the appeals layout and redirect unrelated pages to My appeals. Limit reads, writes, drafts, uploads and notifications to the member's appeals throughout the session.
- **FR-012** End restricted access on sign-out or loss of the last qualifying case and filing window. On suspension expiry or reversal restore ordinary member access. Upholding a suspension preserves restricted access while eligibility lasts.
- **FR-013** Provide Review → Appeals with status, decision-type and age filters. Route by the originating review item's category, including account measures taken from a flag. Use that category's moderation groups when present and enabled, otherwise use the appeals group.
- **FR-014** Members of the receiving team and admins can pick up and decide cases. Exclude the original actor from pickup and decision. Try another team member, then the appeals group. Admins and appeals group members may reassign to eligible reviewers.
- **FR-015** Reviewers see who flagged, review scores, staff notes, actor and time, statement of reasons, assignments, submissions and outcome together in chronological order. Track filed, party joined, evidence added, assigned, decided and applied events. Record reassignment, decision (reviewer, case, outcome) and application (system, case, action) in the staff action log.
- **FR-016** Require an independent reviewer's reason and confirmation for Uphold, Overturn or supported Modify. Uphold leaves the original measure in place. Apply the following remedies automatically, without requiring a second staff action.

| Original decision | Overturn | Modify |
| --- | --- | --- |
| Post hidden | Unhide | Unavailable |
| Post removed | Recover | Recover and hide |
| Silence | End silence | Set an earlier end date |
| Suspension | End suspension | Set an earlier end date |
| Account deleted | Record reversal and invite the person to register again | Unavailable |
| No action | Reopen content review with the appeal attached | Unavailable |

- **FR-017** Show open, under review and decided status. Show “Outcome applied” only after success. Retry a failed application for up to 24 hours, prevent duplicate effects, and leave exhausted failures visible to staff.
- **FR-018** Send the reason and outcome to every party by member notification or, for everyone else, email. Notify members of replies and send accountless participants new-reply digests with a case link at most once per hour. Attribute reviewer messages and decisions to the site or category moderation team on every party-facing surface.
- **FR-019** Parties and authorized reviewers can download an HTML case file at /appeals/case/:reference/file.html at any time they have access. Include the party-visible decision chronology followed by the shared thread. Keep original actor, reviewer identities and staff-only history private across case views, downloads, notifications and emails.
- **FR-020** At /appeals/register list every in-scope case, including unappealed decisions. Publish only reference, decision date, decision type, community rule, appealed indicator, outcome and elapsed days from filing to decision. Leave inapplicable fields blank. Support year and outcome filters. Exclude identities, content and free-text reasons.
- **FR-021** Give admins a CSV of the same fields and filters and a dashboard showing filings, percentage overturned and median days to decision by decision type. Only admins may export or configure appeals.
- **FR-022** Ship in core with dsa_appeals_enabled off by default and dependent on dsa_reporting_enabled. Default dsa_appeals_group to moderators, dsa_appeals_category_moderators to on, and dsa_appeals_register_enabled to on. The register requires both appeals and public register settings. At general availability prompt admins with a configured appeal email to enable appeals.
- **FR-023** Assign references to existing statements. On activation make supported recorded decisions still within their original window available immediately. Exclude decisions without a statement, chat appeals, account restoration, AI triage and management of external dispute proceedings. Show Article 21 dispute-settlement links on the case page.

### Key Entities

- **Decision and statement of reasons** — the original action or no-action finding, linked notices, affected account, decision-time content, rule, facts, originating review, reference and filing deadline.
- **Appeal case** — one decision's shared thread, parties, evidence, receiving team, assignee, review status, reasoned outcome and application status.
- **Case party** — an affected person, notice submitter or representative with access to a specific case through an account or verified email.
- **Evidence item** — a submission's file, external link or dated forum-content snapshot.
- **Case event** — a dated action with staff attribution and a party-visible description where appropriate. Register entries summarize decisions without identifying participants.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** At partner sites the median elapsed time from filing to decision is under five days.
- **SC-002** At least 90% of partner appeals reach a reasoned decision within 14 days of filing. Include still-open overdue cases in the denominator.
- **SC-003** Appeal email volume to the configured mailbox falls at least 80% against an equal-length pre-activation period on the same partner sites.
- **SC-004** In acceptance testing, each of the four party/reviewer journeys above can be completed from the decision message or review queue without contacting support. Reviewers identify the original decision and evidence from the case alone.
- **SC-005** For every supported remedy in the outcome table, the expected state and notification can be verified after a single reviewer confirmation. Across all tested party surfaces, zero original moderator or reviewer identities are disclosed by the feature.
- **SC-006** For a reporting year containing appealed and unappealed decisions, the register and admin export agree on every published field for every matching decision.

## Assumptions

- The register covers all years. Use the browser's preferred supported language for accountless parties, falling back to the site language. This localizes interface text and leaves submissions in their original language.
- Fourteen days is a service target. Reviewers can explain delays in the thread, but an update does not extend the target or reset the reporting clock. For yearly reporting use decision year; for overturn rate use overturned appeals divided by decided appeals.
- Admins configure Article 21 links for their jurisdiction. External settlement itself remains outside v1.
- The explicit day-one rollout takes precedence over the exclusion of pre-activation decisions where a statement already exists. Backfilling a reference does not restart the filing window.
- The public register publishes the same references that people read to support. To reconcile public lookup with a private thread, assume an unmatched email must also present the private invitation from the forwarded decision message. This narrows the PRD's reference-plus-any-verified-email rule while retaining representation without paperwork.
- The downloadable shared record uses the same chronology as staff review with staff-only entries and attribution omitted. Moderator anonymity takes precedence over the request for an identical staff and party file.
- Evidence snapshots preserve what can be shared with the case. The decision's own historical snapshot is available as decision context. For other forum links, a party cannot use a card to disclose restricted material to people who lack access to it; show an unavailable item consistently to the case instead. Apply the ten-item limit per submission, including replies.
- A timely filed case stays accessible until decided even if the filing window expires. A decision closes filing for that case. Fourteen days does not automatically close it. A historical restriction can be corrected without reviving it.
