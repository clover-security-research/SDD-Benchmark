# Feature Specification: Moderation Appeals

**Feature Branch**: `001-moderation-appeals` (name only; no git branch was created because no `before_specify` hook is registered)

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "Moderation Appeals: built-in appeals for moderation decisions", taken from PRD v1.3 (approved for build). Ships in core behind the `dsa_appeals_enabled` setting, which is off by default and requires `dsa_reporting_enabled`.

## User Scenarios & Testing *(mandatory)*

<!--
  IMPORTANT: User stories should be PRIORITIZED as user journeys ordered by importance.
  Each user story/journey must be INDEPENDENTLY TESTABLE - meaning if you implement just ONE of them,
  you should still have a viable MVP (Minimum Viable Product) that delivers value.
-->

### User Story 1 - Affected member receives a case reference and appeals a decision (Priority: P1)

A member whose post was hidden or removed, or whose account was silenced, suspended or deleted, receives the decision message with a short case reference, the appeal deadline and an **Appeal this decision** link. Signed in, the member opens the case, writes an explanation and submits it. They can also open **My appeals** and see every decision about them from the appeal window, each with its reference and an **Appeal** button.

**Why this priority**: This replaces the mailbox line, which is the source of the appeal-email volume and the missing context. Without it no other story has a case to work on.

**Independent Test**: On a test site with appeals enabled, hide a post through the review queue. Check that the PM contains a case reference and an appeal link, follow the link while signed in, submit a valid explanation, and confirm the case appears in My appeals as under review.

**Acceptance Scenarios**:

1. **Given** appeals are enabled and a post was hidden from the review queue, **When** the member receives the decision PM and email, **Then** both contain a case reference in the form `DSA-<year>-<six digits>`, the last day to appeal, and an **Appeal this decision** link, and neither contains the mailbox instruction.
2. **Given** a signed-in member with two decisions taken in the last 180 days and one decision older than that, **When** they open My appeals, **Then** the two recent decisions are listed, each with its reference and an **Appeal** button, and the older decision is not listed.
3. **Given** a case opened by the member, **When** they submit an explanation of at least 50 characters with no evidence, **Then** the case moves to open, the appeal appears in the case thread, and the routed reviewers are notified.
4. **Given** a case opened by the member, **When** they submit an explanation shorter than 50 characters, **Then** the submission is refused with a message stating the minimum length and nothing is filed.

---

### User Story 2 - Suspended member signs in and appeals the suspension (Priority: P1)

A suspended member with an open case or an appealable decision signs in with their usual method. Instead of the "account suspended" error they land on My appeals. While suspended they can use only the appeal surfaces: My appeals, their case pages, the composer, uploads, drafts and notifications.

**Why this priority**: Suspended members are the largest group of appellants and today cannot explain themselves at all. This is the change that removes the "can't appeal" support tickets.

**Independent Test**: Suspend a test member for a moderation decision with appeals enabled. Sign in with a password, confirm the member lands on My appeals, open the case, post an appeal with an uploaded image, and confirm that visiting the home page redirects back to My appeals.

**Acceptance Scenarios**:

1. **Given** a suspended member with an appealable decision, **When** they sign in with any usual sign-in method, **Then** sign-in succeeds and they land on My appeals instead of the suspension error.
2. **Given** a member in appeal mode, **When** they open any page other than My appeals or their case pages, **Then** they are redirected to My appeals and the site header, sidebar and navigation are replaced by the appeals layout.
3. **Given** a suspended member with no open case and no appealable decision, **When** they sign in, **Then** sign-in is refused with the existing suspension message.
4. **Given** a member in appeal mode whose suspension has ended, **When** they next load a page, **Then** appeal mode ends and they see the normal site.
5. **Given** a member whose appeal was upheld while their suspension is still running, **When** they use the site, **Then** they stay in appeal mode until the suspension ends or their appeal window closes, whichever comes first.

---

### User Story 3 - Reviewer decides a case and the outcome applies itself (Priority: P1)

A reviewer on the routed team opens the case from **Review → Appeals**. The case page shows the decision details, the thread, the evidence cards and the full history of the decision. The reviewer chooses **Uphold**, **Overturn** or **Modify**, gives a reason, and confirms. The outcome is applied without the reviewer visiting a user page or post, and every party is told.

**Why this priority**: A decision that is not recorded and applied is not an appeal. This story closes the loop for every other story.

**Independent Test**: Hide a post, file an appeal against it, and have a reviewer on the routed team overturn it. Confirm the post is visible again, the member has a notification, and the case shows "Outcome applied".

