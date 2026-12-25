# Feature Specification: Moderation Appeals

**Feature Branch**: `001-moderation-appeals`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "PRD — Moderation Appeals: built-in appeals for moderation decisions (v1.3, approved for build). Give every member affected by a moderation decision, and every person who reported content through the notice form, a way to appeal the decision inside Discourse: a case reference per decision, a case page with the decision and a conversation with the reviewing team, one-click Uphold / Overturn / Modify with the outcome applied automatically, sign-in for suspended members limited to their appeals, email-code access for people without an account, representatives, a public appeals register and a transparency export. Ships in core behind `dsa_appeals_enabled` (off by default; requires `dsa_reporting_enabled`)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Affected member appeals a decision with full context (Priority: P1)

A member whose post was hidden or removed, or whose account was silenced, receives the usual decision message. It now carries a short case reference, the date until which the decision can be appealed and an "Appeal this decision" link. Signed in, the member opens the case from the message or from **My appeals**, sees exactly what was decided and why, writes an explanation, and follows a conversation with the moderation team until the case is decided.

**Why this priority**: This is the core complaint-handling loop the feature exists for. It replaces "email this address to appeal" and guarantees every appeal is tied to the exact decision it concerns.

**Independent Test**: Take a moderation decision from the review queue against a test member's post, sign in as that member, open the case from My appeals, file an appeal and confirm it appears for the reviewing team linked to the decision.

**Acceptance Scenarios**:

1. **Given** appeals are enabled and a moderator hides a member's post from the review queue, **When** the decision message is sent, **Then** it shows a case reference in the form `DSA-<year>-<6 digits>`, the last day to appeal and an appeal link, and no longer shows the "email this address" line.
2. **Given** a signed-in member with three decisions in the last 180 days, **When** they open My appeals, **Then** they see exactly those three decisions about themselves, each with its reference, status and an Appeal action, and no decision about anyone else.
3. **Given** a member on their case page, **When** the page loads, **Then** the Decision panel shows the decision type, the community rule, the facts, the decision date, the account concerned and their own content as it was when the decision was taken, and shows no moderator, reviewer or reporter identity.
4. **Given** a member writing an appeal, **When** the explanation is shorter than 50 or longer than 20,000 characters, or more than 10 evidence items are attached, **Then** the appeal is rejected with a clear message and nothing is filed.
5. **Given** a filed appeal, **When** the team replies, **Then** the member is notified, sees the reply under the team's name and can reply as often as needed until the case is decided.
6. **Given** a decision whose appeal window has passed, **When** the member tries to appeal it, **Then** the appeal is refused and the member is told the window has closed.
7. **Given** a signed-in member who is not a party to a case, **When** they request that case by its reference, **Then** they are refused in the same way as for a reference that does not exist.

---

### User Story 2 - Independent reviewer decides and the outcome applies itself (Priority: P1)

A reviewer finds the case under **Review → Appeals**, reads the decision, the submissions, the evidence and the full history of the decision in one place, optionally asks a question, then chooses Uphold, Overturn or Modify with a written reason. The system applies the outcome and tells every party.

**Why this priority**: An appeal that cannot be decided, or whose outcome must be applied by hand, delivers no value. Independence and correct, limited application of outcomes are also the highest-risk parts of the feature.

**Independent Test**: File an appeal against a hidden post, decide it as a reviewer other than the original decision-maker, and confirm the post is visible again, the parties are informed and the case shows the outcome as applied.

**Acceptance Scenarios**:

