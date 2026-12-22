# Feature Specification: Moderation Appeals

**Feature Branch**: `001-moderation-appeals`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Moderation Appeals: built-in appeals for moderation decisions' (v1.3, approved for build): every member affected by a recorded moderation decision, and every person who reported content through the notice form, can appeal the decision inside Discourse via a case with a short reference, a shared case thread, evidence, reviewer decisions (Uphold / Overturn / Modify) that apply themselves, sign-in for suspended members in an appeals-only mode, routing to category moderation teams, moderator anonymity, a public appeals register and a transparency export. Ships in core behind `dsa_appeals_enabled` (off by default, requires `dsa_reporting_enabled`)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Affected member appeals a decision about their post or account (Priority: P1)

A signed-in member whose post was hidden or removed, or whose account was silenced, receives a decision message that names the case reference, says until when the decision can be appealed and links to the case. They open **My appeals**, which lists every decision about them still within its appeal window, open the case and see the **Decision** panel: what was decided, the community rule it relied on, the facts from the statement of reasons, the date, and the content concerned as it was when the decision was taken. They write their appeal in the normal composer (formatting, quotes, uploads), add evidence, and follow the conversation with the moderation team in the case thread until the case is decided.

**Why this priority**: This is the core complaint-handling loop required by DSA Article 20 and replaces the current "email this address" fallback. Without it, nothing else in the feature has a purpose.

**Independent Test**: Hide a member's post from the review queue with appeals enabled, sign in as that member, open the case from the decision message, file an appeal with text and one forum link, and confirm the case appears as open with the appeal and an evidence card in the thread.

**Acceptance Scenarios**:

1. **Given** appeals are enabled and a member's post was hidden from the review queue, **When** the decision message is sent, **Then** it contains the case reference, the last date the decision can be appealed and an "Appeal this decision" link, and no longer contains the "email this address to appeal" line.
2. **Given** a member has three decisions about them in the last 180 days, **When** they open My appeals, **Then** they see three separate cases, each with its reference, decision type, decision date, status and an Appeal action while it is still appealable.
3. **Given** a member opens one of their cases, **When** the case page loads, **Then** the Decision panel shows decision type, community rule (or "not yet classified"), facts, date, the account concerned and the content concerned as it was at decision time, and never shows who took the decision.
4. **Given** a member writes an appeal shorter than 50 characters or longer than 20,000 characters, **When** they submit it, **Then** it is rejected with a message explaining the length limit.
5. **Given** a member submits an appeal with 11 evidence items, **When** they submit it, **Then** it is rejected with a message explaining the 10-item limit.
6. **Given** a silenced member, **When** they post in the thread of their own case, **Then** the post is accepted even though they cannot post anywhere else on the site.
7. **Given** a decision whose restriction has already expired but which is within its appeal window, **When** the member opens My appeals, **Then** the decision is still listed and appealable.
8. **Given** a decision past its appeal window and with no open case, **When** the member tries to file an appeal, **Then** filing is refused and the case is shown as no longer appealable.

---

### User Story 2 - Reviewer decides an appeal and the outcome applies itself (Priority: P1)

A reviewer (member of the appeals group or of the category moderation team the case was routed to) sees open cases in the review queue under an **Appeals** tab, filters them by status, decision type and age, and opens one. The reviewer case page shows the Decision panel, the case thread, the evidence cards and the full case timeline (flags, the action taken and by whom, internal notes, assignments, submissions, outcome). The reviewer can reply in the thread (shown to parties as the moderation team), then chooses **Uphold**, **Overturn** or **Modify**, gives a mandatory reason, and confirms. The system applies the outcome without further work by the reviewer and notifies every party.

**Why this priority**: Without decisions and automatic outcomes, appeals pile up with no resolution and reviewers return to manually locating users and posts (G3).

**Independent Test**: With an open case against a suspension, sign in as an eligible reviewer, choose Overturn with a reason, and confirm the member is unsuspended, the case shows "Outcome applied", parties are notified, and the staff action log records the decision.

**Acceptance Scenarios**:

