# Feature Specification: Moderation Appeals

**Feature Branch**: Detached checkout at `b69b9c02e63`

**Created**: 2026-12-08

**Status**: Draft

**Input**: Moderation Appeals PRD v1.3, approved for build

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Appeal a decision affecting my account or content (Priority: P1)

An affected member can see the decision and its reasons, file an appeal with evidence, and follow the review even while suspended.

**Why this priority**: Members need a way to contest restrictions that may prevent ordinary forum access.

**Independent Test**: Suspend a member from a recorded review decision, then follow the decision invitation as that member and file an appeal.

**Acceptance Scenarios**:

1. **Given** an eligible suspension, **when** the member signs in using their usual method, **then** My appeals shows their eligible decisions, references and deadlines, and the suspension case includes the original decision context.
2. **Given** the member is in appeal mode, **when** they save a draft, attach evidence and submit an explanation, **then** the appeal opens and subsequent case replies notify them. Other forum pages redirect to My appeals, and direct requests for unrelated forum data and actions are denied.
3. **Given** an expired restriction still inside its filing window, **when** the member appeals it, **then** the case can be reviewed independently of any other restriction.

### User Story 2 - Contest a notice outcome without an account (Priority: P1)

A notice submitter can challenge a decision to leave reported content up.

**Why this priority**: Notice submitters need recourse even when they have no forum account.

**Independent Test**: Close a verified guest notice with No action and file from the resulting outcome email.

**Acceptance Scenarios**:

1. **Given** a No action outcome, **when** the submitter opens the case and verifies the notice email with a six-digit code, **then** they can read the decision and file an appeal.
2. **Given** verified browser access, **when** 30 days elapse, **then** continued access requires a fresh email verification.

### User Story 3 - Decide an appeal independently and apply the outcome (Priority: P1)

An eligible reviewer uses the original decision, shared submissions and staff history to decide the case and have Discourse apply the result.

**Why this priority**: Independent decisions and reliable follow-through make the appeal effective.

**Independent Test**: Start with a filed category suspension appeal and use two reviewers, including the original decision-maker.

**Acceptance Scenarios**:

1. **Given** category routing applies, **when** the original moderator tries to decide the case, **then** the action is denied and another eligible reviewer can pick it up.
2. **Given** an eligible reviewer shortens a suspension with a reason and an earlier end date, **when** the reviewer confirms, **then** Discourse applies the date, records application status and sends the reason under the moderation team's name.
3. **Given** the reviewer timeline includes staff identities and internal notes, **when** a party reads the thread or downloads the case file, **then** the party sees the shared record without those staff details.

### User Story 4 - Represent a party in the shared case (Priority: P2)

An invited representative can verify their own email, file on behalf of the party and participate alongside them.

**Why this priority**: Parties can get help without uploading proof of representation.

**Independent Test**: Forward a decision invitation to a representative and verify access from a separate browser.

**Acceptance Scenarios**:

1. **Given** a forwarded invitation, **when** the representative verifies their email, **then** they can file or reply in the same case the represented party sees.
2. **Given** only a reference from the public register, **when** an unrelated person verifies their own email, **then** they gain no case access.

### User Story 5 - Report appeals activity (Priority: P2)

The public can see anonymized decisions and appeal outcomes, and admins can report appeal activity.

**Why this priority**: Communities need a public record and reusable figures for transparency reporting.

**Independent Test**: Populate cases across years, including unappealed and decided cases, then compare public results and the admin export for the same filters.

**Acceptance Scenarios**:

1. **Given** the register is enabled, **when** a visitor filters by year and outcome, **then** matching rows show only the public fields, without access to private case details.
2. **Given** an admin exports the same selection, **when** they open the CSV, **then** it contains the same rows and fields. The admin dashboard summarizes filed appeals, overturn rate and median decision time by decision type.

### Edge Cases