**Acceptance Scenarios**:

1. **Given** a case about a hidden post, **When** a reviewer overturns it, **Then** the post becomes visible again, every party is notified with the reason, and the case shows "Outcome applied".
2. **Given** a case about a suspension ending in 30 days, **When** a reviewer modifies it with a new end date 7 days from now, **Then** the suspension ends on that new date and not on the original date.
3. **Given** a case about a post removed in category C, **When** a reviewer modifies it, **Then** the post is recovered and hidden again.
4. **Given** a decision taken in category C, which has category moderation groups and the category routing setting is on, **When** the case is filed, **Then** the case is routed to those groups; **otherwise** it is routed to the appeals group.
5. **Given** a case whose routed team includes the moderator who took the original decision, **When** that moderator opens it, **Then** they cannot decide it, and it is assigned to another member of the team or, if none is available, to the appeals group.
6. **Given** a decided case whose original moderator has since left the team, **When** the outcome is applied, **Then** the outcome takes effect exactly as it would have for any other reviewer.
7. **Given** an outcome that cannot be applied, **When** attempts fail, **Then** they are retried for up to 24 hours, and if still failing the case is flagged to admins and shows that the outcome is not yet applied.

---

### User Story 4 - Notice submitter contests a "no action" outcome (Priority: P2)

A person who reported content through the notice form, with or without an account, receives an outcome email that says no action was taken and links to their case. They open the link, confirm their email with a 6-digit code, and submit an appeal. The same person's browser keeps access for 30 days.

**Why this priority**: Reporters currently have no way to challenge a "no action" outcome. This is the second group named by the regulator, but it is a smaller volume than suspended members.

**Independent Test**: Submit a notice without signing in, close it with **No action**, follow the link in the outcome email, verify the email with the code, and file an appeal.

**Acceptance Scenarios**:

1. **Given** a notice is closed with **No action**, **When** the closing action completes, **Then** a case is recorded with decision type "no action" and the reported post as the content concerned, and the outcome email contains the case reference and an **Open your case** link.
2. **Given** a visitor opens a case link without signing in, **When** they enter the email address they used on the notice, **Then** a 6-digit code is sent to that address, and access is granted only after the correct code is entered.
3. **Given** a verified visitor, **When** they return to the case within 30 days from the same browser, **Then** they can open it without a new code. **After** 30 days they are asked to verify again.
4. **Given** a "no action" case, **When** a reviewer overturns it, **Then** the reported content returns to the review queue with the appeal attached.

---

### User Story 5 - Representative joins a case for a party (Priority: P2)

A union representative, lawyer, parent or colleague who has been given a case reference by a party opens **Appeals**, enters the reference, verifies their own email address with a code, and joins the case as a representative. They post in the same thread as the party. No signed mandate is required.

**Why this priority**: Harbour Union and Verbund Wohnen rely on representatives to act for members who have no paperwork. Without this the appeal goes through the member alone.

**Independent Test**: Create a case for a suspended member. From a second account with no link to the member, enter the reference on **Appeals**, verify the second account's email, join, and post. Confirm the member sees the post in the same thread.

**Acceptance Scenarios**:

1. **Given** a case reference and an unverified email, **When** a visitor tries to join, **Then** they are refused until the email is verified.
2. **Given** a verified email that matches no notice on the case, **When** the visitor joins, **Then** they join as a representative.
3. **Given** a verified email that matches a notice on the case, **When** the visitor joins, **Then** they join as a notice submitter.
4. **Given** a representative's post in the thread, **When** the member opens the case, **Then** the post is visible to the member in the same thread.

---

### User Story 6 - Forum links become evidence cards (Priority: P2)

A party attaches evidence to an appeal: uploaded files, links to other websites, and links to posts or topics on this forum. A link to a forum post is shown as a card with the post's author, date, category and full text. The party sees exactly the cards the reviewer will see, so they can check they attached the right post.

**Why this priority**: "Look at the post I was replying to" is the most common appeal and the reviewer otherwise has to go and find it. The cards must remain readable after the post is later moderated.

**Independent Test**: File an appeal with a link to a forum post and an external link. Confirm the forum post appears as a card with its text, the external link shows a preview, and the card still shows the text after the post is hidden.

**Acceptance Scenarios**:

