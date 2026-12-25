# Feature Specification: Moderation Appeals

**Feature Branch**: `001-moderation-appeals` (no branch created; no `before_specify` hook is registered)

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "Built-in appeals for moderation decisions, from the Moderation Appeals PRD v1.3 (Approved for build)"

## User Scenarios & Testing *(mandatory)*

<!--
  Stories are ordered by priority. Each one is a slice that can be tested on its own.
-->

### User Story 1 - Affected member appeals a decision (Priority: P1)

A member whose post was hidden or removed, or whose account was silenced or suspended, can see the decision in a case with a short case reference, explain why they think it was wrong, attach evidence, and follow the conversation with the reviewer until the case is decided. A member whose account is suspended can still sign in for this purpose and lands on **My appeals**, which lists every decision about them from the last 180 days.

**Why this priority**: This is the core of the DSA Article 20 obligation and the largest source of support tickets and moderator time. Without it, nothing else delivers value.

**Independent Test**: Take a member with a suspension recorded within the last 180 days. Sign in while suspended, open the case from **My appeals**, file an appeal with a written explanation and one forum-link evidence item, and confirm the case appears to the reviewer with the decision panel, the evidence card and the appeal text.

**Acceptance Scenarios**:

1. **Given** a suspended member with a recorded suspension decision, **When** they sign in with their usual method, **Then** they land on **My appeals** instead of the suspended-account error, and the decision is listed with its case reference and an **Appeal** action.
2. **Given** an affected member opens a case, **When** they view it, **Then** they see the Decision panel (decision type, community rule, facts from the statement of reasons, date, the account concerned, and the content concerned as it was when the decision was taken).
3. **Given** a member files an appeal with a 50-character explanation and a link to a forum post, **When** the appeal is saved, **Then** the link is shown as an evidence card with the post's author, date, category and full text, and the card is what the reviewer sees.
4. **Given** an explanation of 49 characters, **When** the member tries to file, **Then** filing is refused with a message stating the minimum length.
5. **Given** a case is open, **When** the reviewer replies in the thread, **Then** the member receives a normal notification and can reply again as often as needed.
6. **Given** a member with decisions older than 180 days, **When** they open **My appeals**, **Then** those decisions are not listed as appealable.

---

### User Story 2 - Reviewer decides an appeal and the outcome applies itself (Priority: P1)

A reviewer in the routed team opens the case from the review queue, reads the Decision panel, the thread, the evidence and the case timeline, and chooses **Uphold**, **Overturn** or **Modify** with a reason. Discourse applies the outcome without any further manual step, and every party is told the outcome.

**Why this priority**: A decision that cannot be acted on, or that leaves reviewers hunting for the post or the user page, does not meet the requirement. This story closes the loop opened by User Story 1.

**Independent Test**: Use a case for a hidden post, a suspension and a silence in turn. Overturn or modify each one and confirm the restriction changes without any other staff action, and that the affected member and the notice submitters receive the outcome message.

**Acceptance Scenarios**:

1. **Given** a suspended member whose case is open, **When** a reviewer chooses **Overturn** with a reason, **Then** the suspension ends, the member receives a notification titled as a successful appeal, and the case shows "Outcome applied" once the change is in effect.
2. **Given** a silenced member, **When** a reviewer chooses **Modify** and sets an end date earlier than the current end, **Then** the silence ends on the new date and no later.
3. **Given** a reviewer chooses **Modify** and sets an end date later than the current end, **Then** the choice is refused.
4. **Given** a hidden post, **When** a reviewer chooses **Overturn**, **Then** the post is unhidden.
5. **Given** a removed post, **When** a reviewer chooses **Modify**, **Then** the post is recovered and then hidden again.
6. **Given** a reviewer chooses **Uphold**, **When** the decision is recorded, **Then** the restriction stays in place, the reason is sent to all parties, and the member stays in appeal mode until the restriction ends or the window closes.
7. **Given** the moderator who took the original decision is no longer on the team, **When** an overturn is decided, **Then** the outcome still applies in full.
8. **Given** the outcome cannot be applied, **When** the system has retried for 24 hours, **Then** the case shows that the outcome is not applied and admins are told.

---

### User Story 3 - Notice submitter or representative contests a decision (Priority: P2)

A person who reported content through the notice form, with or without an account, can contest the outcome, including a "no action" decision. A representative (a lawyer, union rep, parent or colleague) can join a case with its reference and their own verified email address and file on the party's behalf.

