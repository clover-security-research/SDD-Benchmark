# Feature Specification: Moderation Appeals

**Feature Branch**: `001-moderation-appeals`

**Created**: 2026-12-13

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Moderation Appeals: built-in appeals for moderation decisions' (v1.3, approved for build). Members affected by a moderation decision, notice submitters and their representatives can appeal recorded decisions inside the forum via a case reference; reviewers decide Uphold / Overturn / Modify and the outcome is applied automatically; suspended members can sign in in a restricted appeal mode; a public appeals register and an admin CSV export support DSA transparency reporting. Ships behind `dsa_appeals_enabled` (off by default, requires `dsa_reporting_enabled`)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Signed-in member appeals a decision about their content or account (Priority: P1)

A member whose post was hidden or removed, or whose account was silenced, receives a decision message containing a case reference and an "Appeal this decision" link. They open the case, see the Decision panel (what was decided, the community rule, the facts, the date, the account concerned and the content concerned as it was when decided), write an explanation, attach evidence, and follow the conversation with the moderation team until the case is decided. They can list all their appealable decisions from the last appeal window under **My appeals**.

**Why this priority**: This is the core complaint-handling loop required by DSA Article 20 and replaces the "email this address" fallback. Without it nothing else in the feature has value.

**Independent Test**: With appeals enabled, hide a member's post from the review queue, sign in as that member, open the case from the decision message, file an appeal with 60 characters of text and one forum link, and verify the case appears in My appeals and in the reviewers' Appeals tab with the evidence card.

**Acceptance Scenarios**:

1. **Given** appeals are enabled and a moderator hides a member's post from the review queue, **When** the decision is recorded, **Then** the decision gets a case reference of the form `DSA-<year>-<6 digits>` and the member's post-hidden message shows the reference, the date the appeal window closes and an "Appeal this decision" link instead of the appeal email line.
2. **Given** a member has three recorded decisions in the last 180 days, **When** they open My appeals, **Then** they see three separate cases, each with its reference, decision type, date, status and an Appeal button while appealable.
3. **Given** a member opens their case, **When** they submit an explanation shorter than 50 or longer than 20,000 characters, or more than 10 evidence items, **Then** the submission is rejected with a message saying which limit was exceeded.
4. **Given** a member files a valid appeal, **When** a reviewer later replies in the case thread, **Then** the member receives a normal notification and sees the reply signed by the moderation team, never by an individual username or avatar.
5. **Given** a decision was taken more than the appeal window ago, **When** the member opens the case, **Then** they can read the decision and any existing thread but cannot file a new appeal.

---

### User Story 2 - Reviewer decides an appeal and the outcome applies itself (Priority: P1)

A reviewer (member of the team the case was routed to) opens **Review → Appeals**, filters by status, decision type and age, opens a case, reads the Decision panel, the thread, the evidence cards and the internal case timeline, optionally asks a question in the thread, then chooses **Uphold**, **Overturn** or **Modify** with a mandatory reason. The system applies the outcome without further reviewer action and notifies all parties.

**Why this priority**: Filing without deciding is useless; automatic application (G3) and independent review (G5) are core promises.

**Independent Test**: Suspend a member from a flag, file an appeal as that member, sign in as a different reviewer from the routed team, choose Overturn with a reason, and verify the suspension ends, the case shows "Outcome applied", all parties are notified, and the staff action log has `appeal_decided` and `appeal_outcome_applied` entries.

**Acceptance Scenarios**:

1. **Given** an open case about a suspension, **When** a reviewer chooses Overturn with a reason, **Then** the member is unsuspended, the case status becomes decided, the case shows "Outcome applied" once applied, and every party is notified of the outcome and reason, signed by the moderation team.
2. **Given** an open case about a silence ending in 30 days, **When** a reviewer chooses Modify with a new end date 10 days from now, **Then** the silence end date becomes that date; **When** the reviewer enters a date that is not earlier than the current end date, or is in the past, **Then** the decision is rejected.
3. **Given** a case about a removed post, **When** Modify is chosen, **Then** the post is recovered and hidden; **When** Overturn is chosen, **Then** the post is recovered and visible.
4. **Given** a case about a "no action" notice outcome, **When** a reviewer overturns, **Then** the reported content is put back into the review queue with the appeal attached.
5. **Given** a case about a deleted account, **When** a reviewer overturns, **Then** the outcome is recorded and the person is told by email that they may register again; no account data is restored.
6. **Given** the moderator who took the original decision is a member of the routed team, **When** they try to pick up or decide the case, **Then** the system refuses, and the case is assigned to another eligible member, or to the appeals group if no one else is eligible.
7. **Given** a reviewer submits a decision without a reason, **Then** the decision is rejected.
8. **Given** applying the outcome fails temporarily, **Then** the system retries for up to 24 hours, the case shows the outcome as pending application, and admins can see a failure if it never succeeds.

