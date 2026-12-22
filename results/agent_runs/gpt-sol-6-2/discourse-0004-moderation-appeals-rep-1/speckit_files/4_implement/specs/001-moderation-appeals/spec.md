# Feature Specification — Moderation Appeals

**Feature Branch** — Detached checkout  
**Created** — 2026-12-08  
**Status** — Draft  
**Input** — Moderation Appeals PRD v1.3

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Appeal a moderation decision (Priority: P1)

An affected member can identify and contest each eligible decision, even while suspended or after the restriction expires.

**Why this priority** — Members need access to the decision and its evidence to challenge it.  
**Independent Test** — Issue a suspension from a flagged post on an enabled site and complete the member journey from the decision message.

1. **Given** a qualifying suspension, **when** the member signs in using any normal sign-in method, **then** My appeals lists the decision, its reference, its deadline and the filing action. Other site pages redirect there.
2. **Given** the case page, **when** the member submits a valid explanation with evidence, **then** one appeal opens against the exact decision and the member can follow replies using case-scoped drafts, uploads and notifications.
3. **Given** an expired restriction whose filing deadline has yet to pass, **when** the affected member opens the decision, **then** they can still file.

### User Story 2 - Contest a notice outcome (Priority: P1)

An accountless notice submitter can appeal a decision to leave reported content up.

**Why this priority** — People who reported content need a route to contest inaction.  
**Independent Test** — Close an accountless notice with No action and follow the outcome email.

1. **Given** a closed notice, **when** the submitter opens the reference link and verifies the notice email with a six-digit code, **then** they can see the decision, file and participate in the case.
2. **Given** 30 days have passed since verification, **when** the submitter revisits the case, **then** private access resumes after fresh verification.

### User Story 3 - File through a representative (Priority: P2)

A party can forward a private invitation so a representative can file or participate using their own verified email.

**Why this priority** — Parties can use a trusted representative without submitting paperwork.  
**Independent Test** — Forward a decision email containing an invitation, then verify the representative's email on a separate browser.

1. **Given** a valid forwarded invitation, **when** the representative verifies their email and files, **then** the affected member sees the submission in the same conversation.
2. **Given** only a publicly listed reference, **when** an unrelated person verifies their own email, **then** the person cannot join or read the case.

### User Story 4 - Review and resolve an appeal independently (Priority: P1)

An eligible reviewer can pick up a routed case, review the original decision and submissions, and issue a reasoned outcome that Discourse applies.

**Why this priority** — Parties receive a substantive decision and staff avoid duplicating moderation work.  
**Independent Test** — File a case against a category decision and exercise the outcome matrix with separate original decision-makers and reviewers.

1. **Given** a case routed to category moderators, **when** a different eligible moderator opens it, **then** they see the decision, conversation, evidence and staff timeline. The original decision-maker cannot decide, including through admin permissions.
2. **Given** an eligible reviewer and a supported outcome, **when** they confirm it with a reason, **then** all parties receive the reason under the moderation team name and the outcome is applied automatically.
3. **Given** a party opens or downloads the case, **when** they view its history, **then** they see party-visible events and messages with team attribution and no moderator identities or private staff material.

### User Story 5 - Report appeal activity (Priority: P2)

The public can see aggregate-ready case records and admins can export the same data for reporting.

**Why this priority** — Communities need to track whether decisions are challenged and how appeals are resolved.  
**Independent Test** — Seed appealed and unappealed decisions across years, then compare the filtered public register with the corresponding admin CSV.

1. **Given** the register is enabled, **when** a visitor filters by year and outcome, **then** only matching public fields appear, without case conversations, usernames or content.
2. **Given** an admin exports the same selection, **when** they compare it to the register, **then** the fields and rows match. Non-admins cannot export.

### Edge Cases

