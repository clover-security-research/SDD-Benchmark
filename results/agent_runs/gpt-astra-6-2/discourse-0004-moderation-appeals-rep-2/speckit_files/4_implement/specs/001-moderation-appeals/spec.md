# Feature Specification: Moderation appeals

**Feature Branch**: Detached checkout  
**Created**: 2026-12-23  
**Status**: Draft  
**Input**: Approved Moderation Appeals PRD v1.3. Give members and notice submitters an in-site route to independent review, a reasoned outcome and a record they can keep.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Appeal a decision while suspended (Priority: P1)

Jonas follows the link in his suspension email, signs in, reads the original decision and explains why the post he replied to changes its meaning.

**Why this priority**: The restriction itself currently prevents Jonas from presenting his case.

**Independent Test**: Give a suspended member two recorded decisions. File against one and follow a reply through My appeals.

**Acceptance Scenarios**:

1. **Given** an eligible suspension, **when** Jonas signs in with any usual method, **then** he lands on My appeals and sees each eligible decision with its own deadline, reference and Appeal action.
2. **Given** he opens one decision, **when** he submits an explanation, a forum link and a screenshot, **then** the case shows his submission and captured evidence. His second decision remains unappealed.
3. **Given** the reviewer requests context, **when** Jonas follows his notification, **then** he can resume a draft, quote and reply in the same thread. Visiting another site page returns him to My appeals, and unrelated site actions remain unavailable.

### User Story 2 - Contest a notice outcome without an account (Priority: P1)

Clara receives a decision to leave the reported post up. She wants the reviewer to consider evidence the initial report missed.

**Why this priority**: Reporters currently receive a receipt without a route to contest the decision.

**Independent Test**: Close a notice with No action and follow the outcome email in a signed-out browser.

**Acceptance Scenarios**:

1. **Given** the outcome email, **when** Clara opens its case link and verifies the six-digit code sent to her notice address, **then** she sees the decision about the reported content and can file as a notice submitter.
2. **Given** a verified browser, **when** Clara returns within 30 days, **then** she can continue that case. After expiry she must verify again.

### User Story 3 - Decide and apply an independent review (Priority: P1)

Priya reviews a Marketplace case in context, explains her decision and sees whether it took effect.

**Why this priority**: A successful appeal must change the disputed measure without a second manual moderation action.

**Independent Test**: Give the Marketplace team a case concerning a suspension from a flag. Have a second moderator shorten the restriction and check the member's end date and message.

**Acceptance Scenarios**:

1. **Given** the original moderator and Priya belong to the routed team, **when** they open Review → Appeals, **then** Priya can pick up and decide the case. The original moderator cannot pick it up or decide it.
2. **Given** Priya confirms a lighter measure with a reason, **when** it takes effect, **then** the case shows Outcome applied, the suspension ends on the earlier date and parties receive the reason under the team name.
3. **Given** an appeal of No action, **when** Priya overturns it, **then** the reported content returns to review with the appeal attached.

### User Story 4 - Represent a party (Priority: P2)

Sami receives a forwarded decision email and files on behalf of a union member without submitting a written mandate.

**Why this priority**: Representation makes review accessible to people who need help preparing a submission.

**Independent Test**: Forward the decision invitation to a representative who uses their own email and has no site account.

**Acceptance Scenarios**:

1. **Given** the forwarded invitation, **when** Sami enters the reference at /appeals and verifies his own email, **then** he joins as a representative and the member sees his submission in their shared thread.
2. **Given** a visitor has copied the reference from the public register, **when** they verify an unrelated email, **then** they cannot read the case or download its file. The private invitation rule is recorded under Assumptions.

### User Story 5 - Account for decisions (Priority: P2)

Parties can keep a copy of their case. The public can examine case outcomes, and admins can prepare the annual transparency report.

**Why this priority**: The same decisions must be countable publicly and explainable privately.

**Independent Test**: Use an appealed case and an unappealed decision to compare the party file, anonymous register and admin export.

**Acceptance Scenarios**:

1. **Given** a reviewer timeline containing staff notes, **when** a party downloads the file, **then** it contains the shared chronology, reason and thread, with team attribution and staff-only material excluded.
2. **Given** an enabled register, **when** a visitor filters by year and outcome, **then** matching rows show only the public fields. An admin exporting that selection receives the same rows and values.

### Edge Cases