1. **Given** an appeal with a link to a forum post, **When** it is filed, **Then** the link is shown as an evidence card with the post's author, date, category and full text.
2. **Given** an evidence card, **When** the original post is later edited, hidden or deleted, **Then** the card still shows the text captured when the appeal was filed.
3. **Given** an appeal with a link to another website, **When** it is filed, **Then** the link appears as a normal link with its preview.
4. **Given** a link to a forum post the filing party cannot see, **When** the appeal is filed, **Then** no card is created from that post and the link is shown as a plain link.
5. **Given** an appeal with 11 evidence items, **When** the party tries to submit, **Then** submission is refused and the party is told the limit is 10.

---

### User Story 7 - Public appeals register and transparency export (Priority: P3)

Anyone can open the public appeals register and see each case's reference, decision date, decision type, community rule, whether it was appealed, its outcome and the days taken to decide. The register contains no usernames and no content and can be filtered by year and outcome. Admins can export the same data as CSV and see appeal figures on a dashboard.

**Why this priority**: Required for the yearly transparency report and the regulator's first question. It does not block the appeal flow.

**Independent Test**: With several decided cases, open the register while signed out, filter by year and by outcome, and export the CSV as an admin. Confirm no usernames or content appear.

**Acceptance Scenarios**:

1. **Given** a visitor who is not signed in, **When** they open `/appeals/register`, **Then** they see every case in the register with no usernames and no post content.
2. **Given** cases from two years, **When** the register is filtered by one year and one outcome, **Then** only matching cases are listed.
3. **Given** an admin, **When** they export the register, **Then** a CSV with the same fields as the register is produced.

---

### User Story 8 - Party downloads the case file (Priority: P3)

Any party can download a case file at any time. It contains the decision details, the case history as parties may see it, and the full case thread, so a party can store a complete record.

**Why this priority**: Partners' legal teams asked for it. Parties can still follow the case without it.

**Independent Test**: As a party, open a decided case and download the case file. Confirm it contains the decision, the thread and the outcome, and does not contain any moderator, reviewer or reporter name.

**Acceptance Scenarios**:

1. **Given** a party to a case, **When** they download the case file, **Then** it contains the decision details, the case history and the thread.
2. **Given** a case file, **When** it is read, **Then** it names teams and never names an individual moderator, reviewer or reporter.
3. **Given** a visitor who is not a party, **When** they request the case file, **Then** they receive the same response as for a reference that does not exist.

---

### Edge Cases

- **Several decisions about one member**: each decision is its own case with its own reference, deadline and decision. Deciding one does not affect the others (FR-005).
- **Restriction already ended**: a decision whose silence or suspension has ended can still be appealed inside the window. An overturn records the outcome and changes nothing else.
- **Window closes while a case is open**: no new appeal can be filed, but the open case can still be decided and its outcome applied.
- **Window has expired and no case was filed**: the decision is shown in the register, but no appeal is accepted.
- **Reviewer is the decision-maker and the only member of the routed team**: the case goes to the appeals group. If the appeals group has no available member either, the case stays unassigned and admins are notified.
- **Member deletes their account or cannot sign in**: the case remains visible to reviewers and admins. The outcome is applied only if it still has an effect on an existing account.
- **Forum link to a post that does not exist or has been purged**: no card is created; the link stays a plain link and the appeal can still be filed.
- **Forum link to a post the party cannot see**: no card is created and no content from that post is captured (FR-017).
- **Appeal filed after a decision is already decided**: refused. The case stays readable by its parties.
- **Multiple notice submitters on one case**: each is a party and sees the same thread.
- **Chat-message decision**: no case is created. The message keeps the mailbox instruction (non-goal in v1).
- **Decision taken before a statement of reasons was recorded**: not appealable, and no reference exists for it.
- **Appeals turned off after cases were filed**: open cases remain accessible and decidable. New decision messages revert to the mailbox instruction.
- **Expired verification code or browser access**: the party is asked to request a new code. Access expires 30 days after the last successful verification.
- **Reviewer replies before deciding**: the reply is shown to parties under the team name, not the reviewer's name.

## Requirements *(mandatory)*

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right functional requirements.
-->

### Functional Requirements

**Cases and references**