1. **Given** an appeal against a post decision taken in a category that has its own moderation team, **When** the appeal is filed, **Then** the case appears in the Appeals tab for that category's team and not for unrelated category teams.
2. **Given** a reviewer who took the decision under appeal, **When** they attempt to pick up, reply to, reassign or decide the case by any means, **Then** the system refuses, including when they are an admin.
3. **Given** a reviewer who is also a party to the case, **When** they attempt to handle it, **Then** the system refuses.
4. **Given** an eligible reviewer, **When** they choose Overturn on a hidden-post decision and give a reason, **Then** the post becomes visible, all parties are told the outcome and reason under the team's name, and the case shows "Outcome applied".
5. **Given** a suspension that ends on 30 June, **When** a reviewer chooses Modify, **Then** only an end date earlier than 30 June and not in the past is accepted.
6. **Given** a reviewer who tries to decide without a reason, or to decide a case already decided, **When** they confirm, **Then** the decision is refused and the case is unchanged.
7. **Given** a member silenced by decision A (now expired) and again by a later decision B (still active), **When** case A is overturned, **Then** the outcome is recorded for A and the silence from B stays in force.
8. **Given** a case routed to a team, **When** a person who is not a current member of that team, not in the appeals group and not an admin requests the reviewer page, **Then** access is refused.

---

### User Story 3 - Suspended member signs in to appeal only (Priority: P2)

A suspended member with something to appeal signs in with their usual method. Instead of the suspension error they land on My appeals, in an **appeal mode** where they can read their cases, write in their case conversation, attach evidence and receive replies, and can do nothing else on the site.

**Why this priority**: Suspended members are the group least able to appeal today and the largest source of support tickets, but the story depends on the case flow of Stories 1 and 2.

**Independent Test**: Suspend a test member from the review queue, sign in as them, confirm they reach My appeals and can file, then confirm every other part of the site and every other way of acting on the site refuses them.

**Acceptance Scenarios**:

1. **Given** a suspended member with an appealable decision, **When** they complete their normal sign-in, including any second factor, **Then** they land on My appeals in the appeals layout.
2. **Given** a member in appeal mode, **When** they request any page, data or action outside their own appeals, whether through the interface or by a direct request, **Then** the system itself refuses or redirects to My appeals; the restriction does not depend on what the interface chooses to show.
3. **Given** a member in appeal mode, **When** they try to create a topic, reply elsewhere, send a personal message, react, flag, edit their profile, read other members' content, use an access key issued before the suspension or post by email, **Then** each attempt is refused.
4. **Given** a member in appeal mode writing in their case, **When** they mention another member or quote another post, **Then** no one outside the case is notified and no content they could not otherwise see is revealed to them.
5. **Given** a suspended member with no open case and no decision within its appeal window, **When** they try to sign in, **Then** they receive today's suspension message.
6. **Given** a member in appeal mode, **When** their suspension is overturned, **Then** they regain normal access immediately and receive a "Your appeal was successful" notification.
7. **Given** a member in appeal mode whose last appealable decision passes its window, or when appeals are turned off, **When** they make their next request, **Then** appeal mode has ended and they are treated as any other suspended member.

---

### User Story 4 - Notice submitter contests a "no action" outcome (Priority: P2)

A person who reported content through the notice form, with or without an account, is told the outcome by email with a case reference. They open the case, prove control of the email address they reported from with a 6-digit code, and appeal.

**Why this priority**: Reporters currently have no way to contest an outcome, which is a compliance gap raised by a regulator. It reuses the case flow and adds email-code access.

**Independent Test**: Submit a notice from an address with no account, close it with No action, open the case from the outcome email, verify by code, file an appeal, then overturn it and confirm the content is back in the review queue.

**Acceptance Scenarios**:

1. **Given** a notice in the team's inbox, **When** a team member closes it with **No action**, **Then** a case with decision type "no action" is recorded and the submitter receives an outcome email with the reference and a link to the case.
2. **Given** the case link, **When** the submitter enters the address they reported from and the code sent to it, **Then** they reach the case as notice submitter and that browser keeps access to that one case for 30 days.
3. **Given** the case entry form, **When** someone enters a reference together with an address that is not associated with that case, or a reference that does not exist, **Then** the on-screen response is identical to the successful one, no access is granted and no email is sent to that address.
4. **Given** a notice submitter on a case, **When** they view it, **Then** they see the decision, the rule, the link they reported and their own conversation with the team, and never the reported member's submissions, private details or stored copies of content.
5. **Given** an overturned "no action" case, **When** the outcome is applied, **Then** the reported content returns to the review queue with the appeal attached for reviewers, and any decision then taken is a new case.
6. **Given** a wrong code entered five times, **When** a sixth attempt is made, **Then** the code is no longer usable and a new one must be requested, subject to request limits.

