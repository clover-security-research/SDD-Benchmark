# Feature Specification: Moderation Appeals

**Feature Branch**: Detached checkout
**Created**: 2026-12-08
**Status**: Draft
**Input**: Moderation Appeals PRD v1.3

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Appeal an account or post decision (Priority: P1)

An affected member opens the decision from their notification or My appeals, reads the original reasons and submits evidence. A suspended member can do this using their usual sign-in method.

**Why this priority**: Members need a way to challenge decisions even while suspended.

**Independent Test**: Sign in as a suspended member with an eligible case, file an appeal and reply to a team message.

**Acceptance Scenarios**:

1. **Given** a suspension with an eligible decision, **when** the member signs in, **then** My appeals opens and the member can view the original decision, file an appeal, upload evidence, save a draft and receive case notifications.
2. **Given** that session, **when** the member requests an unrelated page or tries to read or change unrelated forum data, **then** the page redirects to My appeals and the underlying operation is denied.
3. **Given** several eligible decisions, including an expired silence, **when** the member opens My appeals, **then** each decision has its own reference, deadline and appeal action.

### User Story 2 - Review and resolve an appeal (Priority: P1)

An eligible reviewer sees the original moderation history and shared submissions, records an outcome and lets Discourse apply it.

**Why this priority**: Appeals need independent review and a result that takes effect.

**Independent Test**: Seed a filed category suspension appeal and overturn it as an eligible category reviewer.

**Acceptance Scenarios**:

1. **Given** an appeal about a Marketplace flag, **when** reviewers open Appeals, **then** the Marketplace team can find and pick up the case, the original decision-maker cannot decide it, and the assigned reviewer can see the staff timeline.
2. **Given** an eligible reviewer who overturns the suspension with a reason, **when** the outcome is applied, **then** the member can resume normal use if otherwise eligible and all parties receive the team-signed outcome.
3. **Given** a decided appeal, **when** a party opens the case, downloads the record or receives a reply or outcome, **then** staff appear under the team name and staff-only details stay private.

### User Story 3 - Contest a notice outcome (Priority: P2)

A notice submitter can challenge the decision to leave reported content up, even without a forum account.

**Why this priority**: Reporters need a way to contest a no-action decision.

**Independent Test**: Close an accountless notice with No action, use its outcome email to verify access and file an appeal.

**Acceptance Scenarios**:

1. **Given** a no-action outcome email, **when** the recipient verifies the email used on the notice, **then** they can see the decision and file as a notice submitter.
2. **Given** verified browser access for 30 days, **when** it expires, **then** another verification is required to open or download the private record.
3. **Given** a successful no-action appeal, **when** the outcome is applied, **then** the reported content returns to the review queue with the appeal attached.

### User Story 4 - Submit as a representative (Priority: P2)

A party can forward a private invitation to a representative, who verifies their own email and files or replies in the shared conversation.

**Why this priority**: Members and reporters can get help presenting their case.

**Independent Test**: Redeem a forwarded invitation with a new email and file an appeal the inviting party can see.

**Acceptance Scenarios**:

1. **Given** a valid private invitation and verified email, **when** a representative joins, **then** they can file or reply without submitting formal representation paperwork.
2. **Given** only a public case reference and an unrelated verified email, **when** someone requests access, **then** they receive no private case information or membership.

### User Story 5 - Report appeal activity (Priority: P3)

The public can inspect appeal activity. Admins can export case data and see operational metrics for transparency reporting.

**Why this priority**: Readers and site operators need decision and appeal counts without exposing parties or content.

**Independent Test**: Publish fixtures with unappealed, open and decided cases across two years, filter the register and compare its data with an admin export.

**Acceptance Scenarios**:

1. **Given** the register is enabled, **when** an anonymous visitor filters by year and outcome, **then** matching cases show only the public fields in FR-022.
2. **Given** the same case records, **when** an admin exports CSV, **then** the export uses the same fields and a non-admin cannot export.

### Edge Cases

- An unfiled case closes to new appeals at its stated deadline. A case filed in time remains active through resolution, including for a suspended member whose filing window has since closed.
- Multiple parties filing concurrently share one case, conversation and outcome. Subsequent submissions join the conversation without restarting elapsed-time measurements.
- Invalid, expired or unrelated credentials reveal no private information. A party's access to one case grants no access to another.
- If the original decision-maker is the only eligible category reviewer, route to the appeals group. When there is no eligible reviewer there, leave the case pending for explicit reassignment or decision by an eligible admin.
- If linked evidence is inaccessible at capture time, preserve an unavailable indication without disclosing the post. A captured, authorized snapshot survives later edits or removal, subject to the case's access rules.
- An outcome for an expired or superseded action records the correction without reinstating an expired restriction or altering an independent moderation action. Repeated application produces no duplicate effects.