**Why this priority**: Reporters currently have no way to challenge a "no action" result, which a regulator has already questioned. Representatives are needed for members who cannot appeal themselves. Both depend on Story 1 and 2 existing.

**Independent Test**: Submit a notice without an account, close it with **No action**, use the link in the outcome email, verify the email with the 6-digit code, and file an appeal. Then, with a separate address, join the same case as a representative and confirm both parties see one thread.

**Acceptance Scenarios**:

1. **Given** a notice is closed with **No action**, **When** the team confirms, **Then** a case is recorded with decision type "no action" and the notice's post as the content concerned, and the outcome email contains the case reference and an **Appeal** link.
2. **Given** a reporter with no account opens the case link, **When** they enter their email address and the 6-digit code they receive, **Then** they join the case as a notice submitter and can file an appeal.
3. **Given** a reporter verified access less than 30 days ago in this browser, **When** they return to the case, **Then** they are not asked to verify again.
4. **Given** a representative enters a case reference and verifies their own email, **When** they join, **Then** they are recorded as a representative and their posts are visible in the same thread as the member's.
5. **Given** a verification code is wrong or expired, **When** the person enters it, **Then** they are refused and can request a new code.
6. **Given** a person joins with an email that matches a notice on the case, **When** they join, **Then** they are recorded as a notice submitter, not a representative.

---

### User Story 4 - Cases reach the right team, and no one decides their own decision (Priority: P2)

When a case is filed, it goes to the moderation team of the category where the decision was taken, when such a team exists. Otherwise it goes to the appeals group. The moderator who took the decision never decides the appeal.

**Why this priority**: Category moderators know their rules best and design partners asked for this directly. The independence rule is a stated goal (G5).

**Independent Test**: File appeals on decisions taken in a category that has a category moderation group, and in a category without one. Confirm routing for each. Then, with the original decision-maker in the routed team, confirm they cannot pick up or decide the case.

**Acceptance Scenarios**:

1. **Given** a decision taken from a flag in *Marketplace*, which has a category moderation group, **When** the case is filed, **Then** it appears in that group's Appeals tab and not in the global appeals group's.
2. **Given** a decision in a category with no category moderation group, **When** the case is filed, **Then** it goes to the appeals group.
3. **Given** the original decision-maker is in the routed team, **When** they open the case, **Then** they can see it but cannot decide it, and the case is assigned to another member of the team.
4. **Given** the only eligible reviewer is the original decision-maker, **When** the case is routed, **Then** it goes to the admins.
5. **Given** an admin or appeals-group member, **When** they reassign a case, **Then** the reassignment is recorded in the staff action log.

---

### User Story 5 - Public register and transparency export (Priority: P3)

Anyone can see a public register of appealable decisions and their outcomes, with no names and no content. Admins can export the same data as CSV for the yearly transparency report, and see a dashboard of appeal numbers.

**Why this priority**: Required for the DSA transparency report and the regulator. It does not block members from appealing, so it can follow the core flows.

**Independent Test**: With several decided cases in two years, open the register, filter by year and by outcome, and confirm the listed rows match the admin CSV export for the same filter.

**Acceptance Scenarios**:

1. **Given** decided cases exist, **When** an anonymous visitor opens the register, **Then** each case shows its reference, decision date, decision type, community rule, whether it was appealed, outcome and days to decision, and no usernames or content.
2. **Given** the register, **When** a visitor filters by year and by outcome, **Then** only matching rows are shown.
3. **Given** an admin, **When** they export CSV for a year, **Then** the rows and totals match the register for that year.
4. **Given** the register is opened repeatedly, **When** nothing has changed, **Then** it is served from cache like other anonymous pages.

---

### Edge Cases

- A member has several decisions. Each is a separate case, filed and decided separately. Filing one does not affect the others.
- A decision's restriction has already ended (for example, a silence that expired last week). It remains appealable until its window closes; an overturn removes it from the member's record.
- A suspended member has an open case and the case is still undecided after the 180-day window has passed for their last decision. The open case keeps appeal mode until it is decided.
- A suspension ends during an open case. Appeal mode ends, and the case remains readable by the parties through the case link.
- A reviewer overturns a suspension that has already ended on its own. The outcome is recorded and the member is told; no restriction is changed.
- Two parties try to file an appeal on the same case at the same time. Both appeals are recorded in the thread; neither is lost.
- An appeal's evidence link points to a post that is later hidden, edited or deleted. The evidence card still shows the snapshot taken at filing.
- An appeal's evidence link points to a post that does not exist or that the party cannot see. The link is shown as an ordinary link, not an evidence card, and the party is told.
- More than 10 evidence items are added. The 11th is refused.
- A chat-message decision is appealed. Appeals are not offered; the decision message points to the email fallback when one is configured.
- An account deletion decision is appealed. The outcome is recorded and the person is told they may register again. Nothing is restored.
- A decision made before statements of reasons existed. It is not appealable; no case exists.
- A reviewer tries to Modify a "no action" decision or an account deletion. Only Uphold and Overturn are available.
- A deleted account's former owner wants to appeal. They can join only if the email they verify matches the address recorded on the statement (see Assumptions).
- A reviewer asks a question in the thread. The reply appears under the team name, not the reviewer's name.