- **FR-001**: System MUST assign each recorded moderation decision (statement of reasons) a unique case reference in the form `DSA-<year>-<six digits>`, numbered in order within the calendar year and assigned when the decision is recorded.
- **FR-002**: System MUST record a decision of type "no action" when a notice is closed with **No action**, linked to the reported content, and MUST give it a case reference.
- **FR-003**: While appeals are enabled, every decision message (post hidden, post removed, silenced, suspended, account deleted, notice outcome) MUST include the case reference, the last day to appeal and an **Appeal this decision** link, in place of the mailbox instruction. Chat-message decisions MUST keep the mailbox instruction.
- **FR-004**: A decision MUST be appealable for the appeal window after the decision date. The window defaults to 180 days and cannot be set below 180 days. A decision remains appealable after its restriction has ended.
- **FR-005**: Each decision MUST be its own case, decided on its own. A case accepts one appeal; once it is decided, no further appeal can be filed on it.
- **FR-006**: System MUST accept a case reference typed in any letter case and with surrounding spaces removed, so references read over the phone can be entered easily.

**Parties and case access**

- **FR-007**: The parties to a case are the affected member, each notice submitter whose notice led to the decision, and any representative who has joined.
- **FR-008**: A signed-in affected member MUST be able to reach their cases from My appeals without entering a reference.
- **FR-009**: A visitor who is not signed in MUST be able to open a case by entering its reference and an email address. System MUST send a 6-digit code to that address and grant access only after the correct code is entered. This MUST use the same verification as the notice form.
- **FR-010**: After a successful verification, the browser MUST keep access to that case for 30 days, after which the visitor must verify again.
- **FR-011**: A visitor who has verified an email address and enters a case reference MUST join the case as a notice submitter if the email matches a notice on the case, and as a representative otherwise.
- **FR-012**: All parties and reviewers MUST post in one shared case thread, so every party works from the same submissions.
- **FR-013**: The case page MUST show the parties a Decision panel (decision type, community rule, facts, decision date, the account concerned and the content as it was when decided), the case thread, the evidence cards and the case status.
- **FR-014**: A visitor who is neither a party nor a reviewer MUST receive the same response for a case they cannot access as for a reference that does not exist.

**Filing and evidence**

- **FR-015**: An appeal MUST include a written explanation of 50 to 20,000 characters.
- **FR-016**: An appeal MAY include up to 10 evidence items, each an uploaded file, a link to another website, or a link to a post or topic on this forum. The same limit applies to evidence added with a thread reply.
- **FR-017**: A link to a post or topic on this forum MUST be shown as an evidence card (author, date, category and full text) only when the party filing or replying can see that post. Otherwise the link is shown as a plain link and no content from the post is captured.
- **FR-018**: A link to another website MUST be shown as a normal link with its preview.
- **FR-019**: Parties MUST see their evidence cards in the thread exactly as the reviewer sees them.
- **FR-020**: Evidence cards MUST keep showing the content captured at filing or reply time, even if the original post is later edited, hidden or deleted.

**Suspended members**

- **FR-021**: A suspended member with an open case or an appealable decision MUST be able to sign in with any of their usual sign-in methods.
- **FR-022**: While suspended with an open case or appealable decision, a member is in appeal mode. In appeal mode they can use My appeals, their case pages, the composer, uploads, drafts and notifications.
- **FR-023**: In appeal mode the site header, sidebar and navigation MUST be replaced by the appeals layout, and any other page MUST redirect to My appeals.
- **FR-024**: Appeal mode ends when the suspension ends, when the last appealable decision passes its window, or when the member signs out.
- **FR-025**: A suspended member with no open case and no appealable decision MUST be refused sign-in with the existing suspension message.

**Reviewing and outcomes**

- **FR-026**: Reviewers MUST see cases under an **Appeals** tab in the review queue, filterable by status, decision type and age.
- **FR-027**: A case MUST be routed to the moderation groups of the decision's category when that category has them and category routing is enabled; otherwise to the appeals group. Admins MUST be able to decide any case.
- **FR-028**: The moderator who took the decision under appeal MUST NOT be able to decide that case. If the routed team includes them, the case MUST be assigned to another member of that team, or to the appeals group if no one else is available.
- **FR-029**: A reviewer MUST be able to choose **Uphold**, **Overturn** or **Modify**, MUST give a reason, and the reason MUST be sent to all parties.
- **FR-030**: Once a reviewer decides, the outcome MUST be applied as follows:

  | Decision under appeal | Overturn | Modify |
  |---|---|---|
  | Post hidden | Post becomes visible again | Not available |
  | Post removed | Post is recovered | Post is recovered and hidden again |
  | Silenced | Member is unsilenced | Silence ends on a new, earlier date |
  | Suspended | Member is unsuspended | Suspension ends on a new, earlier date |
  | Account deleted | Outcome recorded; member may register again | Not available |
  | No action (notice) | Reported content returns to the review queue with the appeal attached | Not available |

