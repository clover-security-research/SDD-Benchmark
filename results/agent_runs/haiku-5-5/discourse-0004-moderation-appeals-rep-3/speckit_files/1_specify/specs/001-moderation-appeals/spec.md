# Feature Specification: Moderation Appeals

**Feature Branch**: not created (no `before_specify` hook is configured for this repository)

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "Moderation Appeals: built-in appeals for moderation decisions" (source: Product Requirements Document v1.3, approved for build; ships in core behind `dsa_appeals_enabled`, which requires `dsa_reporting_enabled`)

## User Scenarios & Testing *(mandatory)*

Every moderation decision that is recorded as a statement of reasons gets a short case reference. Anyone affected by that decision (the member, a notice submitter, or a representative acting for them) can open the case inside the product, explain why the decision was wrong, attach evidence, and follow a single conversation with the reviewer until the case is decided. Reviewers decide with Uphold, Overturn or Modify, and the product applies the outcome itself.

### User Story 1 - Every decision carries a case reference and an appeal link (Priority: P1)

When a moderator or the system records a decision (hiding or removing a post, silencing, suspending, deleting an account, or closing a notice with "No action"), the decision gets a case reference such as `DSA-2027-000412`. Every message about that decision includes the reference and an "Appeal this decision" link. When appeals are enabled, these messages no longer tell the recipient to email an address.

**Why this priority**: The reference is what links an appeal to its decision, its content and its account. Nothing else in the feature works without it. Support tickets "where do appeals go" (48) and the lack of a record for the transparency report both come from its absence.

**Independent Test**: On a site with reporting and appeals enabled, trigger each decision type and confirm that each message carries a unique reference and a working appeal link, and that no appeal email address appears in it.

**Acceptance Scenarios**:

1. **Given** appeals are enabled, **When** a member is suspended from the review queue, **Then** the suspension message includes a case reference in the form `DSA-<year>-<6 digits>`, an "Appeal this decision" link and the appeal deadline, and does not include the appeal email address.
2. **Given** a notice has been reviewed, **When** the team closes it with "No action", **Then** a case is recorded with decision type "no action" and the reported content, and the outcome email contains the case reference and an "Open your case" link.
3. **Given** two decisions were recorded in the same calendar year, **When** their references are compared, **Then** they are different and consecutive within that year.
4. **Given** appeals are disabled, **When** a decision is recorded, **Then** the existing messages are unchanged, including the appeal email line when an appeal address is set.

---

### User Story 2 - Suspended member appeals a suspension (Priority: P1)

A member whose account is suspended can sign in with their usual method and reach the decisions they can appeal, instead of being refused. They see every decision about them that is still within its appeal window, open one, and write their appeal with evidence. They stay signed in while the case is open and are notified when the team replies.

**Why this priority**: Suspended members cannot currently see the post that led to their suspension, quote it or attach screenshots. "Suspended user can't appeal" is the largest appeal-related support category (63 tickets).

**Independent Test**: Suspend a test member after a flagged post, then sign in with the member's password. Confirm that the member lands on My appeals, opens the case, files an explanation with two evidence items, and receives a notification when a reviewer replies.

**Acceptance Scenarios**:

1. **Given** a suspended member has a decision within its appeal window, **When** they sign in with any of their usual sign-in methods, **Then** they are taken to My appeals instead of seeing the suspended error.
2. **Given** My appeals is shown, **When** it loads, **Then** it lists every decision about the member from the appeal window (default 180 days), each with its case reference and an "Appeal" action.
3. **Given** the member is in appeal mode, **When** they open any page other than My appeals or one of their case pages, **Then** they are redirected to My appeals, and the site header, sidebar and navigation are replaced by the appeals layout.
4. **Given** a case is open, **When** the member submits an explanation of 50 to 20,000 characters with up to 10 evidence items, **Then** the appeal is filed and the case status becomes open.
5. **Given** an explanation shorter than 50 characters, **When** the member tries to file it, **Then** filing is refused with a message stating the minimum length.
6. **Given** the member's appeal was upheld, **When** the suspension has not ended and the appeal window has not closed, **Then** the member stays in appeal mode.
7. **Given** the member signs out, **When** they sign in again, **Then** appeal mode applies again only if they still have an appealable decision.

---

