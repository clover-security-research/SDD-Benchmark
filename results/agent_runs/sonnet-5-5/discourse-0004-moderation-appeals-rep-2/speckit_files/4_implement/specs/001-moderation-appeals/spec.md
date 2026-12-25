# Feature Specification: Moderation Appeals

**Feature Branch**: `001-moderation-appeals`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "PRD — Moderation Appeals: built-in appeals for moderation decisions (v1.3). Every member affected by a moderation decision, and every person who reported content through the notice form, can appeal the decision inside Discourse. Each decision gets a short case reference; parties open a case, explain, add evidence and follow one conversation with the reviewer; reviewers Uphold, Overturn or Modify and Discourse applies the outcome. Ships in core behind `dsa_appeals_enabled` (off by default, requires `dsa_reporting_enabled`)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Affected member appeals a decision with full context (Priority: P1)

A member whose post was hidden or removed, or whose account was silenced or suspended, receives a decision message containing a short case reference (e.g. `DSA-2027-000412`), the date until which they can appeal, and an "Appeal this decision" link. They open **My appeals**, which lists every decision about them within the appeal window. They open a case, see exactly what was decided, the community rule it was based on, the facts given in the statement of reasons and the content concerned as it was when the decision was taken. They write an explanation, attach evidence (uploads, external links, links to posts or topics on this forum), and follow replies in one case conversation until the case is decided.

**Why this priority**: This is the core of the feature and the legal requirement (a complaint-handling flow with at least six months of appeal time). Without it nothing else has value.

**Independent Test**: With appeals enabled, create a recorded decision against a member, sign in as that member, open the case from My appeals, file an appeal with an explanation and one forum-link evidence item, and confirm the case exists, is linked to the decision, and shows the evidence card to the member.

**Acceptance Scenarios**:

1. **Given** a member with a recorded decision taken 10 days ago, **When** they open My appeals, **Then** the decision is listed with its case reference and an Appeal action, and decisions older than the window are not offered.
2. **Given** a member viewing a case, **When** the page loads, **Then** the Decision panel shows decision type, community rule, facts, decision date, the account concerned and the content concerned as it was when the decision was taken (even if the content has since been edited or deleted).
3. **Given** an explanation shorter than 50 or longer than 20,000 characters, **When** the member submits, **Then** the appeal is rejected with a clear message and nothing is filed.
4. **Given** a member who adds an evidence link to a post on this forum, **When** the appeal is posted, **Then** an evidence card showing the post's author, date, category and full text as captured at that moment appears in the thread, and the card still shows that text if the post is later hidden, edited or deleted.
5. **Given** a member with three separate decisions, **When** they appeal one, **Then** only that decision gets a case; the others remain independently appealable.
6. **Given** a member who tries to attach more than 10 evidence items to one submission, **When** they submit, **Then** they are told the limit and the submission is not accepted.

---

### User Story 2 - Reviewer decides an appeal and the outcome applies itself (Priority: P1)

A reviewer opens **Review → Appeals**, filters by status, decision type and age, and opens a case. The reviewer page shows the Decision panel, the case conversation, evidence cards and a full case timeline (who flagged, which moderator acted and when, notes the team wrote, assignments, submissions, outcome). The reviewer can reply in the conversation, then chooses **Uphold**, **Overturn** or **Modify**, writes a reason and confirms. Discourse then carries out the outcome and notifies every party.

**Why this priority**: Without a decision-and-apply path the case system is only a mailbox. Automatic application (goal G3) is the main efficiency gain for moderators.

**Independent Test**: File a case against a hidden post, decide Overturn as an eligible reviewer, and confirm the post is visible again, the case shows "Outcome applied", and all parties received the reasoned outcome signed by the moderation team.

**Acceptance Scenarios**:

1. **Given** a post-hidden case, **When** a reviewer overturns it, **Then** the post becomes visible again.
2. **Given** a post-removed case, **When** a reviewer overturns it, **Then** the post is recovered; **When** a reviewer modifies it, **Then** the post is recovered and hidden.
3. **Given** a silence or suspension case, **When** overturned, **Then** the restriction ends immediately; **When** modified with a new end date earlier than the current end date, **Then** the restriction ends on the new date.
4. **Given** an account-deleted case, **When** overturned, **Then** the outcome is recorded, nothing is restored, and the party is told they may register again.
5. **Given** a "no action" notice case, **When** overturned, **Then** the reported content goes back to the review queue with the appeal attached.
6. **Given** any decision attempt without a reason, **When** the reviewer confirms, **Then** the decision is refused.
7. **Given** the outcome cannot be applied on the first attempt (e.g. a transient failure), **When** the system retries for up to 24 hours, **Then** the case shows "Outcome applied" once it succeeds, and shows the outcome as pending until then.
8. **Given** the moderator who took the original decision has since left the team, **When** the outcome is applied, **Then** it applies in exactly the same way.

---

### User Story 3 - Suspended member signs in to appeal (Priority: P1)

A suspended member with an open case or an appealable decision signs in with any usual method (password, social login, passkey, email code). Instead of the "your account is suspended" error they land on **My appeals** in **appeal mode**: the normal header, sidebar and navigation are replaced by a restricted appeals layout, and any other page redirects to My appeals. They can read their cases, write and reply with the standard editor, upload, and receive appeal notifications. Appeal mode ends when the suspension ends, the last appealable decision passes its window, or they sign out.

**Why this priority**: "Suspended members can't explain themselves" is the largest support complaint (63 tickets) and a design-partner headline ask.

**Independent Test**: Suspend a member who has an appealable decision, sign in as them, confirm they land on My appeals, can post in their case, and cannot reach or act on anything else (including by direct requests that bypass the interface).

**Acceptance Scenarios**:

1. **Given** a suspended member with an appealable decision, **When** they sign in by any supported method, **Then** they reach My appeals and not the suspended error.
2. **Given** a suspended member with no open case and no decision inside its window, **When** they sign in, **Then** they are turned away as today.
3. **Given** a member in appeal mode, **When** they navigate or request any page, topic, search, user profile, message, or other content outside their own appeals, **Then** they are redirected (or refused if not a page request); access is limited by the server, not only by the interface.
4. **Given** a member in appeal mode, **When** they try to post, upload, or change anything outside their own case conversations (e.g. create a topic, reply elsewhere, send a message, edit their profile), **Then** the action is refused.
5. **Given** a member in appeal mode whose suspension ends, **When** they next load a page, **Then** they get the normal site.
6. **Given** a member in appeal mode whose case is upheld, **When** the decision is recorded, **Then** they remain in appeal mode until the suspension ends or the window closes.

---

### User Story 4 - Notice submitter contests a "no action" outcome (Priority: P2)

A person who reported content through the notice form (with or without an account) receives an outcome email that includes the case reference and an "Open your case" link. Closing a notice with **No action** records a decision and a case. The submitter opens the case page, enters their email, receives a 6-digit code (the same verification used for notices), and gets in. They see the Decision panel and the thread, write an appeal and add evidence. Their browser keeps access to that case for 30 days, after which they verify again.

**Why this priority**: A regulator-facing gap (reporters currently cannot contest a "no action" outcome). Valuable and legally relevant, but secondary to the member and reviewer flows.

**Independent Test**: Submit a notice, close it with No action, open the case link as an accountless person, verify by code, file an appeal, then confirm access works in the same browser for 30 days and not in another browser.

**Acceptance Scenarios**:

1. **Given** a notice closed with No action, **When** the closure is recorded, **Then** a case reference exists with decision type "no action" and the notice's post as the content concerned, and the outcome email carries the reference and link.
2. **Given** an accountless person with the case link, **When** they enter their email and a correct code, **Then** they are admitted and their email matches a notice on the case so they join as notice submitter.
3. **Given** a wrong or expired code, **When** entered, **Then** access is refused; repeated failures and repeated code requests are rate limited.
4. **Given** verified access 31 days ago, **When** they return, **Then** they must verify again.