1. **Given** an open case about a suspension, **When** an eligible reviewer overturns it, **Then** the member is unsuspended, the case status becomes decided with outcome "overturned", the case shows "Outcome applied" once applied, and every party is notified with the reason signed by the moderation team.
2. **Given** an open case about a silence ending in 20 days, **When** the reviewer modifies it with a new end date 5 days from now, **Then** the silence now ends in 5 days; **When** the reviewer instead enters a date later than the current end date or in the past, **Then** the decision is refused with an explanation.
3. **Given** an open case about a removed post, **When** the reviewer overturns it, **Then** the post is recovered; **When** the reviewer modifies it, **Then** the post is recovered and hidden.
4. **Given** an open case about a hidden post, **When** the reviewer overturns it, **Then** the post is unhidden; Modify is not offered.
5. **Given** an open case about an account deletion, **When** the reviewer overturns it, **Then** the outcome is recorded, nothing is restored, and the person is told they may register again; Modify is not offered.
6. **Given** an open "no action" case filed by a notice submitter, **When** the reviewer overturns it, **Then** the reported content is sent back to the review queue with the appeal attached; Modify is not offered.
7. **Given** any case, **When** the reviewer tries to decide without giving a reason, **Then** the decision is refused.
8. **Given** the reviewer upholds a decision, **When** the case is decided, **Then** no restriction changes, parties are notified with the reason, and the case thread becomes read-only for parties.
9. **Given** the outcome cannot be applied immediately (e.g. a temporary failure), **When** the system retries, **Then** it keeps retrying for up to 24 hours, the case shows the outcome as pending until it succeeds, and reviewers are alerted if it still has not applied after 24 hours.

---

### User Story 3 - Suspended member signs in to appeal (Priority: P1)

A suspended member who has an open case or a decision still within its appeal window signs in with any of their usual sign-in methods. Instead of the "your account is suspended" error, they land on My appeals in **appeal mode**: the site header, sidebar and navigation are replaced by an appeals layout, and they can only use My appeals, their own case pages and what those pages need (composer, uploads, drafts, notifications). They stay signed in while their case is open and receive normal notifications when the team replies.

**Why this priority**: Suspended members are the group least able to appeal today (63 support tickets) and suspension is the most severe reversible decision. Flow A of the PRD depends on it.

**Independent Test**: Suspend a member from a flag with appeals enabled, sign in as that member with a password, confirm they land on My appeals, can file and reply in their case, and that every other page and every other action (posting elsewhere, sending messages, chat, profile edits) is refused by the server.

**Acceptance Scenarios**:

1. **Given** a suspended member with a decision within its appeal window, **When** they sign in with password, social login, passkey or email code, **Then** sign-in succeeds and they land on My appeals in appeal mode.
2. **Given** a suspended member with no open case and no decision within its appeal window, **When** they sign in, **Then** they receive the existing "your account is suspended" error.
3. **Given** a member in appeal mode, **When** they navigate to any page other than My appeals or their own case pages, **Then** they are redirected to My appeals.
4. **Given** a member in appeal mode, **When** they attempt any action outside their own cases directly against the server (create a topic, reply elsewhere, send a personal message, use chat, edit their profile, like, flag, create API keys), **Then** the server refuses it, regardless of what the browser shows.
5. **Given** a member in appeal mode whose appeal is overturned, **When** the outcome is applied, **Then** the suspension ends, they receive a "Your appeal was successful" notification and the site returns to its normal layout for them.
6. **Given** a member in appeal mode whose appeal is upheld, **When** the suspension later ends or the last appealable decision passes its window, **Then** appeal mode ends (normal access if the suspension ended; signed out with the suspended error otherwise).
7. **Given** a member in appeal mode, **When** they sign out, **Then** appeal mode ends.

---

### User Story 4 - Notice submitter contests a "no action" outcome (Priority: P2)

A person who reported content through the notice form, with or without an account, learns the team decided to take no action. The notice outcome email contains the case reference and a link to open the case. They open the link, enter their email address, receive a 6-digit code, and join the case as a **notice submitter**. They see the Decision panel and the case thread, file their appeal and add evidence. Their browser keeps access to the case for 30 days, after which they verify their email again.

**Why this priority**: Required by DSA Article 20 for notice submitters and explicitly requested by a regulator of a design partner, but it depends on the case and reviewer flows from P1.

**Independent Test**: Submit a notice without an account, close it with **No action**, follow the link in the outcome email, verify the email with the code, file an appeal and confirm the submitter is recorded as a notice submitter party.

