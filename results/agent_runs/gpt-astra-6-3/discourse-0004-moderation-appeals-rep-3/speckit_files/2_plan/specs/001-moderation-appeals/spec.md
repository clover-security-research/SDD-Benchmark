# Feature Specification: Moderation Appeals

**Feature Branch**: Detached checkout (feature directory `001-moderation-appeals`)  
**Created**: 2026-12-23  
**Status**: Draft  
**Input**: Approved Moderation Appeals PRD v1.3, covering in-site complaints about recorded moderation decisions and notice outcomes.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Challenge a decision while suspended (Priority: P1)

Jonas follows his suspension email, reads the original post and reasons, submits evidence and continues the conversation while suspended.

**Why this priority**: Members currently lose access when they most need to explain their case.

**Independent Test**: Suspend a member with two recorded decisions and exercise each enabled sign-in method.

**Acceptance Scenarios**:

1. **Given** an eligible suspension, **When** Jonas signs in, **Then** My appeals lists both decisions separately and ordinary forum pages redirect there.
2. **Given** the original post has changed, **When** he opens the suspension, **Then** he sees the decision-time version, rule, facts and deadline.
3. **Given** a saved draft, **When** he resumes it, quotes a post, attaches a screenshot and submits a valid explanation, **Then** only that case opens and he can see the same evidence as the reviewer.
4. **Given** a team reply, **When** he follows its notification, **Then** he can respond without seeing the reviewer's identity or gaining ordinary forum access.

### User Story 2 - Contest a notice outcome or represent a party (Priority: P1)

Clara contests a decision to leave reported content up. Sami acts for a member who forwarded a decision email.

**Why this priority**: Both need a route to review without a forum account.

**Independent Test**: Close a notice with No action and use separate browsers for the reporter and a representative.

**Acceptance Scenarios**:

1. **Given** Clara's outcome email, **When** she follows the link and verifies the reporting address, **Then** she joins as a notice submitter and can file against the identified post.
2. **Given** a reference, **When** Sami enters it at `/appeals` and verifies his own unrelated address, **Then** he joins as a representative without paperwork and the affected member sees his submissions.
3. **Given** an existing appeal, **When** another party contributes, **Then** everyone sees one conversation and the queue contains one appeal.
4. **Given** 30 days have elapsed since verification, **When** the visitor returns, **Then** access requires fresh verification and the existing conversation remains intact.

### User Story 3 - Decide an appeal independently (Priority: P1)

Priya reviews a Marketplace suspension with its history, asks a question and confirms a reasoned outcome.

**Why this priority**: Independent review and delivery of the remedy complete the complaint process.

**Independent Test**: Use a filed case for each row of the outcome table and compare the resulting restriction, history and party messages.

**Acceptance Scenarios**:

1. **Given** the original moderator and Priya belong to the routed team, **When** they try to claim the case, **Then** only Priya can claim and decide it.
2. **Given** Priya sees staff notes and actors, **When** she replies and a party downloads the file, **Then** the reply carries the category team name and private history stays confidential.
3. **Given** an active suspension, **When** Priya confirms Overturn with a reason, **Then** the suspension ends automatically, normal access resumes and all parties receive the reason.
4. **Given** a temporary failure applying a remedy, **When** the reviewer returns, **Then** the decision remains recorded and application is confirmed only after success.

### User Story 4 - Account for moderation outcomes (Priority: P2)

Admins configure appeals and report on decisions. Visitors can inspect the public register.

**Why this priority**: Reporting depends on consistent records of decisions and appeals.

**Independent Test**: Compare unappealed, pending and decided cases across two years with the register, export and dashboard.

**Acceptance Scenarios**:

1. **Given** a public register, **When** a visitor filters by year and outcome, **Then** matching rows contain only the published fields and no user or content details.
2. **Given** the same filters, **When** an admin exports CSV, **Then** rows agree with the register and a non-admin cannot export.
3. **Given** publication is disabled, **When** a visitor revisits the register, **Then** no rows are available and admin reporting still works.

### Edge Cases