## Requirements *(mandatory)*

### Functional Requirements

#### Cases and eligibility

- **FR-001** — Assign each recorded statement of reasons a unique `DSA-<year>-<six digits>` reference, in recording order within each year. Assign references to existing statements for launch.
- **FR-002** — Provide a No action control in the notice conversation. Closing a notice that way creates a decision record referencing the reported content and sends the outcome to the submitter.
- **FR-003** — With appeals enabled, include the reference, deadline and appeal link in eligible suspension and silence messages, post-hidden and post-removed messages, and notice outcome emails. Provide an email-based access path for deleted-account decisions and preserve the configured email fallback for chat decisions and sites with appeals disabled.
- **FR-004** — Allow filing until the per-decision deadline, measured from the original decision. Admins can configure the period with a default and minimum of 180 days. An ended restriction remains appealable during that period.
- **FR-005** — Treat each decision as a separate case linked to its statement, affected account, original content and related notices where applicable. Allow one appeal conversation and one final outcome per decision.

#### Parties and filing

- **FR-006** — Recognize the affected member, submitters of notices that led to the decision, and invited representatives as parties. Allow affected members to view their decisions from My appeals or the decision link.
- **FR-007** — Allow eligible parties to open a case with its reference and a six-digit email verification code using the notice verification experience. Grant that browser access only to the verified case for 30 days, then require verification again.
- **FR-008** — Match a verified email on a linked notice to its submitter and a verified email recorded for a deleted-account decision to the affected party. Allow a party to forward a private invitation that can be redeemed once by a representative with a verified email. Public references alone confer no invitation.
- **FR-009** — Allow parties and case reviewers to exchange replies in one private conversation. Notify members of new replies and send accountless parties reply digests at most once per hour with a link to the case.
- **FR-010** — Show the case status, decision type, community rule, facts, decision date, account and decision-time content where applicable and permitted, alongside the conversation and evidence. Allow parties to download an HTML case file at any time they have case access. Include the party-visible timeline, reasons and conversation. Show configured Article 21 dispute-settlement links on the case page.
- **FR-011** — Require a written appeal of 50–20,000 characters. Allow up to ten evidence items on a submission, including uploads, external links and forum post or topic links. Support formatting, quotes and uploads in the conversation.
- **FR-012** — Recognize relative and same-site forum links and use the first post for topic links. Capture authorized evidence at submission time with author, date, category and full text. Show external links with the usual preview when available and keep uploads private to the case.
- **FR-013** — Show the same party-visible evidence card to parties and reviewers, including an immediate way for the submitter to confirm which post they attached before review. Create shared cards only for content all parties may see under ordinary access rules or through explicit disclosure of the decision's own content. Preserve that restriction across snapshots, replies, uploads, quotes, previews and file downloads.

#### Suspended-member access

- **FR-014** — Allow a suspended member with an appealable decision or an unresolved filed appeal to use any otherwise available sign-in method. In appeal mode, support case-scoped composing, uploads, notifications and drafts.
- **FR-015** — Replace ordinary navigation with the appeals layout. Redirect unrelated page visits to My appeals and deny unrelated access or actions across all entry points, including direct requests, search and live updates.
- **FR-016** — End appeal mode at sign-out, when the suspension ends, or when there is neither an appealable decision nor an unresolved filed appeal. Apply ordinary suspension restrictions if eligibility ends while the suspension continues. Use the usual sign-in duration.

#### Review and outcomes

- **FR-017** — Show filed cases to authorized reviewers in the review queue's Appeals tab, with status, decision type and age filters. Support open, under review and decided states. Show a reviewer timeline with flags, scores, original actors and actions, staff notes, assignments, submissions and outcomes. Give authorized staff access to related cases from the admin user page.
- **FR-018** — Route according to the original review category, including the flagged post's category for account actions. Route to its moderation groups when configured and enabled, otherwise to the appeals group. Allow eligible routed team members and admins to pick up and decide cases, and admins and appeals group members to reassign them. Exclude the original decision-maker from assignment and decision, including admins, and use the appeals group fallback when the category has no eligible reviewer.
- **FR-019** — Require the deciding reviewer to select Uphold, Overturn or an available Modify action and confirm with a reason shared with all parties. A modified restriction must have an earlier end date. Keep the 14-day target measured from filing.
- **FR-020** — Apply the confirmed outcome automatically according to the matrix below. Track application separately from decision, retry transient failures for 24 hours, show Outcome applied after success and surface unresolved failures to authorized staff.
- **FR-021** — Notify member parties by notification and accountless parties by email. Sign staff messages and outcomes with the site or category moderation team's name. Protect the original moderator's and reviewer's identity throughout party-facing pages, attachments to case records, staff reply metadata, notifications, emails and downloads. Give parties the same party-visible record, with staff notes, private flagger details and staff identities restricted to the staff view.

