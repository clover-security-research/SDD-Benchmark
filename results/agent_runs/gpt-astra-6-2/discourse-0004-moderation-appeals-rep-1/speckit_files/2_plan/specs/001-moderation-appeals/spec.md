# Feature Specification: Moderation appeals

**Feature Branch**: Detached checkout, feature directory `001-moderation-appeals`

**Created**: 2026-12-23

**Status**: Draft

**Input**: Approved Moderation Appeals PRD v1.3. Deliver an in-site complaint process in Discourse core so affected people and notice submitters can contest a specific decision, obtain independent review, and keep the reasons for the result.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Contest a suspension (Priority: P1)

A suspended member follows the link in their suspension email, sees the post as it stood when the team acted, and explains why the decision should change.

**Why this priority**: Suspension currently cuts off the very access needed to contest it.

**Independent Test**: Give a suspended member two recorded decisions. Have them sign in, appeal one with a quotation and a screenshot, and return later to answer a reviewer.

**Acceptance Scenarios**:

1. **Given** two eligible decisions, **when** the member signs in, **then** My appeals lists each reference and deadline and filing against one leaves the other available.
2. **Given** an open case, **when** the member saves a draft, returns and posts evidence, **then** the submission appears in that case and a reviewer reply generates a case notification.
3. **Given** an active suspension, **when** the member visits an unrelated topic or attempts an ordinary forum action, **then** page navigation returns to My appeals and the unrelated action cannot take effect.

### User Story 2 - Challenge a notice outcome or represent a party (Priority: P1)

A reporter can challenge a decision to leave content up without registering. A representative can file for a party without submitting a legal mandate.

**Why this priority**: Email-only appeals exclude accountless reporters and fragment submissions from representatives.

**Independent Test**: Close a notice with No action, open the outcome email as the reporter, then admit a representative forwarded access by the reporter.

**Acceptance Scenarios**:

1. **Given** a reporter’s outcome email, **when** the reporter verifies their matching email with a six-digit code, **then** they can read the decision and file as a notice submitter.
2. **Given** access forwarded by a party, **when** a representative verifies their own email, **then** they can contribute to the same conversation and both see the same submissions.
3. **Given** expired browser access, **when** a party returns after 30 days, **then** fresh verification restores access to that case and its existing history.

### User Story 3 - Decide and apply an appeal (Priority: P1)

A category reviewer reads the original record, asks a question under the team name and gives a reasoned decision. The remedy takes effect without a second moderation action.

**Why this priority**: An independent decision and an applied remedy complete the complaint process.

**Independent Test**: File an appeal against a suspension originating in Marketplace. Let an eligible colleague of the original moderator overturn it and verify the member can use the forum again.

**Acceptance Scenarios**:

1. **Given** an appeal routed to Marketplace, **when** its original moderator and another eligible reviewer open the queue, **then** only the independent reviewer can pick it up and decide it.
2. **Given** a reviewer’s question and final decision, **when** a party reads the thread, notification and downloaded file, **then** each identifies the reviewing team and preserves the reason while protecting individual staff identities.
3. **Given** each decision type in the remedy table, **when** a reviewer confirms a supported outcome with a reason, **then** the specified change occurs once and its application is recorded.

### User Story 4 - Account for decisions publicly (Priority: P2)

A visitor checks how many decisions led to appeals. An admin uses the same figures in the annual transparency report.

**Why this priority**: Public accountability and consistent reporting depend on the decision records, including cases nobody appealed.

**Independent Test**: Use appealed and unappealed cases spanning two years. Compare filtered register rows to the admin export and the decided-case totals.

**Acceptance Scenarios**:

1. **Given** the register is enabled, **when** a visitor filters by year and outcome, **then** matching rows show the public reporting fields only.
2. **Given** an admin selects the same period, **when** they export the figures, **then** the CSV agrees with the register and the dashboard can break down the results by decision type.

### Edge Cases