## Requirements *(mandatory)*

### Functional Requirements

**Cases and references**

- **FR-001**: Every recorded statement of reasons MUST receive a unique case reference of the form `DSA-<year>-<six digits>`, numbered in order within the year.
- **FR-002**: Closing a notice with **No action** MUST record a case with decision type "no action" and the notice's post as the content concerned.
- **FR-003**: When appeals are enabled, every decision message already sent (suspension, silence, post hidden, post removed, notice outcome) MUST include the case reference and an **Appeal this decision** link, in place of the legacy appeal-email line. When appeals are disabled, these messages MUST be unchanged.
- **FR-004**: A decision MUST remain appealable for the appeal window after it was taken, including when its restriction has already ended. The window defaults to 180 days and cannot be set below 180.
- **FR-005**: Each decision MUST be a separate case, decided on its own.

**Parties and access**

- **FR-006**: The parties to a case MUST be the affected member, each notice submitter whose notice led to the decision, and any representatives.
- **FR-007**: A signed-in affected member MUST reach their cases from **My appeals** and from the link in the decision message.
- **FR-008**: A person without an account, and a representative, MUST open a case with its reference and a verified email address. The verification MUST use a 6-digit code sent to the address they enter.
- **FR-009**: Verified access to a case MUST persist in the same browser for 30 days.
- **FR-010**: A person who verifies an email on a case MUST join as a notice submitter if the email matches a notice on the case, as the affected member if it matches the address recorded for the affected account, and otherwise as a representative.
- **FR-011**: All parties and reviewers MUST post in one shared case thread.
- **FR-012**: The case page MUST show each party the Decision panel, the thread, the evidence cards and the case status.

**Filing and evidence**

- **FR-013**: An appeal MUST have a written explanation of 50 to 20,000 characters.
- **FR-014**: An appeal MAY include up to 10 evidence items: uploaded files, links to other websites, and links to posts or topics on this forum.
- **FR-015**: A link to this forum MUST be shown as an evidence card with the post's author, date, category and full text, captured when the appeal or reply is saved.
- **FR-016**: A link to another website MUST be shown as a normal link with its preview.
- **FR-017**: Parties MUST see evidence cards in the thread exactly as the reviewer sees them.
- **FR-018**: Uploads, formatting, quoting and drafts MUST work in the case thread as they do elsewhere.

**Suspended members**

- **FR-019**: A suspended member with an open case or an appealable decision MUST be able to sign in with any of their usual sign-in methods, and MUST be placed in appeal mode.
- **FR-020**: In appeal mode, the member MUST see only **My appeals**, their case pages, notifications and drafts. Any other page MUST redirect to **My appeals**, and the site header, sidebar and navigation MUST be replaced by the appeals layout.
- **FR-021**: Appeal mode MUST end when the suspension ends and no open case or appealable decision remains, or when the member signs out. An open case MUST keep appeal mode until it is decided.

**Reviewing and outcomes**

- **FR-022**: Reviewers MUST see cases in the review queue under an **Appeals** tab, with filters for status, decision type and age.
- **FR-023**: A reviewer MUST choose one of **Uphold**, **Overturn** or **Modify** and give a reason. The reason MUST be sent to all parties.
- **FR-024**: The outcome options MUST be limited as follows:

  | Decision under appeal | Overturn | Modify |
  |---|---|---|
  | Post hidden | Unhide the post | Not available |
  | Post removed | Recover the post | Recover and hide the post |
  | Silenced | Unsilence the member | Set an earlier end date |
  | Suspended | Unsuspend the member | Set an earlier end date |
  | Account deleted | Record outcome; the person may register again | Not available |
  | No action (notice) | Return the content to the review queue with the appeal attached | Not available |

  Uphold is available for every decision type.