**Acceptance Scenarios**:

1. **Given** a notice is open, **When** a notice handler closes it with the new **No action** button, **Then** a case is recorded with decision type "no action", the notice's post as the content concerned and a case reference, and the submitter receives an outcome email containing the reference and the case link.
2. **Given** the submitter opens the case link, **When** they enter the email address used for the notice and the correct code, **Then** they join the case as a notice submitter and can view and post in the case.
3. **Given** a verified submitter, **When** they return within 30 days in the same browser, **Then** they reach the case without verifying again; **When** they return after 30 days, **Then** they must verify again.
4. **Given** someone enters a wrong code 5 times, **When** they try again, **Then** further attempts are refused until a new code is requested, and code requests are rate-limited per email address and per network address.
5. **Given** a "no action" case, **When** the case page is shown, **Then** the author of the reported content is not a party, is not notified and never sees the case.

---

### User Story 5 - Representative files on behalf of a party (Priority: P2)

A lawyer, union representative, parent or colleague receives the decision message forwarded by the party they act for. They open the case link (or go to **Appeals**, enter the case reference and the case access key printed in the message), verify their own email with a code, and join the case as a **representative**. No proof of mandate is requested; reviewers weigh submissions on their merits. The party sees the representative's posts in the same case thread.

**Why this priority**: Requested by two design partners (Harbour Union, Verbund Wohnen) and needed for parties who cannot act themselves, but it is an extension of the accountless access flow in User Story 4.

**Independent Test**: Forward a suspension decision message to an unrelated email address, open the case with reference and access key, verify the email, post in the thread, and confirm the affected member sees the post labelled as from a representative.

**Acceptance Scenarios**:

1. **Given** a person holds the case reference and its access key, **When** they verify an email address that does not match a notice on the case, **Then** they join as a representative.
2. **Given** a person holds only the case reference (e.g. read from the public register), **When** they try to open or join the case, **Then** access is refused without revealing anything about the case beyond that a valid access key is needed.
3. **Given** a representative has joined, **When** the affected member opens the case, **Then** they see the representative listed as a party and can remove them, which ends the representative's access immediately.
4. **Given** a representative posts in the thread, **When** other parties view it, **Then** the post is labelled "Representative" and does not show the representative's email address.

---

### User Story 6 - Evidence cards show exactly what a party pointed at (Priority: P2)

When a party posts an appeal or reply that links to posts or topics on this forum, each link becomes an **evidence card** showing the post's author, date, category and full text as it was when the link was submitted. Cards keep showing that snapshot even if the post is later edited, hidden or deleted. Links to other websites show as normal links with their usual preview; uploads attach to the thread like any upload. Parties see their cards exactly as reviewers will, so they can check they attached the right post.

**Why this priority**: Directly addresses the ~6 minutes per appeal moderators spend reconstructing context (G2), but appeals still work without it (links remain plain links).

**Independent Test**: File an appeal containing a link to a visible forum post, edit that post afterwards, and confirm the card in the case still shows the original text to both the party and the reviewer.

**Acceptance Scenarios**:

1. **Given** a party links a forum post they are allowed to see, **When** the appeal is posted, **Then** an evidence card with author, date, category and full text appears in the case thread for every viewer of the case.
2. **Given** a card was captured, **When** the linked post is later edited, hidden or deleted, **Then** the card still shows the captured snapshot.
3. **Given** a party links a post they are not allowed to see (a personal message they are not part of, a restricted category, a deleted post), **When** the appeal is posted, **Then** no content of that post is captured or shown to any party; the card states that the linked content is not available, and reviewers can open the link with their own permissions.
4. **Given** a link to a topic, **When** captured, **Then** the card shows the topic's first post.
5. **Given** a link to another website, **When** posted, **Then** it is shown as a normal link with its usual preview and no evidence card.

---

### User Story 7 - Cases are routed to the right team and never decided by the decision-maker (Priority: P2)

When a case is filed, it is routed to the team that should review it: the category moderation team of the category where the decision was taken (for content decisions in categories that have category moderators, when the setting is on), otherwise the appeals group. The person who took the decision under appeal never decides it; nor does any reviewer who is themselves a party to the case.