---

### User Story 5 - Representative acts for a party (Priority: P3)

A party asks a lawyer, union rep, parent or colleague to act for them. The party names the representative's email address on their case; the representative opens Appeals, enters the case reference, verifies their own address by code and joins as representative. No power of attorney or other paperwork is requested.

**Why this priority**: Important to two design partners but used by a minority of parties, and it builds on email-code access.

**Independent Test**: As a party, name a representative's address; as the representative, join with the reference and a code, post a submission, and confirm the party sees it. Confirm an address the party did not name cannot join.

**Acceptance Scenarios**:

1. **Given** a party on their case page, **When** they add a representative's email address, **Then** that address is invited and can join the case with the reference and a verified code.
2. **Given** a person who knows a case reference but was not named by a party and is not a notice submitter on the case, **When** they verify their own address, **Then** they do not gain access to the case.
3. **Given** a joined representative, **When** they write in the conversation, **Then** the party they act for and the reviewing team see the submission, marked as from a representative.
4. **Given** a party who removes a representative, **When** the representative next requests the case, **Then** access is refused even within the 30-day browser period.

---

### User Story 6 - Evidence that reviewers can rely on (Priority: P3)

A party attaches up to 10 pieces of evidence: files, links to other websites and links to posts or topics on the forum. Forum links become evidence cards that show the post as it was when submitted, so the reviewer sees what the party pointed at even if it changes later.

**Why this priority**: Improves decision quality and reviewer speed, but appeals work without it.

**Independent Test**: File an appeal linking a public post, an upload and an external page; edit the public post afterwards and confirm the reviewer's card still shows the original.

**Acceptance Scenarios**:

1. **Given** a party who links a post they are able to view, **When** the evidence is captured, **Then** a card shows the author, date, category and full text as at submission, to the party and to the reviewer.
2. **Given** a party who links a post they are not able to view (for example in a restricted category, a personal message, a staff-only post or a deleted post that is not their own), **When** the evidence is captured, **Then** the party sees only the link they entered, with no content and no indication of whether the post exists; the reviewer may open it under their own permissions.
3. **Given** a captured card, **When** the original post is later edited, hidden or deleted, **Then** reviewers still see the captured version, and parties stop seeing its text once they are no longer able to view the original.
4. **Given** a file attached as evidence, **When** anyone without access to that case requests it, **Then** it is not delivered.

---

### User Story 7 - Transparency register and export (Priority: P3)

Anyone can open the appeals register and see that decisions are being appealed and reviewed. Admins export the same data for the yearly transparency report and see appeal figures on a dashboard.

**Why this priority**: A regulator-facing deliverable that depends on case data existing first.

**Independent Test**: With several decided and undecided cases, open the register signed out, filter by year and outcome, and compare with the admin export.

**Acceptance Scenarios**:

1. **Given** the register is enabled, **When** a visitor opens it, **Then** each row shows only reference, decision date, decision type, community rule, whether it was appealed, outcome and days to decision.
2. **Given** any case, **When** its register row and export row are inspected, **Then** neither contains a username, email address, content, appeal text, outcome reason, category name or the identity of any moderator, reviewer or reporter.
3. **Given** a non-admin, **When** they request the export, **Then** it is refused; **Given** an admin, **Then** the export is produced and the export is logged.
4. **Given** the register is disabled, **When** a visitor requests it, **Then** it is not available.

---

### Edge Cases