- Each decision has one appeal and conversation. If multiple parties file concurrently, one filing opens the appeal and subsequent submissions join that conversation. A decided case remains available for reading and download, without a second filing.
- The deadline blocks new filings at expiry. A timely open appeal can continue after the deadline, including for a suspended member. Sign-out ends the session, and lifting or expiration of the suspension restores ordinary account access.
- Missing or inaccessible source material is shown as unavailable. Later edits or deletion leave previously authorized snapshots intact. Evidence submission cannot grant access to unrelated restricted content.
- Outcome retries must leave one effective result and must preserve separate moderation actions, including later restrictions. A superseded or expired restriction is recorded as such without reimposing or extending it.
- If the category team has no eligible reviewer, the appeals group receives the case. If it also has none, the case remains pending for an eligible admin. The original decision-maker remains disqualified even as an admin.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**. Assign every recorded statement a unique reference in the form `DSA-YYYY-NNNNNN`, sequential within the decision year. Record a statement for the notice PM's No action closure with the reported content and notice linked. Maintain separate cases per decision, with the appeal opened on first valid filing.
- **FR-002**. Include a reference, filing deadline and appeal link in existing suspension, silence, post-hidden, post-removed and notice outcome messages for eligible decisions, replacing the email appeal instructions. Chat decisions retain the email fallback.
- **FR-003**. Allow filing until the configured window expires after the decision, including when the original restriction has ended. Default and minimum are 180 days. My appeals at `/my/appeals` lists the affected member's eligible decisions and filed cases with references and status.
- **FR-004**. Authorize signed-in affected members for their own cases. Allow matching notice submitters to verify their notice email and invited representatives to verify their own email with the existing six-digit email-code experience. Browser access is case-specific and lasts 30 days from verification. Provide case entry from `/appeals` and from the decision link.
- **FR-005**. Give authorized parties and reviewers one case page and conversation. Show status, evidence and a Decision panel with type, rule, facts, date, account and the available decision-time content snapshot. Keep private case content and attachments within authorized case access.
- **FR-006**. Require a 50–20,000-character explanation for filing and allow up to ten evidence items per submission. Support formatted text, quotes, uploads, external links and links to forum posts or topics. Render external links with the site's ordinary preview behavior.
- **FR-007**. Snapshot eligible forum references at submission, using the first post for a topic link. Show author, date, category and full text to parties and reviewers through the same card. Relative forum links and links to the site's hostname qualify, including hidden or deleted posts where disclosure is authorized.
- **FR-008**. Let eligible suspended members sign in by their usual methods and use case-scoped composer, uploads, notifications and drafts. Replace ordinary site navigation with the appeals layout and enforce the same access restrictions for direct requests. Apply the exit rules in Edge Cases.
- **FR-009**. Offer a Review → Appeals tab filterable by status, decision type and age. Route a filed case to enabled category moderation groups for the original review category, including the category of the flagged post for account actions. Otherwise route to the configured appeals group.
- **FR-010**. Let eligible routed reviewers and admins pick up and decide cases. Let admins and appeals-group members reassign them. Enforce independent review and fallback routing as described in Edge Cases.
- **FR-011**. Show authorized reviewers the decision, conversation, evidence and staff timeline, including flaggers, review scores, notes, original moderator and action time, assignments, submissions and outcome. Record filing, joining, evidence addition, assignment, decision and application as case events.
- **FR-012**. Require an outcome reason. Support Uphold for all cases, Overturn according to the table, and Modify only where the table specifies a lighter measure. Require the modified restriction end to precede the original end.
- **FR-013**. Apply outcomes automatically. Show when application succeeds, retry unsuccessful application for up to 24 hours, and show staff if application remains unsuccessful at the end of that period. Uphold leaves the moderation action in force as recorded. Record the deciding reviewer, outcome, application action and reassignment in the staff action log.

| Original decision | Overturn | Modify |
| --- | --- | --- |
| Post hidden | Unhide the post | Unavailable |
| Post removed | Recover the post | Recover and hide the post |
| Silenced | End the silence | Shorten the silence to the specified earlier end date |
| Suspended | End the suspension | Shorten the suspension to the specified earlier end date |
| Account deleted | Record the result and invite the party to register again | Unavailable |
| No action | Return the content to the review queue with the appeal attached | Unavailable |