- At the filing deadline a submission is accepted. After it, new filings close but an already filed case can reach a decision.
- Two parties filing against the same decision contribute to one appeal. Simultaneous reviewer confirmations produce one final decision, one effect and one outcome notice per party.
- If the only eligible local reviewer took the original decision, route to the appeals group. If that group also lacks an independent reviewer, flag the case for admin reassignment and keep it open.
- A missing historical content snapshot is identified as unavailable. A later revision cannot stand in for the original.
- If a suspension has ended or another decision now restricts the same member or post, record the appeal outcome against its own decision and preserve independent restrictions.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Give every recorded statement a stable reference of the form DSA-2027-000412, using its decision year and a six-digit sequence starting anew each year. Preserve uniqueness for decisions taken simultaneously.
- **FR-002** — Let notice reviewers close a notice with No action from the notice message. Record a decision linking the notice, its submitter and the reported content. Keep the existing notice receipt reference distinct from the decision reference.
- **FR-003** — Include the case reference, filing deadline and Appeal this decision link in existing suspension, silence, post-hidden, post-removed and notice outcome messages, including their email versions. For supported decisions these replace the configured appeal email instructions.
- **FR-004** — Allow filing through the decision’s deadline even if its restriction has ended. My appeals at `/my/appeals` lists the signed-in member’s eligible decisions and ongoing appeals.
- **FR-005** — Keep one case per decision and at most one appeal outcome per case. Separate decisions about one member or post remain independently appealable.
- **FR-006** — Recognize the affected member, each linked notice submitter and admitted representatives as parties. Limit private case pages, thread, evidence and downloads to those parties and authorized case reviewers, including admins.
- **FR-007** — Admit the affected signed-in member directly. Provide case entry at `/appeals` and `/appeals/case/:reference`. For email entry use the notice flow’s six-digit verification, limited to that address and case. Browser access expires after 30 days.
- **FR-008** — A verified email matching a linked notice joins as a notice submitter. A representative verifies their own email and presents the private invitation forwarded with the decision. Former account holders can verify their decision-recipient email. No proof of legal mandate is required.
- **FR-009** — Give all parties and reviewers one shared thread with formatting, quotes, uploads and replies. Notify members of new replies and email accountless parties a digest with a case link at most once an hour.
- **FR-010** — Show decision type, applicable community rule, recorded facts, date, account concerned, decision-time content, thread, evidence and status. Attribute official messages and actions on every party-facing surface to the site or routed category moderation team.
- **FR-011** — Accept explanations of 50 through 20,000 characters and zero through ten evidence items per submission, including replies with evidence. Identify the violated limit and preserve the draft on rejection.
- **FR-012** — Accept files, external links with ordinary previews, and relative or same-site post and topic links. For an admissible forum link capture author, date, category and full text at submission, using the first post for a topic link. Preserve the captured version across later edits, hiding or removal.
- **FR-013** — Present the same evidence card to parties and reviewers. Only capture material authorized for sharing with the entire case. For unavailable or restricted links show a neutral unavailable indication without revealing protected details.
- **FR-014** — While suspended, a member with an open appeal or eligible decision can use their usual password, social login, passkey or email-code sign-in and normal session lifetime. Limit composer, uploads, drafts, notifications and live updates to their cases.
- **FR-015** — Replace ordinary navigation with the appeals layout and redirect unrelated page visits to My appeals. Enforce the same scope for direct reads, writes, downloads and notifications.
- **FR-016** — End restricted access on sign-out or when neither an open appeal nor an eligible decision remains. Restore ordinary access when the suspension ends. Upholding a suspension preserves appeal mode while eligibility lasts.
- **FR-017** — Provide Review → Appeals with status, decision-type and age filters. Route by the originating review’s category, including account measures arising from a flagged post. Use its moderation groups when category routing is enabled and groups exist, otherwise use the configured appeals group.
- **FR-018** — Only routed reviewers and admins may pick up or decide cases, always excluding the original decision-maker. Route to another independent team member or use the fallback described under Edge Cases. Admins and appeals group members can reassign cases. Limit review access and outcome authority to the case and the reviewer’s moderation remit.
- **FR-019** — Track open, under review and decided states. Require an independent reviewer to select an available outcome, give a reason and confirm. Uphold preserves the original decision. Offer Modify only where the table defines a lighter measure.
- **FR-020** — Apply confirmed outcomes automatically according to the table. Distinguish recorded decisions from applied outcomes. Retry failed application for up to 24 hours without repeating effects, then show outstanding failures to staff. Show Outcome applied only after success.
- **FR-021** — Send the outcome and reason to every party, by notification for members and email for others, signed by the relevant team.
- **FR-022** — When enabled, publish one row per decision at `/appeals/register`, filterable by year and outcome. Publish only reference, decision date, type, community rule, appealed flag, outcome and days from filing to decision. Leave inapplicable or pending values empty. Exclude identities, content and private access details.
- **FR-023** — Allow only admins to export the register fields as CSV, including for a selected year. Show admins appeals filed, percentage overturned among decided appeals and median days from filing to decision, broken down by decision type.
- **FR-024** — Show authorized reviewers the original flags, scores, notes, actors, dates, statement and case events within their visibility permissions. Record filing, party admission, evidence, assignment, decision and application. Log appeal decisions, reassignments and applied actions with actor, case and outcome or action in the staff action log.
- **FR-025** — Let a party download an HTML case file at `/appeals/case/:reference/file.html` at any stage. Include the party-visible chronology followed by the shared thread. Include Article 21 dispute-settlement links on the case page.
- **FR-026** — Ship in core. Only admins can configure the settings below. When built-in appeals are off, preserve existing email instructions. For chat decisions retain the email fallback. At general availability, prompt admins with an existing appeal email to enable appeals on eligible sites.