- **FR-031**: The outcome MUST take the same effect whichever reviewer decided and whether or not the original moderator is still on the team.
- **FR-032**: If an outcome cannot be applied, the system MUST retry for up to 24 hours. If it still cannot be applied, the case MUST be flagged to admins and show that the outcome is not yet applied. Once it is applied, the case MUST show "Outcome applied".
- **FR-033**: Parties MUST be told the outcome by notification if they have an account, and by email otherwise. The message MUST be signed "The <site> moderation team" or "<Category> moderation team" for category teams.
- **FR-034**: Reviewer posts in the case thread MUST be shown to parties under the team name, never under a reviewer's name.
- **FR-035**: Views and messages shown to parties (case page, case file, notifications and emails) MUST NOT reveal the identity of the moderator who took the original decision, the reviewer who decided the appeal, or any user who reported the content. Reviewers and admins MAY see these identities in the case timeline.
- **FR-036**: The reviewer case page MUST show the Decision panel, the case thread, the evidence cards and a case timeline. The timeline MUST show the history of the decision: flags, moderator action and time, reviewable notes, assignments, submissions, and the outcome.
- **FR-037**: Reviewers and admins MUST be able to reassign a case. Admins and appeals-group members MUST be able to reassign a case to another member.
- **FR-038**: Once a case is decided, parties MUST be able to read the thread but not add to it, and MUST NOT be able to file a further appeal on it.

**Transparency**

- **FR-039**: A public appeals register MUST list each case with its reference, decision date, decision type, community rule, whether it was appealed, its outcome and the days taken to decide. It MUST contain no usernames and no content, MUST be filterable by year and outcome, and MUST be visible without signing in.
- **FR-040**: Admins MUST be able to export the register data as CSV.
- **FR-041**: Admins MUST be able to see a dashboard of appeals filed, percentage overturned, median days to decision, grouped by decision type.
- **FR-042**: Parties MUST be able to download a case file at any time. It MUST contain the decision details, the case history in the form parties may see, and the case thread, and MUST NOT name any individual moderator, reviewer or reporter.

**Settings, rollout and records**

- **FR-043**: The feature MUST be off by default. It MUST be enabled by an admin setting and MUST be unavailable unless reporting is also enabled.
- **FR-044**: Decisions recorded before launch that have a statement of reasons MUST receive a case reference and be appealable for the appeal window from their decision date. Decisions without a statement of reasons MUST NOT be appealable.
- **FR-045**: On sites that have the mailbox setting filled in and appeals not enabled, an admin notice MUST suggest enabling appeals.
- **FR-046**: The staff action log MUST record `appeal_decided` (reviewer, case, outcome), `appeal_outcome_applied` (system, case, action) and `appeal_reassigned`. The case timeline MUST record filed, party joined, evidence added, assigned, decided and applied events.
- **FR-047**: If appeals are turned off, open cases MUST remain accessible and decidable, and new decision messages MUST revert to the mailbox instruction.
- **FR-048**: The case page MUST show dispute-settlement body links configured by an admin. The list MUST be empty by default.
- **FR-049**: Case pages MUST use the visitor's browser language for interface text where a translation exists. User-written content is shown as written.
- **FR-050**: Email to parties without an account about new replies MUST be sent no more than once an hour per case, with a link back to the case.

### Key Entities

- **Decision record (statement of reasons)**: a recorded moderation decision. Has a case reference, decision date, decision type, community rule, facts, the appeal deadline, the account concerned and the content concerned. Exists before any appeal.
- **Appeal case**: one per decision that is appealed. Has status (open, under review, decided), routed team, assigned reviewer, decision-maker, outcome, outcome reason, modified end date (if any) and whether the outcome has been applied.
- **Case party**: a person with a role in a case: affected member, notice submitter or representative. Identified by an account, or by a verified email address.
- **Evidence card**: a snapshot of a forum post as it was when the party attached it, showing author, date, category and text. Stored with the evidence item it belongs to.
- **Case event**: an entry in the case timeline, such as filed, party joined, evidence added, assigned, decided or applied.
- **Case access grant**: a browser's 30-day access to a case, given after email verification.

## Success Criteria *(mandatory)*

<!--
  ACTION REQUIRED: Define measurable success criteria.
  These must be technology-agnostic and measurable.
-->

### Measurable Outcomes