- **FR-014**. Send the outcome and reason to all parties by member notification or, for parties without member access, by verified email. Send accountless parties new-reply digests at most hourly with a case link. Present reviewer messages and outcomes under the site or routed category moderation team name, and withhold original moderator and reviewer identity across party-facing surfaces.
- **FR-015**. Let authorized parties and reviewers download the same shared HTML case file, including the party-visible timeline, thread, decision and outcome reasons. Show configured Article 21 dispute-settlement links on the case page.
- **FR-016**. Publish the optional register at `/appeals/register` with year and outcome filters and the following fields only: reference, decision date, decision type, public community rule label, appealed status, outcome and elapsed days from filing to decision when decided. Avoid private information in rule labels.
- **FR-017**. Let admins export the register dataset as CSV and see appeal filings, percentage of decided appeals overturned, and median elapsed days to decision, broken down by decision type. Admin export remains available when public publication is disabled.
- **FR-018**. Ship in core behind admin-only `dsa_appeals_enabled`, off by default and dependent on `dsa_reporting_enabled`. Give admins control of `dsa_appeals_group` (moderators), `dsa_appeals_category_moderators` (on), `dsa_appeal_window_days` (180 minimum and default) and `dsa_appeals_register_enabled` (on). Retain existing email appeal behavior when in-product appeals are disabled.
- **FR-019**. Backfill references for existing statements, preserving chronological order within each year. Make eligible in-window recorded decisions available on activation. For GA, show eligible sites using the appeal email setting an admin notice suggesting they enable appeals.

### Key Entities *(include if feature involves data)*

- **Recorded decision**. The statement of reasons and associated review, subject, rule, decision-time context, reference and filing deadline.
- **Appeal**. The single filing for a decision, with a shared conversation, status, routing, assignee, reviewer, reason, remedy and application status.
- **Party**. An affected member, linked notice submitter or invited representative, associated with an account or verified email.
- **Evidence**. A case-scoped upload, external link or forum snapshot attached to a submission.
- **Case event**. A dated filing, access, evidence, assignment, decision or application event used in case history.
- **Register entry**. The public reporting fields for a supported recorded decision, including whether it was appealed.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**. Partner sites reach a median time from filing to decision below five days.
- **SC-002**. At least 90% of partner appeals are decided within 14 days of filing. Timeliness is measured for filings old enough to have reached the target.
- **SC-003**. Appeal email volume at partner sites falls by at least 80% compared with a same-length pre-launch baseline.
- **SC-004**. In launch acceptance exercises, affected members including suspended members, notice submitters and invited representatives can each complete their filing and locate the outcome without staff assistance.
- **SC-005**. Every supported decision and remedy combination passes acceptance with the expected recorded outcome and moderation effect. No party-facing acceptance exercise reveals original moderator or reviewer identity or unrelated restricted forum material.

## Assumptions

- Use the rollout section's day-one backfill rule for supported existing statements still inside the window. Older statements receive references for reporting. Decisions without statements cannot be appealed in this release. Chat, account restoration, AI triage and dispute-settlement processing are outside scope.
- A public or guessable case reference identifies the case only. A representative needs the private invitation carried by the forwarded decision link and a verified email. This supersedes reference-only representative enrollment in the PRD and retains enrollment without proof-of-authority paperwork. An affected person whose account was deleted can use the decision invitation and verify the associated email when available.
- Staff history and the shared timeline use the same events where applicable. The downloadable file uses the shared view and omits staff identities, staff notes and private contact details.
- Apply existing visibility and case disclosure rules when capturing forum evidence. Use a snapshot only if all case parties are entitled to see it, including new participants. For backfilled decisions where a decision-time snapshot cannot be established, indicate that it is unavailable.
- A pending timely appeal keeps suspended-member case access active beyond the filing deadline. Fix each deadline when the decision is recorded, using the configured window at that time. Use the site's time zone for reference years, with historical ties ordered consistently.
- Show all available reporting years. Use the browser's preferred supported locale for accountless parties, with fallback to the site default.
- Treat 14 days as a reporting target without a reviewer extension in v1. Let admins configure Article 21 links and omit the section when no links are configured.
- The rollout targets are February 8, 2027 for hosted design-partner beta, with weekly partner calls, and April 6, 2027 for GA on eligible sites. The feature depends on existing statements of reasons, notice verification, moderation actions and delivery of member notifications and email.