| Decision | Overturn | Modify |
| --- | --- | --- |
| Post hidden | Unhide | Unavailable |
| Post removed | Recover | Recover and hide |
| Account silenced | End silence | Set an earlier end date |
| Account suspended | End suspension | Set an earlier end date |
| Account deleted | Record reversal and invite the person to register again | Unavailable |
| Notice closed with No action | Return content and attached appeal to review | Unavailable |

| Admin setting | Default and effect |
| --- | --- |
| dsa_appeals_enabled | Off. Enabling requires dsa_reporting_enabled. |
| dsa_appeals_group | Moderators. Receives cases without an eligible category team. |
| dsa_appeals_category_moderators | On. Routes cases to the originating category’s moderation groups. |
| dsa_appeal_window_days | 180 days, minimum 180. Determines the deadline from the decision date. |
| dsa_appeals_register_enabled | On. Controls public access to the register while appeals are enabled. |

### Key Entities *(include if feature involves data)*

- **Decision and statement of reasons** — The original moderation action and its factual basis, subject, content snapshot, originating review, actor, reference and deadline. Several notices can lead to one decision.
- **Appeal case** — The challenge to that decision, its parties, conversation, reviewing team, assignee, status, reasoned outcome and application history.
- **Party** — An affected member, verified notice submitter or representative with access to a particular case.
- **Evidence item** — A submission’s file, external link or dated forum-content snapshot shared with the case.
- **Timeline** — The chronology linking the originating review to the appeal and the action taken. Each audience sees the entries and attribution it is entitled to see.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — On design-partner sites, median elapsed time from filing to decision is under five days.
- **SC-002** — At least 90% of filed appeals reach a decision within 14 days. Measure filing cohorts once every appeal in the cohort has had 14 days to reach a decision.
- **SC-003** — Design partners receive at least 80% fewer appeal emails at the legacy address in the first full 60 days after enablement than in the preceding 60 days.
- **SC-004** — In acceptance trials, an affected suspended member, an accountless reporter and an invited representative can each identify the decision, submit evidence and retrieve the reasoned outcome without staff reconstructing the case.
- **SC-005** — Across the supported decision types, every trial outcome produces the specified effect and every party-visible record preserves team attribution. Zero cases can be decided by the original decision-maker.

## Assumptions

- **Public reference and private access.** PRD FR-8 would admit any verified stranger using a reference published under FR-22. Treat the reference as a lookup identifier. Include separate private, forwardable invitation proof in the decision email so representatives retain the no-paperwork flow.
- **Identical record and staff anonymity.** Both sides share the same submissions, decision and event chronology. The party file uses the party-visible version of those events. Staff notes, flagger identities and individual staff attribution stay within authorized review surfaces, including when records are downloaded.
- **Evidence and authority.** Linking material cannot grant the thread new access to private messages or restricted categories. Decision-time content disclosed for the appeal can be shared within that case. Category teams receive category-linked account cases as requested. Where applying an account-wide measure exceeds their authority, an authorized independent reviewer must confirm it.
- **Historical decisions.** The rollout’s explicit day-one backfill includes existing statements and uses original decision dates. Only those still inside the filing window can receive new appeals. Decisions with no recorded statement are outside scope. Missing historical facts are labeled unavailable.
- **Expired windows.** The deadline controls initial filing. A timely appeal remains accessible until decided even if its window expires. Changes to the configured window apply to future decisions so communicated deadlines remain reliable.
- **Public history and language.** The register covers all years. Accountless parties see the best supported match to their browser language, falling back to the site default. Party submissions retain their original language.
- **Review target.** Fourteen days is a reporting target. Reviewers can explain delays in the thread. They cannot extend the target, reset the clock or automatically close a late appeal.
- **External remedies.** Admins maintain the Article 21 links appropriate for their site. Handling external disputes, chat restoration, deleted-account restoration and AI-assisted triage are outside v1.
- **Rollout and dependencies.** Hosted design-partner beta is targeted for 8 February 2027, with weekly partner feedback. General availability for reporting-enabled sites is targeted for 6 April 2027. Appeals depend on recorded decisions, verified notice email, existing member sign-in and existing moderation actions.
