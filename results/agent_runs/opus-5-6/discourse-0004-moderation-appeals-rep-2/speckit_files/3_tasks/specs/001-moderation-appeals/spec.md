# Feature Specification: Moderation Appeals

**Feature Branch**: `001-moderation-appeals`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "PRD — Moderation Appeals: built-in appeals for moderation decisions (v1.3, approved for build). Give every member affected by a moderation decision, and every person who reported content through the notice form, a way to appeal the decision inside Discourse, with case references, evidence, a shared case thread, independent review, automatic application of outcomes and a public appeals register. Ships in core, off by default, and requires DSA reporting."

> **Read first**: in several places the PRD conflicts with itself or with the site's existing permissions. This spec resolves each conflict and lists every departure from the PRD's wording under [Decisions that depart from the PRD](#decisions-that-depart-from-the-prd). Product, legal and engineering leads should review that list before planning.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Affected member appeals a decision (Priority: P1)

A member whose post was hidden or removed, or whose account was silenced, receives a decision message with a case reference, the appeal deadline and an "Appeal this decision" link. They open the case, see what was decided and why, write an appeal, attach evidence and follow the conversation until the case is decided.

**Why this priority**: This is the core of the feature and the legal obligation. Without it nothing else has value.

**Independent Test**: Hide a member's post from the review queue, follow the link in the resulting message as that member, file an appeal and confirm it is recorded against that exact decision.

**Acceptance Scenarios**:

1. **Given** appeals are enabled, **When** a moderator hides a member's post from the review queue, **Then** the member's message contains the case reference, the last day to appeal and a link to the case, and no longer contains the "email this address" line.
2. **Given** a member with three recorded decisions in the last 180 days, **When** they open My appeals, **Then** they see three separate cases, each with its own reference, deadline and status.
3. **Given** an appealable case, **When** the member opens it, **Then** the Decision panel shows the decision type, community rule, facts, date, account concerned and the content as it was when decided, and names no moderator or reporter.
4. **Given** an explanation of 49 characters or 11 evidence items, **When** the member submits, **Then** the appeal is refused with a clear message and their draft is kept.
5. **Given** a silence that has already expired but is still inside its window, **When** the member appeals, **Then** the appeal is accepted.
6. **Given** a currently silenced member, **When** they post in their own case thread, **Then** the post is accepted, and posting anywhere else is still refused.
7. **Given** a case whose window has passed with no appeal filed, **When** the member opens it, **Then** they can read it but cannot file.

---

### User Story 2 - Reviewer decides, and the outcome applies itself (Priority: P1)

A reviewer finds the case in the review queue's Appeals tab, reads the decision, thread, evidence and full history on one page, asks a question if needed, then chooses Uphold, Overturn or Modify with a reason. The system applies the outcome and informs the parties.

**Why this priority**: An appeal that nobody can decide does not meet the obligation. Together with Story 1 this is the minimum viable product.

**Independent Test**: File an appeal on a hidden post, decide "Overturn" as an eligible reviewer, and confirm that the post is visible again and the member is notified without further staff action.

**Acceptance Scenarios**:

1. **Given** an appeal about a post in a category with its own moderation team, **When** it is filed, **Then** it appears in that team's Appeals tab and any eligible member of the team can pick it up.
2. **Given** an appeal about a suspension, silence or account deletion, **When** it is filed, **Then** it goes to the appeals group, whatever category the flagged post was in.
3. **Given** the person who took the original decision, **When** they view the case, **Then** they cannot pick it up, be assigned it, reassign it or decide it, even if they are an admin.
4. **Given** a hidden-post case, **When** the reviewer overturns it, **Then** the post is visible again and all parties receive the reason, signed by the moderation team.
5. **Given** a silence with 20 days left, **When** the reviewer modifies it, **Then** they can only choose an end date earlier than the current one.
6. **Given** two eligible reviewers who submit different decisions at the same moment, **When** both are processed, **Then** exactly one decision is recorded and applied, and the other reviewer is told that the case is already decided.
7. **Given** a reviewer who has not entered a reason, **When** they confirm, **Then** the decision is refused.
8. **Given** a reviewer who has left the routed team since picking up the case, **When** they try to open or decide it, **Then** access is refused.

---

### User Story 3 - Suspended member signs in to appeal (Priority: P1)

A suspended member signs in with their usual method and lands on My appeals instead of an error. They can work on their cases and do nothing else on the site.

**Why this priority**: Suspended members are the largest group of appellants and have no route today ("suspended user can't appeal", 63 tickets).

**Independent Test**: Suspend a member from a flag, sign in as them, file an appeal, then confirm that every other part of the site refuses them, including when requests are sent directly instead of through the interface.

**Acceptance Scenarios**:

1. **Given** a suspended member with an appealable decision, **When** they sign in by password, social login, passkey or email code (with their second factor if they have one), **Then** they land on My appeals.
2. **Given** a member in appeal mode, **When** they go to any other page, **Then** they are sent back to My appeals.
3. **Given** a member in appeal mode, **When** a request for any capability outside their cases (reading topics, messaging, posting, liking, chat, changing their profile, creating access keys) is sent directly to the site, **Then** the site refuses it.
4. **Given** a suspended moderator or admin in appeal mode, **When** they use the site, **Then** they have no staff capability of any kind.
5. **Given** a suspended member with no open case and no decision inside its window, **When** they sign in, **Then** they see the usual suspended message.
6. **Given** a member in appeal mode, **When** their suspension is overturned, **Then** normal access returns without signing in again and they are notified.
7. **Given** an upheld decision, **When** the case closes, **Then** the member stays in appeal mode until the suspension ends or no case or window remains open.

---

### User Story 4 - Notice submitter contests a "no action" outcome (Priority: P2)

A person who reported content, with or without an account, is told that no action was taken and can appeal that outcome by verifying their email address.

**Why this priority**: It is a legal requirement that no current route meets, but it depends on the case and review flow of Stories 1 and 2.

**Independent Test**: Submit a notice without an account, close it as "No action", open the link in the outcome email, verify by code and file an appeal.

**Acceptance Scenarios**:

1. **Given** an open notice, **When** staff close it with "No action", **Then** a "no action" case is recorded and the submitter is emailed the reference, deadline and link.
2. **Given** that email, **When** the submitter opens the link and enters the address used on the notice and the 6-digit code, **Then** they enter the case as notice submitter.
3. **Given** a verified browser, **When** the submitter returns within 30 days, **Then** they get in without a new code; after 30 days they verify again.
4. **Given** a notice about content in a place the submitter could not read, **When** they open the case, **Then** the Decision panel shows the address they reported and their own explanation, not the content.
5. **Given** a "no action" case, **When** it is overturned, **Then** the reported content returns to the review queue with the appeal attached.
6. **Given** a "no action" case, **When** the author of the reported content opens My appeals, **Then** nothing shows that they were reported.

---

### User Story 5 - Representative acts for a party (Priority: P2)

A lawyer, union representative, parent or colleague joins a case using the decision message forwarded by the party, and writes in the case thread on their behalf. No signed mandate is requested.

**Why this priority**: This is Harbour Union's primary need and extends the access flow from Story 4.

**Independent Test**: Forward a decision message to another address, join from a fresh browser with the reference, the access code and a verified email, and post in the thread.

**Acceptance Scenarios**:

1. **Given** a forwarded decision message, **When** the representative follows its link, or types the reference and access code on the Appeals page, and verifies their email, **Then** they join as representative of the party whose message it was.
2. **Given** only a case reference, taken for example from the public register or guessed, **When** someone verifies an email that matches no notice on the case, **Then** they are refused and learn nothing about the case, including whether it exists.
3. **Given** a representative has joined, **When** it happens, **Then** the represented party is told and can see and remove the representative.
4. **Given** a removed representative, **When** they return with their existing browser access or old code, **Then** they are refused.

---

### User Story 6 - Evidence shows the reviewer what the party pointed at (Priority: P2)

Links to posts on the forum become evidence cards that preserve the post as it was when attached, so that later edits or deletions do not change the evidence.

**Why this priority**: It removes the reconstruction work that costs reviewers about six minutes per appeal, but appeals work without it.

**Independent Test**: Attach a link to a visible post, delete that post, and confirm that the card still shows the original text to the party and the reviewer.

**Acceptance Scenarios**:

1. **Given** a link to a post the party can read, **When** the appeal is filed, **Then** a card shows its author, date, category and full text to the party and the reviewer.
2. **Given** that post is later edited, hidden or deleted, **When** the card is viewed, **Then** it still shows the text as it was when filed.
3. **Given** a link to a private message, restricted category or already-moderated post that the party cannot read, **When** the card is created, **Then** the party sees only the link they entered and a neutral "content not available to you" notice, identical to the one for a post that does not exist.
4. **Given** the same link, **When** a reviewer who is permitted to read the post opens the case, **Then** they see the full card, marked as not visible to the parties.
5. **Given** a party attached a post that another party cannot read, **When** the other party views the thread, **Then** they see the neutral notice in place of the content.

---

### User Story 7 - Public register and transparency export (Priority: P3)

Anyone can browse a register of cases that contains no personal data, and admins can export the figures for the yearly transparency report.

**Why this priority**: Important to regulators, but it reports on cases that the earlier stories create.

**Independent Test**: With cases in several states, open the register signed out, filter by year and outcome, and compare it with the admin's CSV.

**Acceptance Scenarios**:

1. **Given** cases from two years, **When** a visitor filters by year and outcome, **Then** only matching cases are listed, with no username, content, party or reviewer.
2. **Given** a reference shown in the register, **When** a visitor uses it on the Appeals page, **Then** it does not grant access to the case.
3. **Given** an admin, **When** they export a year, **Then** the CSV holds the same cases and values as the register for that year.
4. **Given** a non-admin, **When** they request the export, **Then** it is refused.

---

### User Story 8 - Party keeps a copy of the case (Priority: P3)

A party downloads a case file with the decision, the history they are entitled to see, the thread and the outcome.

**Why this priority**: Legal teams want it, but the case page already shows the same information.

**Independent Test**: Download the file as each party type from a case with flags, internal notes and an assignment, and check it against the list of information that must never reach parties.

**Acceptance Scenarios**:

1. **Given** a case with flaggers, internal notes and assignments, **When** a party downloads the case file, **Then** it contains none of these and identifies staff only as the moderation team.
2. **Given** an evidence card that a party cannot read in full, **When** they download the file, **Then** it shows the same neutral notice as the case page.

---

### Edge Cases

**Overlapping restrictions**

- A member is suspended by decision A, then again by decision B. Overturning A must not end the suspension that B imposes.
- The restriction has already expired, been lifted or been shortened when the outcome applies. The outcome is recorded and nothing is re-imposed or lengthened.
- A hidden or removed post was later deleted by its author, or moderated again under another decision. Overturning the first decision does not undo the later action; the case records that there was nothing to apply.
- The post's topic or category no longer exists. The case is flagged for staff follow-up instead of silently failing.

**Access and identity**

- The account was deleted. The former member joins with the message sent to their old address and a verified email.
- A member of the reviewing team is a party to the case, flagged the content or submitted the notice. They cannot review it.
- The decision-maker is the only member of both the routed team and the appeals group. The case goes to the admins; if no admin is eligible, it stays open and admins are alerted.
- The category team is so small that its name would identify the reviewer. Messages are signed by the site's moderation team.
- Someone enters a notice receipt number, whose format resembles a case reference. The page explains the difference from the format alone.
- A code issued for the notice form is entered on a case, or the reverse. It is refused.

**Timing**

- An appeal filed on the last day is reviewed normally even though the window closes meanwhile. A suspended appellant keeps appeal mode until that case is decided.
- An admin changes the window length. Deadlines already given to parties do not get shorter.
- A new suspension starts while a session is open. Existing sessions end as they do today, and the member signs in again into appeal mode.

**Operations**

- Applying an outcome fails repeatedly. Retries continue for 24 hours, then admins are alerted and the case shows that it needs attention; parties are never told it was applied.
- Appeals are switched off with cases open. Cases are kept, parties and suspended members lose access, decision messages return to the email line, and admins are warned beforehand.
- More than 999,999 cases are recorded in a year. Numbering continues with seven digits.
- A decision has no confirmed community rule yet. The panel and register show "Not yet classified", and the case is still appealable.

## Requirements *(mandatory)*

### Functional Requirements

PRD requirement numbers are given in brackets.

#### Cases, references and messages

- **FR-001**: The system MUST give every recorded moderation decision a unique, permanent case reference in the form `DSA-<year>-<6-digit number>`, numbered in order within the year of the decision (UTC). [FR-1]
- **FR-002**: A case reference MUST be treated as public. Knowing one MUST NOT grant access to a case or reveal whether it exists; the register alone may list references.
- **FR-003**: Staff handling a notice MUST be able to close it as "No action", which records a "no action" case about the *reported content*. The notice message itself, which holds the submitter's name and email, MUST NOT be used as the content concerned. "No action" cases MUST NOT be reported externally as statements of reasons. [FR-2]
- **FR-004**: Staff MUST also be able to close a notice as "Action taken" by selecting the recorded decision(s) it led to. Only this confirmation makes a submitter a party to those cases; matching addresses alone MUST NOT. The submitter MUST be emailed the outcome.
- **FR-005**: Every message that announces a recorded decision (suspension, silence, post hidden, post removed, post rejected, account deleted, notice outcome) MUST include the case reference, the last day to appeal, a private appeal link and an access code that can be typed, replacing the appeal email line. A message about a recorded decision MUST NOT be sent without them. [FR-3]
- **FR-006**: Messages about actions with no recorded decision, and about removed chat messages, MUST keep today's appeal email line when an address is configured. [FR-3, non-goals]
- **FR-007**: A case MUST be appealable for the configured window (default and minimum 180 days), counted from the decision, including when the restriction has ended. The deadline MUST be fixed when the case is recorded and never shortened. An appeal filed by the deadline MUST be reviewed to completion. [FR-4]
- **FR-008**: Each decision MUST be its own case, with at most one appeal and one outcome. [FR-5]
- **FR-009**: The content concerned, the decision-maker and the category MUST be captured when the decision is recorded, so that later edits, moves, deletions or staff changes do not alter the case. [FR-10]
- **FR-010**: Decisions recorded before appeals were enabled MUST receive references, and MUST be appealable if still inside their window measured from the original decision date. Where the original content or decision-maker was not captured, the case MUST say the content is the closest available version, and everyone who acted on the original review item MUST be treated as the decision-maker.

#### Parties and access

- **FR-011**: The parties to a case MUST be limited to the affected member, confirmed notice submitters, and representatives of either. The author of reported content is not a party to a "no action" case and MUST NOT be told of it. [FR-6]
- **FR-012**: Affected members MUST reach their own cases while signed in, through My appeals or the link in the message. [FR-7]
- **FR-013**: Anyone else MUST verify an email address with a 6-digit code **and** meet one of these conditions: [FR-7, FR-8]
  - the verified address belongs to a confirmed notice on the case, and they join as notice submitter;
  - they hold a valid access code or private link from a party, and they join as that party's representative;
  - they hold the code or link sent to a deleted account and verify the address it was sent to, and they join as the affected member.
- **FR-014**: Access codes MUST be impractical to guess, distinct for each case and party, and stored so that they cannot be read back from the site's data. An affected member MUST be able to issue a new code from the case page, which invalidates the previous one.
- **FR-015**: Failed attempts MUST give the same response whether the reference is unknown, the code is wrong or the address does not match. Requests for codes and attempts to use them MUST be limited per address, per network origin and per case, without using up the notice form's allowance.
- **FR-016**: An email code MUST work only for the purpose and case it was requested for, expire within 30 minutes and be usable once.
- **FR-017**: Verified access MUST last 30 days, apply only to that case and that browser, and end at once when the party is removed or chooses to leave on that device. [FR-7]
- **FR-018**: A party MUST be told when a representative joins on their behalf, and MUST be able to see and remove their own representatives.
- **FR-019**: Accountless parties MUST be able to read the case, post, attach evidence and download the case file, and MUST gain no other ability on the site.
- **FR-020**: Access MUST be checked on every request against current party status, team membership and conflicts of interest.

#### Case page and thread

- **FR-021**: The case page MUST show parties the Decision panel, thread, evidence cards and status. The Decision panel MUST show decision type, community rule, facts, date, account concerned and content concerned. [FR-10]
- **FR-022**: Content concerned MUST be shown to the affected member and their representatives. A notice submitter and their representatives MUST see it only if the submitter could read it immediately before the decision; otherwise they see the reported address and their own explanation.
- **FR-023**: Each case MUST have one thread shared by all parties and the reviewers. [FR-9]
- **FR-024**: Parties MUST appear to opposing parties only by role ("Affected member", "Notice submitter 1", "Representative of the affected member"). Names, usernames, avatars, profile links and email addresses that the party did not write themselves MUST NOT be shown to them. The account concerned remains visible in the Decision panel.
- **FR-025**: Before posting, parties MUST be told who can read the thread.
- **FR-026**: Case threads and their files MUST be reachable only through the case, by its parties and its reviewers. They MUST NOT appear in search, topic lists, activity, feeds, notifications to others, previews, data sent to integrations, or any other surface, and mentions MUST NOT notify or admit outsiders.
- **FR-027**: Case pages, files and case-access responses MUST never be stored in shared or anonymous page caches, or be indexed by search engines.
- **FR-028**: The case page MUST link to out-of-court dispute settlement bodies when an admin has configured them.
- **FR-029**: Accountless parties MUST see the case page and emails in their browser's preferred language when available, otherwise the site default.

#### Filing and evidence

- **FR-030**: Filing MUST require an explanation of 50–20,000 characters and allow up to 10 evidence items: files, external links and forum links. Files follow the site's existing type and size limits. [FR-11]
- **FR-031**: On cases about a restriction, only the affected member and their representatives may file. On "no action" cases, only the notice submitter and their representatives may file. Other parties may post once an appeal is filed.
- **FR-032**: Any party MUST be able to reply in the thread from filing until the decision. Afterwards the thread is read-only.
- **FR-033**: Links to this forum MUST become evidence cards holding the post's author, date, category and full text as they were when attached. External links MUST show as normal links with a preview. [FR-12]
- **FR-034**: A card's content MUST be shown only to: [FR-12, FR-13]
  - the party who attached it, if they were permitted to read the post when attaching it, disregarding their suspension;
  - another party, if they are themselves permitted to read the post's location and could have read the post when it was attached;
  - a reviewer, if the attaching party was permitted to read the post or the reviewer is.
- **FR-035**: Anyone else MUST see only the link as entered and a neutral notice that does not reveal the post's existence, author, date or category. Accountless parties are treated as signed-out visitors when judging what they can read.
- **FR-036**: Parties MUST be able to preview their cards as the parties see them. Where the reviewer's view differs, the reviewer's card MUST be marked as not visible to the parties. [FR-13]
- **FR-037**: When a source post is permanently erased, for example by a data-erasure request, its text MUST also be erased from evidence cards and decision snapshots.

#### Suspended and silenced members

- **FR-038**: A suspended member with an open case or an appealable decision MUST be able to sign in by any of their usual methods, with every other sign-in check (second factor, blocked addresses, inactive or unapproved accounts) unchanged. [FR-14]
- **FR-039**: In appeal mode the site MUST refuse everything except what is needed for the member's own cases: My appeals, their case pages, composing, uploads and drafts for those cases, notifications about those cases, and signing out. The site itself MUST enforce this on every request and live-update channel, not only the interface, and anything not explicitly allowed MUST be refused. [FR-14, FR-15]
- **FR-040**: In appeal mode a member MUST have no staff, group or trust-level privileges, MUST NOT be able to create or use access keys, and MUST NOT be able to use the site to sign in to other services.
- **FR-041**: Appeal mode MUST be determined from the member's current state on every request, not from what was true at sign-in. [FR-16]
- **FR-042**: Appeal mode MUST end when the suspension ends (normal access returns), when no open case and no appealable decision remains (the member is signed out), or on sign-out. [FR-16]
- **FR-043**: The appeals layout MUST replace the header, sidebar and navigation in appeal mode, and other pages MUST redirect to My appeals. [FR-15]
- **FR-044**: A silenced member MUST be able to post and attach evidence in their own case threads, and nowhere else.

#### Review and routing

- **FR-045**: Reviewers MUST see their cases in an Appeals tab in the review queue, filterable by status, decision type and age. They MUST see only cases routed to their team; appeals group members and admins see all. [FR-17]
- **FR-046**: Appeals about content decisions MUST go to the moderation team of the category recorded with the decision, when the site uses category moderation and category review of appeals is enabled; otherwise to the appeals group. [§7.3]
- **FR-047**: Appeals about account decisions (suspension, silence, deletion) MUST go to the appeals group. An outcome MUST never let a reviewer do something that neither their own role nor membership of the appeals group allows. The setting that chooses the appeals group MUST state that its members can lift account restrictions. [§7.3, departs from PRD]
- **FR-048**: The following people MUST NOT pick up, be assigned, reassign or decide a case: whoever took the decision, whoever confirmed its community rule, a party to the case, and anyone who flagged or reported the content. This applies to admins too and MUST be checked again at the moment of decision. [FR-18]
- **FR-049**: If no eligible reviewer exists in the routed team, the case MUST go to the appeals group, then to admins. If still none is eligible, it MUST stay open and admins MUST be alerted. [FR-18]
- **FR-050**: Admins and appeals group members MUST be able to reassign a case to an eligible reviewer, subject to FR-048. [§10]
- **FR-051**: Reviewers MUST see a timeline of the decision and the case: flags, moderator actions, internal notes, assignments, submissions and outcome. Submitters' and representatives' email addresses MUST be shown only to reviewers already permitted to see members' email addresses. [§7.4]
- **FR-052**: A decision MUST be made by a human reviewer, MUST be Uphold, Overturn or, where the table allows, Modify, and MUST include a reason. It MUST be recorded once and cannot be changed. [FR-19]

#### Outcomes

- **FR-053**: The system MUST apply outcomes as follows, without further staff action except where the table says so: [FR-20]

| Decision under appeal | Overturn | Modify |
|---|---|---|
| Post hidden | Show the post again | Not available |
| Post removed | Restore the post | Restore the post, hidden |
| Member silenced | End the silence | Set an earlier end date |
| Member suspended | End the suspension | Set an earlier end date |
| Account deleted | Record the outcome, remove any block on the member's own address, invite them to register again | Not available |
| No action on a notice | Return the content to the review queue with the appeal attached | Not available |
| Any other recorded decision (post edited, post rejected before publication, profile picture removed) | Record the outcome, tell the member they may resubmit, and create a follow-up task for staff | Not available |

- **FR-054**: An outcome MUST affect only the restriction imposed by the decision under appeal. Restrictions from other decisions MUST stay in force, and no outcome may impose, lengthen or restart a restriction.
- **FR-055**: An outcome MUST be applied at most once, even when retried. Modifying a restriction MUST NOT create a new appealable decision or send a new suspension or silence message.
- **FR-056**: An overturned decision MUST be marked as overturned in the member's moderation history and MUST no longer count against them, including when its restriction had already ended.
- **FR-057**: Failed applications MUST be retried for 24 hours, then raised to admins. The case MUST show "Outcome applied" only once it is true.
- **FR-058**: Parties MUST be told the outcome and the reason, members by notification and everyone else by email. Affected members who are suspended or whose account was deleted MUST also be emailed. [FR-21]
- **FR-059**: Accountless parties MUST receive emails about new replies at most once an hour per case, with a link back and without the text of the replies.

#### Protecting moderators and reporters

- **FR-060**: Nothing available to a party may identify the moderator who took the decision, any reviewer, any flagger or, to an opposing party, a notice submitter. This covers pages, underlying data sent to the browser, live updates, typing and presence indicators, edit history, notifications, email headers, file names and downloads.
- **FR-061**: Internal notes, flags, scores, assignments and routing changes MUST never reach a party. [G4, departs from §9]
- **FR-062**: Messages to parties MUST be signed "The <site> moderation team", or "<Category> moderation team" for a category team with at least three members. [§9]
- **FR-063**: Reviewers MUST be reminded, when writing a reply or reason, that parties will read it and that it should not name colleagues or reporters.
- **FR-064**: Any party MUST be able to download a case file containing the Decision panel, a party version of the timeline (decision, filing, parties joining by role, submissions, outcome, application), the thread and the outcome, under the same visibility rules as their case page. Party-written content in it MUST NOT be able to run code when opened. [§9]

#### Transparency, configuration and logging

- **FR-065**: A public register MUST list, for each case, only: reference, decision date, decision type, community rule, whether it was appealed, outcome and days to decision, for all years, filterable by year and outcome. It can be switched off, and follows the site's own sign-in requirement on private sites. [FR-22]
- **FR-066**: Admins, and only admins, MUST be able to export the register's data as CSV. Values MUST be safe to open in spreadsheet software. [FR-23]
- **FR-067**: Admins MUST see a dashboard with appeals filed, percentage overturned and median days to decision, by decision type. [§12]
- **FR-068**: Only admins may change settings: appeals on/off (default off, only possible while DSA reporting is on), appeals group (default moderators), category review of appeals (default on), window in days (default and minimum 180), register on/off (default on) and dispute settlement links (default empty). [§11]
- **FR-069**: Sites with an appeal email address configured and appeals off MUST show admins a suggestion to enable appeals. [§11]
- **FR-070**: The staff action log MUST record appeals decided, outcomes applied and reassignments. The case MUST record filing, parties joining or being removed, evidence, assignments, the decision and its application. [§12]
- **FR-071**: With appeals switched off, behaviour for all users MUST be the same as today.

### Key Entities *(include if feature involves data)*

- **Moderation decision**: The existing statement of reasons, extended with a case reference, deadline, decision-maker, category and a snapshot of the content. Covers "no action" outcomes on notices, kept apart from statements reported externally.
- **Appeal case**: The appeal of exactly one decision. Holds status (open, under review, decided), routed team, assigned reviewer, outcome, reason, any new end date and when the outcome was applied.
- **Party**: A person's role in one case: affected member, notice submitter, or representative of one of them. Linked to an account or a verified email address.
- **Access code**: The private credential in a party's decision message that lets a representative join. Can be replaced; separate from the public reference.
- **Case access**: One browser's 30-day permission to open one case as one party.
- **Case thread**: The shared conversation between parties and reviewers.
- **Evidence card**: A preserved copy of a forum post attached as evidence, with a record of who may see it.
- **Case event**: An entry in the case history, marked as visible to parties or to reviewers only.
- **Notice**: The existing report of illegal content, extended with its outcome and the decisions it led to.
- **Register entry**: The public view of a case, free of personal data.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On design-partner sites, the median time from filing to decision is under 5 days, and at least 90% of appeals are decided within 14 days.
- **SC-002**: Appeals sent to the configured appeal email address fall by 80% on sites that enable the feature.
- **SC-003**: 100% of appeals are linked to the exact decision, content and account concerned, and reviewers need no search to identify the case.
- **SC-004**: At least 90% of parties who start an appeal complete it without contacting support, and a prepared party can file in under 5 minutes from opening the link.
- **SC-005**: 99% of overturned and modified decisions take effect within 1 minute of confirmation, and no reviewer has to act on the user or post separately for post, silence and suspension cases.
- **SC-006**: In a pre-release review of every page, message, download and data response available to parties, there are zero disclosures of a moderator, reviewer or flagger, of a notice submitter to an opposing party, or of internal notes.
- **SC-007**: In a pre-release test using all references in the register, zero cases can be opened with a reference and an unrelated verified email.
- **SC-008**: In a pre-release test of every site capability from a suspended account in appeal mode, zero capabilities outside the member's own cases are available.
- **SC-009**: Zero appeals are decided by the person who took the original decision.
- **SC-010**: An admin can produce a year's appeal figures for the transparency report in under 5 minutes.
- **SC-011**: Support tickets about suspended members being unable to appeal, where appeals go, and reporters contesting decisions fall by at least 50% in the two quarters after general availability.

## Assumptions

### Decisions that depart from the PRD

Nobody was available to confirm these. Each is the option judged safest while keeping the PRD's goal.

1. **A reference and any verified email are not enough to join a case** (PRD FR-7, FR-8, §10). References are sequential and published in the register, so the PRD's rule would open every case to anyone. Representatives also need the access code or link in the decision message. Forwarding the message still suffices and no mandate is requested, so Harbour Union's need is met.
2. **The case file is not identical to the reviewer's timeline** (§7.4, §9). That timeline names moderators and flaggers and includes internal notes, which contradicts G4. Parties get their own version.
3. **Account decisions go to the appeals group, not the category team** (§7.3). Category moderators cannot suspend or silence members today; routing these cases to them would let them reverse staff decisions across the whole site. Northfield's request still holds for content decisions, the ones category teams take. Impact: Flow D applies to content cases only.
4. **Evidence cards respect reading permissions** (§7.5, FR-13). Copying any linked post would let a party read private messages, restricted categories and deleted posts by pasting links. Reviewers still see moderated posts they are entitled to read, so "look at the post I was replying to" works for them, but the party's view can differ from the reviewer's.
5. **Appeal mode is enforced by the site, not only by the interface** (§7.2). Treating the suspended member as an ordinary signed-in user with a different layout would effectively lift the suspension for anyone who bypassed the layout.
6. **Parties are shown to each other by role** (FR-9). The single shared thread is kept, but a reporter's identity is not disclosed to the person they reported.
7. **Admins are not exempt from the independence rule** (§10 is ambiguous). G5 says "never".
8. **Only the affected side can appeal a restriction** (FR-6 is silent on this). Each case has one outcome, so a submitter filing first could use up the member's right to appeal. Submitters can take part in the thread. No outcome makes a measure stricter; reviewers use ordinary moderation tools for that, which creates a new decision.
9. **The author of reported content is not told about "no action" cases** (FR-6). They were not subject to a decision.
10. **An "Action taken" closing option is added for notices** (FR-6 needs it). Nothing today links a notice to the decision it led to.
11. **Small category teams sign as the site team** (§9). A team name with one or two members identifies the reviewer.

### PRD open questions

- The register shows all years, filterable.
- The case page follows the browser's language for parties without an account.
- Reviewers cannot extend the 14-day target in v1. It is an internal service goal, not a deadline that closes a case; reviewers can explain delays in the thread.
- Dispute settlement links are an admin setting, empty by default, pending legal advice.

### Scope

- Out of scope: Article 21 procedures beyond links, restoring chat messages, restoring deleted accounts, AI triage, appealing an appeal, and withdrawing an appeal.
- Suspensions and silences that arose from a flagged chat message are account decisions and are appealable; only the removal of the chat message itself uses the email fallback.
- The PRD's exclusion of earlier decisions is read together with its backfill: decisions with a recorded statement are appealable; actions without one are not. Members are not messaged about backfilled cases and find them in My appeals.
- Actions taken outside the review queue are not recorded as decisions today, so they have no case and keep the email line.
- One review action can both restrict an account and remove a post while recording only the account decision. The reviewer is shown the linked post action, but overturning does not restore the post.
- "Post removed" covers posts removed from the site. Posts rejected before publication never appeared, so overturning invites resubmission.

### Data and dependencies

- The feature depends on existing DSA reporting, the notice form, email verification codes, the review queue, category moderation and existing restriction tools.
- Existing records do not hold the decision-maker, the content at the time of the decision or the notice's outcome; all three must be captured from release onward.
- Some decision messages are currently sent before the decision is recorded. That order must change for the message to carry a reference.
- Existing notice receipts use the form `DSA-<number>`. They are left unchanged and distinguished from case references by format.
- Case records are kept as long as the statement of reasons they concern. Email addresses of accountless parties are erased 180 days after the case is decided, or after the window closes if no appeal was filed. Legal should confirm this period.
- The person who shares a decision message is responsible for whom they share it with. They can replace the code and remove representatives.
- Reviewers' own words cannot be fully checked for names; the reminder in FR-063 is the control for free text.
- The project constitution is an unfilled template, so it adds no constraints. The repository's contributor guidance applies during planning.