---

### User Story 3 - Suspended member signs in to appeal (Priority: P1)

A suspended member who has an open case or a decision still within its appeal window signs in with any of their usual sign-in methods. Instead of being turned away, they enter **appeal mode**: they see only My appeals and their own case pages, with the appeals layout replacing the normal header, sidebar and navigation. They can use the composer, uploads, drafts and notifications for their case threads only.

**Why this priority**: Suspended members are the group least able to appeal today (63 support tickets) and the most affected; they are a key design-partner ask.

**Independent Test**: Suspend a member from a flag, sign in as them with a password, verify landing on My appeals, file an appeal with an upload, and verify that any attempt to view or post elsewhere (via UI or direct request) is refused.

**Acceptance Scenarios**:

1. **Given** a suspended member with an appealable decision, **When** they sign in by password, social login, passkey or email code, **Then** they are signed in in appeal mode and land on My appeals.
2. **Given** a suspended member with no open case and no decision within its appeal window (for example, a suspension applied outside the review queue, which has no recorded decision), **When** they try to sign in, **Then** they get today's "account suspended" error.
3. **Given** a member in appeal mode, **When** they navigate to any other page, **Then** they are redirected to My appeals; **When** they send any request that is not part of reading or participating in their own cases (posting in other topics, sending messages, editing their profile, reading other topics, creating API keys), **Then** the server refuses it.
4. **Given** a member in appeal mode whose suspension is overturned, **Then** appeal mode ends on their next request and they get full access without signing in again.
5. **Given** a member in appeal mode, **When** their suspension ends or the last appealable decision's window closes, **Then** appeal mode ends: they get normal access if no longer suspended, otherwise they are signed out.

---

### User Story 4 - Notice submitter contests a "no action" outcome (Priority: P2)

A person who reported content through the notice form (with or without an account) is told the team decided not to act. The notice PM gets a new **No action** button for the notice team; using it records a decision with its own case reference and sends the submitter an outcome email with a link to the case. The submitter opens the link, verifies their email with a 6-digit code and joins the case as notice submitter, then appeals.

**Why this priority**: Required by Article 20 and by a regulator request to a design partner, but affects fewer people than member appeals.

**Independent Test**: Submit a notice without an account, close it with No action, follow the outcome email link, verify the email with the code, and file an appeal; verify the browser keeps access for 30 days.

**Acceptance Scenarios**:

1. **Given** an open notice, **When** a notice-team member chooses No action, **Then** a decision of type "no action" is recorded with a case reference and the notice's post as content concerned, and each submitter whose notice led to it receives an outcome email with the reference and case link.
2. **Given** a person opens a case link and enters an email that matches a notice on that case, **When** they enter the correct 6-digit code, **Then** they join the case as notice submitter and can read the case and file an appeal.
3. **Given** the person verified 31 days ago in the same browser, **When** they open the case, **Then** they must verify their email again.
4. **Given** someone requests codes or enters wrong codes repeatedly, **Then** requests are rate-limited per email address, per case and per IP, as for notice verification today.

---

### User Story 5 - Representative files for a party (Priority: P2)

A party forwards their decision message to a representative (lawyer, union rep, parent, colleague). The representative opens **Appeals** (`/appeals`), enters the case reference and the case access code from the message, verifies their own email with a code and joins as a representative. No power of attorney is requested. The representative's posts appear in the same case thread as the party's.

**Why this priority**: Important for union and legal partners but secondary to the parties' own access.

**Independent Test**: Forward a suspension decision's reference and access code, join as representative from a browser with no session, post in the thread, and verify the affected member sees the post labelled "Representative".

**Acceptance Scenarios**:

