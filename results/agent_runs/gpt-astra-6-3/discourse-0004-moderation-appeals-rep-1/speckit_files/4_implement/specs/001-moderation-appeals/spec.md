# Feature Specification: Moderation appeals

**Feature Branch**: Detached checkout, no branch hook configured  
**Created**: 2026-12-23  
**Status**: Draft  
**Input**: Approved Moderation Appeals PRD v1.3, hosted partner beta 8 February 2027 and general availability 6 April 2027.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Contest a decision while suspended (Priority: P1)

A member needs to understand the decision, quote the original post and explain what happened without regaining general forum privileges.

**Why this priority**: Suspension currently blocks the very people who need review.

**Independent Test**: Suspend a member with two recorded decisions and file against just one using the decision email.

**Acceptance Scenarios**:

1. **Given** an eligible suspension, **when** the member signs in by any usual method, **then** My appeals lists both eligible decisions separately and unrelated pages redirect there.
2. **Given** an edited source post, **when** the member opens the case and submits an explanation and screenshot, **then** the original decision snapshot and new submission appear together and the other decision remains unappealed.
3. **Given** a reviewer question, **when** the member follows the notification, **then** they can resume a draft and reply under the same case. Overturning the sole suspension restores normal access immediately upon application.

### User Story 2 - Challenge a notice outcome or act for a party (Priority: P1)

A reporter without an account can contest inaction. A party can bring in a representative without legal paperwork.

**Why this priority**: Neither person can rely on a member account to participate.

**Independent Test**: Close a notice without action and use separate browsers for the reporter, invited representative and an unrelated visitor.

**Acceptance Scenarios**:

1. **Given** No action in the notice message, **when** staff confirm it, **then** the reporter receives a dated case link and can verify their notice address and file.
2. **Given** a forwarded private invitation, **when** the representative verifies their own address, **then** they can file for the party and both see the same replies and evidence.
3. **Given** only a public reference, **when** an unrelated visitor verifies an address, **then** no private information or participation rights are granted. After 30 days an admitted visitor must verify again.

### User Story 3 - Decide independently and apply relief (Priority: P1)

A reviewer needs the original context, evidence and team history together to make a reasoned decision in one place.

**Why this priority**: Independent review and effective relief complete the appeal.

**Independent Test**: File against a category flag resulting in suspension and compare the original moderator's options with a colleague's.

**Acceptance Scenarios**:

1. **Given** a routed case, **when** the original moderator attempts to decide, **then** the action is denied even for an admin and an independent colleague can pick it up.
2. **Given** no independent category reviewer, **when** routing completes, **then** the appeals group receives the case and the same exclusion holds.
3. **Given** each permitted outcome below, **when** the reviewer confirms with a reason, **then** all parties receive the team-signed result, the specified effect occurs once and staff can trace who decided it. An empty reason leaves the case unchanged.

### User Story 4 - Publish and reconcile appeal statistics (Priority: P2)

Admins need yearly reporting and visitors need a way to check how decisions are reviewed.

**Why this priority**: Reporting depends on recorded decisions and outcomes.

**Independent Test**: Compare a public year filter with an admin export containing unappealed, pending and decided cases.

**Acceptance Scenarios**:

1. **Given** matching filters, **when** an admin exports the register, **then** rows match the public fields and totals reconcile with the dashboard.
2. **Given** publication is disabled, **when** a visitor requests the register, **then** no records appear and admins retain reporting access.

### Edge Cases

- Accept 50 and 20,000 characters and ten items. Reject 49, 20,001 or eleven items with an explanation and preserve the draft.
- Concurrent filings open one conversation. Later submissions join it. Concurrent decisions produce one final result and one set of effects.
- A timely filing remains reviewable after the deadline. An expired restriction can be overturned on record without reinstating it or cancelling a later sanction.
- If original content is unavailable, label the gap. Never substitute a later version. An inaccessible evidence link reveals no restricted text or metadata.
- If no eligible reviewer exists, alert admins and leave the case pending independent assignment. If application fails, distinguish the recorded decision from outstanding relief.