- **Knowing a reference**: references are short, sequential and published in the register. A reference identifies a case; it never grants access on its own or in combination with an unrelated verified email address.
- **Reviewer availability**: the only member of a category team is the decision-maker → the case goes to the appeals group. Nobody eligible exists anywhere (for example a single-moderator site) → the case stays unassigned, admins are alerted, and it is still never decided by the decision-maker.
- **Team changes mid-case**: a reviewer who leaves the routed team loses access to the case; eligibility is checked again at the moment of deciding, not only at assignment.
- **State changed since the decision**: the post was since deleted by its author, removed under a different decision, or its topic was removed; the member is under a later, separate suspension or silence; the account no longer exists. The outcome reverses only what the decision under appeal did and is otherwise recorded without touching the current state.
- **Decision with several measures** (for example a post removed and the author suspended in one action): one case; Overturn reverses every measure of that decision.
- **Outcome cannot be applied** after repeated attempts: the case shows the outcome as not yet applied and reviewers and admins are alerted; parties are not told the outcome was applied until it was.
- **Simultaneous decisions** by two reviewers: exactly one is recorded.
- **Statement not yet classified**: the Decision panel shows that the community rule has not been recorded yet; the decision is still appealable.
- **Account deleted**: the person has no account; they reach the case by verifying the address the decision message was sent to. On Overturn, any registration block the decision placed on them is lifted so the invitation to register again is real.
- **Reporter and reported member on the same matter**: neither ever sees the other's identity, submissions or evidence.
- **Notice about content the reporter cannot see** (restricted category, personal message): the case shows the reporter only the link they submitted.
- **Feature switched off mid-case**: case pages, email-code access, the register and suspended sign-in stop being available; records are kept and reappear when re-enabled.
- **Window setting changed**: a decision keeps the last appeal date it was given; lowering the setting never shortens an existing window.
- **Chat decisions**: not appealable in-product in v1; their messages keep the email line.
- **Abuse**: repeated code requests, mass filing or flooding a conversation are throttled per person, per address, per case and per network origin.

## Requirements *(mandatory)*

### Functional Requirements

#### Cases and references

- **FR-001**: The system MUST give every recorded statement of reasons a unique case reference of the form `DSA-<year>-<6-digit number>`, numbered in order within the year, at the moment it is recorded, with no duplicates under concurrent decisions.
- **FR-002**: The system MUST record, with each decision, the last moment it can be appealed: the decision time plus the configured window (default 180 days, never less than 180). Later changes to the setting MUST NOT shorten it.
- **FR-003**: Team members handling a notice MUST be able to close it with **No action**, which records a case of decision type "no action" whose subject is the content the notice reported.
- **FR-004**: Every decision message already sent (suspension, silence, post hidden, post removed, notice outcome) MUST include the reference, the last appeal date and an appeal link, replacing the appeal-email line when appeals are enabled. The link MUST NOT grant access by itself.
- **FR-005**: A decision MUST be appealable throughout its window, including when its restriction has already ended.
- **FR-006**: Each decision MUST be its own case, appealed and decided separately. A case MUST accept one decision only, and a decided case MUST NOT be decided again.
- **FR-007**: Existing statements of reasons still inside their window when the feature ships MUST receive references so they are appealable from day one.

#### Parties and access

- **FR-008**: The parties to a case MUST be limited to: the affected member; the notice submitter(s) whose notices led to the decision; and representatives named by one of those parties.
- **FR-009**: An affected member with an account MUST reach their cases only while signed in to that account. Email-code access MUST NOT be usable to act as a member who has an account.
- **FR-010**: People without an account MUST reach a case with its reference plus proof of control of an email address already associated with that case (the address a notice was submitted from, the address a decision message was sent to for a deleted account, or an address a party named for a representative), proven by a 6-digit code sent to that address.
- **FR-011**: A case reference MUST NOT act as a credential. Verifying an address that is not associated with the case MUST NOT grant any access or party status.
- **FR-012**: The case entry flow MUST respond identically whether or not the reference exists and whether or not the address is associated with it, and MUST send a code only to associated addresses.
- **FR-013**: Codes MUST expire after a short period, be invalidated after 5 wrong attempts and be single-use; code requests and attempts MUST be rate-limited per address, per case and per network origin.
- **FR-014**: After verification the browser MUST keep access to that single case, as that single party, for 30 days. The access MUST be unguessable, MUST NOT be carried in links, and MUST end early when the party is removed or the feature is disabled.
- **FR-015**: A party MUST be able to name and remove representatives for themselves (up to 3 at a time). A representative MUST see and do only what the party they act for can see and do in that case.
- **FR-016**: Every request for case data or a case action MUST be authorized against the requester's party or reviewer status for that specific case. Refusals MUST NOT reveal whether the case exists.