- At the filing deadline a party can still file. After it passes, a timely open appeal continues through decision even when the original restriction has expired.
- Concurrent submissions for one decision share one appeal. A second confirmation or retry cannot reverse another decision or apply the same remedy twice.
- If every available reviewer made the original decision, the case awaits independent assignment. Admin status does not waive independence.
- An unavailable evidence target yields an unavailable item without disclosing private text or metadata. Later edits to a successfully captured item do not rewrite the submission.
- If the original restriction has ended or a newer restriction exists, record the outcome against the original decision and preserve the newer restriction.
- A deleted member can participate through verified email. Overturning deletion records the result and sends an invitation to register again.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Assign every recorded statement a unique, stable, human-readable reference of the form `DSA-2027-000412`, numbered sequentially within its decision year. Each decision has its own case, including before an appeal is filed.
- **FR-002** Staff can close a notice using **No action** in its notice message. Record that decision against the reported post and send the notice submitter the outcome.
- **FR-003** Suspension, silence, post-hidden, post-removed and notice-outcome messages, including their email versions, must give the case reference, filing deadline and **Appeal this decision** link for eligible decisions. Keep the configured appeal-email instructions when built-in appeals are disabled and for chat decisions.
- **FR-004** Accept filings through the decision time plus the configured appeal window, including for expired restrictions. Give existing statements references on rollout and admit those still within their original window. Decisions lacking a statement cannot be reconstructed for appeal.
- **FR-005** Signed-in affected members can find their own eligible decisions and open appeals at `/my/appeals`. Each entry shows the decision, reference, status and available filing action.
- **FR-006** Support the affected member, all submitters of notices leading to the decision, and representatives. Offer reference entry at `/appeals` and direct entry at `/appeals/case/:reference`. Verify accountless access with the notice process’s six-digit email code. Recognize a matching notice email as a submitter and a matching affected party as such. Admit a party’s invited representative using their own verified email without paperwork. Browser access expires after 30 days and is scoped to the verified case.
- **FR-007** Show parties the decision type, rule, facts, date, affected account, decision-time content, status, evidence cards and one shared case thread. Parties and authorized reviewers can reply while the appeal is open. Keep the case thread and attachments private across all entry points.
- **FR-008** Require 50–20,000 characters inclusive for the filing explanation and accept zero to ten evidence items. Support formatting, quotes, uploads, external links with ordinary previews, and forum post or topic links. Reject an out-of-range filing without creating a partial appeal.
- **FR-009** Capture local post links and topic links (first post) at submission time, including relative and same-site links. For evidence shareable with the case audience, display author, date, category and full text identically to parties and reviewers. Preserve the snapshot across edits, hiding and deletion. Apply the same evidence handling to replies.
- **FR-010** Let eligible suspended members sign in by their usual password, social login, passkey or email code. Give them the appeals layout with case-scoped composer, drafts, uploads and notifications for the normal session lifetime. Enforce this scope on access and actions as well as navigation. Restore usual access when suspension ends. Sign-out ends the session. While suspended, deny ordinary access and end appeal access when no eligible decision or open appeal remains.
- **FR-011** Provide **Review → Appeals** with status, decision-type and age filters. Route by the originating review category, including account decisions from flagged posts. Use its category moderation groups when category routing is enabled and groups exist, otherwise use the configured appeals group.
- **FR-012** Routed team members and admins may pick up and decide a case. Exclude the original decision-maker, including admins, from pickup and decision. Prefer another routed team member, then fall back to the appeals group. Admins and appeals-group members can reassign to eligible reviewers.
- **FR-013** Authorized reviewers see the decision, thread, evidence and a chronological history of flags and scores, flaggers, review notes, staff actions and actors, statement, assignments, submissions and outcome. Staff with appropriate account access can reach the member’s other cases from their admin user page.
- **FR-014** Show open, under review and decided status. To decide, require a supported outcome, a written reason, and confirmation. Uphold preserves the decision. Apply the following remedies automatically against the specific decision.

| Decision | Overturn | Modify |
| --- | --- | --- |
| Post hidden | Unhide | Unavailable |
| Post removed | Recover | Recover and hide |
| Member silenced | End silence | Set an earlier end date |
| Member suspended | End suspension | Set an earlier end date |
| Account deleted | Record outcome and invite registration | Unavailable |
| Notice closed with no action | Return content to review with appeal attached | Unavailable |