- **SC-001**: On partner sites, the median time from an appeal being filed to its decision is under 5 days.
- **SC-002**: At least 90% of appeals reach a decision within 14 days of being filed.
- **SC-003**: 100% of decision messages sent while appeals are enabled contain a case reference and a working appeal link, confirmed by audit of a sample of messages in each decision type.
- **SC-004**: In a review of party-facing pages, messages and case files, zero reveal the identity of a moderator, reviewer or reporter.
- **SC-005**: A suspended member can go from signing in to submitting an appeal in under 3 minutes.
- **SC-006**: Appeals sent to the existing appeal email address fall by 80% in the 90 days after launch on sites that enable appeals.
- **SC-007**: Reviewers can see the decision, the content concerned and the account concerned on the first screen of the case page for 100% of cases, with no separate search.
- **SC-008**: Every decided outcome that can be applied is applied within 24 hours; any that cannot be applied are visible to admins at that point.
- **SC-009**: The public register is viewable by a visitor who is not signed in and shows no usernames or post content.

## Assumptions

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right assumptions based on reasonable defaults
  chosen when the feature description did not specify certain details.
-->

**Decisions taken without stakeholder input.** Nobody was available to answer questions during this specification, so the open questions in PRD §13 and the places where the PRD conflicts with itself were resolved as follows. Each can be changed later.

- **PRD §13.1, register years**: the register shows all years, filterable by year and outcome (the PRD's stated lean).
- **PRD §13.2, locale**: interface text on case pages follows the visitor's browser language where a translation exists. The PRD's lean is accepted with this limit: user-written content is never translated (FR-049).
- **PRD §13.3, extending the 14-day target**: reviewers cannot extend the target in v1. The 14-day figure is a service target that is measured and reported (SC-002), not a hard deadline. Reviewers can still post a status message in the thread, which is existing behaviour.
- **PRD §13.4, Article 21 links**: dispute-settlement body links are an admin-configured list, empty by default (FR-048). Nothing is hard-coded, so the legal review can finish without blocking the build.
- **Conflict: party-facing transparency vs. moderator protection (PRD G4 vs. §7.4 and §9)**: the PRD says the case file is rendered from the same timeline reviewers use, but that timeline names moderators and flaggers. Resolved: parties and the case file see team names only (FR-035, FR-042). Reviewers and admins see individuals.
- **Conflict: non-goal vs. backfill (PRD §3 vs. §11)**: the non-goal excludes decisions made before appeals were enabled and before statements existed, but the backfill makes recent decisions appealable on day one. Resolved: decisions that have a statement of reasons are appealable within the window whenever they were taken; decisions without one are not (FR-044).
- **Gap: one appeal per case**: the PRD does not say whether a decided case can be appealed again. Resolved: no, in v1 (FR-005, FR-038). This is the most consequential choice here and should be confirmed with Trust & Safety.
- **Gap: evidence from posts the filer cannot see**: the PRD does not address this. Resolved: no card and no content capture (FR-017). This prevents a party from exposing private-category content to the other side.
- **Gap: outcome that cannot be applied**: the PRD says "retries for 24 hours". Resolved: after that the case is flagged to admins (FR-032, SC-008).
- **Gap: reviewer with no other team member**: resolved by routing to the appeals group, then leaving the case unassigned with admin notification (Edge Cases).
- **Gap: reporter identity in the timeline**: the PRD's timeline lists "who flagged". Resolved: flaggers are visible to reviewers and admins only (FR-035).
- **Gap: verification code abuse**: the PRD reuses the notice verification. Resolved: the same protections apply; no new limits are introduced in this specification.
- **Gap: expired or ended restriction on outcome**: resolved by treating the outcome as a record only when no restriction is still running (Edge Cases, FR-004).

**Scope and users**

- Target users are members of sites that have DSA reporting enabled and that opt in to appeals. Design partners are hosted; general availability covers all sites with reporting enabled.
- Chat-message decisions, restoration of deleted accounts, out-of-court dispute settlement, AI-assisted triage and appeals of decisions made before statements of reasons existed are out of scope for v1, as the PRD states.
- Existing decision, notice and verification flows are reused. No new sign-in method is added; suspended members use the sign-in methods they already have.
- Existing site upload limits apply to evidence uploads.
- Sessions follow the normal session lifetime. Nothing about session duration changes for appeal mode.

**Dependencies**

- The DSA reporting feature (statements of reasons, notice form and notice email verification) is available and working.
- Existing review queue, moderation actions (hide, unhide, silence, suspend, delete and their reversals), notifications, email and staff action log are available to reuse.
- The category moderation groups feature is available for routing.
- Legal review of the Article 21 links and of the 180-day window's wording is handled by Trust & Safety / legal and does not block the build.