#### Confidentiality between parties

- **FR-017**: Each party, together with their representatives, MUST have their own confidential conversation with the reviewing team inside the case. Reviewers MUST see all conversations of the case together as one record.
- **FR-018**: No party MUST be able to learn another party's identity, email address, submissions, evidence or presence in the case. In particular the affected member MUST NOT learn who reported them, and a notice submitter MUST NOT see the affected member's submissions or non-public details.
- **FR-019**: The Decision panel MUST show: decision type, community rule, facts, date, and the status of the case. The affected member (and their representatives) MUST additionally see the account concerned and the content concerned as it was when decided. Notice submitters (and their representatives) MUST see the link they reported instead of any stored copy of content.
- **FR-020**: Case conversations, evidence and attached files MUST be reachable only through the case, by that case's parties and reviewers. They MUST NOT appear in or be retrievable through search, topic or post lists, activity streams, direct links, feeds, digests, public profiles, counters, integrations or any other surface of the site.

#### Filing and evidence

- **FR-021**: An appeal MUST contain a written explanation of 50–20,000 characters and MAY contain up to 10 evidence items: uploaded files, links to other websites and links to posts or topics on the forum. Limits MUST be enforced by the system regardless of what the interface allows.
- **FR-022**: A forum link MUST become an evidence card with the post's author, date, category and full text as at submission, only where the submitting party is permitted to view that post at that time, or where it is the content concerned in their own case.
- **FR-023**: Where the submitting party is not permitted to view the linked post, parties MUST be shown only the link as entered, with no content, no metadata and no indication of whether it exists. Reviewers MAY view the linked post under their own permissions.
- **FR-024**: Captured cards MUST remain available to reviewers if the post is later edited, hidden or deleted. A party MUST stop being shown a card's captured text once they are no longer permitted to view the original post, unless it is their own content.
- **FR-025**: Parties MUST see their evidence in their conversation as it was captured for them, so they can check they attached the right item before a reviewer picks up the case.
- **FR-026**: Links to other websites MUST be shown as ordinary links with the site's usual preview. Uploaded files MUST follow the site's existing type and size rules and FR-020.
- **FR-027**: Writing in a case MUST NOT notify, mention or otherwise reach anyone outside the case, and MUST NOT expose to the writer any content they could not otherwise view.
- **FR-028**: Filing, replying, uploading and adding evidence MUST be rate-limited per party.

#### Suspended members

- **FR-029**: A suspended member who has an open case or a decision within its appeal window MUST be able to sign in with any of their usual methods, after passing every check a normal sign-in applies (credentials, second factor, account activation and approval, sign-in restrictions).
- **FR-030**: While suspended, such a member MUST be in appeal mode, in which they can only: see My appeals and their own case pages, write and keep drafts in their own case conversation, attach evidence there, manage their representatives, receive notifications about their cases, download their case file and sign out.
- **FR-031**: Appeal mode MUST be enforced by the system on every request, as a short list of permitted appeal functions with everything else refused. It MUST NOT rely on the interface, navigation or redirects to keep the member out of the rest of the site.
- **FR-032**: Appeal mode MUST be determined from the member's current account and case state on each request, not from a value fixed at sign-in.
- **FR-033**: Suspension MUST continue to block every other way of acting as the member, including access keys, integrations, posting by email and any session that existed before the suspension.
- **FR-034**: In appeal mode the site header, sidebar and navigation MUST be replaced by the appeals layout, and any other page MUST lead to My appeals.
- **FR-035**: Appeal mode MUST end, effective on the next request, when the suspension ends (normal access returns), when no open case or appealable decision remains, when appeals are disabled, or when the member signs out.
- **FR-036**: Suspended members without an open case or appealable decision MUST continue to be refused at sign-in exactly as today.
- **FR-037**: Silenced members MUST be able to write in their own case conversations despite the silence.

#### Reviewing, independence and authority