- Concurrent decisions receive distinct references. The first decision of a new year starts at 000001. Reprocessing an existing statement preserves its reference.
- Accept 50 and 20,000 characters and ten items. Reject 49, 20,001 or eleven items with an explanation and retain the draft.
- Reject wrong, expired or reused codes without granting access. Verification for one case gives no access to another.
- At the filing deadline accept a first submission. Immediately afterwards reject new filings, while allowing pending reviews to finish.
- Concurrent filings preserve both submissions in one thread. Concurrent confirmations produce one final outcome and one remedy.
- If no independent reviewer exists, leave the case pending and alert admins. Never waive independence.
- If a later restriction supersedes the appealed one, preserve it. Record an already expired measure as resolved on the appeal record without restarting it.

## Requirements *(mandatory)*

### Functional Requirements

#### Eligibility and discovery

- **FR-01**: Only admins may configure core appeals. `dsa_appeals_enabled` defaults off and requires `dsa_reporting_enabled`. While inactive, retain existing email instructions and deny access to appeals surfaces. At general availability suggest activation to admins with `dsa_moderation_appeal_email` configured.
- **FR-02**: Give every new and existing statement a unique, stable site reference in decision-year sequence, formatted `DSA-2027-000412`. Associate each decision separately with its reasons, originating review, account, content and related notices where applicable.
- **FR-03**: Staff closing a notice through **No action** in its private message must record that decision against the reported post and send the reporter the outcome.
- **FR-04**: Allow filing through the original decision time plus `dsa_appeal_window_days` (default and minimum 180 days), even after a restriction ends. Include recent existing statements on activation. Show affected members eligible decisions, deadlines, references, filing actions and ongoing cases at `/my/appeals`.
- **FR-05**: Replace appeal email instructions in eligible suspension and silence messages and emails, hidden and removed post messages and notice outcome emails with the reference, deadline and **Appeal this decision** link to `/appeals/case/:reference`. Keep the email fallback for chat.

#### Participation and evidence

- **FR-06**: Admit signed-in affected members to their own cases. Allow reference entry or direct links and verify the entered email with the existing six-digit notice process. Grant 30 days of access in that browser to that case only. Match any linked notice address as a submitter and admit every other verified address as a representative without proof of mandate.
- **FR-07**: Limit case pages, files, attachments and conversations to parties, routed reviewers and admins. Keep threads out of ordinary forum discovery. Show decision type, rule, facts, date, concerned account, decision-time content, status, shared thread, evidence and Article 21 dispute-settlement links.
- **FR-08**: Require 50–20,000 characters of explanation for filing. Allow up to ten uploads, external links or forum references in total per submission. Open one appeal per decision. Allow all participants unlimited replies with evidence until decision, then retain read and download access.
- **FR-09**: For relative forum post/topic links and links on the site's hostname, capture the referenced post or topic opener at submission, including hidden or deleted versions still retained. Show author, date, category and full formatted text identically to all participants even after later edits or removal. Mark missing sources unavailable. Show external links with standard previews where available and attach uploads to the conversation.
- **FR-10**: Notify members of replies and email accountless participants reply digests with a case link at most hourly. Attribute staff communications to the site or category moderation team. Conceal original moderator and reviewer identities across party views, messages, attribution, attachments' displayed metadata and downloads.
- **FR-11**: Provide an HTML file at `/appeals/case/:reference/file.html` throughout authorized access, including after resolution. Include the chronological case record followed by the conversation and evidence, applying the visibility rules in FR-10 and FR-16.

#### Suspended access

- **FR-12**: While suspended with an eligible decision or unresolved appeal, allow usual password, social, passkey and email-code sign-in where enabled. Use normal session duration. Replace header, sidebar and navigation with appeals navigation and land on My appeals.
- **FR-13**: Restrict suspended sessions to My appeals, authorized cases and their formatting, quotes, drafts, uploads and notifications. Redirect other page visits and deny unrelated reads and actions even through direct requests. End this mode on sign-out, suspension expiry or removal, or loss of eligibility. Restore ordinary suspension restrictions if still suspended without eligibility.

#### Review and remedies

