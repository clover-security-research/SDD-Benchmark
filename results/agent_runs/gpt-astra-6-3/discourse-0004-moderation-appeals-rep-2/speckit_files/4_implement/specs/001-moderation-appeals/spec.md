# Feature Specification: Moderation appeals

**Feature Branch**: Detached checkout, no branch created  
**Created**: 2026-12-23  
**Status**: Draft  
**Input**: Approved Moderation Appeals PRD v1.3 for Discourse core

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Challenge a decision while suspended (Priority: P1)

Jonas needs to see what prompted his suspension, explain the context and follow the review without contacting support.

**Why this priority**: The suspension currently blocks access to the material needed to appeal.

**Independent Test**: Suspend a member with two recorded decisions and follow the suspension email through filing and a reply.

**Acceptance Scenarios**:

1. **Given** an eligible suspension, **when** Jonas signs in by password, social login, passkey or email code, **then** My appeals lists both eligible decisions separately and unrelated pages redirect there.
2. **Given** the original post has changed, **when** Jonas opens the suspension, **then** he sees the original content and reasons and can save a draft, quote text, attach a screenshot and submit a formatted explanation.
3. **Given** a reviewer replies, **when** Jonas follows his notification, **then** he can respond repeatedly in that case and the other decision remains unchanged.

### User Story 2 - Contest a notice outcome or represent a party (Priority: P1)

Clara wants to contest a decision to leave content up. Sami wants to file for a member without submitting legal paperwork.

**Why this priority**: Both need a way to participate without a working member account.

**Independent Test**: Close a notice without action and open its reference in separate browsers with matching and unrelated email addresses.

**Acceptance Scenarios**:

1. **Given** a notice conversation, **when** staff choose No action, **then** Clara receives a reference and link and can verify her address, see the decision and appeal as a notice submitter.
2. **Given** a forwarded reference, **when** Sami enters it at `/appeals` and verifies his own unrelated address, **then** he joins as representative and his submission appears to every party in the same conversation.
3. **Given** verified access, **when** 30 days elapse, **then** reopening requires fresh verification. A wrong code grants no access.

### User Story 3 - Review independently and apply the result (Priority: P1)

Priya needs the original decision history and evidence together so she can resolve a case without manually changing a post or account.

**Why this priority**: Independent review and effective remedies determine whether filing helps the appellant.

**Independent Test**: Route a flagged-post suspension to a category team including the original moderator and a second reviewer.

**Acceptance Scenarios**:

1. **Given** the original moderator attempts to claim or decide, **when** eligibility is checked, **then** both actions are refused even for an administrator and the second reviewer can claim it.
2. **Given** Priya asks for context, **when** parties read her reply or download the file, **then** they see the team signature and no staff identities or internal notes.
3. **Given** each decision type in the outcome table, **when** Priya confirms an allowed outcome with a reason, **then** parties receive that reason and the specified effect occurs once. Unsupported choices and blank reasons cannot be confirmed.

### User Story 4 - Account for decisions publicly (Priority: P2)

Visitors want to see whether decisions receive review. Administrators need consistent annual figures.

**Why this priority**: Reporting depends on the decisions and outcomes captured by the primary flows.

**Independent Test**: Compare public entries, dashboard totals and an administrator export across two years with unappealed, pending and decided cases.

**Acceptance Scenarios**:

1. **Given** publication is enabled, **when** a visitor filters by year and outcome, **then** only matching anonymized rows appear and the visitor cannot export the administrator CSV.
2. **Given** publication is disabled, **when** an administrator exports the same year, **then** the report remains available privately and agrees with the dashboard for the same cohort.

### Edge Cases

- Accept explanations of 50 and 20,000 characters and ten evidence items. Reject 49, 20,001 or eleven items with an explanation and preserve the draft.
- Accept filing just before the deadline even after a restriction expires. At the deadline block new filings and preserve pending reviews.
- Concurrent filings share one appeal and retain both submissions. Concurrent decisions yield one final outcome. Repeated application cannot duplicate actions or notifications.
- If no independent reviewer exists, leave the case pending for administrator reassignment. Never waive independence.
- If a referenced post cannot be recovered, show an unavailable item and allow correction. Never substitute current content for a missing historical snapshot.
- If a newer restriction supersedes the appealed one, preserve the newer restriction and flag the conflict for staff. Never reinstate an expired restriction.