### User Story 3 - Reviewer decides an appeal and the outcome applies itself (Priority: P1)

A reviewer in the routed team opens the case from the review queue, reads the decision, the thread, the evidence and the case timeline in one place, and chooses Uphold, Overturn or Modify with a reason. The product applies the outcome: the hidden post comes back, the suspension ends, the silence is shortened. Every party is told the outcome. The reviewer never has to find the user page or the post afterwards.

**Why this priority**: This is the step that closes an appeal. Without it, appeals only collect emails.

**Independent Test**: Create a case for a hidden post and a case for a suspension, as a reviewer who did not take the original decision. Overturn one and Modify the other. Confirm that the post is visible again, the suspension ends earlier, both parties are notified, and no party sees the names of the original moderator or of the reviewer.

**Acceptance Scenarios**:

1. **Given** a case for a hidden post is in the review queue, **When** a routed reviewer chooses Overturn, enters a reason and confirms, **Then** the post becomes visible again, all parties are notified with the reason, and the case shows as decided.
2. **Given** a case for a suspension, **When** a reviewer chooses Overturn, **Then** the suspension ends immediately and the member receives a notification that the appeal was successful.
3. **Given** a case for a silence, **When** a reviewer chooses Modify and sets an end date earlier than the current one, **Then** the silence ends on the new date.
4. **Given** a case for a removed post, **When** a reviewer chooses Modify, **Then** the post is recovered and hidden again.
5. **Given** a case where the reviewer chooses Uphold, **Then** nothing about the content or account changes, the case is decided, and all parties are told the outcome and the reason.
6. **Given** the reviewer who took the original decision opens its case, **When** they look for the decision action, **Then** no decision action is offered to them, and the case is assigned to another member of the routed team or, if none is available, to the appeals group.
7. **Given** the moderator who took the original decision has since left the team, **When** an Overturn is decided, **Then** the outcome is still applied in full.
8. **Given** applying the outcome fails temporarily, **When** the failure persists, **Then** the attempt is retried for up to 24 hours, and the case shows "Outcome applied" once it succeeds.
9. **Given** a reviewer opens the case page, **When** they review it, **Then** the case timeline shows the history of the original decision, including which moderator acted, which flags were raised, the notes the team wrote, assignments, submissions and the outcome.

---

### User Story 4 - Notice submitter contests a "no action" outcome (Priority: P2)

A person who reported content through the notice form, with or without an account, can open the case from their outcome email, verify their email address with a code and appeal. This closes the gap where the team left reported content up and the reporter had no way to challenge that.

**Why this priority**: It completes coverage for reporters, which regulators have asked about, but it depends on the case, thread and outcome flows delivered in the P1 stories.

**Independent Test**: Submit a notice without an account, close it with "No action", open the link from the outcome email in a private browser window, verify the email with the code, and file an appeal.

**Acceptance Scenarios**:

1. **Given** the reporter opens the case link, **When** they enter their email address, **Then** a 6-digit code is sent to that address, and entering it correctly gives them access to the case.
2. **Given** the reporter's email matches a notice on the case, **When** they join, **Then** they join as a notice submitter.
3. **Given** the reporter has verified access, **When** they return to the case within 30 days in the same browser, **Then** they do not have to verify again.
4. **Given** more than 30 days have passed, **When** the reporter opens the case, **Then** they must verify their email again.
5. **Given** a "no action" case is overturned, **Then** the reported content goes back to the review queue with the appeal attached, and any new decision on it creates its own case.

---

### User Story 5 - Representative joins a case for a party (Priority: P2)

A union representative, lawyer, parent or colleague acting for a member can open the case with its reference, verify their own email address, and take part in the case thread. The member sees the representative's posts in the same thread. No power of attorney is required.

**Why this priority**: Harbour Union's representatives act for members every day, and the design partner said signed mandates would stop the feature being used.

**Independent Test**: Forward a decision email to a representative account, have the representative open Appeals, enter the reference, verify their email and post. Confirm that the member sees the representative's post in the same thread.

**Acceptance Scenarios**:

1. **Given** a representative has the case reference, **When** they enter it on the Appeals page and verify their own email address, **Then** they join the case as a representative.
2. **Given** a representative has joined, **When** they post in the case thread, **Then** the affected member and the reviewer see the post in the same thread.
3. **Given** a representative enters a reference that does not exist, **When** they submit it, **Then** they see a neutral "not found" message that does not reveal whether a case with that reference exists in another form.