- **FR-025**: A Modify end date MUST be earlier than the current end of the restriction and in the future.
- **FR-026**: Outcomes MUST be applied automatically, with no further manual step, and MUST apply the same way whoever decided the appeal, including when the original moderator has left the team.
- **FR-027**: If applying an outcome fails, the system MUST retry for 24 hours. The case MUST show "Outcome applied" once it succeeds, and admins MUST be alerted if it has not succeeded after 24 hours.
- **FR-028**: Parties MUST be notified of the outcome: members by notification, everyone else by email. Messages MUST be signed "The <site> moderation team", or "<Category> moderation team" when a category team decided.
- **FR-029**: A reviewer's reply in the thread MUST show to parties under the team name, not the reviewer's name.
- **FR-030**: The reviewer who took the decision under appeal MUST NOT be able to decide it. The case MUST be assigned to another member of the routed team; if there is none, to the appeals group; if there is none, to the admins.

**Routing**

- **FR-031**: When a case is filed, it MUST be routed to the moderation groups of the category where the decision was taken, when that category has category moderation groups and category routing is enabled. Otherwise it MUST be routed to the appeals group.
- **FR-032**: For decisions taken from a flag, the category MUST be the category of the flagged post.

**Reviewer case view**

- **FR-033**: The reviewer case page MUST show the Decision panel, the thread, the evidence cards and the case timeline.
- **FR-034**: The case timeline MUST show the full history of the decision: flags, moderator actions and times, reviewable notes, assignments, submissions and the outcome. Reviewers only.

**Party-facing record**

- **FR-035**: Any party MUST be able to download the case file at any time. It MUST contain the party-facing timeline followed by the thread.
- **FR-036**: The party-facing timeline and case file MUST NOT identify any moderator, reviewer or flagger.
- **FR-037**: Party-facing notifications and emails MUST NOT identify any moderator, reviewer or flagger.
- **FR-038**: Parties without an account MUST receive new-reply digests at most once an hour, each with a link back to the case.

**Transparency**

- **FR-039**: A public appeals register MUST list each case with its reference, decision date, decision type, community rule, whether it was appealed, outcome and days to decision. It MUST NOT show usernames or content, and MUST be filterable by year and outcome.
- **FR-040**: The register MUST be served from cache like other anonymous pages.
- **FR-041**: Admins MUST be able to export the register data as CSV for a chosen year.
- **FR-042**: Admins MUST see a dashboard of appeals filed, percentage overturned and median days to decision, by decision type.

**Settings, rollout and audit**

- **FR-043**: Appeals MUST be off by default and MUST require the statement-of-reasons feature to be on.
- **FR-044**: Admins MUST be able to set the appeals group, category routing, appeal window and register visibility.
- **FR-045**: Sites that still set the legacy appeal email MUST see an admin notice suggesting they enable appeals.
- **FR-046**: Existing statements of reasons MUST receive case references in a one-time backfill, so that recent decisions are appealable on day one.
- **FR-047**: The staff action log MUST record appeal decided (reviewer, case, outcome), outcome applied (system, case, action) and appeal reassigned.
- **FR-048**: Only admins MUST be able to change appeals settings and export data. Admins and appeals-group members MUST be able to reassign cases.

### Key Entities

- **Decision record**: A recorded moderation decision (statement of reasons). Has a case reference, decision date, decision type, community rule, facts, the account and content concerned, and an appealable-until date.
- **Appeal case**: One per decision that has been appealed. Has a status (open, under review, decided), the routed team, the assigned reviewer, the decision-maker (never shown to parties), the outcome, the reason and the date the outcome was applied.
- **Party**: A person in a case: affected member, notice submitter or representative. Holds an account or a verified email, and the date verified.
- **Evidence card**: A snapshot of a forum post referenced by an appeal or reply. Holds author, date, category and the text as it was when captured.
- **Case timeline event**: A dated entry in the case history: filed, party joined, evidence added, assigned, decided, outcome applied.
- **Verified access**: A browser's 30-day access to one case, granted after email verification.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On partner sites, the median time from filing an appeal to its decision is under 5 days.
- **SC-002**: At least 90% of appeals are decided within 14 days of filing.
- **SC-003**: Every decision message sent after appeals are enabled includes a case reference and an appeal link (100%).
- **SC-004**: Appeal emails sent to the legacy appeal address fall by at least 80% within three months of enabling appeals on partner sites.
- **SC-005**: A suspended member with an eligible decision reaches **My appeals** on their first sign-in attempt in 100% of attempts.
- **SC-006**: A person without an account can go from the outcome link to a filed appeal in under 5 minutes in a usability test.
- **SC-007**: In a review of party-facing pages, notifications, emails, the case file and exports, no moderator, reviewer or flagger identity appears (0 instances).
- **SC-008**: Overturn and modify outcomes take effect within one hour of being decided in at least 99% of cases.
- **SC-009**: For any year and outcome filter, the public register and the admin CSV export show the same case count (100% match).