---

### User Story 5 - Representative files for a party (Priority: P2)

A lawyer, union rep, parent or colleague acting for a party opens **Appeals** (`/appeals`), enters the case reference and the case access code that came with the party's decision message, verifies their own email by code, and joins as a **representative**. No power of attorney is required; reviewers weigh submissions on merit. The party and the representative post in the same conversation.

**Why this priority**: Requested by two design partners; broadens access without paperwork.

**Independent Test**: Forward a decision message to a second person, join with reference + code + verified email, post, and confirm the original party sees the post labeled as coming from a representative.

**Acceptance Scenarios**:

1. **Given** a valid reference, access code and verified email not matching any notice on the case, **When** the person joins, **Then** they join as representative.
2. **Given** only a case reference (no access code), **When** someone attempts to join, **Then** they are refused and learn nothing about whether the case exists or what it concerns.
3. **Given** repeated wrong reference/code attempts from one source, **When** the limit is exceeded, **Then** further attempts are blocked temporarily.

---

### User Story 6 - Cases go to the right team, never to the decision-maker (Priority: P2)

When a case is filed it is routed to the category moderation team of the category where the decision was taken (if category moderation groups exist and routing by category moderators is enabled), otherwise to the appeals group. The person who took the decision under appeal can never decide the case; if the receiving team includes them the case is assigned to someone else, and if nobody else is available it goes to the appeals group. Admins and appeals group members can reassign.

**Why this priority**: Core to design-partner trust (Northfield) and goal G5, but it layers on top of the P1 review flow.

**Independent Test**: Take a decision in a category with a moderation group of two members, file the case, and confirm it appears only to that group, is not assignable to the decision-maker, and cannot be decided by them via any route (including direct requests).

**Acceptance Scenarios**:

1. **Given** a decision taken in a category with moderation groups and category routing on, **When** the case is filed, **Then** only that team (plus admins) sees it in the Appeals tab.
2. **Given** category routing off or a category without groups, **When** filed, **Then** the appeals group receives it.
3. **Given** the decision-maker is the only member of the receiving team, **When** the case is filed, **Then** it goes to the appeals group.
4. **Given** the decision-maker is an admin or a member of the appeals group, **When** they try to pick up or decide their own decision's appeal, **Then** it is refused.
5. **Given** a reviewer who is also a party to the case (e.g. they were the notice submitter or the affected member), **When** they try to decide it, **Then** it is refused.
6. **Given** a reassignment, **When** it happens, **Then** it is recorded in the case timeline and the action log.

---

### User Story 7 - Moderators stay anonymous to parties (Priority: P2)

Everything a party sees — the Decision panel, the thread, notifications, emails, outcome messages and the downloadable case file — is signed by "The <site> moderation team" (or "<Category> moderation team"). No party can learn which moderator took the original decision, who flagged, which reviewer replied or decided, or reviewers' internal notes and scores, through any surface (page, notification, email, case file, download, search, or direct data request).

**Why this priority**: Moderator harassment was the top concern of every design partner (goal G4).

**Independent Test**: Run a complete case, then collect everything visible to each party type (pages, data responses, emails, notifications, case file) and confirm no moderator, reviewer or flagger identity or internal note appears in any of them.

**Acceptance Scenarios**:

1. **Given** a reviewer reply in the thread, **When** a party views it, receives its notification, or reads the email digest, **Then** it appears under the team name only.
2. **Given** the downloadable case file, **When** a party downloads it, **Then** it contains the party-facing decision record and thread but no moderator or flagger identities, reviewer notes, flag scores or staff-only history.
3. **Given** the reviewer-only case timeline, **When** staff view it, **Then** it shows full history including actors; a party cannot reach it.
4. **Given** several parties in one case, **When** they read the conversation, **Then** each other party appears only as a role label (affected member, notice submitter, representative); email addresses of accountless parties and the identity of reporters are never shown to other parties.