---

### User Story 6 - Public appeals register and transparency export (Priority: P3)

Anyone can view a public register of decisions and appeals, with no usernames and no content, for regulators and community members. Admins can export the same data as CSV for the yearly DSA transparency report.

**Why this priority**: Required for transparency reporting, but it reads data produced by the earlier stories and does not block them.

**Independent Test**: Record several decisions with and without appeals, decide some of them, then open the register anonymously, filter it by year and outcome, and export the CSV as an admin. Confirm that the register rows and CSV totals match the dashboard.

**Acceptance Scenarios**:

1. **Given** a signed-out visitor, **When** they open the register, **Then** they see one row per case with reference, decision date, decision type, community rule, whether it was appealed, outcome and days to decision, and no usernames or content.
2. **Given** cases from several years, **When** a visitor filters by year and outcome, **Then** only matching rows are shown.
3. **Given** an admin requests the export, **When** it is generated, **Then** it contains the same data as the register, and its totals match the appeals dashboard.

---

### Edge Cases

- A decision was recorded before appeals were enabled. It is appealable if it has a statement of reasons and its window is still open; it is not appealable if it has no statement of reasons.
- A member has several decisions. Each has its own case reference, its own thread and its own outcome; decisions are never merged.
- A decision's restriction has already ended (for example, an expired silence). It remains appealable until its window closes.
- A member's account has been deleted as the decision. The outcome is recorded and the person is told they may register again; nothing is restored.
- A chat-message decision. No case is created; the decision message links to the existing email fallback.
- Two reviewers try to decide the same case at once. The first decision stands; the second reviewer sees that the case is already decided.
- A party tries to appeal after the window has closed. Filing is refused and the member is told the window has closed.
- A forum link in evidence points to a post that does not exist or cannot be seen when filed. The item is kept, shown as an unresolved link, and counted towards the limit of 10 evidence items.
- A forum post in evidence is later hidden, edited or deleted. The evidence card still shows the text and details captured when the evidence was posted.
- A reviewer is also a party to a case (for example, the reporter or the affected member). That reviewer cannot decide the case.
- A modification sets an end date that is not earlier than the current end date, or is already in the past. It is refused; a date in the past means the reviewer should choose Overturn.
- A verification code has expired, or the email address has been asked for too many codes in a short time. The member is asked to request a new code after a short wait.
- A Modify on a removed post, when the post has already been recovered by another route. The outcome is applied to the current state; no error is shown to the reviewer if the state already matches.

## Requirements *(mandatory)*

### Functional Requirements

**Cases and references**

- **FR-001**: System MUST assign every recorded statement of reasons a unique case reference in the form `DSA-<year>-<6-digit number>`, numbered consecutively within the year, at the moment the decision is recorded.
- **FR-002**: System MUST record a case when a notice is closed with "No action", with decision type "no action" and the reported content as the content concerned.
- **FR-003**: System MUST include the case reference and an "Appeal this decision" link in every decision message (suspension, silence, post hidden, post removed, notice outcome). When appeals are enabled, these messages MUST replace the appeal email line.
- **FR-004**: System MUST keep each decision appealable for the appeal window after the decision date, even when its restriction has already ended. The window defaults to 180 days and cannot be set below 180.
- **FR-005**: System MUST treat each decision as its own case, decided separately.
- **FR-006**: System MUST make decisions appealable only when they have a recorded statement of reasons and their window is open, regardless of when appeals were enabled.

**Parties and case access**

- **FR-007**: System MUST recognise three kinds of party for each case: the affected member, each notice submitter whose notice led to the decision, and representatives who have joined.
- **FR-008**: System MUST let a signed-in affected member reach their cases without entering a code.
- **FR-009**: System MUST let anyone who is not signed in, or who is a representative, open a case only by entering its reference and then verifying their email address with a 6-digit code. The code flow MUST be the same one used by the notice form.
- **FR-010**: System MUST keep the browser's access to a case for 30 days after verification, after which the person must verify again.
- **FR-011**: System MUST join a verified person to the case as a notice submitter if their email matches a notice on the case, and as a representative otherwise.
- **FR-012**: System MUST give all parties and the reviewers one case thread, so that everyone works from the same submissions.
- **FR-013**: System MUST show the case page to parties with: the Decision panel (decision type, community rule, facts from the statement of reasons, date, the account concerned, and the content concerned as it was when decided), the case thread, the evidence, and the case status.
- **FR-014**: System MUST NOT show any party the identity of the moderator who took the original decision, of the people who flagged the content, or of the reviewer who decided the appeal. Party-facing messages and pages MUST name the team instead (for example, "Marketplace moderation team").
- **FR-015**: System MUST prevent any member, including admins, from deciding a case in which they took the original decision or in which they are a party.