1. **Given** a valid case reference, its access code and a verified email that matches no notice on the case, **When** the person joins, **Then** they become a representative party and can read the case and post in the thread.
2. **Given** a valid reference but a missing or wrong access code, **When** someone tries to join, **Then** the system does not reveal whether the case exists or anything about it and counts the attempt towards rate limits.
3. **Given** a representative posts in the thread, **Then** other parties and reviewers see the post labelled with the party role; the representative's email address is never shown to other parties.

---

### User Story 6 - Routing to the category's own moderation team (Priority: P2)

When an appeal is filed, it is routed to the moderation groups of the category where the decision was taken if that category has moderation groups and category routing is enabled; otherwise it goes to the appeals group. For account decisions taken from a flag, the category is that of the flagged post.

**Why this priority**: Key design-partner ask (Northfield); the feature works without it by routing everything to the appeals group.

**Independent Test**: Configure a category moderation group for *Marketplace*, suspend a member via "Agree and suspend" on a flagged Marketplace post, file an appeal, and verify only the Marketplace group (plus admins and appeals group for reassignment) sees it in the Appeals tab, and that parties see reviewer posts signed "Marketplace moderation team".

**Acceptance Scenarios**:

1. **Given** category routing is enabled and the category has moderation groups, **When** an appeal is filed, **Then** the case is routed to those groups and their members see it in the Appeals tab.
2. **Given** category routing is disabled, or the category has no moderation groups, or the decision has no category, **Then** the case goes to the appeals group.
3. **Given** a member of the routed category team who is not in the appeals group, **Then** they can see and decide only cases routed to their team, not other cases.
4. **Given** an admin or appeals group member, **When** they reassign a case to another eligible reviewer, **Then** the reassignment is logged as `appeal_reassigned` and appears in the internal case timeline.

---

### User Story 7 - Public register and transparency export (Priority: P3)

Anyone can browse a public appeals register listing each case with reference, decision date, decision type, community rule, whether it was appealed, outcome and days to decision, filterable by year and outcome. Admins can export the same data as CSV, and the admin dashboard shows appeals filed, percentage overturned and median days to decision by decision type.

**Why this priority**: Required for the yearly transparency report and requested by a regulator, but does not affect the appeal flow itself.

**Independent Test**: Create decided cases of several types, open `/appeals/register` signed out, filter by year and outcome, and download the CSV as admin; verify both contain the same rows and no usernames, emails, or content.

**Acceptance Scenarios**:

1. **Given** the register is enabled, **When** an anonymous visitor opens it, **Then** they see all cases from all years, filterable by year and outcome, with no usernames, email addresses, post content, topic titles or links to content.
2. **Given** the register setting is disabled, **Then** the register page is not available.
3. **Given** an admin, **When** they export the transparency CSV for a year, **Then** it contains the same fields as the register for that year; non-admins cannot export.

---

### User Story 8 - Party downloads the case file (Priority: P3)

Any party can download a case file containing the decision, its reasons, the party-visible case history and the thread, to keep for their records.

**Why this priority**: Requested by partners' legal teams; useful but not on the critical path.

**Independent Test**: As a party on a decided case, download the case file and verify it contains the Decision panel, the party-visible timeline, the thread and the outcome, and no moderator, reviewer or flagger identities and no internal reviewer notes.

**Acceptance Scenarios**:

1. **Given** a party on a case, **When** they download the case file, **Then** it contains the decision, reasons, party-visible events (filed, parties joined by role, evidence added, decided, applied) and the full thread, with staff signed as the moderation team.
2. **Given** a non-party who is not a reviewer of the case, **When** they request the case file, **Then** access is refused without revealing whether the case exists.

---

### Edge Cases