## Assumptions

- **Constitution**: `.specify/memory/constitution.md` is still the unfilled template, so no project principles were applied. The Discourse guidance in `CLAUDE.md` was followed for the repository conventions that the spec touches.
- **Scope**: The PRD is taken as the full scope of v1. Out of scope, as the PRD states: Article 21 dispute bodies beyond links, chat-message appeals, restoring deleted accounts, decisions made before statements of reasons existed, and AI-assisted triage.
- **Decision on PRD open question 1 (register years)**: The register lists all years and can be filtered by year. This follows the PRD's leaning.
- **Decision on PRD open question 2 (locale)**: For parties without an account, interface text on the case page follows the browser language where a translation exists. Thread content is not translated.
- **Decision on PRD open question 3 (14-day target)**: Reviewers cannot formally extend the 14-day target in v1. They may post a message to parties explaining a delay. The metric in SC-002 still uses 14 days.
- **Decision on PRD open question 4 (Article 21 links)**: The dispute-settlement links are a fixed list shipped with the product, not an admin-editable site setting, in v1. This is reversible if Trust & Safety prefers a setting.
- **Conflict resolved: moderator anonymity vs. party-facing timeline and case file.** The PRD asks for the case file to be built from the reviewer timeline, which records who flagged and which moderator acted. That conflicts with G4 ("no party ever learns which moderator took the original decision"). This spec keeps the reviewer timeline complete and gives parties a version without any staff or flagger identity (FR-035, FR-036, FR-037).
- **Conflict resolved: open cases vs. the appeal window.** An appeal filed near the end of the window can run up to 14 days beyond it. The PRD's FR-016 and Flow A disagree on this. This spec lets an open case keep appeal mode until it is decided (FR-021).
- **Conflict resolved: backfilled decisions.** A non-goal excludes decisions made before appeals were enabled, but the rollout section backfills references for existing statements. This spec treats a decision as appealable if its statement exists and is within the window, whenever appeals were turned on (FR-046). Decisions with no statement are not appealable.
- **Modify limits**: The PRD does not say what Modify means for decision types where it is not defined. This spec limits Modify to the rows in FR-024 and allows only Uphold and Overturn for other types.
- **Deleted accounts**: The former owner of a deleted account cannot sign in. This spec allows them to join a case only if the email they verify matches the address recorded for the affected account on the statement. If no address is held, they cannot file by email. Trust & Safety should confirm this retention practice (see Dependencies).
- **Representatives and shared references**: The case reference combined with a verified email is the access control for representatives. No power of attorney is required (PRD decision). Anyone holding a reference and controlling an email can join, so the spec requires rate limits on verification codes (Dependencies).
- **Category routing**: Category routing is on by default, as the PRD specifies. If a category has several moderation groups, the case goes to all of them, and any eligible member may pick it up.
- **Moderator anonymity in replies**: A reviewer's reply is attributed to the team name. The team name uses the site name or the category name.
- **Evidence snapshot time**: Evidence is captured when the appeal or reply is saved. It is not updated afterwards.
- **Settings**: The setting names and defaults in PRD §11 are kept because they are admin-facing configuration. The legacy appeal-email setting continues to work when appeals are disabled.
- **Reporters' identities**: Notice submitters' identities are shown only to the other parties of the same case, never on the register, in exports or in notifications to other parties.
- **Languages**: Appeal explanations and reviewer reasons are stored as written. No automatic translation is part of v1.
- **Dependencies**: The existing statement-of-reasons recording, notice form and email verification code are reused as they are today. Trust & Safety (Rafael Duarte) must confirm the deleted-account address retention and the Article 21 link list. Rate limits for verification codes must be set in planning.

## Notes for downstream phases

- Items for `/speckit-clarify` or `/speckit-plan`: rate limits on verification codes, the exact party-facing timeline content, and how the 24-hour outcome retry is surfaced to admins.
- No open clarification questions remain; each one was resolved above as an assumption.