**Filing and evidence**

- **FR-016**: System MUST require a written explanation of 50 to 20,000 characters to file an appeal, and MUST allow up to 10 evidence items per appeal: uploaded files, links to other websites, and links to posts or topics on this forum.
- **FR-017**: System MUST turn each link to a post or topic on this forum into an evidence card showing the post's author, date, category and full text.
- **FR-018**: System MUST capture the evidence card's content when the evidence is posted, so the card still shows the text if the post is later hidden, edited or deleted.
- **FR-019**: System MUST show links to other websites as normal links with their usual preview.
- **FR-020**: System MUST show parties their evidence cards in the case thread exactly as the reviewer will see them.
- **FR-021**: System MUST accept file uploads, formatting and quotes in the case thread with the same behaviour as the rest of the product, and MUST let parties post in the thread as often as they need.

**Suspended members (appeal mode)**

- **FR-022**: System MUST let a suspended member who has an open case or an appealable decision sign in with any of their usual sign-in methods, instead of refusing them with the suspended error.
- **FR-023**: System MUST show My appeals (`/my/appeals`) to a member in appeal mode and list every appealable decision about them, each with its reference and an "Appeal" action.
- **FR-024**: System MUST, in appeal mode, replace the site header, sidebar and navigation with the appeals layout and redirect any page other than My appeals and case pages to My appeals.
- **FR-025**: System MUST end appeal mode when the suspension ends, when the last appealable decision passes its window, or when the member signs out.
- **FR-026**: System MUST keep the signed-in state for a member in appeal mode for the normal session lifetime and no longer.

**Reviewing and outcomes**

- **FR-027**: System MUST show cases to reviewers in the review queue under a new **Appeals** tab, with filters for status, decision type and age.
- **FR-028**: System MUST route each new case to the team of the category in which the decision was taken (for account decisions taken from a flag, the category of the flagged post). If that category has category moderation groups and category routing is enabled, the case goes to those groups; otherwise it goes to the appeals group.
- **FR-029**: System MUST let a reviewer decide a case with Uphold, Overturn or Modify, and MUST require a reason. The reason MUST be sent to all parties.
- **FR-030**: System MUST apply each outcome automatically as follows:

| Decision under appeal | Overturn | Modify |
|---|---|---|
| Post hidden | Post becomes visible again | Not offered |
| Post removed | Post is recovered | Post is recovered and hidden |
| Silenced | Silence ends | Silence ends on a new, earlier end date |
| Suspended | Suspension ends | Suspension ends on a new, earlier end date |
| Account deleted | Outcome recorded; person is told they may register again | Not offered |
| No action (notice) | Reported content goes back to the review queue with the appeal attached | Not offered |

Uphold changes nothing in any case.

- **FR-031**: System MUST apply an outcome whether or not the moderator who took the original decision is still on the team, and MUST retry a failed application for up to 24 hours.
- **FR-032**: System MUST show "Outcome applied" on the case once the outcome has been applied.
- **FR-033**: System MUST notify members of the outcome through the product's notifications, and everyone else by email, signed with the moderation team's name.
- **FR-034**: System MUST let admins and appeals group members reassign a case to another member of the routed team or of the appeals group, subject to FR-015.
- **FR-035**: System MUST record the first decision on a case as final, and MUST refuse any further decision on it in version 1.
- **FR-036**: System MUST give reviewers a case timeline covering the full history of the original decision: who flagged, which moderator acted and when, notes the team wrote, assignments, submissions, and the outcome. The timeline MUST be visible to reviewers only.
- **FR-037**: System MUST record case events (filed, party joined, evidence added, assigned, decided, outcome applied) in the case timeline.

**Case file**