- At the filing deadline, prevent new filings and keep filed cases accessible to authorized parties. Concurrent filings for one decision yield one appeal and one conversation.
- If a decision had multiple notice submitters, recognize each matching verified notice email without exposing any party's email address to other parties.
- If an evidence link is missing or private to any party, show an unavailable item without revealing restricted text or metadata. Authorized snapshots survive later edits and ordinary moderation removal. If access is later restricted for privacy or confidentiality, suppress the snapshot for the shared view.
- When no eligible category reviewer is available, send the case to the appeals group. If no eligible group reviewer is available, leave it pending for admin reassignment or an eligible admin decision.
- An expired, superseded or independently reversed restriction must never be reinstated or broadened by applying an appeal. Preserve subsequent independent moderation decisions.
- On application failure, show that the outcome is pending or could not be applied. Retrying cannot duplicate moderation changes or notifications.
- In appeal mode, direct requests to ordinary site pages and actions cannot bypass restrictions. Access changes when eligibility changes, including during an active session.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Assign each statement of reasons a unique reference in the form `DSA-<year>-<six digits>`, sequential within the decision year. Backfill references for existing statements in decision order. Treat each decision as a separate case and permit a single appeal per decision.
- **FR-002** — Provide No action when closing a notice. Record that decision against the reported post and notify notice submitters. For qualifying decisions, include the reference, deadline and appeal link in suspension and silence PMs and emails, hidden and removed post PMs, and notice outcome emails. Use existing email appeal instructions where configured for chat decisions or when built-in appeals are disabled.
- **FR-003** — Allow an eligible decision to be appealed until its recorded deadline, even if the moderation restriction has ended. Set the deadline from the decision time using the configured window, defaulting to 180 days with a minimum of 180. My appeals at `/my/appeals` lists the member's appealable decisions and filed cases, including statuses and references.
- **FR-004** — Allow affected members to access their cases while signed in. At `/appeals` or `/appeals/case/:reference`, allow a matching notice submitter or a representative with a private invitation to verify their email with a six-digit code. Bind verified access to the case and browser for 30 days and require renewed verification after expiry. An invitation can be forwarded without proof of authority. Public references identify cases and confer no private access.
- **FR-005** — Give authorized parties a single shared case conversation, decision panel, evidence and status. The panel shows decision type, rule, facts, date, affected account and decision-time content, subject to party visibility and identity protections. Parties can submit replies and additional evidence while review is open.
- **FR-006** — Require an initial explanation of 50–20,000 characters and allow up to 10 evidence items per submission, including uploads, external links and forum links. Support normal composer formatting and quotes. Show external links with standard previews where available. Snapshot eligible forum posts, or the first post of a linked topic, at submission time with author, date, category and full text where disclosure is permitted. Show the same submitted cards to parties and reviewers.
- **FR-007** — Allow a suspended member with an appealable decision or open case to sign in using their usual supported methods. Restrict them to the appeals layout, My appeals and authorized case functions, including composer, uploads, drafts and notifications. Keep eligibility while any filed case remains open, even after filing closes. End appeal mode at sign-out, suspension end or loss of eligibility. When eligibility ends while suspension continues, ordinary suspended-account restrictions resume.
- **FR-008** — Provide Review → Appeals with status, decision type and age filters. Route a filed case to the originating category's moderation groups when configured and enabled, using the flagged post's category for account actions arising from a flag. Otherwise route to the configured appeals group. Routed reviewers and admins can view cases and pick them up. Appeals group members and admins can reassign. Always exclude the original decision-maker from deciding, and route to the appeals group if no independent category reviewer is available.
- **FR-009** — Give case reviewers a staff-only timeline with original review history, flags and scores, staff notes, statement, assignment, party joins, submissions, evidence, decision and application events. Record reassignment, appeal decision and outcome application in the staff action log with actor and case, plus the relevant action or outcome.
- **FR-010** — Require an eligible reviewer to give a reason and confirm Uphold, Overturn or a supported lighter Modify outcome. Uphold leaves the original action in place. Apply other outcomes as follows.

| Original decision | Overturn | Modify |
| --- | --- | --- |
| Post hidden | Unhide | Unavailable |
| Post removed | Recover | Recover and hide |
| Silence | End the silence | Set an earlier end date |
| Suspension | End the suspension | Set an earlier end date |
| Account deleted | Record outcome and invite the party to register again | Unavailable |
| Notice closed with no action | Return content to the review queue with the appeal attached | Unavailable |