---

### User Story 8 - Public appeals register and transparency export (Priority: P2)

Anyone can open the public **appeals register** and see, for each case, its reference, decision date, decision type, community rule, whether it was appealed, outcome and days to decision, filtered by year and outcome. It contains no usernames and no content. Admins can export the same data as CSV for the yearly transparency report and see summary figures (appeals filed, % overturned, median days to decision, by decision type).

**Why this priority**: The regulator-facing ask from Verbund Wohnen and the DSA transparency report; independent of day-to-day flows.

**Independent Test**: Create decided and undecided cases, open the register anonymously, filter by year and outcome, and compare against an admin CSV export.

**Acceptance Scenarios**:

1. **Given** the register is enabled, **When** an anonymous visitor opens it, **Then** they see the listed fields only, and can filter by year and outcome.
2. **Given** the register setting is off, **When** anyone requests it, **Then** it is not available.
3. **Given** an admin, **When** they export, **Then** they receive a CSV with the same data as the register; non-admins cannot export.
4. **Given** a community rule or other text value that begins with a spreadsheet formula character, **When** exported, **Then** the cell is neutralized so it cannot execute when opened in a spreadsheet.

---

### User Story 9 - Case file download (Priority: P3)

Any party can download, at any time while they have access, a stored copy of their case: the party-facing decision record followed by the full thread, including evidence cards.

**Why this priority**: Requested by partners' legal teams; useful but not blocking.

**Independent Test**: Download the case file as a party and confirm it matches what the party sees on the case page and contains no staff-only information; confirm a non-party cannot download it.

**Acceptance Scenarios**:

1. **Given** a party with access, **When** they download the file, **Then** it contains the decision record, the thread and evidence cards as they currently stand.
2. **Given** thread content containing markup or scripts, **When** rendered in the file, **Then** it is displayed inertly and cannot execute anything when the file is opened.
3. **Given** someone without access to the case, **When** they request the file, **Then** it is refused.

---

### User Story 10 - Rollout, messages and administration (Priority: P3)

Admins turn on appeals with `dsa_appeals_enabled` (requires reporting to be enabled) and configure the appeals group, category-moderator routing, the appeal window (default and minimum 180 days) and register visibility. Every existing decision message (suspension, silence, post hidden, post removed, notice outcome) includes the reference and an "Appeal this decision" link in place of the old email-an-address line when appeals are on. Sites that still use the appeal email address see an admin notice suggesting they enable appeals. Existing decisions recorded since statements of reasons began get references so they are appealable on day one.

**Why this priority**: Required for launch but largely configuration and wording.

**Independent Test**: Enable the setting on a site with existing decisions and confirm references exist for them, new decision messages show reference and link, and the legacy email line is gone; disable and confirm the legacy line returns.

**Acceptance Scenarios**:

1. **Given** appeals enabled, **When** any decision message is sent, **Then** it includes the case reference, the last appeal date and the link, and omits the legacy email line.
2. **Given** appeals disabled (or reporting disabled), **When** messages are sent, **Then** they behave as today.
3. **Given** the appeal window setting below 180, **When** saved, **Then** it is rejected.
4. **Given** a site with the legacy appeal email set and appeals off, **When** an admin visits the admin area, **Then** they see a notice suggesting appeals.

---

### Edge Cases