- **FR-038**: Reviewers MUST see the cases they may handle under a new **Appeals** tab of the review queue, filterable by status, decision type and age.
- **FR-039**: A case about a content decision (post hidden, post removed) taken in a category that has its own moderation team MUST be routed to that team when category routing is enabled; every other case MUST be routed to the appeals group.
- **FR-040**: A case MUST only be decided by a reviewer who would be permitted to apply that outcome themselves outside of appeals, or who is a member of the appeals group or an admin. Cases about account measures (silence, suspension, account deletion) and "no action" cases MUST be routed to the appeals group.
- **FR-041**: A person who took the decision under appeal or recorded its statement of reasons MUST NOT pick up, be assigned, reply in, reassign or decide that case, whatever their role, including admins.
- **FR-042**: A person who is a party to a case MUST NOT act as its reviewer.
- **FR-043**: When the routed team has no eligible member, the case MUST go to the appeals group; when no eligible reviewer exists at all, it MUST remain undecided and admins MUST be alerted.
- **FR-044**: Eligibility (FR-040 to FR-042) and current membership of the routed team MUST be checked at the moment of every reviewer action, not only when the case is routed or assigned.
- **FR-045**: Reassignment MUST be limited to admins and appeals group members and MUST only target an eligible reviewer.
- **FR-046**: The reviewer case page MUST combine the Decision panel, all conversations, the evidence and a case timeline with the full history of the decision: who flagged, who acted and when, the team's notes on the original item, assignments, submissions and the outcome. The timeline MUST be available to that case's reviewers only.
- **FR-047**: A reviewer MUST be able to Uphold, Overturn or Modify, and MUST give a reason, which is sent to all parties. Modify MUST only be offered where a lighter measure is defined (FR-049).

#### Outcomes

- **FR-048**: Outcomes MUST be applied automatically, without further action by the reviewer, and the case MUST show "Outcome applied" only once application has succeeded. Application MUST be retried for up to 24 hours, MUST take effect at most once, and reviewers and admins MUST be alerted if it still fails.
- **FR-049**: Outcomes MUST be applied as follows:

  | Decision under appeal | Overturn | Modify |
  |---|---|---|
  | Post hidden | Post visible again | — |
  | Post removed | Post restored | Post restored but hidden |
  | Silenced | Silence lifted | Earlier end date for the silence |
  | Suspended | Suspension lifted | Earlier end date for the suspension |
  | Account deleted | Outcome recorded; person invited to register again; registration blocks placed by the decision lifted | — |
  | No action (notice) | Content returned to the review queue with the appeal attached for reviewers | — |

- **FR-050**: A modified end date MUST be earlier than the current end date and not in the past. Modify MUST never extend or strengthen a measure.
- **FR-051**: An outcome MUST reverse only the effects of the decision under appeal. Restrictions or removals that come from another decision, from the member's own action or from later events MUST be left in place, and the outcome is then recorded without changing them.
- **FR-052**: Parties MUST be notified of the outcome and reason: members by notification, everyone else by email. Notice submitters and affected members MUST each receive the outcome without the other side's submissions.
- **FR-053**: A decided case MUST be closed to new submissions; its parties MUST keep read access and the case file.

#### Moderator protection

- **FR-054**: Everything shown or sent to parties MUST be attributed to "The <site> moderation team", or "<Category> moderation team" for a category team: replies, decisions, outcomes, notifications, emails and the case file.
- **FR-055**: No information delivered to a party, in any form or by any route, MUST identify the moderator who took the original decision, the person who recorded the statement of reasons, the reviewer assigned to or deciding the case, anyone who flagged the content, or the content of internal team notes. This applies to the underlying data delivered to a party's browser or mailbox, not only to what is displayed.

#### Messages and case file

- **FR-056**: Any party MUST be able to download a case file for their case at any time, containing: the decision and its reasons, the status history of the case without personal names, their own side's submissions and evidence, the team's replies to them, and the outcome and reason. It MUST respect FR-018 and FR-055 and MUST NOT include the reviewer timeline.
- **FR-057**: Parties without an account MUST receive email about new replies at most once per hour, with a link back to the case that does not grant access by itself, and a way to stop these emails.
- **FR-058**: Case pages and emails for parties without an account MUST use the language preferred by their browser where available, otherwise the site default.
- **FR-059**: The case page MUST show admin-configured information on out-of-court dispute settlement bodies when it has been provided.