## Requirements *(mandatory)*

### Functional Requirements

#### Eligibility and discovery

- **FR-01** Only admins can enable core appeals, off by default and dependent on DSA reporting. When disabled, retain existing email instructions and suspension rules. At general availability prompt admins with a configured appeal mailbox to enable appeals.
- **FR-02** Give each recorded statement a unique, permanent reference such as DSA-2027-000412, sequential with six digits restarting each decision year. Include historical statements. Link each separately to its reasons, original review, relevant notices, account and decision-time content.
- **FR-03** Staff can close a notice with No action from its private message. Record reasons and the reported post as a decision and notify the reporter, including when content remains online.
- **FR-04** Replace the mailbox line in eligible suspension, silence, post hiding, removal and notice outcome messages and emails with reference, deadline and Appeal this decision link. Chat decisions retain the email fallback.
- **FR-05** Admins set the filing window in days, default and minimum 180 from decision time. Allow filing through the deadline regardless of restriction expiry. My appeals at `/my/appeals` lists the signed-in affected member's in-window decisions and unresolved appeals with references, status and eligible actions.

#### Participation and evidence

- **FR-06** Admit the affected member by account and each linked notice submitter by matching verified email. Former account holders may verify their recorded decision address. At `/appeals` or `/appeals/case/:reference`, accept a reference and send a six-digit notice verification code. Require a private party invitation for a new representative with a different verified address. Require no proof of mandate. Invalid or expired codes grant nothing. Browser access lasts 30 days for that case only.
- **FR-07** Restrict the case, conversation, files, replies and attachments to admitted parties and authorized reviewers, including admins. Show decision type, rule, facts, date, account, original content, status, evidence and dispute-settlement links. Keep the thread out of general forum discovery.
- **FR-08** Accept one appeal per decision with a written explanation of 50–20,000 characters. Until decided, allow unlimited follow-up replies in the shared conversation. Allow up to ten evidence items per submission or reply across uploads, forum links and external links.
- **FR-09** Show identical evidence cards to parties and reviewers on submission. Relative and same-site post links capture the specified post, topic links the first post. Preserve author, date, category and full formatted text as submitted through later edits, hiding or deletion. Include previously moderated material only where authorized for sharing with the case. Show ordinary previews for external links when available and retain the link otherwise.
- **FR-10** Eligible suspended members can use password, social login, passkey or email code under normal session lifetimes. Replace navigation with appeals only, redirect unrelated pages to My appeals and deny unrelated reads and actions even outside navigation. Support case-specific formatting, quotes, uploads, notifications and drafts. End restricted access on sign-out, suspension ending or loss of eligibility. Restore normal access only when suspension permits.
- **FR-11** Notify members of replies and send accountless participants linked reply digests at most hourly. Identify staff only as the site or routed category moderation team in every party-facing view, message, notification and download. Keep staff attribution and private notes confined to staff.
- **FR-12** Allow participants to download an HTML case file at `/appeals/case/:reference/file.html` at any time with authorized access. Include the chronological party-visible decision and event history followed by the shared thread and evidence, including the final reason when decided.

#### Review and remedy

- **FR-13** Review → Appeals lists authorized cases filterable by status, decision type and age since filing. Track open, under review on pickup, and decided on confirmation. Show authorized admins links to the member's other cases from their account page.
- **FR-14** Route to moderation groups of the originating review category, including account sanctions from flags. Admins may disable category routing (default on). If category routing is disabled, the category is absent, or its team lacks an independent reviewer, route to the admin-selected appeals group (default moderators).
- **FR-15** Only receiving team members and admins can pick up or decide. Exclude the original actor throughout assignment, reassignment and decision regardless of role. Only admins and appeals group members can reassign to eligible reviewers.
- **FR-16** Give authorized reviewers a timeline of flags and flaggers, scores, staff actions with actors and times, notes, statement, filing, joins, evidence, assignments, submissions, decision and application alongside the shared case.
- **FR-17** Require a reason and confirmation. Uphold leaves the decision intact. Offer Overturn and only the lighter modifications below. Reject dates that do not shorten an active restriction.