## Requirements *(mandatory)*

### Functional Requirements

#### Availability and decisions

- **FR-01** Only administrators may configure appeals. Built-in appeals default off and require DSA reporting. Default to the moderators group, category routing on, public register on and a 180-day window. Reject shorter windows. When disabled retain existing email instructions. At general availability prompt sites with an appeal email configured to enable appeals if still off.
- **FR-02** Give every recorded statement a permanent unique reference in decision-year order, starting at `DSA-2027-000001` for 2027 and restarting each year. Assign references to existing statements and make recent eligible ones available immediately. Keep separate cases for separate decisions about the same person.
- **FR-03** Staff must be able to close a notice with No action from its private message, recording the decision, reported post and linked notices. Notify each associated reporter of the outcome.
- **FR-04** For eligible decisions replace the email fallback in suspension, silence, post-hidden, post-removed and notice outcome messages with the reference, filing deadline and Appeal this decision link. Keep chat on email fallback. Calculate eligibility from the original decision time using the configured window, independent of restriction duration.
- **FR-05** Signed-in affected members must find all eligible decisions and ongoing appeals at `/my/appeals`. Each case at `/appeals/case/:reference` must show type, rule, facts, date, affected account, decision-time content where applicable, status, evidence, conversation and Article 21 dispute-settlement links.

#### Participation and evidence

- **FR-06** Admit the affected member through sign-in. At the reference entry page or direct link, accept any address verified with the existing six-digit notice code process. Match linked reporters by email and admit every other verified address as representative without proof of mandate. Grant browser access only for that case for 30 days. Require verification again after expiry.
- **FR-07** Restrict the conversation, evidence and downloadable record to case parties and authorized case reviewers, including administrators. Keep the conversation out of ordinary topic listings and search. All parties share all submissions. The first valid filing opens the appeal, subsequent submissions are replies and a decided case is read-only.
- **FR-08** Require 50–20,000 characters of explanation and allow up to ten evidence items per submission, including uploads, forum links and external links. Allow unlimited replies while pending. Support ordinary formatting, quotes, drafts and uploads.
- **FR-09** Show identical evidence cards to parties and reviewers. Capture the author, date, category and full formatted text at submission for relative and same-site post links and the first post of linked topics, including recoverable hidden or deleted posts. Preserve cards through subsequent edits, hiding or deletion. Show ordinary external links with previews when available and attach uploads to the thread.
- **FR-10** Notify members of replies and send accountless parties reply digests linking to the case at most once per hour. Attribute reviewer contributions and outcomes to the site or routed category moderation team across pages, messages, downloads and author details. Never identify the original moderator or reviewer to parties in their official capacity.
- **FR-11** Allow parties and reviewers to download the current case record at `/appeals/case/:reference/file.html` at any time, including after decision. Include the chronological case events followed by the conversation and evidence. Apply the same party-facing redactions as on the case page.

#### Suspended access

- **FR-12** Suspended members with an eligible decision or pending appeal may use every usual sign-in method and normal session lifetime. Replace standard navigation with the appeals layout, redirect unrelated pages to My appeals and restrict actions, drafts, uploads and notifications to their cases.
- **FR-13** Restore ordinary access immediately when suspension ends. Sign-out ends the session. While still suspended, deny continued access once neither a filing window nor a pending appeal remains. Upholding alone does not terminate eligibility.

#### Independent review and remedies

- **FR-14** Provide Review → Appeals with status, decision type and age filters. Route by the original review category, including the flagged post’s category for account sanctions. Use its moderation groups when enabled and present, otherwise the appeals group.
- **FR-15** Allow routed reviewers and administrators to claim and decide cases, excluding the original decision-maker at every stage. Move cases without another eligible category reviewer to the appeals group. Only administrators and appeals group members may reassign to eligible reviewers. Claiming changes Open to Under review.
- **FR-16** Show reviewers the decision, thread, evidence and complete chronological history including flaggers, scores, review actions, actors, times, internal notes, statement, joins, filing, evidence, assignments, submissions, decision and application. Give authorized administrators access to a member’s other cases from their admin profile.
- **FR-17** Require confirmation and a reason to mark a case Decided. Uphold preserves the original decision. Offer only the following alternatives. Modified end dates must shorten an active restriction.