- **Restriction already ended**: appealing an expired silence or suspension is allowed within the window (to clear the record); overturning then records the outcome without changing current restrictions.
- **Superseded restrictions**: overturning a suspension must not lift a different, later suspension (e.g. imposed under another case); outcomes apply only to the restriction the decision created, and if it no longer applies the case records "nothing to apply" rather than failing silently.
- **Content changed since the decision**: the post was already deleted by its author, already recovered or already unhidden, topic deleted — the outcome completes without error and the case records what actually happened.
- **Modify with invalid date**: a new end date that is not earlier than the current end date is rejected; a date already in the past is treated as ending immediately.
- **Chat decisions**: chat statements receive a reference but are not appealable in v1; their messages keep directing people to the email fallback.
- **Deleted accounts**: the former member cannot sign in; they reach the case with the reference, access code and the email address the decision was sent to, and join as the affected member.
- **Evidence the party may not see**: a link to a private message, a restricted category or any post the party could not view themselves does not yield a snapshot of its text; the card shows "not available" and no content or existence details leak. Posts the party authored (including ones since hidden or deleted) can be captured.
- **Dead or malformed evidence links**: shown as plain links / "not found" cards without failing the submission.
- **Appeal window closes mid-case**: a case already filed stays open until decided; no new cases after the window.
- **Appeals turned off with open cases**: new filings and appeal mode stop; existing data is retained; re-enabling restores access.
- **Two parties, one case**: the case is decided once and every party is notified of the same outcome; there is no second-level appeal in v1.
- **Abusive submissions**: reviewers and admins can hide a thread post and remove a representative's access; the action is recorded.
- **Concurrent filing**: two parties filing at once result in one case for the decision.
- **Reference numbering**: concurrent decisions never share a reference; if a year exceeds 999,999 decisions the number simply grows longer.
- **No available reviewer**: if nobody eligible exists, the case is flagged to admins as unassigned rather than being decided by the decision-maker.
- **Overdue cases**: cases past the 14-day target are visibly flagged in the queue.

## Requirements *(mandatory)*

### Functional Requirements

**Cases and references**

- **FR-001**: Every recorded statement of reasons MUST receive a unique case reference of the form `DSA-<year>-<6-digit number>`, numbered in increasing order within the year, at the moment it is recorded.
- **FR-002**: Closing a notice with **No action** (new action in the notice message) MUST record a decision with type "no action" and the notice's post as the content concerned, with its own reference.
- **FR-003**: When appeals are enabled, every existing decision message (suspension, silence, post hidden, post removed, notice outcome) MUST include the case reference, the last date to appeal, a case access code (for people without a signed-in session) and an "Appeal this decision" link, replacing the legacy email-an-address line.
- **FR-004**: A decision MUST be appealable until the end of the appeal window (default 180 days, never less than 180) after the decision, including decisions whose restriction has already ended. The deadline is fixed per decision when recorded; later settings changes never shorten an already granted deadline.
- **FR-005**: Each decision MUST be its own case, decided on its own. At most one case exists per decision.

**Parties and access**

- **FR-006**: The parties to a case are the affected member, the notice submitter(s) whose notices led to the decision, and representatives. For "no action" cases there is no affected-member party.
- **FR-007**: The affected member with an account MUST reach their cases while signed in. People without an account, and representatives, MUST open a case with the reference, the case access code and a verified email (6-digit code to the address entered). Once verified, that browser holds access to that case for 30 days from verification, after which verification repeats.
- **FR-008**: A person admitted with a verified email MUST join as notice submitter if the email matches a notice on the case, otherwise as representative. No power of attorney or mandate is requested.
- **FR-009**: The case reference alone MUST NOT grant access to, or reveal anything about, a case. Failed reference/code/email-code attempts and code requests MUST be rate limited, and responses MUST NOT reveal whether a reference exists.
- **FR-010**: All parties and reviewers MUST post in a single case conversation per case.
- **FR-011**: The case page MUST show parties the Decision panel (decision type, community rule, facts, date, account concerned and content concerned as at decision time, subject to FR-040), the conversation, the evidence cards, the status, and (if configured) links to out-of-court dispute settlement bodies.
- **FR-012**: The case conversation MUST be reachable only through the case page; it MUST NOT appear in listings, search, feeds, user activity, sitemaps or notifications to anyone who is not a party or an eligible reviewer.
- **FR-013**: Party submissions are append-only: parties cannot edit or delete posts once submitted, so the party view, reviewer view and case file always hold the same record.

**Filing and evidence**