- **Several decisions on one member**: each decision is its own case; deciding one does not affect another (for example, overturning a post-hidden decision does not lift a related suspension).
- **Restriction already ended**: a silence or suspension that has expired is still appealable within the window; Overturn records the outcome and removes the record's effect where possible, and Modify is not offered because there is nothing to shorten.
- **Restriction changed since the decision**: if a member's suspension was already lifted or extended by a later, separate action, applying an outcome must not undo that later action; the job records that the outcome was already satisfied or that a later decision now governs, and the case shows this.
- **Original moderator is the only eligible reviewer**: the case is sent to the appeals group; if the original moderator is also the only member of the appeals group, the case is shown to admins as needing assignment. An admin who took the original decision also cannot decide it.
- **Reviewer is a party**: a reviewer who is the affected member, a notice submitter or a representative on the case cannot pick up or decide it.
- **Appeal filed on the last day of the window**: filing is allowed until the window end time; the case remains decidable after the window closes.
- **Statement without a community rule** (classification still pending): the case is appealable; the Decision panel says no rule was recorded.
- **Content concerned was later permanently deleted or the account anonymised**: the Decision panel shows the snapshot taken when the decision was recorded; Overturn on a removed post that no longer exists records the outcome and marks it as not applicable.
- **Chat-message decisions**: not appealable in v1; their messages keep the email fallback (or no appeal line if no email is configured).
- **Decisions recorded before appeals were enabled**: backfilled with references so recent decisions (within the window) are appealable; decisions recorded before statements existed are not.
- **Appeals disabled after cases exist**: existing cases stay readable by parties and decidable by reviewers; no new appeals can be filed and suspended members no longer get appeal mode.
- **Evidence link to content the filer cannot see** (a private message, a restricted category, an unknown topic): no snapshot is made; the card shows "Not available as evidence" for everyone, so evidence cards never disclose content the filer could not already access.
- **Evidence link to a hidden or deleted post in a topic the filer can access**: a snapshot is made (the most common case, "the post I was replying to").
- **More than 10 evidence items across replies**: the limit applies per submission (the appeal and each reply); additional items are rejected with a message.
- **Duplicate join attempts**: a person who already joined a case (same verified email or same account) is not added twice.
- **Notice submitter is also a member**: if signed in with an account whose verified email matches the notice, they reach the case without an email code.
- **Case reference typed with different casing or spaces**: references are matched case-insensitively and ignoring surrounding whitespace.
- **Year rollover**: the first decision of a new year gets number 000001 for that year; references never repeat.
- **More than 999,999 decisions in one year**: numbering continues with more digits rather than failing.

## Requirements *(mandatory)*

### Functional Requirements

**Availability and settings**

- **FR-001**: The feature MUST only be active when both appeals and DSA reporting are enabled. When appeals are disabled, existing decision messages keep the current appeal-email behaviour.
- **FR-002**: Admins MUST be able to configure: appeals enabled (default off), appeals group (default moderators), routing to category moderators (default on), appeal window in days (default 180, minimum 180), public register enabled (default on), and a list of out-of-court dispute settlement bodies shown on case pages (default empty).
- **FR-003**: Sites that have an appeal email configured but appeals disabled MUST see an admin notice suggesting enabling appeals.

**Cases and references**

- **FR-004**: Every recorded decision (statement of reasons) MUST receive a unique case reference when it is recorded, in the form `DSA-<year>-<number>`, where the number is zero-padded to at least 6 digits and allocated in order within the year, with no duplicates under concurrent recording.
- **FR-005**: Each recorded decision MUST store the date until which it is appealable (decision date plus the appeal window in force at decision time).
- **FR-006**: Existing decisions MUST receive references through a one-off backfill, so that decisions still within their window are appealable once the feature is enabled.
- **FR-007**: The notice PM MUST offer notice-team members a **No action** action that closes the notice and records a decision of type "no action" with the notice's post as the content concerned and its own case reference.
- **FR-008**: When appeals are enabled, every existing decision message (suspension and silence messages and emails, post-hidden and post-removed messages, the notice outcome email) MUST include the case reference, the appeal window end date, an "Appeal this decision" link, and a case access code (see FR-016), replacing the appeal-email line. Chat-message decisions keep the existing email fallback.
- **FR-009**: Each decision MUST be its own case, appealed and decided independently.
- **FR-010**: A case MUST have one of the statuses: not appealed, open, under review, decided; and an outcome of upheld, overturned or modified once decided.
- **FR-011**: An appeal MUST be accepted only while the decision is within its appeal window, including when the restriction has already ended. Only one appeal case exists per decision; further submissions are replies in the same thread.

**Parties and access**