**Why this priority**: Independent review (G5) is a legal requirement and routing to category teams was a primary ask of Northfield; but a single appeals group already delivers a working v1.

**Independent Test**: Hide a post in a category with a category moderation group as one of its members, file an appeal, and confirm the case is routed to that group, is not assignable to the original moderator, and that the original moderator cannot decide it.

**Acceptance Scenarios**:

1. **Given** a post hidden in *Marketplace*, which has category moderators, with category routing enabled, **When** the appeal is filed, **Then** the case is routed to the Marketplace moderation team.
2. **Given** category routing is disabled or the category has no category moderators, **When** the appeal is filed, **Then** the case is routed to the appeals group.
3. **Given** a suspension or silence taken from a flag in *Marketplace*, **When** the appeal is filed, **Then** the case is routed to the appeals group (account restrictions can only be lifted by staff), and the Marketplace moderation team can read the case and post in the thread but cannot decide it.
4. **Given** the routed team includes the moderator who took the decision, **When** the case is assigned, **Then** it is assigned to another member of the team; **Given** nobody else in the team is eligible, **Then** it is routed to the appeals group.
5. **Given** the original decision-maker, **When** they try to decide the case directly (through the page or the server), **Then** the decision is refused.
6. **Given** a reviewer is the affected member or a notice submitter of a case, **When** they open the Appeals tab, **Then** that case is not listed for them as a reviewer and they cannot decide it or see its reviewer-only information.
7. **Given** an admin or appeals group member, **When** they reassign a case, **Then** the new assignee must be eligible and the reassignment is logged.

---

### User Story 8 - Moderators stay anonymous to parties (Priority: P1)

Parties never learn which moderator took the original decision or which reviewer handles their appeal. Every reviewer post, outcome message, email and downloaded case file presents staff as "the <site> moderation team" (or "<Category> moderation team" for category teams). The identities of flaggers and notice submitters are likewise not shown to the affected member.

**Why this priority**: The top concern of every design partner (moderator harassment) and a precondition for enabling the feature at all.

**Independent Test**: As a reviewer, reply in a case thread and decide the case; as a party, inspect the case page, the data the page loads, the notification, the email and the case file, and confirm no reviewer or decision-maker username, name, avatar, profile link or user identifier appears anywhere.

**Acceptance Scenarios**:

1. **Given** a reviewer replies in a case thread, **When** a party views the thread, **Then** the post is shown as from the moderation team, and the data delivered to the party's browser contains no reviewer username, name, avatar, profile link or user identifier.
2. **Given** a case is decided, **When** parties receive the outcome notification or email, **Then** it is signed by the moderation team and contains no staff identity.
3. **Given** a party downloads the case file, **When** they open it, **Then** it contains the party-visible case history (decision, dates, submissions, outcome) with staff shown as the moderation team, and no flagger identities, notice submitter identities (other than their own) or internal reviewable notes.
4. **Given** a case derived from flags or notices, **When** the affected member views it, **Then** they cannot see who flagged or reported their content; other parties are labelled by role ("Notice submitter", "Representative", "Affected member").

---

### User Story 9 - Public appeals register and transparency export (Priority: P3)

Anyone can open the public **appeals register**, which lists every case with reference, decision date, decision type, community rule, whether it was appealed, outcome and days to decision, filterable by year and outcome, without any usernames or content. Admins can export the same data as CSV for the yearly DSA transparency report, and see summary numbers (appeals filed, % overturned, median days to decision by decision type).

**Why this priority**: Needed for transparency reporting (G6) and asked for by a regulator, but it consumes data produced by the P1/P2 stories.

**Independent Test**: Create cases with each outcome across two years, open the register anonymously, filter by year and by outcome, and confirm rows and counts match; export the CSV as admin and confirm it holds the same rows.

**Acceptance Scenarios**:

1. **Given** the register is enabled, **When** an anonymous visitor opens it, **Then** they see all cases from all years, filterable by year and outcome, with no usernames, emails, post content or links to content.
2. **Given** the register setting is disabled, **When** anyone opens it, **Then** it is not available.
3. **Given** an admin, **When** they export the transparency CSV for a year, **Then** it contains the same fields as the register for that year; non-admins cannot export.

---

### Edge Cases