- **FR-015** Distinguish a recorded decision from its applied remedy. Start application on confirmation, retry temporary failures for up to 24 hours, and show “Outcome applied” only on success. Leave persistent failures visible to staff for follow-up.
- **FR-016** Notify every party of the outcome and reason by member notification or email for accountless parties. Send accountless parties new-reply digests at most hourly with a case link. Attribute original decisions, reviewer replies and outcome communications to the site or category moderation team on every party-facing surface.
- **FR-017** At any time an authorized party or reviewer can download an HTML case file at `/appeals/case/:reference/file.html`. Include the party-visible chronological record followed by the shared thread. Include Article 21 dispute-settlement links on the case page.
- **FR-018** When enabled, the public register at `/appeals/register` covers all years, filterable by year and outcome. Publish only reference, decision date, decision type, community rule, appealed status, outcome and days from filing to decision. Leave unavailable outcome and duration blank. Exclude usernames, content and free-text reasons.
- **FR-019** Admins can export the same reporting fields as CSV and see counts filed, percentage overturned and median days to decision by decision type. Record filing, joins, evidence, assignments, decisions and application in case history. The staff action log records reviewer, case and outcome for decisions, system actor and action for application, and reassignments.
- **FR-020** Only admins manage appeals settings. Built-in appeals (`dsa_appeals_enabled`) default off and require `dsa_reporting_enabled`. The review group (`dsa_appeals_group`) defaults to moderators, category routing (`dsa_appeals_category_moderators`) defaults on, the window (`dsa_appeal_window_days`) defaults to 180 with a minimum of 180, and the register (`dsa_appeals_register_enabled`) defaults on when appeals are enabled. Turning off the public register preserves admin reporting.
- **FR-021** Target hosted design partners for the 8 February 2027 beta and reporting-enabled sites for 6 April 2027 general availability. At general availability, show admins with a configured appeal email a notice suggesting built-in appeals.

### Key Entities

- **Decision record** — The statement of reasons for one moderation action or no-action notice outcome. It anchors the reference, filing deadline, decision-time context and originating review.
- **Appeal case** — The complaint about that decision, with one shared conversation, participants, routed team, assignment, status, reasoned outcome and application record.
- **Party** — An affected person, linked notice submitter or representative with access to that case through their account or verified email.
- **Submission and evidence** — A party or team message with its filing-time evidence, including stable snapshots and attachments.
- **Case event** — A dated occurrence in the history. The reviewer timeline, party record and public reporting fields each disclose information appropriate to their audience.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** On design-partner sites, median filing-to-decision time is under five days and at least 90% of filings receive a decision within 14 days.
- **SC-002** Design partners receive at least 80% fewer appeals at their configured appeal mailbox during the first full post-launch reporting period than during an equal-length pre-launch period.
- **SC-003** In acceptance trials, an affected suspended member, an accountless reporter and an invited representative can each identify the exact decision, submit their explanation and retrieve the reasoned result without staff reconstructing the case.
- **SC-004** Every supported outcome in the remedy table produces the stated result without a second moderation action in a successful end-to-end trial. No original decision-maker can decide their own case.
- **SC-005** For the same reporting period, all public case rows reconcile with the admin export. Across party-facing pages, messages and downloads, zero staff identities are disclosed as actors in the decision or review.

## Assumptions

- The rollout instruction to include recent existing statements governs historical eligibility. Measure the window from the original decision. Keep timely appeals accessible through resolution. A closed case remains downloadable subject to authorization. Chat uses email fallback, account restoration and AI triage are outside v1, and Article 21 support ends at links.
- The public register publishes sequential references. To preserve private case access, a reference identifies a case but cannot establish representation. A forwarded private invitation from a party or their decision email, plus verification of the representative’s own email, establishes delegation without a signed mandate. A person presenting only a public reference and an unrelated verified email receives no private case material.
- The identical record for parties is the shared chronology and thread. Keep staff-only notes, flagger identities and individual moderator identities in the reviewer history. Preserve decision-time content for the people entitled to the decision; an evidence link alone conveys no permission to share unrelated restricted content.
- Use all years for the register. For accountless parties, use the preferred supported browser language with site-language fallback. Reviewers may explain delays in the thread; the 14-day target and elapsed-time reporting continue unchanged. Admins maintain the Article 21 links to suit the site’s jurisdiction.
- Count elapsed days from filing to the recorded decision. For dashboard reversal rate, divide overturned appeals by decided appeals; modified decisions remain a separate outcome. Evaluate the 14-day target on filing cohorts old enough to have reached day 14, counting still-open overdue cases as misses.