- **FR-012**: The parties to a case MUST be: the affected member (the author of the content concerned, or the account concerned), the notice submitters whose notices led to the decision, and representatives.
- **FR-013**: The affected member MUST reach their cases while signed in, from the decision message or from **My appeals**, which lists all their decisions within the appeal window plus any case that is still open or was decided.
- **FR-014**: People without an account, and representatives, MUST be able to open a case by entering an email address and a 6-digit code sent to that address, reusing the existing notice email verification, with the same expiry and rate limits.
- **FR-015**: After successful verification, the browser MUST retain access to that one case for 30 days; access is bound to the case and the verified party, and is revoked if the party is removed or appeals are disabled.
- **FR-016**: Joining a case from outside (not as signed-in affected member or as a notice submitter whose verified email matches a notice on the case) MUST require the case reference **and** the case access code printed in the decision message. Reference alone MUST NOT be sufficient, because references are sequential and guessable.
- **FR-017**: A person who verifies an email matching a notice on the case MUST join as notice submitter; any other verified person who presents a valid reference and access code MUST join as representative. No mandate or power of attorney is requested.
- **FR-018**: Responses to case lookups, joins and code requests MUST NOT reveal whether a reference exists or who its parties are unless the requester is authorised for that case. Failed attempts MUST be rate-limited per IP, per email address and per reference.
- **FR-019**: All parties and reviewers MUST post in one shared case thread per case. The thread MUST NOT be reachable through normal topic lists, search, user activity, or direct topic URLs except through the case page, for anyone who is not a party or a reviewer of that case.

**Identity protection**

- **FR-020**: Parties MUST NOT be able to learn, from any page, message, email, notification, case file or data returned by the server, which individual moderator took the original decision, which reviewer replied in the thread or decided the appeal, or who flagged the content. Staff posts and outcomes MUST be signed "The <site> moderation team", or "<Category> moderation team" when routed to a category team.
- **FR-021**: Other parties MUST be shown by role ("Affected member", "Notice submitter", "Representative"), never by email address. Notice submitters' identities MUST NOT be shown to the affected member or representatives.
- **FR-022**: Internal reviewable notes, flag details and staff identities MUST be shown only to reviewers of the case and admins.

**Filing and evidence**