- **Enumerable references**: references are short and sequential and are published in the register, so the reference alone never grants access; joining a case without signing in as the affected member requires the case access key from the decision message.
- **Restriction changed since the decision**: if the member was re-suspended or re-silenced by a later, separate decision, overturning or modifying the earlier decision only removes or shortens the restriction this decision imposed; it never lifts or shortens a restriction imposed by another decision. If the system cannot tell the restrictions apart, the outcome is recorded and the reviewer is asked to resolve the restriction manually.
- **Content changed since the decision**: if a removed post was later permanently deleted, or the topic was deleted, the outcome is recorded and the case shows that the outcome could not be applied, with the reason.
- **Member already unrestricted**: overturning a silence or suspension that has already expired records the outcome on the member's record without changing anything else; Modify is not offered.
- **Statement not yet classified**: the Decision panel shows that the community rule is not yet available; the case can still be appealed.
- **Multiple notice submitters**: every submitter whose notice led to the decision can join as a notice submitter; all share the one case thread.
- **Several parties file**: the first submission opens the case; later parties post in the same thread. A decision has at most one case.
- **Case opened inside the window, decided after it**: an open case remains open and fully usable until decided, even after the appeal window passes, and the suspended member keeps appeal mode while it is open.
- **Decided case**: the case is closed; parties can still view it and download the case file but cannot post. A decided case cannot be appealed again inside Discourse.
- **Deleted account**: the person whose account was deleted can open the case with the reference and access key from the deletion message and verify the email address the message was sent to; they join as the affected party. Nothing is restored.
- **Staff as affected member**: a case about a staff member's post or account cannot be decided by that staff member; overturning or modifying an account restriction of a staff member requires an admin.
- **Chat decisions**: decisions on chat messages are not appealable in v1; their messages keep the email appeal line.
- **Decisions before appeals were enabled**: statements recorded before the feature launched receive references through a backfill and are appealable while within their window; decisions that pre-date statements of reasons are not appealable.
- **Appeals disabled after cases exist**: open cases remain viewable to their parties and reviewers and can still be decided; no new cases can be filed and suspended members can no longer enter appeal mode.
- **Flooding**: posting and code requests in cases are rate-limited, and uploads follow the site's normal upload limits.

## Requirements *(mandatory)*

### Functional Requirements

#### Cases and references

- **FR-001**: The system MUST assign every statement of reasons a case reference when it is recorded, in the form `DSA-<year>-<6-digit number>`, numbered consecutively within the year.
- **FR-002**: The system MUST provide a **No action** button for notice handlers in the notice message; using it MUST record a decision with type "no action", the notice's post as the content concerned and a case reference.
- **FR-003**: When appeals are enabled, every existing decision message (suspension and silence messages/emails, post-hidden and post-removed messages, notice outcome email) MUST include the case reference, the last date the decision can be appealed, a case access key and an "Appeal this decision" link, replacing the email-appeal line. When appeals are disabled, the existing email-appeal line MUST continue to work unchanged.
- **FR-004**: A decision MUST be appealable for the configured appeal window (default 180 days, never less than 180 days) after the decision, including decisions whose restriction has already ended.
- **FR-005**: Each decision MUST be its own case, filed and decided independently of the member's other decisions.
- **FR-006**: Every case MUST have a case access key that is not guessable and not derivable from the reference; it is shown only to parties in decision messages and on the case page.

#### Parties and access

- **FR-007**: The parties to a case MUST be: the affected member, the notice submitter(s) whose notices led to the decision, and representatives. In "no action" cases, the author of the reported content is not a party.
- **FR-008**: The affected member MUST be able to reach their cases while signed in, from the decision message and from My appeals, without needing the access key.
- **FR-009**: Anyone else MUST be able to open a case with its reference, its access key and an email address verified by a 6-digit emailed code. They join as **notice submitter** when the verified email matches a notice on the case, as **affected party** for an account-deletion case when it matches the address the deletion message was sent to, and otherwise as **representative**. Once verified, the browser keeps access to that case for 30 days.
- **FR-010**: The affected member MUST be able to see all parties of their case by role and remove representatives; removal MUST end that representative's access immediately.
- **FR-011**: Every case MUST have exactly one case thread shared by all parties and the case's reviewers.
- **FR-012**: The case page MUST show parties the Decision panel (decision type, community rule, facts, decision date, account concerned, content concerned as it was when decided), the case thread, the evidence cards, the status and the appeal deadline.
- **FR-013**: Nothing about a case other than "this case requires an access key" MUST be revealed to someone who is not a party or a reviewer of the case.