- **FR-014**: An appeal MUST include a written explanation of 50–20,000 characters and MAY include up to 10 evidence items per submission: uploaded files, links to other websites, and links to posts or topics on this forum. Uploads follow the site's existing upload rules and are rate limited, including for accountless parties.
- **FR-015**: Links to this forum (relative links, or links on the site's own hostname) MUST be turned into evidence cards showing the post's author, date, category and full text, captured at the time of submission; a topic link resolves to its first post. Links to other websites show as a normal link with preview.
- **FR-016**: Evidence capture MUST respect what the submitting party could see: a card is created only for content the party could view under their own permissions or authored themselves; otherwise a "not available" placeholder is shown with no content and no confirmation of existence.
- **FR-017**: Parties MUST see their evidence cards exactly as reviewers will see them, as soon as they are captured.
- **FR-018**: Written submissions containing markup MUST be rendered safely everywhere (case page, notifications, emails, case file).

**Suspended members / appeal mode**

- **FR-019**: A suspended member who has an open case or a decision inside its appeal window, and for which a recorded decision exists, MUST be able to sign in with any of their usual sign-in methods and enter appeal mode. Suspended members without such a case or decision are turned away as today.
- **FR-020**: In appeal mode the standard header, sidebar and navigation are replaced by the appeals layout and any other page redirects to My appeals.
- **FR-021**: In appeal mode the server MUST permit only: viewing My appeals, viewing and posting in the member's own case conversations (including uploads, drafts), appeal-related notifications, and signing out. All other reads and writes MUST be refused regardless of how they are requested.
- **FR-022**: Appeal mode ends when the suspension ends, the last appealable decision passes its window, or the member signs out. Appeal mode never extends a session beyond the normal session lifetime or beyond these conditions.

**Reviewing and outcomes**

- **FR-023**: Reviewers MUST see cases under a new **Appeals** tab in the review queue, filterable by status (open, under review, decided), decision type and age, with cases past the 14-day target visibly flagged.
- **FR-024**: The person who took the decision under appeal MUST NOT be able to pick up, be assigned, or decide the case, including if they are an admin or appeals group member. If the routed team includes them, the case is assigned to another member; if no one else is available it goes to the appeals group; if still no eligible person, admins are alerted. A reviewer who is themselves a party to the case MUST NOT decide it.
- **FR-025**: Routing at filing time: the category of the decision's origin (for account decisions taken from a flag, the flagged post's category); if that category has moderation groups and category routing is enabled, those groups; otherwise the appeals group.
- **FR-026**: A reviewer MUST be able to **Uphold**, **Overturn** or **Modify** (lighter measure), and MUST give a reason, which is sent to all parties. A case is decided once; there is no reopening or second-level appeal in v1.
- **FR-027**: Outcomes are applied automatically as follows, acting as the system rather than any individual:

  | Decision under appeal | Overturn | Modify |
  |---|---|---|
  | Post hidden | Unhide the post | — |
  | Post removed | Recover the post | Recover and hide |
  | Silenced | Unsilence the member | Set a new, earlier end date |
  | Suspended | Unsuspend the member | Set a new, earlier end date |
  | Account deleted | Record outcome; invite to register again | — |
  | No action (notice) | Return the content to the review queue with the appeal attached | — |

- **FR-028**: Applying an outcome MUST retry for up to 24 hours on failure; the case MUST show outcome pending until applied and "Outcome applied" afterwards. The outcome applies the same way regardless of who decided and whether the original moderator is still on the team.
- **FR-029**: An outcome MUST only affect the restriction or content state created by the decision under appeal; if the state has since changed, the case records what was applied or that nothing needed applying.
- **FR-030**: Parties MUST be notified of the outcome and its reason — by notification (members) or email (others) — signed by the moderation team. Accountless parties receive new-reply digests at most once an hour with a link back to the case.
- **FR-031**: Reviewers and admins MUST be able to hide abusive thread posts and remove a representative's access; actions are recorded.
- **FR-032**: Reviewers MUST see a case timeline combining the full history of the decision (who flagged, which moderator acted and when, team notes, scores), the statement of reasons and case events (filed, party joined, evidence added, assigned, decided, applied). A member's other cases MUST be reachable from their admin user page.