#### Transparency

- **FR-060**: A public appeals register MUST list each case with only: reference, decision date, decision type, community rule, whether it was appealed, outcome and days to decision; filterable by year and outcome; covering all years.
- **FR-061**: The register and the export MUST contain no usernames, email addresses, content, appeal text, outcome reasons, category names, or identities of moderators, reviewers or reporters.
- **FR-062**: Admins, and only admins, MUST be able to export the register data as a file for the transparency report. Exports MUST be logged, and exported values MUST be safe to open in spreadsheet software.
- **FR-063**: Admins MUST see a dashboard of appeals filed, share overturned and median days to decision, by decision type.

#### Configuration, logging and rollout

- **FR-064**: The feature MUST be off by default and only active when both the appeals setting and DSA reporting are enabled. When inactive, no case page, case entry flow, register or suspended sign-in is available.
- **FR-065**: Admins MUST be able to configure: enabling appeals, the appeals group (default: moderators), category-team routing (default: on), the appeal window (default and minimum 180 days) and the register (default: on). Only admins may change these.
- **FR-066**: The staff action log MUST record each appeal decision (the actual reviewer, case, outcome), each applied outcome (case, action taken) and each reassignment. These entries MUST be visible only to those who can see the staff action log today.
- **FR-067**: Case events (filed, party joined, representative added or removed, evidence added, assigned, decided, applied, application failed) MUST be recorded for the reviewer timeline.
- **FR-068**: Sites that have an appeal email address configured and appeals disabled MUST show admins a notice suggesting they enable appeals.

### Key Entities

- **Decision (statement of reasons)**: the existing record of a moderation action, now with a case reference and a last appeal date. Links to the original review-queue item, the content and the account concerned.
- **Appeal case**: one per appealed decision. Status (open, under review, decided), the team it is routed to, assigned reviewer, deciding reviewer, outcome (upheld, overturned, modified), reason, modified end date, when the outcome was applied.
- **Party**: a participant in a case with a type (affected member, notice submitter, representative), either a member account or a verified email address, and for representatives the party they act for.
- **Case conversation**: the confidential exchange between one party (with their representatives) and the reviewing team. A case can hold several; reviewers see them together.
- **Evidence item**: an uploaded file, external link or forum link attached to a submission; forum links carry a captured copy with a record of who is permitted to see it.
- **Case access**: a time-limited grant tying one browser to one party in one case for 30 days.
- **Case event**: an entry in the case history used for the reviewer timeline and, in name-free form, the case file.
- **Notice**: the existing report of illegal content; now linked to the decision it led to, including "no action".
- **Register entry**: the public, non-identifying view of a decision and its appeal.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of decisions recorded while appeals are enabled carry a reference and can be appealed for at least 180 days.
- **SC-002**: Median time from filing to decision is under 5 days on design-partner sites, and at least 90% of appeals are decided within 14 days.
- **SC-003**: Appeal emails to the configured appeal address fall by 80% on sites that enable appeals.
- **SC-004**: 100% of filed appeals are linked to their decision, content and account; reviewers spend no time identifying which decision an appeal concerns (from about 6 minutes per appeal today).
- **SC-005**: 100% of Overturn and Modify outcomes are applied without manual follow-up, 99% within 5 minutes of the decision.
- **SC-006**: 0 appeals are decided by the person who took the decision under appeal.
- **SC-007**: In testing of every party-facing surface (pages, underlying data, notifications, emails, case file), 0 items reveal a moderator, reviewer or flagger identity, or another party's identity or submissions.
- **SC-008**: In testing, a suspended member in appeal mode succeeds in 0 attempts to read or act outside their own appeals, by any route.
- **SC-009**: In testing, 0 cases can be opened by someone who holds only a case reference and an email address not associated with that case.
- **SC-010**: A suspended member can go from sign-in to a filed appeal in under 5 minutes.
- **SC-011**: Register and export figures match for any selected year, and admins can produce the yearly appeal figures in under 2 minutes.
- **SC-012**: Support tickets about "suspended user can't appeal", "where do appeals go" and "appeal stats" drop by at least 75% within two quarters of general availability.