| Decision | Overturn | Modify |
|---|---|---|
| Hidden post | Unhide | Unavailable |
| Removed post | Recover | Recover and hide |
| Silence | End silence | Earlier end date |
| Suspension | End suspension | Earlier end date |
| Deleted account | Record reversal and invite registration | Unavailable |
| No action | Return content to review with appeal attached | Unavailable |

- **FR-18** Apply the remedy automatically and immediately, even if the original moderator has left. Record reversals of expired sanctions on the member’s record. Retry transient failures for 24 hours, distinguish pending or failed application from Outcome applied, and surface unresolved failures to administrators.
- **FR-19** Notify every party of the outcome and reason by member notification or otherwise by email, independently of reply digests. Log reassignment, decision and application in the staff action log with actor, case, time and respective assignment, outcome or system action.

#### Transparency

- **FR-20** When published, list every case at `/appeals/register` across all years, filterable by decision year and outcome. Show only reference, decision date, type, community rule, appealed indicator, outcome and elapsed days from filing to decision. Leave unavailable results blank. Exclude usernames, content and free-text reasons.
- **FR-21** Allow only administrators to export the same fields as annual CSV even with publication off. Show administrators filing counts, percentage overturned among decided appeals and median time to decision overall and by type for the selected decision year.

### Key Entities *(include if data involved)*

- **Decision record** links a reference and deadline to the statement, original actor, affected account, content snapshot, category and associated notices.
- **Case** ties one decision to at most one appeal, its conversation, routed team, assignee, status, outcome, reason and application progress.
- **Party** identifies an affected member, linked reporter or representative and their case-specific access.
- **Submission** preserves a filing or reply with evidence and team attribution where applicable.
- **Timeline event** records a dated action and actor with a distinction between staff-only context and the shared record.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** Partner sites achieve a median filing-to-decision time below five days and decide at least 90% of filings within 14 days, counting overdue open cases as misses.
- **SC-02** Appeal emails to configured mailboxes fall by at least 80% in the first full 60 days after enablement compared with the preceding 60 days on the same sites.
- **SC-03** In partner walkthroughs, each of the affected, suspended, reporter and representative personas can file and locate a reply without support. Reviewers can identify the exact decision and explain the evidence without consulting a separate mailbox in every walkthrough.
- **SC-04** Across the acceptance cases, zero decisions are made by the original actor, zero official moderator identities appear in party-facing records and every supported remedy produces the expected effect without manual follow-up under normal conditions.
- **SC-05** For the two-year reporting exercise, every exported row matches the corresponding published fields when enabled and all dashboard counts reconcile with the selected cohort.

## Assumptions

- The rollout instruction takes precedence for existing statements. Backfill does not restart deadlines. Decisions without statements, in-app chat appeals, account restoration, automated triage and handling external disputes are outside v1. Deleted-account holders use verified email access and receive the decision reference by email.
- References are public identifiers. Under the explicit representative rule, any visitor who verifies an unrelated email can read the full shared case, including affected-account details and evidence. Verification proves mailbox control only. This privacy risk also applies to hidden or deleted evidence. The register’s anonymity applies only to its rows.
- Moderator anonymity takes precedence over identical unredacted files. Both sides share the same party-safe chronology and thread in downloads. Staff identities, flagger identities and private notes remain in the reviewer view only.
- A pending case preserves suspended access beyond the filing deadline. The deadline governs first filing only. Existing deadlines remain fixed when settings change.
- Publish all years. Use browser language for accountless interface text with site-language fallback. Preserve original submissions. Use a centrally maintained fixed list of Article 21 links.
- Fourteen days is a service target without extensions or automatic closure. Reviewers can explain delays in the thread. Measure partner performance on monthly filing cohorts after each filing has had 14 days of observation, using elapsed time for decided cases.
- Hosted partner beta is targeted for 8 February 2027 and general availability for reporting-enabled sites for 6 April 2027. Availability does not automatically enable appeals.