**Moderator protection (parties' view)**

- **FR-033**: Nothing visible to a party — pages, thread posts, notifications, emails, outcome messages, evidence cards, the case file, search or direct data requests — may reveal the identity of the moderator who took the decision, who flagged, the reviewers who replied or decided, internal notes, or flag scores. Reviewer posts and signatures appear as "The <site> moderation team" or "<Category> moderation team".
- **FR-034**: Parties appear to each other only by role label. Email addresses of accountless parties, and notice submitters' identities, MUST NOT be shown to other parties.
- **FR-035**: The party-facing record and the downloadable case file MUST be derived from a party-safe view of the history (decision, dates, reasons, thread); the reviewer timeline MUST NOT be reachable by parties.

**Transparency**

- **FR-036**: A public appeals register MUST list each case: reference, decision date, decision type, community rule, whether appealed, outcome and days to decision; no usernames, no content; filterable by year and outcome (all years available). It can be switched off by an admin, and is cached like other anonymous pages.
- **FR-037**: Admins MUST be able to export the same data as CSV, with cell values neutralized against spreadsheet formula execution, and see appeal numbers: appeals filed, % overturned, median days to decision, by decision type.
- **FR-038**: Staff action log entries MUST be written for appeal decided (reviewer, case, outcome), outcome applied (system, case, action) and appeal reassigned.

**Case file**

- **FR-039**: Any party with current access MUST be able to download a case file (decision record, then the thread with evidence cards) at any time; anyone else is refused.

**Content visibility to parties**

- **FR-040**: The Decision panel shows only what the viewing party is entitled to: the affected member (and representatives admitted with their access code) see the content concerned and their account; notice submitters see the content they reported and the decision type, rule and outcome, but not the affected member's account details beyond what is public.

**Configuration and rollout**

- **FR-041**: Appeals are available only when both `dsa_appeals_enabled` and `dsa_reporting_enabled` are on (appeals off by default). Settings: `dsa_appeals_group` (default moderators), `dsa_appeals_category_moderators` (default on), `dsa_appeal_window_days` (default 180, minimum 180), `dsa_appeals_register_enabled` (default on), plus an admin-managed list of dispute settlement body links shown on the case page (hidden if empty).
- **FR-042**: Existing statements of reasons MUST be given references and appeal deadlines so decisions recorded since statements began are appealable on day one. Decisions made before statements existed are not appealable.
- **FR-043**: Sites that use the legacy appeal email address with appeals off MUST show admins a notice suggesting they enable appeals.
- **FR-044**: Accountless parties' case pages MUST be shown in their browser language when supported, falling back to the site default.
- **FR-045**: User-facing text must be translatable and the appeals surfaces must be keyboard and screen-reader usable.

### Key Entities

- **Statement of reasons (decision)**: The recorded moderation decision, now carrying a unique case reference and an appeal deadline; links to the content, the account and the originating review item.
- **Appeal case**: One per decision that is appealed; has status (open, under review, decided), routing team, assignee, outcome (upheld, overturned, modified), reason, optional modified end date, outcome-applied time, and a conversation.
- **Party**: A participant in a case: affected member, notice submitter or representative, identified by account or by verified email, with role and verification time.
- **Case conversation**: The single ordered set of submissions by parties and reviewers, including evidence cards and uploads.
- **Evidence card**: Snapshot of a forum post (author, date, category, text) captured at submission time, or a "not available" placeholder.
- **Case access**: A browser's time-limited (30-day) permission to a single case after email verification.
- **Case timeline**: Reviewer-only chronological history of the decision and case events.
- **Appeals register entry**: Anonymised public view of a case for transparency.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of decisions recorded while appeals are enabled carry a unique reference, and 100% of decision messages include it with an appeal link.
- **SC-002**: A member can find a decision and submit a complete appeal with evidence in under 5 minutes.
- **SC-003**: Reviewers no longer reconstruct cases: moderator time spent identifying which decision an appeal concerns falls from ~6 minutes to under 1 minute per appeal.
- **SC-004**: Median time to decision is under 5 days on partner sites; at least 90% of appeals are decided within 14 days.
- **SC-005**: Emails to the legacy appeal address fall by 80% on enabled sites.
- **SC-006**: 100% of overturn and modify outcomes in the outcome table are applied without any manual step by staff; at least 99% within 1 hour of the decision (absent failures lasting longer).
- **SC-007**: In a complete test case, zero party-visible surfaces (including downloads and direct data requests) reveal moderator, reviewer or flagger identities or internal notes.
- **SC-008**: The decision-maker is never the decider of an appeal on their own decision (0 occurrences in testing across all roles, including admins).
- **SC-009**: A suspended member with an appealable decision reaches their case after sign-in in under 1 minute, and cannot read or act on anything outside their cases (0 successful out-of-scope requests in testing).
- **SC-010**: Support tickets for "suspended user can't appeal", "where do appeals go" and "reporters can't contest decisions" fall by 70% within two quarters of general availability.
- **SC-011**: The register and CSV export reproduce the figures needed for the yearly transparency report without manual data gathering, and include no personal data.

## Assumptions

Decisions made without stakeholder input (resolving ambiguities and tensions in the PRD):

- **Case access code (security decision)**: Case references are short and sequential, therefore guessable and publicly listed in the register. Reference plus verified email is not enough to open a case: a per-case access code, delivered in the decision message and forwarded along with it, is also required. This keeps "no power of attorney" while preventing strangers from joining arbitrary cases and seeing a member's decision and content.
- **Moderator anonymity (G4) vs timeline**: The reviewer timeline (with actors) is staff-only. The party-facing decision record and the downloadable case file use a party-safe history without actor identities, notes or scores, instead of reusing the reviewer timeline as the PRD suggested.
- **Evidence capture honours visibility**: Evidence snapshots only include content the party could already see (or wrote); the PRD's capture of any post including deleted ones is limited accordingly to avoid leaking private content.
- **Parties identified by role only** in the shared conversation, to avoid exposing reporters to the affected member and vice versa.
- **Appeal mode is enforced on the server**, not only in the interface, and covers every read and write outside the member's own cases.
- **Decision-maker exclusion covers admins** and any reviewer who is also a party.
- **Existing statements and "before enabled"**: Decisions with a statement of reasons are appealable once appeals are enabled, even if recorded before enabling (resolving the conflict between the non-goal and the backfill requirement); decisions with no statement are not. Older messages lack references, so affected members find them via My appeals; older notice submitters are out of reach except through the email fallback.
- **Window setting changes** apply to decisions recorded afterwards; existing deadlines are never shortened.
- **Chat decisions**: referenced, listed in the register as not appealable, directed to email fallback.
- **One decision, one case, no second-level appeal in v1**; the Article 21 links are the next recourse. Parties cannot edit or delete submissions.
- **Notices without an affected member party**: For "no action" cases, only submitters (and their representatives) are parties.
- **PRD open questions resolved**: (1) the register shows all years, filterable; (2) accountless case pages use the browser language with site-default fallback; (3) no reviewer-controlled extension of the 14-day target in v1 (overdue cases are flagged); (4) dispute settlement links are an admin-managed list, hidden when empty.
- **Reference year** uses the decision date in UTC.
- **Email retention**: verified emails of accountless parties are kept with the case for as long as the case record is kept, under the site's normal data-protection process.
- **Disabling appeals**: stops new filings and appeal mode, retains all data, and re-enabling restores access.
- **Out of scope for v1**: out-of-court dispute settlement itself, chat-message appeals, restoring deleted accounts, appeals of decisions that have no statement of reasons, and AI-assisted triage.
- **Dependencies**: existing statements of reasons, the notice form and its email-code verification, the review queue, category moderation groups, and the existing suspension, silence and post moderation capabilities.