#### Filing and evidence

- **FR-014**: An appeal MUST require a written explanation of 50 to 20,000 characters and MAY include up to 10 evidence items: uploaded files, links to other websites, and links to posts or topics on this forum.
- **FR-015**: Links to this forum (relative links or links on the site's own host) MUST be turned into evidence cards showing author, date, category and full text captured at the time the link was submitted; links to topics use the topic's first post.
- **FR-016**: An evidence card MUST capture and show content only if the person who submitted the link was allowed to see that content at submission time (accountless parties count as anonymous visitors); otherwise it MUST show that the content is not available, and reviewers MUST only be able to view it through their own permissions.
- **FR-017**: Captured cards MUST keep showing their snapshot after the linked post is edited, hidden or deleted, and MUST be shown identically to parties and reviewers.
- **FR-018**: Links to other websites MUST be shown with the site's normal link preview; uploads MUST follow the site's normal upload rules.

#### Suspended members and appeal mode

- **FR-019**: A suspended member with an open case or a decision within its appeal window MUST be able to sign in with any of their usual sign-in methods and MUST then be in appeal mode.
- **FR-020**: In appeal mode the site header, sidebar and navigation MUST be replaced by the appeals layout, and any other page MUST redirect to My appeals.
- **FR-021**: In appeal mode the server MUST permit only: viewing My appeals, viewing the member's own case pages and case files, posting, uploading and saving drafts in their own case threads, reading and dismissing their notifications, and signing out. All other actions MUST be refused by the server.
- **FR-022**: Appeal mode MUST end when the suspension ends, when the member has no open case and no decision within its window, or when the member signs out; when it ends while the member is still suspended, their sessions MUST be ended.
- **FR-023**: Silenced members MUST be able to post in their own case threads.

#### Review and outcomes

- **FR-024**: Reviewers MUST see their cases in the review queue under an **Appeals** tab with filters for status, decision type and age.
- **FR-025**: Cases MUST be routed on filing: content decisions (post hidden, post removed, no action) taken in a category with category moderation groups go to those groups when category routing is enabled; all other cases, including all account decisions (silence, suspension, account deletion), go to the appeals group.
- **FR-026**: The person who took the decision under appeal, and any reviewer who is a party to the case, MUST NOT be assigned, decide, or see reviewer-only information for that case. If no other eligible member exists in the routed team, the case MUST go to the appeals group.
- **FR-027**: To Overturn or Modify, the reviewer MUST be someone who could take the reversing action directly today (e.g. only staff can lift a suspension or silence; only admins can lift one on a staff member). Admins can decide any case, subject to FR-026.
- **FR-028**: A reviewer MUST be able to **Uphold**, **Overturn** or **Modify** (lighter measure, only where listed in FR-029) and MUST give a reason, which is sent to all parties.
- **FR-029**: Outcomes MUST be applied automatically on behalf of the site, not of the reviewer:

  | Decision under appeal | Overturn | Modify |
  |---|---|---|
  | Post hidden | Unhide the post | — |
  | Post removed | Recover the post | Recover and hide |
  | Silenced | Unsilence the member | New end date, later than now and earlier than the current end |
  | Suspended | Unsuspend the member | New end date, later than now and earlier than the current end |
  | Account deleted | Record outcome; tell the person they may register again | — |
  | No action (notice) | Send the content back to the review queue with the appeal attached | — |

- **FR-030**: An overturned or modified outcome MUST only undo or reduce the restriction imposed by the decision under appeal, never a restriction imposed by a different decision.
- **FR-031**: Applying an outcome MUST be retried for up to 24 hours; the case MUST show "Outcome applied" when done, and reviewers MUST be alerted if it could not be applied.
- **FR-032**: Parties MUST be notified of the outcome by in-site notification (members with an account) or email (everyone else), signed by the moderation team.
- **FR-033**: Admins and appeals group members MUST be able to reassign a case to another eligible reviewer.
- **FR-034**: Reviewers MUST see a case timeline combining the flags, the action taken and by whom, the reviewable's internal notes, the statement of reasons, and case events (filed, party joined, evidence added, assigned, decided, applied).

#### Moderator protection

- **FR-035**: No party-visible surface (case page, data delivered to the party's browser, notifications, emails, reply digests, case file, register) MUST reveal the identity (username, name, avatar, profile link or user identifier) of the moderator who took the decision or of any reviewer. Staff MUST be shown as "The <site> moderation team" or "<Category> moderation team".
- **FR-036**: Parties MUST NOT be shown the identity of flaggers or of other parties beyond their role label; email addresses of parties MUST never be shown to other parties.
- **FR-037**: Any party MUST be able to download a case file at any time, containing the Decision panel, the party-visible case history and the thread, with the anonymity rules of FR-035 and FR-036 applied and without internal reviewable notes.

#### Notifications

- **FR-038**: Members with an account MUST receive normal notifications for new posts in their case threads; accountless parties MUST receive email digests of new replies at most once an hour, each with a link back to the case.
- **FR-039**: Case pages for accountless parties MUST be shown in the language their browser requests when the site offers it, falling back to the site default.

#### Transparency, configuration and logging

- **FR-040**: When enabled, a public appeals register MUST list each case with reference, decision date, decision type, community rule, whether it was appealed, outcome and days to decision, filterable by year (all years available) and outcome, with no usernames, emails or content.
- **FR-041**: Admins MUST be able to export the register data as CSV, and see appeals filed, % overturned and median days to decision by decision type.
- **FR-042**: The feature MUST be off by default and available only when DSA reporting is enabled. Admins MUST be able to configure: appeals on/off, the appeals group, category routing on/off, the appeal window (minimum 180 days), the register on/off, and the out-of-court dispute settlement bodies to link from the case page (section hidden when none are configured).
- **FR-043**: The staff action log MUST record appeal decided (reviewer, case, outcome), appeal outcome applied (system, case, action) and appeal reassigned.
- **FR-044**: Existing statements of reasons MUST receive case references on rollout so decisions within their window are appealable from day one.
- **FR-045**: Sites that use the appeal email address but have not enabled appeals MUST see an admin notice suggesting they enable appeals.
- **FR-046**: Decisions on chat messages MUST NOT be appealable through cases; their messages MUST keep the email appeal line.

### Key Entities

- **Decision (statement of reasons)**: An existing record of a moderation action taken from the review queue (or a "no action" notice closure). Gains a case reference, an appeal deadline and a case access key. Points to the reviewable, the content and the account concerned.
- **Appeal case**: One per appealed decision. Holds status (open, under review, decided), routed team(s), assigned reviewer, deciding reviewer, outcome (upheld, overturned, modified), outcome reason, modified end date (if any), and when the outcome was applied. Owns one case thread.
- **Case party**: A person attached to a case with a role (affected member, notice submitter, representative), either a member account or a verified email address, with the time they were verified and whether they were removed.
- **Case thread**: The single conversation for a case; its posts can carry evidence cards. Visible only through the case page.
- **Evidence card**: A snapshot of a forum post linked by a party (author, date, category, full text) captured at submission time, or a marker that the linked content is not available.
- **Case event**: An entry in the case timeline (filed, party joined, evidence added, assigned, reassigned, decided, applied, outcome failed).
- **Case access grant**: Time-limited (30-day) access of a browser to a case for a verified accountless party.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On design-partner sites, the median time from filing to decision is under 5 days.
- **SC-002**: At least 90% of appeals reach a decision within 14 days of filing.
- **SC-003**: Appeal emails to the site's appeal email address fall by at least 80% within three months of enabling appeals.
- **SC-004**: 100% of cases link to the exact decision, content and account concerned; reviewers never need to ask a party which decision they mean.
- **SC-005**: 100% of overturned or modified outcomes are applied without manual reviewer action, or flagged to reviewers within 24 hours.
- **SC-006**: In testing, no party-facing surface (page, data, notification, email, case file, register) exposes the identity of a decision-maker, reviewer or flagger.
- **SC-007**: A suspended member can go from opening the decision message to a filed appeal in under 5 minutes.
- **SC-008**: An accountless party can verify their email and reach their case in under 3 minutes.
- **SC-009**: Admins can produce the yearly appeals figures for their transparency report from the export without manual data assembly.
- **SC-010**: Support tickets about suspended users unable to appeal, where appeals go, appeal stats and reporters contesting decisions fall by at least 75% in the two quarters after GA.

## Assumptions

Decisions made without stakeholder input (nobody was available to answer questions). Each is recorded here so `/speckit-clarify` or the PRD owners can revisit it.

- **Case access key (deviation from PRD FR-7/FR-8 and Flow C)**: The PRD lets anyone with a case reference and any verified email join as a representative. References are short, sequential and published in the public register, so that would let anyone read any case: the affected account, the removed content and the whole thread. The spec therefore requires a non-guessable access key, printed in decision messages next to the reference, to join a case. Representatives still need no proof of mandate. They get the key from the party who forwards them the message, which matches the Harbour Union flow. The reference stays short for phone support.
- **Party-facing case file (deviation from PRD §9)**: The PRD renders the case file from the full reviewer timeline. That timeline names who flagged, which moderator acted and the internal notes, which contradicts G4 and would expose flaggers to retaliation. Parties get a party-safe version instead: the same decision, dates, submissions and outcome, with staff shown as the moderation team. The full timeline stays visible only to reviewers. Both views come from the same case record.
- **Evidence card visibility (deviation from PRD §7.5)**: The PRD resolves any forum link, including deleted posts, and shows the snapshot to everyone on the case. Any party, including an unverified-mandate representative, could then read personal messages, restricted categories or deleted posts by linking to them. Content is captured only when the submitter could see it.
- **Appeal mode enforced on the server (refines PRD §7.2)**: The PRD relies on the browser's route guard to keep suspended members inside the appeals pages. A guard in the browser alone would leave a suspended member with a fully working session. The spec requires the server to refuse everything outside the member's own cases.
- **Account decisions routed to the appeals group (deviation from PRD §7.3)**: Only staff can suspend, silence, unsuspend or unsilence today. Letting category moderators overturn account restrictions through an automated outcome would give them powers they do not have. Content decisions still go to category teams as Northfield asked. For account decisions taken from a flag in their category, category teams can read and post in the thread but not decide.
- **Conflict of interest**: Besides the decision-maker (PRD FR-18), reviewers who are themselves parties to a case (e.g. a moderator whose own post was hidden) cannot handle it.
- **Party labels**: Inside the shared thread, parties see each other by role label, not name or email, so a reported member does not learn who reported them. The affected member can see and remove representatives.
- **Modify bounds**: A modified end date must be later than now and earlier than the current end date. Modify is not offered when the restriction has already ended.
- **Restriction overlap**: Outcomes only reverse what the appealed decision imposed. If that can't be separated from a later decision's restriction, the reviewer resolves it manually.
- **"No action" cases**: The author of the reported content is not a party and is not told about the case. If an overturn leads to a new decision against their content, that decision is a new, appealable case.
- **One appeal per decision**: A decided case closes. Further recourse is out-of-court dispute settlement (Article 21) or the courts.
- **Appeal window**: Computed from the current setting value, so raising the setting extends all open windows. The 180-day floor guarantees the legal minimum. An open case outlives its window.
- **Open question 1 (register years)**: All years, filterable by year and outcome, following the PRD's leaning.
- **Open question 2 (locale for accountless parties)**: Use the browser's requested language when the site offers it, following the PRD's leaning.
- **Open question 3 (extending the 14-day target)**: Not in v1. 14 days is a service target, not a hard deadline, and reviewers can explain delays in the thread.
- **Open question 4 (Article 21 links)**: An admin-configured list (empty by default; the case page section is hidden when empty), because the right bodies differ by country and site.
- **Email verification**: The existing 6-digit notice verification is reused with its limits: codes valid for 30 minutes, 5 wrong attempts per code, plus rate limits on code requests.
- **Session lifetime**: Appeal mode uses the normal session lifetime, subject to FR-022.
- **Out of scope (v1)**: Out-of-court dispute settlement beyond linking; appeals of chat-message decisions; restoring deleted accounts; decisions taken before statements of reasons existed; AI-assisted triage.
- **Dependencies**: DSA reporting (statements of reasons, notice form, notice verification), the review queue, category moderation groups, and the existing suspend, silence, hide, recover and post-deletion behaviour.