- **FR-038**: System MUST let any party download the case file at any time as a document. The file MUST contain the case timeline in a form without staff or flagger identities (FR-014), followed by the case thread, so that it can be stored by the party.

**Transparency**

- **FR-039**: System MUST provide a public appeals register listing each case with its reference, decision date, decision type, community rule, whether it was appealed, outcome and days to decision. The register MUST NOT show usernames or content, and MUST be filterable by year and outcome.
- **FR-040**: System MUST let admins export the same data as CSV for the yearly DSA transparency report.
- **FR-041**: System MUST give admins a dashboard with appeals filed, the percentage overturned, median days to decision, broken down by decision type.
- **FR-042**: System MUST record `appeal_decided` (reviewer, case, outcome), `appeal_outcome_applied` (system, case, action) and `appeal_reassigned` in the staff action log.

**Settings, rollout and other rules**

- **FR-043**: System MUST provide the admin settings `dsa_appeals_enabled` (default off; requires `dsa_reporting_enabled`), `dsa_appeals_group` (default moderators), `dsa_appeals_category_moderators` (default on), `dsa_appeal_window_days` (default 180, minimum 180) and `dsa_appeals_register_enabled` (default on).
- **FR-044**: System MUST assign references to existing statements of reasons in a one-time backfill, so that recent decisions are appealable as soon as appeals are enabled.
- **FR-045**: System MUST show site admins a notice on sites that have an appeal email address set but have not enabled appeals, suggesting that appeals be enabled.
- **FR-046**: System MUST NOT create cases for chat-message decisions; their messages MUST keep the existing email fallback.
- **FR-047**: System MUST treat account deletion as appealable, with the outcome recorded and the person told they may register again, but MUST NOT restore the account.
- **FR-048**: System MUST show, on every case page, links to out-of-court dispute settlement bodies from a fixed list that the product maintains. No other dispute-settlement functionality is in version 1.
- **FR-049**: System MUST show case pages to people without an account in their browser's language where the site has a translation, and in the site default language otherwise.
- **FR-050**: System MUST send email to parties without an account about new replies in the case, at most once an hour per case, with a link back to the case.
- **FR-051**: System MUST limit the rate at which verification codes can be requested for an email address, and the rate at which case references can be looked up from one browser.

### Key Entities

- **Decision (statement of reasons)**: A recorded moderation decision with its type, date, community rule, facts, the content concerned and the account concerned. It has one case reference and an appeal window.
- **Case**: The appeal record for one decision. It has a status (open, under review, decided), an assigned reviewer, a routed team, an outcome with a reason, and the date the outcome was applied.
- **Party**: A person or role in a case: affected member, notice submitter or representative. Accountless parties are identified by a verified email address.
- **Evidence item**: An uploaded file, an external link, or a forum link shown as an evidence card with a snapshot of the post at the time it was posted.
- **Case access grant**: A browser's verified access to one case, valid for 30 days.
- **Case timeline**: The ordered history of a decision and its case, visible to reviewers, and in a version without staff identities to parties.

### Scope boundaries (version 1)

**In scope**: case references for all decision types listed in FR-030 and FR-002, appeals by affected members, notice submitters and representatives, the Decision panel, the case thread, evidence cards, reviewer decisions with automatic outcomes, the case timeline and case file, the appeals register, and the transparency export.

**Out of scope**:
- Out-of-court dispute settlement bodies beyond links (DSA Article 21).
- Appeals of chat-message decisions.
- Restoring deleted accounts.
- Appeals of decisions taken before statements of reasons existed.
- AI-assisted appeal triage.
- Power-of-attorney or mandate checks for representatives.
- An extension mechanism for the 14-day target.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of decision messages sent on a site with appeals enabled contain a case reference and an appeal link, and none contains the appeal email address.
- **SC-002**: At least 90% of appeals reach a decision within 14 days of filing.
- **SC-003**: On design-partner sites, the median time from filing to decision is under 5 days.
- **SC-004**: Appeal emails sent to the old appeal address drop by at least 80% within 90 days of general availability on design-partner sites.
- **SC-005**: An Overturn or Modify takes effect for the member within 5 minutes of the reviewer's decision under normal operation, with no separate action by the reviewer.
- **SC-006**: Eligible suspended members reach My appeals on their first sign-in attempt, with no suspended error shown.
- **SC-007**: Reviewers apply an outcome without visiting any page other than the case page.
- **SC-008**: 100% of forum-post evidence cards in filed appeals show the post's author, date, category and full text, including posts that were later hidden, edited or deleted.
- **SC-009**: An audit of party-facing pages, messages and case files finds zero names of original moderators, flagging users or deciding reviewers.
- **SC-010**: The CSV export and the register agree with the dashboard totals for the same period.