## Assumptions

### Decisions that depart from the PRD

The PRD was followed except where a literal reading would expose private content or identities, or let someone act beyond their authority. Each item below should be confirmed with the PM, engineering lead and Trust & Safety advisor before planning.

- **Representatives are named by a party; the reference alone does not admit anyone** (PRD FR-8, Flow C, §10). References are sequential and published in the register, so "anyone with the reference and a verified email joins" would let any visitor read removed content, a member's appeal and the conversation of every case. The no-paperwork goal is kept: the party types the representative's email address, nothing more.
- **One case, one record for reviewers, but a separate conversation per party** (PRD FR-9). A single shared thread would show the reported member who reported them, and show reporters the member's submissions. Reviewers still see everything together.
- **Evidence cards respect what the submitting party may view** (PRD FR-12, FR-13, §7.5). Capturing any linked post regardless of visibility would let a party read restricted-category posts, personal messages and deleted posts by linking to them. Reviewers keep the durable captured copy; the "post I was replying to" case works whenever the party could see that post when filing, and otherwise the reviewer opens it themselves.
- **Appeal mode is enforced by the system, not by the layout** (PRD §7.2, FR-15). Treating the suspended member as an ordinary signed-in user with only an interface-level guard would leave the whole site usable by direct requests.
- **The party case file is not the reviewer timeline** (PRD §9). The timeline names flaggers, the acting moderator and reviewers and includes internal notes; handing it to parties would contradict G4.
- **Category teams decide content appeals only; account measures go to the appeals group** (PRD §7.3 step 1, Flow D). Category moderators cannot suspend, silence or lift those measures today; routing account cases to them by the flagged post's category, with outcomes applied by the system regardless of who decided, would give them site-wide powers their role does not have. Category teams still hear every appeal about content in their category, which covers the design partners' stated need.
- **Outcomes reverse only the decision under appeal** (PRD §7.6). A member has one suspension and one silence state at a time, so an unconditional "unsuspend" or "unsilence" for an old case would wipe a newer, unrelated measure.
- **Reporters see the link they reported, not a stored copy** (PRD FR-10). A notice can name any address, including content the reporter cannot view.
- **Independence also covers admins, the person who recorded the statement of reasons, and parties who are reviewers** (PRD FR-18, §10).

### Open questions from the PRD, resolved

- The register shows all years, filterable by year.
- Case pages for people without an account follow the browser's preferred language.
- Reviewers cannot extend the 14-day target in v1; it remains a goal, not an enforced deadline.
- Dispute-settlement information is admin-configured text and links, shown when provided.

### Other assumptions

- Statements of reasons, the notice form and its email-code verification exist as described and are reused; notices are not currently linked to decisions, and creating that link (including the notice outcome email, which does not exist today) is part of this feature.
- The affected member is the author of the content or the holder of the account the decision targets. Authors of replies removed together with a post are not separate parties in v1 and keep the email fallback.
- "Decisions made before appeals were enabled" are appealable when a statement of reasons exists and is within its window; decisions with no statement are not.
- Chat decisions receive references and appear in the register but are not appealable in-product in v1.
- Case references are distinct from the existing notice references, which share the `DSA-` prefix; messages name which one is meant.
- The appeals group is an explicit admin delegation: its members may see the review history of, and decide, any case routed to them, whether or not they are moderators.
- A person who took the decision may still see the case listed in the queue but cannot open the conversations or act on it.
- Admins can see every case; admin access to a case they decided originally is read-only.
- On sites that require sign-in to read, the register follows that requirement; elsewhere it is public and cached like other anonymous pages.
- For deleted accounts, only what is needed to match the person's email address to their case is kept, and only for the appeal window plus the life of an open case.
- Case records are kept for as long as the statement of reasons they belong to; email addresses of parties without an account are visible to reviewers only.
- Sign-in sessions in appeal mode follow the site's normal session lifetime.
- Out of scope for v1: dispute-settlement handling beyond showing information, restoring deleted accounts or chat messages, automated triage, appeals against appeal outcomes.