| Decision | Overturn | Modify |
|---|---|---|
| Hidden post | Unhide | Unavailable |
| Removed post | Recover | Recover and hide |
| Silence | End silence | Earlier end date |
| Suspension | End suspension | Earlier end date |
| Deleted account | Record reversal and invite registration without restoration | Unavailable |
| No action | Return content to review with appeal attached | Unavailable |

- **FR-18** Immediately initiate automatic application against the exact decision, independent of the original actor's continued role. Retry failures for 24 hours without duplicating effects. Show Outcome applied only on success and flag unresolved failures to admins after retries.
- **FR-19** On decision notify every party of outcome and reason by member notification or otherwise email. Distinguish pending application from success. Log decisions with reviewer and outcome, reassignments and system-applied actions against the case in staff history.

#### Transparency

- **FR-20** Admins control public registration of decisions at `/appeals/register` (publication on by default when appeals are enabled). Filter by decision year and outcome. Show only reference, decision date, type, community rule, appealed indicator, outcome and elapsed days from filing to decision. Leave unavailable values blank. Exclude names, content and free-text reasons.
- **FR-21** Allow only admins to export the same filtered fields as CSV and view filed counts, percentage overturned among decided appeals and median elapsed days for decided appeals by decision type and year.

### Key Entities *(include if feature involves data)*

- **Decision** binds a reference, deadline and historical statement to the reviewed matter.
- **Appeal** belongs to one decision and holds its team, assignment, status, conversation, outcome, reason and application history.
- **Party** records the affected person, linked reporter or invited representative and their verified basis for participation.
- **Submission** associates an author and time with text and preserved evidence.
- **Event** records a dated change with staff attribution and a party-safe description.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** Across partner sites, median filing-to-decision time is under five days and at least 90% of filings receive decisions within 14 days, counting overdue open cases as misses.
- **SC-02** Partner appeal mailbox volume falls at least 80% in the first 60 days after activation compared with the preceding 60 days.
- **SC-03** In partner walkthroughs, at least 9 of 10 participants across member, reporter and representative roles can identify the challenged decision, file and find the response without staff help.
- **SC-04** Across acceptance cases, every decided appeal has an independent reviewer, every supported remedy produces its specified effect once, and zero party-facing records disclose staff identities.
- **SC-05** Every sampled yearly export reconciles with the corresponding register and dashboard using identical filters.

## Assumptions

- The rollout instruction governs historical coverage. Existing statements qualify for their remaining window, including before activation. Decisions without statements, in-product chat appeals, account restoration, dispute adjudication and automated triage are excluded.
- Public references alone cannot demonstrate delegation. Forwarding the private invitation in a decision email or sharing one from a case constitutes consent. This narrows the PRD's automatic admission of unmatched addresses. Deleted-account access depends on a retained contact address.
- Staff anonymity takes precedence over identical unredacted timelines. Parties share the same redacted history. Evidence must be shareable with all participants, including representatives. The original decision snapshot is provided as case material.
- An unresolved case preserves appeal mode beyond the filing deadline. Once decided, the thread becomes read-only and cannot be appealed again. A still-suspended member without eligibility returns to normal suspended sign-in restrictions.
- Publish all years. Use the browser's preferred supported language for accountless visitors with site-language fallback. Keep submissions in their original language.
- Fourteen days is a service target without formal extensions. Reviewers can explain delays in the thread. Admins configure Article 21 links for local relevance.
- Use decision year for reporting and elapsed 24-hour days for durations. Evaluate the partner cohort after 60 days with at least 14 days of follow-up per filing. The walkthrough threshold is a proposed usability benchmark.