| Decision | Overturn | Modify |
| --- | --- | --- |
| Post hidden | Unhide | Unavailable |
| Post removed | Recover | Recover and hide |
| Silence | End the silence | Apply an earlier end date |
| Suspension | End the suspension | Apply an earlier end date |
| Account deleted | Record reversal and invite the affected person to register again | Unavailable |
| No action on notice | Return content to the review queue with the appeal attached | Unavailable |

Uphold leaves the original decision in effect and records the result.

#### Transparency and administration

- **FR-022** — Provide a public register at `/appeals/register` when enabled. List each in-scope decision, including unappealed cases, with reference, decision date, type, community rule, appealed indicator, outcome and days from filing to decision where applicable. Support year and outcome filters across all recorded years in scope. Exclude usernames, private information and content. Public views may be cached.
- **FR-023** — Provide admins a yearly CSV export of the register fields and a dashboard showing filed counts, percentage overturned and median time to decision by decision type. Calculate the overturned percentage among decided appeals.
- **FR-024** — Ship in core with `dsa_appeals_enabled` off by default and dependent on `dsa_reporting_enabled`. Restrict settings to admins. Default `dsa_appeals_group` to moderators, `dsa_appeals_category_moderators` and `dsa_appeals_register_enabled` to on, and `dsa_appeal_window_days` to 180. At GA, show admins with a configured appeals email a notice suggesting they enable the feature.
- **FR-025** — Record filed, party joined, evidence added, assigned, decided and applied events in the case timeline. In the staff action log, capture reviewer, case and outcome on decision, system actor, case and action on application, and actor, case and assignment change on reassignment.
- **FR-026** — Use the browser's preferred supported language for accountless case pages, falling back to the site's default language. Use the member's usual language preference for signed-in member views.

### Key Entities *(include if feature involves data)*

- **Decision record** — Original statement of reasons or no-action outcome, reference, date, deadline, original actor, affected account, content snapshot and related notice and category context.
- **Appeal case** — Decision-linked conversation, routing, assignment, status, outcome and reason, modification details and application status.
- **Case party** — Affected member, linked notice submitter or representative, identified by account or verified email.
- **Case access** — A party's case-specific browser authorization or private representative invitation, with its own validity period.
- **Evidence item** — An upload, external link or forum snapshot associated with a submission.
- **Case event** — A dated activity entry with staff and party visibility appropriate to the event.
- **Register entry** — The public reporting fields for an in-scope decision.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Median elapsed time from filing to decision is under five days on design-partner sites.
- **SC-002** — At least 90% of appeals filed during the measurement period reach a decision within 14 days. Count still-open appeals aged at least 14 days against the target.
- **SC-003** — Appeal emails sent to the legacy appeals address drop at least 80% on partner sites, comparing equal periods before and after enablement.
- **SC-004** — In design-partner acceptance trials, at least 90% of affected members, notice submitters and representatives can locate the correct case and file without staff help.
- **SC-005** — In acceptance trials, all supported overturn and modify actions produce their specified effects without manual follow-up, and every original decision-maker is excluded from deciding their own cases.
- **SC-006** — Across acceptance samples, all register and CSV rows match the decision and appeal records for the published fields, and party-facing surfaces disclose zero staff identities through the moderation record or reply metadata.

## Assumptions

- The launch backfill gives existing statements references. Recorded decisions still within their configured window at first enablement are eligible on day one. Older decisions with statements may appear in historical reporting with expired deadlines. Decisions without statements are outside the launch backfill. Compute and store the deadline from the original decision at recording or backfill so later setting changes preserve communicated dates.
- The register covers all years for in-scope decisions with records. Accountless pages use browser language preferences. The 14-day review target has no extension control or automatic closure. Admins maintain the Article 21 links.
- A representative needs a private, single-use invitation as well as a reference and verified email. A party can issue a fresh invitation when needed. A former member uses email verification tied to their decision if their account was deleted.
- The party case file shares chronology and party-visible content with the reviewer record, with staff-only details withheld. Access to a case does not itself authorize disclosure of unrelated forum content. Where a legacy decision-time snapshot is unavailable, disclose that it is unavailable. The public community-rule field uses a public rule label, with a blank value when no safe label exists.
- Open filed appeals preserve appeal-mode eligibility after the filing deadline. The 30-day browser access term is renewable through verification for the same authorized party.
- Chat appeals use the email fallback. Account-deletion appeals record the result without restoring the account. AI triage and processing external disputes are outside v1.
- Rollout follows the PRD schedule, with hosted design-partner beta on 8 February 2027 and weekly partner calls, and GA on 6 April 2027 for sites with DSA reporting enabled.