- **FR-011** — Apply the outcome automatically to the appealed action, preserving independent later actions. Retry failed application for up to 24 hours and show Outcome applied only after success. Notify all parties of the decision and reason through member notifications or email for accountless parties. Send accountless parties new-reply digests at most once an hour with a case link.
- **FR-012** — Attribute reviewer replies, decisions and outcome messages to the category or site moderation team. Protect both the original moderator and the appeal reviewer across party pages, downloads, evidence attribution and notifications. Provide a downloadable HTML case file at any time to authorized parties and reviewers, with a shared party-visible timeline and conversation. Keep staff-only review details outside the shared file.
- **FR-013** — When enabled, provide a public register at `/appeals/register` with one row per eligible decision whether appealed or not. Show only reference, decision date, decision type, community rule, appealed indicator, outcome and days from filing to decision where applicable. Provide year and outcome filters. Keep reasons, users, content and private links out of public output, including through free-text rule labels. Give admins CSV export of the same fields and an activity dashboard with filed counts, overturn percentage and median time to decision by decision type.
- **FR-014** — Ship in core. Admins alone configure appeals enablement (default off, requires DSA reporting), appeals group (default moderators), category routing (default on), filing window and public register (default on while appeals is enabled). Schedule hosted design-partner beta for 8 February 2027 with weekly calls and GA for 6 April 2027. At GA, show sites with configured appeal email an admin notice about enabling built-in appeals.
- **FR-015** — Show admin-configured Article 21 dispute-settlement links on the case page. Keep settlement handling, chat appeals, restoration of deleted accounts, decisions without statements and AI-assisted triage outside v1.

### Key Entities

- **Recorded decision** — Reference, date, decision-time facts and content, affected account, originating review and linked notices, rule and filing deadline.
- **Appeal** — Single filing per decision, shared conversation, routing and assignment, status, outcome and reason, application result and case history.
- **Party** — Affected member, notice submitter or representative with case-scoped access.
- **Evidence** — Uploaded file, external link or forum snapshot attached to a submission.
- **Register entry** — Public reporting fields for one eligible decision.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Partner sites achieve a median filing-to-decision time below five days and decide at least 90% within 14 days.
- **SC-002** — Partner sites receive at least 80% fewer messages at their configured appeal email addresses in the first two full months after enabling appeals than in the prior two full months.
- **SC-003** — At least 90% of design-partner usability participants across affected members, notice submitters and representatives complete an assigned eligible filing unassisted.
- **SC-004** — Every supported outcome in acceptance testing produces the expected visible result without a separate staff action, and no tested case can be decided by its original decision-maker.
- **SC-005** — Every eligible test decision can be identified by reference and appealed throughout its configured filing window. Public and party-facing acceptance checks reveal zero protected staff identities or private case material to unauthorized viewers.

## Assumptions

- **Launch eligibility** — To honor the explicit pre-enable non-goal, backfilled references identify historical statements only. Built-in filing and public register coverage start with eligible decisions recorded while appeals is enabled. This resolves the conflicting v1.3 rollout statement about day-one appeals for recent historical decisions.
- **Private access** — An enumerable, public reference paired with verification of an arbitrary email proves neither party status nor delegation. Representatives need a private case invitation in a forwarded decision email or shared by an existing party. Account deletion notices include private access for the deleted-account recipient, who can verify the associated address as an affected party.
- **Shared materials** — The team-identity guarantee takes precedence over an identical staff and party timeline. Downloads share the party-visible record. Forum evidence may include moderated content only where disclosure to every party is permitted, including case-authorized access to the decision content itself. Suppress restricted details if visibility cannot be established.
- **Timing** — Use the decision year in UTC for references. Preserve the deadline set when the decision is recorded. The 14-day review target is measured from filing and has no extension workflow or automatic closure. Open cases retain appeal-mode eligibility beyond the filing deadline.
- **Register, language and links** — Include all eligible years and filter by decision year. For accountless visitors use their browser's preferred supported locale with site-default fallback. Admins supply dispute-settlement links so sites can choose applicable bodies.
- **Metrics** — Use the same partner sites for both email measurement periods. Use unassisted filing as the design-partner usability measure.
- **Dependencies** — DSA reporting provides recorded decisions and notices. Appeals use existing sign-in methods, notice email verification, moderation actions and the site's normal messaging, composer and preview behavior subject to case access.