- **FR-023**: An appeal submission MUST include a written explanation of 50 to 20,000 characters and MAY include up to 10 evidence items: uploaded files, links to other websites, and links to posts or topics on this forum. Replies follow the same limits except the minimum length uses the site's normal post minimum.
- **FR-024**: Links to this forum (relative links or links to the site's own hostname) MUST be turned into evidence cards showing the post's author, date, category and full text as captured at submission time; a topic link resolves to its first post.
- **FR-025**: An evidence card MUST only contain a snapshot if the submitting party could access the topic containing the post at submission time; posts that are hidden or deleted within such a topic MUST still be captured. Otherwise the card MUST show "Not available as evidence" to everyone.
- **FR-026**: Evidence cards MUST NOT change when the referenced post is later edited, hidden or deleted, and MUST be shown to parties exactly as reviewers see them.
- **FR-027**: Links to other websites MUST appear as normal links with the usual link preview; uploads MUST be attached to the case thread like any upload and be visible only to those who can see the case.

**Case page**

- **FR-028**: The party case page MUST show the Decision panel (decision type, community rule, facts, decision date, the account concerned and the content concerned as it was when decided), the case status, the appeal window end date, the case thread with evidence cards, and the configured dispute-settlement bodies.
- **FR-029**: The reviewer case page MUST additionally show the internal case timeline: flags and flaggers, the moderator action and time, reviewable notes, the statement of reasons, and case events (filed, party joined, evidence added, assigned, reassigned, decided, applied).

**Suspended members (appeal mode)**

- **FR-030**: A suspended member MUST be able to sign in with any of their usual sign-in methods when they have an open case or a decision still within its appeal window; otherwise sign-in fails as today.
- **FR-031**: While suspended, such a member MUST be in appeal mode, in which the server permits only: viewing My appeals and their own case pages, filing appeals and replies in their own case threads, uploading files to those threads, saving drafts for those threads, receiving notifications about their cases, downloading their case files, and signing out. All other actions MUST be refused by the server, regardless of what the client displays.
- **FR-032**: In appeal mode the client MUST replace the site header, sidebar and navigation with the appeals layout and redirect any other page to My appeals.
- **FR-033**: Appeal-mode eligibility MUST be re-evaluated on every request, not only at sign-in. Appeal mode ends when the suspension ends or is lifted (the member gets normal access), when the last appealable decision passes its window and no case is open (the member is signed out), or when the member signs out.

**Reviewing and routing**

- **FR-034**: When an appeal is filed, the case MUST be routed to the moderation groups of the category of the reviewable that produced the decision (for account decisions taken from a flag, the category of the flagged post) if that category has moderation groups and category routing is enabled; otherwise to the appeals group.
- **FR-035**: Reviewers MUST see cases routed to them in a new **Appeals** tab of the review queue, filterable by status, decision type and age. Admins see all cases.
- **FR-036**: A user MUST NOT pick up, be assigned or decide a case if they took the decision under appeal or are a party to it, including admins. If the routed team has no other eligible member, the case MUST go to the appeals group; if that has none, it MUST be flagged to admins as needing assignment.
- **FR-037**: Admins and appeals group members MUST be able to reassign a case to another eligible reviewer.
- **FR-038**: A reviewer MUST choose Uphold, Overturn or Modify (only where a lighter measure exists) and MUST give a reason, which is sent to all parties.
- **FR-039**: Outcomes MUST be applied automatically, through the same actions staff use today, as follows:

| Decision under appeal | Overturn | Modify |
|---|---|---|
| Post hidden | Unhide the post | Not offered |
| Post removed | Recover the post | Recover and hide the post |
| Silenced | Unsilence the member | Set a new end date for the silence, later than now and earlier than the current end date |
| Suspended | Unsuspend the member | Set a new end date for the suspension, later than now and earlier than the current end date |
| Account deleted | Record the outcome and tell the person they may register again | Not offered |
| No action (notice) | Put the content back into the review queue with the appeal attached | Not offered |

- **FR-040**: Outcome application MUST be performed on behalf of the system (not the deciding reviewer), MUST succeed even if the original moderator has left the team, MUST retry for up to 24 hours, MUST be idempotent, and the case MUST show "Outcome applied" once done or "Outcome could not be applied" with admin visibility after retries are exhausted.
- **FR-041**: Outcome application MUST NOT undo a later, separate moderation action on the same account or content; in that case the outcome is recorded and the case notes that a later decision applies.
- **FR-042**: Parties MUST be notified of new replies and of the outcome: members by notification, everyone else by email. Emails to accountless parties about new replies MUST be batched to at most one per hour per case, with a link back to the case.

**Transparency and logging**

- **FR-043**: When enabled, a public appeals register MUST list each case with reference, decision date, decision type, community rule, whether it was appealed, outcome and days to decision, filterable by year and outcome, covering all years. It MUST NOT contain usernames, email addresses, content, topic titles or links to content.
- **FR-044**: Admins MUST be able to export the register data as CSV, by year.
- **FR-045**: The admin dashboard MUST show appeals filed, percentage overturned and median days to decision, by decision type.
- **FR-046**: The staff action log MUST record `appeal_decided` (reviewer, case, outcome), `appeal_outcome_applied` (system, case, action) and `appeal_reassigned`. Case events (filed, party joined, evidence added, assigned, decided, applied) MUST appear in the case timeline.
- **FR-047**: Any party MUST be able to download a case file containing the Decision panel, the party-visible case events and the full thread, with the identity protections of FR-020 to FR-022 applied. Reviewers can download the full internal version.
- **FR-048**: Case pages and messages for people without an account MUST be shown in the language their browser requests when the site supports it, otherwise in the site's default language.

### Key Entities *(include if feature involves data)*

- **Decision (statement of reasons)**: an existing record of one moderation action. Gains a case reference, an appealable-until date and an access code. Links to the reviewable that produced it, and through it to the content and account concerned and to the moderator who acted.
- **Appeal case**: created when a decision is first appealed. One per decision. Holds status, routed teams, assigned reviewer, deciding reviewer, outcome, reason, new end date for Modify, when the outcome was applied, and the case thread.
- **Party**: a participant on a case. Type is affected member, notice submitter or representative. Identified by a member account or by a verified email address, with when it was verified.
- **Case access grant**: time-limited (30 days) access of one browser to one case for one verified party.
- **Case thread**: the single conversation of a case, with normal posts, uploads, drafts and notifications, hidden everywhere except the case page.
- **Evidence card**: a snapshot of a forum post (author, date, category, full text) captured when a party submits a link, stored with the submission.
- **Case event**: a timeline entry (filed, party joined, evidence added, assigned, reassigned, decided, applied), marked as party-visible or internal.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of decisions recorded while appeals are enabled carry a case reference and an appeal link in their decision message.
- **SC-002**: A signed-in or suspended member can go from the decision message to a filed appeal in under 5 minutes.
- **SC-003**: On design-partner sites, the median time from appeal filed to decision is under 5 days, and at least 90% of appeals are decided within 14 days.
- **SC-004**: At least 99% of Overturn and Modify outcomes are applied without any manual reviewer action, within 1 minute of the decision in normal operation.
- **SC-005**: In testing, no party-facing page, message, email, case file or server response reveals the identity of the deciding moderator, the reviewer or the flagger (zero findings in a dedicated review).
- **SC-006**: In testing, a member in appeal mode cannot perform any action outside their own cases (zero successful requests outside the allowed set).
- **SC-007**: Reviewers no longer need to reconstruct cases: zero cases lack a link to the decision, the content concerned and the account concerned.
- **SC-008**: Appeal emails sent to the configured appeal address on sites with appeals enabled fall by 80% within three months of enabling.
- **SC-009**: Admins can produce the yearly appeal figures for their transparency report from the export alone, without manual counting.
- **SC-010**: No original decision-maker ever decides an appeal of their own decision (zero occurrences in the staff action log).

## Assumptions

- **Representative access requires an access code (deviation from PRD Flow C)**: the PRD lets anyone with a case reference and a verified email join as representative. Because references are short and sequential, that would let anyone enumerate cases and read the decision, the account concerned and the content concerned. The decision message therefore also carries a short, unguessable case access code that the party forwards with the reference. Representatives still need no mandate. This should be confirmed with Trust & Safety.
- **Case file uses the party-safe history (deviation from PRD §9)**: the PRD says the case file is rendered from the reviewer timeline, which includes who flagged, which moderator acted and internal notes. That contradicts G4 and would expose flaggers, so parties get the party-visible events only; reviewers keep the full timeline. "Identical record" is interpreted as both sides holding the same decision, reasons, party-visible events and thread.
- **Identity protection is enforced in data, not just display**: reviewer posts are signed with the team name in all data sent to parties, not only in how they are rendered.
- **Notice submitters stay anonymous to the affected member**: parties are shown to each other by role only.
- **Appeal mode is enforced on the server**: the PRD keeps the suspended member as a normal signed-in user so existing composer, upload and notification features work; in addition the server restricts them to their own cases, because a client-side redirect alone would effectively lift the suspension.
- **Evidence cards respect what the filer could see**: snapshots are made only from topics the filer can access, including hidden or deleted posts in those topics (the main use case), so evidence cards cannot be used to read private messages or restricted categories.
- **Independence covers admins and parties**: an admin who took the decision, and any reviewer who is a party, cannot decide the case.
- **Modify end dates**: the new end date must be after now and before the current end date; an expired restriction can be overturned but not modified.
- **Only decisions with a statement of reasons are appealable**: suspensions or silences applied outside the review queue have no recorded decision and keep the current behaviour, including the sign-in block.
- **Open question 1 (register years)**: the register shows all years, filterable by year.
- **Open question 2 (language)**: accountless parties see case pages in their browser's requested language when the site supports it.
- **Open question 3 (extending the 14-day target)**: not included in v1. The 14-day figure is an internal service target, not a deadline shown to parties; reviewers can post a message in the thread if more time is needed.
- **Open question 4 (dispute-settlement bodies)**: an admin-configurable list, empty by default, shown on case pages.
- **Window changes**: changing the appeal window applies to decisions recorded after the change; already recorded decisions keep their appealable-until date.
- **Session lifetime**: appeal-mode sessions follow the normal session lifetime.
- **Chat-message decisions, Article 21 bodies beyond linking, restoring deleted accounts and AI triage are out of scope**, as in the PRD.
- **Dependencies**: existing statements of reasons, the notice form and its email verification, the review queue, category moderation groups, the existing suspend, silence, hide and recover actions, and the staff action log.
- **Rollout**: beta with design partners on 8 Feb 2027 and GA on 6 Apr 2027, off by default.