- **FR-14**: Provide Review → Appeals with status, decision type and age filters. Route by the originating review's category, including flagged-post account actions. Use its moderation groups when present and `dsa_appeals_category_moderators` is on (default). Otherwise use `dsa_appeals_group` (default moderators).
- **FR-15**: Allow routed members and admins to claim and decide, excluding the original decision-maker even if an admin. Assign an independent colleague or fall back to the appeals group when necessary. Only admins and appeals group members may reassign to eligible reviewers. Move from open to under review on pickup and decided on confirmation.
- **FR-16**: Show reviewers the decision, conversation, evidence and full timeline with flaggers, scores, notes, original staff actions, actors and times, statement, joins, filing, evidence, assignments, submissions, decision and application. Keep staff notes, flagger identities and individual staff attribution out of party timelines. Allow admins to reach related cases from the concerned user's admin page.
- **FR-17**: Require confirmation and a nonblank reason. Uphold leaves the measure unchanged. Offer only the alternatives below. A shortened active restriction must end earlier than its current end and may end immediately.

| Original decision | Overturn | Modify |
| --- | --- | --- |
| Post hidden | Unhide | Unavailable |
| Post removed | Recover | Recover and hide |
| Silence | End silence | Shorten silence |
| Suspension | End suspension | Shorten suspension |
| Account deleted | Record reversal and invite re-registration without restoring account | Unavailable |
| No action | Return content to review with appeal attached | Unavailable |

- **FR-18**: Apply the confirmed remedy immediately and automatically, regardless of original staff availability. Retry failures for 24 hours without duplicate effects. Show “Outcome applied” only on success and flag unresolved failures for staff. Record reversals of expired measures in the history.
- **FR-19**: Send all parties the outcome and reason under the team name by member notification or otherwise by email. Log reassignment, decision and application in staff history with case, time, responsible actor, outcome or action and system attribution for automatic application.

#### Transparency

- **FR-20**: When `dsa_appeals_register_enabled` is on (default) and appeals active, publish all years at `/appeals/register`, filterable by decision year and outcome. Include only reference, decision date, type, community rule, appealed indicator, outcome and elapsed days from filing to decision. Leave unavailable values blank. Exclude usernames, content and free-text reasons.
- **FR-21**: Give admins the same filtered fields in CSV and a dashboard of filed count, percentage overturned among decided appeals and median filing-to-decision days by decision type.

### Key Entities *(include if feature involves data)*

- **Decision** — one recorded action or no-action finding, with reference, original reasons, context and filing deadline.
- **Appeal** — the single review of a decision, tracking team, assignee, status, deciding reviewer, reason, outcome, revised end date and application time.
- **Party** — an affected member, linked notice submitter or representative participating by account or verified email.
- **Conversation and evidence** — shared chronological submissions with preserved post excerpts in full, files and external references.
- **Timeline** — decision history and dated appeal events with participant and staff visibility boundaries.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01**: Partner sites achieve a median time from filing to decision below five days and decide at least 90% of filings within 14 days, counting overdue open cases as misses.
- **SC-02**: Appeal emails to configured mailboxes fall by at least 80% across partner sites in the first 60 days compared with the preceding 60 days.
- **SC-03**: In partner walkthroughs, a suspended member, accountless reporter and representative each file without support and correctly identify the decision and evidence under review.
- **SC-04**: Across all outcome-table acceptance tests, every supported remedy produces the expected result, no original decision-maker decides their case and no party-facing record identifies staff acting on it.
- **SC-05**: For a two-year sample, 100% of register rows reconcile with the admin export and independently counted dashboard totals.

## Assumptions

- The rollout provision controls historical scope. Existing statements qualify for their remaining window, with no reconstruction of unrecorded decisions. Use the site's calendar year and preserve assigned deadlines. Label missing historical content unavailable.
- Public references plus any verified email permit strangers to join as representatives and read shared material, including retained hidden or deleted evidence. Email verification establishes mailbox control only. This privacy exposure follows the explicit joining and publication rules and warrants review before launch.
- Moderator anonymity takes precedence over literal identical downloads. Parties share the same event chronology and thread with confidential details withheld. Reviewers retain full history. Deleted-account holders may participate by verified email under the representative rule.
- An unresolved case keeps appeal mode available beyond the filing deadline. Fourteen days is a reporting target with no formal extension or automatic closure. Reviewers can explain delays in the thread.
- Publish all years. Use the browser's preferred supported language for accountless visitors, falling back to the site language. Leave submissions in their original language. Admins configure settlement links for local applicability.
- Hosted partner beta is targeted for 8 February 2027 and general availability for 6 April 2027. Dependencies include existing reporting, notice verification, review history and moderation capabilities. Chat restoration, deleted account restoration, automated triage and handling external settlements are outside v1.