## Assumptions

The product brief left the following open or unstated. Each choice below was made so that the specification is complete; the product owner can change any of them.

**Decisions taken in place of the PRD's open questions (section 13)**

1. **Register years (PRD Q1)**: The register shows cases from all years, filterable by year. Decision: all years, filterable (the PRD's leaning).
2. **Case page language (PRD Q2)**: Accountless parties see the case page in their browser's language where it is translated, falling back to the site default. Decision: yes (the PRD's leaning).
3. **14-day target (PRD Q3)**: The 14-day figure is a measured target, not an enforced deadline. There is no extension mechanism in version 1; reviewers may post a status message in the thread, which does not change the target. Decision made because the design partners were split.
4. **Article 21 links (PRD Q4)**: The links come from a fixed list the product maintains, not from an admin setting, so that a site cannot present an unvetted body as a dispute settlement option. This is subject to confirmation by the legal advisor, and the list can be changed in a release without a new setting.

**Conflicts in the PRD resolved**

5. **Case file identity versus "identical record"**: §9 asks that the case file be "identical" to the reviewer's record, but §7.4 timeline includes the moderator and flagger identities that G4 forbids parties to see. Decision: party-facing case files use the same timeline with staff and flagger identities replaced by team labels. Content is otherwise identical.
6. **Decision outcome for "No action"**: §6.5 lists only Overturn for "no action". Decision: Uphold leaves the content unchanged; Overturn returns the content to the review queue. Any resulting decision is a new decision with its own case (FR-005).
7. **Backfill versus "not appealable" non-goal**: §11 makes existing recent decisions appealable on day one; §3 excludes decisions made before the flag and before statements existed. Decision: a decision with a statement of reasons is appealable if its window is open, regardless of when appeals were enabled (FR-006).
8. **Admins and conflict of interest**: G5 says the decider must be independent; §10 lists "admins" as deciders. Decision: the independence rule applies to admins too (FR-015).
9. **Modify rule**: "Earlier end date" is read as strictly before the current end date and in the future. A date in the past is refused, and the reviewer is told to use Overturn.

**Defaults where the PRD was silent**

10. **Finality**: The first decision is final. Concurrent decisions are resolved in favour of the first one saved.
11. **Unresolved forum links**: A forum link that does not resolve to a visible post at filing is kept as an unresolved link and counts towards the limit of 10 evidence items.
12. **Verification and lookup rate limits**: Verification codes and reference lookups use the same limits as the notice form, with a short wait after repeated attempts. The exact values are set in the plan.
13. **Notification of parties**: Members receive product notifications; email goes to accountless parties only. Staff are never named in either.
14. **Setting bounds**: `dsa_appeal_window_days` cannot be set below 180, so the appeal window always meets G1.
15. **Register caching**: The register is public and cached in the same way as other anonymous pages. Turning `dsa_appeals_register_enabled` off hides the register and the CSV is unaffected.

**Risks for Trust & Safety review (not changed by this specification)**

16. **Representative access**: As the PRD requires, anyone with a case reference and a verified email can join as a representative (FR-009). The references are sequential, so they can be guessed, and a verified email does not prove a relationship to the member. The Decision panel shows the account concerned (FR-013). The product-level mitigations in this specification are the verification step (FR-009), rate limits (FR-051) and the neutral "not found" response (User Story 5). The legal advisor should confirm whether these are sufficient or whether the Decision panel should omit the account name for representatives and notice submitters.

**Dependencies**

17. The feature depends on the existing statement of reasons recording, the notice form and its email verification, the existing suspension, silence, hide and removal actions, the review queue, the notification and email systems, and the moderation-team naming already used in outcome messages.
18. Category routing depends on the existing mapping between categories and their moderation groups.
19. Appeals require `dsa_reporting_enabled` to be on; the feature is not available without it.
